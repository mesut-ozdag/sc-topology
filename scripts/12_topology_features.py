"""CFG construction and topological profiling for every compiled contract.
Outputs, per contract: size block S, graph-statistics block G, opcode block O, topological block T."""
import sys,json,hashlib,math,warnings,numpy as np,pandas as pd,networkx as nx,gudhi
from collections import Counter,deque
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,"scripts"); from evm_cfg import clean,cfg
from ripser import ripser
from scipy.sparse.csgraph import shortest_path
from scipy.sparse import csr_matrix
warnings.filterwarnings("ignore")
OPC=["CALL","DELEGATECALL","CALLCODE","STATICCALL","SSTORE","SLOAD","SHA3","LOG","JUMPI","JUMP","CALLER","ORIGIN","TIMESTAMP","NUMBER","BLOCKHASH","BALANCE","SELFDESTRUCT","CREATE","REVERT","INVALID","RETURN","STOP","ADD","SUB","MUL","DIV","EXP","ISZERO","EQ","LT","GT","AND","CALLVALUE","CALLDATALOAD","EXTCODESIZE","RETURNDATASIZE","GAS","ADDRESS"]
def stats(p,name,F):
    """Summary vector of finite (birth,death) pairs: count, total, mean, max persistence, normalised entropy."""
    l=np.array([abs(d-b) for b,d in p if np.isfinite(b) and np.isfinite(d) and abs(d-b)>1e-9]); s=l.sum() if len(l) else 0
    F[name+"_n"]=len(l);F[name+"_sum"]=s;F[name+"_mean"]=l.mean() if len(l) else 0;F[name+"_max"]=l.max() if len(l) else 0
    q=l/s if s>0 else l; F[name+"_ent"]=float(-(q*np.log(q)).sum()) if s>0 else 0
def extended(n,E,f):
    st=gudhi.SimplexTree()
    for i in range(n): st.insert([i],float(f[i]))
    for a,b in E: st.insert([a,b],float(max(f[a],f[b])))
    st.extend_filtration()
    o,r,ep,em=st.extended_persistence(min_persistence=1e-9)
    g=lambda D:[x[1] for x in D]
    return g(o),g(r),g(ep),g(em)
def one(rec):
    try:
        b=clean(rec["code"]); 
        if len(b)<20: return None
        g=cfg(b); B=g["blocks"]; idx={s:i for i,s in enumerate(sorted(B))}; n=len(idx)
        if n<3: return None
        D=[(idx[a],idx[c]) for a,c in g["edges"] if a in idx and c in idx]; U={(min(a,c),max(a,c)) for a,c in D if a!=c}
        ins=g["ins"]; cnt=Counter(o for _,o,_ in ins); N=len(ins)
        F=dict(ds=rec["ds"],id=rec["id"],label=rec.get("label",""),group=str(rec.get("group","")),created=rec.get("created",""),ntx=rec.get("ntx",0),solc=rec.get("solc",""),loc=rec.get("loc",0),n_contracts=rec.get("n_contracts",0),
          code_hash=hashlib.sha256(b).hexdigest()[:20],skel_hash=hashlib.sha256(" ".join(o+(str(a) if o in("DUP","SWAP","LOG") else "") for _,o,a in ins).encode()).hexdigest()[:20],
          unresolved=g["unresolved"],truncated=int(g["truncated"]),coverage=n/max(1,g["nblocks_total"]))
        F["S_bytes"]=len(b);F["S_instr"]=N;F["S_V"]=n;F["S_E"]=len(U)
        und=[[] for _ in range(n)]
        for a,c in U: und[a].append(c); und[c].append(a)
        A=nx.DiGraph(); A.add_nodes_from(range(n)); A.add_edges_from(D); G=nx.Graph(); G.add_nodes_from(range(n)); G.add_edges_from(U)
        c0=nx.number_connected_components(G); deg=np.array([len(x) for x in und]); indeg=np.array([d for _,d in A.in_degree()]); outd=np.array([d for _,d in A.out_degree()])
        scc=[len(c) for c in nx.strongly_connected_components(A)]
        def bfs(srcs,adj):
            d=np.full(n,-1);q=deque(srcs)
            for s in srcs: d[s]=0
            while q:
                x=q.popleft()
                for y in adj[x]:
                    if d[y]<0: d[y]=d[x]+1;q.append(y)
            return d
        suc=[list(A.successors(i)) for i in range(n)]; dep=bfs([0],suc); md=max(1,dep.max()); dep=np.where(dep<0,md,dep)
        F.update(G_density=2*len(U)/(n*(n-1)),G_avgdeg=deg.mean(),G_maxin=indeg.max(),G_stdin=indeg.std(),G_leaves=float((outd==0).mean()),G_branch=float((outd>1).mean()),G_depth=md,G_depth_norm=md/math.sqrt(n),G_maxscc=max(scc)/n,G_nscc_big=sum(x>1 for x in scc),G_clust=nx.average_clustering(G),G_trans=nx.transitivity(G),G_assort=float(np.nan_to_num(nx.degree_assortativity_coefficient(G))) if len(U)>2 else 0,G_width=max(Counter(dep.tolist()).values())/n)
        F["beta0"]=c0;F["beta1"]=len(U)-n+c0;F["mccabe_dir"]=len(D)-n+2;F["selfloops"]=sum(a==c for a,c in D);F["dircycles"]=int(any(x>1 for x in scc) or F["selfloops"]>0)
        # directed cycle through an external call block (structural re-entry candidate)
        inv={i:s for s,i in idx.items()}; ops=[B[inv[i]] for i in range(n)]
        ext=[i for i in range(n) if any(o in("CALL","CALLCODE","DELEGATECALL") for o in ops[i])]; sst=[i for i in range(n) if "SSTORE" in ops[i]]
        F["n_extcall_blocks"]=len(ext); reach=set()
        for e in ext:
            r=bfs([e],suc); reach|={i for i in sst if r[i]>0 or (i==e and any(o in("CALL","CALLCODE","DELEGATECALL") for o in ops[i][:max(k for k,o in enumerate(ops[i]) if o=="SSTORE")]))}
        F["sstore_after_call"]=int(bool(reach)); F["ext_on_dircycle"]=int(any(len(c)>1 and set(ext)&c for c in nx.strongly_connected_components(A)))
        for o in OPC: F["O_"+o]=cnt.get(o,0)/N
        # --- T block: extended persistence of three node filtrations + geodesic Rips H1/H2 on landmarks
        ds_=bfs(ext,und) if ext else np.full(n,-1); m=max(1,ds_.max()); fcall=np.where(ds_<0,m+1,ds_)/ (m+1)
        fl={"dep":dep/md,"deg":np.log1p(deg)/np.log1p(deg.max()),"call":fcall}
        for k,f in fl.items():
            o,r,ep,em=extended(n,U,f)
            stats(o,f"T_{k}_ord0",F);stats(r,f"T_{k}_rel1",F);stats(em,f"T_{k}_ext1",F)
        cc=max(nx.connected_components(G),key=len); I=sorted(cc); pos={x:i for i,x in enumerate(I)}
        M=csr_matrix((np.ones(2*len(U)),([a for a,c in U]+[c for a,c in U],[c for a,c in U]+[a for a,c in U])),shape=(n,n))
        rng=np.random.default_rng(0); L=np.array(I) if len(I)<=150 else None
        if L is None: # farthest-point landmarks on the geodesic metric
            L=[I[0]]; dm=bfs([I[0]],und).astype(float)
            while len(L)<150: 
                j=I[int(np.argmax(dm[I]))]; L.append(j); dm=np.minimum(dm,bfs([j],und))
            L=np.array(L)
        X=shortest_path(M,unweighted=True,directed=False,indices=L)[:,L]; diam=X.max() or 1; R=ripser(X/diam,distance_matrix=True,maxdim=1)["dgms"]
        F["G_diam"]=diam; stats(R[0],"T_vr_h0",F); stats(R[1],"T_vr_h1",F)
        return F
    except Exception as e: return dict(ds=rec["ds"],id=rec["id"],error=repr(e)[:120])
if __name__=="__main__":
    ds=sys.argv[1]; P=pd.read_parquet(f"data/processed/bytecode_{ds}.parquet"); P=P[P.ok==1].drop(columns="path",errors="ignore").to_dict("records")
    with ProcessPoolExecutor(4) as p: R=[r for r in p.map(one,P,chunksize=8) if r]
    D=pd.DataFrame(R)
    if "error" in D: print("errors",D.error.notna().sum(),D.error.dropna().unique()[:3]); D=D[D.error.isna()].drop(columns="error")
    D.to_parquet(f"data/processed/features_{ds}.parquet"); print(ds,len(P),len(D),D.S_V.median(),(D.beta1>0).mean(),D.unresolved.gt(0).mean(),D.coverage.median(),flush=True)

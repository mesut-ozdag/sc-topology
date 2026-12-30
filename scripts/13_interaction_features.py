"""Early-life interaction networks (first 14 days after deployment) for honeypots vs ordinary verified contracts, Jan-Jul 2018."""
import glob,os,sys,json,tarfile,numpy as np,pandas as pd,networkx as nx,gudhi,warnings
from concurrent.futures import ProcessPoolExecutor
warnings.filterwarnings("ignore"); W=14; CAPDEG=50; CAPN=400
K=lambda a:int(a[2:18],16)
def cohort():
    t=tarfile.open("datasets/smartbugs-wild/contracts.csv.tar.gz"); M=pd.read_csv(t.extractfile(t.getmembers()[-1])).drop_duplicates("address").set_index("address")
    hp={os.path.basename(p)[:-4]:p.split("/")[-2] for p in glob.glob("datasets/HoneyBadger/datasets/source_code/*/*.sol")}
    J=json.load(open("datasets/smartbugs-results/metadata/results_wild.json")); hb={a for a,v in J.items() if v["tools"].get("honeybadger",{}).get("vulnerabilities")}
    w=[f[:-4] for f in os.listdir("datasets/smartbugs-wild/contracts") if f.endswith(".sol")]
    D=M.reindex(sorted(set(w)|set(hp))); D=D[D.creation_date.notna()]; D["day"]=D.creation_date.str[:10]; D=D[(D.day>="2018-01-01")&(D.day<="2018-07-17")]
    D["y"]=D.index.isin(hp).astype(int); D["label"]=[hp.get(a,"") for a in D.index]; C=D[(D.y==0)&~D.index.isin(hb)].sample(3000,random_state=2026)
    return pd.concat([D[D.y==1],C])[["day","y","label","nb_transaction"]]
def stats(d,n,F):
    l=np.array([y-x for x,y in d if np.isfinite(y) and y-x>1e-9]);s=l.sum() if len(l) else 0;q=l/s if s else l
    F[n+"_n"]=len(l);F[n+"_sum"]=s;F[n+"_mean"]=l.mean() if len(l) else 0;F[n+"_max"]=l.max() if len(l) else 0;F[n+"_ent"]=float(-(q*np.log(q)).sum()) if s else 0
    F[n+"_inf"]=sum(not np.isfinite(y) for _,y in d)
def feats(c,e):
    """e: DataFrame(u,v,value,n,internal,create) of the ego network."""
    ids={x:i for i,x in enumerate(pd.unique(np.concatenate([[c],e.u.values,e.v.values])))}; n=len(ids)
    A=nx.DiGraph(); A.add_nodes_from(range(n))
    for u,v,w,k in zip(e.u,e.v,e.value,e.n): A.add_edge(ids[u],ids[v],val=float(w),n=int(k))
    A.remove_edges_from(list(nx.selfloop_edges(A))); G=A.to_undirected(); m=G.number_of_edges(); cen=e[(e.u==c)|(e.v==c)]
    F=dict(S_V=n,S_E=m,S_calls=int(e.n.sum()),S_ccalls=int(cen.n.sum()),V_in=float(np.log1p(cen[cen.v==c].value.sum())),V_out=float(np.log1p(cen[cen.u==c].value.sum())),V_total=float(np.log1p(e.value.sum())))
    deg=np.array([d for _,d in G.degree()]) if n else np.zeros(1)
    F.update(G_density=2*m/max(1,n*(n-1)),G_avgdeg=deg.mean(),G_maxdeg=deg.max(),G_cdeg=G.degree(0),G_cin=A.in_degree(0),G_cout=A.out_degree(0),G_recip=float(nx.reciprocity(A) or 0) if A.number_of_edges() else 0,G_clust=nx.average_clustering(G),G_trans=nx.transitivity(G),G_leaf=float((deg==1).mean()),G_ecc=max(nx.single_source_shortest_path_length(G,0).values()),G_internal=float(e.internal.sum()/max(1,e.n.sum())),G_ncreate=int(e.create.sum()),G_contractfrac=0.0)
    F["beta0_1"]=nx.number_connected_components(G);F["beta1_1"]=m-n+F["beta0_1"]
    def rank(k):
        w=np.array([sum(A[a][b][k] for a,b in((u,v),(v,u)) if A.has_edge(a,b)) for u,v in G.edges()]); 
        if not len(w): return w
        r=pd.Series(-np.log1p(w)).rank(method="dense").values; return r/r.max()
    E=list(G.edges())
    for name,f in(("val",rank("val")),("cnt",rank("n")),("deg",np.array([np.log1p(max(deg[a],deg[b])) for a,b in E])/np.log1p(deg.max()) if E else [])):
        st=gudhi.SimplexTree()
        for i in range(n): st.insert([i],0.0)
        for (a,b),x in zip(E,f): st.insert([a,b],float(x))
        st.expansion(2); st.persistence(homology_coeff_field=2,min_persistence=1e-9,persistence_dim_max=False)
        for k in(0,1): stats(st.persistence_intervals_in_dimension(k),f"T_{name}_h{k}",F)
    return F
def window(a):
    from scipy.sparse import csr_matrix
    day,T=a; ds=[str(x.date()) for x in pd.date_range(day,periods=W)]; D=pd.concat([pd.read_parquet(f"data/interim/edges/{d}.parquet") for d in ds if os.path.exists(f"data/interim/edges/{d}.parquet")],ignore_index=True)
    ids,cd=np.unique(np.concatenate([D.u.values,D.v.values]),return_inverse=True); n=len(ids); m=len(D); iu,iv=cd[:m],cd[m:]
    k=iu.astype("i8")*n+iv; o=np.argsort(k,kind="stable"); ks=k[o]; st=np.flatnonzero(np.r_[True,ks[1:]!=ks[:-1]]); ku=ks[st]
    agg={c:np.add.reduceat(D[c].values[o].astype("f8"),st) for c in("value","n","internal","create")}; eu,ev=ku//n,ku%n; del D,cd,iu,iv,k,o,ks
    M=csr_matrix((np.arange(1,len(ku)+1),(eu,ev)),shape=(n,n)); Mt=M.T.tocsr(); out=[]
    nb=lambda x:np.unique(np.r_[M.indices[M.indptr[x]:M.indptr[x+1]],Mt.indices[Mt.indptr[x]:Mt.indptr[x+1]]])
    dg=np.diff(M.indptr)+np.diff(Mt.indptr)
    for adr,y,l,nt in T:
        c=np.searchsorted(ids,np.uint64(K(adr)))
        if c>=n or ids[c]!=np.uint64(K(adr)): continue
        N1=nb(c); N1=N1[N1!=c]; w=np.argsort(dg[N1],kind="stable"); N1=N1[w][:CAPN]; S=[c,*N1]; seen=set(S)
        for x in N1:                       # expand non-hub counterparties by one more hop
            if dg[x]<=CAPDEG and len(S)<CAPN:
                for z in nb(x):
                    if z not in seen: seen.add(z); S.append(z)
        S=np.array(S[:CAPN]); j=M[S][:,S].tocoo().data-1
        if not len(j): continue
        e=pd.DataFrame(dict(u=ids[eu[j]],v=ids[ev[j]],**{q:agg[q][j] for q in agg}))
        try: out.append(dict(id=adr,y=y,label=l,ntx=nt,day=day,n1_total=int(len(nb(c))),**feats(ids[c],e)))
        except Exception as ex: out.append(dict(id=adr,error=repr(ex)))
    return out
if __name__=="__main__":
    C=cohort(); G=[(d,[(a,r.y,r.label,r.nb_transaction) for a,r in x.iterrows()]) for d,x in C.groupby("day")]; print("cohort",len(C),C.y.sum(),"days",len(G),flush=True)
    R=[]
    with ProcessPoolExecutor(3) as p:
        for k,o in enumerate(p.map(window,G)):
            R+=o
            if k%25==0: print(k,len(R),flush=True)
    D=pd.DataFrame(R)
    if "error" in D: print("err",D.error.notna().sum(),D.error.dropna().unique()[:3]); D=D[D.error.isna()].drop(columns="error")
    D.to_parquet("data/processed/features_interaction.parquet"); print(len(D),D.y.sum(),D.groupby("y")[["S_V","S_E","beta1_1","S_ccalls"]].median())

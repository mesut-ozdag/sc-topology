"""Duplicate / near-duplicate / cross-dataset contamination audit on compiled runtime bytecode."""
import sys,numpy as np,pandas as pd,zlib,json
from collections import defaultdict
sys.path.insert(0,"scripts"); from evm_cfg import clean,disasm
from concurrent.futures import ProcessPoolExecutor
DS=["curated","solidifi","honeypot","ponzi","dappscan","wild"]; P=(1<<61)-1; rng=np.random.default_rng(7); A=rng.integers(1,1<<31,128,dtype="u8"); Bk=rng.integers(0,1<<31,128,dtype="u8")
def sig(code):
    o=[x[1]+(str(x[2]) if x[1] in("DUP","SWAP","LOG") else "") for x in disasm(clean(code))]
    s={zlib.crc32(" ".join(o[i:i+5]).encode()) for i in range(max(1,len(o)-4))}; h=np.fromiter(s,dtype="u8")
    return ((h[:,None]*A+Bk)%np.uint64(4294967291)).min(axis=0)
if __name__=="__main__":
    F=[]
    for d in DS:
        f=pd.read_parquet(f"data/processed/features_{d}.parquet"); b=pd.read_parquet(f"data/processed/bytecode_{d}.parquet").drop_duplicates("id").set_index("id").code; f["code"]=b.reindex(f.id).values; F.append(f[["ds","id","label","group","code_hash","skel_hash","code"]])
    D=pd.concat(F,ignore_index=True); U=D.drop_duplicates("skel_hash").reset_index(drop=True)
    with ProcessPoolExecutor(4) as p: Z=np.array(list(p.map(sig,U.code,chunksize=50)))
    par=list(range(len(U)))
    def fd(x):
        while par[x]!=x: par[x]=par[par[x]];x=par[x]
        return x
    for b in range(32):
        T=defaultdict(list)
        for i,k in enumerate(map(bytes,Z[:,b*4:b*4+4])): T[k].append(i)
        for L in T.values():
            for j in L[1:]:
                if fd(L[0])!=fd(j) and (Z[L[0]]==Z[j]).mean()>=0.85: par[fd(j)]=fd(L[0])
    U["cluster"]=[fd(i) for i in range(len(U))]; D["cluster"]=D.skel_hash.map(dict(zip(U.skel_hash,U.cluster)))
    D.drop(columns="code").to_parquet("data/processed/clusters.parquet")
    R=[]
    for d in DS:
        x=D[D.ds==d]; o=set(D[D.ds!=d].cluster); lab=x.groupby("cluster").label.nunique(); mult=x.groupby("cluster").size()
        R.append(dict(dataset=d,compiled=len(x),unique_bytecode=x.code_hash.nunique(),unique_skeleton=x.skel_hash.nunique(),near_dup_clusters=x.cluster.nunique(),pct_redundant=100*(1-x.cluster.nunique()/len(x)),largest_cluster=int(mult.max()),clusters_conflicting_labels=int(((lab>1)&(mult>1)).sum()),contracts_in_conflict=int(mult[(lab>1)].sum()),pct_shared_with_other=100*x.cluster.isin(o).mean()))
    R=pd.DataFrame(R); R.to_csv("tables/dataset_audit.csv",index=False); print(R.to_string())
    O=pd.DataFrame({a:{b:100*D[D.ds==a].cluster.isin(set(D[D.ds==b].cluster)).mean() for b in DS} for a in DS}).T; O.to_csv("tables/cross_overlap.csv"); print(O.round(1))

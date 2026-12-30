"""Group interaction-cohort contracts by deployer (creation trace) and code cluster to prevent same-attacker leakage."""
import pandas as pd,numpy as np,os
from concurrent.futures import ProcessPoolExecutor
D=pd.read_parquet("data/processed/features_interaction.parquet"); D["k"]=[int(a[2:18],16) for a in D.id]
def day(a):
    d,ks=a; ks=np.array(ks,dtype="u8"); o=[]
    for x in (d,str((pd.Timestamp(d)+pd.Timedelta(days=1)).date())):
        p=f"data/interim/edges/{x}.parquet"
        if os.path.exists(p): E=pd.read_parquet(p,columns=["u","v","create"]); E=E[E.create>0]; o.append(E[E.v.isin(ks)][["u","v"]])
    return pd.concat(o)
with ProcessPoolExecutor(2) as p: C=pd.concat(p.map(day,[(d,x.k.tolist()) for d,x in D.groupby("day")])).drop_duplicates("v").set_index("v").u
D["deployer"]=[C.get(np.uint64(k),None) for k in D.k]; cl=pd.read_parquet("data/processed/clusters.parquet"); cl=cl[cl.ds.isin(["honeypot","wild"])].drop_duplicates("id").set_index("id").cluster
par={}
def f(x):
    par.setdefault(x,x)
    while par[x]!=x: x=par[x]
    return x
for i,dp in zip(D.id,D.deployer):
    if dp is not None and dp==dp: par[f(("c",i))]=f(("d",int(dp)))
    if i in cl.index: par[f(("c",i))]=f(("k",int(cl[i])))
D["grp"]=pd.factorize(pd.Series([str(f(("c",i))) for i in D.id]))[0]; print("deployer known",D.deployer.notna().mean(),"groups",D.grp.nunique(),"honeypot groups",D[D.y==1].grp.nunique(),"deployers of honeypots",D[D.y==1].deployer.nunique(),"max",D[D.y==1].grp.value_counts().head(5).tolist())
D["deployer"]=D.deployer.astype(str); D.drop(columns="k").to_parquet("data/processed/features_interaction_grouped.parquet")

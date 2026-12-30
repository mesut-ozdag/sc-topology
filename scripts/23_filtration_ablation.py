"""Which filtration carries the signal? Structure-only (depth, degree, Vietoris-Rips) vs semantically anchored (distance to external call), and is the latter reproduced by a plain call count?"""
import os,sys,importlib.util
for v in("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS"): os.environ[v]="1"
import numpy as np,pandas as pd
from sklearn.ensemble import RandomForestClassifier; from sklearn.model_selection import StratifiedGroupKFold; from sklearn.metrics import roc_auc_score; from joblib import Parallel,delayed
s=importlib.util.spec_from_file_location("e","scripts/20_experiments.py"); e=importlib.util.module_from_spec(s); s.loader.exec_module(e)
R=[]
for t in("curated_reentrancy","dappscan_reentrancy","honeypot_sizematched","solidifi_type"):
    D=e.load(t)
    if t in("curated_reentrancy","honeypot_sizematched"): D=D.drop_duplicates(["cluster","y"])
    D=D.reset_index(drop=True); y=D.y.values; g=D.grp.values; c=lambda *p:[x for x in D if x.startswith(p)]; SG=c("S_","G_")+["mccabe_dir"]; K=["n_extcall_blocks","O_CALL","O_DELEGATECALL","O_CALLCODE","O_STATICCALL"]
    B={"S+G":SG,"S+G+T_struct":SG+c("T_dep","T_deg","T_vr"),"S+G+T_call":SG+c("T_call"),"S+G+calls":SG+K,"S+G+calls+T_call":SG+K+c("T_call"),"S+G+calls+T_all":SG+K+c("T_")}
    def f(r,k,a,b,n):
        m=RandomForestClassifier(200,min_samples_leaf=2,class_weight="balanced_subsample",n_jobs=1,random_state=r).fit(D[B[n]].values[a],y[a]); p=m.predict_proba(D[B[n]].values[b])
        return dict(task=t,rep=r,fold=k,block=n,auc=roc_auc_score(y[b],p,multi_class="ovr",labels=m.classes_) if len(set(y))>2 else roc_auc_score(y[b],p[:,1]))
    J=[(r,k,a,b,n) for r in range(5) for k,(a,b) in enumerate(StratifiedGroupKFold(5,shuffle=True,random_state=r).split(D,y,g)) if len(set(y[b]))==len(set(y)) for n in B]
    R+=Parallel(n_jobs=4)(delayed(f)(*j) for j in J)
R=pd.DataFrame(R); R.to_csv("data/processed/cv_filtration_ablation.csv",index=False); print(R.groupby(["task","block"]).auc.mean().unstack(0).round(3))
for t,x in R.groupby("task"):
    P=x.pivot_table(index=["rep","fold"],columns="block",values="auc")
    for a,b in(("S+G+T_struct","S+G"),("S+G+T_call","S+G"),("S+G+calls+T_call","S+G+calls"),("S+G+calls+T_all","S+G+calls")): d=(P[a]-P[b]).values; print(t,a,"-",b,"%.4f t=%.2f p=%.3f"%(d.mean(),*e.nb(d,.25)))

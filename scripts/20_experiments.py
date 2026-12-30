"""Incremental value of topological descriptors under leakage-controlled evaluation. usage: 20_experiments.py TASK"""
import os
for v in("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"): os.environ.setdefault(v,"1")
import sys,json,warnings,numpy as np,pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import QuantileTransformer,StandardScaler
from sklearn.model_selection import StratifiedGroupKFold,StratifiedKFold
from sklearn.metrics import roc_auc_score,average_precision_score,f1_score,matthews_corrcoef
from scipy import stats
from joblib import Parallel,delayed
warnings.filterwarnings("ignore")
SEC={"SWC-101","SWC-104","SWC-105","SWC-107","SWC-112","SWC-113","SWC-114","SWC-115","SWC-116","SWC-120","SWC-128","SWC-133","SWC-122"}
def load(t):
    cl=pd.read_parquet("data/processed/clusters.parquet").drop_duplicates(["ds","id"]).set_index(["ds","id"]).cluster; rd=lambda d:pd.read_parquet(f"data/processed/features_{d}.parquet")
    def fin(D,g="cluster"): D=D.copy(); D["cluster"]=[cl[(a,b)] for a,b in zip(D.ds,D.id)]; D["grp"]=D[g].astype(str); return D
    if t=="curated_reentrancy": D=fin(rd("curated")); D["y"]=(D.label=="reentrancy").astype(int); return D
    if t=="dappscan_security":
        D=rd("dappscan"); L=D.label.str.split(";").map(set); D["y"]=L.map(lambda s:int(bool(s&SEC))); pr=set(D[D.label!=""].group); D=D[D.group.isin(pr)]; return fin(D,"group")
    if t=="dappscan_reentrancy":
        D=rd("dappscan"); D["y"]=D.label.str.contains("SWC-107").astype(int); pr=set(D[D.y==1].group); D=D[D.group.isin(pr)]; return fin(D,"group")
    if t in("honeypot","honeypot_sizematched"):
        J=json.load(open("datasets/smartbugs-results/metadata/results_wild.json")); hb={a for a,v in J.items() if v["tools"].get("honeybadger",{}).get("vulnerabilities")}
        H=rd("honeypot");W=rd("wild"); W=W[~W.id.isin(hb|set(H.id))&W.solc.str.startswith("0.4")]; H["y"]=1;W["y"]=0
        if t.endswith("matched"):  # near-duplicates are collapsed BEFORE matching so that the match survives de-duplication
            H=H[~pd.Series([cl[(a,b)] for a,b in zip(H.ds,H.id)],index=H.index).duplicated()]; hc={cl[(a,b)] for a,b in zip(H.ds,H.id)}; wc=pd.Series([cl[(a,b)] for a,b in zip(W.ds,W.id)],index=W.index); W=W[~wc.duplicated()&~wc.isin(hc)]
            W=W.sample(frac=1,random_state=0); used=set();k=[]; v=np.log(W.S_V.values)
            for h in H.itertuples():  # three nearest unused controls in log |V|
                j=[i for i in np.argsort(np.abs(v-np.log(h.S_V)),kind="stable")[:2000] if i not in used][:3]; used|=set(j); k+=j
            W=W.iloc[k]
        return fin(pd.concat([H,W],ignore_index=True))
    if t=="wild_reentrancy_weak":
        J=json.load(open("datasets/smartbugs-results/metadata/results_wild.json")); W=rd("wild"); n=W.id.map(lambda a:sum(1 for z in J.get(a,{"tools":{}})["tools"].values() if z["categories"].get("reentrancy"))); W["y"]=(n>=2).astype(int); return fin(W[(n==0)|(n>=2)])
    if t=="solidifi_type": D=fin(rd("solidifi"),"group"); D["y"]=pd.factorize(D.label,sort=True)[0]; return D
    if t in("interaction_honeypot","interaction_honeypot_active"):
        D=pd.read_parquet("data/processed/features_interaction_grouped.parquet"); D["ds"]="i"; D["cluster"]=D.id
        return D[D.S_ccalls>=5] if t.endswith("active") else D
def blocks(D):
    c=lambda *p:[x for x in D.columns if x.startswith(p)]
    S,G,T,O,V=c("S_"),c("G_")+["mccabe_dir"]*("mccabe_dir" in D),c("T_"),c("O_"),c("V_")
    B={"S":S,"S+G":S+G,"T":T,"S+T":S+T,"S+G+T":S+G+T}
    if O: B.update({"O":O,"O+S+G":O+S+G,"O+S+G+T":O+S+G+T})
    if V: B.update({"V+S+G":V+S+G,"V+S+G+T":V+S+G+T})
    return B
def nb(d,r):  # Nadeau-Bengio corrected resampled t-test, r = test/train ratio
    d=np.asarray(d); s=d.var(ddof=1); 
    if s==0: return 0.,1.
    t=d.mean()/np.sqrt((1/len(d)+r)*s); return t,2*stats.t.sf(abs(t),len(d)-1)
if __name__=="__main__":
    t=sys.argv[1]; D=load(t); 
    raw=D; 
    if t not in("dappscan_security","dappscan_reentrancy","solidifi_type") and not t.startswith("interaction"): D=D.drop_duplicates(["cluster","y"]).reset_index(drop=True) # one contract per near-duplicate cluster
    D=D.reset_index(drop=True); y=D.y.values; multi=len(set(y))>2; g=D.grp.values; B=blocks(D); R=[]; k=5; rep=5
    mk={"RF":lambda s:RandomForestClassifier(200,min_samples_leaf=2,max_features="sqrt",class_weight="balanced_subsample",n_jobs=1,random_state=s),"LR":lambda s:make_pipeline(QuantileTransformer(output_distribution="normal",n_quantiles=100),LogisticRegression(C=0.1,max_iter=500,class_weight="balanced"))}
    def score(m,X,Y):
        p=m.predict_proba(X)
        if multi: q=p.argmax(1); return dict(auc=roc_auc_score(Y,p,multi_class="ovr",average="macro",labels=m.classes_),ap=np.nan,f1=f1_score(Y,q,average="macro"),mcc=matthews_corrcoef(Y,q))
        p=p[:,1]; q=p>=.5; return dict(auc=roc_auc_score(Y,p),ap=average_precision_score(Y,p),f1=f1_score(Y,q),mcc=matthews_corrcoef(Y,q))
    N=raw.reset_index(drop=True); Y=N.y.values; jobs=[]
    def fit(prot,r,f,n,mn,a,b):
        Z,yy=(D,y) if prot=="grouped" else (N,Y)
        return dict(task=t,protocol=prot,rep=r,fold=f,block=n,model=mn,**score(mk[mn](r).fit(Z[B[n]].values[a],yy[a]),Z[B[n]].values[b],yy[b]))
    for r in range(rep):
        for f,(a,b) in enumerate(StratifiedGroupKFold(k,shuffle=True,random_state=r).split(D,y,g)):
            if len(set(y[b]))==len(set(y)): jobs+=[("grouped",r,f,n,mn,a,b) for n in B for mn in mk]
        if t in("honeypot","wild_reentrancy_weak","curated_reentrancy","dappscan_security","solidifi_type"):  # naive protocol: duplicates kept, random folds
            for f,(a,b) in enumerate(StratifiedKFold(k,shuffle=True,random_state=r).split(N,Y)): jobs+=[("naive",r,f,n,"RF",a,b) for n in("O+S+G","S+G+T","O+S+G+T")]
    R=Parallel(n_jobs=4,backend="threading" if len(D)<0 else "loky")(delayed(fit)(*j) for j in jobs)
    R=pd.DataFrame(R); R["n"]=len(D);R["pos"]=int((y==1).sum()) if not multi else -1; R["groups"]=len(set(g)); R.to_csv(f"data/processed/cv_{t}.csv",index=False)
    print(t,"n",len(D),"pos",(y==1).sum(),"groups",len(set(g)),"raw",len(raw)); print(R.groupby(["protocol","model","block"])[["auc","ap","f1","mcc"]].mean().round(3))
    pr=[("S+G+T","S+G"),("S+T","S")]+([("O+S+G+T","O+S+G")] if "O" in B else [])+([("V+S+G+T","V+S+G")] if "V+S+G" in B else [])
    for mn in mk:
        P=R[(R.protocol=="grouped")&(R.model==mn)].pivot_table(index=["rep","fold"],columns="block",values="auc")
        for a,b in pr: d=(P[a]-P[b]).values; tt,p=nb(d,1/(k-1)); print(mn,a,"-",b,"dAUC %.4f t=%.2f p=%.3f"%(d.mean(),tt,p))

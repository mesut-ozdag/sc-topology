"""Empirical test of 'H1 != 0 <=> reentrancy' under five operationalisations."""
import json,numpy as np,pandas as pd
from sklearn.metrics import roc_auc_score
from scipy.stats import spearmanr
from statsmodels.stats.proportion import proportion_confint as ci
rd=lambda d:pd.read_parquet(f"data/processed/features_{d}.parquet"); cl=pd.read_parquet("data/processed/clusters.parquet").drop_duplicates(["ds","id"]).set_index(["ds","id"]).cluster
C=rd("curated");S=rd("solidifi");DA=rd("dappscan");W=rd("wild");H=rd("honeypot");P=rd("ponzi")
# Extended CFG: a callback edge from every external-call block to the entry block raises beta1 by exactly 1 per edge (both ends already connected), so the re-entry cycles exist iff an external call exists.
ops={"beta1>0 (undirected H1)":lambda D:D.beta1>0,"callback-extended CFG gains a cycle":lambda D:D.n_extcall_blocks>0,"directed cycle":lambda D:D.dircycles==1,"external call on directed cycle":lambda D:D.ext_on_dircycle==1,"SSTORE reachable after external call":lambda D:D.sstore_after_call==1}
prev=[]
for n,D in(("SmartBugs Curated",C),("SolidiFI",S),("HoneyBadger",H),("Ponzi",P),("DAppSCAN",DA),("SmartBugs Wild (sample)",W)):
    allD=pd.concat([C,S,H,P,DA,W]); prev.append({"dataset":n,"n":len(D),**{k:100*f(D).mean() for k,f in ops.items()},"median_V":D.S_V.median(),"median_beta1":D.beta1.median(),"identity_ok":100*(D.beta1==D.S_E-D.S_V+D.beta0).mean(),"rho_beta1_V":spearmanr(D.beta1,D.S_V)[0]})
prev=pd.DataFrame(prev); prev.to_csv("tables/h1_prevalence.csv",index=False); print(prev.round(2).to_string())
J=json.load(open("datasets/smartbugs-results/metadata/results_wild.json")); k=W.id.map(lambda a:sum(1 for z in J.get(a,{"tools":{}})["tools"].values() if z["categories"].get("reentrancy")))
T=[("SmartBugs Curated",C,(C.label=="reentrancy")),("DAppSCAN (SWC-107)",DA[DA.group.isin(DA[DA.label.str.contains("SWC-107")].group)],None),("Wild (weak, >=2 tools)",W[(k==0)|(k>=2)],None)]
R=[]
for n,D,y in T:
    y=(D.label.str.contains("SWC-107") if "DApp" in n else k.reindex(D.index)>=2 if "Wild" in n else y).values.astype(bool)
    for o,f in ops.items():
        p=f(D).values; tp=(p&y).sum();fn=(~p&y).sum();tn=(~p&~y).sum();fp=(p&~y).sum(); a=ci(tp,tp+fn,method="wilson");b=ci(tn,tn+fp,method="wilson")
        R.append(dict(dataset=n,criterion=o,n=len(y),pos=int(y.sum()),TP=tp,FN=fn,TN=tn,FP=fp,sens=tp/(tp+fn),sens_lo=a[0],sens_hi=a[1],spec=tn/(tn+fp),spec_lo=b[0],spec_hi=b[1],precision=tp/max(1,tp+fp),youden=tp/(tp+fn)+tn/(tn+fp)-1))
    R.append(dict(dataset=n,criterion="AUC of beta1 as score",n=len(y),pos=int(y.sum()),sens=roc_auc_score(y,D.beta1),spec=roc_auc_score(y,D.S_V)))
R=pd.DataFrame(R); R.to_csv("tables/h1_reentrancy_test.csv",index=False); print(R.round(3).to_string())

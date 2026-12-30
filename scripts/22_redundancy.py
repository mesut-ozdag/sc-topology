"""How much of each topological descriptor is predictable from size / graph statistics (5-fold CV R2, one contract per near-duplicate cluster)?"""
import os; os.environ["OMP_NUM_THREADS"]="1"
import pandas as pd,numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor; from sklearn.model_selection import cross_val_predict; from sklearn.metrics import r2_score
from scipy.stats import spearmanr,rankdata; from joblib import Parallel,delayed
A=pd.concat([pd.read_parquet(f"data/processed/features_{d}.parquet") for d in("curated","solidifi","honeypot","ponzi","dappscan","wild")],ignore_index=True)
cl=pd.read_parquet("data/processed/clusters.parquet").drop_duplicates(["ds","id"]).set_index(["ds","id"]).cluster; A["cluster"]=[cl[k] for k in zip(A.ds,A.id)]; A=A.drop_duplicates("cluster").reset_index(drop=True)
s=[c for c in A if c.startswith("S_")]; g=s+[c for c in A if c.startswith("G_")]+["mccabe_dir"]
def one(c):
    y=rankdata(A[c])/len(A) # rank scale: robust to heavy tails
    r=[r2_score(y,cross_val_predict(HistGradientBoostingRegressor(max_iter=80,random_state=0),A[z],y,cv=5)) for z in(s,g)]; return dict(feature=c,rho_V=spearmanr(A[c],A.S_V)[0],R2_size=r[0],R2_size_graph=r[1])
Q=pd.DataFrame(Parallel(n_jobs=2)(delayed(one)(c) for c in ["beta1"]+[c for c in A if c.startswith("T_")] if A[c].std()>0)); Q.to_csv("tables/redundancy.csv",index=False)
print(len(A)); print(Q.describe().round(3)); print(Q.sort_values("R2_size_graph").round(3).to_string())

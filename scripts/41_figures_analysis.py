import sys;sys.path.insert(0,"scripts")
from style import *; import pandas as pd,numpy as np,importlib.util,os
s=importlib.util.spec_from_file_location("e","scripts/20_experiments.py"); e=importlib.util.module_from_spec(s); s.loader.exec_module(e); from scipy import stats
N={"curated":"SmartBugs Curated","solidifi":"SolidiFI","honeypot":"HoneyBadger","ponzi":"Ponzi","dappscan":"DAppSCAN","wild":"SmartBugs Wild"}
# ---- Fig 4 audit
A=pd.read_csv("tables/dataset_audit.csv").set_index("dataset"); O=pd.read_csv("tables/cross_overlap.csv",index_col=0)
f,(a,b)=plt.subplots(1,2,figsize=(7.2,2.9),gridspec_kw=dict(width_ratios=[1,1.15],wspace=.75)); k=list(N)[::-1]
a.barh([N[x] for x in k],A.pct_redundant[k],color=C["blue"],height=.6); [a.text(v+1.2,i,f"{v:.0f}%",va="center",fontsize=7.5,color=SUB) for i,v in enumerate(A.pct_redundant[k])]; a.set_xlim(0,88); a.set_xticks([]); a.spines["bottom"].set_visible(False); a.tick_params(length=0); a.set_title("(a) Compiled contracts that are\nnear-duplicates of another",x=-.62)
M=O.loc[list(N),list(N)].values; np.fill_diagonal(M,np.nan); b.imshow(np.sqrt(M),cmap=SEQ,vmin=0,vmax=np.sqrt(60)); 
for i in range(6):
    for j in range(6):
        v=M[i,j]; b.text(j,i,"" if np.isnan(v) else (f"{v:.0f}" if v>=1 else ("0" if v==0 else "<1")),ha="center",va="center",fontsize=7.5,color="white" if v>18 else INK)
b.set_xticks(range(6));b.set_xticklabels(N.values(),rotation=40,ha="right",fontsize=7);b.set_yticks(range(6));b.set_yticklabels(N.values(),fontsize=7); b.tick_params(length=0); [x.set_visible(False) for x in b.spines.values()]; b.set_title("(b) % of row dataset with a\nnear-duplicate in column dataset",x=-.55)
save(f,"fig04_dataset_audit")
# ---- Fig 5 beta1
D=pd.concat([pd.read_parquet(f"data/processed/features_{d}.parquet") for d in N]); H=pd.read_csv("tables/h1_reentrancy_test.csv")
f,(a,b)=plt.subplots(1,2,figsize=(8,3.1),gridspec_kw=dict(wspace=.28,width_ratios=[1,1.45]))
for d,c,l,z in(("dappscan",C["blue"],"DAppSCAN",3),("wild",C["orange"],"SmartBugs Wild",2),("curated",C["aqua"],"SmartBugs Curated",4)): x=D[D.ds==d]; x=x.sample(min(1500,len(x)),random_state=0); a.scatter(x.S_V,x.beta1+1,s=7,color=c,alpha=.55,lw=0,label=l,zorder=z)
a.set_xscale("log");a.set_yscale("log");a.set_xlabel("Basic blocks |V| (log)");a.set_ylabel("β₁ + 1 (log)"); a.legend(fontsize=7,markerscale=2,handletextpad=.1); a.set_title("(a) β₁ grows with program size"); a.grid(True); a.set_axisbelow(True)
cr=["beta1>0 (undirected H1)","callback-extended CFG gains a cycle","directed cycle","external call on directed cycle","SSTORE reachable after external call"]; lb=["β₁ > 0","Callback-\nextended β₁","Directed\ncycle","External call\non cycle","SSTORE after\nexternal call"]; ds=[("SmartBugs Curated",C["aqua"]),("DAppSCAN (SWC-107)",C["blue"])]
for i,(d,c) in enumerate(ds):
    x=H[H.dataset==d].set_index("criterion").loc[cr]; pos=np.arange(5)+(i-.5)*.42; b.bar(pos,x.youden,width=.38,color=c,label=d); [b.text(p,v+.012 if v>-.03 else v-.012,f"{v:+.2f}",va="bottom" if v>-.03 else "top",ha="center",fontsize=6.4,color=SUB) for p,v in zip(pos,x.youden)]
b.axhline(0,color="#8a8a8a",lw=.8); b.set_xticks(range(5)); b.set_xticklabels(lb,fontsize=6.4); b.set_ylabel("Youden's J (0 = uninformative)"); b.set_ylim(-.56,.95); b.legend(fontsize=7,loc="upper left"); b.set_title("(b) Structural criteria for reentrancy"); b.tick_params(axis="x",length=0)
save(f,"fig05_beta1")
# ---- Fig 6 redundancy
Q=pd.read_csv("tables/redundancy.csv"); g=lambda x:"β₁" if x=="beta1" else {"dep":"Depth filtration","deg":"Degree filtration","cal":"External-call distance\nfiltration","vr_":"Vietoris–Rips\n(geodesic)"}[x[2:5]]; Q["g"]=Q.feature.map(g); od=["External-call distance\nfiltration","Vietoris–Rips\n(geodesic)","Depth filtration","Degree filtration","β₁"]
f,a=plt.subplots(figsize=(6.4,2.8)); r=np.random.default_rng(0)
for i,k in enumerate(od[::-1]):
    q=Q[Q.g==k]; j=r.uniform(-.12,.12,len(q)); a.scatter(q.R2_size,i-.16+j*.6,s=20,color=C["orange"],lw=0,alpha=.8,label="from size only" if i==0 else None); a.scatter(q.R2_size_graph,i+.16+j*.6,s=20,color=C["blue"],lw=0,alpha=.8,label="from size + graph statistics" if i==0 else None); a.plot([q.R2_size_graph.median()]*2,[i+.02,i+.32],color=INK,lw=1.4); a.plot([q.R2_size.median()]*2,[i-.32,i-.02],color=INK,lw=1.4)
a.set_yticks(range(5)); a.set_yticklabels(od[::-1]); a.set_xlabel("Cross-validated R² of the descriptor (rank scale); black tick = median"); a.set_xlim(0,1.03); a.xaxis.grid(True); a.set_axisbelow(True); a.legend(fontsize=7.2,loc="upper center",bbox_to_anchor=(.45,1.17),ncol=2,handletextpad=.2); a.tick_params(axis="y",length=0)
save(f,"fig06_redundancy"); print(Q.groupby("g")[["R2_size","R2_size_graph"]].median().round(3))
# ---- Fig 7 forest + summary table
T=[("curated_reentrancy","Curated: reentrancy"),("dappscan_reentrancy","DAppSCAN: reentrancy"),("dappscan_security","DAppSCAN: any security SWC"),("wild_reentrancy_weak","Wild: reentrancy (tool labels)"),("solidifi_type","SolidiFI: bug type"),("honeypot_sizematched","Honeypot, size-matched"),("honeypot","Honeypot vs Wild"),("interaction_honeypot","Interaction network, all"),("interaction_honeypot_active","Interaction network, active")]
R=[]
for t,n in T:
    p=f"data/processed/cv_{t}.csv"
    if not os.path.exists(p): continue
    x=pd.read_csv(p); sem="V+S+G" if "interaction" in t else "O+S+G"
    for m in("RF","LR"):
        P=x[(x.protocol=="grouped")&(x.model==m)].pivot_table(index=["rep","fold"],columns="block",values="auc")
        for lab,a_,b_ in(("over size","S+T","S"),("over size + graph","S+G+T","S+G"),("over size + graph + semantic",sem+"+T",sem)):
            d=(P[a_]-P[b_]).values; tt,pv=e.nb(d,.25); se=abs(d.mean()/tt) if tt else 0; h=stats.t.ppf(.975,len(d)-1)*se; R.append(dict(task=t,name=n,model=m,contrast=lab,base=P[b_].mean(),full=P[a_].mean(),d=d.mean(),lo=d.mean()-h,hi=d.mean()+h,p=pv,n=x.n.iloc[0],pos=x.pos.iloc[0],groups=x.groups.iloc[0]))
R=pd.DataFrame(R); o=np.argsort(R.p.values); m=len(R); adj=np.maximum.accumulate((m-np.arange(m))*R.p.values[o]); R.loc[R.index[o],"p_holm"]=np.minimum(adj,1); R.to_csv("tables/incremental_value.csv",index=False); print(R[R.contrast!="over size"].round(3).to_string())
f,ax=plt.subplots(1,2,figsize=(7.2,3.5),sharey=True,sharex=True,gridspec_kw=dict(wspace=.08)); nm=[n for t,n in T if (R.name==n).any()][::-1]
nm=[n for t,n in T if (R["name"]==n).any()][::-1]
for a,cn,ti in zip(ax,("over size + graph","over size + graph + semantic"),("(a) added to size + graph statistics","(b) added also to opcode / value features")):
    for m,c,dy in(("RF",C["blue"],.14),("LR",C["orange"],-.14)):
        q=R[(R.contrast==cn)&(R.model==m)].set_index("name").loc[nm]; y=np.arange(len(nm))+dy; a.hlines(y,q.lo,q.hi,color=c,lw=1.6); a.scatter(q.d,y,s=26,color=c,zorder=3,edgecolor="white",lw=.8,label={"RF":"Random forest","LR":"Logistic regression"}[m])
    a.axvline(0,color="#8a8a8a",lw=.8); a.set_title(ti,fontsize=8.6); a.xaxis.grid(True); a.set_axisbelow(True); a.set_xlabel("ΔROC-AUC (95% corrected CI)")
ax[0].set_yticks(range(len(nm))); ax[0].set_yticklabels(nm); ax[0].tick_params(axis="y",length=0);ax[1].tick_params(axis="y",length=0); f.legend(*ax[1].get_legend_handles_labels(),fontsize=7.4,loc="upper center",bbox_to_anchor=(.5,.02),ncol=2); [z.xaxis.set_major_locator(mpl.ticker.MaxNLocator(5)) for z in ax]
save(f,"fig07_incremental")
# ---- leakage table
L=[]
for t,n in T:
    p=f"data/processed/cv_{t}.csv"
    if os.path.exists(p):
        x=pd.read_csv(p); x=x[x.model=="RF"]
        if (x.protocol=="naive").any():
            for b in("S+G+T","O+S+G","O+S+G+T"): q=x[x.block==b].groupby("protocol")[["auc","ap","f1","mcc"]].mean(); L.append(dict(task=n,block=b,**{f"{c}_{pr}":q.loc[pr,c] for c in("auc","f1","mcc") for pr in("naive","grouped")}))
if os.path.exists("data/processed/cv_interaction_ungrouped.csv"):
    u=pd.read_csv("data/processed/cv_interaction_ungrouped.csv"); v=pd.read_csv("data/processed/cv_interaction_honeypot.csv")
    for b in("S+G","S+G+T","V+S+G","V+S+G+T"): L.append(dict(task="Interaction network, all",block=b,**{f"{c}_{pr}":z[(z.model=="RF")&(z.block==b)][c].mean() for c in("auc","f1","mcc") for pr,z in(("naive",u),("grouped",v))}))
L=pd.DataFrame(L); L.to_csv("tables/leakage_effect.csv",index=False); print(L.round(3).to_string())

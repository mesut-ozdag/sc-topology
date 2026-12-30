import sys;sys.path.insert(0,"scripts")
from style import *; import pandas as pd,numpy as np,json,textwrap
I=pd.read_csv("data/processed/coded_studies.csv",dtype=str).fillna(""); X=pd.read_csv("data/processed/final_screen.csv",dtype=str).fillna(""); P=json.load(open("data/processed/prisma_stage1.json")); print(P)
raw=pd.read_csv("data/processed/raw_counts.csv"); print(raw)
# ---- Fig 1 PRISMA
# The secondary search is a separate pass over the full merged pool.
S=pd.read_csv("tables/secondary_studies.csv")
ft=pd.read_csv("data/processed/fulltext_audit.csv")
n_unique=P['unique']
vc=X.decision.value_counts()
assert len(I)==vc['include'] and n_unique==4401 and len(X)==2605
assert not set(S.rid) & set(I.rid)
f,a=plt.subplots(figsize=(7.5,6.2))
a.set_xlim(0,100);a.set_ylim(0,100);a.axis("off")
def panel(x,y,w,h,heading,detail,primary=False):
    a.add_patch(mpl.patches.Rectangle((x,y),w,h,fc='#eaf2fc' if primary else '#f8fafc',ec='#4385bf' if primary else '#b4c2cf',lw=.85))
    a.text(x+w/2,y+h*.70,heading,ha='center',va='center',fontsize=8.5,weight='bold',color='#123a61')
    a.text(x+w/2,y+h*.34,detail,ha='center',va='center',fontsize=7.8,linespacing=1.25,color='#25394c')
def arrow(x,y,u,v):
    a.annotate('',(u,v),(x,y),arrowprops=dict(arrowstyle='-|>',mutation_scale=9,color='#496579',lw=1,shrinkA=0,shrinkB=0))
panel(1,84,56,15,'7,972 records retrieved','Scopus 2,151  ·  Web of Science 1,241  ·  arXiv 321\nOpenAlex 2,382 + ACM 207 and IEEE 1,670 by DOI prefix',True)
panel(62,84,37,15,'3,571 removed','Preliminary filters 225\nDuplicates 3,346')
panel(1,66,56,12,'4,401 distinct records','1,796 tagged S5 only  ·  2,605 in the primary screen',True)
panel(62,63,37,17,'157 related reviews','Separate search of all 4,401 records\n121 S5 only  ·  28 secondary\n8 excluded from primary analysis',True)
panel(1,46,56,13,'2,605 screened for primary eligibility','2,315 rule decisions  ·  290 individual readings\nBoth authors checked all decisions')
panel(62,31,37,26,'1,892 excluded','1,633 off topic  ·  221 no graph\n10 price series  ·  10 abstract filter\n9 duplicate reports  ·  8 record type\n1 language filter')
panel(1,27,56,13,'677 primary studies coded','34 secondary records and 2 unreviewed deposits\nset aside at primary screening',True)
panel(1,2,26,18,'40 reference studies','Internal coding check\n15 codes and stream')
panel(31,2,26,18,'100 open texts','50 flagged for the\nfocused audit')
arrow(57,91,62,91);arrow(29,84,29,78);arrow(57,72,62,72);arrow(29,66,29,59);arrow(57,51,62,51);arrow(29,46,29,40);arrow(14,27,14,20);arrow(44,27,44,20)
a.text(62,19,'Audit scope',weight='bold',fontsize=8.5,color='#123a61')
a.text(62,15,'The six reported practices were\nchecked in context. The reference\nset was used to refine the rules.',fontsize=8,va='top',linespacing=1.35)
save(f,"fig01_prisma")
# ---- Fig 2 trend
y=pd.crosstab(I.year.astype(int),I.stream); y=y[y.index<=2026]; order=["A. Code-graph topology","A+B. Hybrid code and interaction","B. Interaction-network topology","C. TDA/higher-order on blockchain","D. TDA on software artefacts"]; col=[C["blue"],C["orange"],C["aqua"],C["yellow"],C["magenta"]]
f,(a,b)=plt.subplots(1,2,figsize=(8,3.1),gridspec_kw=dict(width_ratios=[1.5,1],wspace=.95)); bot=np.zeros(len(y))
for o,c in zip(order,col): a.bar(y.index,y[o],bottom=bot,color=c,width=.72,edgecolor="white",linewidth=1,label=o); bot+=y[o].values
for x,v in zip(y.index,bot): a.text(x,v+3,int(v),ha="center",fontsize=7,color=SUB)
a.set_ylim(0,260); a.set_xticks(y.index[::2]); a.set_ylabel("Included primary studies"); a.set_title("(a) Studies per year and stream"); a.legend(fontsize=6.8,loc="upper left"); a.yaxis.grid(True); a.set_axisbelow(True)
G={"g_CFG":"Control-flow graph","g_AST":"Abstract syntax tree","g_DFG":"Data-flow graph","g_PDG/CPG":"Dependence / property graph","g_Call graph":"Call graph","g_Cross-contract graph":"Cross-contract graph","g_Transaction/account graph":"Transaction / account graph","g_Hypergraph/higher-order":"Hypergraph, motif, simplicial","t_Persistent homology/TDA":"Persistent homology/TDA"}
v=pd.Series({n:I[k].astype(int).sum() for k,n in G.items()}).sort_values(); b.barh(v.index,v.values,color=C["blue"],height=.62); [b.text(x+3,i,int(x),va="center",fontsize=7,color=SUB) for i,x in enumerate(v.values)]; b.set_title("(b) Graph and topology codes",x=-1.0); b.set_xticks([]); b.spines["bottom"].set_visible(False); b.tick_params(length=0)
save(f,"fig02_trends")
# ---- Fig 3 evidence map
V=["Reentrancy","Timestamp","Integer overflow","Access control","Unchecked call","Delegatecall","DoS/gas","Price manipulation/flash loan","Ponzi","Honeypot","Phishing","Rug pull/scam token","Money laundering/illicit"]
M=pd.DataFrame({n:[((I[k]=="1")&(I["v_"+z]=="1")).sum() for z in V] for k,n in G.items()},index=V).T; M.to_csv("tables/evidence_map.csv")
f,a=plt.subplots(figsize=(7.2,3.5)); a.imshow(np.sqrt(M.values),cmap=SEQ,aspect="auto"); mx=np.sqrt(M.values.max())
for i in range(M.shape[0]):
    for j in range(M.shape[1]): z=M.values[i,j]; a.text(j,i,z if z else "–",ha="center",va="center",fontsize=7.3,color="white" if np.sqrt(z)>mx*.55 else (INK if z else "#a8a8a8"))
a.set_xticks(range(len(V))); a.set_xticklabels([{"Price manipulation/flash loan":"Price manipulation","Rug pull/scam token":"Rug pull","Money laundering/illicit":"Laundering / illicit"}.get(z,z) for z in V],rotation=40,ha="right",rotation_mode="anchor",fontsize=7.2); a.set_yticks(range(len(M))); a.set_yticklabels(M.index); a.tick_params(length=0); [s.set_visible(False) for s in a.spines.values()]; a.set_xticks(np.arange(-.5,len(V)),minor=True);a.set_yticks(np.arange(-.5,len(M)),minor=True);a.grid(which="minor",color="white",lw=1.6);a.tick_params(which="minor",length=0)
save(f,"fig03_evidence_map"); print(M)

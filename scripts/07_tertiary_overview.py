"""Which topics do existing reviews on smart-contract security cover? (title/abstract/keywords of S1-S5 secondary studies)"""
import pandas as pd,re
U=pd.read_csv("data/processed/merged_unique.csv",dtype=str).fillna(""); X=pd.read_csv("data/processed/final_screen.csv",dtype=str).fillna("")
T=(U.title+". "+U.abstract+". "+U.keywords).str.lower(); t=U.title.str.lower(); h=lambda s,p:s.map(lambda x:bool(re.search(p,x)))
rev=h(t,r"survey|review|sok\b|systemati[sz]ation|state[- ]of[- ]the[- ]art|taxonomy|mapping study|literature|overview|landscape|roadmap|challenges")
sc=h(t,r"smart[- ]contract|solidity|defi\b|decentrali[sz]ed finance|ethereum|dapp|blockchain|cryptocurr|bitcoin")
sec=h(t,r"vulnerab|secur|attack|audit|bug|defect|fraud|scam|ponzi|phish|illicit|anomal|verification|testing|fuzz|graph|topolog|threat|exploit|analysis tool|detection|laundering")
obj=h(T,r"smart[- ]contract|transaction (network|graph)|on-chain")
S=U[(rev&sc&sec&obj)|U.rid.isin(X[X.decision=="secondary"].rid)].copy()
ts=t.loc[S.index]
foc=h(ts,r"smart[- ]contract|solidity|defi\b|decentrali[sz]ed finance|ethereum|dapp|chaincode")|(h(ts,r"blockchain|cryptocurr|bitcoin|cryptoasset")&h(ts,r"graph|fraud|illicit|anomal|phish|launder|ransomware|data analysis|attack detection"))
S=S[foc&~h(ts,r"health|iot\b|internet of things|supply|e-voting|energy|agricult|smart cit|educat|wsn|telecom|medical|insurance|industr|empirical|chaincode-as")]
S=S[(S.year.astype(float)>=2016)&~S.type.str.contains("software|dataset|registration",case=False)];  # deposits and protocols are not reviews
TT=T.loc[S.index]
C={"code_graph":r"(control|data)[- ]flow graph|syntax tree|code graph|property graph|call graph|program graph|graph[- ]based (representation|vulnerab|smart|detect|learning)|graph representation","gnn":r"graph neural|\bgnns?\b|graph convolution|graph learning","interaction_network":r"transaction (graph|network)|interaction (graph|network)|cross-contract|inter-contract|account graph|money flow|graph analysis","topology_tda":r"topological data|persistent homolog|\btda\b|simplicial|betti|hypergraph|higher-order","datasets":r"dataset|benchmark","leakage":r"leakage|duplicat|data quality|label (noise|quality)|reproducib"}
for k,p in C.items(): S[k]=h(TT,p).astype(int)
S["n_axes"]=(S[["code_graph","gnn"]].max(axis=1)+S.interaction_network+S.topology_tda)
S[["rid","year","title","authors","venue","doi","cited",*C,"n_axes"]].sort_values(["year","rid"]).to_csv("tables/secondary_studies.csv",index=False)
if __name__=="__main__":
    print(len(S),S[list(C)].sum().to_dict(),S.n_axes.value_counts().to_dict(),S.year.value_counts().sort_index().to_dict()); pd.set_option("display.width",250)
    print(S[S.n_axes>=2][["rid","year","title","doi","code_graph","gnn","interaction_network","topology_tda"]].to_string(max_colwidth=120)); print(S[S.topology_tda==1].title.tolist())

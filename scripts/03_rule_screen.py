"""Rule-based first pass: assigns stream hints and a provisional decision to every S1-S4/XR record."""
import pandas as pd,re
D=pd.read_csv("data/processed/merged_unique.csv",dtype=str).fillna("")
X=D[~D.queries.eq("S5")].copy(); T=(X.title+". "+X.abstract+". "+X.keywords).str.lower(); t=X.title.str.lower()
h=lambda s,p:s.str.contains(p,regex=True)
SC=h(T,r"smart[- ]contract|solidity|ethereum contract|evm bytecode|chaincode"); BC=SC|h(T,r"blockchain|ethereum|bitcoin|cryptocurr|defi\b|decentralized finance")
VU=h(T,r"vulnerab|reentran|re-entran|ponzi|phishing|scam|honeypot|exploit|malicious|fraud|\bbugs?\b|defect|attack")
TD=h(T,r"topological data analysis|persistent homology|persistence (diagram|image|landscape|barcode)|betti|simplicial|mapper algorithm|topological deep learning|topological signature|euler characteristic|\btda\b|cell complex|hodge")
HG=h(T,r"hypergraph|higher-order (network|graph|topolog)|motif")
CG=h(T,r"control[- ]flow|data[- ]flow|call graph|property graph|syntax tree|dependence graph|dependency graph|code graph|contract graph|semantic graph|graph neural|graph conv|graph attention|graph embed|graph learning|graph represent|heterogeneous graph|\bcfg|\bast\b|\bgnn|\bgcn")
IN=h(T,r"transaction (graph|network)|interaction (graph|network)|contract interaction|account interaction|network analysis|complex network|inter-contract|cross-contract|call network|money flow|token (transfer )?network|invocation network|trace graph|transaction trace|inter-?contractual")
SW=h(T,r"malware|source code|software (vulnerab|defect|engineer)|control flow graph|program (analysis|graph)|bug detection|vulnerability detection|call graph|binary code")
GN=h(T,r"graph (neural|conv|attention|transformer|embed|learning|contrastive)|\bgnn|\bgcn|\bgat\b|network embedding|transaction graph|graph-based")
X["A"]=(SC&VU&CG).astype(int);X["B"]=((BC&IN&(VU|SC))|(BC&GN&h(T,r"illicit|fraud|phishing|scam|ponzi|launder|anomal|malicious|abnormal"))).astype(int);X["C"]=(BC&(TD|HG)).astype(int);X["D"]=(TD&SW).astype(int)
X["title_hit"]=(h(t,r"vulnerab|reentran|re-entran|ponzi|phishing|scam|honeypot|illicit|launder|anomal|abnormal|bug|defect|exploit|malicious|attack|fraud|topolog|homolog|graph|network")).astype(int)
X["rule"]=["include" if (a+b+c+d)>0 and k else "check" if a+b+c+d>0 else "exclude" for a,b,c,d,k in zip(X.A,X.B,X.C,X.D,X.title_hit)]
X.to_csv("data/processed/rule_screen.csv",index=False); print(X.rule.value_counts(),X[["A","B","C","D"]].sum())

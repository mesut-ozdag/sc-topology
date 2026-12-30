"""Agreement of dictionary codes with the read-and-label sample (40 studies)."""
import pandas as pd
V=pd.read_csv("data/processed/manual_validation_labels.csv").set_index("rid"); I=pd.read_csv("data/processed/coded_studies.csv").set_index("rid").loc[V.index]
m=dict(AST="g_AST",CFG="g_CFG",DFG="g_DFG",CALL="g_Call graph",CROSS="g_Cross-contract graph",TX="g_Transaction/account graph",GNN="m_GNN",LLM="m_Pre-trained/LLM",SEQ="m_Sequence/CNN/RNN DL",ML="m_Classical ML",STATIC="m_Static/symbolic/formal",FUZZ="m_Fuzzing/dynamic",REENT="v_Reentrancy",PHISH="v_Phishing",PONZI="v_Ponzi")
R=[]
for k,c in m.items():
    a,b=V[k]==1,I[c]==1; tp=(a&b).sum(); R.append(dict(code=c,positives=int(a.sum()),precision=tp/max(1,b.sum()),recall=tp/max(1,a.sum()),TP=int(tp),pred=int(b.sum())))
    d=V.index[a!=b]; print(c,"FP",list(V.index[b&~a]),"FN",list(V.index[a&~b]))
R=pd.DataFrame(R); s=I.stream.str.split(".").str[0]; print("stream agreement",(s==V.stream).mean(),[(r,V.stream[r],s[r]) for r in V.index if s[r]!=V.stream[r]])
print("micro P %.3f R %.3f"%(R.TP.sum()/R.pred.sum(),R.TP.sum()/R.positives.sum())); R.to_csv("tables/coding_validation.csv",index=False); print(R.round(2).to_string())

"""Evaluation-practice audit on the open full texts (arXiv). Text after the reference list heading is dropped."""
import re,glob,os,pandas as pd
I=pd.read_csv("data/processed/coded_studies.csv",dtype=str).fillna("").set_index("rid"); R=[]
P={"dedup_mentioned":r"de-?duplicat|(remov|eliminat|filter|discard|exclud)\w*\W+(?:\w+\W+){0,4}(duplicate|redundant|identical|cloned)|near-duplicate|duplicate (contract|sample|code|function|bytecode)",
"group_or_project_split":r"(project|contract|group|family|author|cluster|address)[- ](wise|level|aware|disjoint)\W+(?:\w+\W+){0,2}(split|partition|cross-validation)|grouped (cross|k-fold|split)|leave-one-(project|group)",
"temporal_split":r"(temporal|chronological|time-based|time-aware)(ly)?\W+(?:\w+\W+){0,3}(split|partition|validation|order)|split\w*\W+(?:\w+\W+){0,4}chronolog",
"cross_validation":r"cross[- ]validation","random_split":r"random(ly)?\W+(?:\w+\W+){0,6}(split|divid|partition)|(split|divid|partition)\w*\W+(?:\w+\W+){0,8}random|\b(80|70|60) ?%?\s?[:/]\s?(20|30|10|20)",
"statistical_test":r"wilcoxon|mann[- ]whitney|t-test|mcnemar|p-value|p ?[<=] ?0\.0|cliff.?s delta|friedman|confidence interval","repeated_runs":r"standard deviation|different (random )?seeds|random seeds|(five|ten|three|\d+) (independent )?(runs|repetitions|times and)",
"ablation":r"ablation","mcc_or_auprc":r"matthews|\bmcc\b|auprc|pr-auc|area under the precision","size_control":r"(control\w*|adjust\w*|account\w*|match\w*)\W+(?:\w+\W+){0,5}(size|length|lines of code|loc|complexity)\b|size[- ]match|only (loc|size)\b|loc baseline",
"artifact_link":r"github\.com/|zenodo\.org|figshare|4open\.science|huggingface\.co/","tool_labels":r"label\w*\W+(?:\w+\W+){0,14}(slither|mythril|oyente|smartcheck|securify|osiris|honeybadger|tools)","manual_labels":r"manual(ly)?\W+(?:\w+\W+){0,6}(label|annotat|inspect|verif|audit|check)",
"ds_SmartBugs":r"smartbugs","ds_SolidiFI":r"solidifi","ds_ESC":r"\besc\b|vntchain","ds_Etherscan":r"etherscan","ds_DAppSCAN":r"dappscan","ds_Web3Bugs":r"web3bugs","ds_DeFiHackLabs":r"defihacklabs","ds_XBlock":r"xblock","ds_Elliptic":r"elliptic(\+\+)? (data|bitcoin|dataset)","persistent_homology":r"persistent homolog|betti number|topological data analysis","cyclomatic":r"cyclomatic|mccabe"}
for f in sorted(glob.glob("data/interim/fulltext/*.txt")):
    rid=os.path.basename(f)[:-4]; t=open(f,errors="ignore").read(); m=[x.start() for x in re.finditer(r"\n\s*(references|bibliography)\s*\n",t,re.I)]
    b=t[:m[-1]] if m and m[-1]>len(t)*.35 else t; b=re.sub(r"-\n","",b); b=re.sub(r"\s+"," ",b).lower()
    if len(b)<8000: continue
    r={"rid":rid,"stream":I.stream.get(rid,""),"year":I.year.get(rid,""),"learning":int(I.loc[rid,[c for c in I if c in("m_GNN","m_Pre-trained/LLM","m_Sequence/CNN/RNN DL","m_Classical ML")]].astype(int).sum()>0),"chars":len(b)}
    r.update({k:int(bool(re.search(p,b))) for k,p in P.items()}); R.append(r)
D=pd.DataFrame(R); D.to_csv("data/processed/fulltext_audit.csv",index=False); L=D[D.learning==1]
print(len(D),"full texts;",len(L),"learning-based"); T=pd.DataFrame({"all_n":D[list(P)].sum(),"all_pct":100*D[list(P)].mean(),"learning_n":L[list(P)].sum(),"learning_pct":100*L[list(P)].mean()}); T.to_csv("tables/fulltext_audit.csv"); print(T.round(1).to_string())

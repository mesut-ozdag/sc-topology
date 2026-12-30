"""Dictionary-based coding of included studies from title + abstract + author keywords."""
import pandas as pd,re,json
X=pd.read_csv("data/processed/final_screen.csv",dtype=str).fillna(""); I=X[X.decision=="include"].copy()
AB=I.abstract.str.replace(r"(?s)(?:©|\(c\) ?(?:19|20)\d\d|copyright ©).*$","",regex=True)  # publisher notices ("Permissions link", ...) are not content
T=(I.title+". "+AB+". "+I.keywords).str.lower(); h=lambda p:T.map(lambda x:bool(re.search(p,x)))
G={"AST":r"syntax tree|\basts?\b|syntax graph","CFG":r"control[- ]flow|\bcfgs?\b","DFG":r"data[- ]flow|\bdfgs?\b","PDG/CPG":r"property graph|dependenc[ey] graph|\bcpgs?\b|\bpdgs?\b","Call graph":r"call(ing)? graph|function call|invocation graph|call relation","Heterogeneous/semantic code graph":r"(heterogeneous|semantic|contract|code|joint|unified)[- a-z]{0,25}graph(?!code)","Cross-contract graph":r"cross-contract|inter-contract|inter-contractual|contract interaction|interactive scenario|cross-dapp|cross-chain control","Transaction/account graph":r"transaction[- a-z]{0,20}(graph|network|subgraph|topolog)|account[- a-z]{0,20}(graph|network|interaction)|money flow|token[- a-z]{0,15}network|ego[- ]?(graph|net)|fund flow","Temporal/dynamic graph":r"(temporal|dynamic|evolving|time-varying)[- a-z]{0,25}(graph|network|subgraph)","Hypergraph/higher-order":r"hypergraph|hyperedge|higher-order|high-order|motif|simplicial"}
P={"Persistent homology/TDA":r"persistent homolog|topological data analysis|persistence (diagram|image|landscape|barcode)|\btda\b|\bbetti\b|zigzag|multipersistence","Mapper":r"\bmapper\b","Graphlets/motifs":r"graphlet|motif","Simplicial/cell complex learning":r"simplicial|cell complex","Hypergraph learning":r"hypergraph|hyperedge"}
M={"GNN":r"graph (neural|conv|attention|isomorphism|transformer|autoencoder|contrastive)|gated graph|\bgnns?\b|\bgcns?\b|\bgat\b|graphsage|graph learning|\bggnn|\bhgt\b|graph representation","Pre-trained/LLM":r"large language model|\bllms?\b|bert\b|codet5|\bgpt|pre-?trained|codellama","Sequence/CNN/RNN DL":r"lstm|\bcnn\b|convolutional neural|\bgru\b|transformer|recurrent|textcnn","Classical ML":r"random forest|xgboost|\bsvm\b|support vector|decision tree|k-nearest|gradient boost|lightgbm|logistic","Static/symbolic/formal":r"static analy|symbolic execution|formal verif|taint|datalog|model check|abstract interpret|static analysis","Fuzzing/dynamic":r"fuzz|dynamic analy|runtime (monitor|verif|protect|detect)"}
V={"Reentrancy":r"reentran|re-entran","Timestamp":r"timestamp","Integer overflow":r"overflow|underflow|arithmetic","Access control":r"access control|permission(?!less|ed)|tx\.origin|unprotected","Delegatecall":r"delegate ?call","Unchecked call":r"unchecked|unhandled exception|mishandled exception|external call","DoS/gas":r"denial[- ]of[- ]service|infinite loop|out-of-gas|gas (vulnerab|consum)|\bdos\b","Front-running/TOD":r"front-?running|transaction[- ]order|\btod\b|\bmev\b","Price manipulation/flash loan":r"price manipulation|flash ?loan","Ponzi":r"ponzi","Phishing":r"phish","Rug pull/scam token":r"rug ?pull|scam token","Honeypot":r"honeypot","Money laundering/illicit":r"launder|illicit|ransomware|mixing service"}
D={"SmartBugs":r"smartbugs","SolidiFI":r"solidifi","ESC/VSC (Zhuang/Liu)":r"\besc\b|\bvsc\b|vntchain|\bvnt\b","Etherscan (self-collected)":r"etherscan","SWC/DASP":r"\bswc\b|\bdasp\b","Elliptic":r"elliptic (data|bitcoin|transaction|\+\+)|elliptic\b(?! curve)","BitcoinHeist":r"bitcoin ?heist","DAppSCAN":r"dappscan","Web3Bugs/DeFiHackLabs":r"web3bugs|defihacklabs"}
Q={"deduplication/leakage":r"duplicat|leak-?free|leakage|data overlap|train.?test overlap","cross-dataset/generalisation":r"cross-dataset|generali[sz]|unseen","class imbalance":r"imbalance","explainability":r"explain|interpretab","robustness/adversarial":r"adversar|obfusc","code/data released":r"open-?source|publicly available|github|code is available|we release"}
for pre,d in(("g_",G),("t_",P),("m_",M),("v_",V),("d_",D),("q_",Q)):
    for k,p in d.items(): I[pre+k]=h(p).astype(int)
code=h(r"smart[- ]contract|solidity|bytecode|chaincode")&(I[["g_AST","g_CFG","g_DFG","g_PDG/CPG","g_Call graph","g_Heterogeneous/semantic code graph","g_Cross-contract graph"]].sum(axis=1)>0)
net=(I["g_Transaction/account graph"]==1)|(h(r"phishing|launder|illicit|bitcoin")&h(r"graph|network"))
tda=(I["t_Persistent homology/TDA"]|I["t_Mapper"]|I["t_Simplicial/cell complex learning"]|I["t_Hypergraph learning"]).astype(bool); bc=h(r"blockchain|ethereum|bitcoin|crypto|smart[- ]contract|defi\b")
def s(c,n,t,b,v):
    if t and not b: return "D. TDA on software artefacts"
    if t: return "C. TDA/higher-order on blockchain"
    if c and n: return "A+B. Hybrid code and interaction"
    return "A. Code-graph topology" if c else "B. Interaction-network topology" if (n or not v) else "A. Code-graph topology"
I["stream"]=[s(*z) for z in zip(code,net,tda,bc,h(r'smart[- ]contract|solidity|bytecode|chaincode|dapp|decentrali[sz]ed app'))]
I.loc[I.rid.isin(["R0019","R0028","R0108"]),"stream"]="D. TDA on software artefacts"
I.loc[I.rid.isin(["R0019","R0028","R0108"]),"t_Graphlets/motifs"]=1
I.loc[I.stream.str[:2].isin(["B.","C."]),["v_Timestamp"]]=0 # there "timestamp" names an edge attribute, not the vulnerability
I.loc[I.stream.str.startswith("B"),"g_Transaction/account graph"]=1 # stream B is defined by this object
num=lambda p:T.map(lambda x:max([float(a) for m in re.finditer(p,x) for a in m.groups() if a and 40<float(a)<=100],default=None))
I["rep_F1"]=num(r"f1[- ]?(?:scores?|measure|value)?s?[^.%]{0,40}?(\d{2}(?:\.\d+)?)\s?%"); I["rep_acc"]=num(r"accuracy[^.%]{0,40}?(\d{2}(?:\.\d+)?)\s?%|(\d{2}(?:\.\d+)?)\s?%\s(?:average )?accuracy")
I.drop(columns=["nt","title_hit"]).to_csv("data/processed/coded_studies.csv",index=False)
if __name__=="__main__":
    print(I.stream.value_counts()); print(pd.crosstab(I.year,I.stream)); 
    for pre in("g_","t_","m_","v_","d_","q_"): print(I[[c for c in I if c.startswith(pre)]].sum().sort_values(ascending=False).to_dict())
    print(I.rep_F1.describe(),I.rep_acc.describe()); print(I[I.stream.str.startswith(("C","D"))][["rid","year","title"]].to_string(max_colwidth=100))

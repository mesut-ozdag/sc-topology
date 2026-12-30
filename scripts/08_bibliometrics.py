"""Descriptive bibliometrics of the included corpus."""
import pandas as pd,re,itertools,json
from collections import Counter
I=pd.read_csv("data/processed/coded_studies.csv",dtype=str).fillna(""); I["cited"]=pd.to_numeric(I.cited,errors="coerce")
v=I.venue.str.strip().str.replace(r"^(\d{4}\s+)?","",regex=True).str.title().str.replace("&Amp;","&").str.replace(" And "," and ").str.replace(" Of "," of ").str.replace(" On "," on ")
def norm(x):
    l=x.lower()
    if "lecture notes in" in l: return "Lecture Notes in Computer Science (and sister series)"
    if "arxiv" in l: return "arXiv (preprint)"
    if "ieee access" in l: return "IEEE Access"
    if "information forensics" in l: return "IEEE Trans. Information Forensics and Security"
    if "software engineering" in l and "transactions" in l and "acm" not in l: return "IEEE Trans. Software Engineering"
    return x
I["venue_n"]=v.map(norm).str.replace(r"\b(Ieee|Acm|Ijcai|Icse)\b",lambda m:m.group(0).upper(),regex=True).str.replace(" In "," in ").str.replace(" With "," with "); V=I[I.venue_n!=""].venue_n.value_counts(); V.head(40).to_csv("tables/venues.csv")
C=Counter()
for x in I.countries: C.update({c.strip() for c in re.split(r"[;|,]",x) if c.strip()})
MAP={"CN":"China","US":"United States","IN":"India","GB":"United Kingdom","AU":"Australia","SG":"Singapore","CA":"Canada","JP":"Japan","KR":"South Korea","IT":"Italy","HK":"Hong Kong","SA":"Saudi Arabia","VN":"Vietnam","DE":"Germany","FR":"France","TW":"Taiwan"}
C2=Counter(); 
for k,n in C.items(): C2[MAP.get(k,k)]+=n
pd.Series(C2).sort_values(ascending=False).to_csv("tables/countries.csv")
syn={"smart contracts":"smart contract","graph neural networks":"graph neural network","graph neural network (gnn)":"graph neural network","graph neural networks (gnns)":"graph neural network","blockchains":"blockchain","vulnerabilities detection":"vulnerability detection","smart contract vulnerabilities":"smart contract vulnerability","large language models":"large language model","block-chain":"blockchain","control flow graphs":"control flow graph","ponzi schemes":"ponzi scheme","vulnerabilities":"vulnerability","large language models (llms)":"large language model"}
K=[{syn.get(k.strip().lower(),k.strip().lower()) for k in re.split(r";",x) if 2<len(k.strip())<45} for x in I.keywords]; F=Counter(k for s in K for k in s)
pd.Series(F).sort_values(ascending=False).head(60).to_csv("tables/keywords.csv"); top=[k for k,_ in F.most_common(28)]
co=Counter(tuple(sorted(p)) for s in K for p in itertools.combinations([k for k in s if k in top],2)); pd.DataFrame([(a,b,n) for (a,b),n in co.items()],columns=["a","b","n"]).sort_values("n",ascending=False).to_csv("tables/keyword_cooccurrence.csv",index=False)
pd.crosstab(I.year,I.stream).to_csv("tables/year_stream.csv"); I.sort_values("cited",ascending=False).head(40)[["rid","year","title","venue_n","cited","doi","stream"]].to_csv("tables/top_cited.csv",index=False)
print(V.head(14)); print(pd.Series(C2).sort_values(ascending=False).head(14)); print((I.countries=="").sum()); print(F.most_common(30)); print(pd.read_csv("tables/top_cited.csv").to_string(max_colwidth=95)); print(I.type.value_counts().head(12))

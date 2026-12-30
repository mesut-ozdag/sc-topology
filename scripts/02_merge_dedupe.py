"""Merge the Scopus, WoS, OpenAlex, arXiv, ACM and IEEE records; deduplicate by DOI and fuzzy title."""
import pandas as pd,re,json,unicodedata,os
from rapidfuzz import process,fuzz
R=[]
def norm(t):
    t=unicodedata.normalize("NFKD",str(t)).encode("ascii","ignore").decode().lower(); t=re.sub(r"<[^>]+>","",t); return re.sub(r"[^a-z0-9]+"," ",t).strip()
cl=lambda x:"" if pd.isna(x) else str(x)
for i in range(1,6):
    d=pd.read_csv(f"data/raw/scopus/scopus_S{i}.csv",dtype=str)
    for r in d.to_dict("records"): R.append(dict(db="Scopus",query=f"S{i}",title=cl(r["Title"]),year=r["Year"],doi=cl(r["DOI"]).lower(),authors=cl(r["Authors"]),venue=cl(r["Source title"]),type=cl(r["Document Type"]),cited=cl(r["Cited by"]),abstract=cl(r["Abstract"]),keywords=cl(r["Author Keywords"]),ident=cl(r["EID"]),pages=cl(r["Page start"])+"-"+cl(r["Page end"]),volume=cl(r["Volume"]),issue=cl(r["Issue"])))
    d=pd.read_excel(f"data/raw/wos/wos_S{i}.xls",dtype=str)
    for r in d.to_dict("records"): R.append(dict(db="WoS",query=f"S{i}",title=cl(r["Article Title"]),year=r["Publication Year"],doi=cl(r["DOI"]).lower(),authors=cl(r["Author Full Names"]),venue=cl(r["Source Title"]),type=cl(r["Document Type"]),cited=cl(r["Times Cited, All Databases"]),abstract=cl(r["Abstract"]),keywords=cl(r["Author Keywords"]),ident=cl(r["UT (Unique WOS ID)"]),pages=cl(r["Start Page"])+"-"+cl(r["End Page"]),volume=cl(r["Volume"]),issue=cl(r["Issue"]),addresses=cl(r["Addresses"])))
for f in ["openalex","arxiv","acm_crossref","ieee_crossref"]:
    p=f"data/raw/open/{f}.csv"
    if os.path.exists(p):
        for r in pd.read_csv(p,dtype=str).to_dict("records"): R.append({k:cl(v) for k,v in r.items() if k!="refs"})
D=pd.DataFrame(R).fillna(""); D["nt"]=D.title.map(norm)
D["doi"]=D.doi.str.replace("https://doi.org/","").str.strip()
raw=D.groupby(["db","query"]).size().unstack(fill_value=0); raw["total"]=raw.sum(axis=1); print(raw); raw.to_csv("data/processed/raw_counts.csv")
# conference-review (proceedings front matter) removed as non-papers before dedupe
ed=D.type.str.contains("Conference review|Editorial|Retract|Erratum|Letter|erratum|paratext|retraction|Correction",regex=True)|D.get("retracted","").eq("True")|(D.nt.str.len()<8)
print("front matter/retracted/no title:",ed.sum()); stats={"raw":len(D),"nonpaper":int(ed.sum())}; D=D[~ed].reset_index(drop=True)
# union-find
P=list(range(len(D)))
def fd(x):
    while P[x]!=x: P[x]=P[P[x]]; x=P[x]
    return x
def un(a,b): P[fd(a)]=fd(b)
for key in ["doi","nt"]:
    s={}
    for i,k in enumerate(D[key]):
        if k: 
            if k in s: un(i,s[k])
            else: s[k]=i
T=sorted(set(D.nt)); first={}
for i,k in enumerate(D.nt): first.setdefault(k,i)
from collections import defaultdict
B=defaultdict(list)
for t in T:
    for w in set(sorted(t.split(),key=len)[-3:]): B[w].append(t)
nf=0
for w,ts in B.items():
    for i in range(len(ts)):
        for j,sc,_ in [] if i+1>=len(ts) else process.extract(ts[i],ts[i+1:],scorer=fuzz.ratio,score_cutoff=95,limit=20):
            if re.findall(r"\d+",ts[i])==re.findall(r"\d+",j): un(first[ts[i]],first[j]); nf+=1
D["g"]=[fd(i) for i in range(len(D))]
pr={"Scopus":0,"WoS":1,"ACM":2,"IEEE":2,"OpenAlex":3,"arXiv":4}; D["pr"]=D.db.map(pr); D=D.sort_values(["g","pr"])
out=[]
for g,x in D.groupby("g",sort=False):
    b=x.iloc[0].to_dict()
    for c in ["doi","abstract","keywords","venue","countries","addresses","pages","volume","issue"]:
        if c in x and not b.get(c): b[c]=next((v for v in x[c] if v),"")
    b["dbs"]=";".join(sorted(set(x.db))); b["queries"]=";".join(sorted(set(q for q in x["query"] if q!="XR"))) or "XR"
    b["has_arxiv"]=next((v for v,d in zip(x.ident,x.db) if d=="arXiv"),""); b["has_openalex"]=next((v for v,d in zip(x.ident,x.db) if d in("OpenAlex","ACM","IEEE")),"")
    c=pd.to_numeric(x.cited,errors="coerce").max(); b["cited"]=0 if pd.isna(c) else int(c); b["year"]=int(float(pd.to_numeric(x.year.iloc[0],errors="coerce"))); out.append(b)
O=pd.DataFrame(out).drop(columns=["g","pr","db","query","retracted","lang"],errors="ignore").sort_values(["year","nt"]).reset_index(drop=True); 
REG="data/processed/id_registry.csv"  # stable record identifiers across re-runs
reg=dict(zip(*[pd.read_csv(REG,dtype=str).fillna("")[c] for c in("nt","rid")])) if os.path.exists(REG) else {}
used=set(reg.values()); n=0; ids=[]
for t in O.nt:
    if t not in reg:
        n+=1
        while f"N{n:04d}" in used: n+=1
        reg[t]=f"N{n:04d}"; used.add(reg[t])
    ids.append(reg[t])
pd.DataFrame({"rid":list(reg.values()),"nt":list(reg)}).to_csv(REG,index=False); O.insert(0,"rid",ids)
stats.update(after_nonpaper=len(D),unique=len(O),dups=len(D)-len(O)); json.dump(stats,open("data/processed/prisma_stage1.json","w")); O.to_csv("data/processed/merged_unique.csv",index=False); print(stats)
print(O.queries.map(lambda q:"S5only" if q=="S5" else "XR" if q=="XR" else "S1-4").value_counts()); print(O.dbs.value_counts().head(12)); print("noabs",(O.abstract=="").sum())

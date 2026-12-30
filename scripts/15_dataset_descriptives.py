"""Descriptive table for all public datasets, including those that cannot be compiled to one contract = one label."""
import pandas as pd,glob,re,os,json,csv
from collections import Counter
D="datasets/"; f=lambda p:sorted(glob.glob(D+p,recursive=True)); loc=lambda p:sum(1 for l in open(p,errors="ignore") if l.strip() and not l.strip().startswith(("//","*","/*")))
import statistics as st
rows=[]
def add(n,**k): rows.append(dict(dataset=n,**k))
c=f("smartbugs-curated/dataset/*/*.sol"); add("SmartBugs Curated",files=len(c),classes=len({x.split("/")[-2] for x in c}),median_loc=st.median(map(loc,c)))
s=f("SolidiFI-benchmark/buggy_contracts/*/*.sol"); add("SolidiFI",files=len(s),classes=len({x.split("/")[-2] for x in s}),median_loc=st.median(map(loc,s)))
h=f("HoneyBadger/datasets/source_code/*/*.sol"); add("HoneyBadger",files=len(h),classes=len({x.split("/")[-2] for x in h}),median_loc=st.median(map(loc,h)))
p=f("ethereum-ponzi/solidity/**/*.sol"); add("Ponzi (Bartoletti)",files=len(p),classes=1,median_loc=st.median(map(loc,p)))
w=f("smartbugs-wild/contracts/*.sol"); add("SmartBugs Wild",files=len(w),classes=0,median_loc=st.median(map(loc,w[::25])))
H=Counter(x.split("/")[-2] for x in h); L=Counter()
b=[x for x in open(D+"Web3Bugs/results/bugs.csv",errors="ignore")]; W=[r for r in csv.reader(b,skipinitialspace=True)][1:]; lab=Counter(r[2].strip() for r in W if len(r)>3); add("Web3Bugs",files=len(W),classes=len(lab))
e=f("DeFiHackLabs/src/test/**/*_exp.sol"); add("DeFiHackLabs",files=len(e)); y=Counter(re.search(r"/(\d{4})-\d\d/",x).group(1) for x in e if re.search(r"/(\d{4})-\d\d/",x))
add("SWC registry",files=len(f("SWC-registry/entries/docs/SWC-*.md")),classes=len(f("SWC-registry/entries/docs/SWC-*.md")))
x=pd.read_parquet("data/processed/bytecode_dappscan.parquet"); add("DAppSCAN (labelled bytecode)",files=len(x),classes=x.label.str.split(";").explode().replace("",None).nunique())
T=pd.DataFrame(rows); T.to_csv("tables/dataset_descriptives.csv",index=False); print(T.to_string()); print("web3bugs",Counter(k.split("-")[0][:2] for k in lab.elements()),lab.most_common(12)); print("defihacklabs",dict(y)); pd.Series(y).sort_index().to_csv("tables/defihacklabs_years.csv"); pd.Series(lab).sort_values(ascending=False).to_csv("tables/web3bugs_labels.csv")
root=Counter()
for q in e:
    t=open(q,errors="ignore").read().lower(); root["reentran"]+="reentran" in t; root["price manip"]+=bool(re.search("price manip|manipulat",t)); root["access"]+=bool(re.search("access control|permission|unprotected",t)); root["flash"]+=bool(re.search("flash ?loan",t))
print(root); print("honeypots",H); 
A=pd.read_parquet("data/processed/features_dappscan.parquet"); z=A.label.str.split(";").explode(); print(z[z!=""].value_counts().to_dict(),(A.label!="").sum(),A.group.nunique())

"""Compile every source dataset to runtime bytecode (contract choice: annotated line > verified Etherscan name > largest runtime code) and collect labels."""
import re,os,glob,json,csv,random,subprocess,sys,tarfile,io
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
V=sorted((tuple(map(int,f.split("-")[-1].split("."))) for f in glob.glob("tools/solc/solc-*")))
def pick(src,hint=None):
    c=[]
    if hint:
        m=re.match(r"v?(\d+)\.(\d+)\.(\d+)",hint)
        if m: h=tuple(map(int,m.groups())); c.append(h if h in V else min((v for v in V if v[:2]==h[:2] and v>=h),default=V[0]))
    for m in re.finditer(r"pragma\s+solidity\s*([^;]+);",src):
        n=re.findall(r"([\^><=~]*)\s*(\d+)\.(\d+)\.(\d+)",m.group(1))
        if n:
            op,a,b,d=n[0]; t=(int(a),int(b),int(d)); same=[v for v in V if v[:2]==t[:2] and v>=t]
            if op in("","=") and t in V: c.append(t)
            elif same: c+= [same[-1],same[0]]
    c+=[(0,4,26),(0,4,18),(0,4,11),(0,5,17)]; o=[]
    for x in c:
        if x not in o: o.append(x)
    return o[:5]
def spans(src):
    """(name, parents, start, end) of every contract definition; brace matching after blanking comments/strings of equal length."""
    b=re.sub(r"//[^\n]*|/\*.*?\*/|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'",lambda m:re.sub(r"[^\n]"," ",m.group(0)),src,flags=re.S); o=[]
    for m in re.finditer(r"\b(?:contract|library|interface)\s+(\w+)\s*(?:is\s+([^{]+))?\{",b):
        d=1;i=m.end()
        while i<len(b) and d: d+=(b[i]=="{")-(b[i]=="}"); i+=1
        o.append((m.group(1),re.findall(r"\w+",re.sub(r"\([^)]*\)","",m.group(2) or "")),m.start(),i))
    return o
def choose(it,src,C):
    """Pick the contract the label refers to; returns (name, rule)."""
    big=max(C,key=lambda x:len(C[x])); S=spans(src)
    if it["ds"]=="curated":
        y=[m.start() for m in re.finditer(r"<yes>",src)]; n={a:sum(s<=q<=e for q in y) for a,_,s,e in S}; w=[a for a in sorted(n,key=lambda a:-n[a]) if n[a]]
        for a in w[:1]:
            if a in C: return a,"annotated"
            kids=[k for k,ps,_,_ in S if a in ps and k in C]
            if kids: return max(kids,key=lambda x:len(C[x])),"annotated-child"
        for a in w[1:]:
            if a in C: return a,"annotated"
    if it.get("name") in C: return it["name"],"verified-name"
    return big,"largest"
def comp(it):
    try: src=open(it["path"],errors="ignore").read()
    except OSError: return {**it,"ok":0}
    for v in pick(src,it.get("hint")):
        try: r=subprocess.run([f"tools/solc/solc-{'.'.join(map(str,v))}","--combined-json","bin-runtime",it["path"]],capture_output=True,text=True,timeout=40)
        except (subprocess.TimeoutExpired,OSError): continue
        if r.returncode or not r.stdout.strip(): continue
        try: C=json.loads(r.stdout[r.stdout.index("{"):])["contracts"]
        except Exception: continue
        C={k.split(":")[-1]:c["bin-runtime"] for k,c in C.items() if c.get("bin-runtime")}
        if not C: continue
        k,rule=choose(it,src,C)
        return {**it,"ok":1,"solc":".".join(map(str,v)),"contract":k,"rule":rule,"largest":k==max(C,key=lambda x:len(C[x])),"n_contracts":len(C),"code":C[k],"loc":src.count("\n")+1}
    return {**it,"ok":0}
def items(ds):
    L=[]; t=tarfile.open("datasets/smartbugs-wild/contracts.csv.tar.gz"); M=pd.read_csv(t.extractfile(t.getmembers()[-1])).drop_duplicates("address").set_index("address")
    if ds=="curated":
        ver={r["file"]:r["compiled version"] for r in csv.DictReader(open("datasets/smartbugs-curated/versions.csv"))}
        for p in sorted(glob.glob("datasets/smartbugs-curated/dataset/*/*.sol")): L.append(dict(ds=ds,id="/".join(p.split("/")[-2:]),path=p,label=p.split("/")[-2],group=os.path.basename(p),hint=ver.get(p.split("smartbugs-curated/")[1])))
    if ds=="solidifi":
        for p in sorted(glob.glob("datasets/SolidiFI-benchmark/buggy_contracts/*/*.sol")): L.append(dict(ds=ds,id="/".join(p.split("/")[-2:]),path=p,label=p.split("/")[-2],group=re.findall(r"\d+",os.path.basename(p))[0]))
    if ds=="honeypot":
        for p in sorted(glob.glob("datasets/HoneyBadger/datasets/source_code/*/*.sol")): L.append(dict(ds=ds,id=os.path.basename(p)[:-4],path=p,label=p.split("/")[-2],group="",name=str(M.name.get(os.path.basename(p)[:-4],"") if "name" not in M else M["name"].get(os.path.basename(p)[:-4],""))))
    if ds=="ponzi":
        PN=dict(l.strip().split(",")[:2] for l in open("datasets/ethereum-ponzi/ponzi-addresses.csv") if l.count(",")>=1)
        for p in sorted(glob.glob("datasets/ethereum-ponzi/solidity/*.sol")): L.append(dict(ds=ds,id=os.path.basename(p)[:-4],path=p,label="ponzi",group="",name=PN.get(os.path.basename(p)[:-4],"")))
    if ds=="wild":
        A=sorted(f[:-4] for f in os.listdir("datasets/smartbugs-wild/contracts") if f.endswith(".sol")); random.Random(2026).shuffle(A)
        for a in A[:int(os.environ.get("NWILD","6000"))]: L.append(dict(ds=ds,id=a,path=f"datasets/smartbugs-wild/contracts/{a}.sol",label="",group="",name=str(M["name"].get(a,"")),hint=str(M.compiler_version.get(a,"")),created=str(M.creation_date.get(a,""))[:10],ntx=int(M.nb_transaction.get(a,0))))
    return L
if __name__=="__main__":
    ds=sys.argv[1]; L=items(ds)
    with ThreadPoolExecutor(4) as p: R=list(p.map(comp,L))
    pd.DataFrame(R).to_parquet(f"data/processed/bytecode_{ds}.parquet"); print(ds,len(R),sum(r["ok"] for r in R),flush=True)

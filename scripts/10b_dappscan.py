"""DAppSCAN-bytecode: main contract per compiled file + audit-derived SWC labels; group = audited project."""
import json,glob,os,re,pandas as pd
B="datasets/DAppSCAN/DAppSCAN-bytecode/"; L={}
for f in glob.glob(B+"SWCbytecode/**/*.json",recursive=True):
    d=json.load(open(f)); L[f[len(B+"SWCbytecode/"):]]=sorted({re.match(r"SWC-\d+",s["category"]).group() for s in d.get("SWCs",[]) if re.match(r"SWC-\d+",s["category"])})
R=[];miss=0
for f in glob.glob(B+"bytecode/**/*.json",recursive=True):
    k=f[len(B+"bytecode/"):]
    try: d=json.load(open(f))
    except Exception: continue
    if "contracts" not in d: miss+=1; continue
    C={a.split(":")[-1]:c.get("bin-runtime") or "" for a,c in d["contracts"].items()}; n=os.path.basename(f)[:-5]
    c=C.get(n) or (max(C.values(),key=len) if C else "")
    if len(c)<40: miss+=1; continue
    R.append(dict(ds="dappscan",id=k,label=";".join(L.get(k,[])),group=k.split("/")[0],code=c,ok=1,solc=d.get("version","")[:6],n_contracts=len(C)))
D=pd.DataFrame(R); D.to_parquet("data/processed/bytecode_dappscan.parquet"); print(len(D),"abstract/interface skipped",miss,"labelled files",len(L),"matched",(D.label!="").sum(),"projects",D.group.nunique()); print(D.label.str.split(";").explode().value_counts().head(20))

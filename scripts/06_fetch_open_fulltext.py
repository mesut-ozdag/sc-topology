"""Locate arXiv versions of included studies (title match) and download the open PDFs politely (one request per 3 s)."""
import re,time,os,subprocess,requests,pandas as pd,xml.etree.ElementTree as ET
I=pd.read_csv("data/processed/coded_studies.csv",dtype=str).fillna(""); K=pd.read_csv("data/interim/arxiv_fulltext_ids.csv",dtype=str); ids=dict(zip(K.rid,K.arxiv)); n=lambda t:re.sub(r"[^a-z0-9]","",t.lower())
L=[r for r in I.itertuples() if r.rid not in ids]; N="{http://www.w3.org/2005/Atom}"; UA={"User-Agent":"literature-review-script/1.0"}
def get(u,**k):
    for a in range(4):
        time.sleep(3)
        try:
            r=requests.get(u,headers=UA,timeout=60,**k)
            if r.status_code==200: return r
            print("HTTP",r.status_code,flush=True)
        except requests.RequestException as e: print(repr(e)[:100],flush=True)
        time.sleep(10*(a+1))
def dl(rid,a):
    p=f"data/interim/fulltext/{rid}.pdf"; t=p[:-3]+"txt"
    if os.path.exists(t): return
    r=get(f"https://export.arxiv.org/pdf/{a}")
    if r is not None and r.content[:4]==b"%PDF": open(p,"wb").write(r.content); subprocess.run(["pdftotext","-q",p,t],timeout=60); os.remove(p)
for k in range(0,len(L),8):
    B=L[k:k+8]; q=" OR ".join('ti:"%s"'%" ".join(re.sub(r"[^A-Za-z0-9 ]"," ",r.title).split()[:9]) for r in B)
    r=get("https://export.arxiv.org/api/query",params=dict(search_query=q,max_results=40))
    if r is None: continue
    M={n(e.find(N+"title").text):re.search(r"\d{4}\.\d{4,5}",e.find(N+"id").text) for e in ET.fromstring(r.content).iter(N+"entry") if e.find(N+"title") is not None}
    for x in B:
        h=M.get(n(x.title)); 
        if h: ids[x.rid]=h.group(0)
print("arXiv versions",len(ids),flush=True); pd.DataFrame(ids.items(),columns=["rid","arxiv"]).to_csv("data/interim/arxiv_fulltext_ids.csv",index=False)
for a,b in ids.items(): dl(a,b)
print("done",len([f for f in os.listdir("data/interim/fulltext") if f.endswith("txt")]))

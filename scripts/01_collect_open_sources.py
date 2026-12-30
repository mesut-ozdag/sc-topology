"""Collect records from OpenAlex and arXiv. usage: 01_collect_open_sources.py openalex|arxiv
ACM and IEEE content is covered by 01b_acm_ieee_supplement.py (OpenAlex records restricted to DOI prefixes)."""
import re,json,time,sys,csv,os,urllib.parse as U,xml.etree.ElementTree as ET,requests
S=json.load(open("scripts/search_strings.json")); S.pop("GAP",None)
OUT="data/raw/open"; os.makedirs(OUT,exist_ok=True); ses=requests.Session()
EX={"topolog*":"topology OR topological","vulnerab*":"vulnerability OR vulnerabilities OR vulnerable","cryptocurrenc*":"cryptocurrency OR cryptocurrencies","taxonom*":"taxonomy OR taxonomies"}
def oa(s):
    for a,b in EX.items(): s=re.sub(r'(?<![\w" -])'+re.escape(a),b,s)
    return s.replace('vulnerabilit*"','vulnerability"').replace("*","")
def get(u,**k):
    r=None
    for i in range(10):
        time.sleep(1.5)
        try:
            r=ses.get(u,timeout=40,**k)
            if r.status_code==200: return r
        except requests.RequestException: pass
        if r is not None and r.status_code!=200: print(r.status_code,r.text[:160],flush=True)
        time.sleep(1+i if 'crossref' not in u else 25)
    raise SystemExit("failed "+u[:150])
def row(w,q,src):
    a=w.get("abstract_inverted_index") or {}; ab=" ".join(k for _,k in sorted((i,k) for k,v in a.items() for i in v))
    s=((w.get("primary_location") or {}).get("source") or {})
    return dict(db=src,query=q,title=w.get("title") or "",year=w.get("publication_year"),doi=(w.get("doi") or "").replace("https://doi.org/","").lower(),authors="; ".join(x["author"]["display_name"] or "" for x in w["authorships"][:30]),venue=s.get("display_name") or "",type=w.get("type"),cited=w.get("cited_by_count"),abstract=ab,lang=w.get("language"),ident=w["id"],refs="; ".join(x.split("/")[-1] for x in w.get("referenced_works",[])),countries="; ".join(sorted({c for x in w["authorships"] for c in x.get("countries",[])})),retracted=w.get("is_retracted"))
SEL="id,title,publication_year,doi,authorships,primary_location,type,cited_by_count,abstract_inverted_index,language,referenced_works,is_retracted"
def dump(rows,f):
    with open(f"{OUT}/{f}","w",newline="",encoding="utf-8") as h:
        w=csv.DictWriter(h,rows[0].keys()); w.writeheader(); w.writerows(rows)
    print(f,len(rows),flush=True)
def openalex():
    rows=[]
    for q,s in S.items():
        cur=1;n=0
        while cur:
            d=get("https://api.openalex.org/works",params={"per-page":200,"page":cur,"select":SEL,"filter":"from_publication_date:2015-01-01,to_publication_date:2026-12-31,language:en,title_and_abstract.search:"+oa(s)}).json()
            rows+=[row(w,q,"OpenAlex") for w in d["results"]]; n+=len(d["results"]); cur=cur+1 if len(d["results"])==200 else None
        print("openalex",q,d["meta"]["count"],n,flush=True)
    dump(rows,"openalex.csv")
A={"S1":'(abs:blockchain OR abs:ethereum OR abs:bitcoin OR abs:cryptocurrency OR abs:"smart contract" OR abs:"smart contracts" OR abs:"decentralized finance") AND (abs:"topological data analysis" OR abs:"persistent homology" OR abs:"persistence diagram" OR abs:"simplicial complex" OR abs:"topological features" OR abs:hypergraph OR abs:"betti numbers" OR abs:"higher-order network")',
"S2":'(abs:"smart contract" OR abs:"smart contracts" OR abs:solidity) AND (abs:vulnerability OR abs:vulnerabilities OR abs:vulnerable OR abs:reentrancy OR abs:ponzi OR abs:phishing OR abs:exploit OR abs:attack OR abs:bugs) AND (abs:"control flow graph" OR abs:"call graph" OR abs:"code property graph" OR abs:"abstract syntax tree" OR abs:"graph neural network" OR abs:"graph neural networks" OR abs:"graph attention" OR abs:"graph convolutional" OR abs:"heterogeneous graph" OR abs:"graph embedding" OR abs:"data flow graph" OR abs:"graph learning")',
"S3":'(abs:"smart contract" OR abs:"smart contracts" OR abs:solidity) AND (abs:vulnerability OR abs:vulnerabilities OR abs:vulnerable OR abs:reentrancy OR abs:ponzi OR abs:phishing OR abs:exploit OR abs:attack OR abs:bugs) AND (abs:topology OR abs:topological OR abs:"transaction graph" OR abs:"transaction network" OR abs:"interaction graph" OR abs:"interaction network" OR abs:"network analysis" OR abs:"inter-contract" OR abs:"cross-contract" OR abs:"complex network")',
"S4":'(abs:"topological data analysis" OR abs:"persistent homology" OR abs:"persistence diagram" OR abs:"simplicial complex" OR abs:"topological deep learning") AND (abs:"source code" OR abs:"software vulnerability" OR abs:"vulnerability detection" OR abs:malware OR abs:"control flow graph" OR abs:"call graph" OR abs:"program analysis" OR abs:"software engineering" OR abs:"defect prediction")',
"S5":'(abs:"smart contract" OR abs:"smart contracts" OR abs:solidity) AND (abs:vulnerability OR abs:vulnerabilities OR abs:security) AND (abs:survey OR abs:"systematic review" OR abs:"literature review" OR abs:"mapping study" OR abs:sok OR abs:taxonomy)'}
def arxiv():
    ns={"a":"http://www.w3.org/2005/Atom","o":"http://a9.com/-/spec/opensearch/1.1/","x":"http://arxiv.org/schemas/atom"};rows=[]
    for q,s in A.items():
        st=0
        while True:
            time.sleep(3); t=ET.fromstring(get("https://export.arxiv.org/api/query",params={"search_query":s,"start":st,"max_results":200}).content)
            tot=int(t.find("o:totalResults",ns).text); es=t.findall("a:entry",ns)
            for e in es:
                g=lambda k:re.sub(r"\s+"," ",(e.findtext(k,"",ns) or "")).strip()
                rows.append(dict(db="arXiv",query=q,title=g("a:title"),year=int(g("a:published")[:4]),doi=g("x:doi").lower(),authors="; ".join(x.findtext("a:name","",ns) for x in e.findall("a:author",ns)),venue="arXiv",type="preprint",cited="",abstract=g("a:summary"),lang="en",ident=g("a:id"),refs="",countries="",retracted=""))
            st+=200
            if st>=tot or not es: break
        print("arxiv",q,tot,flush=True)
    dump(rows,"arxiv.csv")
{"openalex":openalex,"arxiv":arxiv}[sys.argv[1]]()

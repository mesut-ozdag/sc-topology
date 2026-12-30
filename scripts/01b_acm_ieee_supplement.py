"""Supplementary ACM / IEEE search. Neither digital library exposes an open search API, so the publishers'
records are queried through OpenAlex restricted to their DOI prefixes (10.1145 = ACM, 10.1109 = IEEE)."""
import re,csv
src=open("scripts/01_collect_open_sources.py").read().split("A={")[0]; exec(src)
Q=['"smart contract" AND (vulnerability OR vulnerabilities OR reentrancy) AND (graph OR topology OR network)','(ethereum OR blockchain) AND (ponzi OR phishing OR scam OR fraud) AND (graph OR network OR topology)','(ethereum OR blockchain OR bitcoin) AND ("topological data analysis" OR "persistent homology" OR hypergraph)','("persistent homology" OR "topological data analysis") AND (software OR malware OR program OR code)','"smart contract" AND (vulnerability OR security) AND (survey OR review)','(ethereum OR defi) AND (exploit OR attack) AND ("transaction graph" OR "call graph" OR "contract interaction" OR "cross-contract")']
for name,pre in (("ACM","10.1145"),("IEEE","10.1109")):
    rows={}
    for q in Q:
        p=1
        while True:
            d=get("https://api.openalex.org/works",params={"per-page":200,"page":p,"select":SEL,"filter":f"doi_starts_with:{pre},from_publication_date:2015-01-01,to_publication_date:2026-12-31,title_and_abstract.search:"+q}).json()
            for w in d["results"]: rows[w["id"]]=row(w,"XR",name)
            if len(d["results"])<200: break
            p+=1
        print(name,d["meta"]["count"],q[:60],flush=True)
    dump(list(rows.values()),f"{name.lower()}_crossref.csv")

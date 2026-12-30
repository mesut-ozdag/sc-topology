"""Build references.bib from Crossref metadata (DOI look-up), falling back to the harvested bibliographic record."""
import json,re,time,os,requests,pandas as pd,html
U=pd.read_csv("data/processed/merged_unique.csv",dtype=str).fillna("").set_index("rid"); C="data/interim/crossref.json"; J=json.load(open(C)) if os.path.exists(C) else {}
RID="R0301 R0862 N0093 R0452 R0478 R0438 R0861 R1512 R0285 R0428 R0700 R1375 R0050 R1236 R0877 R1393 R0669 R0038 R0659 R0900 R1263 R1008 R1428 R0171 R1053 R0947 R1223 R2721 R0244 R0095 R2491 R2575 R1841 R2758 R1976 R2083 R2172 R2865 R1237 N0131 N0113 N0378 N0296 N0346 N0223 N0604 R0637 N0679 R0454 R2153 R0668 N0597 N0368 N0204 N1087 N1301 N0341 N1307 R0688 R0136 R0219 R0250 R0501 R0510 R0719 R0726 R0750 R0963 R1123 R1258 R1217 R1809 R1889 R2179 R2608 R2694 R2787 R2964 R3038 R2634 R2021 R2782 R2569 R2716 R2763 R0035 R1219 R0019 R0043 R0108 R0678 R1159 R1500 R2942 R3062 R2815 R2217 R2683 R2321 R1414 R0301 R0787 R0345 R0717 R0634 R1941 R2914 R2257 N1229 R2754 R0642 R0641 R0024 R2751 R1056 R2811 R1484 R2898 R2852 R2051 R2183 R2977 N0889 R1599 R0646 R2225 R2776 R2345 R1303 R1228 R0635 R2684 R2507 R2570 R0987 R0918 R0346 R2557 R2487 R2346 R2800 N1053 R3013 R0927 R1608".split()
EXT={"prisma":"10.1136/bmj.n71","petersen":"10.1016/j.infsof.2015.03.007","elz":"10.1007/s00454-002-2885-2","carlsson":"10.1090/S0273-0979-09-01249-X","zomorodian":"10.1007/s00454-004-1146-y","extpers":"10.1007/s10208-008-9027-z","stability":"10.1007/s00454-006-1276-5","aktas":"10.1007/s41109-019-0179-3","hensel":"10.3389/frai.2021.681108","ripser":"10.1007/s41468-021-00071-5","ripserpy":"10.21105/joss.00925","gudhi":"10.1007/978-3-662-44199-2_28","mccabe":"10.1109/TSE.1976.233837","elemam":"10.1109/32.935855","nadeau":"10.1023/A:1024068626366","broder":"10.1109/SEQUEN.1997.666900","allamanis":"10.1145/3359591.3359735","breiman":"10.1023/A:1010933404324","durieux":"10.1145/3377811.3380364","smartbugsfw":"10.1145/3324884.3415298","solidifi":"10.1145/3395363.3397385","ponzidata":"10.1016/j.future.2019.08.014","dappscan":"10.1109/TSE.2024.3383422","web3bugs":"10.1109/ICSE48619.2023.00061","oyente":"10.1145/2976749.2978309","kapoor":"10.1016/j.patter.2023.100804","heclones":"10.1007/978-3-030-51280-4_35","kondo":"10.1007/s10664-020-09852-5"}
def cr(doi):
    k=doi.lower()
    if k in J: return J[k]
    for a in range(3):
        time.sleep(1.2)
        try: r=requests.get("https://api.crossref.org/works/"+requests.utils.quote(doi),timeout=30,headers={"User-Agent":"bib-builder/1.0"})
        except requests.RequestException: continue
        if r.status_code==200: m=r.json()["message"]; J[k]={x:m.get(x) for x in("title","author","container-title","issued","volume","issue","page","type","publisher","DOI","article-number","event")}; return J[k]
        if r.status_code==404: J[k]=None; return None
        time.sleep(8*(a+1))
    return None
def openalex(dois):
    """Batch look-up for DOIs Crossref did not answer (rate limits)."""
    for i in range(0,len(dois),40):
        q="|".join(dois[i:i+40]); r=requests.get("https://api.openalex.org/works",params={"filter":"doi:"+q,"per-page":100,"select":"doi,title,authorships,publication_year,primary_location,biblio,type"},timeout=60,headers={"User-Agent":"bib-builder/1.0"}); print("openalex",r.status_code,flush=True)
        for w in r.json().get("results",[]):
            so=((w.get("primary_location") or {}).get("source") or {}); b=w.get("biblio") or {}; pg="-".join(x for x in(b.get("first_page"),b.get("last_page")) if x); d=w["doi"].replace("https://doi.org/","").lower()
            A=[a["author"]["display_name"].split() for a in w["authorships"]]
            J[d]={"title":[w["title"]],"author":[{"family":a[-1],"given":" ".join(a[:-1])} for a in A if a],"container-title":[so.get("display_name") or ""],"issued":{"date-parts":[[w["publication_year"]]]},"volume":b.get("volume"),"issue":b.get("issue"),"page":pg,"type":"journal-article" if so.get("type")=="journal" else "proceedings-article","publisher":"","DOI":d,"src":"openalex"}
        time.sleep(1)
L=str.maketrans({"&":r"\&","%":r"\%","#":r"\#","_":r"\_","$":r"\$"})
def esc(s): return html.unescape(html.unescape(re.sub(r"<[^>]+>","",s or ""))).replace("\n"," ").replace("\xa0"," ").replace("−","--").translate(L).strip()
def entry(key,m):
    t=re.sub(r"\s+"," ",esc((m["title"] or [""])[0])); A=[(a.get("family") or a.get("name") or "",a.get("given") or "") for a in m.get("author") or []]; au=" and ".join((f"{esc(f)}, {esc(g)}" if g else "{"+esc(f)+"}") for f,g in A)
    y=(m.get("issued") or {}).get("date-parts",[[None]])[0][0] or {"broder":1997}.get(key); v=esc((m.get("container-title") or [""])[0] if m.get("container-title") else ""); ty=m.get("type",""); j="journal" in ty; e="article" if j else "misc" if ty=="posted-content" else "inproceedings"
    F=dict(author=au,title="{"+t+"}",year=y); F["journal" if j else "howpublished" if e=="misc" else "booktitle"]=v or ("Preprint" if e=="misc" else esc(m.get("publisher")))
    for a,b in(("volume","volume"),("number","issue"),("pages","page")):
        if m.get(b): F[a]=esc(m[b]).replace("-","--") if a=="pages" else esc(m[b])
    if "pages" not in F and m.get("article-number"): F["pages"]=esc(m["article-number"])
    F["doi"]=m["DOI"]; return f"@{e}{{{key},\n"+",\n".join(f"  {a} = {{{b}}}" for a,b in F.items() if b)+"\n}\n"
def local(key,r):
    au=" and ".join(x.strip().replace(".,",".") for x in re.split(r";",r.authors)) if ";" in r.authors else " and ".join(re.sub(r"^(.+?) ((?:[A-Z]\.-?)+)$",r"\1, \2",x.strip()) for x in r.authors.split(","))
    return f"@misc{{{key},\n  author = {{{esc(au)}}},\n  title = {{{{{esc(r.title)}}}}},\n  year = {{{r.year}}},\n  howpublished = {{{esc(r.venue) or 'Preprint'}}}"+(f",\n  doi = {{{r.doi}}}" if r.doi else "")+"\n}\n"
need=[d.lower() for d in list(EXT.values())+[U.doi[r] for r in RID if r in U.index] if d and d.lower() not in J and not re.search(r"zenodo|arxiv",d)]; openalex(list(dict.fromkeys(need)))
out=[];chk=[]
for k,d in [(k,d) for k,d in EXT.items()]+[(r,None) for r in dict.fromkeys(RID)]:
    if d is None:
        if k not in U.index: print("missing",k); continue
        r=U.loc[k]; d=r.doi; m=cr(d) if d and not re.search(r"zenodo|arxiv",d) else None
        if m and m.get("author") and m.get("title"): out.append(entry(k,m)); s=m.get("src","crossref")
        else: out.append(local(k,r)); s="local"
        chk.append((k,s,r.title[:70],(m["title"][0][:70] if m and m.get("title") else "")))
    else:
        m=cr(d); 
        if m: out.append(entry(k,m)); chk.append((k,"crossref","",m["title"][0][:90]))
        else: print("FAILED",k,d)
    json.dump(J,open(C,"w"))
open("manuscript/references_auto.bib","w").write("\n".join(out)); pd.DataFrame(chk,columns=["key","source","harvested","crossref"]).to_csv("data/interim/bib_check.csv",index=False); print(len(out),pd.Series([c[1] for c in chk]).value_counts().to_dict())

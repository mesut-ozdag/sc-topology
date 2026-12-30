"""Final title/abstract decisions. Machine rule + reader overrides (IDs below were set after reading title/abstract)."""
import pandas as pd,re,json
X=pd.read_csv("data/processed/rule_screen.csv",dtype=str).fillna("").set_index("rid"); M=pd.read_csv("data/processed/merged_unique.csv",dtype=str).fillna("").set_index("rid")
R=lambda s,p="R":[p+i for i in s.split()]
IRR=R("0073 0084 0245 0260 0309 0437 0863 0970 1041 1074 1260 1311 1506 1888 1924 1925 1987 2001 2027 2124 2140 2210 2216 2281 2315 2504 2505 2520 2532 2560 2614 2625 2628 2667 2751 2770 2809 2817 2825 2830 2833 2844 2866 2995 2997 2998 2999 3002 3004 3006 3027 0027 0047 0143 0190 0210 0249 0263 0282 0435 0502 0503 0644 0935 0974 1040 1233 1540 1594 1610 1638 1760 1768 1796 1826 1838 1878 1894 1956 1962 1974 1980 2204 2226 2227 2387 2502 2525 2601 2629 2679 2689 2692 2693 2695 2767 2772 2795 2805 2806 2821 2823 2848 2862 2975 2986 2996 3001 0060 0455 0559 0758 0803 0895 0938 1014 1264 1366 1773 1834 2187 2190 2203 2302 2310 2404 2460 2565 2726 2834 2849 2241 2012 1996 2007 0265 0515 0994 1134 1271 1283 1315 1515 1612 1879 2230 2292 2439 2529 2793 3024 2885 2041 1603 2041 0677 1350 2577 2596 2239 0061 1610 0083")+R("0094 0132 0640 0470 1236 1207 0300 0159 0160 1255","N")
IRR+=["R0440","R1538","R1623","N0263","N0756","N0766","N0856","N0904","N0923","N0961","N1075"]
PRICE=R("0172 0248 0312 0313 0931 0960 1348 1509 1753 2702")   # TDA on price series, no network or contract object
DUP=R("0247 0462 0908 1048 2185 1381 2854 2085 2359")
GREY=R("2684 2507")                                       # non-peer-reviewed, discussed separately
SEC=R("0541 0641 0642 1238 1588 2262 2268 2257 2339 2753 2754 0903 1411 1607 1608 1867 2199 2923 2927 3046 2970 2338 1941 2186 2280")+R("0588 1234 1229 0666 1015","N")
ADD=R("0038 0095 0109 0159 0171 0294 0470 0481 0686 0703 0736 0883 0949 0967 1013 1219 1227 1512 1558 1764 1842 1899 1955 2053 2100 2364 2498 2514 2516 2583 2603 2632 2651 2655 2681 2797 2802 2829 2865 2898 3058 3063 0043 2942 1141 1226 1128 1507 1984 2167 1131 2228 2779 3035 2202 0267")+R("0558 1226","N")
ex={}
for l,r in((IRR,"E1 off-topic (no smart-contract/blockchain-security or software object)"),(PRICE,"E2 TDA on price series only"),(DUP,"E6 duplicate report of the same study")):
    for i in l: ex[i]=r
out=[]
for i,r in X.iterrows():
    y=int(r.year); src="rule"
    dec="include" if r.rule=="include" else "exclude"; why="" if dec=="include" else ("E1 off-topic (no smart-contract/blockchain-security or software object)" if r.rule=="exclude" else "E3 no explicit code-graph, interaction-network or topological representation")
    if i in ADD: dec,why,src="include","","reader"
    if i in ex: dec,why,src="exclude",ex[i],"reader"
    if i in SEC: dec,why,src="secondary","secondary study","reader"
    if i in GREY: dec,why,src="grey","non-peer-reviewed, discussed separately","reader"
    ven=M.venue.get(i,"").lower()
    if dec=="include":
        if y<2015: dec,why="exclude","E4 outside 2015-2026"
        elif r.type.lower() in("dataset","software","other","supplementary-materials","peer-review") or re.search(r"zenodo|figshare|repositorio|mendeley data",ven): dec,why="exclude","E5 dataset, software record or unreviewed deposit"
        elif len(r.abstract)<150: dec,why="exclude","E7 no abstract available for coding"
        elif not re.search(r"[a-z]{4}",r.abstract.lower()) or len(re.findall(r"[а-яіїєА-Я]",r.abstract))>60: dec,why="exclude","E8 not in English"
        elif i not in ADD and not int(r.A) and not int(r.B) and not int(r.C) and not int(r.D): dec,why="exclude","E3 no explicit code-graph, interaction-network or topological representation"
        elif re.search(r"\b(survey|systematic (literature )?review|sok|systematic mapping|literature review)\b",r.title.lower()): dec,why="secondary","secondary study"
    out.append(dict(rid=i,decision=dec,reason=why,decided_by=src))
O=pd.DataFrame(out).set_index("rid"); X=X.join(O); X["decided_by"]=X.decided_by
X.reset_index().to_csv("data/processed/final_screen.csv",index=False); print(X.decision.value_counts()); print(X[X.decision=="exclude"].reason.value_counts())
I=X[X.decision=="include"]; print("include by year",I.year.value_counts().sort_index().to_dict()); print((I.queries=="XR").sum(),"from ACM/IEEE supplement")

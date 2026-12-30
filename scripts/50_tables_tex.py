"""Render every data-driven manuscript table from tables/*.csv so that text and data cannot drift apart."""
import pandas as pd,re
O="manuscript/tables/"; rd=lambda n:pd.read_csv(f"tables/{n}.csv"); esc=lambda s:str(s).replace("&",r"\&").replace("%",r"\%").replace("_",r"\_")
def tab(name,cap,cols,head,rows,note="",size="\\small",star=False):
    e="table*" if star else "table"
    open(O+name+".tex","w").write(f"\\begin{{{e}}}[t]\\caption{{{cap}}}\\label{{tab:{name[2:]}}}\n{size}\\setlength{{\\tabcolsep}}{{4pt}}\n\\begin{{tabular*}}{{\\textwidth}}{{@{{\\extracolsep\\fill}}{cols}@{{}}}}\\toprule\n{' & '.join(head)}\\\\\\midrule\n"+"\n".join(r if r.startswith("\\multicolumn") else r+"\\\\" for r in rows)+"\n\\botrule\\end{tabular*}\n"+(f"\\footnotetext{{{note}}}\n" if note else "")+f"\\end{{{e}}}\n")
bib=open("manuscript/references.bib").read()
# most cited
C=rd("top_cited").head(12); SH={"A":"A","B":"B","C":"C"}; T=[]
for r in C.itertuples(): T.append(f"\\citet{{{r.rid}}} & {esc(r.title)} & {r.stream[0]} & {r.cited}" if "{"+r.rid+"," in bib else print("NOBIB",r.rid) or "")
tab("t_cited","Most cited included studies. Citations are the highest count given by any of the searched databases in December 2026","R{.24\\textwidth}R{.52\\textwidth}lr",["Study","Title","Stream","Citations"],[t for t in T if t],size="\\footnotesize")
# reviews
S=rd("secondary_studies"); n=len(S); cg=(S.code_graph|S.gnn)==1; 
R=[("Code graphs or GNNs",cg.sum()),("Interaction or transaction networks",S.interaction_network.sum()),("Topology or TDA",S.topology_tda.sum()),("Datasets or benchmarks",S.datasets.sum()),("Data leakage or duplicates",S.leakage.sum()),("Code graphs/GNNs \\emph{and} interaction networks",(cg&(S.interaction_network==1)).sum()),("Code graphs/GNNs \\emph{and} topology/TDA",(cg&(S.topology_tda==1)).sum()),("Interaction networks \\emph{and} topology/TDA",((S.interaction_network==1)&(S.topology_tda==1)).sum())]
tab("t_reviews",f"Topics covered by {n} existing reviews, surveys and tutorials, from title, abstract and keywords","lrr",["Topic","Reviews","Share (\\%)"],[f"{a} & {b} & {100*b/n:.1f}" for a,b in R])
# practice
P=rd("fulltext_audit_adjudicated").set_index("practice"); L=[("dedup_mentioned","Removal of duplicate contracts or functions"),("statistical_test","Statistical test or confidence interval"),("mcc_or_auprc","MCC or area under the precision--recall curve"),("temporal_split","Chronological split"),("group_or_project_split","Split by project, deployer or code family"),("size_control","Comparison with a size-only baseline or size matching")]
tab("t_practice","Evaluation practice in 50 studies flagged for learning methods with open full text, after reading each automatic hit in context","R{.47\\textwidth}rR{.37\\textwidth}",["Practice","Count","Studies"],[f"{b} & {int(P.confirmed[a])} & "+(", ".join(f"\\citet{{{k}}}" if '{'+k+',' in bib else k for k in str(P.studies[a]).split(";")) if int(P.confirmed[a]) and int(P.confirmed[a])<=4 else "listed in the repository" if int(P.confirmed[a]) else "--") for a,b in L],size="\\footnotesize")
# audit
A=rd("dataset_audit").set_index("dataset"); N=[("curated","SmartBugs Curated"),("solidifi","SolidiFI"),("honeypot","HoneyBadger"),("ponzi","Ponzi"),("dappscan","DAppSCAN"),("wild","SmartBugs Wild (sample)")]; V=rd("h1_prevalence").set_index("dataset"); VN={"Ponzi":"Ponzi"}
rows=[]
for a,b in N:
    x=A.loc[a]; v=V.loc[b]; rows.append(f"{b} & {int(x.compiled):,} & {int(x.unique_bytecode):,} & {int(x.near_dup_clusters):,} & {x.pct_redundant:.1f} & {x.pct_shared_with_other:.1f} & {v.median_V:.0f} & {v.median_beta1:g} & {v.rho_beta1_V:.2f}".replace(",","{,}"))
tab("t_audit","Duplication audit and structural profile of the compiled corpora","lrrrrrrrr",["Dataset","Contracts","Unique","Clusters","Redun-","Shared","Median","Median","$\\rho$\\\\ & & bytecode & & dant (\\%) & (\\%) & $|V|$ & $\\beta_1$ &"],rows,note="$\\rho$: Spearman correlation of $\\beta_1$ and $|V|$. Clusters are near-duplicate families (estimated Jaccard similarity of opcode 5-grams at least 0.85). Redundant: share of contracts that would be removed by keeping one per cluster. Shared: share of contracts whose cluster also occurs in another dataset.",size="\\footnotesize")
# h1 test
H=rd("h1_reentrancy_test"); K=[("beta1>0 (undirected H1)","$\\beta_1>0$"),("callback-extended CFG gains a cycle","Callback-extended CFG gains a loop"),("directed cycle","Directed cycle"),("external call on directed cycle","External call on a directed cycle"),("SSTORE reachable after external call","Storage write reachable after call")]; rows=[]
for d,l in(("SmartBugs Curated","SmartBugs Curated"),("DAppSCAN (SWC-107)","DAppSCAN, SWC-107"),("Wild (weak, >=2 tools)","SmartBugs Wild, weak labels")):
    x=H[H.dataset==d].set_index("criterion"); rows.append(f"\\multicolumn{{5}}{{@{{}}l}}{{\\emph{{{l}}} ({int(x.pos.iloc[0])} reentrant of {int(x.n.iloc[0]):,})}}\\\\".replace(",","{,}",0))
    for a,b in K: r=x.loc[a]; rows.append(f"\\quad {b} & {r.sens:.2f} [{r.sens_lo:.2f}, {r.sens_hi:.2f}] & {r.spec:.2f} [{r.spec_lo:.2f}, {r.spec_hi:.2f}] & {r.precision:.2f} & ${r.youden:+.2f}$")
rows=[r.replace("\\quad","\\hspace{1em}") if r.startswith("\\quad") else r for r in rows]; rows=[(" "+r) if r.startswith("\\hspace") else r for r in rows]
tab("t_h1","Structural criteria as classifiers of reentrancy, with 95\\% Wilson intervals","lrrrr",["Criterion","Sensitivity","Specificity","Precision","Youden's $J$"],rows,note="Weak labels: at least two analysis tools report reentrancy, against no tool. The last criterion is close to what those tools check, so its result on weak labels is circular.",size="\\footnotesize")
# incremental: two lines per task (difference, interval)
I=rd("incremental_value"); rows=[]
for t in I["name"].drop_duplicates():
    x=I[(I["name"]==t)&(I.model=="RF")].set_index("contrast"); a,b,c=(x.loc[k] for k in("over size","over size + graph","over size + graph + semantic"))
    st=lambda r:f"${r.d:+.3f}\\pm{(r.hi-r.lo)/2:.3f}$"+("*" if r.p_holm<.05 else "\\phantom{*}")
    rows+=[f"{t} & {st(a)} & {st(b)} & {st(c)}",f" \\hspace{{1em}}$n={int(a.n)}$, "+("7 types" if a.pos<0 else f"{int(a.pos)} positive")+f", {int(a.groups)} groups & from {a.base:.3f} & from {b.base:.3f} & from {c.base:.3f}"]
tab("t_incremental","Incremental value of topological descriptors: change in AUC when they are added to a baseline, and AUC of that baseline (random forest, grouped $5\\times5$ cross-validation). S: size; G: graph statistics; X: opcode frequencies (code tasks) or value flow (interaction tasks)","lrrr",["Task","Added to S","Added to S+G","Added to S+G+X"],rows,note=f"$\\pm$: half-width of the corrected 95\\% confidence interval. *: $p<0.05$ after Holm correction over all {len(I)} contrasts (all tasks, both classifiers).",size="\\footnotesize")
# minimal pairs
M=rd("minimal_pairs"); tab("t_pairs","Minimal pairs: a withdrawal function before and after the checks-effects-interactions repair","llrrrll",["Compiler","Contract","$|V|$","$|E|$","$\\beta_1$","Directed cycle","Write after call"],[f"{r.solc} & {r.contract.replace('patched (CEI)','repaired').replace('patched','repaired')} & {r.V} & {r.E} & {r.beta1} & {'yes' if r.directed_cycle else 'no'} & {'yes' if r.sstore_after_call else 'no'}" for r in M.itertuples()])
# ablation
import importlib.util; sp=importlib.util.spec_from_file_location("e","scripts/20_experiments.py"); e=importlib.util.module_from_spec(sp); sp.loader.exec_module(e)
A=rd("../data/processed/cv_filtration_ablation"); TN=[("curated_reentrancy","Curated: reentrancy"),("dappscan_reentrancy","DAppSCAN: reentrancy"),("solidifi_type","SolidiFI: bug type"),("honeypot_sizematched","Honeypot, size-matched")]; rows=[]
for t,n in TN:
    P=A[A.task==t].pivot_table(index=["rep","fold"],columns="block",values="auc"); c=[]
    for a,b in(("S+G+T_struct","S+G"),("S+G+T_call","S+G"),("S+G+calls+T_call","S+G+calls")): d=(P[a]-P[b]).values; tt,p=e.nb(d,.25); c.append(f"${d.mean():+.3f}$ ({p:.3f})")
    rows.append(f"{n} & {P['S+G'].mean():.3f} & {c[0]} & {c[1]} & {P['S+G+calls'].mean():.3f} & {c[2]}")
tab("t_ablation","Filtration ablation with random forests: change in AUC (unadjusted $p$)","lrrrrr",["Task","S+G","+ structure-only","+ call-distance","S+G+call counts","+ call-distance"],rows,size="\\footnotesize")
# leakage
L=rd("leakage_effect"); BN={"S+G":"S+G","S+G+T":"S+G+T","O+S+G":"S+G+X","O+S+G+T":"S+G+X+T","V+S+G":"S+G+X","V+S+G+T":"S+G+X+T"}
tab("t_leakage","Naive and grouped evaluation (random forest)","llrrrrrr",["Task","Features","\\multicolumn{2}{c}{AUC} & \\multicolumn{2}{c}{F1} & \\multicolumn{2}{c}{MCC}\\\\ & & naive & grouped & naive & grouped & naive & grouped"],[f"{r.task} & {BN[r.block]} & {r.auc_naive:.3f} & {r.auc_grouped:.3f} & {r.f1_naive:.2f} & {r.f1_grouped:.2f} & {r.mcc_naive:.2f} & {r.mcc_grouped:.2f}" for r in L.itertuples()],note="F1 for SolidiFI is macro-averaged over seven bug types. X: opcode frequencies, or value flow for the interaction network.",size="\\footnotesize")

"""Fill @PLACEHOLDERS@ in manuscript/sections_src -> manuscript/sections from result tables."""
import pandas as pd,glob,os,re
A=pd.read_csv("tables/dataset_audit.csv").set_index("dataset"); O=pd.read_csv("tables/cross_overlap.csv",index_col=0); Q=pd.read_csv("tables/redundancy.csv")
g=lambda x:"B1" if x=="beta1" else {"dep":"DEP","deg":"DEG","cal":"CALL","vr_":"VR"}[x[2:5]]; Q["g"]=Q.feature.map(g); m=Q.groupby("g")[["R2_size","R2_size_graph"]].median(); f=lambda v:f"{v:.2f}"
G=pd.read_parquet("data/processed/features_interaction_grouped.parquet"); inc=open("manuscript/incremental.tex").read() if os.path.exists("manuscript/incremental.tex") else "[pending]"
V={"RED_MIN":f"{A.pct_redundant.min():.0f}","RED_MAX":f"{A.pct_redundant.max():.0f}","HB_WILD":f"{O.loc['honeypot','wild']:.0f}","CU_WILD":f"{O.loc['curated','wild']:.0f}","SO_CONF":str(A.clusters_conflicting_labels["solidifi"]),"DA_CONF":str(A.clusters_conflicting_labels["dappscan"]),"R_B1_S":f(m.R2_size["B1"]),"R_DEG_S":f(m.R2_size["DEG"]),"R_DEP_S":f(m.R2_size["DEP"]),"R_VR_S":f(m.R2_size["VR"]),"R_CALL_S":f(m.R2_size["CALL"]),"R_CALL_SG":f(m.R2_size_graph["CALL"]),"R_MIN_SG":f(m.R2_size_graph[["B1","DEG","DEP","VR"]].min()),"HP_GROUPS":str(G[G.y==1].grp.nunique()),"INCR":inc}
I=pd.read_csv("tables/incremental_value.csv"); x=I[I.contrast=="over size + graph + semantic"]; V["D_MIN"]=f"${x.d.min():.3f}$"; V["D_MAX"]=f"${x.d.max():+.3f}$"; assert (x.p>=.05).all(),"text claims no significant contrast in the last column"
V["INCR"]=re.sub(r"@([A-Z0-9_]+)@",lambda k:V[k.group(1)],inc)
os.makedirs("manuscript/sections",exist_ok=True)
for p in glob.glob("manuscript/sections_src/*.tex"):
    s=open(p).read(); s=re.sub(r"@([A-Z0-9_]+)@",lambda k:V[k.group(1)],s); open(p.replace("sections_src","sections"),"w").write(s)
print({k:v for k,v in V.items() if k!="INCR"})

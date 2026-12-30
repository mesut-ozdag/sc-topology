import sys;sys.path.insert(0,"scripts")
from style import *; import pandas as pd,numpy as np,networkx as nx,gudhi; from collections import deque; from evm_cfg import clean,cfg
B=pd.read_parquet("data/processed/bytecode_curated.parquet"); r=B[B.id.str.contains("simple_dao")].iloc[0]; g=cfg(clean(r.code)); bl=g["blocks"]; ix={s:i for i,s in enumerate(sorted(bl))}; n=len(ix); E={tuple(sorted((ix[a],ix[c]))) for a,c in g["edges"] if a in ix and c in ix and a!=c}
G=nx.Graph(); G.add_nodes_from(range(n)); G.add_edges_from(E); inv={i:s for s,i in ix.items()}; ext=[i for i in range(n) if any(o in("CALL","CALLCODE","DELEGATECALL") for o in bl[inv[i]])]
d=nx.multi_source_dijkstra_path_length(G,ext); m=max(d.values()); f_=np.array([d.get(i,m+1) for i in range(n)],float); b0=nx.number_connected_components(G); b1=len(E)-n+b0; print(r.id,n,len(E),b0,b1,ext)
st=gudhi.SimplexTree(); [st.insert([i],f_[i]) for i in range(n)]; [st.insert([a,b],max(f_[a],f_[b])) for a,b in E]; st.extend_filtration(); o,rl,ep,em=st.extended_persistence(min_persistence=-1)
f,(a,b)=plt.subplots(1,2,figsize=(7.2,3.4),gridspec_kw=dict(width_ratios=[1.45,1],wspace=.42))
D=nx.DiGraph([(ix[x],ix[y]) for x,y in g["edges"] if x in ix and y in ix and x!=y]); 
for l,ns in enumerate(nx.topological_generations(nx.DiGraph([(u,v) for u,v in D.edges if u<v]))): 
    for v in ns: D.nodes[v]["layer"]=l
[D.nodes[v].setdefault("layer",0) for v in D]; p=nx.kamada_kawai_layout(G); cyc=set(); [cyc.update(c) for c in nx.cycle_basis(G)]
nx.draw_networkx_edges(D,p,ax=a,arrowsize=6,width=.7,edge_color="#9a9a9a",node_size=70); h=nx.draw_networkx_nodes(G,p,ax=a,node_size=70,node_color=f_,cmap=SEQ.reversed(),edgecolors="white",linewidths=.8); nx.draw_networkx_nodes(G,p,nodelist=ext,ax=a,node_size=120,node_color=C["orange"],edgecolors=INK,linewidths=.8)
x,y=p[ext[0]]; a.annotate("block with\nexternal CALL",(x,y),xytext=(-62,-34),textcoords="offset points",fontsize=7.3,arrowprops=dict(arrowstyle="-",lw=.7,color=SUB)); a.axis("off"); a.set_title(f"(a) CFG of SimpleDAO: |V| = {n}, |E| = {len(E)}, β₁ = {b1}"); cb=f.colorbar(h,ax=a,fraction=.03,pad=.03,shrink=.7); cb.set_label("Hops to external call",fontsize=7); cb.outline.set_visible(False); cb.ax.tick_params(labelsize=7,length=0)
j=np.random.default_rng(1)
for q,c,l,mk in((o+rl+ep,C["blue"],"components (H₀, relative)","o"),(em,C["orange"],"loops (extended H₁)","s")):
    P=np.array([z[1] for z in q],float); P=P[np.isfinite(P).all(1)]; P=P[np.abs(P[:,0]-P[:,1])>0] if c==C["blue"] else P; print(l,len(P)); b.scatter(P[:,0]+j.uniform(-.1,.1,len(P)),P[:,1]+j.uniform(-.1,.1,len(P)),s=30,color=c,marker=mk,edgecolor="white",lw=.7,label=f"{l}: {len(P)}")
M=f_.max()+.5; b.plot([-.4,M],[-.4,M],color="#8a8a8a",lw=.8); b.set_xlabel("Birth (hops)"); b.set_ylabel("Death (hops)"); b.set_title("(b) Extended persistence diagram"); b.legend(fontsize=6.8,loc="upper left",bbox_to_anchor=(0,-.2)); b.grid(True); b.set_axisbelow(True)
save(f,"fig08_example")

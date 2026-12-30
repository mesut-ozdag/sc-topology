"""Minimal pairs: reentrant withdraw() vs checks-effects-interactions patch; same construction, compiled with solc 0.4.24 and 0.8.19."""
import sys,subprocess,glob,json;sys.path.insert(0,"scripts"); import pandas as pd,re; from importlib import import_module
F=import_module("12_topology_features")
def src(v,body,extra=""): return f"pragma solidity {v};\ncontract B {{ mapping(address=>uint) c; function d() public payable {{ c[msg.sender]+=msg.value; }} function w(uint a) public {{ {body} }} {extra} }}"
V4=("0.4.24","if(c[msg.sender]>=a){ if(!msg.sender.call.value(a)()) revert(); c[msg.sender]-=a; }","if(c[msg.sender]>=a){ c[msg.sender]-=a; if(!msg.sender.call.value(a)()) revert(); }")
V8=("0.8.19","require(c[msg.sender]>=a); (bool k,)=msg.sender.call{value:a}(\"\"); require(k); unchecked{c[msg.sender]-=a;}","require(c[msg.sender]>=a); unchecked{c[msg.sender]-=a;} (bool k,)=msg.sender.call{value:a}(\"\"); require(k);")
LOOP="function s(uint n) public pure returns(uint r){ for(uint i=0;i<n;i++) r+=i; }"; R=[]
for v,bad,good in(V4,V8):
    solc=[p for p in glob.glob("tools/solc/*") if re.search(r"(?<!\d)"+re.escape(v)+r"(?!\d)",p)][0]
    for n,b,x in(("reentrant",bad,""),("patched (CEI)",good,""),("patched + unrelated loop",good,LOOP)):
        o=subprocess.run([solc,"--bin-runtime","-"],input=src(v,b,x),capture_output=True,text=True).stdout; code=re.findall(r"^[0-9a-f]{40,}$",o,re.M)[-1]
        f=F.one(dict(ds="pair",id=n,code=code)); R.append(dict(solc=v,contract=n,V=f["S_V"],E=f["S_E"],beta0=f["beta0"],beta1=f["beta1"],directed_cycle=f["dircycles"],sstore_after_call=f["sstore_after_call"]))
# Is the reentrant CFG isomorphic to the patched one as an unlabelled directed graph? If so, EVERY invariant of the bare graph (any homology theory included) agrees.
import networkx as nx; from evm_cfg import clean,cfg
def dg(v,b,rooted=False):
    solc=[p for p in glob.glob("tools/solc/*") if re.search(r"(?<!\d)"+re.escape(v)+r"(?!\d)",p)][0]
    o=subprocess.run([solc,"--bin-runtime","-"],input=src(v,b),capture_output=True,text=True).stdout; g=cfg(clean(re.findall(r"^[0-9a-f]{40,}$",o,re.M)[-1])); D=nx.DiGraph(); D.add_nodes_from(g["blocks"]); D.add_edges_from(g["edges"]); nx.set_node_attributes(D,{n:n==0 for n in D},"root"); nx.set_node_attributes(D,{n:tuple(o for o in g["blocks"][n] if o in("CALL","SSTORE")) for n in D},"sec"); return D
def ext(D):
    X=D.copy(); X.add_edges_from((n,0) for n in D if "CALL" in D.nodes[n]["sec"]); return X   # callback-extended CFG
def dcall(D):  # extended persistence of the distance-to-call filtration
    U=nx.Graph(D.to_undirected()); U.remove_edges_from(list(nx.selfloop_edges(U))); c=[n for n in D if "CALL" in D.nodes[n]["sec"]]; d=nx.multi_source_dijkstra_path_length(U,c,weight=lambda *_:1); I={n:i for i,n in enumerate(sorted(U))}
    return [sorted(x) for x in F.extended(len(I),[(I[a],I[b]) for a,b in U.edges],[d.get(n,99) for n in sorted(U)])]
iso=[]
for v,bad,good in(V4,V8):
    a,b=dg(v,bad),dg(v,good); iso.append(dict(solc=v,callback_extended_isomorphic=nx.is_isomorphic(ext(a),ext(b)),call_filtration_diagrams_equal=dcall(a)==dcall(b),isomorphic=nx.is_isomorphic(a,b),isomorphic_rooted=nx.is_isomorphic(a,b,node_match=lambda x,y:x["root"]==y["root"]),isomorphic_with_call_sstore_labels=nx.is_isomorphic(a,b,node_match=lambda x,y:x["root"]==y["root"] and x["sec"]==y["sec"])))
iso=pd.DataFrame(iso); iso.to_csv("tables/minimal_pairs_isomorphism.csv",index=False); print(iso)
R=pd.DataFrame(R); R.to_csv("tables/minimal_pairs.csv",index=False); print(R.to_string())
C=pd.read_parquet("data/processed/features_curated.parquet"); print(C[(C.label=="reentrancy")&(C.beta1==0)][["id","S_V","S_E","beta1"]]); print(C[C.id.str.contains("simple_dao")][["id","S_V","beta1","dircycles","sstore_after_call"]])

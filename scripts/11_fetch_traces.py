"""Stream Ethereum traces from the AWS Open Data registry (s3://aws-public-blockchain) and aggregate to daily directed edges.
Only from/to/value/status/type columns are read. Addresses are keyed by their first 8 bytes (uint64)."""
import os,sys,time,numpy as np,pandas as pd,pyarrow as pa,pyarrow.compute as pc,pyarrow.fs as fs,pyarrow.parquet as pq
from concurrent.futures import ProcessPoolExecutor
def s3():
    k=dict(anonymous=True,region="us-east-2")
    if os.environ.get("HTTPS_PROXY"): k["proxy_options"]=os.environ["HTTPS_PROXY"]
    if os.environ.get("SSL_CERT_FILE"): k["tls_ca_file_path"]=os.environ["SSL_CERT_FILE"]
    return fs.S3FileSystem(**k)
def key(col):
    s=pc.fill_null(pc.utf8_slice_codeunits(col,2,18),"0"*16).combine_chunks(); s=pc.if_else(pc.equal(pc.utf8_length(s),16),s,"0"*16)
    return np.frombuffer(bytes.fromhex("".join(s.to_pylist())),dtype=">u8").astype("u8")
def day(d):
    out=f"data/interim/edges/{d}.parquet"
    if os.path.exists(out): return d,0
    for t in range(4):
        try:
            S=s3(); fr=[]
            for f in S.get_file_info(fs.FileSelector(f"aws-public-blockchain/v1.0/eth/traces/date={d}")):
                T=pq.ParquetFile(S.open_input_file(f.path)).read(columns=["from_address","to_address","trace_type","call_type","status","value","trace_address"])
                T=T.filter(pc.and_(pc.is_in(T["trace_type"],pa.array(["call","create"])),pc.equal(T["status"],1)))
                fr.append(pd.DataFrame(dict(u=key(T["from_address"]),v=key(T["to_address"]),value=T["value"].to_numpy()/1e18,internal=pc.and_(pc.is_valid(T["trace_address"]),pc.not_equal(pc.fill_null(T["trace_address"],""),"")).to_numpy(zero_copy_only=False).astype("i4"),create=pc.equal(T["trace_type"],"create").to_numpy(zero_copy_only=False).astype("i4"))))
            D=pd.concat(fr); D=D[(D.u>0)&(D.v>0)]; n=len(D); D["n"]=1
            D.groupby(["u","v"],sort=False).sum().reset_index().astype({"value":"f4","internal":"i4","create":"i4","n":"i4"}).to_parquet(out); return d,n
        except Exception as e: err=e; time.sleep(3*(t+1))
    return d,-1
if __name__=="__main__":
    D=[str(x.date()) for x in pd.date_range(sys.argv[1],sys.argv[2])]; t=time.time()
    with ProcessPoolExecutor(3) as p:
        for i,(d,n) in enumerate(p.map(day,D)): 
            if i%10==0 or n<0: print(d,n,round(time.time()-t),flush=True)
    print("done",flush=True)

"""Self-contained EVM bytecode -> control-flow graph builder (bounded abstract stack execution).
Jump targets are resolved by propagating PUSH constants through DUP/SWAP/arith; unresolved jumps are counted."""
import re
from collections import deque
OPS={0:"STOP",1:"ADD",2:"MUL",3:"SUB",4:"DIV",5:"SDIV",6:"MOD",7:"SMOD",8:"ADDMOD",9:"MULMOD",10:"EXP",11:"SIGNEXTEND",16:"LT",17:"GT",18:"SLT",19:"SGT",20:"EQ",21:"ISZERO",22:"AND",23:"OR",24:"XOR",25:"NOT",26:"BYTE",27:"SHL",28:"SHR",29:"SAR",32:"SHA3",48:"ADDRESS",49:"BALANCE",50:"ORIGIN",51:"CALLER",52:"CALLVALUE",53:"CALLDATALOAD",54:"CALLDATASIZE",55:"CALLDATACOPY",56:"CODESIZE",57:"CODECOPY",58:"GASPRICE",59:"EXTCODESIZE",60:"EXTCODECOPY",61:"RETURNDATASIZE",62:"RETURNDATACOPY",63:"EXTCODEHASH",64:"BLOCKHASH",65:"COINBASE",66:"TIMESTAMP",67:"NUMBER",68:"DIFFICULTY",69:"GASLIMIT",70:"CHAINID",71:"SELFBALANCE",72:"BASEFEE",80:"POP",81:"MLOAD",82:"MSTORE",83:"MSTORE8",84:"SLOAD",85:"SSTORE",86:"JUMP",87:"JUMPI",88:"PC",89:"MSIZE",90:"GAS",91:"JUMPDEST",95:"PUSH0",240:"CREATE",241:"CALL",242:"CALLCODE",243:"RETURN",244:"DELEGATECALL",245:"CREATE2",250:"STATICCALL",253:"REVERT",254:"INVALID",255:"SELFDESTRUCT"}
# (pops, pushes)
IO={"STOP":(0,0),"ISZERO":(1,1),"NOT":(1,1),"ADDMOD":(3,1),"MULMOD":(3,1),"BALANCE":(1,1),"CALLDATALOAD":(1,1),"CALLDATACOPY":(3,0),"CODECOPY":(3,0),"EXTCODESIZE":(1,1),"EXTCODECOPY":(4,0),"RETURNDATACOPY":(3,0),"EXTCODEHASH":(1,1),"BLOCKHASH":(1,1),"POP":(1,0),"MLOAD":(1,1),"MSTORE":(2,0),"MSTORE8":(2,0),"SLOAD":(1,1),"SSTORE":(2,0),"JUMP":(1,0),"JUMPI":(2,0),"JUMPDEST":(0,0),"CREATE":(3,1),"CALL":(7,1),"CALLCODE":(7,1),"RETURN":(2,0),"DELEGATECALL":(6,1),"CREATE2":(4,1),"STATICCALL":(6,1),"REVERT":(2,0),"INVALID":(0,0),"SELFDESTRUCT":(1,0)}
for o in "ADDRESS ORIGIN CALLER CALLVALUE CALLDATASIZE CODESIZE GASPRICE RETURNDATASIZE COINBASE TIMESTAMP NUMBER DIFFICULTY GASLIMIT CHAINID SELFBALANCE BASEFEE PC MSIZE GAS PUSH0".split(): IO[o]=(0,1)
END={"STOP","RETURN","REVERT","INVALID","SELFDESTRUCT","JUMP"}
def clean(h):
    h=re.sub(r"__.{38}","0"*40,h.strip().removeprefix("0x")); h=re.sub(r"[^0-9a-fA-F]","0",h); h=h[:len(h)//2*2]
    b=bytes.fromhex(h)
    # strip CBOR metadata (a165627a7a72305820.. / a264697066735822..)
    for m in (b"\xa1\x65bzzr",b"\xa2\x65bzzr",b"\xa2\x64ipfs",b"\xa3\x65bzzr",b"\xa1\x65bzzr0"):
        i=b.rfind(m)
        if i>0 and len(b)-i<120: b=b[:i]
    return b
def disasm(b):
    out=[];i=0;n=len(b)
    while i<n:
        o=b[i]
        if 0x60<=o<=0x7f:
            k=o-0x5f; out.append((i,"PUSH",int.from_bytes(b[i+1:i+1+k],"big"))); i+=1+k
        elif 0x80<=o<=0x8f: out.append((i,"DUP",o-0x7f)); i+=1
        elif 0x90<=o<=0x9f: out.append((i,"SWAP",o-0x8f)); i+=1
        elif 0xa0<=o<=0xa4: out.append((i,"LOG",o-0xa0)); i+=1
        else: out.append((i,OPS.get(o,"INVALID"),None)); i+=1
    return out
def cfg(b,maxvisit=1000,maxsteps=200000):
    ins=disasm(b); blocks={}; cur=[]
    for x in ins:
        if x[1]=="JUMPDEST" and cur: blocks[cur[0][0]]=cur; cur=[]
        cur.append(x)
        if x[1] in END or x[1]=="JUMPI": blocks[cur[0][0]]=cur; cur=[]
    if cur: blocks[cur[0][0]]=cur
    starts=sorted(blocks); nxt={a:c for a,c in zip(starts,starts[1:])}
    jd={s for s in starts if blocks[s][0][1]=="JUMPDEST"}
    E=set(); reach=set(); unres=set(); seen={}; Q=deque([(0,())]) if starts else deque(); steps=0; trunc=False
    while Q:
        s,st=Q.popleft(); key=tuple(v if v in jd else None for v in st[-24:]); v=seen.setdefault(s,set())
        if key in v: continue
        if len(v)>=maxvisit: trunc=True; continue
        v.add(key); reach.add(s); steps+=1
        if steps>maxsteps: trunc=True; break
        S=list(st); tgt=None; jumped=False; ok=True
        def pop(): return S.pop() if S else None
        for pc,op,a in blocks[s]:
            if op=="PUSH": S.append(a)
            elif op=="DUP": S.append(S[-a] if len(S)>=a else None)
            elif op=="SWAP":
                if len(S)<a+1: S[:0]=[None]*(a+1-len(S))
                S[-1],S[-1-a]=S[-1-a],S[-1]
            elif op=="LOG":
                for _ in range(a+2): pop()
            elif op in("JUMP","JUMPI"):
                tgt=pop(); jumped=True
                if op=="JUMPI": pop()
            elif op in("ADD","SUB","AND"):
                x,y=pop(),pop(); S.append(None if x is None or y is None else (x+y if op=="ADD" else x-y if op=="SUB" else x&y)%(1<<256))
            else:
                p,q=IO.get(op,(2,1))
                for _ in range(p): pop()
                S+= [None]*q
        last=blocks[s][-1][1]; S=S[-64:]; succ=[]
        if jumped:
            if tgt in jd: succ.append(tgt)
            elif tgt is None: unres.add(s)
        if last not in END and s in nxt: succ.append(nxt[s])
        for t in succ: E.add((s,t)); Q.append((t,tuple(S)))
    return dict(blocks={s:[o for _,o,_ in blocks[s]] for s in reach},edges=E,unresolved=len(unres),truncated=trunc,nblocks_total=len(blocks),ins=ins)

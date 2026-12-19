#!/usr/bin/env python3
"""Trace all code in a decrypted FT1D/FT1XD image and write an annotated listing.

    python3 tools/trace.py image.bin listing.txt

Follows the reset and interrupt vectors, calls, jump tables and code pointers, then recovers routines
that sit behind inline data by pattern. Calls through RAM pointers cannot be resolved and are counted.
The listing is derived from Yaesu's firmware: keep it private, do not commit it.
"""
import collections, os, re, struct, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ft1d_patcher.disasm import run as objdump_run

if len(sys.argv) != 3:
    raise SystemExit(__doc__)
f, OUT = sys.argv[1:]
d = open(f, "rb").read()
END = len(d.rstrip(b"\xff"))
END += END & 1
W=lambda a:struct.unpack_from('>I',d,a)[0]
cache={}
def feed(t,lim=None):
    last=None;tmp={}
    for l in t.splitlines():
        m=re.match(r'\s*([0-9a-f]+):\t([0-9a-f ]+)\t?(.*)$',l)
        if not m: continue
        a=int(m[1],16);n=len(m[2].split())
        if m[3].strip(): last=a;tmp[a]=[n,m[3].strip()]
        elif last is not None: tmp[last][0]+=n
    for x,v in tmp.items():
        if lim is None or x<lim: cache.setdefault(x,tuple(v))
feed(objdump_run(f))
def dec(a):
    if a not in cache: feed(objdump_run(f,a,a+128),a+100)
    return cache.get(a,(2,'.word'))
code={};own={}   # own: byte -> insn start
funcs=collections.Counter();tables={};unres={};bad=[]
def tgt(t):
    m=re.search(r'\(0x([0-9a-f]+)\)',t) or re.search(r'@0x([0-9a-f]+):24',t); return int(m[1],16) if m else None
def succ(a,hist):
    n,t=dec(a);op=t.split()[0];x=tgt(t);base=op.split('/')[0]
    nxt=[a+n];out=[];call=False;end=False
    if base in('jsr','bsr') or op in('bsr/bs','bsr/bc'):
        if x is not None: out.append((x,True))
        else: out+= [(v,True) for v in ind(a,t,hist)]
    elif base=='jmp':
        end=True
        if x is not None: out.append((x,False))
        else: out+=[(v,False) for v in ind(a,t,hist)]
    elif op in('bra','bra/s'):
        end=True
        if x is not None: out.append((x,False))
        else: unres[a]=t
        if op=='bra/s': out.append((a+n,'slot'))
    elif op[0]=='b' and x is not None and not op.startswith(('bset','bclr','btst','bld','bst','bnot','band','bor','bxor','bild','bist')): out.append((x,False))
    elif base in('rts','rte') : end=True
    return n,t,op,out,end
def ind(a,t,hist):
    r=re.search(r'@(er\d)',t)
    r=r and r[1]
    for h in reversed(hist[-8:]):
        n,ht=h
        m=re.search(r'mov\.l\t@\(0x([0-9a-f]+):(?:16|32),er\d\),'+str(r)+r'$',ht)
        if m:
            b=int(m[1],16); 
            if b<END:
                if b not in tables:
                    v=[];k=b
                    while k+4<=END and 0x400<=W(k)<END and W(k)%2==0 and (k==b or k not in tables): v.append(W(k));k+=4
                    tables[b]=v
                return tables[b]
        m=re.search(r'mov\.l\t#0x([0-9a-f]+),'+str(r)+'$',ht)
        if m and 0x400<=int(m[1],16)<END: return [int(m[1],16)]
        if re.search(','+str(r)+'$',ht): break
    unres[a]=t; return []
def trace(seeds,C,commit=True):
    """trace into dict C. returns False on invalid (speculative)"""
    work=[(s,None) for s in seeds]
    while work:
        a,k=work.pop()
        if k=='slot':
            if a not in C and a not in code: C[a]=dec(a)
            continue
        hist=[]
        while True:
            if not(0x400<=a<END) or a&1:
                if commit: bad.append((a,'range'));break
                return False
            if a in C or a in code: break
            if any(q in own for q in range(a,a+2)) and own.get(a)!=a:
                if commit: bad.append((a,'overlap'));break
                return False
            n,t,op,out,end=succ(a,hist)
            if op.startswith('.word') or (op=='nop' and len(hist)>40 and all(h[1]=='nop' for h in hist[-40:])):
                if commit: bad.append((a,'undef'));break
                return False
            C[a]=(n,t);hist.append((n,t))
            for x,c in out:
                work.append((x,c if c=='slot' else None))
                if c is True: funcs[x]+=1
            if end: break
            a+=n
    return True
def commit(C):
    for a,(n,t) in C.items():
        code[a]=(n,t)
        for q in range(a,a+n): own[q]=a
vec=sorted({v for v in struct.unpack('>256I',d[:1024]) if 0x400<=v<END and v%2==0})
for v in vec: funcs[v]+=1
C={};trace(vec,C);commit(C);print('reset+vectors',len(code),'bytes',len(own),'bad',len(bad),'unres',len(unres))
def isptrlike(v): return 0x484<=v<END and v%2==0
def validate(s,minlen=1):
    sf=funcs.copy();st=dict(tables);su=dict(unres);C={}
    ok=trace([s],C,False)
    if ok and len(C)>=minlen: commit(C);return True
    funcs.clear();funcs.update(sf);tables.clear();tables.update(st);unres.clear();unres.update(su);return False
# phase 2 code pointers loaded as immediates / pointer tables; phase 3 gap after terminator
def after_end(v): # does v follow a terminator (known code end) or begin after data
    p=own.get(v-1)
    return p is not None and re.match(r'(rts|rte|jmp|bra)',code[p][1]) is not None
rejected=set()
for rnd in range(40):
    b0=len(own)
    imm=set()
    for a,(n,t) in list(code.items()):
        for m in re.findall(r'#0x([0-9a-f]+)',t):
            v=int(m,16)
            if n>=6 and isptrlike(v) and v not in own: imm.add((v,a))
    # immediate used as function pointer: prologue or store; validate
    for v,a in sorted(imm):
        if v not in own and v not in rejected:
            if (d[v:v+2] in(b'\x01\x00',b'\x01\x10',b'\x01\x20',b'\x01\x30') and d[v+2]==0x6d) or after_end(v):
                if validate(v): funcs[v]+=1
                else: rejected.add(v)
    # pointer tables in gaps
    i=0x400
    while i<END-8:
        if i in own: i+=2;continue
        k=0
        while i+4*k+4<=END and (i+4*k) not in own and isptrlike(W(i+4*k)): k+=1
        if k>=3:
            vs=[W(i+4*q) for q in range(k)]
            good=sum(v in code or after_end(v) for v in vs)
            if good*2>=k:
                for v in vs:
                    if v not in own and v not in rejected and (after_end(v)):
                        if validate(v): funcs[v]+=1
                        else: rejected.add(v)
            i+=4*k
        else:i+=2
    # gaps directly after a terminator, or C prologues
    i=0x484
    while i<END-2:
        if i not in own and i not in rejected:
            pro=(d[i]==1 and d[i+1] in(0,0x10,0x20,0x30) and d[i+2]==0x6d and d[i+3]>=0xf0) 
            if pro and validate(i,4): funcs[i]+=0
            elif after_end(i):
                if not validate(i,3): rejected.add(i)
            elif pro: rejected.add(i)
        i+=2
    print('round',rnd,'bytes',len(own),'unres',len(unres),'bad',len(bad))
    if len(own)==b0: break
# phase 4: code after inline data inside gaps
def plaus(s):
    sf=funcs.copy();st=dict(tables);su=dict(unres);C={}
    ok=trace([s],C,False)
    good=False
    if ok:
        ts=[t for n,t in C.values()]
        calls=0;hit=False
        for a,(n,t) in C.items():
            x=tgt(t);o=t.split()[0]
            if o in('jsr','bsr','jmp') and x is not None and x in code: calls+=1
        rts=any(t.startswith(('rts','rte')) for t in ts)
        absr=sum(bool(re.search(r'@0x[89a-f][0-9a-f]{3}:16',t)) for t in ts)
        junk=sum(bool(re.match(r'(daa|das|subx|addx|xorc|orc|ldc|stc|sleep|rotx|.*@0x[0-9a-f]+:8)',t)) for t in ts)
        good=(calls>=1 or (rts and (absr>=1 or len(C)>=5))) and junk*4<=len(C)
        if 0x367a6<=s<0x61634: good=good and calls>=1 and rts
    if good: commit(C);return True
    funcs.clear();funcs.update(sf);tables.clear();tables.update(st);unres.clear();unres.update(su);return False
spec=[]
for rnd in range(6):
    b0=len(own);i=0x484
    while i<END-2:
        if i not in own and (i+1) not in own and plaus(i): spec.append(i);funcs[i]+=0
        i+=2
    print('phase4',rnd,len(own),'starts',len(spec))
    if len(own)==b0: break
xref=collections.defaultdict(list)
for a,(n,t) in sorted(code.items()):
    for m in set(re.findall(r'(?:#|@|\()0x([0-9a-f]+)',t)):
        if int(m,16) in funcs: xref[int(m,16)].append(a)
with open(OUT,'w') as o:
    prev=None
    for a in sorted(code):
        n,t=code[a]
        if prev is not None and a>prev: o.write('\n; data %06x-%06x (%d bytes)\n'%(prev,a,a-prev))
        if a in funcs: o.write('\nsub_%06x:   ; from %s\n'%(a,', '.join('%06x'%x for x in xref[a][:12]) or 'table/vector'))
        o.write('%06x  %-20s %s\n'%(a,d[a:a+n].hex(),t)); prev=a+n
print('%d instructions, %d bytes of code, %d of other data, %d invalid, %d unresolved indirect calls'%(len(code),len(own),END-0x400-len(own),len(bad),len(unres)))

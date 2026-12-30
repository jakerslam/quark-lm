import operator, pickle
from time import process_time_ns as now

OPS = {'^':operator.xor,'&':operator.and_,'|':operator.or_}
ONE = (1<<32)-1
P = [sum(((x>>i)&1)<<x for x in range(32)) for i in range(5)]
BASE = dict(zip(P+[ONE],range(6)))


def execute(e, xs, unit):
    if isinstance(e,int):
        return unit if e==5 else xs[e]
    op,a,b=e
    return OPS[op](execute(a,xs,unit),execute(b,xs,unit))


def compile_anf(y,bank):
    coeff=[y>>i&1 for i in range(32)]
    for b in (1,2,4,8,16):
        for m in range(32):
            if m&b:
                coeff[m]^=coeff[m^b]
    used=set()
    work=0
    result=None
    for m,bit in enumerate(coeff):
        if not bit:
            continue
        code,key=5,ONE
        for i,x in enumerate(P):
            if m>>i&1:
                key &= x
                if key in bank:
                    code=bank[key]
                    used.add(key)
                elif code==5:
                    code=i
                else:
                    code=('&',code,i)
                    work+=1
        if result is None:
            result=code
        else:
            result=('^',result,code)
            work+=1
    if result is None:
        result=('^',0,0)
        work+=1
    return result,work,sorted(used)


def synth(y, bank, limit, direct=False):
    if not limit:
        return None,0,[]
    if direct:
        return compile_anf(y,bank)
    pool={**BASE,**bank}
    dep={v:({v} if v in bank else set()) for v in pool}
    if y in pool:
        return pool[y],0,list(dep[y])
    levels=[list(pool)]
    work=0
    while levels[-1]:
        d=len(levels)
        new=[]
        for i in range((d+1)//2):
            j=d-i-1
            for u in levels[i]:
                for v in levels[j]:
                    if i==j and u>v:
                        continue
                    for op,fn in OPS.items():
                        work+=1
                        w=fn(u,v)
                        if w not in pool:
                            pool[w]=(op,pool[u],pool[v])
                            dep[w]=dep[u]|dep[v]
                            if w==y:
                                return pool[w],work,sorted(dep[w])
                            new.append(w)
                        if work>=limit:
                            return None,work,[]
        levels.append(new)
    return None,work,[]


def store(bank,e,parts):
    if isinstance(e,int):
        return
    if parts:
        store(bank,e[1],True)
        store(bank,e[2],True)
    key=execute(e,P,ONE)
    if key not in BASE:
        bank.setdefault(key,e)


def observe(ask,allowed,quota):
    live=P[:]
    seen=[]
    todo=allowed
    while todo and len(seen)<quota:
        diff=(live[0]^live[1])&todo if len(live)>1 else 0
        mask=diff or todo
        x=0 if not seen else (mask&-mask).bit_length()-1
        y=ask(x)
        seen.append((x,y))
        todo ^= 1<<x
        live=[p for p in live if p>>x&1==y]
    if len(seen)<quota:
        seen.append((0,ask(0)))
        if seen[-1][1]!=seen[0][1]:
            return seen,live,'conflict'
    return seen,live,('restricted' if allowed!=ONE else 'observations') if todo or allowed!=ONE else None


def run(jobs,arm,noise=()):
    start=now()
    bank={}
    history=[]
    rows=[]
    origins={}
    for index,(ask,allowed,quota,limit,deploy,names) in enumerate(jobs):
        t=now()
        seen,live,status=observe(ask,allowed,quota)
        tick=now()
        rebuilt=0
        if arm=='examples':
            bank={}
            for past in history:
                if len(past)==33 and past[0]==past[-1]:
                    old=sum(y<<x for x,y in past[:32])
                    proc,n,_=synth(old,bank,3000-rebuilt)
                    rebuilt+=n
                    if proc is not None:
                        store(bank,proc,True)
        active={**dict(noise),**bank}
        a=now()
        proc=None
        work=0
        deps=[]
        if not status:
            y=sum(b<<x for x,b in seen[:32])
            if live:
                proc=P.index(live[0])
            else:
                proc,work,deps=synth(y,active,max(0,limit-rebuilt),arm=='compiler')
            status='exact' if proc is not None else 'budget'
        b=now()
        if proc is not None:
            assert execute(proc,P,ONE)==y
        c=now()
        pred=deploy(proc,execute) if proc is not None else None
        d=now()
        parents=sorted({origins[v] for v in deps if v in origins})
        history.append(seen)
        if arm=='latest':
            bank={}
        if proc is not None and arm not in ('fresh','examples','drop'+str(index)):
            if arm=='irrelevant':
                def rotate(e):
                    if isinstance(e,int):
                        return (e+2)%5 if e<5 else e
                    return (e[0],rotate(e[1]),rotate(e[2]))
                proc_to_keep=rotate(proc)
            else:
                proc_to_keep=proc
            store(bank,proc_to_keep,arm not in ('latest','roots'))
            for key in bank:
                origins.setdefault(key,index)
        blob=pickle.dumps((history,bank,origins))
        assert len(blob)<=2**20
        history,bank,origins=pickle.loads(blob)
        rows.append(dict(names=names,status=status,seen=seen,initial=live,proc=proc,pred=pred,
                         parents=parents,deps=deps,work=work,rebuilt=rebuilt,
                         active=len(active),size=len(blob),observe=tick-t,activate=a-tick,
                         search=b-a,verify=c-b,execute=d-c,maintain=now()-d,ns=now()-t))
    return rows,now()-start

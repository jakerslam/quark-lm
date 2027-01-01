from fractions import Fraction
from random import Random

FAMILIES=("reservoir","circuit","lever","work")

def fixture(seed,domain):
    r=Random(seed)
    a,b,c,d=[r.randrange(1,21) for _ in range(4)]
    if domain=="reservoir":
        slack=r.choice([0,1,a*b*c//d,a*b*c//d+1])
        fields=[("length","m",a),("width","m",b),("depth","m",c),("rate","m3/s",d),("start","s",b),("deadline","s",b+slack)]
        goal="on_time"
        truth=a*b*c<=slack*d
    elif domain=="circuit":
        heat=a*a*d*(Fraction(1,b)+Fraction(1,c))
        cap=max(0,int(heat)+r.randrange(-2,3))
        fields=[("voltage","V",a),("r1","ohm",b),("r2","ohm",c),("duration","s",d),("budget","J",cap)]
        goal="parallel_within_budget"
        truth=heat<=cap
    elif domain=="lever":
        moment=max(0,a*b+r.randrange(-4,5))
        fields=[("moment","N*m",moment),("force","N",a),("clearance","m",b)]
        goal="fits"
        truth=moment<=a*b
    else:
        cap=max(0,a*b+r.randrange(-6,7))
        fields=[("force","N",a),("distance","m",b),("budget","J",cap)]
        goal="within_budget"
        truth=a*b<=cap
    facts=[dict(id=f"fact{i}-{r.randrange(10**6)}",role=domain+"."+role,type=kind,value=value) for i,(role,kind,value) in enumerate(fields)]
    facts.append(dict(id="noise",role="unrelated",type=fields[0][1],value=99))
    r.shuffle(facts)
    return dict(objective=domain+"."+goal,facts=facts),truth

"""Frozen synthetic specifications and independent exact reference equations."""
import random
from fractions import Fraction

FAMILIES={
 'parallel-energy':(['V','ohm','ohm','s','J'],'bool','electrical.parallel'),
 'load-fit':(['N*m','N','m'],'bool','mechanics.required_arm'),
 'reservoir-deadline':(['m','m','m','m3/s','s','s'],'bool','spatial.volume'),
}
RECIPES={
 'parallel-energy':('electrical.energy_within',('electrical.energy',('electrical.power',0,('electrical.current',0,('electrical.parallel',1,2))),3),4),
 'load-fit':('spatial.fits_axis',('mechanics.required_arm',0,1),2),
 'reservoir-deadline':('temporal.by_deadline',('temporal.finish',4,('temporal.fill_duration',('spatial.volume',0,1,2),3)),5),
}

def sample(name,seed,count):
    rng=random.Random(seed)
    for _ in range(count):
        if name=='parallel-energy':
            v,r,s,t=(rng.randrange(1,16) for _ in range(4))
            energy=Fraction(v*v*t*(r+s),r*s)
            limit=int(energy)+rng.randrange(-5,6)
            yield (v,r,s,t,max(0,limit)),energy<=max(0,limit)
        elif name=='load-fit':
            f,d=rng.randrange(1,16),rng.randrange(1,16)
            target=f*d+rng.randrange(-4,5)
            yield (max(0,target),f,d),max(0,target)<=f*d
        else:
            a,b,c,q,start=(rng.randrange(1,12) for _ in range(5))
            limit=start+(a*b*c)//q+rng.randrange(-3,5)
            yield (a,b,c,q,start,limit),a*b*c<=(limit-start)*q

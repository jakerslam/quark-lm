"""Post-lock robustness. Change only cap and remove sorted operation bias."""
import inspect,random,loop,hashlib,statistics as st
ns=vars(loop).copy()
exec(inspect.getsource(loop.run).replace('len(steps) + 4','len(steps)*len(ids)'),ns)
for width in (8,128):
 for a in ('loop','planner','memo','blind','weighted'):
  rows=[]
  for j in range(32):
   seed=int(hashlib.sha256(f'96-final-v2-{j}'.encode()).hexdigest()[:8],16)
   data=loop.world(seed,n=width,w=width,b=width)
   random.Random(seed+444).shuffle(data[0])
   c,l=ns['run'](data,a,seed)
   assert c['solved']==96
   rows.append(c)
  print(width,a,*[round(st.mean(c[k] for c in rows),3) for k in ('solved','attempts','price','cpu')])

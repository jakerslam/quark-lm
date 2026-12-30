import sys,json,random,pickle,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from experiment import Network,catalog,clock
with open(Path(__file__).parent/'scale.jsonl','w') as out:
 for n in [100,1000,10000,100000]:
  r=random.Random(n)
  p=catalog(r,n,6)
  t=clock()
  net=Network(p,'canonical')
  build=clock()-t
  t=clock()
  blob=pickle.dumps(net)
  serial=clock()-t
  for a in [0,1,2,3,4]:
   t=clock()
   neighbors=net.neighbors(a)
   query=clock()-t
   print(json.dumps([n,a,build,serial,len(blob),query,len(neighbors),min(16,len(neighbors))/max(1,len(neighbors)),
                    sum(len(net.posts[f]) for f in net.parts[a])]),file=out)

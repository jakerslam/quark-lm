import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"c120"))
from trial import load,FAMILIES,sample,synth,execute
if __name__=="__main__":
 m=load()
 name="reservoir-deadline"
 records={k:r for k,r in m.records.items() if k.split(".")[0] in ("math","logic","mechanics","electrical","spatial","temporal")}
 cases=list(sample(name,20,6))
 expr,n=synth(records,m.call,*FAMILIES[name][:2],cases)
 hold=list(sample(name,json.loads((Path(__file__).resolve().parents[1]/"c120"/"seed.json").read_text()),96))
 print(expr,n,cases)
 print("correct",sum(execute(expr,x,m.call) is y for x,y in hold),"always true",sum(y for x,y in hold))

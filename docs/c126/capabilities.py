"""Exact reference tournament and portable replay for new canonical objectives."""

import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
from random import Random
import sys
from time import process_time_ns

HERE=Path(__file__).resolve().parent
RUNTIME=HERE.parents[0]/"synthetic"/"cumulative"
sys.path.insert(0,str(RUNTIME))
from formulation import catalog, formulate, execute, solve
from model import Model, encode, load


def request(objective, fields):
    return dict(objective=objective,facts=[dict(id=role,role=role,type=kind,value=encode(value))
                                           for role,kind,value in fields])


def cases(seed):
    r=Random(seed)
    r1,r2,r3=(Fraction(r.randint(1,15),r.randint(1,5)) for _ in range(3))
    v=Fraction(r.randint(-24,24),r.randint(1,5))
    elapsed=Fraction(r.randint(0,20),r.randint(1,4))
    # Compute total power from separate current paths and the ideal source.
    power=v*(v/(r1+r2)+v/r3)
    energy=power*elapsed
    budget=max(0,energy+r.choice([-1,0,1]))
    circuit=[("mixed.r1","ohm",r1),("mixed.r2","ohm",r2),("mixed.r3","ohm",r3),
             ("mixed.voltage","V",v),("mixed.duration","s",elapsed),
             ("mixed.steady","bool",True),("mixed.budget","J",budget)]
    for goal,want in (("mixed.power",power),("mixed.energy",energy),("mixed.within_budget",energy<=budget)):
        yield request(goal,circuit),encode(want)
    velocity, acceleration=(Fraction(r.randint(-15,15),r.randint(1,5)) for _ in range(2))
    # Integrate the straight-line velocity graph by trapezoidal area.
    end=velocity+acceleration*elapsed
    motion=[("kinematics.initial_velocity","m/s",velocity),("kinematics.acceleration","m/s2",acceleration),
            ("kinematics.duration","s",elapsed),("kinematics.constant","bool",True)]
    for goal,want in (("kinematics.displacement",(velocity+end)*elapsed/2),
                      ("kinematics.final_velocity",end)):
        yield request(goal,motion),encode(want)


def answer(result,objective):
    if result["status"]=="verified":
        return result["values"][objective]
    if result["status"]=="formulated":
        return result["answer"]["values"]["derived:"+objective]
    raise AssertionError(result)


def timer(function):
    start=process_time_ns()
    data=function()
    return data,process_time_ns()-start


def main(seeds,out):
    model=load()
    index=catalog(model)
    restored=Model(json.loads(json.dumps(model.export())))
    counts=Counter()
    with out.open("w") as result_file:
        for seed in seeds:
            for task,expected in cases(seed):
                scope=task["objective"]
                recipe,prepare=timer(lambda:formulate(model,task,index))
                result,execute_ns=timer(lambda:execute(model,recipe))
                actual,verify=timer(lambda:answer(result,scope))
                assert actual==expected and type(actual) is type(expected)
                assert answer(solve(restored,task,index),scope)==expected
                counts[scope]+=1
                print(json.dumps([seed,task,expected,actual,prepare,execute_ns,verify]),
                      file=result_file)
    print(dict(counts))
    print("canonical and portable restored requests",sum(counts.values()))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--seeds",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    main(json.loads(args.seeds.read_text()),args.output)

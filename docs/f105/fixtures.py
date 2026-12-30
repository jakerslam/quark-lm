"""Compile supplied domain facts and local laws to the common action model."""
import random
from planner import Action,Problem

def delivery(seed, combined):
    rng = random.Random(seed)
    objects = [tuple(rng.randrange(1,5) for _ in range(2)) for _ in range(6)]
    widths = [rng.randrange(1,5) for _ in range(4)]
    costs = [rng.randrange(1,4) for _ in widths]
    target = rng.randrange(len(objects))
    deadline = rng.randrange(9,24)
    # selected ID, position, orientation, preparation flag, calibration flag.
    actions = [Action(f'choose {i}', ((0,-1),), ((0,i),)) for i in range(len(objects))]
    for location in range(5):
        for orientation in (0,1):
            actions.append(Action(f'turn {location} {orientation}', ((1,location),(2,orientation)),
                                  ((2,1-orientation),),1+(location%2)))
    for i,dimensions in enumerate(objects):
        for location,(width,cost) in enumerate(zip(widths,costs)):
            for orientation,size in enumerate(dimensions):
                if size <= width:
                    requirements = ((0,i),(1,location),(2,orientation))
                    if combined and location==2:
                        requirements += ((3,1),)
                    if combined and location==3:
                        requirements += ((4,1),)
                    actions.append(Action(f'move {i} {location} {orientation}',requirements,((1,location+1),),cost))
    if combined:
        actions.extend((
            Action('prepare',((1,1),(3,0)),((3,1),),2,rng.randrange(0,7),rng.randrange(8,14)),
            Action('calibrate',((3,1),(4,0)),((4,1),),2,rng.randrange(3,9),rng.randrange(12,20)),
        ))
    return Problem((-1,0,0,0,0),((0,target),(1,4)),deadline,tuple(actions))

def arithmetic(seed):
    rng=random.Random(seed)
    a,b,target=(rng.randrange(12) for _ in range(3))
    # Bound each register to 0..11. Provide typed operations but no solution sequence.
    actions=[]
    for register in (0,1):
        for old in range(12):
            actions.append(Action(f'increment {register} {old}', ((register,old),), ((register,(old+1)%12),)))
            actions.append(Action(f'double {register} {old}', ((register,old),), ((register,(old*2)%12),)))
    for x in range(12):
        for y in range(12):
            actions.append(Action(f'add {x} {y}', ((0,x),(1,y)), ((0,(x+y)%12),)))
    return Problem((a,b),((0,target),(1,b)),rng.randrange(0,6),tuple(actions))

def temporal(seed):
    rng=random.Random(seed)
    actions=[]
    for key in range(4):
        requires=((key,0),) + (((key-1,1),) if key and rng.choice((True,False)) else ())
        actions.append(Action(str(key),requires,((key,1),),rng.randrange(1,5),rng.randrange(0,6),rng.randrange(7,15)))
    return Problem((0,)*4,tuple((k,1) for k in range(4)),rng.randrange(7,16),tuple(actions))

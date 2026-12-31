"""Direct fixture oracle. Uses raw facts and explicit time, bypassing compilation."""

def oracle(case, *, rotate=True, refill=True):
    if isinstance(case, tuple):
        target,limit,horizon=case
        exists=any(2*x+1==y and x+y==target for x in range(limit+1) for y in range(8))
        return ('solved',4) if exists and horizon>=4 else ('impossible',None)
    buckets=[set() for _ in range(case.horizon+1)]
    buckets[0].add((-1,0,0,case.fuel,False,False))
    unknown=False
    for time,states in enumerate(buckets):
        for parcel,room,axis,fuel,checked,delivered in states:
            if delivered and (checked or not case.inspect):
                return 'solved',time
            def put(dt, *s):
                if time+dt<=case.horizon:
                    buckets[time+dt].add(s)
            put(1,parcel,room,axis,fuel,checked,delivered)
            if parcel==-1 and room==0:
                for obj in range(len(case.objects)):
                    put(1,obj,room,axis,fuel,checked,delivered)
            if rotate:
                put(1,parcel,room,1-axis,fuel,checked,delivered)
            if room==2 and fuel<case.fuel and refill:
                put(2,parcel,room,axis,case.fuel,checked,delivered)
            fee=2 if case.fuel else 0
            if case.inspect and room==3 and not checked and fuel>=fee and 3<=time and time+2<=18:
                put(2,parcel,room,axis,fuel-fee,True,delivered)
            if room==5 and parcel in case.allowed:
                put(1,parcel,room,axis,fuel,checked,True)
            if parcel==-1:
                continue
            for _,u,v,width,dt,need,opens,closes in case.edges:
                if u!=room or time<opens or fuel<need or time+dt>case.horizon:
                    continue
                if closes is not None and time+dt>closes:
                    continue
                if width is None:
                    unknown=True
                elif case.objects[parcel][axis]<=width:
                    put(dt,parcel,v,axis,fuel-need,checked,delivered)
    return ('unknown' if unknown else 'impossible'),None

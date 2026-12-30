from trial import truth,fixture,check
from learn import *
for law,values in [(('^',0,1),[0,1,1,0]),(('|',0,1),[0,1,1,1]),
                   (('&',0,1),[0,0,0,1]),(('^',0,5),[1,0,1,0])]:
    for x in range(32):
        expected=values[x%4]
        assert truth(law,x)==execute(law,[x>>i&1 for i in range(5)],1)==expected
for y in [0,ONE,0x12345678,0xaaaaaaaa,0xf00ff00f]:
    e,_,_=compile_anf(y,{})
    assert all(truth(e,i)==(y>>i&1) for i in range(32))
for arm in ['compiler','full','examples','fresh']:
    jobs,answers=fixture(0,False)
    rows,_=run(jobs,arm)
    check(rows,answers)
    if arm=='compiler':
        assert all(row['status']=='exact' for row in rows[:4])
print('reference checks passed')

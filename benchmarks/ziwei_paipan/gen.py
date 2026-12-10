import random, json
random.seed(20261210)
cases=[]
for i in range(3000):
    y=random.randint(1920,2040); m=random.randint(1,12); d=random.randint(1,28); h=random.randint(0,23); g=random.choice("男女")
    cases.append(dict(y=y,m=m,d=d,h=h,g=g))
json.dump(cases,open('benchmarks/ziwei_paipan/out/cases.json','w'))

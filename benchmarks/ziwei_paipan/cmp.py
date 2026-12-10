import json, sys, collections
sys.path.insert(0,'.')
from yixue import ziwei as Z
from yixue.common import ZHI
cases=json.load(open('benchmarks/ziwei_paipan/out/cases.json')); iz=json.load(open('benchmarks/ziwei_paipan/out/iz.json'))
NAME={"地空":"天空"}
MAINS=["紫微","天机","太阳","武曲","天同","廉贞","天府","太阴","贪狼","巨门","天相","天梁","七杀","破军"]
AUX=["文昌","文曲","左辅","右弼","天魁","天钺","禄存","擎羊","陀罗","天马","火星","铃星","地劫","天空","天刑","天姚","红鸾","天喜","天伤","天使"]
stat=collections.Counter(); tot=collections.Counter(); ex=collections.defaultdict(list)
def chk(k,ok,info):
    tot[k]+=1; stat[k]+=ok
    if not ok and len(ex[k])<4: ex[k].append(info)
for c,a in zip(cases,iz):
    zi = c['h']==23   # 晚子时：两家换日规则不同，单列
    grp = '晚子' if zi else '一般'
    o=Z.paipan(c['y'],c['m'],c['d'],c['h'],0,c['g'])
    leap = '闰' in o.lunar
    tag=(grp,'闰月' if leap else '')
    info=(c, o.lunar, a['lunar'])
    chk(('命宫',)+tag, ZHI[o.ming]==a['ming'], info)
    chk(('身宫',)+tag, ZHI[o.shen]==a['shen'], info)
    chk(('五行局',)+tag, Z.JU_NAME[o.ju]==a['ju'], info)
    chk(('宫干',)+tag, all(o.stems[b]==a['pal'][ZHI[b]]['stem'] for b in range(12)), info)
    pos={}; mut={}
    for br,p in a['pal'].items():
        for n,m in p['stars']:
            if n=="天空": continue        # iztro 杂曜天空（另一颗星），不比
            pos.setdefault(NAME.get(n,n),set()).add(br)
            if m: mut[NAME.get(n,n)]='化'+m
    ours={}
    for b,ss in o.stars.items():
        for s in ss: ours.setdefault(s,set()).add(ZHI[b])
    chk(('十四主星',)+tag, all(ours.get(s)==pos.get(s) for s in MAINS), info)
    for s in AUX:
        if s in pos: chk((s,)+tag, ours.get(s)==pos.get(s), (info, ours.get(s), pos.get(s)))
    chk(('生年四化',)+tag, {k:v for k,v in o.sihua.items()}=={k:v for k,v in mut.items()}, (info,o.sihua,mut))
    rng={ZHI[b]:tuple(v) for b,v in o.daxian.items()}
    chk(('大限',)+tag, all(tuple(a['pal'][br]['range'])==rng[br] for br in rng), info)
rows=sorted(tot)
for k in rows: print(k, f"{stat[k]}/{tot[k]} = {stat[k]/tot[k]:.1%}")
json.dump({str(k):v for k,v in ex.items()},open('benchmarks/ziwei_paipan/out/ex.json','w'),ensure_ascii=False,default=str)

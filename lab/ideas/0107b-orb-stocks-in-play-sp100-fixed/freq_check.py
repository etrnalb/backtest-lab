# Frequency check for 0107 (prices/volumes only, no returns, <= 2022-12-31): counts selected picks and entry-trigger touches per year.
import csv, sys
from datetime import datetime, time
from zoneinfo import ZoneInfo
from collections import defaultdict
sys.path.insert(0,'/home/b/backtest-lab/tools')
import local_engine as le
NY=ZoneInfo("America/New_York")
syms=[l for l in open('/home/b/backtest-lab/lab/universes/sp100_2016.txt') if not l.startswith('#')]
syms=' '.join(syms).split()
days=defaultdict(dict)   # sym -> date -> list of bars
for s in syms:
    d=defaultdict(list)
    for r in csv.DictReader(open(f'/home/b/backtest-lab/lab/data/5Min/{s}.csv')):
        if r['t'][:10]>'2022-12-31': break
        t=datetime.fromisoformat(r['t'].replace('Z','+00:00')).astimezone(NY)
        if t.weekday()>4: continue
        dd=t.date(); close=time(13,0) if dd in le.early_close_days(dd.year) else time(16,0)
        if time(9,30)<=t.time()<close:
            d[dd].append((t.time(),float(r['o']),float(r['h']),float(r['l']),float(r['c']),float(r['v'])))
    full={k:v for k,v in d.items() if len(v)==(42 if k in le.early_close_days(k.year) else 78)}
    days[s]=full
alld=sorted({k for s in syms for k in days[s]})
picks=defaultdict(int); touched=defaultdict(int); ndays=defaultdict(int)
hist={s:[] for s in syms}  # (date, firstvol, high, low, close, vol)
for dd in alld:
    cand=[]
    for s in syms:
        b=days[s].get(dd)
        if not b: continue
        h=hist[s]
        if h and (dd-h[-1][0]).days>10: h.clear()
        if len(h)>=14:
            last=h[-14:]
            avgv=sum(x[5] for x in last)/14; 
            trs=[]
            for i in range(len(h)-14,len(h)):
                pc=h[i-1][4] if i>0 else h[i][4]
                trs.append(max(h[i][2]-h[i][3],abs(h[i][2]-pc),abs(h[i][3]-pc)))
            atr=sum(trs)/14
            fv=sum(x[1] for x in last)/14
            rv=b[0][5]/fv if fv else 0
            if avgv>=1e6 and rv>=1.0 and b[0][4]!=b[0][1]:
                cand.append((rv,s,b))
        h.append((dd,b[0][5],max(x[2] for x in b),min(x[3] for x in b),b[-1][4],sum(x[5] for x in b)))
    cand.sort(key=lambda x:-x[0])
    for rv,s,b in cand[:5]:
        y=dd.year; picks[y]+=1
        long=b[0][4]>b[0][1]
        trig=b[0][2] if long else b[0][3]
        if any((x[2]>=trig if long else x[3]<=trig) for x in b[1:]): touched[y]+=1
    ndays[dd.year]+=1
print("year  sessions  picks  picks/day  entries(trigger touched)")
for y in sorted(picks): print(y, ndays[y], picks[y], f"{picks[y]/ndays[y]:.2f}", touched[y])

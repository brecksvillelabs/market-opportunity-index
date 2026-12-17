"""Refresh market-only measures independently of the more fragile model feeds."""
from feeds import fred,get
from settings import cutoff,stop,now
import json,pandas as pd
from pathlib import Path
from datetime import timezone
dst=Path('dist/data.js')
a=json.loads(dst.read_text().split('=',1)[1])
def rank(x,n=1260,m=126):return x.rolling(n,min_periods=m).rank(pct=True)*100
updated=[]
for k,d in a.items():
 try:
  crypto=k in ['BTC','ETH','SOL','SUI']
  sym='SUI20947-USD' if k=='SUI' else k+'-USD' if crypto else k
  f=get(sym+('.alt' if k=='SUI' else '.y'),f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1=757382400&period2={stop}&interval=1d')
  r=json.loads(f.read_text())['chart']['result'][0]
  p=pd.Series(r['indicators']['adjclose'][0]['adjclose'],index=pd.to_datetime(r['timestamp'],unit='s').normalize()).dropna().sort_index().loc[:cutoff]
  if crypto:p=p.loc[:str(now.astimezone(timezone.utc).date()-pd.Timedelta('1D'))]
  assert p.index.is_unique and p.min()>0
  v=p.pct_change().rolling(20).std()
  dd=1-p/p.rolling('365D',min_periods=60).max()
  if k in ['GLD','SLV']:
   risk=rank(v);fear=(risk+rank(dd))/2
  else:
   risk=rank(v,1825,365) if crypto else rank(fred('VIXCLS'),1260,252).reindex(p.index)
   f=(risk+(rank(dd,1825,365) if crypto else rank(dd)))/2
   fear=.7*f.rolling(20).max()+.3*(50+100*(1-v/v.rolling(20).max())).clip(0,100)
  fear=fear.dropna()
  dt=fear.index[-1];date=str(dt.date())
  if date>=d['asof'] and len(fear)>=365 and (pd.Timestamp(cutoff)-dt).days<=6:
   d.update(asof=date,dd=round(float(dd[dt]*100),1),risk=round(float(risk[dt]),1),hist={str(t.date()):round(float(x),1) for t,x in fear.tail(800).items()})
   updated.append(k)
  d['degraded']=True
 except Exception as e:
  print('::warning::'+k+' retained previous reading: '+str(e));d['degraded']=True
print('Validated independent fear feeds:',updated)
if len(updated)<5:raise RuntimeError('Too few reliable observations')
import caps
a['BTC']['basket']=caps.refresh()
dst.write_text('const DATA='+json.dumps(a,allow_nan=False,separators=(',',':')))


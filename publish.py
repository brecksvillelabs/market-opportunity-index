import pandas as pd,json,numpy as np
from settings import cutoff,now
from pathlib import Path
import metals as m
models=pd.read_csv('model.csv',index_col='date',parse_dates=True,low_memory=False)
metals=pd.read_csv('metals.csv',index_col='date',parse_dates=True)
s=pd.read_csv('summary.csv');s=s[s.period=='full']
vix=m.fred('VIXCLS')
out={}
def rank(x,n,m):return x.rolling(n,min_periods=m).rank(pct=True)*100
for k in 'SPY QQQ IWM BTC ETH SOL SUI GLD SLV'.split():
 p=m.price(k); crypto=k in ['BTC','ETH','SOL','SUI']
 if crypto:p=p.loc[:str(now.astimezone(__import__('datetime').timezone.utc).date()-pd.Timedelta('1D'))]
 dd=1-p/p.rolling('365D',min_periods=60).max()
 vol=p.pct_change().rolling(20).std()
 priceRank=rank(dd,1825,365) if crypto else rank(dd,1260,126)
 risk=rank(vol,1825,365) if crypto else rank(vix,1260,252).reindex(p.index)
 f=(priceRank+risk)/2
 fear=.7*f.rolling(20).max()+.3*(50+100*(1-vol/vol.rolling(20).max())).clip(0,100)
 evidence=[]
 if k in ['GLD','SLV']:
  z=metals[metals.asset==k];fear=z.fear;score=z.score
  name='V5 metals';risk=rank(vol,1260,126)
  ok=(score>=60)&(fear>=50)&(z.dd>=(.05 if k=='GLD' else .10))
  b=pd.read_csv('robustness.csv')
  for _,i in b[(b.asset==k)&(b.years==5)&(b.rule.isin(['Gradual','Dip','Lump','DCA','Neutral']))].sort_values('median',ascending=False).iterrows():
   evidence.append([i.rule,int(i.n),round(i['median']),round(i.beat_DCA*100,1)])
  factor=['real_yield','dollar','relative_price','rebound']+(['ratio'] if k=='SLV' else [])
 else:
  z=models[models.asset==k]
  q=s[(s.asset==k)&s.rule.isin(['V2_deep','V3','V3_div','V4','V4_div','V4_cheap'])].sort_values('med365',ascending=False)
  name=q[q.n365>=5].iloc[0].rule if q.n365.max()>=5 else 'V2_deep'
  for _,i in q.iterrows():
   if i.n365:evidence.append([i.rule,int(i.n365),round(i.med365,1),round(i.down365,1)])
  if name=='V2_deep':
   score=z.opportunity
   ok=(z.F2>=70)&(z.N2>=60)&(z.drawdown.rolling(30).max()>=(.4 if crypto else .2))&(score>=65)
   factor=['N2','health','A2']
  else:
   score=z.score4;ok=z.passes_V4
   if name=='V4_div':ok=z.passes_V4_div
   if name=='V4_cheap':ok=ok&(z.valuation>=70)
   factor=['N2','health3','valuation','A2']+(['div_90'] if name=='V4_div' else [])
 fear=fear.dropna().tail(800)
 assert len(fear)>360 and fear.between(0,100).all()
 date=fear.index[-1]
 assert (pd.Timestamp(cutoff)-date).days<=6
 out[k]=dict(hist={str(d.date()):round(float(x),1) for d,x in fear.items()},asof=str(date.date()),model=name,score=round(float(score.iloc[-1]),1),qualifies=bool(ok.iloc[-1]),scoreDate=str(z.index[-1].date()),evidence=evidence,inputs={f:round(float(z[f].iloc[-1]),1) for f in factor},dd=round(dd[date]*100,1),risk=round(risk[date],1))
 print(k,date,round(fear.iloc[-1],1),name,out[k]['scoreDate'],out[k]['score'])
dest=Path('dist/data.js')
if dest.exists():
 old=json.loads(dest.read_text().split('=',1)[1])
 for k in out:assert old[k]['asof']<=out[k]['asof'] and old[k]['scoreDate']<=out[k]['scoreDate']
import caps
out['BTC']['basket']=caps.refresh()
dest.write_text('const DATA='+json.dumps(out,allow_nan=False,separators=(',',':')))


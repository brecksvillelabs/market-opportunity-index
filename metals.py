from settings import cutoff,stop
import numpy as np,pandas as pd,json,urllib.request
from pathlib import Path
R=Path('raw');R.mkdir(exist_ok=True)
def get(k,url):
 f=R/k
 if not f.exists(): f.write_bytes(urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=100).read())
 return f
def fred(k):
 return pd.read_csv(get(k,'https://fred.stlouisfed.org/graph/fredgraph.csv?id='+k),index_col=0,parse_dates=True).iloc[:,0].dropna()
def price(k):
 sym={'BTC':'BTC-USD','ETH':'ETH-USD','SOL':'SOL-USD','SUI':'SUI20947-USD'}.get(k,k)
 par='range=5y' if k=='SUI' else 'period1=757382400&period2='+str(stop)+''
 f=get(sym+('.alt' if k=='SUI' else '.y'),f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}?{par}&interval=1d')
 r=json.loads(f.read_text())['chart']['result'][0]
 x=pd.Series(r['indicators']['adjclose'][0]['adjclose'],index=pd.to_datetime(r['timestamp'],unit='s').normalize()).dropna().loc[:cutoff]
 if k in ('BTC','ETH'):
  c=pd.read_csv(get(k.lower()+'.cm','https://raw.githubusercontent.com/coinmetrics/data/master/csv/'+k.lower()+'.csv'),index_col=0,parse_dates=True).PriceUSD.dropna()
  x=pd.concat([c[c.index<x.index.min()],x])
 assert x.index.is_unique and x.min()>0
 return x
scores=pd.read_csv('model.csv',index_col='date',parse_dates=True,low_memory=False)
rates=fred('DGS3MO').shift(freq='3D')
real=fred('DFII10').diff(63).shift(freq='5D')
usd=fred('DTWEXBGS').pct_change(63).shift(freq='10D')
def rank(x):return x.rolling(1260,min_periods=126).rank(pct=True)*100
def align(x,t):return x.reindex(t,method='ffill',tolerance=pd.Timedelta('8D'))
gold=price('GLD')
series={}; metals=[]
for k in 'GLD SLV'.split():
 p=price(k); t=p.index; dd=1-p/p.rolling('365D').max()
 if k in ('GLD','SLV'):
  v=p.pct_change().rolling(20).std()
  fear=(rank(dd)+rank(v))/2
  y=align(rank(-real),t);u=align(rank(-usd),t)
  value=rank(p.rolling(200).mean()/p)
  rebound=(50+50*p.pct_change(10)/(v*np.sqrt(10))).clip(0,100)
  ratio=rank(gold.reindex(t)/p)
  sc=.25*fear+.2*rebound+(.2*y+.15*u+.2*value if k=='GLD' else .15*y+.1*u+.1*value+.2*ratio)
  no_macro=sc-(.2*y+.15*u-17.5 if k=='GLD' else .15*y+.1*u-12.5)
  z=pd.DataFrame(dict(asset=k,fear=fear,real_yield=y,dollar=u,relative_price=value,rebound=rebound,ratio=ratio,score=sc,neutral=no_macro,dd=dd)).dropna(subset=['score'])
  metals.append(z.rename_axis('date').reset_index())
  floor=.05 if k=='GLD' else .10
  trigger=(dd>=floor)&(fear>=50)
  alt=no_macro.where(trigger,0)
  level=sc.where(trigger,0)
  t=z.index
 else:
  z=scores[scores.asset==k];t=z.index
  level=z.score4.where(z.passes_V4,0);alt=level
 assert p.loc[t].index.equals(t)
 steps=[.05,.1,.15,.2] if k=='GLD' else [ .2,.3,.4,.5] if k in ['BTC','ETH','SOL','SUI'] else [.1,.15,.2,.25]
 a=pd.DataFrame(dict(price=p.loc[t],dd=dd.loc[t],signal=level.loc[t],neutral=alt.loc[t]))
 a['dip']=np.searchsorted(steps,a.dd,side='right')
 for name in ['signal','neutral']:a[name]=np.searchsorted([60,65,70,75],a[name],side='right')
 series[k]=a
pd.concat(metals).to_csv('metals.csv',index=False,float_format='%.5f')

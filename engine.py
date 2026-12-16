from settings import cutoff,stop
"""MFOI historical proxy study. Run with Python, pandas 2.2, numpy, openpyxl and urllib."""
import pandas as pd, numpy as np,json,urllib.request
from pathlib import Path
R=Path('raw'); R.mkdir(exist_ok=True)
day=pd.Timedelta(days=1)
def get(name,url):
 f=R/name
 if not f.exists():
  req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"});f.write_bytes(urllib.request.urlopen(req,timeout=100).read())
 return f
def fred(x):
 return pd.read_csv(get(x,'https://fred.stlouisfed.org/graph/fredgraph.csv?id='+x),index_col=0,parse_dates=True).iloc[:,0].dropna()
def rank(x,n=1260,m=252):
 return x.rolling(n,min_periods=m).rank(pct=True)*100
def lag(x,n):
 s=x.dropna().shift(freq=n*day); return s.reindex(p.index,method='ffill',tolerance=7*day).where(p.index<=s.index.max())
news=pd.read_excel(get('news.xlsx','https://www.frbsf.org/wp-content/uploads/news_sentiment_data.xlsx'),sheet_name='Data',index_col=0).iloc[:,0]
N=rank(-news,1825,365)
V=rank(fred('VIXCLS'))
b=fred('BAA10Y')
credit=((b-1.5)*25+50*b.diff(21).clip(lower=0)).clip(0,100)
audit=[]; yields=fred("DGS2")
out=[];bottoms=[];stats=[];daily=[]
H=[30,90,180,365,1095]
for asset in 'SPY QQQ IWM BTC ETH SOL SUI'.split():
 crypto=asset in ['BTC','ETH','SOL','SUI']
 symbol='SUI20947-USD' if asset=='SUI' else asset+('-USD' if crypto else '')
 param='range=5y' if asset=='SUI' else 'period1=757382400&period2='+str(stop)+''
 f=get(symbol+('.alt' if asset=='SUI' else '.y'),f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?{param}&interval=1d')
 r=json.loads(f.read_text())['chart']['result'][0]
 p=pd.Series(r['indicators']['adjclose'][0]['adjclose'],index=pd.to_datetime(r['timestamp'],unit='s').normalize()).dropna().sort_index().loc[:cutoff]
 if crypto:p=p.loc[:str(pd.Timestamp.now(tz="UTC").date()-pd.Timedelta(days=1))]
 if asset in ['BTC','ETH']:
  cm=pd.read_csv(get(asset.lower()+'.cm','https://raw.githubusercontent.com/coinmetrics/data/master/csv/'+asset.lower()+'.csv'),index_col=0,parse_dates=True)
  c=cm.PriceUSD.dropna(); p=pd.concat([c[c.index<p.index[0]],p])
  activity=cm.AdrActCnt.rolling(30).mean()
 elif crypto:
  chain={'SOL':'Solana','SUI':'Sui'}[asset]
  st=json.loads(get(chain+'.st','https://stablecoins.llama.fi/stablecoincharts/'+chain).read_text())
  activity=pd.Series({pd.Timestamp(int(x['date']),unit='s'):x['totalCirculatingUSD'].get('peggedUSD',np.nan) for x in st}).sort_index().asfreq('D').rolling(7).mean()
 assert p.index.is_unique and (p>0).all()
 d=lag((-activity.pct_change(90,fill_method=None)*200).clip(0,100),3) if crypto else lag(credit,5)
 n=lag(N,10)
 dd=1-p/p.rolling('365D',min_periods=60).max()
 vol=p.pct_change().rolling(20).std()
 fear=(rank(dd,1825,365)+rank(vol,1825,365))/2 if crypto else (rank(dd,1260,126)+lag(V,0))/2
 # Recent rebound or resilience vs own volatility
 a=(50+50*p.pct_change(5)/(vol*5**.5)).clip(0,100)
 score=.30*fear+.25*n+.25*(100-d)+.20*a
 score=score.mask(d>=50,score.clip(upper=59)).mask(d>=70,score.clip(upper=39))
 z=pd.DataFrame(dict(fear=fear,news=n,damage=d,absorption=a,score=score)).loc['2000':].dropna()
 t=z.index
 cut=pd.Timestamp('2022-01-01' if crypto else '2015-01-01')
 deep=.40 if crypto else .20
 # Past panic, fading volatility and persistent economic pessimism
 F=.70*fear.rolling(20).max()+.30*(50+100*(1-vol/vol.rolling(20).max())).clip(0,100)
 N2=.6*n+.4*n.rolling(20).mean()
 health=.4*(100-d)+.6*(50-1.5*d.diff(20)).clip(0,100)
 ret=p.pct_change()/vol.shift()
 bad=ret.where(n>=65)
 response=bad.rolling(20,min_periods=4).mean()
 prior=bad.shift(20).rolling(60,min_periods=4).mean()
 absorb=(50+50*(response-prior)).clip(0,100).fillna(50)
 A=.5*a+.5*absorb
 opp=.30*F+.25*N2+.25*health+.20*A
 recovery=(p>p.rolling(20).mean())&(p.pct_change(10)>0)
 depth=dd.rolling(30).max()
 base=(F>=70)&(N2>=60)&(opp>=65)
 z=z.assign(F2=F,N2=N2,health=health,A2=A,opportunity=opp,confirmed=recovery,drawdown=dd,news_response_available=response.notna()&prior.notna())
 weights={'SPY':[30,25,25,20],'QQQ':[30,20,20,30],'IWM':[25,15,40,20]}.get(asset,[25,15,30,30])
 if crypto:
  inputs={}
  def add(key,s,w,sign=1):
   s=s.sort_index().loc[:cutoff].dropna()
   assert s.index.is_unique
   audit.append([asset,key,w,s.index.min(),s.index.max(),len(s)])
   inputs[key]=(s.asfreq('D').rolling(30,min_periods=24).mean().shift(freq=3*day).reindex(p.index),w,sign)
  def art(metric):
   src=get(metric+'.artemis',f'https://api.artemisxyz.com/data/{metric}?symbols=sol,sui,btc,eth&startDate=2009-01-01')
   vals=json.loads(src.read_text())['data']['symbols'][asset.lower()][metric]
   return pd.Series({pd.Timestamp(x['date']):x['val'] for x in vals},dtype=float).loc[p.index.min():]
  if asset=='BTC':
   for key,k,w in [('funded_proxy','AdrBalCnt',15),('active','AdrActCnt',15),('tx','TxCnt',10),('fees','FeeTotNtv',10),('hash','HashRate',5)]:add(key,cm[k],w)
  else:
   chain={'ETH':'Ethereum','SOL':'Solana','SUI':'Sui'}[asset]
   for key,k,w in [('new','NEW_USERS',15),('active','DAU',15),('returning','RETURNING_USERS',10),('tx','TXNS',10)]:add(key,art(k),w)
   add('fees',art('FEES')/p,10)
   st=json.loads(get(chain+'.st','https://stablecoins.llama.fi/stablecoincharts/'+chain).read_text())
   add('stable',pd.Series({pd.Timestamp(int(x['date']),unit='s'):x['totalCirculatingUSD'].get('peggedUSD',np.nan) for x in st}),10)
   tv=json.loads(get(chain+'.tvl','https://api.llama.fi/v2/historicalChainTvl/'+chain).read_text())
   add('tvl',pd.Series({pd.Timestamp(x['date'],unit='s'):x['tvl'] for x in tv}),5)
   dex=json.loads(get(chain+'.dexs',f'https://api.llama.fi/overview/dexs/{chain}?excludeTotalDataChartBreakdown=true').read_text())['totalDataChart']
   add('dex',pd.Series({pd.Timestamp(x,unit='s'):v for x,v in dex}).loc[p.index.min():],5)
  if asset in ['BTC','ETH']:add('supply',cm.SplyCur,10,-1)
  if asset=='SUI':
   schedule=json.loads(get('supply','https://sui-circulation.suiexplorer.com/api/sui_circulation').read_text())
   supply=pd.Series({pd.Timestamp(x['year'],x['month'],1)+pd.offsets.MonthEnd(0):x['circulatingSupplyValue'] for x in schedule})
   add('scheduled_supply',supply.asfreq('D',method='ffill'),10,-1)
  h3=pd.Series(50.,index=p.index);cov=h3*0
  for key,(s,w,sign) in inputs.items():
   change=np.log(s.where(s>0)).diff(90)
   scorek=(50+sign*(250 if sign<0 else 100)*change).clip(0,100)
   h3+=w*(scorek.fillna(50)-50)/100
   cov+=scorek.notna()*w
   z['points_'+key]=w*(scorek-50)/100
  h3=h3.where(cov>=50)
  for span in [30,90,180,365]:
   proxies=[np.log(s.where(s>0)).diff(span) for k,(s,w,sign) in inputs.items() if k in ['active','new','returning','funded_proxy','tx']]
   adoption=pd.concat(proxies,axis=1).median(axis=1,skipna=False)
   z['adoption_pct_'+str(span)]=np.expm1(adoption)*100
   z['price_pct_'+str(span)]=p.pct_change(span)*100
   z['div_'+str(span)]=(50+50*(adoption-np.log(p).diff(span))).clip(0,100)
  z['coverage']=cov
  regime=pd.Series(np.select([(h3<45),(vol>vol.rolling(365).quantile(.9)),(depth>=.60)],['weak activity','volatility shock','deep decline'],'other'),index=p.index)
 else:
  rate=lag(yields.diff(126),5)
  regime=pd.Series(np.select([d>=70,rate>=1,lag(V,0)>=95],['credit stress','rising yields','volatility shock'],'other'),index=p.index)
  h3=health
 mix=pd.concat([F,N2,h3,A],axis=1)
 v3=mix.mul(weights,axis=1).sum(axis=1,min_count=4)/100
 z=z.assign(health3=h3,score3=v3,regime=regime).dropna(subset=['score3'])
 t=z.index
 if crypto:
  good=(z.div_90>=60)&(z.adoption_pct_90>0)
 else:good=(h3>=50)
 gate=(F>=60)&(N2>=(35 if crypto else 50))&(v3>=60)&(h3>=45)
 if not crypto:
  cape=pd.read_csv(get('cape','https://raw.githubusercontent.com/datasets/s-and-p-500/main/data/data.csv'),index_col=0,parse_dates=True).PE10
  cape=cape.where(cape>0).dropna()
  val=(100-rank(cape,240,120)).shift(freq=pd.DateOffset(months=4)).reindex(p.index,method='ffill',tolerance=40*day)
 elif asset in ('BTC','ETH'):
  val=lag(100-rank(cm.CapMVRVCur.where(cm.CapMVRVCur>0),1825,365),3)
 else:
  cap=art('MC').reindex(p.index)
  def relative(metric):
   ratio=cap/metric.reindex(p.index).rolling(90,min_periods=80).mean()
   return lag(100-rank(ratio.where((ratio>0)&np.isfinite(ratio)),1095,365),3)
  z['fee_value']=relative(art('FEES')*365)
  z['address_value']=relative(art('DAU'))
  val=(z.fee_value+z.address_value)/2
  val=val.reindex(p.index)
 core=.20*F+.15*N2+.25*h3+.20*A
 v4=core+.20*val
 neutral=core+10
 z=z.assign(valuation=val,score4=v4,neutral=neutral).dropna(subset=['score4'])
 t=z.index
 g=(F>=60)&(N2>=(35 if crypto else 50))&(h3>=45)&(depth>=deep)
 masks={'Drawdown':dd>=deep,'V2_deep':base&(depth>=deep),'V3':gate&(depth>=deep),'Neutral':g&(neutral>=60),'V4':g&(v4>=60),'V4_cheap':g&(v4>=60)&(val>=70),'Every_day':dd>=0}
 if crypto:
  div=good.reindex(p.index,fill_value=False)
  masks.update(V3_div=gate&(depth>=deep)&div,Neutral_div=masks['Neutral']&div,V4_div=masks['V4']&div)
 for name in ['V4','Neutral','V3','V4_div','Neutral_div','V3_div']:
  if name in masks:z['passes_'+name]=masks[name]
 daily.append(z.assign(asset=asset).rename_axis('date').reset_index())
pd.concat(daily).to_csv('model.csv',index=False)

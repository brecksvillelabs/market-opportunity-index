from pathlib import Path
import pandas as pd,subprocess
R=Path('raw');R.mkdir(exist_ok=True)
def get(name,url):
 f=R/name
 if f.exists():return f
 tmp=f.with_suffix(f.suffix+'.part')
 subprocess.run(['curl','--http1.1','-fsSL','--max-time','15' if 'stlouisfed.org' in url else '45','--retry','0' if 'stlouisfed.org' in url else '2','--retry-delay','3','-A','Mozilla/5.0',url,'-o',str(tmp)],check=True)
 tmp.replace(f)
 return f
def fred(k):
 if k!='VIXCLS' and not (R/k).exists():
  import re
  try:
   src=get(k+'.table','https://fred.stlouisfed.org/data/'+k)
   rows=re.findall(r'#(\d{4}-\d{2}-\d{2})\|(-?\d+(?:\.\d+)?)',src.read_text())
   if len(rows)>1500:
    data=pd.Series({pd.Timestamp(t):float(x) for t,x in rows}).sort_index()
    if len(data)>1500 and (pd.Timestamp.now()-data.index[-1]).days<15:data.to_csv(R/k)
  except Exception as e:print('FRED table fallback:',e)
 if k=='VIXCLS' and not (R/k).exists():
  try:
   a=pd.read_csv(get('vix.csv','https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv'))
   a.index=pd.to_datetime(a.DATE,format='%m/%d/%Y')
   if len(a)>2000 and a.index.is_unique:a.CLOSE.to_csv(R/k)
  except Exception as e:print('VIX fallback:',e)
 return pd.read_csv(get(k,'https://fred.stlouisfed.org/graph/fredgraph.csv?id='+k),index_col=0,parse_dates=True).iloc[:,0].dropna()

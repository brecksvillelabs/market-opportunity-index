"""Market-cap-weighted fear for the reviewed 2026 Model B universe."""
import datetime as dt
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
from feeds import get
from settings import now

COINS = "ada avax bch bgb bnb btc cro doge dot eth hbar hype leo link ltc mnt okb shib sol sui tao ton trx uni wlfi xlm xmr xrp zec".split()


def fetch(job):
    metric, i = job
    coins = COINS[i:i+10]
    url = f"https://api.artemisxyz.com/data/{metric}?symbols={','.join(coins)}&startDate=2020-01-01"
    response = json.loads(get(f"basket-{metric}-{i}", url).read_text())["data"]["symbols"]
    return pd.DataFrame({k: {p['date']: p['val'] for p in response[k][metric]} for k in coins})


def compute(end):
    with ThreadPoolExecutor(3) as pool:
        frames = list(pool.map(fetch, [(key,i) for key in ['PRICE','MC'] for i in range(0,len(COINS),10)]))
    def daily(parts):
        x = pd.concat(parts,axis=1).astype(float)
        x.index = pd.to_datetime(x.index)
        return x.where(x>0).reindex(pd.date_range('2020-01-01',end))
    p, cap = daily(frames[:3]), daily(frames[3:])
    dd = 1-p/p.rolling(365,min_periods=90).max()
    vol = p.pct_change(fill_method=None).rolling(20,min_periods=18).std()
    def rank(a):
        return 100*a.rolling(1825,min_periods=180).rank(pct=True)
    stress = (rank(dd)+rank(vol))/2
    fear = .7*stress.rolling(20).max()+.3*(50+100*(1-vol/vol.rolling(20).max())).clip(0,100)
    mask = (p.notna() & cap.notna() & fear.notna() & p.rolling(200,min_periods=190).mean().notna())
    # Require all reviewed names on each published day. No imputation of missing weights.
    cap = cap[mask.all(axis=1)]
    w = cap.div(cap.sum(axis=1),axis=0)
    scores = (fear.loc[w.index]*w).sum(axis=1)
    if not scores.between(0,100).all() or not w.sum(axis=1).between(.99999,1.00001).all():
        raise ValueError("Invalid crypto series")
    date = scores.index[-1]
    prior = scores.loc[:date-pd.Timedelta(days=7)].index[-1]
    if (pd.Timestamp(end)-date).days>4 or (date-prior).days>10:
        raise ValueError("Delayed basket feed")
    def point(t):
        return dict(date=str(t.date()),score=round(float(scores[t]),5),
                    members={k.upper():[round(float(w.loc[t,k]*100),6),round(float(fear.loc[t,k]),5)]
                             for k in w.columns})
    return [point(date),point(prior)]


def refresh():
    dest = Path("dist/basket.js")
    prefix = "const BASKET="
    old = json.loads(dest.read_text().split("=",1)[1])
    previous = Path('/tmp/previous.js')
    if previous.exists():
        try:
            saved = json.loads(previous.read_text().split('=',1)[1])['BTC'].get('basket')
            if saved and saved[0]['date'] > old[0]['date']:
                old = saved
        except (ValueError,KeyError,IndexError,TypeError):
            print("::warning::Basket recovery unavailable")
    try:
        fresh = compute(now.astimezone(dt.timezone.utc).date()-dt.timedelta(days=1))
        if fresh[0]['date'] >= old[0]['date']:
            old = fresh
    except Exception as exc:
        print("::warning::Keeping dated basket snapshot",exc)
    print("Basket",old[0]['date'],old[0]['score'])
    dest.write_text(prefix+json.dumps(old,allow_nan=False,separators=(',',':')))
    return old

import datetime as dt,os
from zoneinfo import ZoneInfo
now=dt.datetime.now(ZoneInfo('America/New_York'))
cutoff=os.getenv('CUTOFF',str(now.date()-dt.timedelta(days=int(now.hour<17))))
stop=int(dt.datetime.now(dt.timezone.utc).timestamp())+86400

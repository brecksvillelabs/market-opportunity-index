from pathlib import Path
import json
def read(p):
 s=Path(p).read_text()
 assert s.startswith('const DATA=')
 return json.loads(s.split('=',1)[1])
dest=Path('dist/data.js')
a=read(dest);prev=read('/tmp/previous.js')
for k,d in a.items():
 x=prev.get(k)
 if x and x['asof']>=d['asof'] and x['scoreDate']>=d['scoreDate']:
  for key in ['hist','asof','risk','dd','scoreDate','inputs','score','qualifies']:
   d[key]=x[key]
  d['degraded']=x.get('degraded',False)
dest.write_text('const DATA='+json.dumps(a,allow_nan=False,separators=(',',':')))

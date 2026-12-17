const $=id=>document.getElementById(id), groups={'Equities':['SPY','QQQ','IWM'],'Crypto':['BTC','ETH','SOL','SUI'],'Precious metals':['GLD','SLV']},names=['S&P 500','Nasdaq 100','Russell 2000','Bitcoin','Ethereum','Solana','Sui','Gold','Silver'],keys=Object.keys(DATA),scale=['#47d4b0','#a6d87b','#f5cf65','#ff9958','#ff6976'],bands=['Calm','Low','Moderate','High','Extreme'],band=x=>x>=85?4:x>=65?3:x>=40?2:x>=20?1:0,fmt=s=>new Date(s+'T12:00:00Z').toLocaleDateString('en-US',{year:'numeric',month:'short',day:'numeric',timeZone:'UTC'}),age=s=>(Date.now()-Date.parse(s))/86400000,stale=d=>age(d.scoreDate)>6,latest=d=>d.hist[d.asof],prior=(h,s)=>h[Object.keys(h).filter(k=>Date.parse(k)<=Date.parse(s)-604800000).pop()],delta=x=>(x>0?'+':'')+x.toFixed(1),label=x=>x.replace('_deep',' Deep').replace('_cheap',' Value').replace('_div',' Divergence').replace('Gradual','MFOI').replace('Lump','Immediate').replace('Dip','Drawdown'),last=keys.map(k=>DATA[k].asof).sort().pop()
$('date').textContent='Latest close · '+fmt(last)
$('legend').innerHTML=bands.map((n,i)=>'<span><i style="background:'+scale[i]+'"></i>'+n+' '+[0,20,40,65,85][i]+'+</span>').join('')
function dial(v){
 const point=(x,r)=>[150-Math.cos(x*Math.PI/100)*r,143-Math.sin(x*Math.PI/100)*r].join(' ')
 let s='<svg role="img" aria-label="Fear '+v.toFixed(1)+' out of 100" class="dial" viewBox="0 0 300 178">'
 for(let j=0;j<100;j+=1)s+='<path d="M'+point(j+.5,111)+' L'+point(j+.5,130)+'" stroke="'+scale[band(j)]+'" stroke-width="2.75" opacity="'+(j<=v?1:.29)+'"/>'
 for(let j=0;j<=100;j+=5)s+='<path d="M'+point(j,105)+' L'+point(j,j%25?101:97)+'" stroke="#7891a3"/>'
 return s+'<path d="M'+point(v,101)+' L'+point(v,138)+'" stroke="#fff" stroke-width="3" stroke-linecap="round"/><circle cx="150" cy="143" r="3" fill="#657889"/><text x="150" y="119" font-size="46" text-anchor="middle" fill="#f4f9ff" font-weight="650">'+v.toFixed(1)+'</text><g fill="#a8b9c8" font-size="12"><text x="16" y="164">0</text><text text-anchor="end" x="284" y="164">100</text><text x="150" y="165" text-anchor="middle" letter-spacing="2">FEAR</text></g></svg>'
}
function spark(d,n=30){
 const a=Object.values(d.hist).slice(-n),color=scale[band(a.at(-1))],big=n>30,w=big?550:128,h=big?142:36,points=a.map((v,i)=>(2+i*(w-4)/(a.length-1)).toFixed(2)+','+(h-3-(h-6)*v/100).toFixed(2)).join(' ')
 return '<svg class="spark" viewBox="0 0 '+w+' '+h+'"><path d="M0 '+h/2+'H'+w+'" stroke="#385061" stroke-dasharray="3 4"/><polygon fill="'+color+'" opacity=".09" points="2,'+h+' '+points+' '+(w-2)+','+h+'"/><polyline points="'+points+'" stroke="'+color+'" fill="none" stroke-width="1.9"/></svg>'
}
const equity={SPY:.75,QQQ:.15,IWM:.10}
const basket=typeof BASKET==='undefined'?DATA.BTC.basket:BASKET
function composite(g,ks){
 if(g==='Crypto'){
  if(!basket || age(basket[0].date)>6)return null
  const [a,b]=basket
  return {date:a.date,v:a.score,change:a.score-b.score,mix:'Model B · '+Object.keys(a.members).length+' coins by market cap'}
 }
 const dates=Object.keys(DATA[ks[0]].hist).filter(s=>ks.every(k=>s in DATA[k].hist)).sort()
 const date=dates.at(-1), prev=dates.filter(s=>Date.parse(s)<=Date.parse(date)-604800000).at(-1)
 const eq=g==='Equities'
 const value=s=>ks.reduce((sum,k)=>sum+DATA[k].hist[s]*(eq?equity[k]:.5),0)
 return {date,v:value(date),change:value(date)-value(prev),mix:eq?'SPY 75% · QQQ 15% · IWM 10%':'GLD 50% · SLV 50%'}
}
function weights(){
 let body='<h3>US equities</h3><p>SPY 75% · QQQ 15% · IWM 10%. These fixed policy weights emphasize the S&P 500, with smaller Nasdaq 100 and Russell 2000 tilts. The indexes overlap, so this is an indicator mix, not a measure of unique company market shares.</p><h3>Crypto · Model B</h3>'
 if(basket){
  const a=basket[0]
  body+='<p>'+fmt(a.date)+(age(a.date)>6?' · Stale snapshot':'')+' · Each coin contributes in proportion to its circulating market cap within the reviewed 2026 basket. The four coins in the main table are a watchlist. Their individual data sources and scoring histories can differ from the Artemis basket.</p><div class="scroll"><table><tr><th>Coin</th><th>Weight</th><th>Fear</th><th>Points</th></tr>'+Object.entries(a.members).sort((x,y)=>y[1][0]-x[1][0]).map(([k,[w,f]])=>'<tr><td>'+k+'</td><td>'+w.toFixed(2)+'%</td><td>'+f.toFixed(1)+'</td><td>'+(w*f/100).toFixed(2)+'</td></tr>').join('')+'</table></div>'
 }else body+='<p>Waiting for market caps.</p>'
 show('Dial weights',body+'<h3>Precious metals</h3><p>GLD 50% · SLV 50%. Seven-day changes compare weighted scores using the weights in effect at each close.</p>')
}
function render(active='All'){
 $('tabs').innerHTML=['All',...Object.keys(groups)].map(g=>'<button class="'+(g==active?'on':'')+'" onclick="render(this.textContent)">'+g+'</button>').join('')
 $('cards').innerHTML=Object.entries(groups).map(([g,ks])=>{
 const result=composite(g,ks)
 if(!result)return '<button class="card" onclick="weights()"><h3>Crypto</h3><p>Waiting for current market caps</p></button>'
 const {date,v,change,mix}=result
 return '<button class="card '+(active==g?'sel':'')+'" onclick="render(\''+(active==g?'All':g)+'\')"><div><div class="line"><h3>'+g+'</h3><span class="pill" style="color:'+scale[band(v)]+'">'+bands[band(v)]+' fear</span></div><span class="mix">'+mix+'</span></div>'+dial(v)+'<footer><span>'+fmt(date)+'</span><span>'+delta(change)+' pts · 7d</span></footer></button>'
 }).join('')
 $('rows').innerHTML=(groups[active]||keys).map(k=>{
 let d=DATA[k],v=latest(d),i=keys.indexOf(k),c=scale[band(v)]
 return '<tr onclick="detail(\''+k+'\')"><td><button class="ticker"><span class="coin" style="color:'+['#8ec2ff','#bc9dfc','#f2cf82'][i<3?0:i<7?1:2]+'">'+['SP','NQ','R2','₿','Ξ','◎','S','Au','Ag'][i]+'</span><span><b>'+k+'</b><small>'+names[i]+'</small></span></button></td><td><b class="num" style="color:'+c+'">'+v.toFixed(1)+'</b><small>'+bands[band(v)]+'</small></td><td>'+delta(v-prior(d.hist,d.asof))+'</td><td class="trend">'+spark(d)+'</td><td class="model">'+label(d.model)+'<small>'+(i==5||i==6?'Limited evidence':fmt(d.scoreDate))+'</small></td><td>'+(stale(d)?'<span class="red">Stale</span>':d.score.toFixed(1)+' <small>'+(d.degraded?fmt(d.scoreDate):d.qualifies?'Criteria met':'Below criteria')+'</small>')+'</td><td class="inspectcol"><span class="inspect">›</span></td></tr>'
 }).join('')
}
function show(t,h){$('title').textContent=t;$('content').innerHTML=h;$('modal').showModal();$('modal').scrollTop=0}
function detail(k){
 let d=DATA[k],v=latest(d),metal=keys.indexOf(k)>6
 let labels={N2:'News pessimism',health:'Health',health3:'Health',A2:'Absorption',div_90:'Divergence',valuation:'Relative value',real_yield:'Real yields',relative_price:'Relative price',dollar:'Dollar',ratio:'Gold / silver',rebound:'Rebound'}
 show(k+' · '+names[keys.indexOf(k)],dial(v)+'<center>'+bands[band(v)]+' fear · '+fmt(d.asof)+'</center><h3>Fear history</h3>'+spark(d,180)+'<div class="line muted"><small>'+fmt(Object.keys(d.hist).at(-180))+'</small>180 observations<small>'+fmt(d.asof)+'</small></div><p>Down '+d.dd+'% from the trailing year high. '+(keys.indexOf(k)<3?'VIX':'Realized volatility')+' percentile '+d.risk+'.</p><h3>'+label(d.model)+' · Opportunity</h3><p>'+(stale(d)?'Unavailable. Last complete model inputs through '+fmt(d.scoreDate)+'. The fear dial updates independently.':d.score+' / 100 on '+fmt(d.scoreDate)+' · '+(d.qualifies?'Screen criteria met':'Screen criteria not met')+'.<br>'+Object.entries(d.inputs).map(([f,x])=>labels[f]+' '+x).join(' · '))+'</p><h3>Historical comparison</h3><div class="scroll"><table><tr><th>Model</th><th>N</th><th>'+(metal?'Median 5Y':'Median 1Y')+'</th><th>'+(metal?'Beat DCA':'Downside')+'</th></tr>'+d.evidence.map(([r,n,m,y])=>'<tr><td>'+label(r)+'</td><td>'+n+'</td><td>'+(metal?'$'+m.toLocaleString():m+'%')+'</td><td>'+(r=='DCA'?'—':y+'%')+'</td></tr>').join('')+'</table></div><p>'+(metal?'$100,000 initial cash. Rolling five-year windows overlap. Only three disjoint periods fit. DCA buys in 12 installments.':'Completed one-year observations. Downside is the median worst decline after entry. Overlapping windows, historical proxies and selection on past performance limit reliability.')+'</p>'+(['SOL','SUI'].includes(k)?'<b class="red">Only two observations. Exploratory model.</b>':''))
}
function about(){show('Reading the monitor','<h3>Fear and opportunity</h3><p>Equities use 75% SPY, 15% QQQ and 10% IWM. Crypto uses daily market-cap weights across the reviewed Model B basket. Metals use equal weights. <button onclick="weights()">Inspect weights ↗</button> Fear runs from 0 to 100. Thresholds are descriptive. Changes are points over seven calendar days, using the prior available close. Sparklines use 30 observations.</p><p>Equity and crypto fear combines trailing drawdown and volatility percentiles, emphasizing the recent 20-bar peak and cooling volatility. ETFs use VIX and crypto uses realized volatility. Metals average drawdown and volatility ranks. High fear alone does not indicate an attractive entry.</p><h3>Model selection · December 2026</h3><p>Highest median one-year return among tested V2 Deep, V3, V4 and their V4 study variants with at least five completed signals. SOL and SUI use exploratory V2 Deep. V4 Value requires a valuation score of 70. V4 Divergence requires positive adoption and divergence of 60. US economic sentiment is a proxy for asset news. All ETFs share the S&P 500 valuation proxy.</p><p>Gold and silver use the V5 metals score with real yields, dollar, rebound, relative price and silver’s GLD/SLV ratio. Gold’s immediate investment had the highest rolling median. V5 shows the timing alternative. Metals results measure portfolio wealth, separate from event returns.</p><h3>Data & timing</h3><p>Yahoo Finance, FRED, SF Fed, Coin Metrics, Artemis, DefiLlama, Sui and Shiller data. Completed UTC days for crypto and completed US sessions for ETFs. Scores older than six days are withheld. Backtests are frozen through December 14, 2026 at the latest. Model rules may fit past cycles too closely. No trades or account connections.</p>')}
function download(){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['asset,date,fear\n'+keys.flatMap(k=>Object.entries(DATA[k].hist).map(([s,x])=>[k,s,x].join(','))).join('\n')],{type:'text/csv'}));a.download='market-fear.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
$('notice').textContent=keys.filter(k=>stale(DATA[k])).map(k=>k+' model through '+fmt(DATA[k].scoreDate)).join(' · ');if(keys.some(k=>DATA[k].degraded))$("notice").prepend("Fear-only refresh. Opportunity readings retained with their original dates. ");if(age(last)>4)$('notice').prepend('Delayed market data. ')
render()


"""Inert, self-contained buyer experiment viewer. All embedded data is aggregate."""
import json


def render(report):
    payload = json.dumps(report, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    for char, escaped in (("<", r"\u003c"), (">", r"\u003e"), ("&", r"\u0026")):
        payload = payload.replace(char, escaped)
    return PAGE.replace("__DATA__", payload)


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Studio Scout · Buyer objections</title>
<style>
*{box-sizing:border-box}
:root{--ink:#103632;--muted:#48665f;--teal:#00664d;--mint:#dcf3e8;--paper:#f3f7f4;--rule:#cfdfd7;--gold:#864105;--peach:#fff0d9}
body{margin:0;font:15px/1.52 system-ui,sans-serif;font-variant-numeric:tabular-nums;background:var(--paper);color:var(--ink)}
.wrap{width:min(1136px,94%);margin:auto}
.row,.brand,nav{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.row{justify-content:space-between}
.brand{font-weight:755;font-size:19px;letter-spacing:-.03em;gap:8px}
header{background:#113236;color:white;padding:14px 0}
nav a{color:white;text-decoration:none;font-size:14px;font-weight:590}
.eyebrow{letter-spacing:.11em;font-size:12px;font-weight:740;text-transform:uppercase;color:var(--teal)}
header .eyebrow,.score .eyebrow{color:#ace9cd}
a{color:var(--teal);text-underline-offset:3px}
a:hover{text-decoration:underline}
h1,h2,h3,p,figure{margin:0}
h1,h2,h3{line-height:1.15;letter-spacing:-.035em;text-wrap:balance}
h1{font-size:clamp(29px,4vw,45px);margin:7px 0 10px}
h2{font-size:24px;margin:4px 0 9px}
h3{font-size:17px;margin:6px 0}
p+p{margin-top:7px}
.intro{padding:26px 0 19px}
.note,footer,summary,figcaption{font-size:13px;color:var(--muted)}
section{background:white;border:1px solid var(--rule);border-radius:15px;padding:22px;min-width:0;margin-bottom:16px;scroll-margin:10px}
.hero,.grid{display:grid;gap:14px;margin:14px 0}
.hero{grid-template-columns:minmax(270px,.86fr) minmax(0,1.65fr)}
.grid{grid-template-columns:repeat(3,minmax(0,1fr))}
.score{background:#103632;color:white;border-radius:12px;padding:19px 22px;display:flex;flex-direction:column;justify-content:center}
.score strong{font-size:clamp(46px,5vw,62px);line-height:1.2;letter-spacing:-.055em}
.score b{font-size:17px;margin-bottom:7px}
.score p{font-size:14px;color:#e4f6ef}
.plot{min-width:0;padding:8px 15px}
.track{height:16px;background:#edf3ee;border-radius:6px;position:relative;margin:5px 0 12px}
.band,.pin,.track:before{position:absolute;transform:translateY(-50%);top:50%;background:var(--teal)}
.band{height:4px;min-width:1px;border-radius:5px}
.pin{border-radius:50%;width:14px;height:14px;margin-left:-7px}
.prior .pin,.prior .band{background:#607977}
.track:before{content:"";left:50%;height:23px;border-left:2px dashed #ab550c;background:none}
.axis{font-size:14px;font-weight:560;gap:6px}
.scale{position:relative;display:flex;justify-content:space-between;margin-bottom:14px;font-size:12px;color:var(--muted)}
.scale b{position:absolute;left:50%;transform:translateX(-50%);color:var(--gold);white-space:nowrap}
.box{border:1px solid var(--rule);border-radius:10px;padding:14px;background:#f8fbf8;font-size:14px;overflow-wrap:anywhere}
.box strong{display:block;font-size:23px;letter-spacing:-.035em}
.box b{font-weight:680}
.box .stop{color:#77400d}
.callout{background:var(--peach);color:#673409;border-radius:10px;margin-top:14px;padding:12px 14px;font-size:14px}
label{display:block;color:var(--muted);font-size:13px;font-weight:650;min-width:0}
select{max-width:100%;display:block;background:white;font:500 14px system-ui,sans-serif;color:var(--ink);border:1px solid #95b7aa;border-radius:8px;margin-top:5px;min-height:42px;padding:8px 30px 8px 10px}
:focus-visible{outline:3px solid #c56b1d;outline-offset:3px}
.scroll{overflow:auto;margin:13px 0}
table{border-collapse:collapse;font-size:14px;width:100%;min-width:660px}
th,td{padding:9px 8px;border-bottom:1px solid var(--rule);text-align:right;vertical-align:middle}
th:first-child,td:first-child{text-align:left}
thead{background:#edf4ee;color:#36594e;font-size:12px}
th[scope=row]{font-weight:540}
tr.focus{background:var(--mint)}
tr.focus th,.value{font-weight:720;color:var(--teal)}
summary{cursor:pointer;font-weight:690;color:var(--teal);margin:12px 0 8px}
footer{padding:0 0 24px}
@media(max-width:850px){.hero{grid-template-columns:1fr 1.25fr}.grid{grid-template-columns:1fr;gap:8px}.plot{padding:6px}.box{padding:12px}}
@media(max-width:680px){.hero{grid-template-columns:1fr}.intro{padding:16px 0}.score{padding:15px 18px}section{padding:14px}.row{gap:8px}.row label,select{width:100%}nav{order:3;width:100%;justify-content:space-between;gap:4px}nav a{font-size:13px}header .eyebrow{font-size:10px}.brand{font-size:17px}h2{font-size:21px}}
@media print{nav,footer{display:none}.wrap{width:100%}.hero,.box,tr{break-inside:avoid}.scroll{overflow:visible}table{min-width:0!important}th,td{font-size:10px;padding:5px}.score,.score .eyebrow,.score p,header,header .eyebrow{color:var(--ink)}}
</style>
</head>
<body id="top">
<header><div class="wrap row">
<div class="brand"><svg width="28" height="28" viewBox="0 0 32 32" aria-hidden="true" fill="none"><circle cx="16" cy="16" r="14.4" stroke="#91d8bd" stroke-width="1.7"/><path d="M24 7 18 18 8 25 13 14z" fill="#a3f4cf"/><circle cx="16" cy="16" r="2" fill="#102f33"/></svg>Studio Scout</div>
<nav><a href="#results">Results</a><a href="#declines">Declines</a><a href="#stress">Sensitivity</a><a href="#field">Field test</a></nav>
<span class="eyebrow">Offline · Synthetic</span></div></header>
<main class="wrap">
<noscript>Enable local JavaScript to explore the simulation.</noscript>
<div class="intro">
<div class="eyebrow">Independent licensing study · Buyer decisions</div>
<h1>Where do buyers walk away?</h1>
<p id="sample"></p>
<p class="note">A batch fails if it has no accepted delivery by day 365. A quote or signature alone earns no credit. All outcomes, costs and buyer statements are simulated.</p>
</div>
<section id="results">
<div class="row">
<div><div class="eyebrow">Moderate assumptions</div><h2>Did the three changes clear 50%?</h2></div>
<label>Batch sample<select id="wave"><option value="pooled">Both fresh samples</option><option value="validation">Validation</option><option value="replication">Replication</option><option value="reference">Previous study replay</option></select></label>
</div>
<p id="sampleInfo" class="note"></p>
<div class="hero">
<div class="score" role="status">
<div class="eyebrow">All three · Empty batches</div>
<strong id="rate"></strong><b id="test"></b>
<p id="count"></p><p id="shift"></p>
</div>
<figure class="plot">
<div id="scale" class="scale"></div>
<div id="bars"></div>
<figcaption>Dots mark the empty share. Lines show 95% simulation intervals. Lower is better.</figcaption>
</figure>
</div>
<div class="grid" id="metrics"></div>
<p id="paired"></p>
<p class="callout">The model gives each new task a 70% chance of relevance. A relevant task resolves 30% of remaining voluntary disagreements at its stage. An irrelevant one costs 2% of otherwise successful decisions. These assumptions drive the estimates. No real buyer provided a reason for declining.</p>
</section>
<section id="agents">
<div class="eyebrow">Matched comparisons · Selected sample</div>
<h2>What did each agent contribute?</h2>
<p>The prior plan lets a studio nominate one of two equivalent examples and optionally indicate a fee band. Each combination keeps one proposal, the same profiles and the same human checks.</p>
<div class="scroll" tabindex="0" role="region" aria-label="Scroll to compare intervention combinations">
<table style="min-width:910px"><thead><tr><th scope="col">Plan</th><th scope="col">Scopes</th><th scope="col">Qualified<br>quotes</th><th scope="col">Buyer<br>declines</th><th scope="col">Signed</th><th scope="col">Accepted<br>day 180</th><th scope="col">Accepted<br>day 365</th><th scope="col">Empty<br>share</th><th scope="col">Hours per<br>acceptance</th><th scope="col">Units per<br>acceptance</th></tr></thead>
<tbody id="plans"></tbody></table>
</div>
<p id="interaction"></p>
<p class="note">The interaction compares the combined reduction in empty batches with the sum of the three individual reductions. Even independent changes can interact as more cases reach later stages. This comparison cannot establish a real-world synergy.</p>
<details><summary>Inspect effort and uncertainty by strategy</summary>
<div class="scroll" tabindex="0" role="region" aria-label="Scroll to inspect uncertainty and effort">
<table><thead><tr><th scope="col">Plan</th><th scope="col">Empty share<br>95% interval</th><th scope="col">Batches<br>gained</th><th scope="col">Batches<br>lost</th><th scope="col">Hours per<br>batch</th><th scope="col">Accepted per<br>100 contacts</th></tr></thead>
<tbody id="effort"></tbody></table>
</div>
<p class="note">A gain means a previously empty batch had an acceptance. A loss means a previously productive batch became empty. Hours and hypothetical payment units include unsuccessful work. Dashes indicate undefined ratios.</p>
</details>
</section>
<section id="declines">
<div class="eyebrow">Prior plan · Fixed reference replay</div>
<h2>Which decisions look price sensitive?</h2>
<p id="reasons"></p>
<div class="grid" id="diagnosis"></div>
<div class="row">
<label>Group buyer decisions by<select id="group"><option value="by_price">Hypothetical fee</option><option value="by_need">Stated buyer need</option><option value="by_match">Simulated offer fit</option></select></label>
</div>
<div class="scroll" tabindex="0" role="region" aria-label="Scroll to inspect modeled declines">
<table><thead><tr><th id="groupHeading" scope="col">Fee</th><th scope="col">Buyer<br>decisions</th><th scope="col">Voluntary<br>declines</th><th scope="col">Decline<br>rate</th><th scope="col">Extra vs<br>80 units</th><th scope="col">Avoided vs<br>80 units</th></tr></thead>
<tbody id="breakdown"></tbody></table>
</div>
<p class="note">The fee comparison holds eligible quotes fixed and replaces only the price at the buyer decision with 80 fictional units. It cannot predict how sellers would react to a different offer. Stated needs are clues for a discussion. The prior model recorded a commercial decline without identifying why.</p>
<h3 style="margin-top:18px">Is one standard packet enough?</h3>
<p class="note">Both fresh samples, buyer task alone. Each uniform packet addresses one topic for every decision. The model assumes the stated need usually identifies the issue. The resulting advantage for matching is a hypothesis.</p>
<div class="scroll" tabindex="0" role="region" aria-label="Compare uniform and tailored evidence">
<table style="min-width:640px"><thead><tr><th scope="col">Evidence focus</th><th scope="col">Buyer decisions</th><th scope="col">Declines</th><th scope="col">Decline rate</th><th scope="col">Accepted</th><th scope="col">Empty share</th></tr></thead>
<tbody id="packets"></tbody></table>
</div>
</section>
<section id="stress">
<div class="eyebrow">Sensitivity checks · Fixed comparison</div>
<h2>Does the result survive different assumptions?</h2>
<div class="scroll" tabindex="0" role="region" aria-label="Scroll to compare scenarios">
<table><thead><tr><th scope="col">Scenario</th><th scope="col">Prior plan<br>empty</th><th scope="col">Test plan<br>empty</th><th scope="col">Test plan<br>95% interval</th><th scope="col">Accepted<br>prior plan</th><th scope="col">Accepted<br>test plan</th></tr></thead>
<tbody id="checks"></tbody></table>
</div>
<div id="conditions"></div>
<p class="callout">Intervals capture variation between simulated batches under each set of assumptions. The same 30 profiles recur. Repeating them adds no independent evidence from studios or buyers.</p>
</section>
<section id="field">
<div class="eyebrow">Manual review · Proposed field test</div>
<h2>What would change in a real case?</h2>
<p>Assign the plan before contact. Verify buyer requirements, authority, scope and permission separately. Record the actual concern and any decision to stop. A decline closes the proposal.</p>
<div class="grid" id="tasks"></div>
<label>Explore a possible buyer concern<select id="need"></select></label>
<div id="response" aria-live="polite" style="margin-top:12px"></div>
<p class="note" style="margin-top:12px">Only a future authorized comparison with independent review can test these ideas. Preserve unknowns and refusals. Keep outreach, commercial terms and final acceptance under separate human review. No simulation result enters operator feedback.</p>
</section>
</main>
<footer class="wrap row"><span>Local research only. No outreach, spending, approval or deployment.</span><a href="#top">Back to top ↑</a></footer>
<script type="application/json" id="data">__DATA__</script>
<script>
'use strict';
const $=id=>document.getElementById(id),report=JSON.parse($('data').textContent);
const str=(id,value)=>$(id).textContent=value;
const fmt=(x,n=0)=>x==null?'—':x.toLocaleString('en-US',{minimumFractionDigits:n,maximumFractionDigits:n});
const pct=x=>x==null?'—':fmt(100*x,x!==.5&&Math.abs(x-.5)<.0001?4:2)+'%';
const signed=(x,n=0)=>x==null?'—':(x>0?'+':'')+fmt(x,n);
function el(parent,tag,text,cls){
 const node=document.createElement(tag);
 if(cls)node.className=cls;
 if(text!=null)node.textContent=text;
 parent.append(node);
 return node;
}
function row(id,label,values,highlight=false){
 const tr=el($(id),'tr',null,highlight?'focus':'');
 el(tr,'th',label).scope='row';
 for(const value of values)el(tr,'td',value);
}
const span=r=>pct(r.lower)+' to '+pct(r.upper);
const target=r=>r.rate>=.5?'Target missed':r.upper>=.5?'Estimate below 50%, interval reaches 50%':'Interval below 50% in this model';
function metric(id,title,value,note){
 const card=el($(id),'article',null,'box');
 el(card,'div',title,'eyebrow');el(card,'strong',value);el(card,'p',note,'note');
}
function chart(series){
 const edge=Math.max(...series.map(([,r])=>Math.max(.5-r.lower,r.upper-.5)));
 const radius=Math.min(.5,Math.max(.05,Math.ceil((edge+.004)*20)/20));
 const position=x=>(50+(x-.5)*50/radius)+'%';
 const scale=$('scale');
 scale.replaceChildren();
 el(scale,'span',fmt(50-radius*100)+'%');el(scale,'b','50% threshold');el(scale,'span',fmt(50+radius*100)+'%');
 $('bars').replaceChildren();
 for(const [i,[name,r]] of series.entries()){
  const box=el($('bars'),'div',null,i===0?'prior':'');
  const line=el(box,'div',null,'row axis');
  el(line,'span',name);el(line,'b',pct(r.rate));
  const track=el(box,'div',null,'track');
  track.setAttribute('role','img');track.setAttribute('aria-label',name+', '+span(r));
  const band=el(track,'div',null,'band');
  band.style.left=position(r.lower);band.style.width=(r.upper-r.lower)*50/radius+'%';
  el(track,'div',null,'pin').style.left=position(r.rate);
 }
}
str('sample','30 studio profiles per batch · 25 eligible · 5 held · '+fmt(report.panels.pooled.runs)+' fresh batches');
function refresh(){
 const wave=report.panels[$('wave').value],rows=wave.rows,c=rows.control,f=rows.scope_quote_buyer;
 str('sampleInfo',fmt(wave.runs)+' matched batches · Seeds '+wave.seeds.join(', ')+' · '+fmt(c.contacted)+' simulated contacts');
 str('rate',pct(f.rate));str('test',target(f));
 str('count',fmt(f.empty)+' of '+fmt(wave.runs)+' batches were empty. The 95% simulation interval is '+span(f)+'.');
 str('shift',f.delta===0?'No change from the prior plan.':fmt(Math.abs(f.delta)*100,2)+' percentage points '+(f.delta<0?'below':'above')+' the prior plan.');
 chart([['Prior plan',c],['Buyer packet alone',rows.buyer],['All three tasks',f]]);
 $('metrics').replaceChildren();
 metric('metrics','Signed agreements',fmt(f.signed),'Prior plan · '+fmt(c.signed));
 metric('metrics','Accepted deliveries',fmt(f.accepted),'Prior plan · '+fmt(c.accepted));
 metric('metrics','Hours per acceptance',fmt(f.hours,2),'Prior plan · '+fmt(c.hours,2));
 str('paired',fmt(f.improved)+' batches gained their first accepted delivery and '+fmt(f.worsened)+' lost their last. The combined plan used '+fmt(f.hours_batch,2)+' hours per batch compared with '+fmt(c.hours_batch,2)+' previously.');
 $('plans').replaceChildren();$('effort').replaceChildren();
 for(const r of Object.values(rows)){
  row('plans',r.label,[fmt(r.scoped),fmt(r.quoted),fmt(r.declines),fmt(r.signed),fmt(r.accepted180),fmt(r.accepted),pct(r.rate),fmt(r.hours,2),fmt(r.units,2)],r===f);
  row('effort',r.label,[span(r),fmt(r.improved),fmt(r.worsened),fmt(r.hours_batch,2),fmt(r.per100,2)],r===f);
 }
 const sum=-(rows.scope.delta+rows.quote.delta+rows.buyer.delta);
 const range=wave.interaction_mc95;
 str('interaction','The three individual reductions total '+fmt(100*sum,2)+' percentage points. Together the reduction was '+fmt(-100*f.delta,2)+' points, giving an interaction of '+signed(100*wave.interaction,3)+' points.'+(range?' Its paired 95% simulation interval runs from '+signed(range[0]*100,3)+' to '+signed(range[1]*100,3)+' points.':''));
}
$('wave').onchange=refresh;refresh();
const d=report.diagnosis;
str('reasons','The prior simulation recorded '+fmt(d.declines)+' voluntary buyer declines across '+fmt(report.panels.reference.runs)+' batches. It separately recorded '+fmt(d.terms_hold)+' manual terms holds and '+fmt(d.rights_hold)+' rights or recipient holds. The agents cannot overturn those holds.');
metric('diagnosis','Extra declines',fmt(d.extra),'A buyer would have agreed at 80 units.');
metric('diagnosis','Avoided declines',fmt(d.prevented),'A buyer would have declined at 80 units.');
metric('diagnosis','Declines at both prices',fmt(d.declines-d.extra),'The specific reason remains unknown.');
function breakdown(){
 const key=$('group').value;
 str('groupHeading',key==='by_price'?'Hypothetical fee':key==='by_match'?'Simulated offer fit':'Buyer need');
 $('breakdown').replaceChildren();
 for(const r of d[key])row('breakdown',r.label,[fmt(r.decisions),fmt(r.declines),r.decisions?pct(r.declines/r.decisions):'—',fmt(r.extra),fmt(r.prevented)]);
}
$('group').onchange=breakdown;breakdown();
const pool=report.panels.pooled.rows;
for(const r of [pool.control,...Object.values(report.uniform_packets),pool.buyer]){
 row('packets',r===pool.buyer?'Match stated concern':r.label,[fmt(r.decisions),fmt(r.declines),pct(r.decline_rate),fmt(r.accepted),pct(r.rate)],r===pool.buyer);
}
for(const s of report.sensitivity){
 const a=s.control,b=s.combined;
 row('checks',s.label,[pct(a.rate),pct(b.rate),span(b),fmt(a.accepted),fmt(b.accepted)]);
 const body=el($('conditions'),'p',null,'note');
 el(body,'b',s.label+' · ');el(body,'span',s.detail);
}
function guide(parent,item,index){
 const box=el($(parent),'article',null,'box');
 if(index!=null)el(box,'div','Step '+(index+1)+' · '+fmt(item.minutes)+' min · '+fmt(item.days)+' days','eyebrow');
 el(box,'h3',item.label);el(box,'p','“'+item.question+'”');
 el(box,'p',item.action);el(box,'p',item.stop,'stop');
}
report.tasks.forEach((item,index)=>guide('tasks',item,index));
report.needs.forEach((item,index)=>$('need').add(new Option(item.label,String(index))));
function chooseNeed(){
 $('response').replaceChildren();
 guide('response',report.needs[$('need').value]);
}
$('need').onchange=chooseNeed;chooseNeed();
</script>
</body></html>
"""

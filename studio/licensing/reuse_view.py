"""Self-contained offline overlap report. Imported labels are rendered only as text."""
import json


def render(report):
    payload=json.dumps(report,ensure_ascii=True,allow_nan=False,separators=(",",":"))
    for literal,escaped in (("<",r"\u003c"),(">",r"\u003e"),("&",r"\u0026")):
        payload=payload.replace(literal,escaped)
    return PAGE.replace("__PAYLOAD__",payload)


PAGE=r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Studio Scout · Shared preparation</title>
<style>
*{box-sizing:border-box}
:root{--ink:#103632;--muted:#46645c;--teal:#00664d;--mint:#dcf3e8;--paper:#f3f7f4;--rule:#cfdfd7;--gold:#814409;--peach:#fff0d9}
body{margin:0;font:15px/1.52 system-ui,sans-serif;font-variant-numeric:tabular-nums;background:var(--paper);color:var(--ink)}
.wrap{width:min(1140px,94%);margin:auto}
.row,.brand,nav,.controls{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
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
.grid{display:grid;gap:12px;margin:16px 0;grid-template-columns:repeat(3,minmax(0,1fr))}
.box{border:1px solid var(--rule);border-radius:12px;padding:16px;background:#f8fbf8;font-size:14px;overflow-wrap:anywhere}
.box strong{display:block;font-size:clamp(34px,4vw,46px);line-height:1.24;letter-spacing:-.045em;margin:5px 0}
.score{background:#103632;color:white;border-color:#103632}
.score p{color:#d6efe6}
.box b{font-weight:680}
.callout{background:var(--peach);color:#673409;border-radius:10px;margin-top:14px;padding:12px 14px;font-size:14px}
label{display:block;color:var(--muted);font-size:13px;font-weight:650;min-width:0;max-width:100%}
select{max-width:100%;display:block;background:white;font:500 14px system-ui,sans-serif;color:var(--ink);border:1px solid #95b7aa;border-radius:8px;margin-top:5px;min-height:42px;padding:8px 30px 8px 10px}
:focus-visible{outline:3px solid #c56b1d;outline-offset:3px}
.scroll{overflow:auto;margin:13px 0}
table{border-collapse:collapse;font-size:14px;width:100%;min-width:680px}
th,td{padding:9px 8px;border-bottom:1px solid var(--rule);text-align:right;vertical-align:middle}
th:first-child,td:first-child{text-align:left}
thead{background:#edf4ee;color:#36594e;font-size:12px}
th[scope=row]{font-weight:540}
tr.focus{background:var(--mint)}
tr.focus th{font-weight:720;color:var(--teal)}
summary{cursor:pointer;font-weight:690;color:var(--teal);margin:12px 0 8px}
footer{padding:0 0 26px}
@media(max-width:870px){.box{padding:12px}.controls{gap:10px}}
@media(max-width:700px){.grid{grid-template-columns:1fr;gap:8px}.intro{padding:16px 0}section{padding:14px}.row{gap:8px}.controls,.row label,select{width:100%}nav{order:3;width:100%;justify-content:space-between;gap:4px}nav a{font-size:13px}header .eyebrow{font-size:10px}.brand{font-size:17px}h2{font-size:21px}}
@media print{nav,footer{display:none}.wrap{width:100%}.box,tr{break-inside:avoid}.scroll{overflow:visible}table{min-width:0!important}th,td{font-size:10px;padding:5px}.score,.score .eyebrow,.score p,header,header .eyebrow{color:var(--ink)}}
#ledger{margin-top:14px}
#bars{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;background:#f8fbf8;border-radius:12px;padding:15px}
#bars article{min-width:0}
.bar{display:grid;grid-template-columns:56px minmax(0,1fr) 46px;gap:7px;align-items:center;font-size:13px;margin-top:6px}
.bar b{text-align:right}
.track{height:11px;background:#e6eee8;border-radius:4px;overflow:hidden}
.prior,.selected{height:100%;background:#69817b}
.selected{background:#008260}
figcaption{margin-top:7px}
#steps .eyebrow{margin-bottom:6px}
@media(max-width:850px){#bars{grid-template-columns:1fr;gap:8px}}
</style>
</head>
<body id="top">
<header><div class="wrap row">
<div class="brand"><svg width="28" height="28" viewBox="0 0 32 32" aria-hidden="true" fill="none"><circle cx="16" cy="16" r="14.4" stroke="#91d8bd" stroke-width="1.7"/><path d="M24 7 18 18 8 25 13 14z" fill="#a3f4cf"/><circle cx="16" cy="16" r="2" fill="#102f33"/></svg>Studio Scout</div>
<nav><a href="#results">Results</a><a href="#effort">Workload</a><a href="#stress">Sensitivity</a><a href="#guide">Task guide</a></nav>
<span class="eyebrow">Offline · Synthetic</span></div></header>
<main class="wrap">
<noscript>Enable local JavaScript to explore the simulation.</noscript>
<div class="intro">
<div class="eyebrow">Independent licensing study · Overlap scenario</div>
<h1>Can the agents stop repeating work?</h1>
<p id="sample"></p>
<p class="note">An empty batch has no accepted delivery by day 365. The goal is strictly below 50%. All outcomes and effort estimates are simulated.</p>
</div>
<section id="results">
<div class="row">
<div><div class="eyebrow">Matched simulation</div><h2>Did the plan meet both goals?</h2></div>
<div class="controls">
<label>Sample<select id="wave"><option value="pooled">Both fresh samples</option><option value="validation">Validation</option><option value="replication">Replication</option><option value="reference">Previous study replay</option></select></label>
<label>Compare with prior plan<select id="plan"></select></label>
</div>
</div>
<p id="sampleInfo" class="note"></p>
<div class="grid" id="metrics" aria-live="polite"></div>
<p id="result"></p>
<p class="note" id="paired"></p>
<p class="note">Waiting for fit postpones preparation of the second example. Reuse alone keeps decisions fixed. The three single-stage plans wait for fit and reuse covered work across all tasks, then check for an open issue only at the named stage. The full strategy checks all three stages.</p>
<div class="scroll" tabindex="0" role="region" aria-label="Compare all strategies in the selected sample">
<table style="min-width:860px"><thead><tr><th scope="col">Strategy</th><th scope="col">Signed</th><th scope="col">Accepted<br>day 365</th><th scope="col">Empty<br>batches</th><th scope="col">Empty<br>share</th><th scope="col">95% simulation<br>interval</th><th scope="col">Hours per<br>batch</th><th scope="col">Hours per<br>acceptance</th></tr></thead>
<tbody id="plans"></tbody></table>
</div>
<details><summary>Inspect earlier stages, contact yield and cost</summary>
<div class="scroll" tabindex="0" role="region" aria-label="Compare stages and cost">
<table><thead><tr><th scope="col">Strategy</th><th scope="col">Scopes</th><th scope="col">Qualified<br>quotes</th><th scope="col">Accepted<br>day 180</th><th scope="col">Accepted per<br>100 contacts</th><th scope="col">Units per<br>acceptance</th></tr></thead>
<tbody id="funnel"></tbody></table>
</div>
<p class="note">Cost uses fictional payment units. Hours and cost include unsuccessful work. A dash marks an undefined ratio. Time measures operator effort, excluding computing time.</p>
</details>
<p id="assumptions" class="callout"></p>
<p class="note" id="expectation"></p>
</section>
<section id="effort">
<div class="eyebrow">Operator time · Selected comparison</div>
<h2>Where does the work change?</h2>
<p id="labor"></p>
<figure id="ledger">
<div id="bars"></div>
<figcaption>Minutes per batch across the three additional tasks. Gray marks the prior plan. Green marks the selected strategy. The same scale applies to all three tasks.</figcaption>
</figure>
<div class="scroll" tabindex="0" role="region" aria-label="Inspect duplicated preparation and reuse">
<table style="min-width:790px"><thead><tr><th scope="col">Task</th><th scope="col">Times<br>reached</th><th scope="col">Prior<br>duplicates</th><th scope="col">Remaining<br>duplicates</th><th scope="col">Full<br>preparations</th><th scope="col">Inputs<br>reused</th><th scope="col">Of those,<br>redirected</th><th scope="col">Minutes<br>per visit</th><th scope="col">Min saved<br>per batch</th></tr></thead>
<tbody id="stageRows"></tbody></table>
</div>
<p class="note">Prior duplicates reflect the original tasks on the selected plan’s visits. Remaining duplicates include any supplemental work that also repeated a check. The model counts relevant duplicates only after a run. The agent can act only on documented coverage. Reuse includes covered inputs even when the original task was irrelevant. Redirected work is the subset where the agent addresses an open issue instead.</p>
<details><summary>Reconcile the change in total labor</summary>
<div class="scroll" tabindex="0" role="region" aria-label="Reconcile operator time">
<table><thead><tr><th scope="col">Source of time change</th><th scope="col">Minutes saved per batch</th><th scope="col">Total hours saved</th></tr></thead>
<tbody id="reconcile"></tbody></table>
</div>
<p class="note">Positive values save time. Negative values add work. More proposals can reach independent rights, technical and final review. Those checks still take time.</p>
</details>
</section>
<section id="stress">
<div class="eyebrow">Both fresh samples · Fixed comparison</div>
<h2>What happens if the assumptions change?</h2>
<p class="note">The sample and strategy selectors above do not change this comparison. Each row shows the outcome under its own assumptions.</p>
<div class="scroll" tabindex="0" role="region" aria-label="Compare sensitivity scenarios">
<table style="min-width:750px"><thead><tr><th scope="col">Scenario</th><th scope="col">Accepted</th><th scope="col">Empty<br>share</th><th scope="col">95% simulation<br>interval</th><th scope="col">Hours per<br>batch</th><th scope="col">Hours per<br>acceptance</th></tr></thead>
<tbody id="stressRows"></tbody></table>
</div>
<div id="conditions"></div>
<p class="callout">Intervals describe random variation inside the model. Replaying the same profiles adds no independent evidence about studios, buyer decisions or actual labor savings.</p>
</section>
<section id="guide">
<div class="row">
<div><div class="eyebrow">Preparation only · Human review</div><h2>What can the next agent reuse?</h2></div>
<label>Task<select id="stage"></select></label>
</div>
<p id="source"></p>
<div class="grid" id="steps" aria-live="polite"></div>
<p class="note" id="time"></p>
<p class="callout">Reuse requires current evidence for the same case and approved scope. When an answer is already documented, choose at most one confirmed gap. Stop on a refusal or hard limit. Consent, holder authority, commercial approval, technical checks and final acceptance still require independent review.</p>
</section>
</main>
<footer class="wrap row"><span>Offline study only. No outreach, purchase, signature or deployment.</span><a href="#top">Back to top ↑</a></footer>
<script type="application/json" id="data">__PAYLOAD__</script>
<script>
'use strict';
const $=id=>document.getElementById(id),report=JSON.parse($('data').textContent);
const str=(id,value)=>$(id).textContent=value;
const fmt=(x,n=0)=>x==null?'—':x.toLocaleString('en-US',{minimumFractionDigits:n,maximumFractionDigits:n});
const pct=x=>x==null?'—':fmt(100*x,x!==.5&&Math.abs(x-.5)<.0001?4:2)+'%';
const span=r=>pct(r.lower)+' to '+pct(r.upper);
const sign=(x,n=2)=>(x>0?'+':'')+fmt(x,n);
const prettyChange=(value,base)=>{
 if(value==null||base==null||base===0)return 'No comparable ratio';
 if(value===base)return 'Unchanged';
 return pct(Math.abs(value-base)/base)+(value<base?' lower':' higher');
};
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
function metric(label,value,caption,delta,primary=false){
 const box=el($('metrics'),'article',null,primary?'box score':'box');
 el(box,'div',label,'eyebrow');el(box,'strong',value);el(box,'b',delta);el(box,'p',caption,'note');
}
const panels=report.panels,pool=panels.pooled;
const stages=['scope','quote','buyer'];
const labels=Object.fromEntries(stages.map((k,i)=>[k,report.tasks[i].label]));
str('sample','30 studio profiles per batch · 25 eligible · 5 held · '+fmt(pool.runs)+' fresh batches');
str('assumptions',report.assumptions);
const expected=report.expectation;
str('expectation','Independent calculation for the full plan · Averaging the modeled probabilities over the same profiles gives '+pct(expected.control)+' empty before and '+pct(expected.targeted)+' after. These are expected values under the model. The table shows actual simulation draws. The main model assumes an extra question cannot make a decision worse. The sensitivity table also tests adverse reactions.');
for(const [key,r] of Object.entries(pool.rows)){
 if(key!=='control')$('plan').add(new Option(r.label,key));
}
$('plan').value='targeted';
function refresh(){
 const sample=panels[$('wave').value],rows=sample.rows,c=rows.control,p=rows[$('plan').value];
 const seeds=sample.seeds;
 const consecutive=seeds.length>1&&seeds.every((x,i)=>x===seeds[0]+i);
 const seedText=consecutive?seeds[0]+'–'+seeds[seeds.length-1]:seeds.join(', ');
 str('sampleInfo',fmt(sample.runs)+' matched batches · Seeds '+seedText+' · '+p.label+' compared with '+c.label);
 const status=p.rate>=.5?'Target missed':p.upper>=.5?'Estimate below 50%, interval reaches 50%':'Interval below 50% in this model';
 $('metrics').replaceChildren();
 metric('Empty at day 365',pct(p.rate),'Prior plan · '+pct(c.rate),status,true);
 metric('Hours per batch',fmt(p.hours_batch,2),'Prior plan · '+fmt(c.hours_batch,2),prettyChange(p.hours_batch,c.hours_batch));
 metric('Hours per acceptance',fmt(p.hours,2),'Prior plan · '+fmt(c.hours,2),prettyChange(p.hours,c.hours));
 const comparable=p.hours!=null&&c.hours!=null;
 const verdict=!comparable?'Hours per acceptance cannot be compared. ':p.rate<.5&&p.hours_batch<c.hours_batch&&p.hours<c.hours?'The point estimates meet both goals. ':'The point estimates fall short of at least one goal. ';
 str('result',verdict+fmt(p.empty)+' of '+fmt(sample.runs)+' batches were empty. The 95% simulation interval is '+span(p)+'. '+(p.delta===0?'The empty share stayed unchanged.':'The empty share moved '+(p.delta<0?'down ':'up ')+fmt(Math.abs(p.delta)*100,3)+' percentage points.'));
 str('paired',fmt(p.improved)+' batches gained their first accepted delivery. '+fmt(p.worsened)+' lost their last. The matched sample produced '+fmt(p.accepted)+' acceptances compared with '+fmt(c.accepted)+' previously.');
 $('plans').replaceChildren();$('funnel').replaceChildren();
 for(const r of Object.values(rows)){
  row('plans',r.label,[fmt(r.signed),fmt(r.accepted),fmt(r.empty),pct(r.rate),span(r),fmt(r.hours_batch,2),fmt(r.hours,2)],r===p);
  row('funnel',r.label,[fmt(r.scoped),fmt(r.quoted),fmt(r.accepted180),fmt(r.per100,2),fmt(r.units,2)],r===p);
 }
 showWork(c,p,sample.runs);
}
function showWork(c,p,n){
 $('bars').replaceChildren();$('stageRows').replaceChildren();$('reconcile').replaceChildren();
 const max=Math.max(1,...stages.flatMap(k=>[c.stages[k].minutes,p.stages[k].minutes]));
 let staged=0,remaining=0,duplicated=0;
 for(const k of stages){
  const a=c.stages[k],b=p.stages[k],saved=a.minutes-b.minutes;
  staged+=saved;remaining+=b.remaining;duplicated+=b.duplicate;
  const box=el($('bars'),'article');
  el(box,'h3',labels[k]);
  for(const [name,r] of [['Prior',a],['Selected',b]]){
   const line=el(box,'div',null,'bar');
   el(line,'span',name);
   const track=el(line,'div',null,'track');
   el(track,'div',null,r===a?'prior':'selected').style.width=100*r.minutes/max+'%';
   el(line,'b',fmt(r.minutes/n,2));
  }
  row('stageRows',labels[k],[fmt(b.reached),fmt(b.duplicate),fmt(b.remaining),fmt(b.full),fmt(b.reused),fmt(b.redirected),b.reached?fmt(b.minutes/b.reached,2):'—',sign(saved/n)]);
 }
 const deferred=p.deferred_minutes-c.deferred_minutes;
 const total=c.minutes-p.minutes;
 const downstream=total-staged-deferred;
 str('labor','Across the stages reached by '+p.label+', '+fmt(duplicated)+' relevant tasks would have repeated prior work. After the selected strategy, '+fmt(remaining)+' relevant repeats remained. '+(total===0?'Total operator time stayed unchanged.':'The overall change was '+fmt(Math.abs(total/n),2)+(total>0?' fewer':' additional')+' operator minutes per batch.'));
 for(const [label,value] of [['Three tasks including lookup',staged],['Deferring the second example until fit',deferred],['Other work as cases advance',downstream],['Net operator time',total]]){
  row('reconcile',label,[sign(value/n),sign(value/60)],label==='Net operator time');
 }
}
$('wave').onchange=refresh;$('plan').onchange=refresh;refresh();
function stressRow(label,r,active){
 row('stressRows',label,[fmt(r.accepted),pct(r.rate),span(r),fmt(r.hours_batch,2),fmt(r.hours,2)],active);
}
stressRow(pool.rows.control.label,pool.rows.control,false);
stressRow(pool.rows.targeted.label,pool.rows.targeted,true);
for(const s of report.stress){
 stressRow(s.label,s.row,false);
 const line=el($('conditions'),'p',null,'note');
 el(line,'b',s.label+' · ');el(line,'span',s.detail);
}
report.tasks.forEach((item,index)=>$('stage').add(new Option(item.label,String(index))));
function showGuide(){
 const task=report.tasks[$('stage').value];
 str('source','Check the existing work first. '+task.source);
 $('steps').replaceChildren();
 const titles=['Primary task','First possible gap','Second possible gap'];
 task.steps.forEach((text,index)=>{
  const card=el($('steps'),'article',null,'box');
  el(card,'div',titles[index],'eyebrow');el(card,'p',text);
 });
 str('time','Assumed operator effort before checking the register is '+fmt(task.minutes)+' minutes for full preparation. A single supplemental task takes '+fmt(task.supplement)+' minutes.'+($('stage').value==='2'?' This example uses a stated budget concern.':''));
}
$('stage').onchange=showGuide;showGuide();
</script>
</body></html>
"""

"""Interactive, file-local review of matched synthetic acquisition runs."""
import json


def render(report):
    """All variable text comes from JSON and reaches the page as text nodes."""
    fields=("total","eligible","holds","panels","stress","consistent")
    payload=json.dumps({key:report[key] for key in fields},ensure_ascii=True,
                       allow_nan=False,separators=(",",":"))
    for literal,escaped in (("<",r"\u003c"),(">",r"\u003e"),("&",r"\u0026")):
        payload=payload.replace(literal,escaped)
    return PAGE.replace("__REPORT__",payload)


PAGE=r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Studio Scout · Acquisition reliability</title>
<style>
*{box-sizing:border-box}
:root{--ink:#103632;--green:#006850;--dark:#113236;--muted:#47645d;--line:#d5e3dc;--cloud:#f5f9f6;--mint:#dff5e8;--gold:#854311;--warm:#fff0da;--prior:#788a8c}
body{margin:0;font:15px/1.5 system-ui,sans-serif;font-variant-numeric:tabular-nums;background:#f1f6f2;color:var(--ink)}
main,.wrap{width:min(1160px,94%);margin:auto}
header{background:var(--dark);color:white;padding:15px 0}
.flex,.title,nav,.controls,.key{display:flex;align-items:center;flex-wrap:wrap;gap:16px}
.flex{justify-content:space-between}
.title{gap:9px;font-size:19px;font-weight:750;letter-spacing:-.03em}
nav a{color:white;text-decoration:none;font-size:14px;font-weight:610}
a,summary,button{color:var(--green);text-underline-offset:3px}
summary,button,select{cursor:pointer}
a:hover,button:hover,summary:hover{text-decoration:underline}
:focus-visible{outline:3px solid #c06018;outline-offset:3px}
.eyebrow{color:var(--green);text-transform:uppercase;letter-spacing:.115em;font-weight:750;font-size:12px}
header .eyebrow,.score .eyebrow{color:#adedd3}
h1,h2,h3,p{margin:0}
h1,h2,h3{letter-spacing:-.035em;line-height:1.14;text-wrap:balance}
h1{font-size:clamp(30px,4vw,45px);margin:7px 0 11px}
h2{font-size:24px;margin:5px 0 6px}
h3{font-size:17px;margin:4px 0}
p+p{margin-top:7px}
.small,summary,footer{color:var(--muted);font-size:13px}
.intro{padding:27px 0 18px}
.intro p{max-width:820px}
.total{min-width:185px;border-left:1px solid #b6d0c1;padding:3px 20px}
.total strong{font-size:32px;display:block;letter-spacing:-.04em}
section{background:white;border:1px solid var(--line);border-radius:15px;padding:21px 23px;margin-bottom:16px;scroll-margin-top:10px}
.legend,.key{font-size:12px;color:var(--muted);font-weight:630}
.key{gap:7px}
.key i,.marker,.dot{display:inline-block;background:var(--green);border-radius:100%}
.key i{width:10px;height:10px}
i.before,.marker{background:white;border:2px solid var(--prior)}
i.bound{border-radius:0;width:0;height:15px;border-left:2px dashed var(--gold);background:transparent}
.scroll{overflow:auto;margin:12px 0}
table{border-collapse:collapse;min-width:780px;width:100%;font-size:14px}
th,td{padding:9px 8px;border-bottom:1px solid var(--line);text-align:right;vertical-align:middle}
th:first-child,td:first-child{text-align:left}
thead{background:#eef5f0;color:#3b5a4d;font-size:12px}
th[scope=row]{font-weight:560}
tr.active{background:#e8f6ed}
tr.active th{color:var(--green);font-weight:740}
button{padding:1px 0;text-align:left;line-height:1.28;background:transparent;border:none;font:inherit;font-weight:650}
button[aria-pressed=true]{text-decoration:underline;text-decoration-thickness:2px}
#matrix th:nth-child(3){width:30%;min-width:175px}
.band{height:22px;position:relative;background:linear-gradient(transparent 47%,#d3e0db 47% 53%,transparent 53%)}
.band i{position:absolute;top:50%;transform:translate(-50%,-50%)}
.band .mid{border-left:2px dashed #a7591e;height:30px}
.band .bar{background:#1f836a;height:4px;transform:translate(0,-50%);border-radius:9px}
.band .marker{height:11px;width:11px}
.band .dot{height:12px;width:12px;box-shadow:0 0 0 1.5px white}
.axis{display:flex;justify-content:space-between;margin:0 -4px}
.pill{display:inline-block;border-radius:6px;padding:3px 7px;font-size:12px;font-weight:700;color:#095d43;background:#def3e6;white-space:nowrap}
.warn{background:var(--warm);color:var(--gold)}
.notice{padding:11px 14px;border-radius:9px;margin-top:12px;font-size:14px;background:#eef6f0}
.notice.warn{background:var(--warm);color:#713909}
label{font-size:13px;font-weight:630;color:var(--muted);min-width:0;max-width:100%}
select{display:block;max-width:300px;min-height:40px;padding:7px 23px 7px 10px;background:white;color:var(--ink);font:520 14px system-ui,sans-serif;border:1px solid #9db8aa;border-radius:8px;margin-top:4px}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:14px 0}
.card{padding:15px;background:var(--cloud);border-radius:12px;border:1px solid var(--line);overflow-wrap:anywhere}
.card strong{display:block;font-size:clamp(30px,4vw,43px);letter-spacing:-.05em;line-height:1.22;margin:5px 0}
.card b{font-size:14px}
.score{background:var(--dark);color:white;border-color:var(--dark)}
.score .small{color:#c4e6d9}
summary{font-weight:670;color:var(--green);margin:12px 0 6px}
#notes p{margin-top:6px}
#findings .card{font-size:14px}
footer{padding:0 0 24px}
@media(max-width:920px){.intro{gap:10px}.total{display:flex;align-items:center;gap:8px;border:0;padding:0}.total strong{font-size:23px}}
@media(max-width:720px){
 .grid{grid-template-columns:1fr;gap:8px}.card{padding:12px}.controls,label,select{width:100%;max-width:100%}
 section{padding:15px}.intro{padding:17px 0}.title{font-size:17px}h2{font-size:21px}nav{width:100%;order:3;justify-content:space-between;gap:5px}
 .flex,.controls{gap:10px}nav a{font-size:13px}header .eyebrow{font-size:10px}
 .scroll{padding-bottom:5px}th,td{padding:8px 7px}
 #matrix{min-width:0;font-size:13px}
 #matrix th:nth-child(3),#matrix td:nth-child(3),#matrix th:nth-child(2),#matrix td:nth-child(2){display:none}
 #matrix th,#matrix td{padding:8px 4px}#matrix .pill{font-size:11px;padding:3px 5px}
}
@media print{header,footer,.controls,.legend{display:none}.wrap,main{width:100%}.scroll{overflow:visible}table{min-width:0!important}th,td{font-size:10px;padding:4px}tr,.card{break-inside:avoid}.score,.score .small,.score .eyebrow{color:var(--ink)}section{padding:10px}}
</style>
</head>
<body id="top">
<header><div class="wrap flex">
<div class="title"><svg width="28" height="28" viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="14.4" fill="none" stroke="#91d8bd" stroke-width="1.7"/><path d="M24 7 18 18 8 25 13 14z" fill="#a3f4cf"/><circle cx="16" cy="16" r="2" fill="#102f33"/></svg>Studio Scout</div>
<nav><a href="#overview">Consistency</a><a href="#compare">Operator time</a><a href="#risk">Sensitivity</a><a href="#field">Field use</a></nav>
<div class="eyebrow">Offline · Synthetic</div></div></header>
<main>
<noscript>Enable local JavaScript to explore the simulated results.</noscript>
<div class="intro flex">
<div><div class="eyebrow">Independent licensing study · Acquisition</div>
<h1>Can fewer batches end empty?</h1>
<p id="sample"></p>
<p class="small">An empty batch has zero accepted deliveries by day 365. A signed agreement alone does not count.</p></div>
<div class="total"><strong id="total"></strong><span class="small">scenarios met every goal</span></div>
</div>
<section id="overview">
<div class="flex">
<div><div class="eyebrow">Both fresh waves · Full plan</div><h2>How reliable is the improvement?</h2></div>
<div class="legend flex"><span class="key"><i class="before"></i>Prior</span><span class="key"><i></i>Revised with 95% interval</span><span class="key"><i class="bound"></i>50% goal</span></div>
</div>
<p class="small">Select a scenario to see where the hours and deliveries changed.</p>
<div class="scroll" role="region" aria-label="Scenario comparisons" tabindex="0">
<table id="matrix"><thead><tr><th scope="col">Source of error</th><th scope="col">Prior</th><th scope="col"><div class="axis"><span id="start"></span><span>50%</span><span id="end"></span></div></th><th scope="col">Revised</th><th scope="col">95% interval</th><th scope="col">All goals</th></tr></thead><tbody id="overviewRows"></tbody></table>
</div>
<p class="small">A pass requires the upper 95% limit below 50% and fewer hours per batch and per acceptance in each wave and in the pooled results. The intervals describe random variation inside this model.</p>
<p class="notice" id="rule"></p>
</section>
<section id="compare">
<div class="flex">
<div><div class="eyebrow">Matched comparison</div><h2>What changed for operators?</h2></div>
<div class="controls">
<label>Scenario<select id="scenario"></select></label>
<label>Sample<select id="wave"><option value="pooled">Both waves</option><option value="validation">Validation</option><option value="replication">Replication</option></select></label>
</div></div>
<p id="caption" class="small"></p>
<div id="metrics" class="grid" aria-live="polite"></div>
<p id="impact"></p>
<p class="small" id="paired"></p>
<div class="scroll" role="region" aria-label="Stepwise impact" tabindex="0">
<table><thead><tr><th scope="col">Cumulative changes</th><th scope="col">Empty</th><th scope="col">Empty<br>share</th><th scope="col">95% simulation<br>interval</th><th scope="col">Signed</th><th scope="col">Accepted</th><th scope="col">Hours per<br>batch</th><th scope="col">Hours per<br>acceptance</th></tr></thead><tbody id="stages"></tbody></table>
</div>
<div class="grid" id="findings"></div>
<details><summary>Reconcile operator minutes per batch</summary>
<div class="scroll" role="region" aria-label="Time from one plan to the next" tabindex="0">
<table><thead><tr><th scope="col">Change from the previous step</th><th scope="col">Minutes saved per batch</th><th scope="col">Newly accepted deliveries, net</th><th scope="col">Fewer empty batches, net</th></tr></thead>
<tbody id="timeRows"></tbody></table>
</div>
<p class="small">Positive minutes indicate time saved. Each change includes all additional downstream work. Delivery and batch counts are totals for the selected sample.</p>
<p id="room" class="notice"></p>
</details>
<details open><summary>Compare the two fresh waves</summary>
<div class="scroll" role="region" aria-label="Consistency by sample" tabindex="0">
<table><thead><tr><th scope="col">Full plan</th><th scope="col">Batches</th><th scope="col">Prior<br>empty</th><th scope="col">Revised<br>empty</th><th scope="col">Upper 95%<br>limit</th><th scope="col">Seeds at<br>or above 50%</th><th scope="col">Minutes saved<br>per batch</th><th scope="col">Hours saved per<br>acceptance</th></tr></thead><tbody id="waves"></tbody></table>
</div>
<p class="small">A seed groups a fixed set of simulation draws. A passing wave can still contain individual seeds with at least half of batches empty.</p></details>
<details><summary>Trace the funnel and fictional costs</summary>
<div class="scroll" role="region" tabindex="0" aria-label="Conversion by stage"><table>
<thead><tr><th scope="col">Plan</th><th scope="col">Contacts</th><th scope="col">Calls</th><th scope="col">Scoped</th><th scope="col">Quotes</th><th scope="col">Signed</th><th scope="col">Accepted<br>day 180</th><th scope="col">Accepted<br>day 365</th><th scope="col">Accepted per<br>100 contacts</th><th scope="col">Units per<br>acceptance</th></tr></thead>
<tbody id="funnel"></tbody></table></div>
<p class="small">Cost uses fictional budget units. Simulated labor includes failed attempts and downstream reviews. The same 30 profiles are replayed each time.</p></details>
</section>
<section id="risk">
<div class="eyebrow">Fixed stress tests · Both waves</div>
<h2>Where does the strategy break?</h2>
<p class="small">These rows always use the combined 10% false-match and fully shared scenario. Selectors above change only the matched comparison.</p>
<div class="scroll" tabindex="0" role="region" aria-label="Sensitivity tests"><table>
<thead><tr><th scope="col">Condition</th><th scope="col">Empty<br>share</th><th scope="col">95% simulation<br>interval</th><th scope="col">Accepted</th><th scope="col">Hours per<br>batch</th><th scope="col">Hours per<br>acceptance</th></tr></thead>
<tbody id="stress"></tbody></table></div>
<div id="notes" class="small"></div>
<p class="notice warn">All performance figures are simulated. Repeated draws cannot establish access to new evidence, customer intent, real labor savings or commercial demand.</p>
</section>
<section id="field">
<div class="eyebrow">Human review · Before any real use</div>
<h2>What should the team verify?</h2>
<div class="grid">
<article class="card"><h3>Match the exact item</h3><p>Check the title, revision, scope and evidence with a second reviewer. Prepare the original work when coverage is uncertain. Track incorrect matches and minutes spent verifying them.</p></article>
<article class="card"><h3>Separate the blocker</h3><p>Trace two observations back to their sources. Copies of one issue count once. Work on at most one distinct, documented gap at each stage.</p></article>
<article class="card"><h3>Protect the decision</h3><p>Check a different source only for eligible gaps before contact. Stop on refusal or missing permission. Keep authority, commercial terms, rights and final acceptance under independent human review.</p></article>
</div>
<p class="small">Track all operator and reviewer time, including screening, setup, corrections and failed attempts. Keep simulated results out of field feedback.</p>
</section></main>
<footer class="wrap flex"><span>Local study only. No outreach, purchase, signature or deployment.</span><a href="#top">Back to top ↑</a></footer>
<script type="application/json" id="data">__REPORT__</script>
<script>
'use strict';
const $=id=>document.getElementById(id),data=JSON.parse($('data').textContent);
const txt=(id,value)=>$(id).textContent=value;
const fmt=(x,n=0)=>x==null?'—':x.toLocaleString('en-US',{minimumFractionDigits:n,maximumFractionDigits:n});
const pct=x=>x==null?'—':fmt(100*x,x!==.5&&Math.abs(x-.5)<.0001?4:2)+'%';
const signed=(x,n=2)=>x==null?'—':(x>0?'+':'')+fmt(x,n);
const ci=r=>pct(r.lower)+' – '+pct(r.upper);
const diff=(p,c)=>p==null||!c?'No comparable ratio':p===c?'Unchanged':pct(Math.abs(p-c)/c)+(p<c?' lower':' higher');
function el(parent,tag,text,cls){
 const item=document.createElement(tag);
 if(text!=null)item.textContent=text;
 if(cls)item.className=cls;
 parent.append(item);
 return item;
}
function row(id,label,values,active=false){
 const tr=el($(id),'tr',null,active?'active':'');
 el(tr,'th',label).scope='row';
 for(const value of values)el(tr,'td',value);
 return tr;
}
function metric(label,value,prior,detail,main=false){
 const box=el($('metrics'),'article',null,main?'card score':'card');
 el(box,'div',label,'eyebrow');el(box,'strong',value);el(box,'b',detail);el(box,'p','Previous workflow · '+prior,'small');
}
function insight(label,heading,detail){
 const box=el($('findings'),'article',null,'card');
 el(box,'div',label,'eyebrow');el(box,'h3',heading);el(box,'p',detail);
}
const pool=data.panels.pooled, scenarios=Object.entries(pool.scenarios);
const passed=scenarios.filter(([k])=>data.consistent[k]).length;
txt('total',passed+' / '+scenarios.length);
txt('sample',data.total+' studio profiles · '+data.eligible+' eligible · '+data.holds+' held · '+fmt(pool.runs)+' fresh matched batches per scenario');
txt('rule','A false match marks new work as covered. A shared blocker makes an alternative repeat the original information. With full sharing, new gains must come from another step.');
const values=scenarios.flatMap(([,s])=>[s.rows.prior.rate,s.rows.full.lower,s.rows.full.upper]);
const radius=Math.min(.5,Math.max(.02,Math.ceil(100*Math.max(...values.map(v=>Math.abs(.5-v)))+.2)/100));
const x=v=>100*(v-.5+radius)/(2*radius);
txt('start',Math.round(50-100*radius)+'%');txt('end',Math.round(50+100*radius)+'%');
const buttons=[];
for(const [k,s] of scenarios){
 const a=s.rows.prior,b=s.rows.full,ok=data.consistent[k];
 $('scenario').add(new Option(s.label,k));
 const tr=el($('overviewRows'),'tr');
 const heading=el(tr,'th');heading.scope='row';
 const button=el(heading,'button',s.label);
 buttons.push([button,tr,k]);
 button.onclick=()=>{$('scenario').value=k;update();$('compare').scrollIntoView({block:'start'});};
 el(tr,'td',pct(a.rate));
 const band=el(el(tr,'td'),'div',null,'band');
 function mark(v,cls){const m=el(band,'i',null,cls);m.style.left=x(v)+'%';return m;}
 mark(.5,'mid');mark(b.lower,'bar').style.width=(x(b.upper)-x(b.lower))+'%';
 mark(a.rate,'marker');mark(b.rate,'dot');
 el(tr,'td',pct(b.rate));el(tr,'td',ci(b));
 el(el(tr,'td'),'span',ok?'Pass':'Miss',ok?'pill':'pill warn');
}
function update(){
 const key=$('scenario').value,wave=$('wave').value;
 const sample=data.panels[wave],scenario=sample.scenarios[key],r=scenario.rows,p=r.full,a=r.prior;
 const n=sample.runs,annual=p.hours,previous=a.hours;
 for(const [button,tr,k] of buttons){
  button.setAttribute('aria-pressed',String(k===key));tr.className=k===key?'active':'';
 }
 for(const id of ['metrics','stages','waves','funnel','findings','timeRows'])$(id).replaceChildren();
 txt('caption',scenario.label+' · '+fmt(n)+' matched batches · The final row includes every change above it.');
 metric('Empty by day 365',pct(p.rate),pct(a.rate),'95% interval · '+ci(p),true);
 metric('Hours per batch',fmt(p.hours_batch,2),fmt(a.hours_batch,2),diff(p.hours_batch,a.hours_batch));
 metric('Hours per acceptance',fmt(annual,2),fmt(previous,2),diff(annual,previous));
 const minuteChange=(p.minutes-a.minutes)/n;
 const workload=minuteChange===0?'the same number of':fmt(Math.abs(minuteChange),2)+(minuteChange<0?' fewer':' more');
 txt('impact',fmt(p.empty)+' batches ended empty. The full plan used '+workload+' operator minutes per batch. Accepted deliveries changed from '+fmt(a.accepted)+' to '+fmt(p.accepted)+'.');
 txt('paired',fmt(p.improved)+' batches gained their first acceptance and '+fmt(p.worsened)+' lost their last. The paired change in empty share was '+signed(100*(p.rate-a.rate),3)+' percentage points (95% interval '+signed(p.paired_mc95[0]*100,3)+' to '+signed(p.paired_mc95[1]*100,3)+').');
 let prev=a;
 function timeRow(label,t,base,active=false){
  row('timeRows',label,[signed((base.minutes-t.minutes)/n),signed(t.accepted-base.accepted,0),signed(base.empty-t.empty,0)],active);
 }
 for(const k of ['prior','timing','verify','readback','full']){
  const t=r[k];
  if(k!=='prior')timeRow(t.label,t,prev);
  prev=t;
  row('stages',t.label,[fmt(t.empty),pct(t.rate),ci(t),fmt(t.signed),fmt(t.accepted),fmt(t.hours_batch,2),fmt(t.hours,2)],k==='full');
  row('funnel',t.label,[fmt(t.contacted),fmt(t.called),fmt(t.scoped),fmt(t.quoted),fmt(t.signed),fmt(t.accepted180),fmt(t.accepted),fmt(t.per100,2),fmt(t.units,2)],k==='full');
 }
 timeRow('Full plan compared with prior',p,a,true);
 txt('room',minuteChange<0?'Another '+fmt(-60*minuteChange/data.eligible,1)+' seconds of unmodeled work per eligible profile would erase the time saving per batch.':'The full plan has no spare time for additional work under these assumptions.');
 insight('Coverage review',p.claimed_false?pct(p.retained_false/p.claimed_false)+' slipped through':'No false claims observed',
    p.claimed_false?fmt(p.retained_false)+' of '+fmt(p.claimed_false)+' false matches went undetected. This is visible only in simulation.':'No mistaken coverage was recorded in this sample. The false-match proportion is undefined.');
 insight('Issue review',fmt(p.shared_skips)+' repeats flagged','Candidate questions marked as the same issue were skipped. Two agreeing observations changed the initial scope question '+fmt(p.question_changes)+' times.');
 const lookups=p.lookups!=null?fmt(p.lookups)+' index checks found '+fmt(p.records)+' records and added ':'The separate evidence source added ';
 insight('Additional source',fmt(p.added_wins)+' accepted deliveries',lookups+fmt(p.added_contacts)+' first contacts across these batches. No studio received another attempt.');
 for(const [k,label] of [['validation','Validation'],['replication','Replication'],['pooled','Both waves']]){
  const panel=data.panels[k],d=panel.scenarios[key].rows,b=d.full,c=d.prior;
  const saved=c.hours==null||b.hours==null?null:c.hours-b.hours;
  row('waves',label,[fmt(panel.runs),pct(c.rate),pct(b.rate),pct(b.upper),fmt(b.seeds-b.below_seeds)+' / '+fmt(b.seeds),signed((c.minutes-b.minutes)/panel.runs),signed(saved)],wave===k);
 }
}
$('scenario').value='worst';$('scenario').onchange=update;$('wave').onchange=update;update();
function stress(label,r,active=false){
 row('stress',label,[pct(r.rate),ci(r),fmt(r.accepted),fmt(r.hours_batch,2),fmt(r.hours,2)],active);
}
stress('Previous workflow',pool.scenarios.worst.rows.prior);
stress('Full plan',pool.scenarios.worst.rows.full,true);
for(const test of data.stress){
 stress(test.label,test.row);
 const note=el($('notes'),'p');
 el(note,'b',test.label+' · ');el(note,'span',test.detail);
}
</script>
</body></html>
"""

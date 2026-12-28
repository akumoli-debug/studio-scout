"""Self-contained experiment viewer. Imported strings are data, never HTML."""
import json


def render(report, cards):
    payload = json.dumps([report, cards], ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    for literal, escaped in (("<", r"\u003c"), (">", r"\u003e"), ("&", r"\u0026")):
        payload = payload.replace(literal, escaped)
    return PAGE.replace("__PAYLOAD__", payload)


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Studio Scout · Scope, terms and pricing</title>
<style>
*{box-sizing:border-box}
:root{--ink:#103632;--muted:#4e675f;--green:#006142;--light:#dff4e9;--line:#d2e2da;--ochre:#803e08;--sand:#fff0da}
body{margin:0;background:#f3f6f3;color:var(--ink);font:15px/1.5 system-ui,sans-serif;font-variant-numeric:tabular-nums}
.wrap{width:min(1160px,94%);margin:auto}
.row,.brand,nav{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.row{justify-content:space-between}
.brand{font-weight:750;font-size:19px;letter-spacing:-.03em;gap:8px}
header{background:#113236;color:white;padding:14px 0}
nav a{color:white;text-decoration:none;font-size:14px;font-weight:590}
.kicker{letter-spacing:.11em;font-size:12px;font-weight:740;text-transform:uppercase;color:var(--green)}
header .kicker,.score .kicker{color:#ace9cd}
a{color:var(--green);text-underline-offset:3px}
a:hover{text-decoration:underline}
h1,h2,h3,p{margin:0}
h1,h2,h3{line-height:1.16;letter-spacing:-.035em;text-wrap:balance}
h1{font-size:clamp(30px,4vw,46px);margin:7px 0 10px}
h2{font-size:24px;margin:5px 0 10px}
h3{font-size:18px}
p+p{margin-top:7px}
.intro{padding:24px 0 18px}
.note,footer,summary{font-size:13px;color:var(--muted)}
.panel{background:white;border:1px solid var(--line);border-radius:14px;padding:20px;min-width:0;margin-bottom:16px;scroll-margin:12px}
.hero,.grid,.controls,.cards{display:grid;gap:14px}
.hero{grid-template-columns:minmax(280px,.82fr) minmax(0,1.7fr)}
.hero>*{min-width:0}
.score{background:#103632;color:white;border-radius:11px;padding:18px 21px;display:flex;flex-direction:column;justify-content:center}
.score strong{font-size:clamp(46px,5vw,62px);line-height:1.1;letter-spacing:-.055em}
.score b{font-size:18px;margin:4px 0}
.score p{font-size:13px;color:#e3f5ee}
.plot{padding:4px 9px}
.bars{position:relative;padding-top:19px}
.bars:after{content:"";position:absolute;top:19px;bottom:-4px;left:50%;border-left:2px dashed #aa510c}
.mid{position:absolute;top:0;left:50%;transform:translateX(-50%);font-size:12px;color:var(--ochre);font-weight:740}
.track{margin:5px 0 11px;background:#eaf0ed;border-radius:5px;height:14px;overflow:hidden}
.fill{height:100%;background:#65847d;border-radius:5px}
.fill.new{background:#09916b}
.axis{display:flex;justify-content:space-between;gap:10px;align-items:baseline;font-size:14px;font-weight:600}
.axis b{font-size:16px}
.callout{background:var(--sand);color:#6e3508;padding:11px 14px;border-radius:9px;margin-top:14px;font-size:14px}
.grid{grid-template-columns:repeat(3,minmax(0,1fr));margin-top:16px}
.tile{padding:15px 16px;border-radius:10px;background:#eff6f1;min-width:0;font-size:14px}
.tile h3{margin:6px 0}
.tile .kicker{font-size:11px}
.controls{grid-template-columns:1.6fr 1fr;margin:13px 0 16px}
label{font-weight:650;font-size:14px;min-width:0}
select,input{display:block;margin-top:5px;font:inherit;font-weight:480;width:100%;min-height:43px;border:1px solid #95b5a9;border-radius:8px;background:white;padding:8px 10px;color:var(--ink);text-overflow:ellipsis}
:focus-visible{outline:3px solid #d17d15;outline-offset:3px}
.scroll{overflow:auto;margin:13px 0 10px}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{text-align:right;padding:9px 8px;border-bottom:1px solid var(--line)}
th:first-child,td:first-child{text-align:left}
thead{font-size:12px;background:#eef4f0;color:#38594e}
th[scope=row]{font-weight:550}
tr.em{background:var(--light)}
tr.em th,.tone{color:var(--green);font-weight:730}
summary{cursor:pointer;font-weight:680;color:var(--green);margin:14px 0 7px}
.cards{grid-template-columns:repeat(2,minmax(0,1fr));margin-top:14px}
.card{padding:15px 17px;border:1px solid var(--line);border-radius:10px;font-size:14px;overflow-wrap:anywhere}
.card .title{font-weight:620;color:var(--muted);margin:2px 0 10px}
.tag{display:inline-block;color:var(--green);font-weight:670;font-size:12px;background:var(--light);padding:4px 9px;border-radius:5px;margin-bottom:9px}
.held .tag{color:var(--ochre);background:var(--sand)}
.card .row{justify-content:flex-start;margin-top:12px;font-size:13px;gap:7px 14px}
footer{padding:2px 0 26px}
@media(max-width:890px){.hero{grid-template-columns:1fr 1.3fr}.panel{padding:16px}.grid{grid-template-columns:1fr;gap:8px}.tile{padding:12px}}
@media(max-width:650px){.cards,.controls,.hero{grid-template-columns:1fr;gap:10px}.intro{padding:18px 0 14px}.panel,.card{padding:13px}.score{padding:15px}.plot{padding:2px}.axis{font-size:13px}header .kicker{font-size:10px}nav{order:3;width:100%;justify-content:space-between;gap:4px}nav a{font-size:13px}.brand{font-size:17px}h2{font-size:21px}}
@media print{header,nav{display:none}.wrap{width:100%}.card,.hero,.grid{break-inside:avoid}.scroll{overflow:visible}table{min-width:0!important}th,td{font-size:10px;padding:4px}.score{border:1px solid var(--line)}.score,.score .kicker,.score p{color:var(--ink)}}
</style>
</head>
<body id="top">
<header><div class="wrap row">
<div class="brand"><svg width="28" height="28" viewBox="0 0 32 32" aria-hidden="true" fill="none"><circle cx="16" cy="16" r="14.4" stroke="#91d8bd" stroke-width="1.7"/><path d="M24 7 18 18 8 25 13 14z" fill="#a3f4cf"/><circle cx="16" cy="16" r="2" fill="#102f33"/></svg>Studio Scout</div>
<nav><a href="#results">Results</a><a href="#choices">Follow-up</a><a href="#terms">Terms</a><a href="#studios">Studio checks</a></nav>
<span class="kicker">Offline · Synthetic</span></div></header>
<main class="wrap">
<noscript>Enable local JavaScript to explore these offline results.</noscript>
<section class="intro">
<div class="kicker">Independent licensing study · Commercial experiments</div>
<h1>Can better terms bring the share of empty batches below 50%?</h1>
<p id="sample"></p>
<p class="note">An empty batch has zero accepted deliveries. A quote or a signature alone earns no credit. All outcomes and costs are simulated.</p>
<p id="repeatSummary" class="note"></p>
</section>
<section class="panel" id="results" aria-label="Threshold test">
<div class="controls">
<label>Seller and buyer response scenario<select id="world"></select></label>
<label>Simulation sample<select id="sampleChoice"></select></label>
</div>
<div class="hero">
<div class="score" role="status">
<div class="kicker">Adaptive plan · Empty at day 365</div>
<strong id="rate"></strong>
<b id="answer"></b>
<p id="count"></p>
</div>
<div class="plot">
<div class="bars">
<span class="mid">50% threshold</span>
<div id="bars"></div>
</div>
<p class="note" id="difference"></p>
</div>
</div>
<p class="callout" id="threshold"></p>
<p id="assumptions" class="note"></p>
</section>
<section class="panel" id="funnel">
<div class="kicker">Commercial funnel · Matched batches</div>
<h2>Where the decisions changed</h2>
<p id="progress"></p>
<p class="note" id="control"></p>
<div class="scroll" tabindex="0" role="region" aria-label="Scroll to compare every commercial strategy">
<table style="min-width:930px">
<thead><tr><th scope="col">Strategy</th><th scope="col">Agreed<br>scope</th><th scope="col">Qualified<br>quotes</th><th scope="col">Signed</th><th scope="col">Accepted<br>day 180</th><th scope="col">Accepted<br>day 365</th><th scope="col">Empty<br>batches</th><th scope="col">Hours per<br>acceptance</th><th scope="col">Units per<br>acceptance</th></tr></thead>
<tbody id="comparison"></tbody>
</table>
</div>
<p class="note" id="units"></p>
<p class="note" id="pairing"></p>
<p class="note">One case can cost at most 100 hypothetical budget units. Cost per accepted delivery includes work on unsuccessful cases and can exceed that cap. No price or budget has been authorized.</p>
<details><summary>Inspect spending, uncertainty and contact yield</summary>
<div class="scroll" tabindex="0" role="region" aria-label="Scroll to compare simulated cost and yield">
<table style="min-width:690px">
<thead><tr><th scope="col">Strategy</th><th scope="col">Total units</th><th scope="col">Units on cases<br>without acceptance</th><th scope="col">Accepted per<br>100 contacts</th><th scope="col">Empty share<br>95% interval</th></tr></thead>
<tbody id="economics"></tbody>
</table>
</div>
<p class="note">Intervals describe variation in simulated draws under the selected assumptions. The same studio profiles recur across batches. Actual seller preferences, buyer costs and conversion rates remain unknown.</p>
</details>
<details id="sensitivity"><summary>What if every eligible seller or buyer agreed at one stage?</summary>
<p id="limit"></p><p class="note">This upper bound preserves screening, authorization, rights, technical checks and final human review. It holds the original sample and response assumptions fixed across scenario selections.</p></details>
</section>
<section class="panel" id="choices">
<div class="kicker">Separate follow-up · Same 30 studios · New batches</div>
<h2>Can a choice of examples and fees close the gap?</h2>
<p>This test uses the moderate scenario, regardless of the selection above. A verified holder can nominate one of two equivalent examples from the same revision and optionally name a fee band. There is one proposal and all review steps still apply.</p>
<div class="controls">
<label>Assumed flexibility<select id="flex"></select></label>
<label>Independent sample<select id="wave"></select></label>
</div>
<p id="flexInfo" class="note"></p>
<div class="scroll" tabindex="0" role="region" aria-label="Compare optional scope and fee choices">
<table style="min-width:840px"><thead><tr><th scope="col">Approach</th><th scope="col">Agreed<br>scope</th><th scope="col">Quotes</th><th scope="col">Signed</th><th scope="col">Accepted</th><th scope="col">Empty</th><th scope="col">95% simulation<br>interval</th><th scope="col">Hours per<br>acceptance</th><th scope="col">Units per<br>acceptance</th></tr></thead>
<tbody id="flexRows"></tbody></table>
</div>
<p class="callout" id="flexResult" role="status"></p>
<p id="remaining"></p>
<p id="flexLimits" class="note"></p>
<h3 style="margin-top:18px">How far could buyer agreement alone go?</h3>
<p id="pooled" style="margin-top:7px"></p>
<p id="ceiling" class="note"></p>
<details><summary>What changes in this test?</summary>
<p id="exampleQ"></p><p id="feeQ"></p>
<p>Each verified call adds eight minutes to check the alternative. Quote preparation takes three additional days. A fee discussion adds five minutes after scope and verification. The seller can indicate 60, 80 or 100 hypothetical units. Skipping leaves the original pricing plan in place.</p>
<p>Compare rows within a scenario. The correlation links a voluntary fee indication to simulated seller willingness. Varying this assumption changes the paired draws for every row, including the control. No real studio disclosed terms.</p>
</details>
</section>
<section class="panel" id="single">
<div class="kicker">Single changes · Moderate scenario · Seeds 71–73</div>
<h2>Which individual changes help?</h2>
<p>Hold the other two decisions at the prior narrow proposal. The highlighted row is the control. This comparison stays fixed as you explore other scenarios.</p>
<label>Compare by<select id="axis"><option value="price">Pricing structure</option><option value="offer">Scope offer</option><option value="question">Discovery question</option></select></label>
<div class="scroll" tabindex="0" role="region" aria-label="Compare options one at a time">
<table style="min-width:780px"><thead><tr><th scope="col">Option</th><th scope="col">Agreed<br>scope</th><th scope="col">Quotes</th><th scope="col">Signed</th><th scope="col">Accepted</th><th scope="col">Empty</th><th scope="col">Units without<br>acceptance</th><th scope="col">Units per<br>acceptance</th></tr></thead>
<tbody id="singleRows"></tbody></table>
</div>
<p class="note">The prior study had no prices. The 80-unit fee gives the comparison a common reference. Each option includes unsuccessful work. All prices and costs are fictional.</p>
</section>
<section class="panel" id="terms">
<div class="kicker">Questions, offers and pricing · Offline rehearsal</div>
<h2>How the agents respond to a concern</h2>
<p id="training"></p>
<div class="controls">
<label>Fictional studio concern<select id="studio"></select></label>
<label>Fictional buyer need<select id="buyer"></select></label>
</div>
<div class="grid" id="play" aria-live="polite"></div>
<p class="note" style="margin-top:12px">These selectors reveal the frozen plan for an example conversation. The reported results average over all simulated conversations. No preference is attributed to an actual studio.</p>
<details><summary>Compare the fixed proposal and all tested choices</summary>
<div class="grid" id="fixed"></div>
<div class="scroll" tabindex="0" role="region" aria-label="Scroll to inspect every adaptive choice">
<table><thead><tr><th scope="col">Fictional concern</th><th scope="col">Selected question</th><th scope="col">Selected offer</th><th scope="col">Selected pricing</th></tr></thead><tbody id="rule"></tbody></table>
</div>
<div id="menu"></div>
</details>
</section>
<section class="panel" id="studios">
<div class="kicker">Saved public evidence · Review only</div>
<h2>What each title still needs</h2>
<p id="source"></p>
<p class="note">Confirm separate authority for code and original visuals, the signatory, permission to discuss the exact AI use and all exclusions. A public page gives no permission to make contact or obtain files.</p>
<div class="controls">
<label>Studio or game<input type="search" id="query" placeholder="Search by studio or title" autocomplete="off"></label>
<label>First verification step<select id="method"><option value="all">All studios</option><option value="hold">On hold</option></select></label>
</div>
<p class="note" id="matches" role="status"></p>
<div class="cards" id="cards"></div>
</section>
</main>
<footer class="wrap row"><span>Independent offline study. No outreach, spending, agreements or policy deployment.</span><a href="#top">Back to top ↑</a></footer>
<script type="application/json" id="data">__PAYLOAD__</script>
<script>
'use strict';
const $=id=>document.getElementById(id);
const [report,cards]=JSON.parse($('data').textContent);
const {eligible,holds,total,combinations,worlds,menu,policy,fixed}=report;
const fmt=(x,n=0)=>x==null?'—':x.toLocaleString('en-US',{minimumFractionDigits:n,maximumFractionDigits:n});
const pct=x=>x==null?'—':fmt(100*x,Math.abs(x-.5)<.0005&&x!==.5?3:1)+'%';
const share=(n,den)=>den?pct(n/den):'—';
const interval=r=>r.lower==null||r.upper==null?'—':pct(r.lower)+' to '+pct(r.upper);
const str=(id,text)=>$(id).textContent=text;
function el(parent,tag,text,cls){
 const e=document.createElement(tag);
 if(text!=null)e.textContent=text;
 if(cls)e.className=cls;
 parent.append(e);
 return e;
}
function choices(id,items,selected){
 const node=$(id);
 node.replaceChildren();
 for(const [key,label] of items)node.add(new Option(label,key));
 if(items.some(([key])=>key===selected))node.value=selected;
}
str('sample',fmt(total)+' studios per batch · '+fmt(eligible)+' eligible · '+fmt(holds)+' held · '+fmt(combinations)+' combinations tested');
const rep=report.replication.scenarios;
str('repeatSummary','In a separate replication, adding both example and fee choices left '+pct(rep[1].rows.both.empty_rate)+' empty under partial flexibility and '+pct(rep[2].rows.both.empty_rate)+' under high flexibility. See the follow-up below.');
choices('world',Object.entries(worlds).map(([id,w])=>[id,w.label]),'base');
function chooseSample(){
 const preferred=$('sampleChoice').value||'holdout';
 const panels=worlds[$('world').value].panels;
 choices('sampleChoice',Object.entries(panels).map(([id,p])=>[id,p.label+' · '+fmt(p.runs)+' batches']),preferred);
 refresh();
}
function refresh(){
 const w=worlds[$('world').value],panel=$('sampleChoice').value;
 const {rows,runs}=w.panels[panel],{control,adaptive}=rows;
 const passed=adaptive.empty*2<runs;
 str('rate',pct(adaptive.empty_rate));
 str('answer',passed?'Below 50% in this simulation':'The adaptive plan missed the target');
 str('count',fmt(adaptive.empty)+' of '+fmt(runs)+' batches had no accepted delivery.');
 $('bars').replaceChildren();
 for(const [title,record] of [['Control',control],['Fixed plan',rows.fixed],['Adaptive plan',adaptive]]){
  const axis=el($('bars'),'div',null,'axis');
  el(axis,'span',title);el(axis,'b',pct(record.empty_rate));
  const rail=el($('bars'),'div',null,'track');
  el(rail,'div',null,record===adaptive?'fill new':'fill').style.width=100*record.empty_rate+'%';
 }
 const delta=adaptive.empty_rate-control.empty_rate;
 str('difference',delta?'The adaptive plan moves the empty share '+(delta<0?'down':'up')+' by '+fmt(Math.abs(delta)*100,2)+' percentage points versus control.':'Both plans have the same empty share.');
 const met=Object.values(rows).filter(r=>r.empty*2<runs);
 const margin=adaptive.lower==null||adaptive.upper==null?'':(' The adaptive estimate has a 95% simulation interval of '+interval(adaptive)+'.'+(passed&&adaptive.upper>=.5?' That interval still reaches 50%.':''));
 str('threshold',(met.length?'Plans below 50% in this sample include '+met.map(r=>r.label).join(', ')+'.':'No tested row in this sample falls below 50%.')+margin);
 str('assumptions',w.detail+' '+(panel==='holdout'?'The holdout uses fresh draws on the same studios.':'The reference replay uses seed '+report.seed+'.'));
 str('progress','With the adaptive plan, '+fmt(adaptive.called)+' simulated conversations led to '+fmt(adaptive.scoped)+' scopes ('+share(adaptive.scoped,adaptive.called)+'). Of '+fmt(adaptive.quoted)+' qualified quotes, '+fmt(adaptive.signed)+' became signed agreements ('+share(adaptive.signed,adaptive.quoted)+').');
 if(menu.question.revision&&menu.offer.narrow&&menu.price.fixed)str('control','The control uses “'+menu.question.revision.label+'” with “'+menu.offer.narrow.label+'” and “'+menu.price.fixed.label+'”. All rows use the same contacts, permissions and human review gates.');
 $('comparison').replaceChildren();$('economics').replaceChildren();
 for(const [key,r] of Object.entries(rows)){
  const columns=[fmt(r.scoped),fmt(r.quoted),fmt(r.signed),fmt(r.accepted180),fmt(r.accepted),pct(r.empty_rate),fmt(r.operator_hours_per_acceptance,2),fmt(r.units_per_acceptance,2)];
  const cost=[fmt(r.units,1),fmt(r.failed_units,1),fmt(r.per100_contacted,2),interval(r)];
  for(const [table,cells] of [['comparison',columns],['economics',cost]]){
   const tr=el($(table),'tr',null,key==='adaptive'?'em':'');
   el(tr,'th',r.label).scope='row';
   cells.forEach((value,i)=>el(tr,'td',value,table==='comparison'&&i===5?'tone':''));
  }
 }
 str('units','Counts span '+fmt(runs)+' batches. Empty share, hours and cost per acceptance use day 365. A dash means the ratio is undefined.');
 str('pairing','In paired comparisons with the control, the adaptive plan changed '+fmt(adaptive.improved)+' empty batches to productive batches and '+fmt(adaptive.worsened)+' productive batches to empty batches.');
}
$('world').onchange=chooseSample;
$('sampleChoice').onchange=refresh;
chooseSample();
if(report.sensitivity){
 const s=report.sensitivity;
 str('limit','On the original '+fmt(report.runs)+' reference batches at seed '+report.seed+', the empty share would be '+share(s.scope,report.runs)+' with every eligible scope agreed, '+share(s.quote,report.runs)+' with every eligible quote secured, and '+share(s.buyer,report.runs)+' with every eligible buyer agreement secured. Guaranteeing all three commercial transitions together leaves '+share(s.all,report.runs)+' empty.');
}else{$('sensitivity').hidden=true}
const contexts={isolation:'Extraction effort',security:'Confidentiality',authority:'Rights and authority',timing:'Release pressure',proof:'Proof of a useful result',adoption:'Use in an existing workflow',budget:'Preparation cost'};
const topics={question:'Discovery question',offer:'Scope and agreement',price:'Pricing structure'};
choices('studio',Object.keys(policy.question).map(k=>[k,contexts[k]||k]),'isolation');
choices('buyer',Object.keys(policy.price).map(k=>[k,contexts[k]||k]),'budget');
str('training','The agents tested '+fmt(combinations)+' combinations in '+fmt(report.discovery_runs)+' discovery batches, checked the candidates on '+fmt(report.confirmation_runs)+' confirmation batches and then froze the choices. The simulator assumes a benefit for matching the underlying concern. These matches are hypotheses.'+(report.training.confirmation.kept?'':' The leading fixed plan failed confirmation, so the fixed strategy reverted to the prior proposal.'));
function compareOptions(){
 const axis=$('axis').value,base={price:'fixed',question:'revision',offer:'narrow'};
 $('singleRows').replaceChildren();
 for(const r of report.individual.filter(row=>row.axis===axis)){
  const tr=el($('singleRows'),'tr',null,r.option===base[axis]?'em':'');
  el(tr,'th',menu[axis][r.option].label).scope='row';
  for(const cell of [fmt(r.scoped),fmt(r.quoted),fmt(r.signed),fmt(r.accepted),pct(r.empty_rate),fmt(r.failed_units),fmt(r.units_per_acceptance,2)])el(tr,'td',cell);
 }
}
$('axis').onchange=compareOptions;compareOptions();
choices('flex',report.followup.scenarios.map((x,i)=>[String(i),x.label]),'1');
choices('wave',[['followup','Follow-up · 81–83'],['replication','Replication · 91–93']],'followup');
str('exampleQ','Scope question — “'+report.followup.question+'”');
str('feeQ','Fee question — “'+report.followup.fee+'”');
function compareChoices(){
 const wave=report[$('wave').value],s=wave.scenarios[$('flex').value],r=s.rows.both;
 const names={control:'Prior narrow offer',adaptive:'Adaptive plan',examples:'Add example choice',fees:'Add fee indication',both:'Add both choices'};
 str('flexInfo',fmt(wave.runs)+' batches. A second example exists in '+pct(s.available)+' of cases and shares the first blocker '+pct(s.shared)+' of the time. Fee disclosure is '+pct(s.disclosure)+' with a latent correlation of '+fmt(s.correlation,2)+'.');
 $('flexRows').replaceChildren();
 for(const [key,name] of Object.entries(names)){
  const item=s.rows[key],tr=el($('flexRows'),'tr',null,key==='both'?'em':'');
  el(tr,'th',name).scope='row';
  for(const cell of [fmt(item.scoped),fmt(item.quoted),fmt(item.signed),fmt(item.accepted),pct(item.empty_rate),interval(item),fmt(item.operator_hours_per_acceptance,2),fmt(item.units_per_acceptance,2)])el(tr,'td',cell);
 }
 str('flexResult','With both choices, '+fmt(r.empty)+' batches were empty by day 365. '+(r.supported_below_half?'The interval sits below 50% in this scenario.':r.empty_rate<.5?'The point estimate falls below 50%, but the interval reaches it.':'This scenario missed the target.')+' Compared with the adaptive plan, '+fmt(r.improved)+' batches gained their first acceptance and '+fmt(r.worsened)+' lost their last.');
 str('flexLimits','The two choices yielded '+fmt(r.indicated)+' hypothetical fee indications. Term and final approvals remain manual. The follow-up changes only scope and pricing assumptions and uses separate controls from the main experiment.');
 const last=r.empty_farthest,without=r.empty-(last.quoted||0)-(last.signed||0)-(last.delivered||0);
 str('remaining','Among the empty batches, '+fmt(without)+' never reached a qualified quote, '+fmt(last.quoted||0)+' reached a quote without a signature, and '+fmt((last.signed||0)+(last.delivered||0))+' reached signature without acceptance.');
 const p=report.pooled_limits[$('flex').value];
 str('pooled','Pooling both waves with both choices, '+fmt(p.empty)+' of '+fmt(p.runs)+' batches were empty ('+pct(p.rate)+', 95% simulation interval '+pct(p.interval[0])+' to '+pct(p.interval[1])+'). '+(p.additional_batches_required?'Another '+fmt(p.additional_batches_required)+' batches would need an accepted delivery to get below 50%.':'This pooled simulation falls below 50%.'));
 str('ceiling','Only '+fmt(p.recoverable)+' empty batches had a buyer decline that could have passed every remaining check. '+(p.buyer_break_even==null?'Even resolving all such declines would miss the target.':p.buyer_break_even>0?'If each voluntary buyer decline were independently reversible, break-even would require resolving about '+pct(p.buyer_break_even)+' of them.':'')+' This is a diagnostic bound. No buyer review or approval was changed.');
}
$('flex').onchange=compareChoices;$('wave').onchange=compareChoices;compareChoices();
function showPlan(id,items){
 $(id).replaceChildren();
 for(const [kind,label] of Object.entries(topics)){
  const tile=el($(id),'article',null,'tile');
  const choice=menu[kind][items[kind]];
  el(tile,'div',(id==='fixed'?'Fixed · ':'')+label,'kicker');el(tile,'h3',choice.label);el(tile,'p',choice.text);
 }
}
function showExample(){
 const concern=$('studio').value,need=$('buyer').value;
 showPlan('play',{question:policy.question[concern],offer:policy.offer[concern],price:policy.price[need]});
}
$('studio').onchange=showExample;$('buyer').onchange=showExample;
showExample();showPlan('fixed',fixed);
for(const role of ['Studio','Buyer']){
 const fields=role==='Studio'?['question','offer']:['price'];
 for(const key of Object.keys(policy[fields[0]])){
  const row=el($('rule'),'tr');
  el(row,'th',role+' · '+(contexts[key]||key)).scope='row';
  for(const kind of Object.keys(topics))el(row,'td',fields.includes(kind)?menu[kind][policy[kind][key]].label:'—');
 }
}
for(const [kind,label] of Object.entries(topics)){
 const details=el($('menu'),'details');
 el(details,'summary',label+' · '+Object.keys(menu[kind]).length+' choices');
 for(const item of Object.values(menu[kind])){
  const p=el(details,'p');el(p,'b',item.label+' ');el(p,'span',item.text);
 }
}
const methods={direct:'Studio and title',desk:'Licensing desk',publisher:'Publisher mandate',partner:'Approved introduction',inbound:'Voluntary nomination',archive:'Rights reversion'};
str('source','Saved research as of '+cards[0].as_of+'. Each title has a proposed verification task. The experiment uses anonymous profiles and invented responses.');
for(const [key,label] of Object.entries(methods)){
 const count=cards.filter(c=>c.method===key&&!c.hold).length;
 if(count)$('method').add(new Option(label+' ('+count+')',key));
}
function showCards(){
 const method=$('method').value,query=$('query').value.trim().toLowerCase();
 const selected=cards.filter(c=>(method==='all'||method===(c.hold?'hold':c.method))&&(c.studio+' '+c.title).toLowerCase().includes(query));
 str('matches',selected.length+' of '+cards.length+' records. Source links open external pages only when selected.');
 $('cards').replaceChildren();
 for(const c of selected){
  const card=el($('cards'),'article',null,c.hold?'card held':'card');
  el(card,'span',c.hold?'On hold':methods[c.method],'tag');
  el(card,'h3',c.studio);el(card,'p',c.title,'title');
  el(card,'p',c.why);
  if(c.hold)el(card,'p',c.hold);
  el(card,'p',c.next_step);
  const links=el(card,'div',null,'row');
  c.urls.forEach((raw,i)=>{
   let url;try{url=new URL(raw)}catch{return}
   if(url.protocol!=='https:'||url.username||url.password||!url.hostname)return;
   const a=el(links,'a',(i+1)+' · '+url.hostname.replace(/^www\./,''));
   a.href=url.href;a.target='_blank';a.rel='noopener noreferrer';a.referrerPolicy='no-referrer';
  });
 }
}
$('query').oninput=showCards;$('method').onchange=showCards;showCards();
</script>
</body></html>
"""

"""A portable local dashboard for the rights-holder study. No remote dependencies."""
import json


def render(report, cards):
    """Keep data inert in HTML, with all reader-visible strings assigned as text."""
    payload = json.dumps([report, cards], allow_nan=False, ensure_ascii=True, separators=(",", ":"))
    for char, code in (("<", r"\u003c"), (">", r"\u003e"), ("&", r"\u0026")):
        payload = payload.replace(char, code)
    return PAGE.replace("__STUDY__", payload)


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Studio Scout · Rights-holder access</title>
<style>
*{box-sizing:border-box}
:root{--ink:#123532;--muted:#536c63;--green:#006548;--light:#e0f4e9;--line:#d3e2da;--brown:#834011;--sand:#fff0d8}
body{margin:0;background:#f3f6f3;color:var(--ink);font:15px/1.48 system-ui,sans-serif;font-variant-numeric:tabular-nums}
.wrap{width:min(1160px,94%);margin:auto}
.row,.brand,nav{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.row{justify-content:space-between}
.brand{font-weight:750;font-size:19px;letter-spacing:-.03em;gap:8px}
header{background:#113236;color:white;padding:14px 0}
nav a{color:white;text-decoration:none;font-size:14px;font-weight:590}
.kicker{letter-spacing:.11em;font-size:12px;font-weight:730;text-transform:uppercase;color:var(--green)}
header .kicker{color:#ace9cd}
a{color:var(--green);text-underline-offset:3px}
a:hover{text-decoration:underline}
h1,h2,h3,p{margin:0}
h1,h2,h3{line-height:1.17;letter-spacing:-.035em;text-wrap:balance}
h1{font-size:clamp(30px,4vw,46px);margin:7px 0 9px}
h2{font-size:23px;margin:5px 0 11px}
h3{font-size:18px}
p+p{margin-top:7px}
.intro{padding:27px 0 19px}
.note,footer,summary{font-size:13px;color:var(--muted)}
.grid,.split,.controls,.cards{display:grid;gap:14px}
.split{grid-template-columns:1fr 1fr}
.grid{grid-template-columns:repeat(4,1fr);margin-bottom:14px}
.panel,.card{background:white;border:1px solid var(--line);border-radius:14px;padding:20px;min-width:0;scroll-margin:12px}
.panel{margin-bottom:16px}
.stat{padding:15px 18px;border-radius:12px;background:var(--light);min-width:0;font-size:13px}
.stat:first-child{background:var(--ink);color:white}
.stat strong{display:block;font-size:clamp(25px,2.7vw,35px);letter-spacing:-.045em;line-height:1.35}
.bar{display:grid;grid-template-columns:116px 1fr 45px 57px;gap:8px;align-items:center;font-size:14px;margin:11px 0}
.bar b,.bar small{text-align:right}
.bar small{color:var(--muted);font-size:13px}
.track{background:#ecf1ed;border-radius:5px;height:12px;overflow:hidden}
.fill{height:100%;background:#198467;border-radius:5px}
.callout{background:var(--sand);color:#743807;padding:11px 13px;border-radius:9px;margin-top:14px;font-size:14px}
summary{cursor:pointer;font-weight:670;color:var(--green);margin-top:13px}
.controls{grid-template-columns:1fr minmax(150px,.45fr);margin:15px 0 12px}
label{font-weight:640;font-size:14px;min-width:0}
select,input{display:block;margin-top:5px;font:inherit;font-weight:480;width:100%;min-height:43px;border:1px solid #95b5a9;border-radius:8px;background:white;padding:8px 10px;color:var(--ink);text-overflow:ellipsis}
:focus-visible{outline:3px solid #d17d15;outline-offset:3px}
.scroll{overflow:auto;margin:13px 0 10px}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{text-align:right;padding:9px 8px;border-bottom:1px solid var(--line)}
th:first-child,td:first-child{text-align:left}
thead{font-size:12px;background:#eef4f0;color:#38594e}
th[scope=row]{font-weight:540}
#comparison table{min-width:865px}
#comparison th:first-child{width:29%}
tr.control{background:#e2f3eb}
tr.control th{font-weight:730}
td.em{font-weight:730;color:var(--green)}
#shift{background:#eef5f0;padding:12px 14px;border-radius:8px;margin:12px 0;font-size:14px}
.cards{grid-template-columns:repeat(2,minmax(0,1fr));margin-top:14px}
.card{padding:15px 17px;border-radius:10px;font-size:14px;overflow-wrap:anywhere}
.card .title{font-weight:630;color:var(--muted);margin:2px 0 10px}
.card .tag{display:inline-block;color:var(--green);font-weight:660;font-size:12px;background:var(--light);padding:4px 9px;border-radius:5px;margin-bottom:9px}
.card.held .tag{color:var(--brown);background:var(--sand)}
.card .row{justify-content:flex-start;margin-top:12px;font-size:13px;gap:7px 14px}
footer{padding:2px 0 26px}
@media(max-width:920px){.split{grid-template-columns:1fr;gap:0}.grid{grid-template-columns:1fr 1fr}.panel{padding:16px}.controls{grid-template-columns:1.5fr 1fr}}
@media(max-width:660px){.cards,.controls{grid-template-columns:1fr;gap:9px}.intro{padding:19px 0 13px}.grid{gap:8px}.stat{padding:11px 12px;font-size:12px}.panel{padding:13px}.card{padding:13px}.bar{grid-template-columns:97px 1fr 30px 47px;gap:6px;font-size:12px}.bar small{font-size:12px}header .kicker{font-size:10px}nav{order:3;width:100%;justify-content:space-between;gap:4px}nav a{font-size:13px}.brand{font-size:17px}h2{font-size:21px}}
@media print{header,nav{display:none}.wrap{width:100%}.panel,.card{break-inside:avoid}.scroll{overflow:visible}#comparison table{min-width:0}th,td{font-size:10px;padding:4px}}
</style>
</head>
<body id="top">
<header><div class="wrap row">
<div class="brand"><svg width="28" height="28" viewBox="0 0 32 32" aria-hidden="true" fill="none"><circle cx="16" cy="16" r="14.4" stroke="#91d8bd" stroke-width="1.7"/><path d="M24 7 18 18 8 25 13 14z" fill="#a3f4cf"/><circle cx="16" cy="16" r="2" fill="#102f33"/></svg>Studio Scout</div>
<nav><a href="#diagnosis">Lost deals</a><a href="#trials">Experiments</a><a href="#checks">Studio checklist</a></nav>
<span class="kicker">Offline · Synthetic</span></div></header>
<main class="wrap">
<noscript>Enable local JavaScript to inspect the offline study.</noscript>
<section class="intro" id="diagnosis">
<div class="kicker">Game licensing study · Independent prototype</div>
<h1>Why do so many batches end without an accepted delivery?</h1>
<p id="sample"></p>
<p class="note">All commercial outcomes are simulated. No studio was contacted. Public sources establish no authority or permission.</p>
</section>
<div id="totals" class="grid"></div>
<div class="split">
<section class="panel">
<div class="kicker">Original workflow · Day 365</div>
<h2>How far did the empty batches get?</h2>
<p id="base" class="note"></p>
<div id="bars"></div>
<p id="rights" class="callout"></p>
</section>
<section class="panel">
<div class="kicker">All simulated studios · Day 365</div>
<h2>Where individual deals stalled</h2>
<p id="attrition"></p>
<p id="endgame"></p>
<p id="ceiling" class="callout"></p>
<details><summary>Inspect every stopping reason</summary>
<table><thead><tr><th>Reason</th><th>All batches</th><th>Empty only</th></tr></thead><tbody id="reasons"></tbody></table>
<p class="note">Each simulated studio has one final disposition. Multiple studios in a batch can reach the same outcome.</p></details>
</section>
</div>
<section class="panel" id="trials">
<div class="kicker">Paired experiments · Same studio profiles</div>
<h2>What if the team checked authority earlier?</h2>
<p>Compare the original workflow with a control that documents the signatory and authority for each asset category on the call. Missing evidence stops a qualified quote. The experiments retain all later commercial, rights, technical and human checks.</p>
<div class="controls">
<label>Scenario<select id="world"></select></label>
<label>Observation cutoff<select id="day"><option value="180">Day 180</option><option value="365" selected>Day 365</option></select></label>
</div>
<p id="assumptions" class="note"></p>
<p id="shift" aria-live="polite"></p>
<div class="scroll" id="comparison" tabindex="0" role="region" aria-label="Scroll to compare the strategies">
<table><thead><tr><th scope="col">Strategy</th><th scope="col">Studios<br>in scope</th><th scope="col">Access<br>verified</th><th scope="col">Quoted</th><th scope="col">Signed</th><th scope="col">Accepted</th><th scope="col">Change vs<br>control</th><th scope="col">Zero<br>accepted</th><th scope="col">Annual hours<br>per acceptance</th></tr></thead><tbody id="options"></tbody></table>
</div>
<p class="note" id="units"></p>
<p class="note">The first five research methods cover different subsets. Other studios in those trials follow the control. Comparing totals across unequal subsets cannot identify the best method. “Gaps” limits extra research to studios without a permitted route. An em dash means unmeasured or undefined.</p>
<details><summary>Review time assumptions and paired results</summary>
<p id="cost"></p><p id="paired"></p>
<p class="note">The same random draws are reused for each strategy. Intervals describe simulation noise only. Demand, pricing, holder access and operator time remain unmeasured.</p></details>
</section>
<section id="checks" class="panel">
<div class="kicker">Saved public evidence · Manual review only</div>
<h2>What to verify for each title</h2>
<p id="asof"></p>
<p class="note">Each suggested method is a research hypothesis. Verify the current legal entity, signatory, title, source code, original art and exact AI use separately. Any intermediary requires a current mandate and both parties’ consent. No files are requested.</p>
<div class="controls">
<label>Studio or game<input type="search" placeholder="Search studio or title" id="query" autocomplete="off"></label>
<label>First check<select id="method"><option value="all">All studios</option><option value="hold">On hold</option></select></label>
</div>
<p id="matches" class="note" aria-live="polite"></p>
<div id="cards" class="cards"></div>
</section>
</main>
<footer class="wrap row"><span>Independent offline research. No sending, purchases, automatic clearance or policy updates.</span><a href="#top">Back to top ↑</a></footer>
<script type="application/json" id="study">__STUDY__</script>
<script>
'use strict';
const $=id=>document.getElementById(id);
const [report,cards]=JSON.parse($('study').textContent);
const {diagnosis:d,labels,methods,worlds,runs,total,eligible,holds,assumptions:a}=report;
const fmt=(x,n=0)=>x==null?'—':x.toLocaleString('en-US',{minimumFractionDigits:n,maximumFractionDigits:n});
const pct=x=>x==null?'—':fmt(100*x,1)+'%';
const share=(n,den)=>den?pct(n/den):'—';
const signed=x=>x==null?'—':(x>0?'+':'')+fmt(x);
const str=(id,t)=>$(id).textContent=t;
function el(parent,tag,t,cls){
 const e=document.createElement(tag);
 if(t!=null)e.textContent=t;
 if(cls)e.className=cls;
 parent.append(e);
 return e;
}
const totalStages=d.stage_totals,empty=d.histogram['0']||0,loss=d.reasons,ceiling=report.ceiling['365'];
const n=k=>totalStages[k]||0;
str('sample',fmt(runs)+' matched batches of '+total+' studios · '+eligible+' eligible for research · '+holds+' held · Seed '+report.seed);
for(const [caption,value,detail] of [
 ['Batches with zero accepted',share(empty,runs),fmt(empty)+' of '+fmt(runs)+' batches'],
 ['Accepted per batch',fmt(n('accepted')/runs,3),fmt(n('accepted'))+' accepted deliveries'],
 ['Signed agreements',fmt(n('signed')),fmt(n('delivered'))+' packages delivered'],
 ['Accepted per 100 contacts',n('contacted')?fmt(n('accepted')*100/n('contacted'),2):'—',fmt(n('contacted'))+' simulated contacts']
]){
 const tile=el($('totals'),'div',null,'stat');
 el(tile,'b',caption);el(tile,'strong',value);el(tile,'span',detail);
}
str('base','Only the furthest milestone counts for each of the '+fmt(empty)+' batches with zero acceptances. The model predicts '+pct(d.probability_zero)+' under independent draws.');
const stages={unreached:'No contact',contacted:'Contact',called:'Conversation',scoped:'Scope agreed',quoted:'Qualified quote',signed:'Signature',delivered:'Delivery'};
for(const [key,name] of Object.entries(stages)){
 const count=d.zero_farthest[key]||0;
 if(!count&&key==='unreached')continue;
 const row=el($('bars'),'div',null,'bar');
 el(row,'span',name);
 const track=el(row,'div',null,'track');
 el(track,'div',null,'fill').style.width=(empty?100*count/empty:0)+'%';
 el(row,'b',fmt(count));el(row,'small',share(count,empty));
}
str('rights',fmt(d.zero_with_rights_hold)+' of '+fmt(empty)+' empty batches included a rights or recipient hold. A hold can coexist with other failed deals. Finding a contact alone cannot resolve every loss.');
str('attrition','Of '+fmt(n('contacted'))+' contacts, '+fmt(loss.no_response||0)+' received no response. Of '+fmt(n('called'))+' conversations, '+fmt(loss.fit_unverified||0)+' failed the fit check and '+fmt(loss.no_scope||0)+' stalled on scope.');
str('endgame',fmt(n('quoted'))+' qualified quotes led to '+fmt(n('signed'))+' signatures. After delivery, '+fmt(loss.failed_reproduction||0)+' packages failed reproduction and '+fmt(loss.manual_final_hold||0)+' stopped at final review.');
str('ceiling','If every remaining route gap had a permitted introduction, '+pct(ceiling.zero_rate)+' of batches would still finish empty. That adds '+fmt(ceiling.counts.new_contacts)+' contacts with unchanged downstream assumptions. This is a sensitivity test only.');
const reasons={manual_hold:'Initial review hold',no_route:'No permitted route',no_response:'No response',fit_unverified:'Fit unverified',no_scope:'No agreed scope',no_qualified_quote:'No qualified quote',manual_terms_hold:'Terms review hold',commercial_decline:'Commercial decline',rights_or_recipient_hold:'Rights or recipient hold',delivery_failed:'Delivery failed',failed_reproduction:'Reproduction failed',manual_final_hold:'Final review hold',accepted:'Accepted'};
for(const [key,name] of Object.entries(reasons)){
 const row=el($('reasons'),'tr');
 el(row,'th',name).scope='row';el(row,'td',fmt(loss[key]||0));el(row,'td',fmt(d.zero_reasons[key]||0));
}
for(const [id,w] of Object.entries(worlds))$('world').add(new Option(w.assumptions.label,id));
str('cost','Additional assumed effort is '+a.check_minutes+' minutes per researched studio, '+a.authority_review_minutes+' minutes per call for authority documentation and '+a.terms_minutes+' minutes per call for narrower terms.');
function refresh(){
 const {assumptions:w,options}=worlds[$('world').value],day=$('day').value;
 const current=options.combined[day],control=options.tracked[day],delta=current.vs_tracked;
 const pts=x=>signed(Math.round(x*100));
 str('assumptions','Assumptions for a researched case include '+pct(w.availability)+' candidate availability, '+pct(a.permission)+' permission conditional on availability and a '+pct(w.response)+' conversation rate when found, versus '+pct(a.reference_response)+' otherwise. Authority evidence is available on '+pct(w.receipt)+' of remaining calls. Research adds '+w.extra_days+' days. Narrower terms change scope, quote and buyer approval rates by '+[w.scope_delta,w.quote_delta,w.buyer_delta].map(pts).join(', ')+' percentage points respectively.');
 str('shift','By day '+day+', holder research plus narrower terms produces '+fmt(current.counts.accepted)+' accepted deliveries versus '+fmt(control.counts.accepted)+' with documentation on the call alone. '+fmt(current.counts.open)+' cases are still open. Across the same batches, '+fmt(delta.rescued)+' move from zero to at least one acceptance and '+fmt(delta.lost)+' move in the other direction.');
 str('units','Counts span '+fmt(runs)+' batches through day '+day+'. Verified access means documented authority to discuss the scope. Changes count additional accepted deliveries versus the documentation control. Zero accepted is a share of batches. Labor always uses the complete 365-day window.');
 const ci=delta.paired_mc95;
 str('paired','The combined strategy changes acceptances per batch by '+fmt(delta.accepted_delta/runs,3)+(ci?' with an approximate paired 95% interval of '+fmt(ci[0],3)+' to '+fmt(ci[1],3)+'.':'. The interval is omitted for fewer than 30 runs.'));
 $('options').replaceChildren();
 for(const [key,option] of Object.entries(options)){
  const result=option[day],c=result.counts;
  const tr=el($('options'),'tr',null,key==='tracked'?'control':'');
  el(tr,'th',labels[key]).scope='row';
  const difference=key==='tracked'?0:c.accepted-control.counts.accepted;
  const subset=['gaps','gap_terms'].includes(key)?'Gaps':methods[key]??eligible;
  [subset,fmt(result.verified),fmt(c.quoted),fmt(c.signed),fmt(c.accepted),signed(difference),pct(result.zero_rate),fmt(option['365'].hours_per_accepted,2)].forEach((x,i)=>el(tr,'td',x,i===4?'em':''));
 }
}
$('world').onchange=refresh;$('day').onchange=refresh;refresh();
for(const [id,count] of Object.entries(methods))$('method').add(new Option(labels[id]+' ('+count+')',id));
str('asof','Saved sources as of '+report.profiles_as_of+'. No access or permission has been verified for any of these '+total+' studios.');
function showCards(){
 const term=$('query').value.trim().toLowerCase(),method=$('method').value;
 const shown=cards.filter(c=>(method==='all'||method===(c.hold?'hold':c.method))&&(c.studio+' '+c.title).toLowerCase().includes(term));
 str('matches',shown.length+' of '+cards.length+' records. Source links open external pages only when selected.');
 $('cards').replaceChildren();
 for(const c of shown){
  const article=el($('cards'),'article',null,'card'+(c.hold?' held':''));
  el(article,'span',c.hold?'On hold':labels[c.method],'tag');
  el(article,'h3',c.studio);el(article,'p',c.title,'title');
  el(article,'p',c.why);
  if(c.hold)el(article,'p',c.hold);
  el(article,'p',c.next_step);
  const links=el(article,'div',null,'row');
  c.urls.forEach((raw,i)=>{
   let url;
   try{url=new URL(raw)}catch{return}
   if(url.protocol!=='https:'||url.username||url.password||!url.hostname)return;
   const link=el(links,'a',(i+1)+' · '+url.hostname.replace(/^www\./,''));
   link.href=url.href;link.target='_blank';link.rel='noopener noreferrer';link.referrerPolicy='no-referrer';
  });
 }
}
$('method').onchange=showCards;$('query').oninput=showCards;showCards();
</script>
</body></html>
"""

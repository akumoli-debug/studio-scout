// Read-only rendering and local exclusion scenarios. No requests or persistent changes.
(function partnerMap() {
  "use strict";
  const { studios, partners, summary } = window.SCOUT_CONNECTIONS;
  const root = $("#network"), menu = $("#partners-list"), sheet = $("#network-sheet");
  const declined = new Set(), existing = new Set();
  const names = {qa:"QA", port:"Porting", publisher:"Publisher", tools:"Tools", adviser:"Adviser", fund:"Fund", freelancer:"Freelancer"};
  const h = value => String(value).replace(/[&<>"']/g, c =>
    ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);
  const source = url => `<a href="${h(url)}" target="_blank" rel="noopener noreferrer">${h(new URL(url).hostname.replace(/^www\./,""))} ↗</a>`;
  const studioByName = name => studios.find(s => s.studio === name);
  let selection = partners[0], tab = "partner";
  const studioKey = s => studios.indexOf(s);
  const partnerKey = p => partners.indexOf(p);
  const available = s => !s.hold && !existing.has(s.studio);
  const usable = s => available(s) ? s.routes.filter(c => !declined.has(c.partner)) : [];
  const active = p => !declined.has(p.partner);
  const label = p => p.roles.map(k => names[k]).join(" + ");

  // Repeat the offline marginal coverage calculation after every simulated exclusion.
  function rank() {
    const pool = partners.map(p => ({p, titles:active(p) ? p.studios.filter(n => available(studioByName(n))) : []}));
    const seen = new Set(), ordered = [];
    while (pool.length) {
      for (const row of pool) row.adds = row.titles.filter(s => !seen.has(s));
      pool.sort((a,b) => b.adds.length-a.adds.length || b.titles.length-a.titles.length ||
        a.p.partner.localeCompare(b.p.partner));
      const row = pool.shift();
      row.adds.forEach(n => seen.add(n));
      ordered.push(row);
    }
    return ordered;
  }

  function renderMenu(ranked) {
    const count = studios.filter(s => usable(s).length).length;
    const dirty = declined.size + existing.size;
    menu.innerHTML = `<div class="network-top"><div class="count-line">
      <h2>Referral research</h2><button data-method>How it works</button></div>
      <p><strong>${count} of ${studios.length}</strong> studios with a partner to check</p></div>
      <div class="mobile-pick"><button data-tab="partner" aria-pressed="${tab==="partner"}">Partners</button>
      <button data-tab="studio" aria-pressed="${tab==="studio"}">Studios</button></div>
      <div class="menu-picks ${tab==="partner"?"picked":""}">
      <div class="net-legend"><span>Partners</span><span>New studios</span></div>
      ${ranked.map(({p,adds,titles}) => `<button class="net-item" data-partner="${partnerKey(p)}" aria-pressed="${p===selection}">
       <span>${h(p.partner)}<small>${label(p)} · ${p.studios.length} ${p.studios.length===1?"credit":"credits"}</small></span>
       <b>${!active(p)?"Declined":!titles.length?"In pipeline":adds.length?"+"+adds.length+'<span class="phone-new"> new</span>':"Backup"}</b>
      </button>`).join("")}</div>
      <div class="menu-picks ${tab==="studio"?"picked":""}">
      <div class="net-legend"><span>Five new studios</span><span>Routes</span></div>
      ${studios.map(s => {
        const n=usable(s).length;
        const status=s.hold?"Hold":!available(s)?"In pipeline":n?`${n} ${n===1?"partner":"partners"}`:"Direct only";
        return `<button class="net-item studio-item" data-studio="${studioKey(s)}" aria-pressed="${s===selection}">
        <span>${h(s.studio)}</span><b>${status}</b></button>`;
      }).join("")}</div>
      <button id="network-reset" ${dirty?"":"disabled"}>${icon("restart")} Reset scenario${dirty?` (${dirty})`:""}</button>`;
  }

  function top(kind, title, badge) {
    return `<div class="net-title"><div class="label">${h(kind)} · ${declined.size + existing.size?"Simulated scenario":"Public research"}</div>
      <h1>${h(title)}</h1><span class="unverified">${h(badge)}</span></div>`;
  }

  function partnerView(p, ranked) {
    const item = ranked.find(r => r.p === p);
    const sample = studioByName(p.studios[0]).routes.find(c => c.partner === p.partner);
    const fallback = p.studios.map(studioByName).filter(available)
      .filter(s => s.routes.every(r => r.partner === p.partner || declined.has(r.partner)));
    const remaining = studios.filter(s => usable(s).some(r => r.partner !== p.partner)).length;
    const rationale = !active(p) ? "Excluded from this scenario. Try another partner or review the remaining direct options." :
      !item.titles.length ? "All studios here are already in the pipeline. Skip this review." :
      !item.adds.length ? "An earlier partner covers every studio here. Keep this route in reserve." :
      `Check ${item.adds.length===1?"one additional studio":item.adds.length+" studios"} for a paid AI evaluation of game code and production records.`;
    const impact = fallback.length ? `${fallback.map(s=>s.studio).join(", ")} would need a direct approach.` :
      `Other partners still cover ${remaining} ${remaining===1?"studio":"studios"}.`;
    return top(label(p),p.partner,"Introduction unverified") +
      `<p class="net-summary">${h(rationale)}</p><div class="section-pair"><h2>Credited projects</h2>
       <button data-map-help>How we count ${icon("info")}</button></div>
       <div class="branches">${p.links.map(e => {
        const s = studioByName(e.studio);
        const status = !available(s)?"In pipeline":!active(p)?(usable(s).length?"Backup":"Direct only"):item.adds.includes(s.studio)?"New":"Overlap";
        return `<div class="branch"><div class="branch-title">
          <button data-studio="${studioKey(s)}">${h(s.studio)} ${icon("chevron")}</button>
          <span class="${status==="New"?"new":""}">${status}</span></div>
          <p>${h(e.signal)} ${source(e.source)}</p>
          ${!active(p)&&available(s)?`<p class="next-partner">${usable(s).length?"Other credits to check · "+h(usable(s).map(c=>c.partner).join(", ")):"No partner left. Check the studio’s business intake."}</p>`:""}</div>`;
      }).join("")}</div>
      ${active(p) && item.titles.length?`<div class="sample partner-ask">
        <div class="label">Who to ask · ${h(sample.role)}</div>
        <p>${h(sample.action)}</p><p>Check for ${h(sample.trigger)}. Each studio decides separately.</p>
        <p class="stop">${h(sample.stop)}</p>
        <button data-brief>Review the opt-in brief ${icon("chevron")}</button></div>`:""}
      <div class="net-actions"><div><strong>${active(p)?"If they decline":"Partner declined"}</strong>
      <p>${h(active(p)?impact:fallback.length?fallback.map(s=>s.studio).join(", ")+" now requires a direct check.":`${remaining} of ${studios.length} studios still have a partner to check.`)}</p></div>
      <button data-decline>${active(p)?"Simulate decline":"Restore partner"}</button></div>`;
  }

  function evidence(s) {
    const facts = (s.facts || []).map(f=>`<p><strong>${h(f.kind)}</strong> · ${h(f.detail)} ${source(f.url)}</p>`).join("");
    showDetails(s.studio+" · Sources",`<p>Reviewed public observations. Verify scope and dates directly before any decision.</p>${facts}`);
  }

  function studioView(s) {
    const routes = usable(s);
    const header = top(s.title,s.studio,s.hold?"On hold":!available(s)?"In pipeline":"Access unverified");
    if (s.hold) return header+`<h2>Research paused</h2>
      <p>${h(s.facts[0].detail)} ${source(s.facts[0].url)}</p>
      <p class="stop">${h(s.hold)} Verify a continuing staff of 10–500 for the entity before resuming. No route or message prepared.</p>`;
    const controls=`<button data-existing>${available(s)?"Mark in pipeline":"Restore studio"}</button>`;
    if (!available(s)) return header+`<p>This scenario assumes an existing relationship or a prior referral. All routes for this studio are set aside.</p><div class="net-actions">${controls}</div>`;
    return header+`<div class="section-pair"><h2>Evidence to check</h2><button data-proof>All ${s.facts.length} facts ${icon("info")}</button></div>
      <p>${h(s.signal)} ${source(s.source)}</p>
      <div class="sample"><div class="label">After permission · ${h(s.role)}</div>
        <blockquote>${h(s.direct.opening)}</blockquote></div>
      <p class="stop"><strong>Stop rule</strong> ${h(s.direct.stop)}</p>
      <h2>Possible introductions</h2>
      ${routes.length ? `<p>Select a partner to review the proposed introduction and the studio follow-up.</p>
      <div class="intro-list">${routes.map(c=>`<button data-intro="${s.routes.indexOf(c)}">${h(c.partner)} · ${names[c.channel]} ${icon("chevron")}</button>`).join("")}</div>` :
      `<p>${s.routes.length?"All partner routes are excluded in this scenario.":"The reviewed evidence identifies no outside partner."} Check the studio’s own business intake. Verify who can authorize the requested use.</p>`}
      <div class="net-actions"><p>Simulate an existing relationship or previous referral.</p>${controls}</div>`;
  }

  function intro(s, c) {
    showDetails(c.partner+" → "+s.studio,`<p>${h(c.signal)} ${source(c.source)}</p>
      <h3>First check</h3><p>${h(c.access)} A project credit may be through a publisher. Confirm who commissioned the work and whether a direct introduction is possible.</p>
      <h3>After human approval · ${h(c.role)}</h3><p>${h(c.intro)}</p>
      <h3>After the studio opts in</h3><p>${h(c.opening)}</p><p>${h(c.sample)} ${h(c.sample_stop)}</p>
      <p>Verify company size, current revenue, studio control of each category and the permitted AI use before proposing terms.</p>`);
  }

  function brief(p) {
    const current=rank().find(r => r.p===p);
    const names=current.adds.length?current.adds:current.titles;
    showDetails(p.partner+" · Opt-in brief",`<p>Internal working copy. A human must verify the partner’s role, incentives, consent and prior referrals before approving any introduction.</p>
      <h3>What the producer can evaluate</h3>
      <p>A paid, buyer-only AI evaluation. Start with counts, with no files or repository access. The buyer handles extraction and redaction under separately approved terms.</p>
      <h3>What to check for each title</h3>
      <ol class="brief-list"><li>Which company controls the title, code and original assets? Check for an existing relationship or referral.</li>
      <li>Confirm a revenue-generating release and a stable team of 10–500. Check which years of production records the studio owns.</li>
      <li>Count fixes with both a source change and a retest. Separate licensed art, outside code and player data. Ask about input logs only if staff recordings exist.</li></ol>
      <h3>${current.adds.length?"New studio checks":"Backup options"}</h3>
      ${names.map(name=>{
        const s=studioByName(name), c=s.routes.find(r=>r.partner===p.partner);
        return `<p><strong>${h(s.studio)}</strong> · ${h(c.intro)}</p>`;
      }).join("")}
      <p>Do not request a client list. The partner forwards the opportunity privately. Record each studio’s permission separately before any follow-up.</p>`);
  }

  function method() {
    showDetails("How we count introductions", `<p>A researcher collected facts and partner credits for five studios outside the original study. The offline planner used those categories to generate questions and partner requests. This is a selected sample with overlapping credits.</p>
      <p>Start with the partner covering the most distinct studios. Then count only studios missing from earlier partners. Ties use total coverage and name. A backup becomes useful if another route falls through.</p>
      <p>One staffing hold and one studio without an outside credit leave ${summary.with_partner} possible matches. There are no confirmed introductions or approved contacts. A public credit cannot establish licensing authority.</p>
      <h3>Try the scenario</h3><p>Mark a studio as already in the pipeline or simulate a partner declining. The list updates locally. Reset restores the original case.</p>
      <a href="https://github.com/akumoli-debug/studio-scout/blob/main/licensing/network/README.md" target="_blank" rel="noopener">Read the experiment and its limitations ↗</a>`);
  }

  function render() {
    const ranked=rank();
    renderMenu(ranked);
    sheet.innerHTML=tab==="partner"?partnerView(selection,ranked):studioView(selection);
  }

  root.addEventListener("click", event=>{
    const b = event.target.closest("button");
    if (!b || b.disabled) return;
    const d=b.dataset;
    const fromSheet=sheet.contains(b);
    let refocus="";
    if ("method" in d || "mapHelp" in d) return method();
    if ("brief" in d) return brief(selection);
    if ("proof" in d) return evidence(selection);
    if ("intro" in d) return intro(selection,selection.routes[Number(d.intro)]);
    if ("partner" in d) { selection=partners[Number(d.partner)];tab="partner"; }
    else if ("studio" in d) { selection=studios[Number(d.studio)];tab="studio"; }
    else if (d.tab) {tab=d.tab; selection=tab==="studio"?studios.find(available)||studios[0]:rank()[0].p;}
    else if ("decline" in d) {
      const name=selection.partner;
      if (declined.has(name)) declined.delete(name); else declined.add(name);
      refocus="[data-decline]";
    } else if ("existing" in d) {
      const name=selection.studio;
      if (existing.has(name)) existing.delete(name); else existing.add(name);
      refocus="[data-existing]";
    } else if (b.id==="network-reset") {
      declined.clear(); existing.clear(); selection=partners[0];tab="partner";
    } else return;
    render();
    const dest = refocus && sheet.querySelector(refocus);
    const focusOn = dest || (fromSheet ? sheet : menu.querySelector(".net-item[aria-pressed=true]"));
    focusOn?.focus({preventScroll:true});
    if (!dest && fromSheet) sheet.scrollIntoView({block:"start"});
    $("#announcement").textContent = menu.querySelector(".network-top p").textContent + ". " + sheet.querySelector("h1").textContent;
  });
  render();
})();

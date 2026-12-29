// Display only. The published data is built offline by studio.licensing.board.
(function researchBoard() {
  "use strict";
  const { rows, summary } = window.STUDIO_RESEARCH;
  const { after } = summary;
  const names = {
    qa:"QA team", tools:"Developer tools", archive:"Production archive", port:"Porting team",
    freelancer:"Freelancer referral", inbound:"Opt-in form", publisher:"Publisher"
  };
  const grade = { artifact:"Public clue", workflow:"Documented process", relationship:"Documented relationship", hold:"Research hold" };
  const factors = {
    release:"Released game", sales:"Commercial activity", workflow:"Production workflow",
    history:"Development history", technology:"Technical evidence", code:"Source code clue",
    art:"Art pipeline clue", trace:"Linked records clue", team:"Team size in range"
  };
  const escape = value => String(value).replace(/[&<>"']/g, c =>
    ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);
  const link = (url, label) => `<a href="${escape(url)}" rel="noopener noreferrer" target="_blank">${escape(label)} ↗</a>`;
  const source = url => link(url, new URL(url).hostname.replace(/^www\./, ""));
  const search = $("#studio-search"), filter = $("#filter"), list = $("#results"), sheet = $("#research-sheet");
  let current = rows.find(r => r.id === 1);
  let direct = false;
  const options = [
    ["all","All routes"],["open",`Leads (${summary.eligible})`],
    ["hold",`On hold (${after.evidence.hold})`],
    ...Object.entries(after.channels).map(([key,n]) => [key,`${names[key]} (${n})`])
  ];
  options.forEach(([key,label]) => filter.add(new Option(label,key)));

  function renderSheet() {
    const r = current;
    if (!r) {
      sheet.innerHTML = '<h1>No studios found</h1><p>Try another name or route.</p><button id="clear">Clear filters</button>';
      return;
    }
    const heading = `<div class="sheet-head">
      <div><span class="label">${escape(r.title)}</span><h1>${escape(r.studio)}</h1><span class="unverified">Access unverified</span></div>
      <button id="sources" aria-label="Inspect evidence and research score">
        <span class="score-label">Research priority</span>
        <strong>${r.hold ? "Hold" : r.score + '<small> / 100</small>'}</strong>
        <span>${r.hold ? "Sources" : "Why this score?"}</span></button>
      </div>`;
    const signal = `<div class="signal"><span class="label">${grade[r.evidence]}</span>
      <p>${escape(r.signal)} ${source(r.source)}</p></div>`;
    if (r.hold) {
      sheet.innerHTML = heading + signal + `<div class="hold-note">
        <h2>Research paused</h2><p>${escape(r.hold)}</p>
        <h3>What to check</h3><p>${escape(r.action)}</p>
        <p class="stop">${escape(r.stop)}</p><strong>No approach prepared.</strong></div>`;
      return;
    }
    const target = direct ? `Business development → ${r.direct_role}` : r.role;
    const step = direct ? "Ask the studio’s business team who can authorize a paid AI evaluation for this title. Have that person invite the production lead to check coverage." : r.action;
    const stop = direct ? "Pause if the contracting entity can’t establish control of the requested records and the intended AI use." : r.stop;
    sheet.innerHTML = heading + signal + `
      <div class="switch-path" role="group" aria-label="Compare approaches">
        <button data-path="alternative" aria-pressed="${!direct}">${names[r.channel]}</button>
        <button data-path="direct" aria-pressed="${direct}">Studio direct</button>
      </div>
      <div class="proposal">
        <div class="pitch-target"><h2>${escape(target)}</h2><button id="timing">Access &amp; timing ${icon("info")}</button></div>
        <p>${escape(step)}</p>
        <div class="sample"><div class="label">After permission · Ask the studio</div>
          <blockquote>${escape(direct ? r.direct : r.alternative)}</blockquote></div>
        <div class="stop"><strong>Stop rule</strong> ${escape(stop)}</div>
      </div>`;
  }

  function matches() {
    const term = search.value.trim().toLowerCase();
    return rows.filter(r => `${r.studio} ${r.title}`.toLowerCase().includes(term)
      && (filter.value === "all" || filter.value === "open" && !r.hold
      || filter.value === "hold" && r.hold || r.channel === filter.value));
  }

  function refresh() {
    const filtered = matches();
    if (!filtered.includes(current)) current = filtered[0];
    $("#count").textContent = `${filtered.length} / ${rows.length}`;
    list.innerHTML = filtered.map(r => `<button data-id="${r.id}" aria-pressed="${current === r}">
      <span><b>${escape(r.studio)}</b><small>${escape(r.title)}</small></span>
      <span class="pts">${r.hold ? "Hold" : r.score}</span></button>`).join("")
      || '<p>No matches</p>';
    const selected = list.querySelector('[aria-pressed="true"]');
    if (selected) {
      const top = selected.offsetTop;
      if (top < list.scrollTop || top + selected.offsetHeight > list.scrollTop + list.clientHeight) {
        list.scrollTop = top - 12;
      }
    }
    renderSheet();
  }

  function switchView() {
    const playing = location.hash === "#case";
    const match = /^#studio-(\d+)$/.exec(location.hash);
    const network = ["", "#partners", "#network-sheet"].includes(location.hash);
    document.title = `Studio Scout · ${network ? "Partner map" : playing ? "Clockwork Port" : "Studio research"}`;
    $("#network").hidden = !network;
    $("#partners-link").setAttribute("aria-current", network ? "page" : "false");
    $("#walkthrough").hidden = !playing;
    $("#board").hidden = playing || network;
    $("[data-action=restart]").hidden = !playing;
    $("#research-link").setAttribute("aria-current", playing || network ? "false" : "page");
    $("#case-link").setAttribute("aria-current", playing ? "page" : "false");
    $(".skip").href = network ? "#network-sheet" : playing ? "#workspace" : "#research-sheet";
    $(".skip").textContent = network ? "Skip to partner" : playing ? "Skip to case" : "Skip to studio";
    if (playing || network) return;
    if (match) {
      current = rows.find(r => r.id === Number(match[1])) || rows[0];
      if (!matches().includes(current)) {
        search.value = "";
        filter.value = "all";
      }
      direct = false;
    }
    refresh();
  }

  function explain(r) {
    const points = r.hold ? `<p>${escape(r.hold)}</p>` :
      `<div class="factor-list">${Object.entries(r.factors).map(([key,value]) =>
        `<div><span>${factors[key]}</span><b>+${value}</b></div>`).join("")}</div>
      <p>The evidence adds up to <strong>${r.score}/100</strong> for research priority. This says nothing about a studio’s willingness to license its work.</p>
      <p>The ${names[r.channel].toLowerCase()} route scores ${r.priority} for follow-up. We assign full weight to a documented relationship, ¾ to a process and ½ to a public clue. These are editorial weights. Access and authority still need independent checks.</p>`;
    showDetails(`${r.studio} · Evidence`, `<p>${escape(r.note)}</p>${points}
      <h3>Saved sources · ${summary.date}</h3><ol class="source-list">${r.urls.map(url => `<li>${link(url,new URL(url).hostname + new URL(url).pathname)}</li>`).join("")}</ol>`);
  }

  function study() {
    showDetails("The 30-studio rerun", `<p>We checked 15 ways in for each of 25 leads. Five studios stayed on hold. The planner kept a direct question and a second route per eligible title. It left ${after.unscored} unsupported routes unscored.</p>
      <h3>How strong are the alternatives?</h3>
      <p>${after.evidence.relationship} refer to a documented business relationship, ${after.evidence.workflow} to a production process and ${after.evidence.artifact} to a public clue. None establishes a warm introduction.</p>
      <h3>Did the new ranking help?</h3>
      <p>Results were mixed. Of the first ten, ${after.structured_reports.top10} had evidence of structured reporting, unchanged from the old order. Publicly documented fixes dropped from ${summary.before.public_fixes.top10} to ${after.public_fixes.top10}. The previous scores all tied, so alphabetical order mattered.</p>
      <p>These are saved research observations from ${summary.date}. We haven’t measured replies, time saved or licenses.</p>
      ${link("https://github.com/akumoli-debug/studio-scout/blob/main/licensing/route_comparison.json", "See the comparison")}`);
  }

  function syncLink() {
    const next = current ? `#studio-${current.id}` : "#research";
    history.replaceState(null, "", next);
  }

  function narrow() {
    direct = false;
    refresh();
    syncLink();
  }
  search.addEventListener("input", narrow);
  filter.addEventListener("change", narrow);
  $("#study-info").addEventListener("click", study);
  list.addEventListener("click", e => {
    const button = e.target.closest("button[data-id]");
    if (!button) return;
    current = rows.find(r => r.id === Number(button.dataset.id));
    direct = false;
    list.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", b === button));
    renderSheet();
    syncLink();
    $("#announcement").textContent = `Selected ${current.studio}, ${current.title}`;
  });
  sheet.addEventListener("click", e => {
    const button = e.target.closest("button");
    if (!button) return;
    if (button.id === "clear") {
      filter.value = "all";
      search.value = "";
      narrow();
      search.focus();
    } else if (button.id === "sources") explain(current);
    else if (button.id === "timing") {
      showDetails("Access and timing", `<h3>Proposed introduction</h3>
        <p>${escape(direct ? current.direct_access : current.access)}</p><h3>Possible trigger</h3><p>${escape(current.trigger)}</p>
        <h3>Verify it first</h3><p>${escape(direct ? current.verification : current.alternate_verification)}</p>
        <p>${source(current.timing_source)} provides background only. Check for a current event and permission before approaching anyone.</p>`);
    } else if (button.dataset.path) {
      direct = button.dataset.path === "direct";
      renderSheet();
      sheet.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
      $("#announcement").textContent = `Review ${direct ? "direct" : "alternative"} approach`;
    }
  });
  window.addEventListener("hashchange", switchView);
  switchView();
})();

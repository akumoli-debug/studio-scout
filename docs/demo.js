"use strict";

// Two invented leads for the same title. The partner and the licensing desk
// cover different releases. No operator records or real approvals are used.
const stages = [
  { label: "Discovery", day: "Day 0", icon: "search", title: "Who can open the door?",
    task: "Choose one route", action: "Use this route" },
  { label: "Outreach", day: "Days 0–3", icon: "chat", title: "How much work is involved?",
    approval: 1, task: "Review the introduction", action: "Approve outreach" },
  { label: "Rights & scope", day: "Days 4–6", icon: "key", title: "What can Tide license?",
    task: "Choose a scope", action: "Confirm scope" },
  { label: "Quote & terms", day: "Days 9–10", icon: "quote", title: "What would Tide accept?",
    approval: 2, task: "Choose the buyer’s offer", action: "Approve terms" },
  { label: "Signature", day: "Day 44", icon: "pen", title: "What did we sign?",
    task: "Record the signed agreement", action: "Record signature" },
  { label: "Delivery", day: "Day 123", icon: "box", title: "Does the package match?",
    approval: 3, task: "Final delivery review", action: "Accept delivery" }
];

const routes = [
  ["Licensing desk", "Tide invites proposals for its original game.", "The desk can scope the original release with Tide’s records team."],
  ["QA partner", "Tide approved an introduction for the new port.", "Tide and its test partner both opted in. The partner can introduce Tide’s producer but cannot share records or license them."],
  ["Publisher", "Distribution rights only.", "The publisher’s agreement covers storefront sales. There’s no mandate to discuss production records. Choose another route."],
  ["Direct", "Business contact", "Verify the identity of the studio and permission to discuss this title."],
  ["Inbound", "Seller request", "Match the inquiry to the title and the person who can decide."],
  ["Fund", "Portfolio team", "Ask for an opt-in meeting with a studio that has shipped a title. Never request portfolio files."],
  ["Adviser", "Studio representative", "Check the mandate and any fee conflicts."],
  ["Porting partner", "Port producer", "Separate the partner’s work from the original game."],
  ["Tools partner", "Technical producer", "Ask a tools partner to circulate an opt-in brief among studios that retain build records."],
  ["Association", "Event or trade group", "Check opt-in permissions for this introduction."],
  ["Supplier", "Approved referral", "Verify that the studio requested the introduction."],
  ["Wind-down", "Current rights holder", "Check where title rights went after delisting. Verify archive custody separately."],
  ["Workshop", "Opt-in event", "Use a fictional bug to show what the buyer wants. Collect separate permission for follow-up."],
  ["Archive", "Release archivist", "Distinguish custody of files from licensing authority."],
  ["Freelancer", "Studio-approved introduction", "Confirm referral terms and both parties’ consent. Never request client files."]
];

const leads = [
  {
    release: "Original release",
    coach: "Tide’s desk wants to know whether an inquiry will tie up engineers.",
    approach: "Request record counts for a paid evaluation. The buyer would handle extraction.",
    draft: "We’re exploring a paid AI evaluation license for Clockwork Port. Roughly how many bug tickets still link to a fix and a test result? An estimate is enough. No exports needed.",
    reply: "Tide’s licensing lead confirms three years of Jira and Perforce history. Of 1,280 fixes, 420 link a ticket, change and QA result.",
    grant: "“Tide may sublicense the listed original art for external AI evaluation.”",
    review: "Tide’s signer confirms the listed art and redacted Slack and drive records are in scope. Exclude third-party assets.",
    objection: "“We won’t give anyone ongoing access to the repository.”",
    outcome: "Tide’s desk identified a usable archive without asking an engineer to prepare files."
  },
  {
    release: "Console port",
    coach: "Tide opted in to one introduction. Its QA partner cannot disclose client data.",
    approach: "Ask for the producer behind the port’s sign-off. Tide alone can confirm coverage and rights.",
    draft: "Could you introduce us to Tide’s producer for the Clockwork Port release? We’d like to pay to evaluate AI on bug fixes. We’ll ask Tide for counts only. Please keep all client files with your team.",
    reply: "The partner introduces Tide’s producer. Tide confirms 96 of 310 Jira issues link to a Git fix and a QA result across two releases.",
    grant: "“Port artwork may appear in the game and its trailers only.”",
    review: "Tide’s signer can license its own code and redacted tickets. The port’s art, chat and shared drive are excluded.",
    objection: "“We can isolate tickets, but we can’t open our live issue tracker to a buyer.”",
    outcome: "The QA introduction uncovered a testable release. Tide kept the partner’s art and internal conversations out of the deal."
  }
];

const packs = {
  full: { label: "Archive license", term: 180, examples: 420, kinds: ["code", "art", "tickets", "chat", "drives"],
          description: "420 linked fixes with cleared art, redacted chat and drive records." },
  pilot: { label: "Paid pilot", term: 30, examples: 40, kinds: ["code", "tickets"],
           description: "40 fixes in one snapshot of studio code and redacted tickets. No images or attachments." }
};

// These digests match the five inert text fixtures in tests/test_flow_cli.py.
// The browser only constructs the example bytes. No file is uploaded or run.
const files = [
  ["code", "Source code", "22013e74fdb01403702ab307fb707c39a9a314649b67bffc203db4dec1f56396"],
  ["art", "Original art", "b286c8f6e6fe0f54ce50f3cea106bfac96fa4e8564a3a47d1044c4437f174d6a"],
  ["chat", "Chat", "f4775d8b3274625404e1482220a38c95b7434bdb018cf7e9a237fdb36df1ab67"],
  ["tickets", "Tickets", "5662e45f183e584c141d718695d1987f0f0f857b8599c24455e5c1c982f26ecf"],
  ["drives", "Drive records", "ed9a00123b9bb16c9873753e0a2d688c9819d5b1f0c6605bc72e66424a148780"]
];

const $ = selector => document.querySelector(selector);
const workspace = $("#workspace");
const dialog = $("#details");
const icon = name => `<svg class="line" viewBox="0 0 24 24" aria-hidden="true"><use href="#${name}"/></svg>`;
const pixel = name => `<svg class="pixel" viewBox="0 0 16 16" aria-hidden="true"><use href="#${name}"/></svg>`;
const button = (action, label, cls = "quiet", disabled = false) =>
  `<button type="button" class="${cls}" data-action="${action}" ${disabled ? "disabled" : ""}>${label}</button>`;

function newCase() {
  return {
    step: 0, completed: 0, route: null, scope: null, terms: null, held: false,
    changed: false, check: "pending", failed: [], legal: false, technical: false, log: []
  };
}

let state = newCase();
const active = () => state.step === state.completed;
const accepted = () => state.completed === stages.length;

// Scripted scenario dates only. The two calendars are not forecasts.
function caseDay(i) {
  if (i >= 4 && state.completed < 3) return "Date pending";
  if (state.scope === "pilot" && i === 4) return "Day 14";
  if (state.scope === "pilot" && i === 5) return "Day 30";
  return stages[i].day;
}

const routeName = () => state.route === 1 ? "QA partner" : "licensing desk";
const scheduledFiles = () => files.filter(([kind]) => packs[state.scope].kinds.includes(kind));

function timeline() {
  const items = stages.map((s, i) => {
    const done = i < state.completed;
    const current = i === state.step;
    return `<li class="${done ? "done" : ""}">
      <button data-step="${i}" ${current ? 'aria-current="step"' : ""}
        aria-label="${s.label}, ${caseDay(i)}${s.approval ? ", manual approval" : ""}, ${done ? "completed" : i === state.completed ? "in progress" : "preview"}">
        <span class="marker">${done ? icon("check") + '<span class="number">' + (i+1) + "</span>" : pixel(s.icon)}</span>
        <span class="step-name">${s.label}</span>
        ${s.approval ? '<span class="approval-dot" title="Manual approval">'+icon("person")+'</span>' : ""}
      </button></li>`;
  }).join("");
  $("#timeline").innerHTML = `<div class="timeline-top"><h2>Case progress</h2><span>${state.completed} / 6</span></div>
    <ol>${items}</ol><div class="legend">${icon("person")} Requires approval</div>`;
}

function agentNotes(i) {
  const lead = leads[state.route];
  switch (i) {
    case 0: return [
      ["Scout", "Tide’s desk covers its original game. A QA supplier tested the console port."],
      ["Route planner", "Two routes have permission. Each leads to a different release and rights record."]
    ];
    case 1: return [
      ["Call coach", lead?.coach || "Identify the studio’s main concern before drafting."],
      ["Approach", lead?.approach || "Choose a route to see its first question."]
    ];
    case 2: return [
      ["Scope", lead?.reply || "Ask for the share of tickets linked to fixes and QA results."],
      ["Authority", lead?.review || "Check the studio’s signer and the artist’s agreement for this release."]
    ];
    case 3: return [
      ["Studio reply", lead?.objection || "The studio decides which systems can be included."],
      ["Buyer review", "The buyer handles extraction and redaction. A one-time snapshot would keep production systems private."]
    ];
    case 4: return [
      ["License tracker", "Both parties sign outside Studio Scout. Recording that decision leaves delivery pending."],
      ["Delivery planner", state.scope === "pilot"
        ? "Prepare two checks. Reject the pilot if it includes art, attachments, chat or drive records."
        : "List each permitted file type and its expected fingerprint for the verifier."]
    ];
    case 5: return [
      ["File verifier", "Compare each sample file with the signed list. Any mismatch reopens the case."],
      ["Final review", "Check the legal and technical findings separately before accepting the package."]
    ];
  }
}

function choices(name, options, live) {
  return `<fieldset class="routes"><legend class="sr">${stages[state.step].task}</legend>
    ${options.map(([value, label, detail]) =>
      `<label><input type="radio" name="${name}" value="${value}" ${state[name] === value ? "checked" : ""} ${live ? "" : "disabled"}>
       <span><strong>${label}</strong><small>${detail}</small></span></label>`).join("")}</fieldset>`;
}

function artifact(i, live) {
  const lead = leads[state.route];
  const pack = packs[state.scope];
  if (i > state.completed) {
    return '<p class="note">This step uses the evidence you choose earlier in the case.</p>';
  }
  switch (i) {
    case 0:
      return choices("route", routes.slice(0, 3).map(([name, hint], n) => [n, name, hint]), live)
        + (state.route === null ? "" : notice(routes[state.route][2], lead ? "check" : "alert"));
    case 1:
      return `<blockquote>${lead.draft}</blockquote>
        <p class="note">To the ${routeName()} · A person would send the approved draft. Nothing leaves this demo.</p>`;
    case 2:
      return `<p class="note"><strong>${lead.release} · Artist’s grant</strong> ${lead.grant}</p><br>`
        + choices("scope", Object.entries(packs).map(([key, p]) => [key, p.label, p.description]), live)
        + (state.route === 1 && state.scope === "full"
          ? notice("Hold the archive. Tide cannot sublicense this art and the port has only 96 linked fixes. Ask about the paid pilot or pause.", "alert") : "");
    case 3:
      return `<p class="note"><strong>${pack.label} · ${pack.term} days</strong> · ${pack.examples} fixes. Buyer-only AI evaluation. No training or redistribution.</p><br>`
        + choices("terms", [
          ["snapshot", "Fixed fee", "One approved snapshot. Payment on acceptance. Any expansion needs a new agreement."],
          ["sync", "Recurring fee", "Monthly refreshes from the live systems for the term."]
        ], live)
        + (state.terms === "sync" ? notice("Tide declined ongoing access. Offer a one-time snapshot or put the deal on hold.", "alert")
          : '<p class="note">Indicative terms only. The buyer prices the approved coverage after scoping. The demo does not model market rates.</p>');
    case 4:
      return counts(true) + `<p class="note">${lead.release} · ${pack.label} · ${pack.term} days · One snapshot. ${pack.description}</p>`;
    case 5:
      return fileList() + checkMessage() + (state.check === "match" ? reviewRecords(live) : "");
  }
}

function counts(atSignature = false) {
  return `<div class="figures"><div>Agreed offers<strong>${Number(state.completed >= 4)}</strong></div>
    <div>Signed licenses<strong>${Number(state.completed >= 5)}</strong></div>
    <div>Accepted deliveries<strong>${Number(!atSignature && accepted())}</strong></div></div>`;
}

function fileList() {
  return '<ul class="files">' + scheduledFiles().map(([kind, name]) => {
    const verified = state.check === "match" || state.check === "mismatch";
    const status = !verified ? "file" : state.failed.includes(kind) ? "alert" : "check";
    const hint = {file:"Not checked", check:"Checked", alert:"Needs review"}[status];
    return `<li class="${status}">${icon(status)}${name}<span class="sr"> · ${hint}</span></li>`;
  }).join("") + "</ul>";
}

function notice(message, type) {
  return `<p class="notice ${type}">${icon(type)}<span>${message}</span></p>`;
}

function checkMessage() {
  const count = scheduledFiles().length;
  switch (state.check) {
    case "match": return notice(`${count} of ${count} files match. ${accepted() ? "The final reviewer accepted this delivery." : "Confirm the two fictional review records below."}`, "check");
    case "mismatch": return notice(state.changed
      ? "The source file changed. Accepted deliveries dropped to zero. Restore the original and repeat both reviews."
      : "A sample does not match the schedule. Keep the case on hold.", "alert");
    case "checking": return '<p class="note">Comparing file fingerprints…</p>';
    case "error": return notice("Your browser could not verify the files. Try the HTTPS version in a browser that supports Web Crypto.", "alert");
    default: return `<p class="note">${packs[state.scope].label} · Your browser checks ${count} inert text samples against the signed list.</p>`;
  }
}

function reviewRecords(live) {
  const pilot = state.scope === "pilot";
  const records = [
    ["legal", "Legal review", pilot ? "Tide’s code and tickets only. No artwork, attachments, chat or drive records." : "Tide’s grant covers the original art. Third-party assets and identities were removed."],
    ["technical", "Technical review", `${packs[state.scope].examples} redacted tickets link to a code change and QA result on the correct release.`]
  ];
  return `<fieldset class="routes checklist"><legend class="sr">Review records</legend>
    ${records.map(([name, title, detail]) => `<label>
      <input type="checkbox" name="${name}" ${state[name] ? "checked" : ""} ${live ? "" : "disabled"}>
      <span><strong>${title}</strong><small>${detail}</small></span></label>`).join("")}</fieldset>`;
}

// Stage links permit read-only previews. Each commitment requires the preceding evidence.
function canAdvance() {
  if (!active() || state.held || accepted() || !leads[state.route]) return false;
  if (state.step >= 2 && !(state.scope === "pilot" || (state.scope === "full" && state.route === 0))) return false;
  if (state.step >= 3 && state.terms !== "snapshot") return false;
  return state.step !== 5 || (state.check === "match" && !state.changed && state.legal && state.technical);
}

function decision() {
  switch (state.step) {
    case 0: return `Chose the ${routeName()} for the ${leads[state.route].release.toLowerCase()}.`;
    case 1: return state.route === 1
      ? "Approved an introduction. Tide’s producer replied with release counts. No client material came from the QA supplier."
      : "Approved a licensing inquiry. Tide’s desk returned counts for the original release.";
    case 2: return `Confirmed the signer and release rights. ${packs[state.scope].description}`;
    case 3: return `Approved a one-time, fixed-fee snapshot for ${packs[state.scope].term} days of evaluation.`;
    case 4: return "Recorded the signed license. Delivery remains pending.";
    case 5: return "Checked the legal and technical reviews and gave separate final approval.";
  }
}

function actions(stage, live) {
  const i = state.step;
  const prev = i === 0 ? button("routes", icon("list") + "All 15 routes") : button("back", icon("back") + "Back");
  let right;
  if (state.held && active()) {
    right = button("resume", "Resume review " + icon("arrow"), "primary");
  } else if (!live) {
    right = i < state.completed
      ? button("next", "Continue " + icon("arrow"), "primary")
      : button("return", "Go to " + stages[state.completed].label + " " + icon("arrow"), "primary");
  } else {
    right = (stage.approval || i === 2) ? button("hold", icon("pause") + "Hold", "hold", state.check === "checking") : "";
    if (i === 5 && state.check !== "match") {
      const busy = state.check === "checking";
      right += busy ? button("verify", "Checking…", "primary", true) : state.changed ? button("restore", "Restore original " + icon("restart"), "primary")
        : button("verify", "Verify files " + icon("check"), "primary");
    } else {
      right += button("advance", stage.action + " " + icon(i === 5 ? "check" : "arrow"), "primary", !canAdvance());
    }
  }
  return `<div class="actions">${prev}<div class="forward">${right}</div></div>`;
}

function finished() {
  const pack = packs[state.scope];
  const lead = leads[state.route];
  return `<div class="topline"><span class="label">Case closed <span>/</span> ${caseDay(5)}</span>${logButton()}</div>
    <h2 id="title"><span class="seal">${icon("check")}</span>Delivery accepted</h2>
    <p>${lead.release} · ${pack.label} · ${pack.term} days of evaluation. ${pack.description}</p>
    ${counts()}
    <div class="result">
      <strong>What the ${routeName()} changed</strong>
      <p>${lead.outcome}</p>
      ${state.scope === "pilot" ? '<p>This pilot excludes artwork. A buyer who needs the full archive still has an open requirement. <a target="_blank" rel="noopener" href="https://github.com/akumoli-debug/studio-scout/blob/main/acquisition_flow/QA_PILOT.md">See the Python pilot checks ↗</a></p>' : ""}
      ${button("learning", "What changes on the next search? " + icon("chevron"), "quiet learn")}
      <p>Would this still count if the studio sent a different source file?</p>
    </div>
    <div class="actions">${button("change", icon("alert")+"Change source file", "quiet change")}${button("restart", "Try another route " + icon("restart"), "primary")}</div>`;
}

function logButton() {
  return button("history", icon("log") + "Case log", "quiet case-log");
}

function render(focus) {
  timeline();
  const i = state.step;
  const s = stages[i];
  if (accepted() && i === 6) {
    workspace.innerHTML = finished();
  } else {
    const live = active() && !state.held;
    const status = i > state.completed ? "Preview" : i < state.completed ? "Completed" : state.held ? "On hold" : "";
    const stateLabel = status ? " · " + status : "";
    const hint = state.held && active()
      ? notice("On hold. Resume when you’re ready to review this decision.", "pause")
      : i > state.completed ? notice("Preview only. Continue from " + stages[state.completed].label + " to make this decision.", "lock")
      : "";
    workspace.innerHTML = `
      <div class="topline"><span class="label">${s.label} <span>/</span> ${caseDay(i)}${stateLabel}</span>${logButton()}</div>
      <h2 id="title">${s.title}</h2>
      ${i===0 ? '<p class="brief-line">A buyer wants to test whether AI can trace a bug back to its fix. Choose a route. All dates and volumes are fictional.</p>' : ''}
      <dl class="agents" aria-label="Agent notes">${agentNotes(i).map(([role, detail]) =>
        `<div><dt>${role}</dt><dd>${detail}</dd></div>`).join("")}</dl>
      <section class="decision" aria-labelledby="task">
        <div class="decision-head"><h3 id="task">${s.task}</h3>
        <span class="badge ${s.approval ? 'approval' : ''}">${icon("person")}${s.approval ? "Approval " + s.approval + " of 3" : "Manual check"}</span></div>
        ${artifact(i, live)}${hint}
      </section>
      ${actions(s, live)}`;
  }
  if (focus) {
    workspace.focus({preventScroll:true});
    const top = workspace.getBoundingClientRect().top;
    if (top < 0 || (top > 40 && workspace.getBoundingClientRect().bottom > window.innerHeight)) {
      workspace.scrollIntoView({block:"start"});
    }
    $("#announcement").textContent = $("#title").textContent + (state.held && active() ? " on hold" : "");
  }
}

function log(message) {
  state.log.push([caseDay(state.step), message]);
}

function showDetails(title, content) {
  $("#dialog-title").textContent = title;
  $("#dialog-body").innerHTML = content;
  dialog.showModal();
  dialog.scrollTop = 0;
}

function previewBrief() {
  showDetails("Buyer brief", `<p>Can AI trace a reported bug to its fix and the QA result? The buyer can fund a broad evaluation or start with a small paid pilot.</p>
    <dl class="sheet">
      <div><dt>Studio</dt><dd>Tide Fixture Ltd · fictional</dd></div>
      <div><dt>Archive</dt><dd>180 days. Linked code, original artwork and redacted tickets, chat and shared drive records.</dd></div>
      <div><dt>Pilot</dt><dd>30 days. Test 40 linked fixes using code and redacted tickets only. Any expansion requires fresh approval.</dd></div>
      <div><dt>Use</dt><dd>Tide keeps ownership. The buyer gets nonexclusive evaluation rights only. No training or onward distribution.</dd></div>
      <div><dt>Payment</dt><dd>Price follows scope review. The buyer handles extraction and redaction. Payment follows acceptance.</dd></div>
    </dl><p class="note">The two timelines are fictional examples, not forecasts. You play several roles. Only the file comparison runs on sample data.</p>
    ${button("close", "Back to case", "primary")}`);
}

async function verify() {
  if (state.check === "checking") return;
  const run = state;
  state.check = "checking";
  state.legal = state.technical = false;
  state.failed = [];
  render(false);
  try {
    const results = await Promise.all(scheduledFiles().map(async ([kind, , expected]) => {
      const text = kind === "code" && run.changed ? "changed inert fixture" : "inert fictional " + kind;
      const data = new TextEncoder().encode(text);
      const hash = await crypto.subtle.digest("SHA-256", data);
      const actual = Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2,"0")).join("");
      return actual === expected ? null : kind;
    }));
    if (state !== run) return;
    state.failed = results.filter(Boolean);
    state.check = state.failed.length ? "mismatch" : "match";
    state.log.push([caseDay(5), state.check === "match"
      ? `Matched ${results.length} sample files. Legal and technical review records remain separate.`
      : "A file failed verification. Delivery credit was withdrawn."]);
  } catch {
    if (state !== run) return;
    state.check = "error";
  }
  render(true);
}

function handle(action) {
  switch (action) {
    case "close": dialog.close(); return;
    case "brief": previewBrief(); return;
    case "learning":
      showDetails("What the next search learns", `<p>A single accepted delivery cannot establish which route works best. A pilot and an archive license also cover very different volumes.</p>
        <p>In a separate rehearsal, three licensing desks led to the wrong rights holders. The planner flagged an earlier check of who could sign for that specific buyer request.</p>
        <p>When one studio opted out, the count fell below three and the suggestion disappeared. A person reviews proposed changes before using them.</p>
        <p class="note">This example shows the feedback rule. Your demo choices stay in this tab and never enter the real feedback system.</p>
        ${button("close", "Back to case", "primary")}`);
      return;
    case "routes":
      showDetails("15 routes, one studio", '<p>These are research options. Only the first three have evidence in Tide’s fictional case.</p><dl class="sheet">' +
        routes.map(([name, , detail]) => `<div><dt>${name}</dt><dd>${detail}</dd></div>`).join("") + "</dl>");
      return;
    case "history":
      showDetails("Case log", '<p class="note">Fictional dates and decisions in this session</p><dl class="sheet"><div><dt>Day 0</dt><dd>Tide listed an archive inquiry route and opted in to a QA introduction for its port.</dd></div>' +
        state.log.map(([day, event]) => `<div><dt>${day}</dt><dd>${event}</dd></div>`).join("") + "</dl>");
      return;
    case "restart":
      if (!accepted() && (state.log.length || state.route !== null)) {
        showDetails("Restart the case?", `<p>This clears your demo choices and case log.</p><div class="forward">${button("close","Cancel")}${button("reset","Restart case","primary")}</div>`);
        return;
      }
      state = newCase();
      break;
    case "reset": dialog.close(); state = newCase(); break;
    case "back": state.step = Math.max(0, state.step - 1); break;
    case "return": state.step = state.completed; break;
    case "next": state.step = Math.min(state.completed, state.step + 1); break;
    case "change":
      if (!accepted()) return;
      state.step = state.completed = 5;
      state.changed = true;
      verify();
      return;
    default:
      if (!active() || accepted()) return;
      if (action === "resume" && state.held) {
        state.held = false;
        log("You resumed the " + stages[state.step].label.toLowerCase() + " review. Approval is still required.");
      } else if (state.held) {
        return;
      } else if (action === "hold" && (stages[state.step].approval || state.step === 2) && state.check !== "checking") {
        state.held = true;
        log("You put " + stages[state.step].label.toLowerCase() + " on hold.");
      } else if (action === "verify" && state.step === 5) {
        verify();
        return;
      } else if (action === "restore" && state.step === 5 && state.check === "mismatch") {
        state.changed = false;
        state.failed = [];
        state.check = "pending";
        log("Original sample restored. Verification and approval must be repeated.");
      } else if (action === "advance" && canAdvance()) {
        log(decision());
        state.completed += 1;
        state.step = state.completed;
      } else {
        return;
      }
  }
  render(true);
}

document.addEventListener("click", event => {
  const target = event.target.closest("#timeline button[data-step], #workspace button[data-action], button[data-action=brief], button[data-action=restart], #details button[data-action]");
  if (!target || target.disabled || target.hasAttribute("data-board")) return;
  if (target.hasAttribute("data-step")) {
    state.step = Number(target.dataset.step);
    render(true);
  } else {
    handle(target.dataset.action);
  }
});

workspace.addEventListener("change", event => {
  if (!active() || state.held || accepted()) return;
  const { name, value, checked } = event.target;
  if (state.step === 0 && name === "route") state.route = Number(value);
  else if (state.step === 2 && name === "scope") state.scope = value;
  else if (state.step === 3 && name === "terms") state.terms = value;
  else if (state.step === 5 && state.check === "match" && ["legal","technical"].includes(name)) state[name] = checked;
  else return;
  render(false);
  const refocus = event.target.type === "checkbox" ? `input[name="${name}"]` : "input:checked";
  workspace.querySelector(refocus)?.focus({preventScroll:true});
  $("#announcement").textContent = workspace.querySelector(".notice")?.textContent || "";
});

render(false);

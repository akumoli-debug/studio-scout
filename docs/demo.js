"use strict";

// A disposable, browser-only version of the licensing desk path in
// tests/test_growth_workflow.py. There is no connection to operator records.
const stages = [
  {
    label: "Discovery", day: "Day 0", icon: "search", title: "Find the right contact",
    agents: [
      ["Scout", "Finds Tide’s licensing page and links it to Clockwork Port."],
      ["Route planner", "Checks 15 routes using one studio brief. Three are shown below."]
    ],
    task: "Choose a route", action: "Confirm route",
    event: "You verified the studio listing and chose Tide’s licensing desk."
  },
  {
    label: "Outreach", day: "Days 0–3", icon: "chat", title: "Review the first question",
    agents: [
      ["Call coach", "Earlier calls raised two concerns. Buyers worry about cost. Studios worry about separating files."],
      ["Approach", "Uses both concerns to draft one question about preparation costs."]
    ],
    approval: 1, task: "Review the draft and contact permission", action: "Approve outreach",
    event: "You approved the draft. In the story, an operator contacts Tide on day 1 and receives a reply on day 3."
  },
  {
    label: "Rights & scope", day: "Days 4–6", icon: "key", title: "Check who owns the rights",
    agents: [
      ["Authority", "Tide replied. Its signer is confirmed, but the artist’s original contract needs a separate check."],
      ["Scope", "Keeps the quote on hold until someone verifies rights to all five items for this use."]
    ],
    task: "Check the missing artwork evidence", action: "Confirm scope",
    event: "You checked the artist’s grant, the authorized signer and the five items. Both sides agreed on scope."
  },
  {
    label: "Quote & terms", day: "Days 9–10", icon: "quote", title: "Review the studio’s quote",
    agents: [
      ["Pricing", "Separates the cost of preparing the files from the license fee in Tide’s day 9 quote."],
      ["Buyer review", "After you approve terms, the buyer review reuses the checked scope and quote to skip two repeat questions."]
    ],
    approval: 2, task: "Approve the price and allowed use", action: "Approve terms",
    event: "You approved the itemized quote for 180 days of evaluation by the buyer alone."
  },
  {
    label: "Signature", day: "Day 44", icon: "pen", title: "Record the signed license",
    agents: [
      ["License tracker", "Keeps the approved quote, signed agreement and accepted delivery as three separate milestones."],
      ["Delivery planner", "Uses the list attached to the agreement to prepare five file checks."]
    ],
    task: "Confirm both parties signed outside Studio Scout", action: "Record signature",
    event: "Both parties signed outside the app. You recorded one license. No delivery was accepted yet."
  },
  {
    label: "Delivery", day: "Day 123", icon: "box", title: "Verify the delivery",
    agents: [
      ["File verifier", "Compares five sample files with the signed list. A changed file blocks acceptance."],
      ["Final review", "Checks for separate verification, legal review and technical sign-off before counting the delivery."]
    ],
    approval: 3, task: "Inspect the package before accepting it", action: "Accept delivery",
    event: "A verifier matched all five files. With the reviews on record, you gave the separate final approval."
  }
];

const routes = [
  ["Licensing desk", "Listed by Tide", "The studio’s own listing invites licensing inquiries. A reviewer still needs to approve the message."],
  ["Publisher", "Distribution only", "This publisher handles distribution. There’s no evidence it can discuss Tide’s code or artwork. Try the licensing desk."],
  ["Freelancer", "No referral consent", "A former artist knows the team, but neither side has opted in to an introduction. Try the licensing desk."],
  ["Direct", "Business contact", "Verify the identity of the studio and permission to discuss this title."],
  ["Inbound", "Seller request", "Match the inquiry to the title and the person who can decide."],
  ["Fund", "Portfolio team", "Look for a studio-approved introduction, without sharing portfolio data."],
  ["Adviser", "Studio representative", "Check the mandate and any fee conflicts."],
  ["Porting partner", "Port producer", "Separate the partner’s work from the original game."],
  ["QA partner", "QA producer", "Confirm the test records match the build before requesting any files."],
  ["Tools partner", "Technical producer", "Separate studio work from third-party tools."],
  ["Association", "Event or trade group", "Check opt-in permissions for this introduction."],
  ["Supplier", "Approved referral", "Verify that the studio requested the introduction."],
  ["Wind-down", "Current rights holder", "Confirm where title rights went after delisting."],
  ["Workshop", "Opt-in event", "Using an example in a workshop requires separate permission for follow-up."],
  ["Archive", "Release archivist", "Distinguish custody of files from licensing authority."]
];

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
  return { step: 0, completed: 0, route: 0, held: false, art: false, changed: false, check: "pending", log: [] };
}

let state = newCase();
const active = () => state.step === state.completed;
const accepted = () => state.completed === stages.length;

function timeline() {
  const items = stages.map((s, i) => {
    const done = i < state.completed;
    const current = i === state.step;
    return `<li class="${done ? "done" : ""}">
      <button data-step="${i}" ${current ? 'aria-current="step"' : ""}
        aria-label="${s.label}, ${s.day}${s.approval ? ", manual approval" : ""}, ${done ? "completed" : i === state.completed ? "in progress" : "preview"}">
        <span class="marker">${done ? icon("check") + '<span class="number">' + (i+1) + "</span>" : pixel(s.icon)}</span>
        <span class="step-name">${s.label}<small>${s.day}</small></span>
        ${s.approval ? '<span class="approval-dot" title="Manual approval">'+icon("person")+'</span>' : ""}
      </button></li>`;
  }).join("");
  $("#timeline").innerHTML = `<div class="timeline-top"><h2 class="label">Case timeline</h2><span>${state.completed} / 6</span></div>
    <ol>${items}</ol><div class="legend">${icon("person")} Manual approval</div>`;
}

function artifact(i, live) {
  switch (i) {
    case 0:
      return `<fieldset class="routes"><legend class="sr">Contact route</legend>${routes.slice(0, 3).map(([name, hint], n) =>
        `<label><input type="radio" name="route" value="${n}" ${state.route === n ? "checked" : ""} ${!live ? "disabled" : ""}>
          <span>${name}<small>${hint}</small></span></label>`).join("")}</fieldset>
        ${state.route ? notice(routes[state.route][2], "alert") : ""}`;
    case 1:
      return `<blockquote>“Could you estimate preparation separately without transferring files?”</blockquote>
        <p class="note">Tide’s desk invites licensing inquiries. Approval lets a person send the draft in this simulation.</p>`;
    case 2:
      return fileList("scope") + (state.art
        ? notice("The artist’s grant covers the original art for this evaluation. The reviewer confirms Tide can sign for all five items.", "check")
        : `<p class="note">The studio credits an outside artist. Check whether Tide can license that artwork.</p>`);
    case 3:
      return `<div class="figures"><div>Preparation<strong>$20</strong></div><div>License fee<strong>$80</strong></div><div>Total quote<strong>$100</strong></div></div>
        <p class="note">Illustrative USD amounts. Nonexclusive, buyer-only AI evaluation for 180 days. No training or redistribution.</p>`;
    case 4:
      return counts(true) + '<p class="note">The studio and buyer signed the agreed terms on day 44. Recording the signature leaves acceptance pending.</p>';
    case 5:
      return fileList("delivery") + checkMessage();
  }
}

function counts(atSignature = false) {
  return `<div class="figures"><div>Quotes<strong>${Number(state.completed >= 4)}</strong></div>
    <div>Signed licenses<strong>${Number(state.completed >= 5)}</strong></div>
    <div>Accepted deliveries<strong>${Number(!atSignature && accepted())}</strong></div></div>`;
}

function fileList(type) {
  return '<ul class="files">' + files.map(([kind, name]) => {
    const verified = state.check === "match" || state.check === "mismatch";
    const status = type === "scope" ? (kind === "art" && !state.art ? "alert" : "check")
      : !verified ? "file" : kind === "code" && state.changed ? "alert" : "check";
    const hint = {file:"Not checked", check:"Checked", alert:"Needs review"}[status];
    return `<li class="${status}">${icon(status)}${name}<span class="sr"> · ${hint}</span></li>`;
  }).join("") + "</ul>";
}

function notice(message, type) {
  return `<p class="notice ${type}">${icon(type)}<span>${message}</span></p>`;
}

function checkMessage() {
  switch (state.check) {
    case "match": return accepted() ? notice("All five files match. The final reviewer accepted this delivery.", "check") : notice("All five files match. The independent verifier, legal reviewer and technical reviewer have signed off in this case. Final approval is yours.", "check");
    case "mismatch": return notice("The source file changed. Only four files match. Acceptance is blocked until the original is restored, verified and approved again.", "alert");
    case "checking": return '<p class="note">Comparing file fingerprints…</p>';
    case "error": return notice("This browser could not verify the files. Open the HTTPS version in a browser that supports Web Crypto.", "alert");
    default: return '<p class="note">Act as the independent verifier. Your browser will compare five harmless text samples to their expected fingerprints.</p>';
  }
}

// Stage links permit a read-only preview. Only the active stage can change the case.
function canAdvance() {
  return active() && !state.held && !accepted() &&
    (state.step !== 0 || state.route === 0) &&
    (state.step !== 2 || state.art) &&
    (state.step !== 5 || (state.check === "match" && !state.changed));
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
    right = stage.approval ? button("hold", icon("pause") + "Hold", "hold", state.check === "checking") : "";
    if (i === 2 && !state.art) {
      right += button("proof", "Check art rights " + icon("arrow"), "primary");
    } else if (i === 5 && state.check !== "match") {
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
  return `<div class="topline"><span class="label">Day 123 · Case complete</span>${logButton()}</div>
    <h2 id="title"><span class="seal">${icon("check")}</span>Delivery accepted</h2>
    <p>Tide’s five files match the signed agreement. An independent verifier checked the package and a separate reviewer accepted it.</p>
    ${counts()}
    <div class="result">
      <strong>What the agents carried forward</strong>
      <p>One studio brief covered 15 routes. The buyer review skipped two questions already answered. All three approvals stayed with people.</p>
      ${button("learning", "How feedback changes the next search " + icon("chevron"), "quiet learn")}
      <p>If the source file changes, Studio Scout withdraws credit for the delivery. Try it with the sample package.</p>
    </div>
    <div class="actions">${button("change", icon("alert")+"Change source file", "quiet change")}${button("restart", "Run again " + icon("restart"), "primary")}</div>`;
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
      ? notice("You put this decision on hold. Nothing can advance until you resume the review and give approval.", "pause")
      : i > state.completed ? notice("Preview only. Continue from " + stages[state.completed].label + " to make this decision.", "lock")
      : "";
    workspace.innerHTML = `
      <div class="topline"><span class="label">Step 0${i+1} / 06 <span>·</span> ${s.day}${stateLabel}</span>${logButton()}</div>
      <h2 id="title">${s.title}</h2>
      <dl class="agents">${s.agents.map(([role, detail]) =>
        `<div><dt>${role}</dt><dd>${detail}</dd></div>`).join("")}</dl>
      <section class="decision" aria-labelledby="task">
        <div class="decision-head"><span class="badge ${s.approval ? 'approval' : ''}">${icon("person")}${s.approval ? "Approval " + s.approval + " of 3" : "Manual check"}</span>
        <h3 id="task">${s.task}</h3></div>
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
  state.log.push([stages[state.step].day, message]);
}

function showDetails(title, content) {
  $("#dialog-title").textContent = title;
  $("#dialog-body").innerHTML = content;
  dialog.showModal();
  dialog.scrollTop = 0;
}

function previewBrief() {
  showDetails("Buyer brief", `<p>Could an AI trace a bug report back to the code and artwork behind it? A buyer wants to test this using one release of <em>Clockwork Port</em>.</p>
    <dl class="sheet">
      <div><dt>Studio</dt><dd>Tide Fixture Ltd · fictional</dd></div>
      <div><dt>Requested files</dt><dd>Source code, original artwork and redacted chat, tickets and shared drive records.</dd></div>
      <div><dt>Permitted use</dt><dd>180 days of nonexclusive AI evaluation by the buyer alone. No training or redistribution.</dd></div>
      <div><dt>Success</dt><dd>Verified files and a separate final approval. A quote or signature alone earns no delivery credit.</dd></div>
    </dl><p class="note">This scripted demo uses sample amounts and invented evidence. You play several different reviewers. No real studio is involved.</p>
    ${button("close", "Back to case", "primary")}`);
}

async function verify() {
  if (state.check === "checking") return;
  const run = state;
  state.check = "checking";
  render(false);
  try {
    const results = await Promise.all(files.map(async ([kind, , expected]) => {
      const text = kind === "code" && run.changed ? "changed inert fixture" : "inert fictional " + kind;
      const data = new TextEncoder().encode(text);
      const hash = await crypto.subtle.digest("SHA-256", data);
      const actual = Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2,"0")).join("");
      return actual === expected;
    }));
    if (state !== run) return;
    state.check = results.every(Boolean) ? "match" : "mismatch";
    state.log.push([stages[5].day, state.changed
      ? "The changed source file failed verification. Delivery credit was withdrawn."
      : "An independent verifier matched all five file fingerprints against the signed list."]);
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
      showDetails("What the next search learns", `<p>One success counts toward the licensing desk’s record. It cannot prove the desk is the best route.</p>
        <p>In a separate rehearsal, three licensing desks led to the wrong rights holders. The planner flagged an earlier check of who could sign for that specific buyer request.</p>
        <p>When one studio opted out, the count fell below three and the suggestion disappeared. A person reviews proposed changes before using them.</p>
        <p class="note">This example shows the feedback rule. Your demo choices stay in this tab and never enter the real feedback system.</p>
        ${button("close", "Back to case", "primary")}`);
      return;
    case "routes":
      showDetails("15 routes, one studio", '<p>Each route uses the same brief. A reviewer checks the evidence and chooses one way to proceed.</p><dl class="sheet">' +
        routes.map(([name, , detail]) => `<div><dt>${name}</dt><dd>${detail}</dd></div>`).join("") + "</dl>");
      return;
    case "history":
      showDetails("Case log", '<p class="note">Scripted decisions in this browser session</p><dl class="sheet"><div><dt>Day 0</dt><dd>Scout found Tide’s listing. The planner checked 15 possible routes.</dd></div>' +
        state.log.map(([day, event]) => `<div><dt>${day}</dt><dd>${event}</dd></div>`).join("") + "</dl>");
      return;
    case "restart":
      if (!accepted() && (state.log.length || state.route)) {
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
      } else if (action === "hold" && stages[state.step].approval && state.check !== "checking") {
        state.held = true;
        log("You put " + stages[state.step].label.toLowerCase() + " on hold.");
      } else if (action === "proof" && state.step === 2) {
        state.art = true;
      } else if (action === "verify" && state.step === 5) {
        verify();
        return;
      } else if (action === "restore" && state.step === 5 && state.check === "mismatch") {
        state.changed = false;
        state.check = "pending";
        log("Original sample restored. Verification and approval must be repeated.");
      } else if (action === "advance" && canAdvance()) {
        log(stages[state.step].event);
        state.completed += 1;
        state.step = state.completed;
      } else {
        return;
      }
  }
  render(true);
}

document.addEventListener("click", event => {
  const target = event.target.closest("button");
  if (!target || target.disabled) return;
  if (target.hasAttribute("data-step")) {
    state.step = Number(target.dataset.step);
    render(true);
  } else if (target.dataset.action) {
    handle(target.dataset.action);
  }
});

workspace.addEventListener("change", event => {
  if (event.target.name !== "route" || !active() || state.step !== 0) return;
  state.route = Number(event.target.value);
  render(false);
  workspace.querySelector("input:checked").focus({preventScroll:true});
  $("#announcement").textContent = routes[state.route][2];
});

render(false);

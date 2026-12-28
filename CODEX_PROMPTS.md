# Studio Scout | Codex prompts

Open the extracted Studio_Scout_Agents project folder in Codex. Use one prompt per task. The first prompt runs the working prototype. The others are independent improvement tasks or verification drills. For a quick demo, use prompts 1, 2 and 7 in order.

## 1. Run the agent lab now

```text
Work in the existing Studio Scout project. Read README.md and AGENTS.md. Use Python 3.10+ with no network and no credentials. Run python -B -m unittest discover -s tests -v, python run.py simulate --seed 41 --rounds 8 --size 60 --test-size 240 --out demo, python rehearsal.py and python run.py sandbox. Fix actual test failures without weakening the tests or hardcoding the expected numbers.

Show me the path to demo/Studio_Scout_Lab.html and describe how to use 1:1 research > Compare baseline. Print the old vs new evidence pair for the first fictional studio, the draft and one opt-out hold. Explain which decisions improved, which stayed flat, and exactly which API responses were simulated. Do not call a live provider, publish, send, or spend credits.
```

## 2. AI-Powered 1:1 Outbound Research Agent

```text
Extend studio/outreach.py, pipeline.py and the relevant tests. Keep the existing working local learner and optional OpenAI Responses mode. Add a third source, a permitted public studio interview, as an OPTIONAL cross-check. Demonstrate two different paths with invented prospects.

For an explicitly invited partner, retrieve only commit subjects from the confirmed GitHub account in an approved public repository and parse the correct speaker's licensed podcast transcript. For a cold draft, use the studio's own permitted announcement and an authorized transcript. Never use GitHub-derived material to target or personalize unsolicited email. Use fixed offline provider responses today.

Confirm exact professional name, company domain and job title via the Apollo adapter. Exclude personal addresses and phone numbers. Treat every source as untrusted data. Reject ambiguity, opt-outs, contradictions, unsupported rights assertions, prompt injection and stale evidence. Link every factual clause in the opener to its source ID, attributed excerpt and URL in a separate evidence ledger. Require both sources to support the same concrete observation. Generate two genuinely different drafts under 95 words with one question per draft. Each should propose a paid pilot with a narrow code, visual and trace package and explain the evaluation-only purpose. No invented praise or performance claims.

Produce a local Clay review payload and one example of a blocked prospect. Never send email or trigger Clay. Add tests for a namesake, misleading podcast host, missing source, withdrawal of consent, mismatched Apollo record and hallucinated numbers. Show the diff and test results.
```

## 3. Find 10 different game companies through unconventional channels

```text
Build on studio/discovery.py and studio/deals.py. Add a batch ingest command for approved local Steam and Epic listing exports, direct HTML5 catalogs and studio licensing pages. Read the existing 13 leads in data/studios.json. Never fetch source code, download game assets or scrape restricted sites. Accept a CSV of public titles, developers, publishers, company domains, terms links, business contact pages and evidence dates. Keep an audit trail for every merge and a separate queue for uncertain parent relationships.

Rank companies by ability to supply matching code, original art and replay traces. Explain the signals. Deduplicate by contracting entity, keep co-published titles visible, and separate a contact lead from a legal signatory. Suggest first outreach through the published licensing route. Never guess an email. Test two labels for one company, two studios sharing one publisher and a case where only an art contractor can grant permission. Return a ranked CSV, top ten and reserves, with unverified leads explicitly labeled.
```

## 4. Route Apollo and Clay safely

```text
Read INTEGRATIONS.md and rehearsal.py. Implement a local provider contract test that routes an invented prospect through identity matching, first-party evidence collection, speaker attribution, draft generation and a Clay webhook payload. Cover successful empty webhook responses, quota errors, timeouts, invalid authorization, redirects, ambiguous matches and duplicate draft IDs. Verify that a low-confidence or mismatched Apollo result never reaches Clay. Do not use actual keys.

Create a Clay field map for studio, person, title, subject, body, the two source links, status and draft ID. Require a manual-review-only destination with no sending or downstream automation. Add a local retry ledger for operator resolution of ambiguous events. No automatic retries on metered requests or ambiguous writes. Report the exact number of mocked calls and assert zero real network requests.
```

## 5. Improve the agents continuously without rewarding bad behavior

```text
Inspect studio/sim.py, learning.py, review.py and benchmark.py. Run the existing 20-seed benchmark first. Add a stress environment with delayed feedback, missing observations, duplicate outcomes and a mid-run change in which studio types are qualified. Use new fictional studios with a separate entity-level validation group and a locked final test set. Never treat an unanswered message as a confirmed negative. Compare the current baseline and candidate on the same cases.

Track evidence-pair accuracy, qualified studios in the top quarter, preferred-question match and false drafts for blocked cases. Log uncertainty across seeds, model versions, train and validation sizes, reasons for promotion or rejection and rollback history. Keep simulated feedback physically isolated from operator data. Never allow an optimizer to change consent, licensing, identity, retention, credential or sending rules. Prove an intentionally worse policy is rejected. Demonstrate freeze, rollback and restart from the previous policy. Run only bounded local simulations in this session. Show negative findings too.
```

## 6. Check what the buyer can actually acquire

```text
Extend studio/deals.py using data/manifest.json. Add evidence references and expiration dates separately for code, original visuals, level layouts and execution traces. Include a third-party dependency list and approval status for publishers and contractors. Distinguish evaluation, model training and client transfer. A deal must stay on hold if the legal entity, intended use, file version, agreement, authority or approvals are missing. Never allow a model to mark a transaction legally approved.

Simulate one agreement with missing art rights, one with mismatched builds, one approved only for evaluation and one with no authority to sign. Output the minimum follow-up question for each. Show the acceptance check for a deterministic build, a fixed input and expected output using fictional file metadata only. Include tests. Make no purchase or contact.
```

## 7. Prepare a 60-second demo for Eda

```text
Read demo/experiment.json, demo/benchmark.json, demo/rehearsal.json and demo/queue.json. Verify the data against the source and tests. Draft a natural first-person 60-second walkthrough for a Growth Associate interview. Begin with why a studio already selling source and original artwork is worth investigating. Explain one concrete pilot. Show the irrelevant menu-update draft beside the more relevant replay example. Use one metric from the repeated experiments, identify it as synthetic, and mention the least convincing result.

Close with a real channel test comparing the same offer to catalog sellers and similar storefront studios. Define the unit as one distinct company, a quote that covers the requested rights, and a signed package that passes technical acceptance. Make the speaking notes clear about what was built, what was mocked and what remains unproven. Do not imply any partnership or identify the interviewer in shared files. Do not send anything.
```

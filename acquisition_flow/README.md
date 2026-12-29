# Studio Scout acquisition workflow

[Compare operator hours](run/Channels.html) · [Read the simulated study](STUDY.md) · [Inspect the review controls](../licensing_review/CONTROLS.md) · [See the test record](../RUN_REPORT.md)

**Use one case per contracting studio.** Research can identify many routes. Choose one permitted route, record each observed change once, and have people decide on the exact outreach, commercial terms and final result. This local workflow has no sender, purchase, signature, publication or file-transfer step. Its output cannot authorize a transaction.

## What the 30 records tell us

In the saved public study, 25 studios could be considered for research and five remain on hold. Running all 15 route checks produces 375 internal plans. The public records alone support **zero authorized outreach packets**. The bottleneck is obtaining current evidence of who controls a title, permission to approach them and the buyer's actual requirements. More routes do not answer those questions.

Two disposable command-line rehearsals used **38 and 39 operator inputs** for a porting partner with a public role or a studio invitation. The [test](../tests/test_flow_cli.py) counts 21 or 22 new field values, three case selections, four reviewer references, four time entries, three decisions and three packet confirmations. It assumes a previously reviewed lead, buyer brief, scope register and independent seller schedule. It excludes paths, commands, upstream evidence work and optional logs. The audit's approximately 144 entries included different preparation work. The counts cannot establish an observed time saving.

For a short offline rehearsal, run the following commands at the project root with Python 3.10 or later. The tests create disposable cases and inert files. The report needs a fresh output directory.

```sh
python3 -B -m unittest discover -s tests -p 'test_case_routes.py' -v
python3 -B -m unittest discover -s tests -p 'test_flow_cli.py' -v
python3 -B -m studio.licensing.channel_trial --out acquisition_flow/replay --seed 41 --runs 1000
```

## Command map

These are local templates. Replace uppercase placeholders with actual reviewed inputs only. Use fresh output paths. Never put simulated examples into `private/cases`. Keep reviews, reviewer references, source details, technical receipts and the suppression register private.

### 1. Start with research

```sh
python3 -B run.py scout --input licensing/run/study.json --profile studio-scope-v1 --out private/queue.json
python3 -B run.py channels --input private/queue.json --out private/channel-plans.json
```

The first command ranks the saved study against a provisional brief and gives the next checks. The second prepares the target role, evidence checks, suggested question, optional coaching and commercial and technical review steps for each route. Supply an optional reviewed operator report with `--coach-report FILE`. Study URLs are research leads. No file-level licensing verdict is generated at this stage.

For a different search, `python3 -B run.py discover ORIGIN TERM` writes dated query plans and empty offline hits under `private/discovery`. A reviewer may add candidates with a verified studio, game, cited sources and `reviewed` set to true. Pass the resulting file to `scout --input`. Search origins are `steam`, `epic`, `direct`, `code`, `upgrade`, `project`, `store`, `updates` and `archive`. A project edition or source release suggests a question about rights. No repository data belongs in an unsolicited approach.

### 2. Select one offer and route

| Offer | Required material | Term in days |
| --- | --- | ---: |
| `studio-scope-v1` | Code, art and redacted chat, tickets and drive records | 30–365 |
| `code-and-art-v1` | Source code and original visuals from one revision | 1–180 |
| `art-only-v1` | Original visuals | 1–180 |
| [`code-tickets-pilot-v1`](QA_PILOT.md) | Studio-owned code and redacted tickets from one approved snapshot | 30 |
| `code-only-v1` | Source code | 1–180 |
| `one-move-eval-v1` | Code, art, layout and trace from one revision | 90 |

All [profiles](../data/offers/) limit use to evaluation by the named recipient. The new profiles are provisional. The buyer has supplied no verified requirements or price band here. The studio profile excludes catalog and template inventory. For a brief limited to matching source and visuals, use `--profile code-and-art-v1` for both `scout` and `channels`. Keep work for a client separate from material the seller controls. Training, onward access, resale and third-party rights are outside these profiles.

| Route IDs | What a human must establish |
| --- | --- |
| `direct`, `desk` | A permitted business route, current entity and title. For a licensing desk, compare its standard terms with the buyer's scope. |
| `inbound`, `workshop`, `archive` | The studio's request and separate permission to follow up. Attendance or access alone is insufficient. |
| `publisher`, `fund`, `adviser`, `association`, `referral` | Mandate, both parties' opt-in, fees and conflicts. Confirm who can grant each right. |
| `port`, `qa`, `tools` | The same partner checks and a studio-approved introduction. Keep all client material with the authorized holder. |
| `wind_down` | A current rights holder or appointed representative for the title. Never approach former employees for files. |
| `freelancer` | Optional volunteered introduction with a documented gap, both opt-ins and conflict checks in the [referral register](../freelancer_channel/INTAKE.md). Helpers and independent creators have separate roles. |

Every case needs `route.permission_ref`. Private invitations require a title, an invitation reference and a plain brief. Public role routes require a reviewed official contact page. A timing signal beyond `now` needs its own reference. Signals cannot establish consent. Silence, distress and a decline never justify a second route.

### 3. Prepare one record

```sh
python3 -B run.py case new org-N --from-queue private/queue.json --row K --channel CHANNEL --brief BRIEF --studio-register REGISTER
python3 -B run.py case status org-N
python3 -B run.py case status --all
python3 -B run.py case attach org-N --coach REPORT
python3 -B run.py case sync org-N
```

Rows start at 1. The default is `direct` with signal `now`. The queue supplies the offer unless explicitly selected. Optional attachments on creation or later are `--brief`, `--studio-register`, `--referrals`, `--coach` and `--schedule`. Each attachment is one reviewed JSON object. Reattach updated evidence explicitly. The case retains snapshots, so edits to an external file alone cannot update a case. Coaching imports only topic names and aggregate counts.

Edit **`private/cases/org-N/opportunity.json`**. Nulls mean unknown. Enter verified fields and opaque references for this specific recipient, title and studio. Reuse a confirmed buyer request, recipient, the buyer role, use, access and duration from the [buyer brief specification](../licensing_review/CONTROLS.md). The [studio register](../licensing/SCOPE.md) uses the same group and title. Its original-art inventory can now be counted independently. Early contact, reply, decline and opt-out events are supported. A mixed register can be reported with exclusions, while importing a case requires a clean register. An explicit studio veto takes effect even when the import stops.

Tier C uses a plain brief. Tier B adds a reviewed studio announcement. Tier A retains the two-source personalized approach with attribution and permission checks. Review `case status` for missing fields and the next action. `case sync` derives the stage files. Checkpoints and verification also sync. Never hand-edit the derived files.

### 4. Review the three decisions separately

```sh
python3 -B run.py checkpoint org-N --stage STAGE
python3 -B run.py checkpoint org-N --stage STAGE --decision DECISION --reviewer reviewer-N --minutes MINUTES --confirm FINGERPRINT
```

Read the exact `preview.json` before each decision. Choices are `approve`, `revise`, `reject` and `revoke`. Changed evidence requires reinspection. A revocation uses the latest approved fingerprint in `reviews.json`. No approval sends anything.

1. **Outreach** uses `--stage outreach`. Resolve the identity, route, suppression, buyer brief, evidence and title first. A specific human must approve the packet. After an actual human contact outside this system, record `contacted_on` and `manual_contact_ref` in `terms`. Add `replied_on` only when observed.
2. **Commercial review** uses `--stage terms`. For a qualified quote, record the date, quote and entity references, amount in minor units, uppercase currency, pricing model and exclusivity. For the studio profile attach the updated register with dated `scope_confirmed` before the quote. Its review reference supplies `commercial_ref`. The buyer brief supplies uses and term. A second reviewer decides. An unquoted decline needs no invented price.
3. **Final review** uses `--stage final`. Record the observed date, reason and outcome reference. Keep open events unresolved. Add the actual signature date and legal reference only for an executed agreement. Attach the independent grant schedule, provide the technical review reference and check the local payload as below. A proposed acceptance needs `accepted_on` and independent final approval. The terms reviewer, verifier and final approver must have distinct IDs. No signature, file check or quoted price alone counts as an accepted delivery.

```sh
python3 -B run.py case attach org-N --schedule SCHEDULE
python3 -B run.py verify-package org-N --path DELIVERY --reviewer reviewer-N --minutes MINUTES
python3 -B run.py checkpoint org-N --stage final
```

A signed case can use `reason` set to `open` while technical review is pending. Use `accepted` only for a documented decision. The [local checker](../studio/package_check.py) streams files without executing them. **Asserted** records a claim. **Hashed** records a match to the exact schedule and approved terms. It cannot prove ownership, successful reproduction, contents or quality. Reviewer IDs are locally recorded and unauthenticated. Require independent human checks and controlled storage. The workflow never grants legal clearance.

### 5. Measure work, stop when required and review feedback

```sh
python3 -B run.py case log org-N --task TASK --minutes MINUTES
python3 -B run.py funnel
python3 -B run.py lessons
```

**On a studio withdrawal, run `python3 -B run.py case opt-out org-N` immediately.** The local register keeps digests of known aliases, legal entities, studio names, domains and recipient references across cases and routes. An unknown alias still needs manual reconciliation. Keep this register when moving cases.

When an introducer withdraws, attach the updated reviewed referral register. The introducer's refusal follows that reference across mandates. It does not opt out unrelated studios. If a permission import fails, `recheck` identifies the register to review and reattach before the case can proceed. An earlier snapshot cannot restore a withdrawn permission.

Use actual elapsed minutes for every review, including rework. Log other nonoverlapping work once under `sourcing`, `screen`, `check`, `introduction`, `approach`, `discussion`, `coverage`, `quote`, `signature`, `delivery`, `verification` or `other`. Include unsuccessful attempts. Aggregate review time from an imported register may overlap with this log and is never added automatically. Log any upstream time missing from the case. The program can detect absent entries and untimed decisions, but cannot detect every omitted task.

The funnel reports totals and 60, 180 and 365 day snapshots, acceptance per 100 contacted and assigned, stage intervals, median lags, quote bands and logged labor by channel, discovery origin, signal, evidence tier and profile. Rates with no applicable denominator are undefined. Intervals are proportions. Check coverage and the problems list before comparison. Current open cases have unequal follow-up. A failed report returns a nonzero exit and preserves usable rows.

`lessons` recomputes proposals using current decisions. Resolved, checked packages can supply delivery labels. Withdrawals, changed files, revocations and expired feedback permissions remove affected labels from the next replay. A role-only brief supplies no evidence-pair label. The learner uses a studio-level split in memory. Never copy case events to the historical watcher. The system cannot activate these proposals or update channel assumptions on its own. Use the [reviewed planning input format](STUDY.md) to compare a scenario with supported measurements.

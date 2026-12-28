# Human review and learning

The [review desk](run/Evidence_Lab.html) is an inert practice exercise. This guide covers the separate local operator workflow. The application cannot send email, sign agreements, give legal clearance, purchase files or release funds. The older Clay command only stages material in a separate manual-review table with automation disabled. The new workflow has no Clay handoff or live switch.

## Start a case only for authorized activity

Keep each case under `private/cases/org-N/`, using one stable company identifier per contracting group. The operator pipeline does not ingest the synthetic lab results. Use local UTF-8 JSON files. Use opaque document references instead of embedding credentials, email addresses or contract text in the experiment fields.

| File | Required content |
| --- | --- |
| `case.json` | Exactly the fields listed below. |
| `coach.json` | A current operator [coach report](../coach/README.md) with a reviewed growth blocker. No raw transcripts. |
| `prospect.json` | Existing [business or invited prospect format](../INTEGRATIONS.md), including locally verified source records. Add the same `recipient_ref` as the case, explicit `suppressed: false`, `contact_reviewed: true` and the legal entity for any signed outcome. |
| `shortlist.json` | Required only for targeting tests. Supply at least two comparable, distinct, eligible candidates in scout format. Include the domain, title, verified contact route and dated citations. Each source has a `label`, `url` and `reviewed_on`, or a company-level `evidence_date` in YYYY-MM-DD format. The proposed recipient must match the top-ranked company, game and domain. |
| `terms.json` | Add after a person has handled the actual contact. See step 2. |
| `outcome.json` | Add at day 60 for final human review. See step 3. |
| `manifest.json` | Required for a signed outcome. Use the [file-level schedule](../DEALS.md) for the same legal entity, title and build, with `simulation` explicitly false. |

The exact `case.json` keys are `namespace` set to `operator`, `group` matching the folder name, `match` in the form `pair-N`, a positive integer `wave`, `mode` of `business` or `partner`, a nonpersonal `recipient_ref`, `agent`, `candidate` and `arm`. Use the same candidate in both arms of a matched pair. Assign distinct comparable companies to `standard` and `guided` before looking at outcomes. Do not try alternatives on the same recipient.

| Agent | Standard action | Candidate choices |
| --- | --- | --- |
| targeting | base | light, medium, strong |
| evidence | base | light, medium, strong |
| approach | base | specific, inventory |
| coach | ask | show |

The three evidence strengths are 20%, 45% and 70%. The new comparison holds other actions at their defaults and uses fixed baseline weights. The original numeric learners are separate. A topic change is a new comparison. Keep the same offer and human review standards across the arms.

## Three checkpoints

Run from the project root. Replace the group, reviewer and fingerprint with the actual values. The following are command templates only.

~~~sh
python3 -B run.py checkpoint org-N
python3 -B run.py checkpoint org-N --stage outreach --decision approve --reviewer reviewer-N --confirm FINGERPRINT
~~~

1. **Outreach.** Inspect `preview.json` alongside the current prospect, approved recipient mapping, cited sources, subject, complete body, rehearsal and scope. Check suppression and authority outside the optimizer. The status command returns a fingerprint for the current stage. A person must explicitly approve that exact version. A preview is never evidence of approval. Any subsequent communication remains a human action outside Studio Scout. No mailbox is connected here.
2. **Commercial review.** Add `terms.json` with exactly `offer` set to `one-move-eval-v1`, `manual_contact_ref`, `applied_action`, `reply_day`, `qualified_quote_day`, `quote_ref`, `commercial_ref` and `entity_ref`. Record the action actually taken. An untested suggestion receives no credit. Missing days are null. Without a qualified quote the last three references must be null. Check fee scope, intended use, entity and exclusions against the source documents. For a negative outcome a reviewer confirms the record only. Repeat the inspection command and use `--stage terms` with its new fingerprint. No agreement can be executed by this tool.
3. **Final outcome.** Supply `outcome.json` with exactly `age_days` set to 60, `signed_day`, `accepted_day`, `reason`, `outcome_ref`, `legal_ref`, `technical_ref` and `revision`. Use [publisher stage and reason codes](../publisher/README.md). Without a signature the last three fields are null. A signed delivery needs human legal and technical references. A successful record also needs an evaluation-only schedule, matching revisions, current grants, a human-verified signature and a separately recorded acceptance. Inspect the replay result and each file against the agreement. Use `--stage final` and the current fingerprint to confirm the evidence. Approval records the decision about an already observed outcome. It cannot authorize transfer or payment.

At any open stage use `reject` or `revise` in place of `approve` to stop and record a decision. Reinspect the revised inputs before any subsequent approval. To withdraw a prior approval, inspect it with `--stage outreach`, `--stage terms` or `--stage final` and use `--decision revoke` with that fingerprint. A prior-stage change invalidates the downstream decisions. Suppression always takes priority. If a stale review, opt-out or expired grant blocks a case, keep it out of the workflow and resolve it with the human owner.

The automatically written `reviews.json` is a local history. Reviewer IDs are local attestations. This prototype does not authenticate the reviewer or protect against someone rewriting the entire folder. Before production, put records behind the organization’s authenticated access controls, use an immutable audit log, and verify delivery references against the approved recipient and message. Keep permissions, suppression and legal checks external to the learner.

## Learn from completed cases

~~~sh
python3 -B run.py lessons
~~~

The command rebuilds a shadow policy from current operator records. It rechecks approvals, separates topics and outreach modes, and credits only the assigned agent and actual choice. Duplicate recipient, studio or entity references stop evaluation. Unresolved cases, withdrawn approvals and human vetoes do not become losses. A reviewed, confirmed failure remains negative feedback. A quote or signature alone cannot earn a success.

**Proposals** use an upper confidence bound to suggest which action deserves more observations. **Comparisons** use the existing two-wave publisher gate. At least ten complete pairs per wave, a lead that survives unknowns and a two-sided confirmation sign test at or below 0.05 are required. An incomplete review blocks promotion. Corrections or new waves can withdraw a recommendation. A person decides whether to assign a proposed action in a future case. Nothing automatically updates an outreach campaign or schedules a job.

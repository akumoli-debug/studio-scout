# Using one reviewed preparation register

[Overlap design](DESIGN.md) · [Duplication audit](AUDIT.md) · [Buyer field protocol](../buyer_lab/FIELD.md) · [Planner](../studio/reuse_tasks.py) · [Local register](../studio/reuse_field.py)

This is a prospective procedure for a separately approved field study. All commands here are templates. No real case was enrolled by this work. The register tracks preparation within one active case. It cannot contact the studio, issue a quote, make a purchase, approve terms, clear rights, verify delivery or activate a policy. Those human decisions and all underlying checks remain separate.

## Enroll before any work

An independent study owner freezes the cohort, eligibility, approved buyer brief, baseline and comparison assignments, follow-up window, screening log and complete cost method before seeing responses. Run the existing [buyer enrollment](../buyer_lab/FIELD.md). Use whole 30-profile batches for an empty-batch endpoint. Never infer it by pooling unrelated individual assignments.

Compare the prior full three-task process to the same process with the preparation register. Keep the prior arm unchanged. Only a prospectively designated full-task assignment can enter the reuse protocol. Use a common reviewed study reference within each reuse cohort. Complete every eligible enrollment in a designated reuse batch before any contact. Keep screening holds out of all preparation. Do not selectively enroll likely successes, relabel skipped cases, or mix reuse with the previous study when analyzing results.

After outreach review and assignment, before any contact, concern receipt, price discussion or observed outcome, run the following for each designated case. Substitute actual local IDs and a controlled, nonpersonal study reference.

```sh
python3 -B -m studio.reuse_field enroll org-N --reviewer reviewer-N --ref study-N
```

This creates one private `preparation.json` index bound to the original assignment. The registration is single-use. Continue logging the buyer's actual stated concern through the existing buyer workflow. A concern is not a confirmed objection. Never infer it from a failure.

## Check existing work first

After a verified reply and current authority review, identify the exact proposed build with an independently maintained, stable `revision-N`. The operator must check that mapping because a pre-signature opportunity has no authoritative build revision field. Defer work on alternative examples until fit is established. Recheck all protected conditions each time.

```sh
python3 -B -m studio.reuse_field plan org-N scope revision-N --template prep-N
```

| Stage | When to check | Reusable preparation | One possible addition |
| --- | --- | --- | --- |
| `scope` | After verified fit, before scope confirmation | The buyer's approved checklist with a pass and a near miss for the same revision | A missing boundary test or invented input |
| `quote` | After confirmed scope and before any quote | The exact retrieval, license, trigger and cap worksheet | One open exception or payment on termination |
| `buyer` | After a qualified quote and current terms approval, before a buyer decision | The matching evidence comparison for the buyer's stated concern | One missing comparison, evidence reference or action owner |

The first plan returns `review_coverage`, an ordered list of checks and a partially filled `template`. The optional `--template prep-N` saves it privately in the same case folder as `prep-N.json` and refuses to overwrite an existing file. Omit the option for a read-only plan. Verify the underlying material in the controlled review system. Complete the saved form before recording the decision. Do not put identities, messages, documents, source code or studio files into the receipt.

- Preserve the supplied group, stage, revision, snapshot, date and event kind. The snapshot covers the current opportunity, buyer request, counterparty, title, assignment, concern, reviews and task definitions. An updated quote or changed revision needs fresh evidence.
- Enter `reviewer-N` and a distinct `work-N` source reference in `reviewer` and `source_ref`. This reference must lead to the actual dated human check. Set `reviewed` and `fit_confirmed` to true only after the checks. At quote, verify and record `scope_confirmed` too. If there is a linked scope register, its confirmed event must already exist.
- In `covered`, list only task keys supported by a current reviewed artifact. In `gaps`, list only task keys with evidence of a still-open question. Both are arrays. Exclude unknowns from both. Never use a missing right, forbidden use, unapproved payment or other mandatory hold as a gap to work around.
- Record the actual time for this review once in the existing case activity log. The plan identifies the activity task. Use `coverage` for scope, `quote` for quote work and `other` for the decision packet. Include coordination and failed effort. Never copy time estimates from the simulation or duplicate time already counted at a checkpoint.

```sh
python3 -B run.py case log org-N --task coverage --minutes MINUTES
python3 -B -m studio.reuse_field record org-N scope revision-N prep-N --line LINE
```

Use the `line` number returned by `case log` for `LINE`. It points to the existing entry in the case's `activity.json`. The receipt and entry must represent today's actual work. Each activity, receipt and work reference is used once. A missing, modified, foreign or conflicting recorded receipt blocks reuse. The program never opens attachments or executes an external instruction.

## Act on one result

- `prepare` requests the original task when coverage lacks evidence. If the primary task is covered, the planner selects at most one explicitly documented open question in the fixed order. Complete only that task, then record its actual time and a new `prep-N.json` receipt using the returned completion template. Preserve the specified covered step and leave gaps empty. No later retry is scheduled.
- `reuse` means the primary preparation is documented and no additional task was selected. No license, fee, permission or approval is reused.
- `completed` and `already_recorded` prevent preparing the same step again. The latter refers to the original buyer workflow's use receipt.
- Stop immediately on a veto, withdrawal, refusal, missing approval, unverified authority or changed evidence. Never alter a prior receipt to restore a favorable result. Reconcile discrepancies under the controlled review procedure.

Use the original `studio.buyer_field used` command only when the assigned buyer task was actually used at the appropriate milestone. A lookup, alternate question or preparation receipt alone does not establish use. The preparation register never writes that receipt.

## Measure actual effort

```sh
python3 -B -m studio.reuse_field report org-N
python3 -B -m studio.buyer_field report
python3 -B -m unittest discover -s tests -p test_reuse_field.py -v
```

The first report is the subset of case minutes linked to these preparation receipts. It returns counts and minutes by stage, with no estimated savings. The original case time ledger already includes those minutes. Do not add them twice. Include all ordinary operational work and unsuccessful cases in cohort totals. Evaluate labor per screened batch and per accepted delivery at the same horizon, along with the empty share, pending outcomes and missing effort. Compare against the preregistered prior full-task arm and disclose incomplete results.

A local digest checks consistency. It cannot authenticate a reviewer, verify an underlying external document, establish accurate elapsed time or prove an unresolved item was genuinely new. Oversight, setup, evidence handling and manual logging may offset modeled savings. The rehearsal tests only local behavior on invented records in isolated folders.

The buyer report splits cohorts by `reuse_study`. A null value denotes the original study. `coverage_checks` counts reviewed coverage decisions. `prior_work_reused` includes a documented primary task even if it led to one additional question. `gap_tasks_proposed` counts proposed additions. `gap_tasks_completed` counts those with a completion receipt. `preparation_minutes` is a subset of `logged_minutes`. Invalid or missing recorded evidence withholds the case. A mature batch with mixed study IDs, a mixture of enrolled and unenrolled members, or missing members cannot supply a point estimate. Review the independent prospective screening log before making any comparison.

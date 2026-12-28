# Verifying preparation and handing off unresolved issues

This optional study mode runs locally. Use it only in a separately authorized prospective trial. Its commands cannot send a message, change an offer, clear rights, approve a purchase, sign, release data or accept delivery. The original [case and approval controls](../acquisition_flow/README.md) and [buyer protocol](../buyer_lab/FIELD.md) remain in force.

## Enroll before responses

An independent study owner should freeze assignments, the screening log, title, buyer request, follow-up window, issue register and time method first. Assign whole 30-profile batches prospectively when measuring empty batches. Keep the five holds from the offline exercise out of any outreach. Do not transfer the exercise's labels or artificial outcomes to a real study.

After manual outreach review and assignment to the full three-task arm, enroll every designated case before contact, quote, concern or outcome. Commands below use placeholders. Replace N with the appropriate local numeric ID each time.

```sh
python3 -B -m studio.reuse_field enroll org-N --reviewer reviewer-N --ref study-N --verify-coverage
```

Run the prior [reuse protocol](../reuse_lab/FIELD.md) without this flag for the historical comparison arm. The protocol is fixed at enrollment. Reports distinguish `verified-v1/study-N` from `study-N` even if the same study number is used. A mixed or incomplete mature batch cannot provide a point estimate. Keep an external preregistered roster since per-case enrollment cannot detect an omitted batch.

## Check only the current stage

Use the same reviewed `revision-N` across all relevant stages of one case. The title, offer, actual build revision, legal counterparty and evidence must be checked in the controlled review system. Operators assign stable `issue-N` identifiers to the underlying questions in that system. Different wording or ownership of the same issue takes the same ID. Keep personal details, commercial documents and game files out of the local preparation forms.

| Stage | When | Evidence the owner indexes | Activity task |
| --- | --- | --- | --- |
| `scope` | After current authority, reply and fit checks, before confirming scope | Passing test and near miss on the same revision | `coverage` |
| `quote` | After scope confirmation and before a quote | Retrieval and license amounts, triggers and exposure limit | `quote` |
| `buyer` | After terms approval and a qualified quote, before a decision | Comparison for the buyer's stated need and decision owner | `other` |

Stop on a refusal, opt-out, expired authority, missing grant, security veto, forbidden use or unapproved cost. An unresolved mandatory review is never an optional work item.

### If there is existing evidence

1. The source owner requests a case-local checklist. This prefills the date, case, stage, revision and current snapshot and refuses to overwrite an existing file.

```sh
python3 -B -m studio.reuse_field plan org-N scope revision-N --worksheet work-N
```

2. In that case's `work-N.json`, enter the owner's `reviewer-N`, the `primary` issue ID and the two required `evidence-N` references to reviewed items. For each proposed optional question, enter the underlying `issue-N` only if the question is documented and still open. Otherwise leave it null. Check `prior_issues` in the plan for assignments already made. Set `reviewed` to true only after verifying the source.
3. A different reviewer generates a private receipt for the exact checklist. Use the same `work-N` and a fresh `prep-N`.

```sh
python3 -B -m studio.reuse_field plan org-N scope revision-N --source work-N --template prep-N
```

4. Inspect the evidence in the controlled system independently. Confirm both the material and the mapping of questions to issue IDs. Preserve the fingerprint and primary ID. Choose `decision` equal to `confirm` only if the preparation is complete and correct. Leave `covered` and `gaps` empty in the check receipt. The program derives them from the checked worksheet. Enter the independent reviewer ID and explicitly verify `reviewed`, `fit_confirmed` and any required `scope_confirmed` flag.

A source must match the case, snapshot, revision, stage and review date. A changed worksheet invalidates its confirmation, and a missing or altered confirmed source withholds the case. Do not edit a completed receipt or manufacture another issue ID to bypass a hold.

### If coverage is missing or uncertain

Skip the worksheet and second reviewer when preparing the original task. Generate a fresh form, fill in `primary`, `reviewer` and a distinct `work-N` source reference. Complete the same review and fit flags, leave `covered` and `gaps` empty, and choose one of the following decisions.

```sh
python3 -B -m studio.reuse_field plan org-N scope revision-N --template prep-N
```

- `prepare` assigns the original task and requires a later completion receipt.
- `prepared` records a completed original task and its lookup together on one receipt and one time entry. Use this only after actually performing the work. It earns no reuse credit.

A reviewer who doubts a proposed match can also use `prepare` in the proposed receipt. This keeps a count of rejected candidates. A rejected or uncertain match cannot generate an optional question. An invalid or stale unconfirmed worksheet can be left unused. Recheck the current case before any new preparation. Use a fresh work reference for completed work. An existing checklist or its fingerprint cannot be relabeled as a new completion.

## Log once and follow the result

Record actual person-minutes, including both reviewers, lookup, coordination and unsuccessful effort. Do not charge time already logged in another activity or at a checkpoint. Use the correct activity task above and pass the returned one-based `line` to the preparation record.

```sh
python3 -B run.py case log org-N --task coverage --minutes MINUTES
python3 -B -m studio.reuse_field record org-N scope revision-N prep-N --line LINE
```

The [selector](../studio/reuse_tasks.py) excludes questions tied to the current primary issue or a prior assignment in this case and revision. A proposed but unfinished question remains assigned to its original owner. If both questions repeat existing work, the plan stops at `reuse`. If only the first repeats, the second can be prepared. A changed revision requires fresh evidence.

For a `prepare` result, perform the one named task. Use `plan --template` with a fresh receipt ID, keeping the specified covered item. Record the review, distinct work reference and actual time as above. After `completed` or `reuse`, separately log actual use through the [buyer protocol](../buyer_lab/FIELD.md). A use receipt is blocked until current preparation is complete and is bound to the exact study and stage entries. A preparation receipt does not prove use.

## What to measure

```sh
python3 -B -m studio.reuse_field report org-N
python3 -B -m studio.buyer_field report
python3 -B -m unittest discover -s tests -p test_blocker_field.py -v
```

Review `confirmed_matches`, `rejected_candidates`, `primary_required`, `combined_primary`, `shared_blockers_skipped`, proposed and completed gaps and the workload in full batches. The skipped counter counts candidate questions, including two different formulations of one prior issue. `confirmation_minutes` covers the successful check receipts, including the source owner's effort logged on those receipts. It is part of `preparation_minutes`, already included in `logged_minutes`. All time should stay in the denominator, including unsuccessful reviews.

Independently sample confirmed and rejected matches, copied source records, aliasing of issue IDs and the time required for recordkeeping. Local digests bind the exact structured checklist. They cannot authenticate reviewers, establish the truth of external references, detect synonymous issues with different IDs or prove the accuracy of time logs. Those limitations make a separately supervised pilot necessary before claiming a real improvement.

**Measure overhead from the first screened case.** In the [paired simulation](run/plans.csv), the combined workflow saved 12.37–15.60 minutes per 30-profile batch across the five pooled scenarios. An extra 30–37 seconds per eligible profile beyond modeled costs would consume that advantage. Include intake, independent reviewer coordination, form completion, deduplication, corrections, missed matches and abandoned work. Verify the time saved per screened batch even if hours per accepted delivery improve.

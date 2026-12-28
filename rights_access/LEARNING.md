# Learning from reviewed cases

[Study and limits](README.md) · [Acquisition commands](../acquisition_flow/README.md) · [Independent reviews](../licensing_review/CONTROLS.md)

This is a local, opt-in operator workflow. Reading the dashboard never adds a label. No transfer, email, signature, payment, clearance, model deployment or background service is enabled. A human remains responsible for the underlying documents and observations. Local reviewer IDs and references are unauthenticated.

## 1. Assign the question before observing the result

Use a fresh `org-N` for one confirmed contracting group. The opportunity retains the source and contact channel separately from the verification method. The examples below are templates for future authorized cases. Substitute reviewed private files, one-based row K and actual reviewer IDs. Never use invented outcomes in operator folders.

```sh
python3 -B run.py case new org-N --from-queue QUEUE --row K --profile code-and-art-v1 --brief BRIEF --channel desk --method desk --approach narrow
python3 -B run.py case status org-N
```

- `--channel` specifies the permitted path for an introduction. All [15 acquisition routes](../acquisition_flow/README.md) remain available. For a freelancer introduction, require the separately reviewed register, both opt-ins, a documented gap and the conflict checks.
- `--method` enrolls the case in the authority workflow. Choose `direct`, `desk`, `publisher`, `partner`, `inbound` or `archive`. Each has a separate [review task](../studio/authority.py). An existing untracked case stays outside this study.
- `--approach` uses `standard` by default. `narrow` tests the same required scope on one revision, lists exclusions and separates preparation costs. This sets a task in the review packet. It cannot change the draft or make a commitment.
- Enter a current `prospect.feedback_until` ISO date in the opportunity **only if permission for feedback use exists**, before approving outreach. Missing or expired permission excludes the tracked case from learning. It can still be reviewed. Contact permission and permission to learn are separate.

The assignment is bound to the initial review. Changing the method or commercial approach after seeing the response cannot enroll or relabel the case. The local files cannot protect against deliberate replacement by a person with full filesystem control.

## 2. Check authority before the first qualified quote

Resolve the contact basis, eligibility and title in the opportunity. Keep the manual outreach decision, even if a professional has offered an introduction. Only record real, separately authorized contact and response dates. New cases can use this local scaffold to avoid retyping the identities, offer, permission and buyer brief.

```sh
python3 -B run.py case authority-form org-N
python3 -B run.py case attach org-N --authority REVIEWED_FILE
python3 -B run.py case status org-N
```

The first command saves a private, unreviewed JSON form and prints its path. It makes no decision. Use the actual reviewer, date, review reference and independently inspected documents. Only that reviewer can substantiate `reviewed` as true.

| Review result | Required evidence |
| --- | --- |
| `verified` | Set `role` to `holder` or `mandate`. Identify `title_ref` as `title-N`, the signatory, a distinct evidence reference for each requested kind, and a written mandate for a representative. Set `reason` to null. |
| `unverified` | Document a confirmed `wrong_holder`, `split_rights`, `no_mandate`, `missing_rights` or `wrong_title`. Clear holder-role fields, including the title reference in this negative review, and use an empty rights object. Record the final reason as `authority` if the case closes. |
| `declined` | Requires a dated response and `reason` set to `declined`. Clear positive evidence fields as above. Preserve the refusal and stop. |
| Pending | Leave the attachment absent when the answer is unknown. Do not interpret silence as a rights failure. |

The access reviewer must differ from both the outreach and commercial reviewers. Recheck the exact title, entity, authorized recipient, permission, proposed use and individual rights. A first quote requires positive evidence by its date. At initial terms approval the review may be at most 90 days old. Corrections invalidate the previous terms review. An unchanged historical approval keeps its review clock. On withdrawal immediately use `python3 -B run.py case opt-out org-N`. A later register update alone cannot undo that veto.

Use [the same three decisions and package check](../licensing_review/CONTROLS.md). The review sequence distinguishes a verified contact, quote, signed schedule, matching files and final acceptance. For a tracked case the access milestone needs a reply and reviewed proof. When a quote has been entered before that review, the funnel shows it under `asserted_quotes`. Only a current local hash check plus independent final acceptance can earn positive delivery credit. Hashes establish byte matches only.

## 3. Rebuild the feedback loop

```sh
python3 -B run.py funnel
python3 -B run.py lessons
python3 -B run.py channels --input QUEUE --profile code-and-art-v1 --brief BRIEF --out NEW_PLAN_FILE
```

Use an optional reviewed coaching aggregate with `--coach-report FILE`. Run the channel command with the **same reviewed brief** to see method and commercial recommendations for that exact request. Rebuild plans before relying on them. Historical files are snapshots.

1. **Evidence and targeting** use independently reviewed authority results. A confirmed wrong party or missing mandate can inform the next verification checklist. A name without a reply stays pending.
2. **Approach, coaching, commercial and technical review** use the kind of obstacle recorded. Three matching confirmed blockers in the same buyer, offer and channel produce an additional human check for that channel. A build failure requires verified package evidence. The matching plan shows `current_checks` and `operator_feedback`. Suggestions cannot initiate a retry or change eligibility.
3. **Outcome comparison** separates documented access from final acceptance. It compares one method against direct verification with the approach held fixed, or narrow against standard terms with the method held fixed. It uses the exact buyer brief, product and contact channel. The report shows reviewed and pending counts, a smoothed mean using a uniform Beta prior, and a Wilson 95% interval on observed outcomes. Open cases do not become losses.
4. **Candidate testing** splits the distinct assignment dates into earlier and later blocks. A comparison requires at least 12 resolved studios per arm in each block, no pending outcomes for that metric and nonoverlapping intervals in the same direction in both blocks. This conservative prototype rule proposes a new human-reviewed test, or retains the control. Sparse or reversing evidence yields no winner. This is an observational screen. The time split does not remove selection bias, establish causality or guarantee replication.
5. **Withdrawal and reversal** trigger recomputation when these commands next run. Duplicate identities, revoked reviews, altered files, expired feedback permission and suppressed cases cannot contribute affected labels. A partially invalid report blocks carrying new recommendations into a channel plan. Resolve the named problems, then replay. The loop never installs a proposed policy.

For a future comparison, assign methods only among equally permissible paths, vary one decision at a time and set the measurement dates before any contact. Track attempts, review time, nonresponse, confirmed access, qualified quotes, signatures and accepted deliveries. An access gain alone is insufficient to select a commercial approach. The historical 30 provide no operator labels.

## Rehearse without writing operator records

```sh
python3 -B -m unittest discover -s tests -p test_authority.py -v
python3 -B -m unittest discover -s tests -p test_access_learning.py -v
```

These tests use temporary directories or in-memory data. They include changed evidence, conflicting reviewers, missing permission, a verified yet unanswered route, a delayed package, opt-outs, negative outcomes, time-separated comparisons and a reversed result. The operator evidence and learner are implemented in [authority.py](../studio/authority.py) and [access_learning.py](../studio/access_learning.py).

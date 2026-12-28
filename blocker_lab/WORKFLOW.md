# Can the acquisition workflow run from first signal to final review?

**Yes, in an isolated offline rehearsal.** All 15 routes passed the same tracked case through the new coverage controls, approvals, local package verification, feedback and withdrawal. The positive outcomes were scripted to exercise each handoff. They provide no estimate of the chance that a real studio would license anything.

The [integration tests](../tests/test_growth_workflow.py) use disposable case directories, invented calls, an invented buyer brief and inert text files. They block network connections, live discovery, hosted or local model calls, subprocesses and connector exports. Fixture records mimic the operator schema only inside those directories. The 30 saved public studio profiles remain research inputs for the separate simulation. No actual studio entered these cases.

## What passed

| Step | Evidence from the rehearsal | Human responsibility that remains |
| --- | --- | --- |
| Call coach | Local rules classified two invented prospect statements, one about budget and one about separating material. Only aggregate topic counts entered the case. | Obtain consent, redact, review the classification and distinguish seller concerns from buyer concerns. |
| Targeting and evidence | The scout built a queue. The planner produced a coaching score preview and evidence support for the selected route. | Check current facts, identity, provenance, mandate and permission. Research priority cannot establish any of these. |
| Approach | The budget question narrowed to preparation costs without file transfer. Each brief retained its channel and was ineligible for automatic contact. | Confirm the wording and review the exact outreach packet. There is no send operation in this rehearsal. |
| Authority and fit | Before the verified holder record was attached, the scope task stopped. Before scope confirmation, the quote task stopped. | Check the current holder, title, signer, required rights and scope separately. |
| Scope readback | Two independent confirmations of release pressure changed the single proposed question. A repeat after scope preparation stopped. | Validate that the records are independently sourced and approve any use of the proposed question. |
| Technical scope | A separately reviewed worksheet from a different revision failed. On the correct revision the first question repeated the primary issue. Only the second question was prepared. | Compare actual evidence and use a stable identifier for the same blocker. |
| Commercial | A missing worksheet required preparing the itemized quote. A quote could not unlock buyer work before terms approval. | Verify the cost ceiling, exclusions, fee triggers, permitted use and current authority. |
| Buyer decision | Both proposed buyer questions repeated issues already addressed at scope and quote. The planner suppressed both. Three repeated questions in total were skipped across the case. | Record actual use separately. Preserve refusal, withdrawal and mandatory stops. |
| Delivery and final review | A recorded signature and asserted acceptance failed to earn feedback. The terms reviewer could not verify the package. A separate verifier checked the actual bytes of five inert files. A separate final approval was required. | Verify authenticity, rights, content quality, privacy and reproducibility. A matching file digest establishes byte consistency only. |
| Measurement and feedback | Acceptance appeared in the 180-day window and the day-365 study report, outside the 60-day window. The funnel and study totals agreed. Changing a file withdrew credit. An opt-out blocked a new route. | Reconcile actual effort and all missing cases. A human must evaluate any proposed policy change. |

The 15 paths covered direct outreach, licensing desk, inbound request, publisher, fund, adviser, porting partner, QA partner, tooling partner, association, supplier referral, wind-down, workshop, archive and freelance introduction. The test uses the same fictional case in an isolated directory for each path. It makes no comparison of route effectiveness.

## What the loop actually does

Three additional fictional desk cases failed authority verification because the counterparty was the wrong holder. All three stayed blocked. The next route planning command surfaced a targeting check for the same buyer brief and desk route only. A different brief received no recommendation. Withdrawing one case removed the recommendation on recomputation. This tests the handoff from failed qualification back to targeting without promoting a new policy or trying the declined seller again.

The positive cases each used an arbitrary 42 minutes for accounting tests. This includes 15 minutes for three reviews, three for screening, two for scope readback, 16 linked to preparation receipts and six for verification. The 16 preparation minutes include ten for worksheet owners and independent confirmation. Each minute counts once. The entered durations and scripted decisions do not measure human effort. Operators would also need to log setup, buyer coordination, unsuccessful work, corrections and follow-up time.

## Two optional local review commands

The [review helper](../studio/issue_review.py) uses the same selection rules as the simulation. Each command first returns a blank `template`. Save only that object in controlled local storage and supply the completed copy to the second command. Keep the template date, snapshot, stage and namespace intact. Use anonymous references, no names or messages in these forms. A reviewer supplies `reviewer-N` in `reviewer`, and sets `reviewed` and `fit_confirmed` true only after human verification. The output is a proposal. It never changes the case, signs an agreement, authorizes contact or supplies evidence to the learner. The ordinary suppression check can record an existing opt-out.

### Check a missing route before case creation

Use only a separately authorized local review. The queue must contain a human-screened operator record reviewed today, with the studio, legal entity, game and matching `title_ref` in the form `title-N`. Verify identity and permission to use the sources. Preserve all holds, contact, permission and suppression information. A direct path, previous case, duplicate, prior attempt, unreviewed identity or veto stops this path. Never clear a field to obtain another attempt.

```sh
python3 -B -m studio.issue_review lookup QUEUE.json --row N
python3 -B -m studio.issue_review lookup QUEUE.json --row N --review ROUTE.json
```

Record the initial `first_source` as `source-N`. Explicitly review `held`, `contacted`, `route`, `candidate` and `refused`. Only five negative findings permit a local index check. Count a failed permission request as a refusal. With `alternate` null the command can only propose inspecting the existing local index. If it contains an independently filed record, a reviewer may resubmit the same form with `alternate` filled as follows.

| Field | Required evidence |
| --- | --- |
| `kind` | `mandate` or `seller_opt_in` already on file |
| `title_ref`, `source_ref` | Same title and a different `source-N` with independent origin |
| `reviewer`, `reviewed` | A different `reviewer-N` and true after verification |
| `allowed`, `withdrawn` | Current permission confirmed and no withdrawal |
| `permission_ref`, `valid_through` | `permission-N` and an unexpired calendar date in YYYY-MM-DD format |

The result can recommend manual route review only. Preserve the full prior-attempt and permission history in the independent screening log. The helper cannot discover omitted attempts or prevent repeatedly consulting a local form. A reviewer still has to establish the route in normal case intake and perform all approvals. The supplied public studio profiles alone cannot qualify for this step.

### Review one question before scope

Use the [verified protocol](FIELD.md) after a reply, approved outreach, confirmed fit, current title-specific authority and an attached matching studio register. Run before any recorded scope preparation, confirmed scope, quote, signature or outcome.

```sh
python3 -B -m studio.issue_review scope org-N revision-N
python3 -B -m studio.issue_review scope org-N revision-N --review READBACK.json
```

Supply `original` and any independently documented `first` and `second` observations as objects with `source_ref` (`source-N`), `topic`, `reviewer` (`reviewer-N`) and `reviewed` (true after verification). Use only the listed studio topics. Leave a missing observation null. A correction requires two agreeing additional observations from different reviewers and three distinct source references across the observations. Missing, copied or disagreeing observations retain the original topic. The helper checks references and cannot establish whether two documents copy the same underlying information.

The proposal leaves the offer, fee, approved use and rights requirements unchanged. Log actual readback time once under `discussion` in the existing case log. Record the one approved task through the verified protocol. Discard the proposal if the case changes or the studio refuses.

## Final review after the handoffs

Run `python3 -B -m studio.growth_review` for a consolidated local review of operator records. This [review step](../studio/growth_review.py) accepts no simulated inputs. It recomputes current package and enrollment evidence under one clock. It does not send, approve or promote changes.

- `no_cases` means there is no operating sample. No validation metric is available.
- `reconcile` withholds the combined results. Check the local funnel, package and preparation records and the independent study roster before use.
- `review_only` shows the all-time funnel, separate buyer study cohorts, assigned batch time and review prompts for recurring issues. Keep the all-time and study windows separate. Missing or immature batch outcomes remain visible. A gap receipt awaiting reconciliation may have been superseded. It is never an instruction to try again.

Logged preparation and confirmation time are already included in total case effort. Add screening of holds and unallocated overhead only once in the field analysis. A successful review does not imply field readiness or verified commercial impact.

## What still needs a field trial

- The rehearsal uses the provisional evaluation brief with code, original art, chat, tickets and shared drive records. Confirm the actual buyer, materials, price, permitted uses and acceptance requirements before operational use. The separate [CLI tests](../tests/test_flow_cli.py) exercise a narrower code-and-art profile.
- The code detects identical issue references and stale worksheets. It cannot recognize that two differently labeled issues mean the same thing or authenticate the people and external evidence behind a local record. Measure false coverage with an independent sample of reviewed matches.
- Most learning is a review proposal, an updated question or a score preview. A successful case cannot demonstrate that each contributing agent caused the outcome. Separate [agent tests](../tests/test_agents.py) and [learning tests](../tests/test_rl.py) check attribution, holds and reversals. External adapters, real accounts, production concurrency and live response rates have not been validated.
- Log total operator time and elapsed calendar time for comparable prospectively assigned cohorts. Include every hold and unsuccessful case. Reconcile the cohort against an independent enrollment log. Continue to require human outreach, terms, technical and final review.

## Reproduce locally

Run from the project root. The first command runs the two integrated paths, including 15 route variants, and the final review safeguards. The [second suite](../tests/test_issue_review.py) covers route and readback eligibility. The full suite also exercises the legacy demo, 25-case enrollment with five holds, agent-specific tests and safety regressions.

```sh
python3 -B -m unittest discover -s tests -p 'test_growth_workflow.py' -v
python3 -B -m unittest discover -s tests -p 'test_issue_review.py' -v
python3 -B -m unittest discover -s tests -v
```

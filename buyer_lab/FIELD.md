# Replicating the buyer study with reviewed cases

[Locked simulation plan](DESIGN.md) · [Prospective field ledger](../studio/buyer_field.py) · [Task cards](../studio/buyer_tasks.py) · [Authority and feedback](../rights_access/LEARNING.md) · [Human controls](../licensing_review/CONTROLS.md)

This is a protocol for a future authorized pilot. The existing 30 profiles have no buyer observations here. All exercises use temporary fixtures. The ledger has no transport, purchasing or policy activation code. A recorded task never authorizes a contact, disclosure, quote, signature or purchase.

## Register the comparison

1. Before the first case, a human freezes the buyer request, recipient, use, budget and term, inclusion criteria, source population, per-arm sample size, assignment dates, independent replication window and analysis plan. Keep a controlled record of every screened profile, hold and exclusion. Require legitimate contact, separate current feedback permission and an independently reviewed buyer brief. Never enter simulated data into operator folders.
2. Keep the existing [tracked narrow approach](../rights_access/LEARNING.md). Each eligible case uses one contracting group, one title and one revision. Both arms allow a choice of two equivalent examples and an optional fee indication before one proposal. The buyer must approve actual amounts separately. Never use invented units as real prices.
3. Choose **batch** for the primary 30-profile outcome. For a separate individual study choose **paired** for the current plan versus all three tasks or **factorial** for the control and all seven subsets. Set the design across the cohort before allocation. A repeatable hash of the anonymous batch or group ID selects the arm. Operators must allocate IDs independently of expected response and enroll every eligible case in order. This split does not guarantee balance or prevent selection by someone controlling IDs. Paired here means two study arms. Each real group sees only one arm.
4. Approve the outreach packet through the ordinary case workflow. Enroll **before any manual contact, response, scope event, quote, terms decision or outcome**. The ledger records a separate private receipt bound to the outreach approval. It cannot redraft or send that packet. Review any change to the approved action independently.

All commands below are templates for authorized cases. Replace `org-N`, `reviewer-N` and each `buyer-N` with valid local IDs. Use a different nonpersonal evidence reference for each receipt. Keep source documents, statements and contact details in the controlled review system. The CLI accepts only registered actions and codes.

### Whole-batch enrollment

Choose a prospective batch ID and freeze 30 distinct screened groups on an independent screening receipt. Use only already-authorized eligible case IDs on the command line. Pass a count for held profiles. Held profiles receive no task, record or contact. The screening receipt must account for every hold, prevent reuse and preserve the original screening criteria. The local program cannot independently verify those external records.

For an authorized batch with five holds, replace the placeholder list below with exactly 25 space-separated anonymous group IDs. Use the actual hold count. The program requires at least one eligible case. A wholly held batch must remain in the independent screening log and be disclosed separately.

```sh
python3 -B -m studio.buyer_field batch batch-N GROUP_IDS --held 5 --reviewer reviewer-N --ref buyer-N
```

This single command replaces individual assignment for every included case. It freezes the same arm, buyer brief, assignment time and screening reference in one private manifest. Each member must pass the enrollment requirements before the manifest is written. No member can already have an assignment or a recorded contact. Use the concern and task commands below for each member. Keep all compensation and outreach decisions separate.

### Individual enrollment

Skip the first command for a member of a registered batch.

```sh
python3 -B -m studio.buyer_field assign org-N paired --reviewer reviewer-N --ref buyer-N
python3 -B -m studio.buyer_field concern org-N proof --reviewer reviewer-N --ref buyer-N
```

Capture the buyer's own primary concern before the first quote or terms decision, including in control cases. The six choices are `proof` for incremental evaluation value, `adoption` for integration effort, `authority` for clarity of existing documentation, `budget` for exposure or payment timing, `other`, and `unknown`. Absence of a receipt is missing data. A concern is not a reason for a final refusal.

## Log only the assigned work that happened

After manual contact record actual dates, a human reference and a reply through the existing case. Attach a verified independent authority review and run case sync. The scope and quote checks require a reply and current holder proof. The buyer packet requires approved terms. Record tasks immediately, before the decision they are intended to affect. Stop at any refusal, missing right or mandatory restriction.

| Assigned task | Human work and evidence | When to log |
| --- | --- | --- |
| `scope` | Buyer defines one pass and one near miss on invented inputs, with the same checklist for either eligible example. Store the checklist reference. | After holder verification and fit, before the studio confirms scope. |
| `quote` | Itemize retrieval work, license fee, payment dates, exceptions and maximum total. Keep the scope and fee unchanged. Store the worksheet reference. | After confirmed scope, before one quote. A linked studio register must confirm scope. Without one, the operator must verify the date independently. |
| `buyer` | The buyer owner attaches one relevant reference to a decision packet for the previously stated concern. A blank manifest, evaluation comparison, evidence index or payment schedule can address the respective task card. | After an independently reviewed qualified quote and before a decision or signature. Leave this step unused for `unknown` or `other`. |

Run only the applicable lines at their separate milestones. Continue using the normal human review steps in between.

```sh
python3 -B -m studio.buyer_field used org-N scope --reviewer reviewer-N --ref buyer-N
python3 -B -m studio.buyer_field used org-N quote --reviewer reviewer-N --ref buyer-N
python3 -B -m studio.buyer_field used org-N buyer --reviewer reviewer-N --ref buyer-N
```

Use `python3 -B run.py case log org-N --task coverage --minutes M` for actual scope work, `quote` for the worksheet and `signature` for buyer decision work, replacing M with observed whole minutes. Include failed efforts and separately measured reviewer minutes. Never double count overlapping work. No default simulated minutes are added.

## Preserve negative decisions

A negative outcome belongs in the ordinary case with independent final review. The following are **mutually exclusive** examples. They add an independently checked explanation and leave the actual outcome unchanged.

```sh
python3 -B -m studio.buyer_field decline org-N adoption --reviewer reviewer-N --ref buyer-N
python3 -B -m studio.buyer_field stop org-N cap --reviewer reviewer-N --ref buyer-N
```

- Use `decline` only when the buyer explicitly declined a reviewed quote without signing. Require separate evidence from a reviewer distinct from the terms and final reviewers. Select one of the six concern codes from the actual explanation. Use `unknown` if the buyer explicitly declined but did not explain. A seller declining, a lost quote, no response or an inferred objection is insufficient. Only final case dispositions of `price`, `scope` or `declined` are eligible.
- Use `stop` for a documented non-negotiable constraint after a confirmed negative final result. The choices are `cap`, `rights`, `recipient`, `security`, `technical` and `other`. Stop immediately even if no final disposition can yet be recorded. Missing rights never qualify as an objection to persuade away. A mandatory budget limit is distinct from uncertainty about cost.
- Do not retry a refusal. For withdrawal use the existing `case opt-out` immediately. Withdrawn or expired cases cannot supply study labels. A blocked review or a revoked approval cannot become an acceptance.

## Review and repeat

```sh
python3 -B -m studio.buyer_field report
```

The local report groups by exact buyer brief digest, offer, channel, authority method, design and assigned arm. It counts actual task use, stated needs, explicit buyer declines, mandatory stops, contact, qualified quotes, signatures and validated acceptances through day 365 from enrollment. All enrolled eligible cases stay in their assigned arms even if a task was skipped. Only reviewed quotes count. Signatures require a reviewed final record. Accepted deliveries also need the current matching package, independent technical verification and final approval. A later verified outcome can revise a previous snapshot.

- Report acceptance per assigned group, acceptance per 100 contacts and recorded hours per acceptance. Keep open cases unresolved, report the immature count and wait through the predeclared window. Logged hours exclude unrecorded effort. The ledger cannot verify completeness of manual time.
- Compare matched strata and calendar cohorts. The `batches` results use only whole-batch assignments grouped by the same brief and arm. They keep held profiles in the screened count. Use independent all-control and all-treatment batches with the same eligibility rules, start windows and 365-day follow-up. An immature batch, missing member, withdrawn consent or unresolved zero-acceptance batch prevents an empty-share estimate for its stratum. Keep the independent list of assignments, all missing records and withdrawals in view. Never drop a losing batch or infer a batch rate from mixed individual assignments. Do not contact held groups for measurement.
- For the factorial design, compare each combination with the same control and with its component gains on the same outcome scale. Keep every arm and uncertainty interval visible. Use the later wave to check reproducibility. Sparse samples cannot establish synergy.
- Silence or missing evidence can leave a mature batch unresolved indefinitely. For mature batches only, `mature_empty_bounds` gives the smallest and largest empty shares consistent with the reviewed records. The lower bound counts known empty batches only. The upper bound includes every unresolved or withheld mature batch. The bounds quantify missing records, not statistical precision. If no batch has reached day 365 the bounds are absent. Never relabel silence as a decline.
- A nonzero `withheld` count means incomplete evidence, including withdrawn, expired, conflicting or changed records. Withhold conclusions until reconciled. Do not restore records without permission. Rebuild the report after any change. No study label enters the active learner.
- Local receipts are write-once through the CLI and include consistency digests. The application cannot authenticate reviewers or external evidence, prove actual meeting chronology, prevent deliberate disk replacement or remove bias from study selection. Keep an independently controlled assignment and review log. A correction requiring a replacement receipt is a protocol deviation. Never delete or re-enroll a losing case.

## Offline rehearsal

```sh
python3 -B -m unittest discover -s tests -p test_buyer_field.py -v
```

The tests create and remove disposable invented cases. They cover assignment, consent, stated concerns, mandatory holds, explicit buyer evidence, opt-outs, revoked approvals and withdrawal of delivery credit after package changes.

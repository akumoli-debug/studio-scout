# Human review and delivery evidence

The [current command map](../acquisition_flow/README.md#command-map) and these controls supersede the historical [operator demonstration](../evidence_lab/OPERATOR.md). Keep public research, simulated outcomes and test receipts outside operator feedback. A saved lead represents a research hypothesis. Only a human can confirm the buyer, authority, permission to approach, terms, signature, technical quality and final disposition.

## One opportunity, three decisions

New cases use `private/cases/org-N/opportunity.json` as the editable record. Review the queue, select the actual offer and channel, attach the independent evidence, and check `case status` for missing inputs. `case sync` projects the record into stage files. A checkpoint checks those projections against the opportunity. Amending a file after inspection invalidates the corresponding approval and all dependent decisions. Reinspect the exact packet before approving it.

1. **Outreach** requires a verified studio, title, recipient route, permitted evidence, reviewed contact basis and no suppression. An approved draft cannot send anything. A public role inbox can use one verified studio source or a plain brief. A private invitation requires its own channel evidence. Two-source personalization retains stricter checks. Optional aggregate coaching can suggest an approach. The experiment assignment and coaching file are unnecessary for a standard case.
2. **Terms** capture a reference to the actual human contact and the observed dates, reply and qualified quote. A quote requires documentary references, amount in integer minor units, three-letter currency, pricing model, exclusivity, authorized term and uses. Use nulls for unobserved fields. A quote alone earns no acceptance credit. Terms approval must come from a reviewer different from the outreach reviewer.
3. **Final disposition** records a dated outcome, evidence reference and any external agreement and package details. A claimed acceptance must survive the separate package check below. The terms approver, technical verifier and final approver must all have distinct reviewer IDs. A person must decide whether the actual technical evidence supports acceptance.

Use UTC calendar dates in `YYYY-MM-DD` format. New contact requires current source checks. The 90-day freshness threshold applies when preparing outreach. An unchanged, already approved packet replays at the original outreach date for later stages. Current suppression and route restrictions still apply. The operator summary shows elapsed time since first contact at 60, 180 and 365 days. A case awaiting evidence stays open. Earlier offset-based records remain readable for the historical offer. Receipts lacking current bindings require reinspection and new independent reviews.

## Buyer and package scope

| Buyer field | Requirement |
| --- | --- |
| `request_ref` | Opaque reference to the reviewed brief, stable across both groups and waves of an experiment |
| `recipient` | Exact organization receiving the evaluation rights |
| `buyer_role` | `direct_licensee`, `referral_only` or `not_involved`, as confirmed by a human |
| `use`, `access` | `evaluation` and `recipient_only` in the supplied profiles |
| `duration_days` | In the selected [offer profile](../data/offers/) range. The legacy one-move offer remains fixed at 90 days. |

The seller route's `recipient_ref` is distinct from the buyer organization. Confirm the buyer request independently. The studio-records brief and creator offers are provisional. Training and onward access are outside the supplied offers. An intermediary receives no package access.

For a signed outcome attach the independently reviewed schedule. Verify exact agreement, studio, title, legal entity, buyer scope, recipient, approval references, exclusions, grants and expiry. Each listed file needs a SHA-256 digest, applicable grant and the reviewed revision. For profiles requiring privacy review, check the redaction and lawful-basis evidence with a qualified reviewer before handling any material.

## Local package check

After terms approval and the externally executed agreement, an authorized technical reviewer can use the following command with the actual case, local directory, reviewer ID and elapsed minutes. The directory must contain just the reviewed payload. Keep the manifest outside it.

```sh
python3 -B run.py verify-package org-N --path /authorized/local/delivery --reviewer reviewer-N --minutes MINUTES
```

The [checker](../studio/package_check.py) streams local bytes, compares them with the declared lowercase SHA-256 digests and rejects unsafe paths, missing or extra entries, links, empty files and mismatches. Each file's relative path is `path`, falling back to `id`. The verifier writes `technical.json` with a manifest digest, local location, agreement, revision, technical reference, terms receipt binding, verifier and timestamp. It never unpacks, imports, builds or executes seller content.

- **Asserted** means a recorded claim. Typing a receipt or setting `executed` alone gives no package credit.
- **Hashed** means the bytes on disk matched the manifest when checked. The program rechecks the directory at final review and before using the result for learning. Changed or inaccessible files suspend credit.
- **Reproduced** remains a fictional demonstration result. Operators must assess actual behavior independently. A digest cannot establish ownership, fitness, safety or successful reproduction.

Inspect `preview.json` at each stage with `python3 -B run.py checkpoint org-N --stage STAGE`. A decision requires the exact inspection fingerprint, reviewer ID and explicit approve, reject, revise or revoke action. Include actual minutes. Use `case log` for other work, including unsuccessful attempts. Never enter an estimated zero for missing time. Nothing here sends, pays, signs, transfers files or grants clearance.

## Suppression, reversal and learning

Record a refusal immediately with `python3 -B run.py case opt-out org-N`. Explicit vetoes in a saved opportunity, prospect or outcome also feed `private/suppression.jsonl`. The register appends digests of normalized studio names, aliases, legal entities, domains and recipient references. It applies across folders and routes. Unknown permission holds an approach. A register cannot match an identity the operator never supplied. Treat both the register and case folders as sensitive, including the local path in the technical receipt.

A later opt-out can block the preview but cannot prevent revocation using the latest approved fingerprint from `reviews.json`. Local reviewer IDs are unauthenticated. The records detect ordinary edits but cannot resist replacement by someone controlling the files. Protect access and observe the applicable retention rules.

`python3 -B run.py funnel` summarizes the full pipeline and `python3 -B run.py lessons` recomputes current coaching and experiment proposals. Confirmed declines remain distinct from silence. Only final, checked package outcomes supply delivery labels. Unsupported delivery claims, suppression, revocation, expired feedback permissions and changed evidence cannot train those labels. Unlinked publisher snapshots show asserted counts only. The operator workflow never activates a policy automatically.

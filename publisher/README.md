# One move | Offline test guide

Open [One_Move.html](One_Move.html) in a browser. Select **Send the ferry**, then inspect the four example parts. The page uses its own drawing code, movement function and layout to show the positions for one input. The [plain version](Plain_Brief.md) presents the same offer in text. Neither version submits data or requests files.

For a buyer’s view, try the [fictional docking test](Docking_Test.html). It shows why a repair needs matching art and code. The [acquisition strategy](ACQUISITION_STRATEGY.md) explains how to source similar tasks through opt-in publisher introductions. The docking test is a separate synthetic sample and stays out of the format comparison.

## Rehearse the decisions

Run from the Studio Scout project root with Python 3.10 or newer. These commands print local results and exit. They use no network, provider credentials, watcher or operator state.

~~~sh
python3 -B run.py publishers --compare format
python3 -B run.py publishers --compare source
python3 -B run.py publishers --compare source --json
python3 -B run.py sandbox
~~~

**The examples below are deliberately constructed synthetic cases.** Their purpose is to catch a misleading result. They make no prediction about any publisher.

| Synthetic comparison | Companies | Replies | Qualified quotes by day 7 | Signed | Accepted |
| --- | ---: | ---: | ---: | ---: | ---: |
| Playable brief | 12 | 12 | 8 | 4 | 3 |
| Plain text | 12 | 10 | 3 | 3 | 3 |
| Catalog sellers | 49 | 45 | 40 | 22 | 5 |
| Storefront publishers | 49 | 48 | 24 | 21 | 21 |

In the format example the playable brief gets more replies and quotes. Both groups finish with three accepted packages. The comparison stays balanced. In the source example the first group suggests storefront publishers and the second confirms the preference. The third group ties and resets the recommendation. The fourth is still open. Overall totals include open cases. Only completed waves change the recommendation.

The sandbox is a separate simulation for the original three learners. It uses temporary files, ignores duplicate events and rolls back. No fictional result is loaded into operator models.

## How a later reviewed comparison works

Start only after an authorized operator has defined eligibility, confirmed the company and contact permissions, and established how to record outcomes. The comparison reads anonymous counts and dates relative to enrollment. It has no contact list or eligibility function. Keep identity, title, attribution, authority, consent, opt-outs, rights, commercial terms and technical evidence in the separate human review process.

1. Pick **one** question per comparison. For `format`, use the same sourcing route, pair similar companies and randomly assign one to each format before outcomes are observed. For `source`, match a catalog seller with a similar storefront company and use the same brief. Always record both sides, including silence. Freeze the roster, offer, assignment and observation window before measuring.
2. Day zero is when the assigned offer is presented. For an early quote, require a comparable fee and scope for the same build's code, original visuals, layout and replay, with the requested use and any relevant exclusions identified. A reply, referral or a price for art alone does not qualify.
3. Preserve the quote when a later negotiation fails. Record signature only after human confirmation and acceptance only after human review of the signed package, matching revisions and expected replay output. The program never makes those determinations. Suppress opt-outs immediately outside the experiment.
4. Update one snapshot per company in the local file. Replaying the complete file rebuilds the decision history from scratch. Keep the final day-60 snapshots for closed cohorts unchanged. A corrected earlier snapshot changes the replay, so keep an independent record of any correction. Never drop an unresponsive company to close a pair.

### Input for a future authorized comparison

Use a UTF-8 JSON array in a separate private location, outside `private/inbox`. Each object must contain exactly the following fields. No text notes, names, email addresses, credentials, game files, agreements or source URLs belong in the array.

| Field | Meaning |
| --- | --- |
| `group` | Stable anonymous contracting-company ID. Use `org-` and one to nine digits, starting with a nonzero digit. Count a company once across titles, people, pairs and waves. |
| `match` | Unique matched-pair ID. Use `pair-` and one to nine digits with no leading zero. Each pair belongs to one wave. |
| `wave` | Positive integer identifying an independent cohort in chronological order. |
| `arm` | Either `playable` and `text` for format, or `catalog` and `storefront` for source. |
| `offer` | `one-move-eval-v1` for this limited offer only. A different use or package requires a separately designed comparison. |
| `reviewed` | Boolean `true`. A person checked the observation. This field cannot verify the underlying documents. |
| `age_days` | Whole observation days from 0 to 60. Keep day-60 results fixed. Preserve later developments separately. |
| `reply_day`, `qualified_quote_day`, `signed_day`, `accepted_day` | Whole days, in order, no later than `age_days`. Use `null` for any unobserved stage and all later stages. A qualifying quote may itself be the first reply. |
| `reason` | Use `pending`, `missing`, `silence` or `opt_out` for unresolved observations. Use `accepted` for a human-confirmed success. For a confirmed loss, use `authority`, `code`, `art`, `layout`, `trace`, `scope`, `price`, `build` or `declined`. Use `build` for failed technical delivery after signature. A concern still being resolved stays pending. |

For a local reviewed file the command is `python3 -B run.py publishers --compare format --reviewed private/publisher-format.json --json`. Replace the comparison and path together for a separate source test. The two tests cannot share a file. Exact duplicates are ignored. A conflicting company, an incompatible offer or mixed comparison arms stop the run. The built-in simulations use separate reserved identifiers. Never relabel them as operator feedback.

## How the loop decides

The report shows the full funnel and the most common documented obstacles. The JSON view includes all reasons by arm, duplicate counts, matched results, the proposed preference and the current recommendation. A human can use the most frequent blocker to define the next experiment. For instance, a pattern of failed builds calls for checking revision alignment before discussing delivery. Keep the current offer fixed within each test.

- A matched win requires exactly one accepted package in a fully observed pair. Two successes or two confirmed losses tie. Silence, missing evidence, pending decisions, opt-outs, young observations and incomplete pairs remain unresolved. They never become negative training examples. An open wave must be last.
- A closed wave needs at least ten resolved pairs. A preference can be proposed only when its lead in matched wins exceeds the unresolved pair count. This checks whether all unresolved pairs going the other way could erase the lead.
- A new wave of different companies must favor the same arm and meet a two-sided exact sign-test threshold of 0.05 on resolved, non-tied pairs before the recommendation changes. A later weak, tied or reversing cohort returns the recommendation to balance. These exploratory settings do not correct for repeated testing, selection bias or correlated companies.
- This rule makes a research suggestion only. It never adjusts eligibility, sends anything or edits agent weights. For the separate numeric rankers, use the [reviewed feedback instructions](../README.md#configure-a-local-learning-loop). A valid quote can earn a lead label even if delivery later fails. A price objection or a declined meeting alone does not establish an inability to supply the requested rights.

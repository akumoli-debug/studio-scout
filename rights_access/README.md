# Verified rights-holder access

[Interactive dashboard and 30 studio checks](run/Rights.html) · [Simulation data](run/results.json) · [Cited research tasks](run/checklist.json) · [Repeat runs](run/replications.csv) · [Operator learning guide](LEARNING.md)

**Test a smaller commercial decision first.** Ask which entity can approve one shipped revision, its source code and its matching original visuals for the named buyer and use. List excluded components and separate the work of retrieval from the license price. Check every required category for the actual brief. Use extra research where the permitted route is missing. The evidence needed to justify that recommendation in practice is still missing.

All outcomes below are simulated. This project represents an independent case study. No buyer requirements, prices, signatures, permissions, contacts or actual deliveries were verified in this run. No studio or intermediary was contacted.

## Why 708 batches ended empty

The original replay assigns 25 of the same 30 public profiles after five fixed holds. It repeats the group 1,000 times at seed 41, with 25,000 modeled opportunities. Through campaign day 365 the distribution was 708 batches with no accepted delivery, 244 with one, 45 with two and three with three. That yields 343 acceptances in 292 productive batches.

| Furthest milestone in each empty batch | Batches | Share of the 708 |
| --- | ---: | ---: |
| Contact without a conversation | 11 | 1.6% |
| Conversation without agreed scope | 227 | 32.1% |
| Scope without a qualified quote | 103 | 14.5% |
| Quote without a signature | 272 | 38.4% |
| Signature without delivery | 17 | 2.4% |
| Delivery without acceptance | 78 | 11.0% |

**Low yield compounds across a small group.** The model's independent stage probabilities imply 0.339 accepted deliveries per batch on average. Multiplying the 25 probabilities of no acceptance gives 71.1% empty batches, close to the observed 70.8% in the original simulation. This checks the arithmetic. Real studios could share owners, budgets and correlated delays.

Follow individual opportunities separately. There were 1,946 simulated reviewer vetoes and 3,826 missing routes. Of 19,228 contacts, 15,176 never became a call. Of 4,052 conversations, 1,808 failed the modeled staffing or revenue fit check and 834 stopped at scope. Another 374 failed to produce a quote. The 1,036 quotes lost 99 cases at terms review, 306 to a commercial decline and 144 at the combined rights or recipient check. The 487 signatures produced 455 deliveries. Of those, 88 failed reproduction and 24 stopped at final review.

Only 95 of the 708 empty batches included any rights or recipient hold. Those batches could include other losses. The original model has no observed wrong-holder signal. Silence cannot identify the cause. The median acceptance was on campaign day 111, with 323 acceptances by day 180 and 343 by day 365.

**How much can coverage alone do?** In an upper-bound scenario every missing route has a permitted introduction, while the five holds, human vetoes and all downstream decisions stay fixed. The extra 3,826 contacts yield 63 extra accepted deliveries and only 40 additional productive batches. The empty share is still 66.8%. This scenario measures sensitivity and cannot enable a real approach.

## Results on the same opportunities

Each row represents 1,000 paired batches of the original 30 profiles, through day 365. The first row reproduces the earlier model exactly. The second adds an explicit authority requirement for every quote. Use that second row as the control for all new interventions.

| Possible-benefit scenario | Documented access | Signed | Accepted | Empty batches | Operator hours per acceptance | Hours per batch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original all-channel approach | Unmeasured | 487 | 343 | 70.8% | 31.19 | 10.70 |
| Document authority on the call | 3,654 | 440 | 313 | 73.0% | 36.16 | 11.32 |
| Research only missing routes | 3,949 | 472 | 335 | 71.6% | 36.95 | 12.38 |
| Research all eligible studios | 4,516 | 531 | 374 | 68.8% | 39.97 | 14.95 |
| Narrower commercial terms only | 3,654 | 587 | 407 | 65.7% | 30.75 | 12.52 |
| Narrower terms with research for missing routes | 3,949 | 626 | 433 | 64.4% | 31.52 | 13.65 |
| Narrower terms with research for all | 4,516 | 698 | 479 | 61.3% | 34.16 | 16.36 |

- **Highest volume** came from researching all eligible studios alongside the narrower proposal. Relative to the old reference, 107 empty batches gained a delivery and 12 previously productive batches became empty. The net change is 95 more productive batches, 211 more signatures and 136 more accepted deliveries. This uses about 53% more operator time per batch. Compared with the new control, the change is 166 additional acceptances. Both comparisons use identical underlying draws.
- **Lowest modeled unit labor** came from the narrower proposal with authority documented during the call. Limiting extra research to missing routes added another 26 acceptances for 1.13 extra operator hours per batch. This is a useful middle option for a fixed-size pipeline. Across six seeds, its average cost per acceptance was slightly above the old reference.
- **No universal improvement** appeared. With just better access and unchanged conversation and commercial odds, the full combination produced 336 acceptances and 71.3% empty batches. With no added access or behavioral effect, it returned 313 acceptances and took 45.68 hours each. When sellers resisted the added work, it fell to 222 acceptances and 79.7% empty batches. A strong-demand scenario reached 735 acceptances and 46.6% empty batches. These contrasts expose which assumptions drive the result.
- **Repeatability** was checked on six seeds, 41–46, with 1,000 batches each. Across those draws the original, narrower-only, gap-research plus narrower, and full combination strategies produced 2,071, 2,400, 2,594 and 2,973 acceptances. Their pooled empty shares were 70.45%, 66.72%, 64.58% and 60.67%. Pooled operator hours per acceptance were 31.03, 31.15, 31.48 and 33.04. Replaying the same profiles adds no real studios or commercial evidence.

## Which access checks to test

The [studio checklist](run/Rights.html#checks) uses citations from the frozen December 26, 2026 study. No source was reopened or updated. The first check is human judgment from those records. All 30 remain unapproved for contact. A proposed method describes a way to verify authority, independent of the 15 possible introduction channels.

| First check | Eligible titles | Example and decision |
| --- | ---: | --- |
| Direct title and entity | 13 | For SCS Software, separate original code and prefabs from branded assets. Require the relevant entity for each. |
| Publisher mandate | 5 | For Free Lives, check which rights the publisher and developer retained for the original campaign. Exclude user content and engine components. |
| Voluntary inbound nomination | 3 | For Team Cherry, wait for an authorized nomination and check original contributor assignments. No seller request was observed. |
| Licensing desk | 2 | For Keen Software House, check whether historic source access extends to commercial review and who controls the original visuals. |
| Permissioned intermediary | 2 | For Subset Games, consider only an introduction volunteered with both permissions. Check the original edition separately. |
| Reversion or archive | 0 | The title-transfer example was already on hold. No additional route was inferred. |

The individual method rows on the dashboard evaluate the indicated subset and retain the tracked control elsewhere. The methods share the same opportunity assumptions. Unequal subset sizes and different titles make a ranking by total successes misleading. The model gives no special reward to an adviser, freelancer, publisher or any other intermediary.

## Model and limitations

The [paired replay](../studio/licensing/holder_trial.py) reuses the original [access draws](../studio/licensing/channel_trial.py), profile order, five launch waves, [commercial process](../studio/licensing/growth_market.py) and [calendar](../studio/licensing/speed_agents.py). Each studio gets at most one simulated approach. All choices occur before the corresponding response. Separate random draws describe the availability of a possible holder, permission to use that route and documentary evidence on the call. No historical contact is retried. The following assumptions are deliberately explicit.

1. In the possible-benefit scenario research locates a candidate in 35% of checked cases and passes a separate permission check 70% of the time. A located, permitted route has a 31% call probability. Other permitted contacts retain 21%. Finding a route can change who handles the first contact. It cannot override a veto.
2. Verified access in the model requires a conversation plus documented authority to discuss the title. Documented authority is assumed on the newly located route or on 90% of the other calls. Missing proof prevents qualification of a quote. The original legal, recipient, delivery, technical and final approval checks still apply. In the operator workflow the access milestone requires independently reviewed proof and a dated reply. A reply does not prove a call occurred.
3. The narrower proposal covers a single revision and an explicit exclusion list, with retrieval and licensing priced separately. It preserves the required material and intended use. The possible-benefit scenario adds 8 points to scope agreement, 6 to obtaining a quote and 5 to commercial acceptance, over 64%, 73.5% and 67.5% respectively. **These improvements are assumptions.** Neither the simulation nor the saved sources establish that this offer works.
4. Research adds three elapsed days and six operator minutes per investigated studio, authority review adds 12 minutes per call and preparing narrower terms adds ten minutes per call. The rest follows the earlier assisted workload. Hours include failed efforts and divide pooled time by accepted deliveries. The model supplies no fixed staff limit, real prices, partner staffing, setup burden or measured reviewer costs. Cutoffs are campaign days. The operator funnel uses days since contact.
5. The dashboard changes the assumptions across five scenarios and distinguishes day 180 from day 365. Paired intervals reflect Monte Carlo draws only. All counterfactuals are planning exercises. The learning path reads current approved operator cases only.

## Reproduce offline

Run at the project root into a fresh directory. No packages or credentials are needed.

```sh
python3 -B -m studio.licensing.holder_trial --seed 41 --runs 1000 --repeat-seeds 6 --out rights_access/replay
diff -rq rights_access/run rights_access/replay
python3 -B -m unittest discover -s tests -v
```

# Where the acquisition team could save time

[Interactive results](run/Blockers.html) · [Study design](DESIGN.md) · [Independent review](REVIEW.md) · [Workflow test](WORKFLOW.md) · [Field guide](FIELD.md)

**Start by delaying unnecessary work.** Route reviews, tailored questions and contract preparation consumed about 61 minutes per simulated batch on cases that never needed them. Deferring that work had no effect on acceptance. The strongest growth opportunity was a separate, already-permitted source of title-specific introductions. Whether the buyer has enough of those records is unknown.

These are offline experiments on the same 30 profiles, including five fixed holds. An empty batch has zero accepted deliveries by day 365. Reaching a contact, obtaining a quote and signing a license are separate milestones. All volumes, costs, response probabilities and workload estimates are synthetic. The buyer brief remains provisional.

## Did the result hold?

Each row compares the previous preparation workflow to the full revision on the same 80,000 draws. The two fresh waves had 40,000 batches apiece. The [preselected test](DESIGN.md) required an upper 95% simulation limit below 50%, fewer operator hours per assigned batch and fewer hours per accepted delivery in **each wave and the pooled result**. All five primary scenarios passed. The five rows share the same opportunities. Do not sum them as independent experiments.

| Source of error | Previous empty | Revised empty | Upper limit, wave 1 / wave 2 | Hours per batch | Hours per acceptance |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10% of new work marked covered | 49.39% | 48.15% | 48.46% / 48.81% | 19.72 → 19.52 | 28.35 → 27.06 |
| Half the alternatives share the blocker | 49.81% | 48.56% | 48.85% / 49.24% | 19.68 → 19.42 | 28.60 → 27.23 |
| Every alternative shares it | 50.45% | 49.11% | 49.36% / 49.84% | 19.54 → 19.29 | 28.95 → 27.48 |
| False matches and half shared | 49.87% | 48.57% | 48.87% / 49.25% | 19.63 → 19.42 | 28.58 → 27.24 |
| **False matches and fully shared** | **50.47%** | **49.12%** | **49.37% / 49.84%** | **19.50 → 19.29** | **28.91 → 27.49** |

The historical false-match and half-shared rates of 50.055% and 50.4375% reproduced on seeds 201–240. The table uses fresh seeds 301–380 for both sides. Under the hardest combination, 39,294 of 80,000 batches failed. The pooled interval was 48.77–49.46%, with 23 of 80 individual 1,000-batch seeds at or above half. Intervals describe Monte Carlo noise within the model. There is no guarantee for one batch or a new population.

## How the agents worked together

1. **Targeting and route review** retain the initial screen and a log of unused tips. When a direct route or veto already exists, they avoid duplicating downstream route review. A separate index is checked only before any approach and only when the first search found no candidate, permission failure, attempted approach or existing route. It can surface a previously filed title mandate or seller opt-in. It cannot create permission or retry a refused contact.
2. **Authority and qualification** come before narrow terms, the tailored scope question and full coverage work. Operators keep the call, independent authority check and terms review. The model delays half of signature preparation until voluntary agreement. This split needs an actual time study.
3. **Preparation and independent review** compare a dated worksheet with the exact case, revision and scope. Missing or uncertain coverage requires ordinary preparation. The model gives the second reviewer 80% sensitivity to false claims. Of 25,350 erroneous claims in the hardest scenario, 5,090 survived. Reviewer accuracy is an assumption. Real quality needs an independent audit of both accepted and rejected matches.
4. **Scope and commercial review** track a stable issue ID across tasks. The planner suppresses already discussed issues and assigns at most one distinct open question. Two independently reviewed observations must agree to change the initial scope question. Offers and prices stay fixed. The study credits only within-stage duplication checks. The separate operator rehearsal also tests cross-stage matches.
5. **Delivery and feedback** keep the original protected checks. A local package must match the reviewed schedule. Technical judgment, rights and final human review remain separate. Changes to a verified file or withdrawal of permission revoke feedback. The final review recomputes current outcomes without activating a policy.

## Which part matters most?

With the same contact set, timing, independent checks and the corrected scope question together left **50.18%** of the hardest batches empty. The separate source added 36,591 simulated first contacts, about 0.46 per batch. It accounted for 1,710 of 2,162 additional accepted deliveries. Accepted deliveries per 100 contacted went from 3.37 to 3.42. The main gain came from reaching more eligible counterparties. See the [independent breakdown](REVIEW.md) for incremental costs and losses.

The full strategy saved 12.66 minutes per batch and 1.41 hours per acceptance. Those are different measures. Additional unlogged work of just 30.4 seconds per eligible studio would consume the batch saving. Six-minute checks raised labor to 19.65 hours per batch. Deferral alone used 18.49 hours per batch and 27.40 per acceptance. It left all 40,375 original failures unchanged.

### Where the strategy misses

- The main access model reuses the previous pilot assumption of 35% availability, 70% permission and 31% response, with authority documentation already available on a newly documented route. These are unverified. When half of secondary records overlap the original missing source, the pooled failure limit reaches 50.01%. With no separate source, the point estimate reaches 50.18%.
- In a subsequent diagnostic, an opt-in provides only permission to talk. At 21% response and a separate 90% authority receipt probability, the revised failure rate was 49.55% over both waves, but the second wave's upper limit was 50.30%. **This misses the consistency rule.** Every real case still needs separate authority review.
- When the reviewers copy existing assessments and no separate records exist, failure reaches 50.48%. A common source cannot independently corroborate itself. Neither a new agent nor a different phrasing creates new evidence.

## What to validate first

For a separately authorized pilot, lock the roster and original brief before outcomes. Measure the fraction of genuine pre-contact gaps with a current, independently originated mandate available. Keep existing declines, holds and prior approaches excluded. Audit a blind sample of matches against the underlying materials. Compare deferral alone to the full process with identical follow-up. Record all preparation, review, screening, failed work and overhead. Keep time per screened batch, accepted deliveries per 100 contacted, real acquisition cost and time to acceptance together. Stop crediting improvements if record quality, identity or authority cannot be reconciled.

The [workflow rehearsal](WORKFLOW.md) exercises 15 routes with fictional inputs. The [field protocol](FIELD.md) describes how to keep evidence and actual effort separate. The local review command combines funnel, cohort and time summaries. It cannot authenticate reviewers, check a private relationship network or determine whether the assets meet a buyer's real needs. No operator policy or integration was activated.

## Reproduce locally

From the project root with Python 3.10 or later, use a fresh output folder. One worker gives the same result.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -m studio.licensing.blocker_trial --workers 4 --out blocker_lab/replay
```

[Study results](run/results.json) · [Plans by wave](run/plans.csv) · [Individual seeds](run/seeds.csv) · [Model](../studio/licensing/blocker_model.py) · [Runner](../studio/licensing/blocker_trial.py)

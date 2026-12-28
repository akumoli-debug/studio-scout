# Where shared work saves time

[Explore the results](run/Reuse.html) · [Review the original duplication](AUDIT.md) · [Read the independent review](REVIEW.md) · [Use the field guide](FIELD.md)

**Wait for fit before preparing a second example.** That one change accounts for 15.79 of the 21.08 minutes saved per simulated batch. Reuse the same reviewed acceptance example, fee worksheet and buyer evidence within a case. Spend time on a new question only when the existing material is complete and a reviewer has identified a specific missing answer.

## What changed in Studio Scout

- The planner prepares shared research once per eligible studio across 15 channels. That took 25 preparations instead of 375. All 3,750 route briefs compared across two offers and five coaching contexts matched the prior version. Computing less contributes zero modeled operator minutes.
- A [common planner](../studio/reuse_tasks.py) selects the original task if it lacks evidence, or at most one documented open question if the primary work is covered. It can also stop with no new task. No extra contact, follow-up offer or second decision is modeled.
- The optional [case register](../studio/reuse_field.py) prefills unreviewed forms, ties receipts to the exact case and revision, and uses the existing time log. An operator must verify the underlying material. A previous approval never authorizes a new action. Registration and reporting are separate from the simulator. The rehearsal created no operator records outside isolated fixtures.

## Replaying the same 30 studios

All performance numbers are synthetic. A failure is a batch with **zero accepted deliveries by day 365**. Signing alone does not count. Each batch has the original 25 eligible profiles and five holds, with one opportunity per eligible profile. We kept the same authority, fit, scope, budget, pricing, signature, rights, recipient, reproduction and human review rules.

| Matched batches | Prior overlap failure | Revised failure | Prior → revised hours per batch | Prior → revised hours per acceptance |
| --- | ---: | ---: | ---: | ---: |
| Historical replay, 20,000 | 50.725% | 49.555% | 20.12 → 19.76 | 29.92 → 28.40 |
| Validation, 20,000 | 51.295% | 49.980% | 20.04 → 19.70 | 30.51 → 28.87 |
| Replication, 20,000 | 50.790% | 49.880% | 20.18 → 19.81 | 29.92 → 28.52 |
| **Two fresh waves, 40,000** | **51.0425%** | **49.9300%** | **20.11 → 19.76** | **30.21 → 28.69** |

On the fresh waves, empty batches fell from 20,417 to 19,972, a paired improvement of 1.1125 percentage points (95% simulation interval 1.01–1.22 points). The revised failure rate was just 28 batches below half. Its own 95% interval was **49.44–50.42%**. Only 20 of 40 fresh seeds landed below half. Repeat draws on the same profiles measure simulation noise. They cannot measure how real studios will respond.

The [independent numerical check](../studio/licensing/reuse_expectation.py) integrates over the assumed probabilities and gives expected rates of 50.39% and 49.24%. The fresh draws happened to yield higher failure rates for both workflows. The same model assumptions govern both checks. Neither supplies commercial evidence.

## What drove the difference

- **Just sharing preparation** saved time but left all 20,417 empty batches unchanged. Waiting for fit and reusing covered work without additional questions took 19.46 hours per batch.
- **Filling one documented gap** at scope, quote or buyer review individually saved 150, 142 or 148 batches from failure. Each individual strategy missed 50%. Together they saved 445, five more than the sum. Most of the benefit was additive. The main assumptions allow no lost batch from substitution. The adverse test below removes that protection.
- **Counting actual work in the model** includes failed cases. The revised workflow reached 247,136 preparation steps. At those same steps, 86,280 relevant tasks would duplicate earlier work. After reuse and redirection, 22,678 relevant duplicates remained, a 73.7% reduction. The original workflow reached fewer steps and had 85,477 relevant repeats. The register also saves preparation on repeats that turn out to be irrelevant.
- **Accounting for later steps** gives 631,416 minutes deferred on calls that failed fit, plus 447,908 fewer minutes on the three tasks including lookups, less 236,309 additional minutes on downstream work. The net saving was 843,015 minutes over 40,000 batches, down 1.75%. Signatures rose from 39,744 to 41,040. Accepted deliveries rose from 26,623 to 27,540. Both lower labor and more deliveries contribute to the 5.02% reduction in hours per acceptance.

## When the case weakens

The [comparison plan](DESIGN.md) preserves a 50% overlap probability for each candidate. The main case assumes a two-minute lookup, detection of 80% of repeats, no false claims of coverage and two independent alternatives. A reviewer signals an open gap for 70% of fresh items and 10% of repeats. Choosing at most one flagged alternative raises the probability of supplying new information from 50% to 72.4% before the relevance check. Each selected item retains the original 70% relevance, 30% conditional resolution and 2% mismatch assumptions. The planner sees only documented statuses.

| Change to the assumptions | Empty batches | Interpretation |
| --- | ---: | --- |
| Every alternative shares the original blocker | 51.04% | The entire benefit to acceptance disappears. |
| Half share the blocker | 50.44% | Check that the new question really addresses another issue. |
| Only 40% of repeats can be found | 50.50% | Missing records erode the gain. |
| 10% of fresh primary tasks mistakenly marked covered | 50.055% | This additional diagnostic lost 50 previously productive batches. |
| Gaps are flagged equally often for fresh and repeated work | 50.47% | Guessing misses the goal. |
| Short supplements are half as useful | 50.49% | Verify their quality. |
| Eight-minute lookup | 49.93% | Labor rises to 20.37 hours per batch. |
| Unwelcome questions | 51.75% | A 10% resolution rate with a 15% mismatch penalty on supplements performs worse than the prior plan. |

Lookup time breaks even at **5.41 minutes per reached stage**, or 2.86 if the second example is needed before fit. Unmodeled setup and coordination of just 51 seconds per eligible case could erase all net time savings. Measure the entire workload, including screening and failed attempts. The field protocol depends on independent oversight for accurate time, underlying evidence, reviewer identity and complete batch enrollment. No policy was activated.

## Reproduce offline

Run from the project root with Python 3.10 or later. Use a fresh output directory. The [trial](../studio/licensing/reuse_trial.py) uses seeds 101–120 for the reference and 201–240 for the two fresh waves, with 1,000 batches each. The historical replay is excluded from the pooled result.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -m studio.licensing.reuse_trial --out reuse_lab/replay
```

[Full results and assumptions](run/results.json) · [Plans](run/plans.csv) · [Work by stage](run/stages.csv) · [Individual seeds](run/seeds.csv)

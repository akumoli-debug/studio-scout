# Why a buyer might decline

[Interactive results](run/Buyer.html) · [Independent review](REVIEW.md) · [Prospective field guide](FIELD.md) · [Experiment plan](DESIGN.md) · [Plan comparisons](run/plans.csv) · [Empty batches by seed](run/empty_by_seed.csv) · [Complete simulation](run/results.json)

**The full plan brought empty batches from 52.305% to 48.025% on 20,000 fresh simulated batches.** The 95% simulation interval for the full plan was 47.33–48.72%. All draws reuse the same 30 profiles, with 25 eligible for the exercise and five held. A failure means no independently accepted delivery by campaign day 365. A signature alone earns no delivery credit.

The [previous result](../commercial_lab/README.md) of 52.82% came from 6,000 earlier batches. The new study reproduces that control exactly. Its primary comparison uses fresh seeds and a matched control for every batch. All results are synthetic. No buyer stated a reason for declining. No studio was approached. No action, spending, disclosure or change of live policy was authorized.

## What the old model actually explains

In the prior 6,000 batches, 9,948 qualified quotes reached 892 manual terms holds and 9,056 voluntary buyer decisions. Buyers declined 1,811 times. Among the remaining 7,245 cases the rights or recipient checks stopped 1,604, leaving 5,641 signatures. Only 3,812 deliveries passed final review.

| Condition in the previous model | Voluntary declines | Share |
| --- | ---: | ---: |
| 60 hypothetical units | 476 of 3,829 | 12.4% |
| 80 hypothetical units | 962 of 4,240 | 22.7% |
| 100 hypothetical units | 373 of 987 | 37.8% |
| Offer matched the modeled studio constraint | 1,073 of 6,461 | 16.6% |
| Offer missed that constraint | 738 of 2,595 | 28.4% |

These are two breakdowns of the same decisions. Fee sensitivity and offer fit were programmed into the previous model. Actual decision makers may behave differently. Holding the qualified quotes fixed, 127 declines at 100 would have become agreements at 80. The 60-unit fee also prevented 319 declines relative to 80. In 1,684 of 1,811 declines the buyer would decline at both the quoted price and 80. The remaining reason is unknown.

The four stated buyer needs had similar decline rates of 19.2–20.9%. Those needs were fictional dialogue labels. The prior model used the studio constraint in setting buyer odds, so those rates cannot establish whether proof, integration, rights documentation or cost drove a refusal.

## Recommended review sequence

Keep the [previous one-revision proposal](../commercial_lab/README.md), the same buyer-approved purpose, two equivalent examples when available and an optional fee indication before a single proposal. Never switch to an easier asset category, change the rights requested, recontact a refusal or omit an acceptance test.

1. **Define success before scope.** Ask the buyer which visible result must pass and which near miss must fail. A reviewer can demonstrate the distinction on invented inputs. For example, require a layout fix to hold at two resolutions and reject a hard-coded fix that passes only one. No seller files are needed for this discussion. Both eligible examples must satisfy the same checklist.
2. **Make the maximum commitment visible.** After verified scope, separate retrieval effort, license fee, triggers, exclusions, payment dates and maximum exposure on a single worksheet. The seller can quote once. This step adds clarity with no assumed price cut. A missing or insufficient spending approval is a stop.
3. **Answer the stated objection before the decision.** Ask what single issue would prevent approval even if the quote fits the scope. Give the decision owner one relevant evidence reference. Leave unknown reasons unknown. Do not turn an operational concern into an automatic approval.

| Possible concern | Evidence to review | When to stop |
| --- | --- | --- |
| Little incremental evaluation value | Existing benchmark gap and one measurable difference on a synthetic example | The buyer cannot name a decision this delivery would improve |
| Cost of integration | Compatible revision, environment, blank manifest, invocation and estimated work | A rebuild, unsupported dependency or repository access is required |
| Incomplete documentation | Existing independently reviewed references by component, holder, intended use, exclusion and recipient | Any actual grant or authorization is missing |
| Commercial exposure | Maximum payment, separate preparation charge, timing and loss on failed delivery | The commitment exceeds the approved ceiling or depends on unapproved funds |

These [task cards](../studio/buyer_tasks.py) are shared by the rehearsal and prospective field protocol. They never set a permission or authorize a transaction.

## What changed in the fresh runs

| Plan | Voluntary buyer declines | Signed | Accepted by day 365 | Empty batches | Hours per acceptance |
| --- | ---: | ---: | ---: | ---: | ---: |
| Previous approach | 6,109 | 18,787 | 12,762 | 52.305% | 28.99 |
| Acceptance example | 6,321 | 19,609 | 13,323 | 50.970% | 29.08 |
| Itemized quote | 6,379 | 19,575 | 13,317 | 50.865% | 28.55 |
| Buyer packet | 5,046 | 19,631 | 13,309 | 50.925% | 28.44 |
| Example and quote | 6,602 | 20,426 | 13,889 | 49.530% | 28.66 |
| Example and packet | 5,201 | 20,499 | 13,898 | 49.540% | 28.52 |
| Quote and packet | 5,248 | 20,477 | 13,905 | 49.400% | 27.98 |
| All three | 5,417 | 21,371 | 14,502 | 48.025% | 28.09 |

**Buyer packet alone.** With the same 30,386 voluntary decisions, declines fell from 6,109 to 5,046, or 20.10% to 16.61%. This still missed the batch target. An exploratory check compared four standard packets, each applied indiscriminately. They yielded 52.22–52.27% empty. Matching a topic has an assumed advantage. The data provide no empirical ranking of the four objections.

**All three.** Earlier work increased the number of decisions to 32,967. Of those, 16.43% ended in voluntary decline. The combined intervention added 1,740 acceptances, a 13.6% increase. It made 985 empty batches productive and lost the last acceptance in 129, a net gain of 856. The paired reduction was 4.28 percentage points with a simulation interval of 3.96–4.60 points. By day 180, 12,734 deliveries had passed versus 11,453 previously.

**Trade-off.** Hours per batch rose from 18.50 to 20.37. Hypothetical cost per acceptance rose from 106.82 to 107.29 units. The quote and packet pair took the fewest hours per acceptance, but its interval reached 50.09%. Use the full plan to test the batch target. If staff time is binding, the pair is a useful comparator.

**Interaction.** The three standalone gains sum to 831 more productive batches. Combining them added another 25, or 0.125 percentage points beyond the sum. That interaction shrank from 0.210 points in validation to 0.040 points in replication. Advancing more cases through sequential decisions can produce this effect on its own. The [review](REVIEW.md) separates pairwise and three-way contributions.

## Assumptions that can reverse the conclusion

The [model](../studio/licensing/buyer_model.py) reuses the previous moderate response parameters for three additional tasks. Each has a 70% chance of addressing a remaining obstacle at its own stage. A relevant task resolves 30% of the remaining voluntary losses at that stage. An irrelevant task loses 2% of successes. For probability p the adjusted odds of passing are modeled as a probability of p + 0.30 × (1 − p) or 0.98 × p respectively. Relevance is drawn independently across stages. Applying the same parameters to new work is an unmeasured assumption. The previous control already includes narrower terms and a choice of examples. Overlap is a material risk.

The work adds 16 minutes and two days after verified fit, 12 minutes and one day after scope, and 15 minutes and two days after a reviewed quote. Costs accrue even when the subsequent stage fails. An actual cap breach cannot be resolved through the packet. The seller's willingness is rechecked for each proposed price change before the single quote.

| Sensitivity or alternative | Empty share | Interpretation |
| --- | ---: | --- |
| Half of matched tasks duplicate prior work | 50.725% | The incremental information must be real |
| Only one in four tasks is relevant | 52.100% | A weak signal removes most of the modeled gain |
| Effort only | 52.305% | Identical outcomes, 31.26 hours per acceptance |
| Added paperwork deters participants | 55.155% | Additional work can lose deals |
| Lower buyer ceilings | 60.370% | Constrained control was 63.835%. The full plan hit 10,947 hard budget holds |
| Cap any 100-unit indication at 80 without the new tasks | 52.510% | Lower seller willingness outweighed fewer declines |
| Replace 80 with 60 at signature and 20 at acceptance without the new tasks | 52.260% | Small modeled cost improvement, no meaningful change to empty batches |

## Reproducibility

The [evaluation](../studio/licensing/buyer_trial.py) uses all eight combinations on identical batches. The control replays seeds 81–83 and 91–93. Fresh validation on seeds 101–110 gave 47.87% empty and replication on 111–120 gave 48.18%. No plan was selected using those results. The intervals quantify simulated sampling noise only. The consented [field workflow](FIELD.md) separately tracks assignment, actual task use, stated concerns, independently evidenced declines, hard stops and accepted deliveries. Its real-world efficacy is unknown. No simulated data enter that workflow.

Run from the project root into a fresh folder. No credentials, new packages or live calls are required.

```sh
python3 -B -m studio.licensing.buyer_trial --out buyer_lab/replay --runs 1000
diff -rq buyer_lab/run buyer_lab/replay
python3 -B -m unittest discover -s tests -v
```

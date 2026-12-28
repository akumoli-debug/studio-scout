# Independent review of the buyer experiment

[Locked design](DESIGN.md) · [Results](run/results.json) · [Per-seed counts](run/empty_by_seed.csv) · [Field protocol](FIELD.md)

**The full plan clears 50% in the specified simulation. Its real effect remains unknown.** An empty batch has no accepted delivery by day 365. All comparisons reuse 30 profiles, including the five holds. The 20,000 fresh batches vary the random draws. They add no independent companies or buyer observations.

## What I verified

- The six original seeds matched the prior commercial results across contacts, calls, scopes, quotes, signatures, acceptances, empty batches, every recorded stop, minutes and payment totals. The control reproduced 3,169 empty batches and 3,812 accepted deliveries.
- I independently recomputed the effects from the seed counts. The full plan beat the control on all 20 fresh seeds and finished below 50% on 19. Its empty rate was 47.87% in validation and 48.18% in replication. The average was 48.025% versus 52.305% for the control. The full plan's pooled 95% simulation interval was 47.33–48.72%. The paired reduction was 4.28 percentage points, with a 95% simulation interval of 3.96–4.60 points.
- I forced failures in the simulated human, fit, scope, authority, quote, buyer, recipient, delivery and technical checks. All 112 combinations of eight strategies and 14 test cases preserved the expected stops or successful outcome. No approval or later gate was rerolled.

## How much came from the combination?

The three individual tasks produced net gains of 267, 288 and 276 productive batches. Together they gained 856, or **25 more than the sum of 831**. The extra effect was 0.125 percentage points. It shrank from 0.210 points in validation to 0.040 in replication. The repeat interval includes zero. The pairwise contributions were 0.000 points for example plus worksheet, 0.050 for example plus buyer packet and 0.085 for worksheet plus buyer packet. After removing those pair effects, the remaining three-way interaction was −0.010 points.

Most of the modeled gain comes from separate stages. Passing more cases forward gives later tasks more opportunities to help. The model supplies no evidence that agents directly make one another better.

| Plan | Empty batches | Hours per batch | Hours per acceptance |
| --- | ---: | ---: | ---: |
| Current workflow | 52.305% | 18.50 | 28.99 |
| Worksheet and buyer packet | 49.400% | 19.46 | 27.98 |
| All three tasks | 48.025% | 20.37 | 28.09 |

The two-task plan minimized hours per acceptance. Its pooled interval reached 50.09%. Adding the example cost 30.55 hours per additional acceptance and gained 275 more productive batches. Use the full plan for a prospective test of the batch target and track the two-task plan as the lower-labor alternative if sample size permits.

## Where the conclusion can fail

The previous model encoded fee sensitivity and offer fit. It recorded no verified reason for any buyer refusal. The new model explicitly assumes a 70% chance of matching a remaining issue at each stage and a 30% chance of resolving it when relevant. Matching a packet to a stated need has an advantage by design. If half the useful work duplicates an existing check, the empty rate rises to 50.725%. This directly challenges the most consequential assumption.

**Two corrections passed rechecking.** The low-cap stress test now separates 10,947 budget holds from 3,084 voluntary declines under the full plan. It skips buyer packet work for hard stops. The field ledger rejects a buyer-refusal label when the linked studio register records a seller refusal. The primary simulation result stayed unchanged.

## Field interpretation

The [field ledger](../studio/buyer_field.py) now supports whole-batch allocation before contact. I reran the buyer tests, including a disposable cohort with 25 distinct eligible groups and five holds. The [batch logic](../studio/buyer_clusters.py) checks membership and applies a common 365-day clock. A missing member prevents a point estimate. In a complete mature batch one verified acceptance establishes success, while a silent member can leave a zero-acceptance batch unresolved. Keep unknown outcomes visible and never classify silence as a buyer refusal.

I also checked the missing-outcome bounds with five invented batches. Four had reached day 365, with one empty, one productive, one unresolved and one missing a member. The report correctly withheld the point estimate and showed a 25–75% range for the four mature batches. That range reflects possible outcomes of the missing observations. It conveys no statistical confidence level.

Use whole batches for the batch target. Use separately allocated individual cases for testing which tasks help. Keep original assignments even if a task is skipped. Independently record all screened groups and holds before revealing assignments. A person choosing batch IDs could influence the allocation, and local receipts cannot authenticate reviewers, underlying evidence or the actual meeting sequence. No live contact or real case was used in this review.

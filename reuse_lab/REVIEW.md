# Independent review of the overlap replay

**Keep the shared research and test the timing change first.** The simulated register and extra questions narrowly clear the empty-batch target. Their effect depends on how often the reviewer can identify a genuinely different question. No field outcomes were collected.

## What changed

- The channel test checks 25 calls to each shared analysis for 25 eligible profiles across 375 route briefs. Five holds stay out. Each route keeps its own role and review step. No operator savings were credited for faster computation.
- The field and simulation planners choose the same single action from documented coverage and gaps. Coverage is case-specific. A reused checklist, price worksheet or buyer packet never replaces the underlying reviews. The field register still depends on a human linking a current source and revision to a time entry.
- Waiting for fit and reusing work each left all **20,417** control failures unchanged. Separately redirecting effort at scope, quote and buyer review recovered 150, 142 and 148 batches. Combining them recovered 445, only five beyond the sum. The replay gives little evidence of additional benefit from combining stages.

## Recount of the fresh seeds

I summed the [individual seed rows](run/seeds.csv) for seeds 201–240. Each batch uses the same 30 profiles, including the five holds. A failure is zero accepted deliveries by day 365. Signed deals alone do not count.

| Across 40,000 paired batches | Previous workflow | Full revision |
| --- | ---: | ---: |
| Empty batches | 20,417 (51.04%) | 19,972 (49.93%) |
| Accepted deliveries | 26,623 | 27,540 |
| Operator hours per batch | 20.11 | 19.76 |
| Total hours divided by accepted deliveries | 30.21 | 28.69 |

The simulated reduction is 1.11 percentage points. Only 20 of 40 fresh seeds finished below half. Another 28 empty batches would put the pooled result exactly at 50%. The 95% simulation interval spans 49.44–50.42%. The separate numerical calculation gives 49.24% under the same assumptions. Neither calculation validates those assumptions with sellers.

## Where the result breaks

The [model](../studio/licensing/reuse_model.py) preserves 50% overlap **per candidate**. It finds 80% of repeats and assumes it never wrongly labels new work as covered. When the initial item repeats, two alternatives have independent overlap and informative gap reports. This changes the chance of supplying new information from 50% to 72.4% before relevance. In the main comparison a substitution cannot displace a useful original or worsen mismatch. With half of alternatives sharing the blocker, failures reach 50.44%. With adverse reactions to extra questions they reach 51.75%, worse than control.

The subsequent false-match check removed the assumption of perfect identification of new tasks. When reviewers mistakenly marked 10% of genuinely new primary tasks as covered, the plan still recovered 445 batches but lost 50 previously productive ones. The result was 20,022 empty batches out of 40,000 (50.055%). The review also confirmed that prefilling a case form leaves it unreviewed, preserves any existing file and uses the activity line returned by the case log.

The net saving is 843,015 simulated minutes, or 21.08 per batch. Waiting for fit supplies 631,416 minutes, about 75%. If fit already requires discussing both examples, only 5.29 minutes per batch remain. Across 247,136 stage checks, average lookup time breaks even at 5.41 minutes, or 2.86 without deferral. At eight minutes, hours per batch rise above control even though hours per accepted delivery fall.

## Operator decision

Before any separately authorized trial, freeze the full batch assignments outside the per-case register. Mixed or incomplete batches are withheld, but per-case enrollment cannot prevent selecting promising whole batches. Independently check false matches, repeated blockers, changes of revision, buyer refusals and time spent on enrollment, evidence, corrections and failed work. Count preparation minutes only once. Retain the existing manual outreach and final reviews. Use the [field protocol](FIELD.md) and keep synthetic results out of operator feedback.

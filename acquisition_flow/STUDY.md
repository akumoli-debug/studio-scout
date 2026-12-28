# Operator time across acquisition channels

[Explore all 15 routes](run/Channels.html) · [Download the simulated results](run/results.json) · [Read the model](../studio/licensing/channel_trial.py)

**Start by measuring identity checks and draft preparation.** Those two steps account for 133 of the 193 operator minutes the agents could save per batch across all channels, before ten minutes of additional supervision. The time assumptions have never been observed in live use. They are the main reason the simulation reports an improvement.

## What changed on the same 30 studios

Simulation days run from the start of the campaign, including the five launch waves. The operator funnel tracks elapsed days from each observed contact. Compare like windows when reviewing a future cohort. The simulation uses one shared commercial path across channels and does not estimate conversion for each offer profile separately.

The offline planner prepared 375 internal channel options across the 25 eligible public profiles. Five initial holds received no options. These plans confer no permission. The simulation then used anonymous profile features and invented access, decisions, timing and workload. Each of 1,000 batches replays the same 25 eligible profiles at seed 41. The agent-assisted and manual versions of a particular route mix have exactly the same simulated commercial outcomes.

| Coverage through day 365 | Contacted per batch | Accepted per batch | Accepted per 100 contacted | Manual operator hours per acceptance | Assisted operator hours per acceptance | Assisted hours including partner effort |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct only | 16.261 | 0.279 | 1.72 | 38.04 | 29.46 | 29.46 |
| Direct plus volunteered freelance introductions | 17.070 | 0.296 | 1.73 | 38.88 | 30.15 | 31.06 |
| Every route except freelance introductions | 18.696 | 0.334 | 1.79 | 39.05 | 30.37 | 31.89 |
| Every route, including freelance introductions | 19.228 | 0.343 | 1.78 | 40.10 | 31.19 | 33.19 |

**Separate the effects of paperwork and coverage.** With every route available, applying the assumed clerical savings to the same cases reduces operator labor from 40.10 to 31.19 hours per acceptance, or 22.2%. Compared with the earlier manual direct control of 38.04 hours, the reduction is 6.84 hours, or 18.0%. Direct assistance alone produces the strongest saving among the three principal strategies at 22.6%. The old direct and volunteered freelancer controls reproduce the earlier [freelancer study](../freelancer_channel/README.md).

**Optional referrals increase volume and work.** Including freelancers in the broader pool adds 0.009 simulated acceptances per batch while raising assisted hours from 30.37 to 31.19. With all channels, a batch consumes 10.70 operator hours versus 10.61 for manual direct. More studios are covered, so the improvement in hours per accepted delivery does not reduce total hours on this batch.

**The risk of no result is high.** In 70.8% of full-channel batches, no package was accepted by day 365. Across the 1,000 batches, 1,036 qualified quotes led to 487 signatures, 455 deliveries and 343 acceptances. The median interval from first contact to a qualified quote among quoted cases was 22 days. Only one package was accepted by day 60. The three checkpoints preserve unresolved cases.

| Simulated day 180 | Accepted per 100 contacted | Operator hours per acceptance | Open per batch |
| --- | ---: | ---: | ---: |
| Manual direct | 1.61 | 40.39 | 0.029 |
| Assisted direct | 1.61 | 31.26 | 0.029 |
| Assisted without freelancer referrals | 1.68 | 32.10 | 0.032 |
| Assisted including freelancer referrals | 1.68 | 33.02 | 0.035 |
| Assisted including freelancer referrals with 60–120 extra review days | 0.44 | 120.09 | 0.425 |

## When the improvement disappears

- If only half the proposed savings materialize, the full mix uses **35.89** operator hours per acceptance through day 365. Without time savings, supervision pushes it to **40.59**. Two additional correction minutes per eligible studio increase this to **43.01**.
- Under these modeled outcomes, full coverage needs to eliminate at least **52.5 clerical minutes per batch**, about 2.1 minutes per eligible studio, before charging ten minutes of supervision, to match the historical direct control. The model assumes 193.3 minutes of gross savings. This is a sensitivity calculation. It should never set a time limit for a permission, rights or technical check.
- When potential gap permissions fall to one fifth of the default, the full mix reaches 16.92 studios and uses 32.31 hours per acceptance. The benefit still comes from the time assumptions.
- Ten fresh runs at seeds 42–51 with 1,000 batches each yielded 13.3–16.9% savings for full coverage versus the matched manual direct control, below the first run. Results excluding freelance introductions were 15.6–19.4%. Direct alone was 22.4–22.7%. These runs reuse the same studies and assumptions. They check sensitivity to simulated draws only.

## What was modeled

1. The study calls the shared [channel planner](../studio/channels.py) for each public profile. It verifies the hold decision and route set before discarding company names. Anonymous cases follow the same [review sequence](../studio/licensing/growth_market.py), fixed operator vetoes and calendar rules as [the previous comparison](../studio/licensing/freelancer_trial.py). The simulation does not execute packages or confer any real approval.
2. Each profile is assigned once in one of five weekly waves. Human review stops a modeled 8%. A direct route is available to 70% of the remainder. Silence receives no retry. Every approach has the same 21% call probability. The first discussion concerns coverage only. A signed agreement, delivery, technical success and final human decision are separate simulated events.
3. In a direct gap, there is a 50% chance of one extra non-freelance route being nominated and a 70% chance of all its permission conditions being met. The nomination is uniform across the 13 other non-freelance routes. They share one possible connection per studio, avoiding 13 independent chances. Elsewhere 5% of profiles produce a duplicate or invalid lead. The freelancer option follows the previous volunteered-referral model. A quarter of gaps have a usable referral and half of those surface, with unusable tips on 5% of remaining profiles. A second nomination consumes review time. An existing non-freelance route wins any overlap. One studio can receive at most one simulated approach.
4. Each individual route row tests direct plus that one option. The broad pool keeps the union. No method can take a deal away from direct or bypass a veto. This model has no fixed staff budget. Additional contacts can only maintain or increase absolute acceptances. Individual channel differences are mostly noise. No real channel-specific supply, fees or response rates were measured. Workshop hosting, rebuilding a network, party-specific internal effort and initial setup are outside this model.
5. Operator effort is charged on screening, every nomination including failures, coordination, contact, call and scope. Failed quote, terms and delivery attempts incur the applicable effort on resolution. Pending work beyond a cutoff is excluded until resolved. Operator time sums across all attempts in all batches and is divided by accepted deliveries. Zero acceptances leave the unit rate undefined. Additional partner time assumes 20 minutes per usable intermediary introduction. The five original study holds carry no further effort, consistent with the prior comparison.
6. The report shows approximate 95% paired simulation intervals for the difference in annual hours per acceptance versus manual direct. It linearizes the two ratios of totals with batches as independent draws and omits intervals with fewer than ten batches or ten acceptances in either comparison. The interval excludes uncertainty in actual behavior, staff workload and buyer demand.

### Assumed operator minutes per occurrence

| Stage | Manual | Assisted | Task reduced |
| --- | ---: | ---: | --- |
| Screen | 8 | 5 | Reuse profile and identity fields |
| Check proposed route | 12 | 9 | Surface prior contacts, holds and missing evidence |
| Coordinate added route | 10 | 8 | Reuse the title and role brief |
| Prepare approach | 10 | 7 | Generate a tier-appropriate review packet |
| Growth call | 30 | 30 | Keep the full conversation |
| Confirm scope | 45 | 35 | Reuse coverage and buyer fields |
| Quote attempt | 35 | 25 | Structure terms once |
| Terms decision | 55 | 50 | Reuse previously checked terms and exclusions |
| Delivery review | 75 | 70 | Generate file digests and reconcile the manifest |
| Extra supervision per batch | 0 | 10 | Review exceptions |

The simulation assumes reduced administration only. Before using these assumptions for staffing, compare observed minutes for matched cases through the same channels. Record review time for incomplete and rejected cases, all partner costs, exceptions and actual acceptance evidence. No policy is changed by this study.

## Reproduce or change the inputs

Use Python 3.10 or later from the project root. Each report needs a fresh folder.

```sh
python3 -B -m studio.licensing.channel_trial --out acquisition_flow/replay --seed 41 --runs 1000
diff -rq acquisition_flow/run acquisition_flow/replay
python3 -B -m unittest discover -s tests -p 'test_channel_trial.py' -v
```

To repeat the additional seeds without writing reports, run the following.

```sh
python3 -B - <<'PY'
from studio.licensing.channel_trial import experiment
for seed in range(42,52):
    rows = experiment(seed,1000)["worlds"][0]["rows"]
    print(seed,{r["id"]:round(100*r["saved_fraction"],2) for r in rows if r["id"] in ("direct","pool","all")})
PY
```

Use `--profiles FILE` for a reviewed anonymous planning population of any size. Keep exactly one row per distinct contracting group. Strip all names and contact details. Groups with either hold remain outside the simulation. The optional `--calibration FILE` consumes reviewed aggregate inputs only. These illustrative inputs are fictional.

```json
{"namespace":"planning","reviewed":true,"as_of":"2025-01-01","records":[
  {"group":"org-1","segment":"qa","team_clue":true,"sales_clue":false,"held":false,"suppressed":false},
  {"group":"org-2","segment":"other","team_clue":false,"sales_clue":true,"held":true,"suppressed":false}
]}
```

```json
{"namespace":"planning","reviewed":true,"as_of":"2025-01-01","assumptions":{"response":{"value":0.16,"n":75}}}
```

Segments are `qa`, `tools` and `other`. The channel study accepts only the rate and minute keys listed in the report’s assumptions section. Set each value with its sample count. Rates use fractions from zero through one. Per-task savings must leave positive review time. The report distinguishes supplied aggregates from assumptions. It cannot authenticate the source of a supplied aggregate. Synthetic results remain isolated from operator learning.

The historical `studio.licensing.growth`, `studio.licensing.speed` and `studio.licensing.reach` entry points accept the same optional profiles and a calibration containing only `response`. A supplied response rate replaces route-specific response priors for the sensitivity run. Fixed rate probes, permissions, downstream assumptions and review checks stay separate. Custom lists have no fabricated studio cards. Without overrides all three seed-41 replays retain their saved output.

**Historical threshold.** The earlier 56% conversation benchmark came from a modeled break-even calculation in the speed study. Four of five learned yield pairings match the built-in channel and offer preferences. The extended-watch strategy reached 56.67% of cleared, 52.26% of eligible and 43.55% of all profiles. The current comparison prioritizes accepted deliveries and operator time. It assigns no reward to clearing that benchmark.

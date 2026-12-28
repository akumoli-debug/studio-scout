# Freelancers in Studio Scout

**Keep a studio’s direct licensing route first.** The most useful freelancer lead to investigate is an opt-in introduction to a studio without a usable business route. There is little reason in this simulation to search every unconnected studio for a freelancer. Preparation help shifts work off the operator, but increases total labor. A creator who owns original artwork or source code needs a separate buyer decision.

[Explore five strategies, six scenarios and eight cases](run/Freelancers.html) · [Review a freelancer](INTAKE.md) · [Inspect the simulated results](run/results.json)

## What a transaction could look like

| Situation | Who decides | Next step |
| --- | --- | --- |
| A freelance producer finishes a port and the studio asks about licensing. There is no direct route. | The studio names its authorized decision maker. Partnerships checks both opt-ins, the referral arrangement, any fee or conflict, existing cases and opt-outs. | If a human approves one introduction, discuss the title with the rights holder. The producer provides no files. A nonresponse, refusal or prior case ends this route. |
| An in-house producer confirms a title but struggles to estimate usable history. | The studio authorizes a freelance QA lead or technical artist for that exact scope. | The helper explains a blank counting worksheet. Studio staff check their own systems and decide which aggregates may leave. No new prospect or repository access. |
| An independent developer wants to license their own game. | The buyer first confirms whether independent works, art alone, source alone or a matched pair fit a separate brief. | Review ownership and exclusions for each component, matching revisions and allowed AI uses. A client commission or portfolio entry stays on hold. This route contributes no studio acceptance. |

For the first two roles, a useful discovery question is **“For one released version, how many fixes still have matching code and original art that your team could consider licensing, and who controls each part?”** Start with counts and gaps only. For example, if the studio finds twelve fixes, five matching revisions and two with clear internal artwork, two warrant a closer look. No rights or delivery follow from that count. Stop when even aggregate counts are restricted.

If retrieval takes substantial effort, a reviewer can consider a capped feasibility fee separately from a proposed license. Use the seller’s existing terms as a discussion starting point when available. Confirm buyer, recipient, data types, purpose, AI training versus evaluation, retention, price, exclusions and an acceptance test before any commitment. The buyer’s requirements and budget remain unverified. No proposal, payment or agreement has been made.

## What the offline comparison showed

The 30 prior studio profiles supplied 25 eligible cases per batch and five fixed holds. The table shows **synthetic outcomes through day 365** in 1,000 matched batches at seed 41. A studio counts once per batch. We assumed equal 21% conversation probabilities for direct and referred contacts, so tiny differences per contacted studio carry little meaning.

| Strategy | Studios contacted per batch | Accepted per 100 contacted | Accepted per 100 assigned | Operator hours per acceptance | Freelancer hours per acceptance | Combined hours per acceptance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Studio direct | 16.26 | 1.72 | 1.12 | 38.04 | 0.00 | 38.04 |
| Search for introductions where direct access is missing | 17.91 | 1.74 | 1.25 | 41.77 | 1.76 | 43.53 |
| Direct plus preparation | 16.26 | 1.72 | 1.12 | 37.63 | 1.56 | 39.19 |
| Search plus preparation | 17.91 | 1.74 | 1.25 | 41.35 | 3.33 | 44.68 |
| Direct plus volunteered introductions only | 17.07 | 1.73 | 1.18 | 38.88 | 0.91 | 39.79 |

**Screening is the main extra cost.** Searching uncovered 1.65 more contacts from 6.79 checks per batch. The additional 0.033 accepted deliveries fell short of the 0.064 needed to maintain operator productivity. At the same observed simulation yield, each check could consume only 1.7 operator minutes, versus 12 assumed. Checking only volunteered referrals reduced that work to 1.92 checks, including rejected leads, but also found fewer contacts. Its break-even time was 4.2 minutes. These are sensitivity calculations. Never shorten a consent or rights check to hit them.

**Time matters.** Per 1,000 simulated batches, direct produced 852 qualified quotes, 404 signatures, 378 deliveries and 279 acceptances. Only one acceptance occurred by day 60, 262 by day 180. With 60–120 extra days of review, only 71 had passed by day 180. Keep open cases visible. The old 56% conversation target plays no role in this comparison.

**The result depends on assumptions.** With no added access, searching used 42.91 operator hours per acceptance. With scarce permission it used 48.44. Even assuming a strong network with 50% coverage of gaps and 35% referred response, searching took 39.54 versus 38.04 direct. When direct coverage increased to 90%, searching added only 0.008 acceptances per batch. Ten additional equal-response runs at seeds 42–51, 1,000 batches each, reproduced the operator-time disadvantage for both referral approaches. Repeating fictional cases tests sensitivity to randomness. It provides no real-world validation.

## How to read the experiment

- Each strategy gets identical anonymous profiles, random draws, holds, timing and review rules. Five assignments enter weekly for five weeks. An additional 8% simulated human veto always stops contact. Direct availability defaults to 70% among the remainder. A quarter of otherwise inaccessible studios have a usable, permissioned introduction. The volunteered route assumes half of those surface on their own, with unusable tips for 5% of all other profiles. This fifth comparison was added after seeing the screening burden.
- Contact means one simulated approach to a studio, including unanswered attempts. Checking a referral or working on an existing case adds no contact. The direct route stays in place in all strategies. Referrals can therefore only add or tie on total acceptances. No fixed staffing budget displaces direct work. Compare productivity per 100 operator hours as a separate check.
- An approach takes three days of preparation, an introduction adds seven, and a call follows in 3–21 days if one occurs. All strategies share the same [review sequence](../studio/licensing/growth_market.py) and [parallel preparation](../studio/licensing/speed_agents.py). The study assumes the same proposed terms and a count-first conversation across routes. It does not test which offer wins.
- The simulation charges eight operator minutes per assignment, ten per contact, twelve per referral check by default, ten more per introduction, thirty per call and forty-five per confirmed scope. A quote attempt costs 35 minutes, terms review 55 and delivery review 75. Failed attempts also count when resolved by day 365. Preparation checks cost five minutes per scope. If authorized, assumed half the time, coordination costs eight and replaces thirty minutes of work. Freelancer time is twenty minutes per introduction and forty-five per preparation. No benefit to acceptance is built into help. Costs exclude network setup, work still open at cutoff, vendor rates and internal studio effort.
- Rates divide pooled totals, including unsuccessful cases. A zero denominator yields an undefined rate. The dashboard’s break-even change equals direct acceptances times the proportional change in operator time per batch. A negative threshold means a strategy saves operator time. The screening limit holds all other effort and outcomes fixed. Inputs and calculations are in [freelancer_trial.py](../studio/licensing/freelancer_trial.py).
- The simulation is isolated from operator records. It cannot verify a real receipt or train the live system. The [intake check](INTAKE.md) can reuse a current studio scope ledger. It depends on complete, reviewed aliases and opt-outs. The older workflow’s acceptance evidence, persistent suppression, clocks, scope assumptions and queue handoff still need remediation before a live pilot.

## What would change the recommendation

First verify the buyer brief and resolve those controls. If a human separately authorizes a test, assign unique contracting groups before searching, preserve the direct route, and record which referrals reached genuinely new studios. Count failed searches, duplicates, permission gaps, internal and external hours and fees. Compare readiness at 60, 180 and 365 days without changing the cutoff after seeing results. Require independently verified delivery evidence, a reproducible technical check and explicit final human approval. Keep creator-owned offers in their own report.

Only expand a referral route if extra accepted deliveries justify the additional hours and fees under the buyer’s actual budget. Treat anonymized observations as proposals for human review. No model may change permissions, evidence requirements or approvals.

## Reproduce locally

Run from the project root with Python 3.10 or later. Choose a fresh destination for each run. The interactive report opens directly from disk.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -m studio.licensing --freelancer-trial freelancer_channel/replay --first 41 --runs 1000
diff -rq freelancer_channel/run freelancer_channel/replay
```

To repeat the additional seed checks without creating reports, use this offline command.

```sh
python3 -B - <<'PY'
from studio.licensing.freelancer_trial import experiment
for seed in range(42, 52):
    world = experiment(seed, 1000)["worlds"][0]
    print(seed, {r["id"]: round(r["hours_per_delivery"], 2) for r in world["rows"]})
PY
```

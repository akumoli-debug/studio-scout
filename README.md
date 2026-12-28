# Studio Scout

Studio Scout helps teams license game source code, artwork and production records for AI evaluation. It runs locally in Python and tracks each deal from the first research lead to a delivery the buyer can verify.

In the fictional game [Night Ferry](publisher/Plain_Brief.md), the boat stops four pixels short of the pier. To test whether a coding agent can fix it, a buyer needs the movement code, ferry sprite, scene layout and replay **from the same build**. The publisher may control distribution while a contractor owns the sprite. Who can license all four pieces together?

Studio Scout puts that question ahead of asking a developer to spend a day packaging files.

## How the agents work together

The agents are Python modules that share a case record. A reviewer chooses a route, approves any outreach, reviews terms and makes the final acceptance decision. The software cannot send email, sign contracts or buy data.

| Agent | What it passes on |
| --- | --- |
| [Research and targeting](studio/channels.py) | One research brief per studio, with separate checks for each route. A publisher can clarify distribution rights. A QA partner might know which build produced the replay. |
| [Call coach](coach/README.md) | Recurring concerns from reviewed, redacted calls. The targeting and evidence agents use those themes to preview which studios and sources deserve a closer look. |
| [Approach](studio/agents/approach.py) | One draft question. When a buyer flags cost and the studio says extraction is difficult, it asks “Could you estimate preparation separately without transferring files?” |
| [Scope and pricing](blocker_lab/FIELD.md) | A checklist for the exact revision and a worksheet separating retrieval costs from the license fee. A second reviewer confirms prior work before the team reuses it. Shared issue IDs keep the same question from resurfacing at the next stage. |
| [Delivery and review](blocker_lab/WORKFLOW.md) | A file check against the signed schedule and a record of unresolved issues. Reviewers still assess rights and technical quality. The system counts signatures and accepted deliveries separately. |

**How feedback changes the next search.** In the [workflow test](tests/test_growth_workflow.py), three fictional leads from licensing desks turned out to be the wrong rights holders. The next plan flagged an earlier check of the contracting entity for that route and buyer brief. When one studio opted out, the evidence fell below the threshold and the recommendation disappeared.

## Try it on 30 studios

Run these commands from the repository root with Python 3.10 or later. The example uses saved public research and the standard library. It needs no API keys.

```sh
python3 -B run.py scout --input licensing/run/study.json --profile studio-scope-v1 --out private/queue.json
python3 -B run.py channels --input private/queue.json --out private/routes.json
```

On a fresh checkout, **25 studios qualify for research and none are cleared for contact**. Open `private/routes.json` and compare the `publisher`, `desk` and `freelancer` entries for one studio. The planner runs the shared analysis 25 times to produce 375 route plans across 15 channels.

To follow a fictional deal through all 15 routes, run the integration test. The second command runs the full offline suite.

```sh
python3 -B -m unittest discover -s tests -p 'test_growth_workflow.py' -v
python3 -B -m unittest discover -s tests -v
```

## Where the time goes

In an [offline study](blocker_lab/README.md), we replayed the same 30 profiles 80,000 times. The scenario below assumes reviewers mistakenly treated 10% of new tasks as complete and every alternative question ran into the same obstacle.

| Simulated workflow | Hours per batch | Hours per accepted delivery | Batches with no acceptance by day 365 |
| --- | ---: | ---: | ---: |
| Previous process | 19.50 | 28.91 | 50.47% |
| Delay work until the case qualifies | 18.49 | 27.40 | 50.47% |
| Also verify prior work, check scope and look for a separate permission record | 19.29 | 27.49 | 49.12% |

**Waiting saved the most time.** Delaying detailed terms and signature paperwork, along with skipping duplicate route reviews, saved about 61 minutes per batch. It didn't produce any extra deliveries.

**Access drove most of the additional deliveries.** For studios with no existing route, the model allowed a check for an independently filed studio opt-in or licensing mandate. That step accounted for 79% of additional deliveries. Without that source, 50.18% of batches still ended empty.

No field trial has measured these savings. The full process saved about 13 minutes per batch in the model. Just 30 seconds of extra work per eligible studio would use up that margin.

Open the [interactive dashboard](blocker_lab/run/Blockers.html) in a local browser after cloning. GitHub displays the HTML source.

[Operator commands](acquisition_flow/README.md#command-map) · [Review controls](licensing_review/CONTROLS.md) · [Experiment guide](REFERENCE.md) · [Independent review](blocker_lab/REVIEW.md)

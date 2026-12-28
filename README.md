# Studio Scout

Studio Scout helps a game licensing team find studios, check who controls the code and artwork, and track an opportunity through a verified delivery. It runs locally with Python 3.10 or later and the standard library.

## Try it offline

1. Clone this repository and open [the acquisition dashboard](blocker_lab/run/Blockers.html) in a local browser. Choose a scenario and compare the two test waves. GitHub displays HTML as source.
2. Read the [workflow walkthrough](blocker_lab/WORKFLOW.md) for a fictional case across 15 channels, from call coaching to final review.
3. Run the checks below from the project root. No API key or account is needed.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -m studio.growth_review
```

The review command reports `no_cases` on a clean checkout. To reproduce the latest simulation, run `python3 -B -m studio.licensing.blocker_trial --out blocker_lab/replay` with a fresh output folder.

**Scope and safeguards**  
Performance figures are simulated. Public research cannot establish willingness to license or permission to contact a studio. The research examples link to public business pages and omit direct email addresses. The workflow requires human decisions for outreach, commercial terms and final acceptance.

## False matches, shared blockers and workflow verification

Open the [new dashboard](blocker_lab/run/Blockers.html), [study](blocker_lab/README.md), [independent review](blocker_lab/REVIEW.md) and [15-route rehearsal](blocker_lab/WORKFLOW.md). Across two fresh simulation waves all five planned comparisons passed. With 10% false coverage and fully shared blockers, empty batches fell from 50.47% to 49.12% and hours per acceptance from 28.91 to 27.49. Without a separate source of permission the rate reached 50.18%. Field performance remains unknown.

The [verified preparation workflow](blocker_lab/FIELD.md) is opt-in. Use `python3 -B -m studio.growth_review` for a local review of effort, handoffs and outstanding evidence. All outreach, terms, rights and final decisions remain manual.

## Duplicate work and operator hours

Open the [overlap dashboard](reuse_lab/run/Reuse.html), [findings](reuse_lab/README.md), [independent review](reuse_lab/REVIEW.md) and [field guide](reuse_lab/FIELD.md). Shared research now runs once per eligible studio across 15 channels. Waiting for fit, reusing current preparation and resolving one documented gap per stage reduced simulated hours per accepted delivery from 30.21 to 28.69. On the same 30 profiles, 49.93% of 40,000 fresh batches had no accepted delivery by day 365, down from 51.04%. The 95% simulation interval crosses 50%. The real effect is unknown. All approvals remain manual.

## Buyer objections and combined agent results

Open the [buyer dashboard](buyer_lab/run/Buyer.html), [study](buyer_lab/README.md), [independent review](buyer_lab/REVIEW.md) and [prospective field protocol](buyer_lab/FIELD.md). In 20,000 fresh simulated batches on the same 30 profiles, the acceptance example, itemized quote and buyer decision packet together lowered the empty share from 52.305% to 48.025%. When half the matched work duplicated an existing check, 50.725% remained empty. These effects depend on assumptions. The operator workflow can record prospective assignments, real objections and mandatory stops under human review. No outreach or deployment occurred.

## Scope, offers and pricing

Open the [commercial dashboard](commercial_lab/run/Commercial.html) and [methods and findings](commercial_lab/README.md). Three agents tested 175 combinations on the same 30 profiles. Two follow-up waves tested a choice of equivalent examples and an optional fee indication. The moderate simulation lowered the share of batches without a day-365 acceptance from 61.38% to 52.82% and reduced operator hours per acceptance from 33.69 to 29.11. High flexibility reached 48.15%. No seller terms or buyer prices have been validated. No outreach or policy deployment occurred.

## Rights-holder access and accepted deliveries

Open the [empty-batch diagnostic and 30 studio checks](rights_access/run/Rights.html), [paired scenarios](rights_access/README.md) and [operator feedback guide](rights_access/LEARNING.md). The original simulation produced 708 empty batches per 1,000. Even universal permitted coverage left 668 empty. A narrower proposal with added research for missing routes produced 644 empty batches in the possible-benefit scenario. More paperwork hurt in the adverse scenario. All performance figures are synthetic.

Use `case new --method` for prospective access tracking and `channels --brief` with the same reviewed buyer request to see updated review tasks. The operator workflow never sends messages or activates a policy.

## Current acquisition workflow

Open the [operator time dashboard](acquisition_flow/run/Channels.html), [command map](acquisition_flow/README.md) and [test record](RUN_REPORT.md). The same targeting, evidence, approach, coaching and review steps work across 15 routes. Freelancer introductions are optional. A single opportunity connects the queue to three separate human decisions, a local package check, the funnel and feedback proposals. No action is sent or activated.

Across 1,000 synthetic replays of the same 30 public profiles, the assumed time savings reduce hours per accepted delivery from 40.10 to 31.19 with identical route coverage. The [study](acquisition_flow/STUDY.md) includes no-savings and rework scenarios. No real deliveries or labor savings have been observed. The 56% conversation threshold was a modeled break-even. Use accepted deliveries per 100 contacted, logged operator hours per accepted delivery and time to quote.

The current offline suite has 406 tests. Run `python3 -B -m unittest discover -s tests -v`. The earlier reports and demonstrations below preserve the historical experiments. Use the [human review controls](licensing_review/CONTROLS.md) for case work.

## Freelancer acquisition channels

Open the [freelancer comparison](freelancer_channel/run/Freelancers.html) for five strategies and eight fictional review cases. The [results and methods](freelancer_channel/README.md) measure accepted deliveries and labor. Direct licensing used less combined time per acceptance than any freelancer route in the equal-response simulation. The [read-only intake](freelancer_channel/INTAKE.md) can reuse a studio scope register, check introductions and preparation authority, and separate creator-owned offers. Real buyer requirements, rights and commercial outcomes remain unverified.

## Timing and conversations

Compare [60 timing, route and offer combinations](reach_lab/run/Reach.html). The [study notes](reach_lab/README.md) cover the 56% target, monthly accepted licenses, two independent test batches of 1,000 replays each and sensitivity to missing signals. All timing and performance outcomes are fictional. No contact or action is enabled.

## Licensing timelines

Open the [offline bottleneck dashboard](speed_lab/run/Speed.html) to compare nine schedules, inspect a proposed one-scene license for each eligible title and test the conversation rate needed for a new offer. The [experiment guide](speed_lab/README.md) explains the timing assumptions, staff limits and cases where early work backfires. The [separate read-only diagnostic](speed_lab/WAITS.md) measures reviewed milestones. No simulated choices are activated.

## Growth call simulation

Explore the [64 approaches and 30 studio cards](growth_lab/run/Growth.html) and [timing, choices and limitations](growth_lab/README.md). The experiment uses fictional buyer and studio dialogue, five simulated markets and checkpoints through day 365. Five studio holds remain in place. No operator decisions are activated.

## Game studio partnerships

Open the new [30-studio comparison](licensing/run/Study.html) and [results and replay guide](licensing/README.md). The public screen is separate from the fictional learning environment. Both methods tied on both public checks when applying the same eligibility holds. Use the [new review requirements](licensing_review/CONTROLS.md) before relying on any previous operator case. The older reports below are historical snapshots.

Start with the file **demo/Studio_Scout_Lab.html** in a desktop browser. No server, packages, API keys or account are needed for the demo. The code requires Python 3.10 or newer. Run commands from this folder, replacing python with python3 if necessary.

## Publisher shortlist

Open the [ten publisher briefs](publisher_screen/run/Publishers.html) for public evidence, business routes and a specific unsent proposal per organization. The [sample and methods](publisher_screen/README.md) distinguish the 326 directory sites from the separate targeted search that produced the shortlist. No publisher acceptance is recorded.

## Willingness to license

The [offline research report](willingness/run/Willingness.html) compares traditional licensing against paid developer editions, tutorial bundles and other channels. Inspect 49 listings, the ten-page follow-up and separate fictional trials. The [methods and operator guide](willingness/README.md) explains the optional discovery experiment and its three human reviews. No seller commitment was observed.

~~~sh
python3 -B run.py scout --willingness --out private/offers-queue.json
python3 -B run.py willingness --out private/willingness-replay
~~~

## Evidence lab and human approvals

Open the [offline Evidence Lab](evidence_lab/run/Evidence_Lab.html) to inspect the signal map, compare four learning agents under market changes and rehearse the three human checkpoints. [Methods and results](evidence_lab/README.md) cover the synthetic RL environment. The [operator guide](evidence_lab/OPERATOR.md) covers separate approval of the outreach draft, commercial review and final outcome. No email sender or purchase mechanism is connected.

~~~sh
python3 -B run.py signals
python3 -B run.py rl --out private/rl-replay
python3 -B run.py lessons
~~~

## Connected acquisition agents

Open the [acquisition experiment](acquisition/full/Acquisition.html) and switch between aligned, unrelated, reversed and sparse publisher outcomes. The [small pilot](acquisition/small/Acquisition.html) and [feedback guide](acquisition/README.md) show how each proposed change earns or loses its place. All results are synthetic.

~~~sh
python3 -B run.py agents
python3 -B run.py acquisition --out private/acquisition-full
~~~

The call coach proposes a research direction. Targeting, evidence selection and the publisher question each have a separate comparison against the current policy. Standalone publisher snapshots cannot activate changes. The current case reports recheck evidence before proposing feedback. The original commands work without call guidance.

## Call coach

Open the [interactive coach](coach/preview/Call_Coach.html) to rehearse a growth or publisher objection. Compare asking a question with showing an example, then inspect the reviewed outcomes. The [sales wiki preview](coach/preview/sales_wiki.txt) uses invented calls analyzed by the Mac’s on-device language model. [Intake and feedback instructions](coach/README.md) cover Gong and Chorus file formats, model limitations and the guarded Notion sync. Nothing has been published.

~~~sh
python3 -B run.py coach
python3 -B run.py coach --engine apple --out private/coach-apple
~~~

The first command uses portable offline rules. The second requires a supported Mac with Swift and an available on-device language model. Both use fictional calls by default.

## Publisher pilot

Open [License one move](publisher/One_Move.html) locally. Select **Send the ferry** to see exactly which code, original art, layout and replay a publisher might quote. The [project review](PUBLISHER_REVIEW.md) covers the findings, proposed opt-in introductions and remaining gaps. The [offline test guide](publisher/README.md) includes the plain-text comparison and explains how the loop handles reversals and missing results.

~~~sh
python3 -B run.py publishers --compare format
python3 -B run.py publishers --compare source
~~~

Both commands use invented outcomes, print a report and exit. They leave the original demo and operator feedback untouched. The original rebuild commands below overwrite demo files. To preserve the reference, skip those commands and use a new output directory for any new simulation.

## Completed Codex run

The new **Results** tab compares the reference benchmark and a separate market-change stress test. **1:1 research** includes a switch between first contact and an invited follow-up, two drafts per eligible case, and a source ledger. The original seven prompts are retained in CODEX_PROMPTS.md. Use demo/WALKTHROUGH.md for the one-minute narrative. RUN_REPORT.md links each task to its output.

Run **python run_all.py** from the extracted project to rebuild the bounded experiments, contract fixtures and notebook with Python 3.10+. It rewrites generated files in demo/ and finishes without installing any watcher. The original benchmark and stress test each use 20 seeds, so allow time for both. The reference benchmark, provider fixtures and stress summaries embedded in the Results tab are fixed. Changing the controls only adjusts the interactive experiment.

The expanded supply intake ranks documented availability of code, art and traces. This ranking drives the **Studios** tab and demo/supply/ranked.csv. The original separate score based on source mentions remains accessible from the scout command and demo/queue.json for comparison. Public records were supplied in the original project and were not refreshed. No signatory or license has been verified.

## Show the idea in one minute

1. Open **Studios**. Find Catafractum. Its catalog offers source code and assets. Ask whether a private evaluation could include the matching tile art, one reveal function and recorded input/output examples. Confirm commercial scope and automation first.
2. Open **1:1 research**. Pick the first fictional partner. Click **Compare baseline**, then **Show current**. The control selects a menu update. The trained ranker selects the replay fix that relates to the requested package. Select the opt-out case to see a hold. All of the people in this tab are fictional.
3. In **Learning lab**, click **Run again**. Raise the minimum validation gain and try another round. Each model can keep its earlier weights if a candidate falls short.
4. In **Rights**, check the missing original visual assets box and then switch to training. The evaluation-only agreement no longer covers the request. This is a checklist simulation. A named person, an email address and a storefront listing never establish permission.

## Run locally

~~~sh
python -B -m unittest discover -s tests -v
python run.py simulate --seed 41 --rounds 8 --size 60 --test-size 240 --out private/seed41-check
python run.py sandbox
python run.py scout --out private/queue.json
python run.py draft data/invited.json --out private/fictional.json
python run.py rights data/scope.json data/manifest.json --use training
python run.py discover epic puzzle
~~~

The simulation writes experiment.json and a standalone browser notebook in the chosen output folder. Omitting --out overwrites the reference in demo/. The separate rehearsal runs mock provider responses with network access blocked for the workflow. The sandbox trains on 900 local fictional feedback events, checks duplicate ingestion and rolls back in a temporary folder. No background service starts. The scout includes 13 researched leads from the original work sample. Its ranking is a research priority. None are confirmed partners, and zero licenses have been purchased.

## What changes with feedback

| Component | Inputs and output | Adaptation |
| --- | --- | --- |
| Discovery and ranking | Search queries, supplied public listing text, studio contacts and permission clues produce a ranked queue. | Learns which observable features predict a rights-qualified quote. |
| Contact routing | Official business links and domain checks identify review routes. Apollo can corroborate a known professional. | Identity, opt-outs and domain checks stay fixed. |
| AI-powered 1:1 outbound research | Two correctly attributed sources produce a reviewable draft, subject and evidence ledger. | A logistic model selects the evidence pair. A second chooses a question for the role. A local renderer works offline. An optional OpenAI call writes the opener. |
| File rights | An explicit manifest is checked for code, art, traces, approvals, purposes and matching revisions. | Missing evidence always blocks progression. Human approval stays mandatory. |
| Feedback controller | Local reviewed events are grouped by studio and compared with the current models. | Only sufficiently improved weights are saved. Supports freeze, resume and rollback. |

All weights are numeric. The system never rewrites its own code, fine-tunes the language model, changes permission rules or sends email. The local renderer uses templates and short extracts or basic grammatical transformations. Verify attribution and phrasing before relying on any output. The optional language model is required to retain two source excerpts. A person must still catch unsupported claims.

## How to interpret the experiment

Each of eight rounds presents 60 fictional studios. The program compares candidate weights using a fixed group of 180 separate cases. Each metric must gain at least one percentage point before its model is promoted. The 240 test examples use different names and topics and are scored after promotion decisions. The browser uses the same pre-generated examples and performs the numeric updates locally. Python performs the full text extraction and fixed regression checks. The browser reuses the resulting evidence, draft variants and gate status. Treat the twelve known edge cases as regression tests.

Each evidence case offers four possible source pairs. The data generator knows which one matches the intended package. Similar distractors and ambiguous records sometimes cause mistakes. The question learner sees responses to randomized approaches and is scored against fictional individual preferences. The studio score measures how many of the top quarter have a simulated qualifying outcome. It is unrelated to actual sales performance.

Run **python benchmark.py** for 20 repetitions at seeds 41 through 60. The results are saved in demo/benchmark.json. The numbers below are mean percentages across those runs.

| Simulated decision | Control | Learned | Better / unchanged / worse |
| --- | ---: | ---: | ---: |
| Evidence pair | 25.00 | 72.21 | 20 / 0 / 0 |
| Preferred question | 34.35 | 73.77 | 20 / 0 / 0 |
| Qualified studios in top quarter | 76.00 | 76.67 | 9 / 5 / 6 |

The ranking result is inconclusive. The model performed worse on six seeds. Keep the human-weighted studio order until actual reviews support a change. The production commands never load the simulated model. Variability across these runs represents the generator only. Before relying on a real model, evaluate on future unobserved studios, check group balance and opt-outs, and compare against the existing process.

## Historical learning sandbox

For the current acquisition workflow use `python3 -B run.py lessons`. It rebuilds feedback from valid case evidence on each review. Keep this older watcher separate. It rejects reserved `case-` events.

A watcher polls a private directory. This process runs locally until you stop it. No task was installed on your device.

~~~sh
python run.py watch --cycles 0 --seconds 30
~~~

Write one JSON object per file to private/inbox using an atomic rename after the file is complete. Use new anonymous event IDs and one consistent group ID per legal company. Never place names, text, addresses or credentials in feedback. The anonymous shape below is illustrative. Do not treat it as real feedback.

~~~json
{"agent":"style","event_id":"evt-714","group":"org-37","x":{"persona":"technical","style":"scope"},"y":1}
~~~

- **pair** uses a draft's feedback feature object. Set y to 1 if a reviewer verifies both sources and the connection to the ask, or 0 for a wrong pair.
- **style** uses the question actually presented. Choose `variant_feedback[0]` for the first draft or `variant_feedback[1]` for the second. The older `feedback` field refers to the first draft only. Skip the style label when no style entry exists. Label a documented relevant positive response as 1 and a definite negative response as 0. Avoid treating silence, missing data or an opt-out as a training signal. Apply suppression independently. A pilot should randomize approaches and track selection bias.
- **lead** uses the scout record's features dictionary as x. Label 1 for a comparable quote covering all required rights, 0 for a confirmed inability to provide it. Uncertain records remain unlabeled.

Replace both REPLACE markers and the null label in the feedback template. Reserve demo- and fiction- prefixes for simulations. A duplicate event with the same content is ignored. Conflicting data stops the batch. The operator must correct the input before resuming. Keep the state directory private. The process checks group-separated validation with both outcomes, at least 24 training companies and 12 validation companies per learner. It fits on the cumulative training group and promotes only if mean squared probability error falls by at least 0.005 on validation and the fixed checks pass. These are prototype settings, not a guarantee of generalization. The source selector and question selector use the resulting scores for ranking.

Each learner now waits for its own new labels before fitting again. The lead model also needs a higher qualified share among the top quarter of validation companies. It uses the queue's score, the best-scoring title for each company and average credit at tied ranks. This affects the scout command only. The supply table in the original lab keeps its fixed evidence ranking.

~~~sh
python run.py control freeze
python run.py control resume
python run.py control rollback
~~~

Stop the loop with Ctrl+C. Rollback restores the last promoted set and freezes changes. State and audit history live in private/state/active.json. Keep backups and restrict access. Check that there is no active process before clearing a stale writer lock. Use distinct directories for trials. No automatic deployment is configured.

## Integration boundaries

See INTEGRATIONS.md for the exact technical setup and provider documentation. Read DEALS.md for listing ingestion and file checks, QUALITY.md for the edge cases and CODEX_PROMPTS.md for seven follow-up tasks. The project uses fictional data for its experiments and the public studio records solely as research leads. The 90-day internal evaluation scope is an illustration. Training, resale, client access and broader rights would require their own review. Human approval of a signed agreement and secure technical acceptance are outside this program.

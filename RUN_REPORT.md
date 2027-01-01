# Studio Scout | Offline validation

The original demo passed 64 tests. The audited snapshot passed 212. The local baseline before connecting the channels passed 237. The connected workflow passed 281. The rights-holder study passed 308, the commercial study passed 325, the buyer study passed 342 and the reuse study passed 371. The shared-blocker study passed 406. The research queue passed 415. The five-studio review and pilot passed 438. The structured conversation suite passed 458. The current offline suite passes **503 tests**. No live provider, outreach, export, purchase or legal approval was used.

## Hybrid offer review

[Interactive results](agent_room/hybrid/index.html) · [Recorded model exchanges](agent_room/hybrid/recording.json) · [Full counts and intervals](agent_room/hybrid/results.json) · [Replay instructions](agent_room/README.md#repeat-the-hybrid-experiment)

An empty batch means **zero accepted deliveries by day 365** across the same 30 profiles. Five stayed on hold. Every workflow in a comparison saw the same simulated opportunities, timing, approvals and constraints. These are repeated draws on 25 eligible profiles. No field results were collected.

**First test.** The commercial agent saw aggregate outcomes from 2,000 earlier randomized batches (seed 5041). A reviewer selected checks and proposed an offer in each of 16 fictional conversations. The choices were frozen before two 2,000-batch runs (6041 and 6042). The simulator changed an offer only when two simulated scope observations agreed with the alternative. This is a proxy for human corroboration.

| Initial experiment under moderate assumptions | Empty batches | Accepted deliveries | Hours per acceptance |
| --- | ---: | ---: | ---: |
| Original adaptive rules | 55.15% | 2,360 | 29.52 |
| Preparation and AI-selected checks | 50.15% | 2,743 | 28.95 |
| Also allow corroborated offer changes | 50.15% | 2,739 | 29.10 |
| Preparation and all three checks without AI | 48.05% | 2,885 | 28.14 |

The reviewer picked local preflight and omitted the itemized quote all 16 times. Of 6,222 simulated challenges, 230 changed the offer. Those changes produced four fewer acceptances in total. The reviewer also called every claim contradicted. It correctly classified 5 of 16, misclassified all five unknowns and flagged all six supported claims. The recorded exchanges and the original miss remain in the demo.

**Follow-up.** We chose the full workflow after looking at the first test and ran two new 5,000-batch waves (6141 and 6142). Preparation permits a second equivalent example and a voluntary fee indication. All three checks stay in place. They cover a passing example, an itemized quote and the buyer’s evidence packet. AI can raise concerns only. Each task review and each different offer after scope costs three simulated operator minutes. Model runtime is excluded.

| Follow-up under moderate assumptions | Empty batches | Qualified quotes | Signed | Accepted | Accepted per 100 contacted | Hours per acceptance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original adaptive rules | 54.65% | 16,130 | 8,913 | 6,009 | 3.00 | 29.09 |
| Full workflow without AI | 47.80% | 18,131 | 10,813 | 7,264 | 3.62 | 28.01 |
| Full workflow with advisory AI | 47.80% | 18,131 | 10,813 | 7,264 | 3.62 | 28.29 |

Each row uses the same 200,448 simulated contacts. The advisory workflow cleared the target in both waves. Empty shares were 48.14% and 47.46%, with upper 95% Wilson bounds of 49.53% and 48.85%. The combined interval was 46.82% to 48.78%. The intervals capture simulation noise only. Under moderate assumptions a check addresses the real constraint 70% of the time and a match resolves 30% of remaining disagreements. A mismatch costs 2% of successes.

**Limits.** With half the matching work duplicated, 50.59% of batches remained empty. With no incremental response to the extra work, 54.65% remained empty. Neither passed. The advisory model had no path to change outcomes by design and added about 17 minutes per accepted delivery under moderate assumptions. This experiment cannot establish that the warnings improve human decisions. A useful next measurement is how many warnings an independent reviewer can verify and act on before a quote, alongside time spent and final acceptances.

## Free-form discussions and cross-case memory

[Compare the recorded conversations](agent_room/experiment/index.html) · [Method and commands](agent_room/README.md) · [Results](agent_room/experiment/results.json)

**Keep the existing commercial policy as the default.** Under the moderate simulation, memory helped the language model but the original rules produced more accepted deliveries with fewer modeled hours. The on-device discussion remains optional and advisory.

| Decision method | Quotes | Signed | Accepted | Accepted per 100 contacted | Empty batches | Hours per acceptance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original adaptive rules | 1,549 | 855 | 578 | 2.86 | 56.1% | 30.10 |
| Peer AI without memory | 1,289 | 701 | 468 | 2.32 | 62.5% | 35.48 |
| Peer AI with memory | 1,330 | 751 | 504 | 2.50 | 60.7% | 33.52 |
| Historical winners without AI | 1,437 | 809 | 537 | 2.66 | 58.6% | 31.82 |
| Fixed plan | 1,387 | 704 | 476 | 2.36 | 62.5% | 34.33 |

All rows use the same 20,196 simulated contacts and 4,757 simulated calls across 1,000 paired batches of the same 30 profiles. Five remained on hold. Earlier simulated outcomes came from 2,000 randomized batches on those same profiles with a different seed. Hours exclude model runtime and extra review of AI output. No real contact, acceptance or time saving was observed.

Memory changed 12 of 16 selections. It added 0.178 accepted deliveries per 100 contacts versus AI alone (paired 95% simulation interval +0.064 to +0.293). It lost 0.366 versus the original adaptive policy (−0.476 to −0.256). With uninformative objections, the memory advantage over AI alone fell to +0.069 (−0.040 to +0.178). With no behavioral effect, every method produced 476 acceptances.

**Where the model lost ground.** In this simulator the old rules explicitly match the question and offer to the reported concern. The AI with memory picked the corresponding offer in six of 16 contexts and used the same generic offer in nine. An exploratory check substituted one AI choice at a time into the original rules while keeping the other two fixed. Changing just the offer reduced accepted deliveries from 578 to 539, changing just the question to 561 and changing just the price to 562. These effects interact and should not be added. The simulator favors matching its own categories. This exercise cannot establish that those categories predict real decisions.

**Review risks.** One generated response asserted an outside repository existed without supporting evidence. In a separate eight-agent rehearsal the rights agent asserted a bundled license despite pending authority, and the approach agent repeated its question after a critique. The replay preserves both failures. Generated messages are never credited as evidence. Only current, feedback-permitted human reviews can contribute to operator memory. New source checks, file verification, opt-outs and revocations can invalidate it.

The 21 added tests use fictional cases and local stubs. The separate on-device run produced 32 scored conversations with two free-form replies and a constrained selection each, plus the nine-turn rehearsal. The saved replay reproduced byte for byte. Both desktop and mobile browser checks covered all contexts and three market assumptions.

## Agent conversations

[Replay eight fictional cases](agent_room/README.md) or inspect the [20 conversation tests](tests/test_agent_room.py). Each of the 15 routes preserved the existing outreach review fingerprint on its fictional case. The tests also cover challenges, revised questions, conflicting rights, opt-outs, changed approvals, file verification and the final human decision.

A separate offline check ran all 450 combinations of 30 saved profiles and 15 routes. Five excluded studios accounted for 75 holds. Research did not support 325 other combinations. The remaining 50 lacked verified permission. No conversation cleared contact. These are checks of the workflow, with no measured change in licensing results or staff time.

## Five new studios and a working code-and-tickets pilot

[Partner map](https://akumoli-debug.github.io/studio-scout/#partners) · [Evidence and method](licensing/network/README.md) · [First run](licensing/network/first_run.json) · [Revised run](licensing/network/current.json)

The rules were committed before the planner author reviewed the five names. A separate researcher supplied facts and credited relationships. The previous workflow produced one fallback question. The new planner prepared four direct openings from three question patterns. One studio fell below the team-size threshold. Six remaining partner credits covered three distinct studios. With the credits removed, the planner proposed no introductions. No studio was cleared for contact.

The first pass assumed too much about internal development tools and repeated the same request across partner roles. After revising those general rules, the six credits produced five distinct introduction requests. Coverage did not change. The revised pass reuses the same five cases. This is a functional check, with no measured increase in acquisition.

The browser’s counts and partner order matched the Python planner for all 256 combinations of four available partners and four studios that could already be in the pipeline. Desktop and phone checks covered both research views, the opt-in brief, the publisher hold, both pilot paths, the archive path and withdrawal after a changed file. The original study replayed byte for byte starting at seed 41.

The new [pilot profile](acquisition_flow/QA_PILOT.md) uses one 30-day buyer-only evaluation snapshot with redacted tickets and studio-owned code. [Python tests](tests/test_qa_pilot.py) run the fictional 40-fix deal from a QA referral and a licensing desk through signature, file checks and separate human approvals. Reviewers still need to establish rights, inspect embedded content and verify actual counts. The browser exercises a scripted case, separate from operator state.

## Research queue and branching demo

We reran the scout and channel planner on [the same 30 titles](licensing/study/frame.json). The original seed-41 study, including its 20 seeds and 64 cycles, reproduced byte for byte. The [new comparison](licensing/route_comparison.json) concerns what happened when the study reached the acquisition planner. The earlier desk study used a different baseline.

- **Before.** The prior pipeline at `8d64bab` gave each of the 25 eligible studios 9.76 points and the same scope question. It broke ties alphabetically.
- **After.** The planner preserves each studio’s research question and applies the [study rubric](studio/licensing/agents.py) to reviewed evidence. The 25 eligible titles span ten scores. Five research holds remain in place. All 30 are blocked from contact.
- **Alternative routes.** A reviewer wrote [one candidate approach per eligible title](data/studio_paths.json), including a source, a role, a proposed offer and a reason to stop. The agent matches those notes to the studio, domain, title and evidence. It does not infer a private relationship. Of 375 channel checks, 50 have a research question and 325 have neither a priority nor an opening.
- **Weighting.** A documented relationship keeps the original research score, a production process gets 75% and a public clue gets 50%. The 3, 8 and 14 cases in these groups are editorial judgments. These weights have no demonstrated predictive value.
- **Checks.** Removing the cited source, replacing the domain or setting an opt-out independently stopped the planner for each of the 25 eligible titles. [Nine regression tests](tests/test_research_board.py) also cover stale IDs, missing annotations, publication safeguards, questions for new titles and reproduction of the public data.

The comparison joins the saved outcomes after scoring. The original and revised top tens had 10 and 9 documented visual fixes, respectively. Both had 6 examples of structured reporting guidance. Averaging over possible tie orders gives 9.2 and 9.0 fixes, and 3.6 and 5.5 reporting examples. The reporting measure was exploratory. The labels were already known from earlier research, so this retrospective check cannot establish a conversion improvement. See the [study protocol](licensing/study/PROTOCOL.md) for exclusions and limitations.

The [interactive demo](https://akumoli-debug.github.io/studio-scout/) reads a static board generated from saved public notes. The [fictional case](https://akumoli-debug.github.io/studio-scout/#case) separately exercises a full archive, a desk pilot and a QA referral pilot. Browser checks cover the publisher hold, inadequate art rights, rejection of live access, separate reviews, changed files and reapproval. The pilot’s day 30 and archive’s day 123 are scripted outcomes. They do not predict time to close.

For a field test, compare a direct-only review with a direct-plus-alternative review across comparable studios. Track independently verified introductions, accepted deliveries per 100 studios contacted, operator hours per acceptance and coverage per delivery. Keep pilots and archive licenses separate. No field experiment has taken place.

## False matches, shared blockers and growth operations

[Dashboard](blocker_lab/run/Blockers.html) · [Results](blocker_lab/README.md) · [Independent review](blocker_lab/REVIEW.md) · [End-to-end tests](blocker_lab/WORKFLOW.md) · [Field controls](blocker_lab/FIELD.md)

Each of five simulated conditions cleared the planned failure and labor criteria across two 40,000-batch waves and their pooled results. The most difficult combined condition produced 39,294 empty batches out of 80,000 versus 40,375 with the prior plan. Hours per acceptance fell from 28.91 to 27.49. Timing alone saved about 61 minutes per batch. With all revisions the saving narrowed to 12.66 minutes. An independent source of permitted access contributed 1,710 of 2,162 additional acceptances. When an opt-in gave ordinary response and needed a separate authority receipt, the second-wave failure interval crossed 50%.

The suite added 35 tests. The 15-route integration rehearsal covered the call coach, qualification, verified preparation, independent file checks, final approval, feedback, suppression, corrections and consolidated operator review. Both the prior study and all four new output files reproduced byte for byte. The original workspace passed its reference checks before packaging. The licensing study bundled here uses a new random stream name and has been rebuilt with its own matching figures. A local Chromium check rendered the dashboard with external requests blocked. No operator state was created. Synthetic decisions, mock connectors and fixture timing do not validate real readiness.

## Duplicate preparation and operator workload

[Dashboard](reuse_lab/run/Reuse.html) · [Original duplication](reuse_lab/AUDIT.md) · [Methods and results](reuse_lab/README.md) · [Independent review](reuse_lab/REVIEW.md) · [Field guide](reuse_lab/FIELD.md)

On the original 20,000 overlap simulations the control reproduced 10,145 empty batches and 13,450 accepted deliveries. The new strategy left 9,911 empty. Across 40,000 additional paired simulations on the same 30 profiles, the empty share moved from 51.0425% to 49.93%. The 95% simulation interval spans 49.44–50.42%. Hours per batch fell from 20.11 to 19.76. Hours per accepted delivery fell from 30.21 to 28.69. Deferral and reuse alone saved time without changing any acceptance. Shared blockers, false coverage and adverse reactions each lifted failures above half in separate sensitivity tests.

The revised planner keeps all 15 routes with 25 shared preparations. The suite adds three channel, 14 field, nine simulation and three numerical tests. The prefilled forms never grant approval. The five new artifacts and the preceding buyer study reproduced byte for byte. All 124 prior reference checksums matched. No operator case was created.

## Buyer decisions and independent review

[Dashboard](buyer_lab/run/Buyer.html) · [Simulation findings](buyer_lab/README.md) · [Independent review](buyer_lab/REVIEW.md) · [Field instructions](buyer_lab/FIELD.md)

The previous model reproduced 1,811 voluntary declines across 9,056 buyer decisions. It has no verified refusal reasons. On fresh draws the combined acceptance example, itemized quote and buyer packet produced 47.87% empty in validation and 48.18% in replication. The pooled 48.025% result came with 14,502 accepted deliveries versus the matched control's 12,762. Only 25 of the net 856 additional productive batches exceeded the sum of standalone gains. Duplicating half the relevant work raised the empty share to 50.725%.

The reviewer separated compulsory spending limits from voluntary objections and identified a conflicting seller-refusal label. Both corrections were tested. The prospective workflow rehearsed 25 invented eligible groups and five holds with a common clock. It keeps withdrawals, unresolved results and human approval gates separate. Actual field performance is unknown.

The suite added eight simulation and nine field tests. All four buyer output files reproduced byte for byte. The earlier commercial study regenerated exactly and the checksums of 116 saved reference files matched. A local Chromium check rendered the dashboard with external requests blocked. No operator state was created.

## Scope and commercial agreement

[Dashboard](commercial_lab/run/Commercial.html) · [Study and reproducibility](commercial_lab/README.md) · [175 combinations](commercial_lab/run/discovery.csv) · [Individual tests](commercial_lab/run/holdout_options.csv) · [Follow-up comparisons](commercial_lab/run/choices.csv)

The seed-41 reference exactly recovered the earlier 613 empty batches, 698 signatures, 479 acceptances and 34.16 hours per acceptance. The leading fixed combination failed confirmation. Across 3,000 fresh batches on seeds 71–73, contextual questions and offers reduced the empty share from 59.47% to 53.63%. The pricing agent retained the assumed reference fee in every context. The simulation rewards correctly matched interventions by design.

A follow-up on seeds 81–83 and a repeat on 91–93 tested an optional alternate example and voluntary fee indication. Under partial flexibility, 3,169 of 6,000 batches were empty compared with 3,683 under the prior proposal. Signature counts increased from 4,342 to 5,641 and acceptances from 2,922 to 3,812. Labor per acceptance fell from 33.69 to 29.11 hours, while labor per batch increased. High flexibility produced 48.15% empty batches. Its repeat alone had a 95% simulation interval extending to 50.26%. All outcomes and amounts are hypothetical.

The full suite added six pricing tests and eleven commercial experiment tests. The new report reproduced byte for byte in a second directory. The SHA-256 checks on 110 existing reference files matched. The offline dashboard rendered all 30 studio cards, price comparisons and the pooled buyer diagnostic in local Chromium with external requests blocked. No private operator state was created.

## Verified access and learning

[Dashboard](rights_access/run/Rights.html) · [Methods and results](rights_access/README.md) · [Operator feedback](rights_access/LEARNING.md) · [Six-seed comparison](rights_access/run/replications.csv)

At seed 41, the earlier simulated 708 empty batches included 341 without a quote, 272 with a quote but no signature and 95 with a signature but no acceptance. A separate count found that 95 of the 708 had at least one rights or recipient hold. These are different classifications. The earlier model never measured access to a responsive rights holder.

Under explicitly assumed benefits, checking authority and narrowing the offer produced 407 accepted deliveries. Adding targeted research for unresolved routes yielded 433, and researching all eligible studios yielded 479. The original delivered 343 and the new verification-only control delivered 313 in 1,000 matched batches. Full research also increased labor per batch. Under adverse seller reactions the full combination fell to 222. All commercial outcomes are synthetic.

The operator path now binds the verification method and commercial approach before results, checks scope-specific evidence independently, and updates the next matching research plan on replay. A final acceptance needs separate evidence. No actual operator records were created. The workflow cannot authenticate reviewer IDs, independently verify legal authority or prove behavioral improvement.

The full offline suite added 12 authority tests, six feedback tests, five paired simulation tests and four public evidence tests. A second run through `python3 -B -m studio.licensing.holder_trial --seed 41 --runs 1000 --repeat-seeds 6 --out FRESH` matched all four saved files byte for byte. All 104 prior reference files remained unchanged. The dashboard was rendered locally with external connections blocked.

## Connected acquisition run

[Command map](acquisition_flow/README.md) · [Interactive dashboard](acquisition_flow/run/Channels.html) · [Simulation assumptions](acquisition_flow/STUDY.md) · [Human controls](licensing_review/CONTROLS.md)

The 30 saved research profiles produced 375 internal plans across 25 candidates and 15 channels. Five holds remained in force. No public record qualified for outreach. Separate invented cases passed all 15 routes through review, signed schedule matching, local file checks, final approval, feedback replay and withdrawal. The two command-line examples took 38–39 inputs after importing reviewed documents. Preparing those documents and measuring operator effort remain separate tasks.

An additional licensing-desk case used `code-and-art-v1` for a matching revision without chat, layout or replay files. It remained open after the package check on day 46, passed independent final review on day 70 and received no acceptance credit at the 60-day snapshot. Both the studio-records and code-and-art profiles retained the same five holds and produced zero contact approvals in the public screen. This tests the workflow only. The simulation uses the same response and downstream assumptions across offers.

The seed-41 simulation ran 1,000 matched batches. With all routes available and identical outcomes, manual work took 40.10 hours per accepted delivery and the assisted estimate was 31.19 hours, a 22.2% reduction. Against manual direct sourcing at 38.04 hours the estimated saving was 18.0%. With no clerical savings the assisted estimate rose to 40.59 hours. In 70.8% of full-coverage batches there was no acceptance by day 365. All figures are synthetic.

Use accepted deliveries per 100 contacted and logged hours per acceptance. The older 56% conversation threshold was a modeled break-even. Its 180-day watch reached 56.67% of cleared studios, about 52.3% of eligible studios and 43.6% of the full 30. Four of five learned pairings matched assumptions. Keep that historical result separate from case evidence.

### Verification

- `python3 -B -m unittest discover -s tests -v` passed all 281 tests. The five added suites cover audit regressions (11), profiles and routing (9), all-channel cases (10), complete CLI handoffs (5) and paired trials (9).
- Fresh `python3 -B -m studio.licensing.channel_trial --out FRESH --seed 41 --runs 1000` and `python3 -B -m studio.licensing.reach --out ANOTHER_FRESH --seed 41 --runs 1000` runs matched the saved HTML and JSON byte for byte. The 100 pre-run reference files including the demo were unchanged. The new dashboard was checked locally at desktop and phone widths.
- Reviewer IDs are unauthenticated. An asserted receipt earns no delivery credit. A hashed receipt establishes a matching local inventory, while people remain responsible for technical validation, rights, privacy and final disposition. The buyer scope and time assumptions still require external validation.

### Change record

- `run.py`, `studio/cases.py`, `channels.py`, `flow_cli.py` and `funnel.py` connect research, reviewed coaching aggregates, human gates, package checks, status, work logs, reporting and the feedback preview. `studio/agents/calls.py`, `coordinator.py`, `signals.py` and `studio/review.py` keep call suggestions, publisher evidence and historical training separate.
- `studio/checkpoints.py`, `package_check.py`, `suppression.py`, `eligibility.py`, `publishers.py`, `clock.py`, `ledger.py`, `contracts.py` and `handoff.py` implement dated human reviews, cross-case vetoes, evidence checks and isolated errors. `data/offers/`, `studio/offers.py`, `deals.py`, `discovery.py`, `supply.py`, `pipeline.py` and `outreach.py` implement product fit, queue handoff and tiered review.
- Under `studio/licensing/`, `scope.py`, `__main__.py`, `freelancers.py` and `waits.py` distinguish reportable records from eligible imports. `planning.py`, `growth.py`, `growth_market.py`, `speed.py`, `reach.py`, `reach_market.py`, `channel_trial.py` and `channels.html` support reviewed scenario inputs and labor sensitivity. Current documentation is in the root guides, `licensing_review/CONTROLS.md` and `acquisition_flow/`.
- Existing tests now expect stage-appropriate queue checks instead of premature file verdicts (`test_loop`, `test_agents`). Standalone comparisons cannot activate policy (`test_agents`). Checkpoint fixtures use independent IDs and actual file bytes. Duplicate cases are identified separately (`test_rl`). A valid late review can continue while fresh outreach still expires (`test_licensing_controls`). Art counts can be independent of linked code (`test_licensing_scope`). Date-dependent fixtures across the ledger, outreach, willingness, control and freelancer tests now use the shared UTC clock. No live behavior was tested.

## Freelancer review

The [offline comparison](freelancer_channel/run/Freelancers.html) covers five strategies and six hypothetical scenarios. In 1,000 simulated batches at seed 41, direct licensing took 38.04 operator hours per accepted delivery. Searching for introductions took 41.77, reviewing only volunteered referrals took 38.88, and preparation help took 37.63 plus 1.56 freelancer hours. [Methods and limits](freelancer_channel/README.md) explain the tradeoffs. The new [intake](freelancer_channel/INTAKE.md) grants no authority and records no outcomes. Earlier sections below describe the original demo.

## 1. Agent lab

Open demo/Studio_Scout_Lab.html in a browser. On **1:1 research**, use **Training comparison**, then **Compare baseline** and **Show current**. The public prospect queue and this fictional partner are separate.

| Observation | Original selection | After eight rounds |
| --- | --- | --- |
| Commit subject | Update replay menu and language settings | Fix replay drift by recording boat inputs on each simulation tick |
| Podcast | Our replay menu now has larger text. | Our replay tests use a single crossing so we can spot a boat drifting off course. |

### Original draft

Hi Tavi,

I noticed your change to update replay menu and language settings. On the podcast, you mentioned that your replay menu now has larger text.

I’m proposing a paid pilot covering one replay script, matching boat sprites and a short input trace. The scope is 90 days of internal AI evaluation only, with no training or onward sharing.

Could your team isolate that interaction for a pilot?

Best,
[Sender]

### Trained selection

Hi Tavi,

I noticed your change to fix replay drift by recording boat inputs on each simulation tick. On the podcast, you mentioned that your replay tests use a single crossing so you can spot a boat drifting off course.

I’m proposing a paid pilot covering one replay script, matching boat sprites and a short input trace. The scope is 90 days of internal AI evaluation only, with no training or onward sharing.

Could your team isolate that interaction for a pilot?

Best,
[Sender]

The opt-out case returned **hold**. Reason given by the agent — Opt-out or missing contact status. It produced no draft.

Seed 41 used 480 fictional training cases, 180 validation cases and 240 separate test cases. Evidence matching went from 26.67% to 72.92%. Question fit rose from 30.83% to 72.92%. Studio ranking finished unchanged at 81.67%. These are generated task scores. The repeated benchmark is in demo/benchmark.json.

## 2. Outbound agent

Compare the two messages and their clause-level evidence under First contact and Invited partner. The first uses a permitted studio announcement and a matching podcast excerpt. The second uses an opted-in commit subject and a matching podcast excerpt. Both include an optional interview cross-check in the offline rehearsal. Review demo/business_ledger.json and demo/partner_ledger.json.

## 3. Company intake

The previous studio research produced ten priorities, two reserves and one unverified cross-domain contact hold. See demo/supply/ranked.csv, top_ten.csv and reserves.csv. A separate example merges four synthetic input records into three candidate groups. The parent and alias audit trails are in both output folders. No studio's willingness or legal capacity to license the files was established.

## 4. Mock contracts

The provider drill in demo/contracts.json exercised 15 cases. It simulated 14 Apollo responses, two GitHub responses and five Clay responses across success and failure conditions. There were zero network attempts. Podcast and studio records were local examples. OpenAI language generation was only exercised with test doubles in unit tests. Local drafts use ranked evidence and text templates. See CLAY_FIELDS.md for the field map and manual resolution workflow.

## 5. Feedback stress test

Across 9,600 generated training contacts, the experiment observed 6,242 usable outcomes. 2,442 had missing feedback and 916 arrived too late. It discarded 1,140 redundant events. Resetting the studio model at the market shift scored 82.25% compared with 82.75% under continued learning. The 95% paired bootstrap interval for the difference was −2.34 to +1.42 percentage points. The reset lost nine, tied four and won seven runs. Keep the existing process pending stronger evidence. Fixed holds produced zero false drafts over 180 repeated checks of nine test cases. The deliberately worse model was rejected. See STRESS.md and demo/stress_audit.json.

## 6. Permission scope

The only complete hypothetical file schedule was eligible for human review for internal evaluation. Five alternatives stayed on hold. The fixed trace and wrong-answer check are recorded in demo/rights.json. See DEALS.md.

## 7. Present the work

Use demo/WALKTHROUGH.md or the included one-page PDF. The suggested experiment compares the same offer across two sourcing channels. None of those approaches have been made.

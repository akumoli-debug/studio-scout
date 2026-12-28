# Growth calls for game data partnerships

[Open the offline dashboard](run/Growth.html) · [30-studio rehearsal guide](STUDIOS.md) · [All results](run/results.json) · [Training and paired test counts](run/learning.json) · [Earlier 30-studio study](../licensing/README.md)

**Decision for an internal pilot.** First test a private QA demonstration, one question about a resolved visual defect and a preview controlled by the studio. Keep the simpler paid license available. The adaptive approach was stronger in the main simulated market and weaker when studios preferred straightforward terms. None of these results measures real seller interest.

## The conversation to rehearse

**Introduction.** At a permissioned QA session, show the [invented ferry bug](../licensing_ferry.md). One repair looks correct in the reported scene but fails on two unseen variants. A studio can recognize a similar problem without exposing any of its work.

**Buyer discovery.** Which model decision would change if an evaluation could tell apart a genuine repair and a fix that only works for one image? Establish the failure, observable pass condition, named recipient and acceptable use before pursuing a studio.

**Scope.** The exercise tests a hypothetical 90-day paid internal AI evaluation involving matched code, original visuals and test history. It excludes training, resale, onward sharing and player data. It is an independent proposal for discussion, separate from [the wider studio brief](../licensing/SCOPE.md). No term, purchase, studio relationship or buyer mandate is represented as approved.

**Opening question**

> Think of one visual bug your team fixed. Could a tester still link the ticket to the old build, original art, code change and passing replay?

**Offer.** Let the studio mark a blank inventory locally. It can rule out whole systems, contractors, third-party assets and sensitive records. Discuss only categories and rough counts it permits. No code, credentials, recordings or documents change hands. A specific paid license would need separate approval.

**Example of a useful answer.** A fictional producer says the team can find tickets and changes but no synchronized inputs. Record the gap, check whether the buyer actually needs inputs, and pause that request if the answer is yes. Preserve the studio’s history as a separate opportunity. A missing replay reveals no willingness to license.

## What the agents learned in the model

The introduction uses only prior research. The question uses a stated buyer requirement. The offer responds to an invented studio objection classified by the [existing local call coach](../studio/coach.py). These choices are separate. The dashboard lets a reviewer vary the three conditions independently.

| Signal available at that point | Choice after training and confirmation |
| --- | --- |
| Documented QA workflow | Show a broken build at an opt-in QA clinic. |
| Production tooling or files | Ask about an introduction at port sign-off, conditional on permission from both sides. |
| Thin public detail | Offer an archive review after a release. Identify gaps using a blank checklist. |
| Buyer wants proof or integration | Trace one resolved bug from issue to passing replay. |
| Buyer needs clear rights | Ask what remains after excluding outside work, tools and player material. |
| Buyer worries about effort | Ask what a producer could verify in an hour without granting access. |
| Studio worries about separating one scene | Consider returning a reusable regression test alongside the paid pilot. |
| Studio worries about confidentiality or ownership | Start with a studio-controlled preview. |
| Studio has little capacity | Pause if requested. Test a separately approved, capped feasibility fee for staff time only if invited. This does not purchase a license. |

The three alternative offers are hypotheses. The model assumes the purchaser covers standard extraction and processing. The proposed feasibility option concerns additional studio labor, with no commitment to pay.

### Two studio-specific rehearsal examples

The [existing evidence cards](../licensing/run/Study.html) supply questions to investigate. The guest lines and obstacles in this exercise are invented. They are rotated across cards for practice, independently of modeled outcomes.

- **SCS Software** — A possible QA question is whether a map placement issue can be traced to a prefab version, corrected build and original studio artwork. Rehearse returning an automated regression check. No map or original file is requested. [Map QA](https://blog.scssoft.com/2026/06/under-hood-in-game-map-qa.html)
- **11 bit studios** — A port or migration retrospective could ask which older toolchain still runs one scene. Rehearse a studio-owned list of available versions before discussing any access. [Engine transition](https://11bitstudios.com/pl/the-reveal-of-frostpunk-1886/)

## Results by day 180

**Synthetic mean accepted licenses per cohort of 25 profiles.** Each license requires a simulated signature, delivery, technical reproduction and final human review. The control uses direct discussion, a broad inventory question and a standard paid pilot. The fixed strategy is the single combination chosen in training. Adaptive uses the three contextual decisions frozen before testing. Retraining uses new fictional experience in each changed market.

| Scenario | Direct control | Best fixed from training | Adaptive | After fresh training |
| --- | ---: | ---: | ---: | ---: |
| Production fit | 0.215 | 0.480 | 0.915 | 0.915 |
| No strategy effect | 0.252 | 0.252 | 0.252 | 0.252 |
| Longer contract review | 0.039 | 0.061 | 0.067 | 0.077 |
| Easy quotes, weak delivery | 0.215 | 0.149 | 0.201 | 0.599 |
| Simple terms preferred | 0.563 | 0.106 | 0.095 | 0.563 |

In the main scenario, adaptive beat control in 521 of 1,000 paired runs, tied in 463 and lost in 16. The median was one accepted license. The middle 80% spanned zero to two. The chance of zero in this model was **38.5%**, versus 61.3% for fixed and 81.2% for control. These percentages describe repeated fictional worlds using the same profiles. They cannot be used as individual studio probabilities.

**Which choice mattered?** Holding everything else at control, adapting only the question yielded 0.383, only the introduction 0.339 and only the offer 0.323. The joint effect includes interactions. Across the 64 fixed combinations, the best test mean was 0.480. Archive office hours with the same question and offer came close at 0.463. Such small differences are weak grounds for choosing a winner.

**What failed?** The easy-quote scenario produced 3.146 quotes for adaptive versus 0.955 for control, yet fewer final acceptances. After fresh training, the offer agent returned to the standard pilot for all four studio concerns. When studios prefer simplicity, the original approach wins over the frozen policy. Revert to control if an added benefit attracts interest without usable deliveries. No learned choice is deployed.

## How long to allow

Use roughly **four to six months** for a first planning window and **nine to twelve months** to observe slow deals. Allow for no completed license. These are scenario windows, with no promise of delivery. The clock starts at the first internal review of the batch. Five opportunities enter review each week for five weeks.

| Milestone in the main adaptive scenario | Median calendar day among cases reaching it by day 180 |
| --- | ---: |
| Studio conversation | 37 |
| Scope established | 44 |
| Qualified written quote | 57 |
| Signature | 104 |
| Delivery | 125 |
| Technical and final acceptance | 131 |

The first acceptance arrived at a median day 126 among cohorts that had one by day 180. That conditional measure excludes the 385 cohorts with no acceptance by then. At day 60, the model had 1.630 quotes and zero acceptances per cohort. At day 120 it had 0.288 acceptances. By day 180 it had 1.362 signatures, 0.915 accepted licenses and 0.261 conversations still active. Open cases may already appear at an earlier milestone.

With long review, **1.644 cases per cohort were still active at day 180**. The adaptive mean rose from 0.067 accepted at day 180 to 0.906 at day 270 and 1.093 at day 365. The median among all cases accepted by day 365 was day 230. The same market looked much worse when judged too early. Silence and in-progress cases never become confirmed refusals.

### Sources and timing assumptions

- We use 14–28 days from signing to delivery, with a modeled 15% chance of another 14–42 days for complications. The extra delay and separate 3–10 day acceptance step are our assumptions.
- Ironclad’s media benchmark reports an average 41-day execution period, measured from creation to signature. It is a broad industry comparison. We use a triangular 14 / 35 / 74 calendar-day distribution with that mean, plus a simulated 23% chance of 30–90 extra days. The long-review scenario adds another 60–120 days. Time alone never resolves missing authority. [Media benchmark](https://ironcladapp.com/resources/articles/decoding-contract-value-leakage-fintech-business-media) · [Measurement definition](https://ironcladapp.com/resources/reports/2025-contracting-benchmark-report)
- Other timing assumptions include 3–21 days to a conversation after introduction, route lead times of 0–28 days, 3–10 days to scope and 2–11 days to a quote plus 0–12 days for offer complexity. The model charges introduction friction for a porting partner and models unavailable introductions explicitly. It assumes sufficient reviewer capacity once launched.

## How to interpret the experiment

1. Use the same 30 public records. Keep Motion Twin, Positech Games, Weather Factory, Rebellion and Introversion Software on hold. Retain 25 provisional research profiles. Current eligibility, ownership and consent remain unverified. The calendar simulation uses anonymous feature groups only. No test label is attached to a real company.
2. Compare four routes, four questions and four offers. The [playbook](../studio/licensing/growth_calls.py) defines every option and invented turn. The local coach recognizes controlled phrases. Real speech, ambiguous objections, poor transcription and competing buyers could reduce fit.
3. Train on 196,608 invented assignments in 24 balanced batches. The first 12 explore, the second 12 confirm. Each 30-day batch contributes only its assigned outcomes after 180 simulated days. The [learner](../studio/licensing/growth_learning.py) updates after each mature batch. Its separate practice runs never feed back. These accelerated training volumes are computational stress tests, unrelated to the expected number of meetings.
4. Optimize cohort yield at day 180. An accepted case earns credit. A veto before outreach gives none and creates no training exposure. Unanswered attempts remain in the introduction denominator, with unresolved counts preserved. Only held conversations contribute question or offer exposure. Require at least 100 exposures per compared choice, a unique initial winner and a subsequent advantage over control. This rule is a screening heuristic. A single 25-assignment rehearsal left 39 combinations untested, supported zero changes and could never meet the confirmation requirement.
5. Freeze the decisions. Use 1,000 fresh simulated cohorts with matched launch slots, random draws and vetoes. All 64 combinations see the same conditions in the main market. Changed markets test the three policies and separate retraining. The [market assumptions](../studio/licensing/growth_market.py) deliberately make technical channels and matched objections useful in the main world. The learner can recover those assumptions. It cannot discover real licensing intent from invented outcomes. Contact rates, conditional effects, review pass rates and costs are uncalibrated. This compares counts, not financial returns.
6. Preserve human decisions. Real activity would require explicit permission, source, suppression, entity, recipient, title, permitted-use, security, rights and technical checks. [Manual controls](../licensing_review/CONTROLS.md) and [studio scoping](../licensing/SCOPE.md) remain separate. There is no transport, operator write, purchase, activation or scheduled follow-up in this experiment.

For a future authorized pilot, vary one question at a time with the same route and offer. Measure answered scope questions and elapsed days early, then reconcile signatures, technically accepted deliveries and unresolved cases at 180 and 365 days. A 25-studio test can establish feasibility. It cannot support a 64-way live optimization.

## Reproduce offline

Use a fresh output directory from the project root. No third-party packages are needed.

~~~sh
python3 -B -m studio.licensing.growth --out growth_lab/replay --seed 41 --runs 1000
python3 -B -m unittest discover -s tests -v
~~~

The saved report is local. Each new run starts from scratch. The [learning record](run/learning.json) includes both training waves, update history, changed-market policies and paired test counts.

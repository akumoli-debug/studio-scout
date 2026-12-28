# Evidence and failure tests

[Decision memo](README.md) · [Worked studio assessment](STUDIO_CARD.md) · [Offline audit script](recheck.py)

## What the rankings establish

The [directory screen](../publisher_screen/README.md) retained 326 websites, followed up 71 and received 379 excerpts from 68. Fifteen domains mentioned both source and art. The saved review found no verified joint offer in those hits. Indexing, language and company overlap limit coverage. The 326 are websites, not verified independent companies.

The [ranker](../publisher_screen/build.py#L18) sorts ten preselected candidates from a separate targeted comparison of 15 organizations. Across the ten, three have positive AI precedent points and three have the named file-pair bonus. **Zero have both.** The evidence categories measure different things. The observations cannot estimate a licensing probability.

### Reassessing all ten for the buyer

I applied the [provisional studio brief](../licensing/SCOPE.md) to the [saved evidence](../publisher_screen/research.json). These are research decisions. **None of the ten dossiers establishes the full combination of current commercial activity, stable staffing and control of the relevant company records.** That is a documentation gap. A separate offer for original production history could change the decision even when a particular marketplace product is excluded.

| Prior rank and organization | Recommended disposition and the decisive uncertainty |
| --- | --- |
| 1 · The Overbounds | Check for existing representation first. The recorded AI commercialization framework is relevant. Check the actual studio, revenue title, scope of intermediary rights and availability of development records before counting new supply. |
| 2 · BeamNG | First technical investigation in this set. The company describes over 60 staff. Its replay format records a simulation and may break after updates. Verify operating history, aligned inputs, matching builds and separate authority for the engine. [Team](https://www.beamng.gmbh/team/) · [Replay documentation](https://documentation.beamng.com/getting_started/replay/) |
| 3 · Vojoy Games | Keep as an original mobile production lead. Establish which title was built in-house, who retains the history and whether a stable team supports it. |
| 4 · Polar Games | Set aside the marketplace product. Check whether a separately developed, revenue-producing title has studio-owned production records. |
| 5 · AceKnight97 | Hold. A project tied to a released title leaves team size, seller identity, publisher authority and asset origin unresolved. |
| 6 · Blender Studio | Consider as a reproducibility example. Determine incremental private coverage and control beyond the publicly available project. |
| 7 · DoonDookStudio | Separate in-house work from acquired resale rights. Ask whether original issue tracking and version history came with any acquisition. |
| 8 · Famobi | Identify the originating developer for one title. Distribution rights alone leave technical custody open. |
| 9 · Fenris Creations | Investigate controlled research separately. Its offline EVE collaboration supports a research route. Verify any constraints on another collaboration and access to studio records. [Company announcement](https://www.eveonline.com/news/view/eve-online-and-ai-research) |
| 10 · Catafractum | Hold the generic bundle. Identify the legal entity, revenue title, production team and records before assigning priority. |

The [earlier willingness test](../willingness/README.md) also failed to replicate a maintenance signal for named visuals. Keep updates as a reason to verify compatibility. Resist inferring intent from distress, layoffs, public code, silence or general AI interest.

## Findings that matter before live use

The [operator procedure](../evidence_lab/OPERATOR.md) already separates human outreach, terms and final checks. The checkpoint code has no sender or payment action. The following results used **temporary invented cases with simulated reviewer decisions**. They show where a person can be presented with an ineligible packet or where the learner could count the wrong event.

| Priority | Reproduced behavior | Acceptance test for a fix |
| --- | --- | --- |
| Block live outreach | With opt_out true and other flags clear, [discovery](../studio/agents/willingness.py#L58) holds. The [approach path](../studio/checkpoints.py#L62) allowed a packet and ultimately one acceptance credit. The [legacy draft](../studio/outreach.py#L34) also produced drafts in separate tests of opt_out, external_opt_out and suppressed. | One suppression decision across every route. A positive or contradictory flag blocks contact preparation, review and new action credit. Require current status, identity and permission. Preserve historical decisions separately. |
| Block reliance on accepted outcomes | Changing only the fictional license recipient to an unrelated lab still produced one accepted credit after the three simulated approvals. [Rights](../studio/deals.py#L229) checks a recipient is present. [Final review](../studio/checkpoints.py#L141) checks seller, title, revision and evaluation scope. | Bind the named buyer, the buyer’s role, allowed use, recipient access, agreement, file hashes and technical receipt to one reviewed request. Alter any field and require new review. Keep evaluation, training and transfer distinct. |
| Improve reviewer visibility | The [review code](../studio/checkpoints.py#L176) produced three different stage decisions but one identical preview. Separate terms and outcome files exist. | Give each reviewer the corresponding terms or final evidence, exact changes and prior decision alongside the fingerprint. |
| Correct the feedback history | Advancing only the outreach clock by 91 days turned one reviewed fixture into a hold in [lessons](../studio/checkpoints.py#L229). | Separate dated evidence of what happened from eligibility for another action. Respect revocation and retention limits. Report stale or removed cases separately from actual failures. |
| Check what changed | With a single evidence pair, standard and guided previews differed only in the actions field. The [learner](../studio/checkpoints.py#L260) credits the assigned setting. | Preserve the original assigned groups for comparisons. Also record whether the cited pair, selected studio or message changed. Report identical outputs separately. |

### Can a buyer grade the demo?

The [docking test](../publisher/Docking_Test.html#L140) demonstrates the problem vividly. Algebraically, placing the ferry at pier minus left padding minus 51 gives zero gap for **all three** exports without reading a single pixel. The scoring code uses the same constant. The [acceptance drill](../studio/acceptance.py#L6) repeats fictional integer addition and skips real packages. Neither establishes an independently tested game delivery.

For a future approved evaluation, freeze a pre-fix build and hide the answer and grader. Hold canvas size and left padding constant while changing the visible hull width. Measure contact from the rendered scene at tick 60. Require an independent reviewer to reproduce the failure, reject the constant shortcut, pass the reference repair twice and preserve an unrelated control. Keep near-duplicate fixes from the same title out of the held-out test set. This is an optional downstream product test, separate from studio qualification.

## What the learning experiments show

**All results here are synthetic.** In the [short discovery experiment](../studio/agents/discovery_trial.py#L52), 96 training slots produce four batch decisions with a two-cycle delay. In all 100 saved pilots only two of six channels had resolved observations. A route with no observations was selected 27 times. Reversing the five alternatives while keeping direct first and holding seeds and market assumptions fixed changed **84 of 100 choices**. The baseline replay matched every saved pilot record. This stress test applies to the short pilot only.

| Saved longer discovery scenarios · 48,000 simulated slots each | Direct accepted | Frozen policy accepted |
| --- | ---: | ---: |
| Aligned | 3,469 | 5,127 |
| Neutral | 3,469 | 3,469 |
| Higher quote rate, poor delivery | 3,469 | 2,490 |
| Direct route stronger | 3,469 | 2,610 |

In the third scenario the learned policy produced 13,138 quotes versus 10,139 while losing 979 acceptances. The [call-guided test](../acquisition/README.md) gained 1.52 percentage points when aligned and lost 1.12 after reversal. In the separate [four-agent environment](../evidence_lab/README.md), all four choices share a delayed reward. Success cannot isolate which agent helped. Run each proposal in shadow, balance early assignments, require resolved observations before preferring a channel and allow abstention. Keep the existing manual vetoes.

The [matched comparison](../studio/publishers.py#L96) needs at least two waves of ten complete pairs, or **40 different companies** in the best case. Even then, five wins to zero in the second wave give a two-sided sign-test probability of 0.0625, short of confirmation. Ten leads can test execution. Estimate the number of informative pairs needed for an efficacy study after observing baseline rates and missing outcomes.

### How each agent should earn a change

| Agent | Feedback that would justify testing a change |
| --- | --- |
| Call coach | Human-confirmed buyer requirement or supplier constraint, with a date and scope. Keep the two groups separate. |
| Discovery | New, reviewer-accepted studios per hour after removing existing opportunities and common ownership. |
| Targeting | Confirmed scope and operator rejection reasons from comparable studios. |
| Evidence | Which claims about source, visuals, linked history and time alignment survived verification. |
| Approach | Which approved question resolved the specific uncertainty and how much work the seller incurred. |
| Final reviewer | Signed scope, verified delivery, rejection causes and buyer reuse. Humans retain authority over rights, contact, terms, acceptance and activation. |

Use a new experiment identifier for the studio brief. Keep the [existing internal evaluation offer](../publisher/Plain_Brief.md) and its outcomes separate. Preserve unknowns, vetoes and losses. No public or synthetic result should enter operator learning.

## Reproduce locally

From the project root, run the following with Python 3.10 or newer.

~~~sh
python3 -B -m licensing_review.recheck
python3 -B -m unittest discover -s tests -v
~~~

The audit reads saved comparisons, checks the ferry scoring formula and replays short trials. It uses the isolated test fixture for controls and never reads the operator case directory. Human source assessments and the proposed pilot remain separate from the script.

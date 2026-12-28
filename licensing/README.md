# Studio Scout | Game studio licensing

**Independent prototype · 26 December 2026 · Local review only**

[Open the interactive comparison](run/Study.html) · [Read the 30 studio cards and results as JSON](run/study.json) · [Review the original audit](../licensing_review/README.md)

## Decision

Use the new screen to identify missing evidence and rule out poor fits. **The 30-studio test did not demonstrate a ranking advantage once both approaches applied the same eligibility checks.** The strongest candidate for a subsequent experiment is the first question a reviewer asks. Neither a real sales effect nor actual savings in reviewer time have been measured.

The [provisional brief](SCOPE.md) defines this independent simulation. No buyer has supplied a purchase commitment.

## What changed for the team

The new screen looks for evidence of continuing production teams, commercial releases, development history, testing and technical capabilities. The next step is a metadata question about one title. A QA or production lead could estimate how many internal issues point to a pre-fix build, change, test result, original visual revision and synchronized inputs. A rights reviewer would independently check custody and scope. No file requests, outreach, referrals or real approvals were made.

- **Discovery** screens out earlier names and domains. Parent and signatory checks remain open.
- **Qualification** holds apparent size mismatches, title transfers, excluded material and any suppression flag. Published information cannot mark a studio as verified.
- **Targeting and evidence** compare the old intake score with a separate production-history rubric. Inspect a studio to see its evidence, role to verify and one proposed question.
- **Approach and call coach** can preview a different question and ranking from a reviewed aggregate. Buyer requirements influence the task. Supplier concerns narrow the request. Silence, public evidence and all rehearsals remain outside operator learning.
- **Human review** remains responsible for contact, terms and acceptance. An independent [scoping ledger](SCOPE.md) can count confirmed scope, buyer offer, seller quote, signature, technical acceptance, repeat request, all-attempt costs and reviewer time. Missing information stays unknown.

## What happened on 30 real studios

The [frozen frame](study/frame.json) contains 30 deliberately selected PC game studios with one named title each. It is a convenience sample of developers with visible releases. An exact name and domain check found no overlap with the original intake, publisher screen or willingness audit. That check cannot establish independence of parent companies. Historical team counts and sales need refresh. No actual willingness, accepted license or studio-controlled archive was verified.

A separate reviewer received the names and titles without scores. The first test looked for a documented visual repair. An additional exploratory check looked for published bug instructions requesting version details, reproducible steps or diagnostic artifacts. The second was added after the first proved very common. Sources and individual misses are included in the [primary](study/holdout.json) and [exploratory](study/secondary.json) panels. The ranking code sees neither label.

| Evidence in the first ten | Original | New | Original with the same holds | New with the same holds |
| --- | ---: | ---: | ---: | ---: |
| Visual repair | 8 | 9 | 9 | 9 |
| Structured bug instructions, exploratory | 5 | 6 | 6 | 6 |

We excluded a reused source for Introversion on the first test and Subset on the second. Before these exclusions the visual counts were 9 and 9. Overall there were 27 independent visual hits and 11 independent instruction hits. The latter include one indexed-only positive for RimWorld. A missing hit means unobserved. The two methods share seven top-ten studios. The old ordering loses Positech, Introversion and TaleWorlds from the top ten. Shiro, Ludeon and Re-Logic enter. Five of 30 require a hold under the new criteria.

The original arm calls the actual [supply scorer](../studio/supply.py). We did not collect contact records. Commercial file offers and direct catalog bonuses were unobserved, so that arm relies on documented technical cues. This limits the comparison with a richer catalog search. Both arms had the same evidence and ten slots. We did not time two human analysts. Ten studios tied at the original cutoff and four at the new cutoff. Random tie ordering gives expected visual counts of 8.4 and 9.0 and reporting counts of 4.0 and 5.5. See [protocol and limitations](study/PROTOCOL.md).

### Three useful decisions

| Research case | Evidence | Unresolved question |
| --- | --- | --- |
| Facepunch Studios | Rust has documented replay controls. [Demo documentation](https://wiki.facepunch.com/rust/Demos) | Are internal recordings paired with a specific build and timestamped inputs? |
| SCS Software | The company describes map QA work and a production pipeline. [Map QA](https://blog.scssoft.com/2026/06/under-hood-in-game-map-qa.html) · [Asset tools](https://www.scssoft.com/projects/scs-blender-tools?lang=en) | How many internal reports still link to a prefab version and a corrected build? The primary search missed a concrete visual repair here. |
| Introversion Software | The original developer records the sale of Prison Architect. [Title history](https://www.introversion.co.uk/prisonarchitect/) | Hold until title rights and ownership of the historical production records are reconciled. |

## Can the agents improve?

**All delivery numbers below are synthetic.** Each cell counts accepted deliveries per 8,000 simulated review opportunities. A repeated profile is not a new company. No modeled outcome is assigned to a real studio.

| Assumed market | Original | New fixed | Learned on aligned market | Trained again in this market |
| --- | ---: | ---: | ---: | ---: |
| Workflow history predicts delivery | 471 | 548 | 869 | 869 |
| No signal | 718 | 718 | 718 | 718 |
| High quotes, weak delivery | 591 | 672 | 294 | 708 |
| Buyers prefer packaged files | 810 | 553 | 399 | 542 |

**What drove the change?** In the aligned simulation, changing only the ordering moved acceptances from 471 to 470. Changing only the question moved them from 471 to 534. The learned policy reached 869. Removing the resolved-issue question reduced that result to 689. Removing coaching reduced it to 677. Reverting discovery alone left it at 869. The model assumes focused questions and objection handling can help. Only a real comparison could establish those effects.

In the quote trap, the frozen learner produced 3,239 quotes and only 294 acceptances, compared with 1,549 quotes and 672 acceptances for the fixed screen. Removing the learned question brought acceptances to 728. Fresh training helped here but still lost to the original method under file demand. **Keep the original route available.** Require a fresh comparison before preferring any change.

### Experiment mechanics

- Each of five learners tests one alternative against its fixed decision on matched fictional situations. Feedback arrives two batches later. A confirmed usable delivery earns one point, known failures zero. Vetoes, unknowns and unchanged decisions give no learning credit. They remain in all-attempt accounting.
- Each agent sees 64 batches of 32 paired trials per seed. The first and second halves must each have 32 observed changes and more wins than losses. Provisional choices update only inside the simulator. Paired counterfactuals are possible here because both outcomes are generated. In real work a company cannot be assigned both arms. This minimum is a simulation heuristic, not a statistical approval rule.
- Over 20 aligned seeds, the alternative was selected zero times for discovery and targeting, twice for evidence and 20 times each for approach and coaching. The full [per-cycle audit](run/learning.json) includes support, identical outputs, unknowns, provisional changes, evaluation and one-at-a-time removals.
- Training uses invented pairs. The frozen comparison uses anonymous feature combinations from the 25 rows surviving the same hard holds. The policies choose ten profiles, repeated 40 times across seeds 41–60. Random draws are paired by seed and review slot. The neutral world is an exact no-effect control. Refreshed policies train on separate fictional episodes before evaluation. Neither public validation label enters the simulator.
- The [environment](../studio/licensing/arena.py) separates eligibility vetoes, unresolved cases, scope, indicative quotes, human commercial review, signing, technical checks, human final review and repeat demand. Evaluation cost assumes 15 minutes per attempt, 30 more at scope, 30 at quote and 90 at signature. One unit per minute plus 300 per signature and 50 per acceptance gives the modeled cost. Training trials are excluded. These units do not represent prices or observed human throughput.

## Audit fixes

- All recognized suppression fields now block drafts and review. Human review shows stage-specific evidence, binds the recipient, role, permitted scope and technical receipt, and preserves dated history while blocking stale action. Identical outputs retain group assignment without earning agent credit. **Existing approvals require reinspection** under the [updated operator format](../licensing_review/CONTROLS.md). Human references cannot establish identity or verify private files by themselves.
- The [separate discovery replay](discovery/Willingness.html) balances exploration and abstains when evidence is sparse. Reversing the alternatives changed 0 of 100 short decisions, previously 84. The revised policy proposed a route in 31 runs, retained direct in four, tied in five and lacked support in 60. Synthetic aligned short-pilot acceptances fell from 3,926 to 3,668. Under the quote trap they rose from 3,245 to 3,368. The original reports are preserved.
- The [fictional ferry evaluator](../licensing_ferry.md) rejects the original and both shortcuts. The reference repair passes all five cases twice and preserves the unrelated control. The [local receipt](run/ferry/reviewer/receipt.json) covers invented fixtures only.

## Replay offline

From the project root, use Python 3.10 or newer and fresh output folders.

~~~sh
python3 -B -m studio.licensing --out licensing/replay --first 41 --seeds 20 --cycles 64
python3 -B run.py willingness --out licensing/discovery-replay
python3 -B -m licensing_review.recheck
python3 -B -m studio.ferry_audit --verify licensing/run/ferry
python3 -B -m unittest discover -s tests -v
~~~

For future authorized records only, use `python3 -B -m studio.licensing --scope private/scope.json` for the anonymous ledger or `python3 -B -m studio.licensing --coach private/aggregate.json` for a local preview from a reviewed operator call report. The two modes print advisory results only. No policy is automatically activated. Nothing sends, signs, purchases, refers or transfers data.

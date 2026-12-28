# From growth calls to publisher acquisition

Open the [full experiment](full/Acquisition.html) or [small pilot](small/Acquisition.html). Try **Market reversal** and **Acquisition** to see the failure and recovery. Both use invented publishers, fictional outcomes and the existing [on-device call rehearsal](../coach/preview/Call_Coach.html). Zero real companies were contacted or acquired.

## What changed

The coach picked two unresolved issues from the rehearsal. Two growth companies still wanted evidence of value. One publisher still objected to extraction work. The publisher tie was broken by the larger number of reviewed resolutions. Each agent gets its own proposed change. The existing decision remains active until that change earns publisher acceptance evidence.

| Agent | Independent action | Feedback and limits |
| --- | --- | --- |
| [Call coach](../studio/agents/calls.py) | Identify the leading reviewed blocker separately for growth and publisher calls. | Corrections and explicit cleared or blocked outcomes update the signal. The [practice loop](../coach/README.md) separately tests ask-first vs show-first. Silence and the model’s own predictions earn no credit. |
| [Targeting](../studio/agents/targeting.py) | Test whether a publisher with a cited regression replay and matching code and art should move ahead of a catalog listing. | The existing lead learner checks quote quality at the top of the queue. A separate matched comparison decides whether the call-based ranking improves accepted licenses. |
| [Evidence](../studio/agents/evidence.py) | Prefer an example of a replay and expected frame over a generic production detail, among already corroborated pairs. | The pair learner uses attribution reviews. The new comparison tests the effect of changing that detail alone. |
| [Approach](../studio/agents/approach.py) | Ask whether a bug ticket can identify the input and expected frame without sharing files. | The style learner keeps its role-specific feedback. The new question is evaluated separately from the original question and other variants. |
| [Acquisition review](../studio/agents/coordinator.py) | Compare standard and guided decisions for one agent at a time. Keep or withdraw the research preference based on fresh publisher outcomes. | The [publisher comparison](../studio/publishers.py) counts distinct companies, qualified quotes, signatures and accepted deliveries separately. No model can clear rights, accept a delivery, sign, send or spend. |

Only aggregate topic codes and reviewed counts cross the coaching boundary. The ranking proposal blends 65% of the original priority and 35% of the topic criteria. For proof, that second component uses 60% replay mention, 20% art and 20% code. The evidence proposal blends 65% of the original pair score with 35% for shared topic terms. The question comes from a fixed library. These are explicit hypotheses. The publisher comparison learns whether to use each one. A coach report by itself changes no operator default.

## What happened in the simulation

Each row uses 20 seeds, 41–60, and 240 held-out research slots per seed. The main comparator uses the existing three trained learners without calls. The connected policy adds only independently confirmed changes. The primary outcome is distinct signed packages with recorded acceptance by day 60. All numbers below are synthetic.

| Market assumption | Independent accepted | Connected accepted | Change per 100 slots | Wins / ties / losses |
| --- | ---: | ---: | ---: | ---: |
| Aligned needs | 968 / 4,800 | 1,041 / 4,800 | +1.52 | 5 / 15 / 0 |
| Unrelated needs | 1,193 / 4,800 | 1,193 / 4,800 | 0 | 0 / 20 / 0 |
| Reversal after training | 1,410 / 4,800 | 1,356 / 4,800 | −1.12 | 0 / 15 / 5 |
| Sparse replies | 742 / 4,800 | 742 / 4,800 | 0 | 0 / 20 / 0 |

In the aligned market, qualified quotes rose from 2,470 to 2,590, signatures from 1,642 to 1,728 and accepted packages from 968 to 1,041. The original untrained rules reached 985 acceptances. Independent learning alone did worse in this market. The connected policy gained 56 acceptances over the original rules and 73 over the independent learners. Across seeds the paired bootstrap interval for the latter difference was +0.50 to +2.79 percentage points. This describes simulator variability only.

**Evidence selection is the first candidate to investigate.** In the aligned simulation it passed independent confirmation in three of 20 runs. Targeting and approach each passed once. In the smaller run with only 12 pairs per agent per wave, no proposal passed in any market. There is no demonstrated improvement at small scale. Keep the current workflow as the default while collecting evidence from already authorized interactions.

**The test is expensive in opportunities.** In the large experiment each seed uses 3,000 pilot slots before 240 test slots. Counting both phases on the same opportunities gives 14,388 vs 13,200 acceptances when aligned, and 15,781 vs 15,964 when unrelated. Testing has a cost even when the final policy stays unchanged. The reversal uses aligned pilots followed by a changed test market, so pooled results can conceal a later regression. The separate recovery exercise used a fresh third comparison wave and new test companies. Retaining stale guidance produced 1,290 acceptances. Rechecking reached 1,365, equal to the independent learners.

## How to reproduce it

Use a fresh output directory for each experiment. No packages, hosted AI, network or credentials are required.

~~~sh
python3 -B run.py agents --agent calls
python3 -B run.py agents --agent evidence
python3 -B run.py acquisition --out private/acquisition-full
python3 -B run.py acquisition --pairs 12 --out private/acquisition-small
python3 -B -m unittest discover -s tests -v
~~~

The [full audit](full/results.json) and [small audit](small/results.json) include per-seed comparisons, counts by stage, negative outcomes, individual agent decisions and the later reversal drill. The [experiment](../studio/agents/experiment.py) freezes the original learners after their own training and validation. For each agent it tests two disjoint waves of matched pairs, one publisher per arm with the same observable shortlist and independent outcome draws. Each decision selects one of four pre-eligible fictional companies. Only the assigned outcomes enter feedback. The control replay for the opportunity budget runs after all decisions freeze. Final tests use different company pools, identical draws across policies and no retraining.

The [market model](../studio/agents/market.py) receives the selected company features, the actual evidence choice and question characteristics. It never receives the policy name. In the aligned case the assumed chance of an exportable package is 84% with a replay mention and 24% without one. The unrelated market uses 54% for both. The reversal swaps the aligned readiness rates. A preference for examples and a metadata request is also varied. Missing replies rise from 1% to 25% in the sparse case. The high response assumption represents a fictional invited pool. None of those rates were estimated from calls.

All trials share one coaching snapshot, two fictional evidence pairs and three roles. The controls test whether those hypotheses transfer under chosen assumptions. They cannot establish that real growth calls predict supply, that a particular publisher has rights, or that a different call population will show the same effects. The single-agent and all-changes comparisons are diagnostics. Multiple proposals are tested and their interactions have no separate confirmation gate. No commercial return or dollar cost is estimated.

## Operating the separate loops offline

1. Regenerate the operator [coach report](../coach/README.md) after any correction, suppression or new outcome. Use the complete reviewed snapshot. The bundled example is reserved for simulation.
2. Inspect the local plan with `python3 -B run.py agents --coach-report private/operator-coach/report.json`. Record the relevant agent’s version. It binds the proposed action, offer, namespace and corresponding baseline weights. Keep other conditions fixed within a trial. A changed proposal or baseline invalidates prior credit for that agent.
3. To compare alternatives locally, run the usual scout or draft command with the current operator report. Add `--preview-agent targeting` for scout, or `--preview-agent evidence` or `--preview-agent approach` for draft. Preview changes only one decision. Use the normal command without guidance as the control. All existing permission, identity, title, source, suppression and scope rules continue to apply. Call-guided drafts cannot use live providers or the Clay export. They produce no labels for the standard learners.
4. Feed back only actual, independently reviewed results from appropriately authorized comparisons. Start a local `private/trials.json` with `{"namespace":"operator","paused":[],"experiments":[]}`. Each experiment has exactly `agent`, `version` and `rows`. Use the [publisher observation schema](../publisher/README.md), replacing the arm with `standard` or `guided`. Each row records the observed reply, quote, signature and acceptance days separately. One company belongs to one trial only. Keep declines and unknowns. No historical outcomes from unassigned alternatives.
5. Replay the complete file with `--trials private/trials.json` alongside `--coach-report` on the agents, scout or draft command. Rerunning is idempotent. Corrections and removed observations take effect on replay. The gate requires at least ten complete pairs in each of two successive waves, a lead that survives all unknown pairs, and a two-sided sign test at or below 0.05 in the confirmation wave. A later reversal can restore the default. Put an agent name in `paused` to disable its call-based change independently. No background watcher is installed.

The numeric learners retain their original reviewed inbox. Use `python3 -B run.py control freeze --agent lead`, `resume --agent lead` or `rollback --agent lead` for targeting. The corresponding evidence and question keys are `pair` and `style`. A rollback freezes that learner. Leave new labels in the inbox for its next resumed cycle. The trial pause and numeric controls are independent. The normal global controls still work.

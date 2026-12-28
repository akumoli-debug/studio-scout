# Evidence lab

Open [Evidence Lab](run/Evidence_Lab.html) locally. **Evidence map** searches the vocabulary and shows aggregate coverage of the saved prospect list. **RL experiment** compares the agents under four market assumptions. **Review desk** rehearses three human decisions in this browser tab only. It cannot write operator approvals.

## What the scan found

The offline scan looked only at cited labels already in `data/studios.json`. It did not fetch websites, private repositories, calls, or new contact information. The [coverage audit](run/coverage.json) contains 13 records, 40 eligible pages and five excluded repository links. Twelve of 32 families appeared. No matches had a verifiable review date in the last 90 days. Treat the original leads as a backlog for research. Absence from a short label says little about what a publisher can actually provide.

The [detector](../studio/agents/signals.py) maps 227 distinct terms or phrases to eight concerns. Some cues apply to more than one concern. This is a working vocabulary and cannot cover every possible signal.

| Concern | Four families to investigate |
| --- | --- |
| Buyer proof | Reproduction steps, expected frames, defect tickets, quality checks |
| Integration | Formats, automation, runtime requirements, input events |
| Cost | Licensing availability, pricing, catalog offers, preparation estimates |
| Timing | Release history, maintenance, available samples, archives |
| Extraction | Source routines, visuals, layouts, separability |
| Authority | Counterparties, licensing route, ownership evidence, external contributors |
| Usage limits | Purpose, terms, retention, distribution |
| Confidentiality | Metadata, restricted review, dependencies, build identity |

One positive source receives 0.25 support. Two independent sources on the topic receive 0.65 and two identifying the same family receive 1. No cue receives 0. A fragment or repeated citation cannot supply a second page. Ranking requires a valid, recent review date. Negative or sensitive labels and repository links are excluded from the new prospect signal. Source pairing still requires the original author, permission, attribution and shared concrete detail checks. It examines the quoted first sentences only. A phrase match can prioritize a question. It can never establish consent, ownership or permission.

## Offline reinforcement learning

~~~sh
python3 -B run.py signals
python3 -B run.py signals --input private/shortlist.json --json
python3 -B run.py rl --first 41 --seeds 20 --cycles 64 --slots 480 --out private/rl-replay
python3 -B -m unittest discover -s tests -v
~~~

Choose a fresh output folder. The [saved simulation](run/simulation.json) records the seed-level history, final choices and counterfactual comparisons. The original acquisition experiment remains separate and has a different baseline and market model.

The [environment](../studio/agents/arena.py) models a four-decision episode. Targeting and evidence each choose a 0%, 20%, 45% or 70% blend with the baseline. The approach agent picks the existing question, a topic-specific question or an inventory request. The coach chooses whether to ask a question or show an example first. The 96 possible combinations cannot change permissions, routing gates, scope, rights or approvals.

Each agent estimates a contextual action value for each objection. During **synthetic training only**, an upper confidence bound favors less-tested choices. All four agents receive the shared terminal outcome after two simulated 30-day cycles. A recorded, signed and accepted package earns 1. A confirmed failure earns 0. Missing replies, eligibility holds, human outreach vetoes and pending reviews do not update the values. This cooperative bandit design cannot assign causal credit to an individual agent. The report therefore tests removing one learned choice at a time. Operator comparisons below deliberately change just one thing.

### Synthetic results

Twenty seeds used 163,840 fictional training opportunities. Of these, 130,473 yielded observed rewards. All evaluation runs used fresh draws with 9,600 opportunities per policy per market. The scores measure the chosen assumptions only.

| Test market | Standard | Learned | Difference in acceptances |
| --- | ---: | ---: | ---: |
| Mixed relevance | 1,705 | 2,324 | +619 |
| Unrelated signals | 1,669 | 1,551 | −118 |
| Reversed preferences | 1,664 | 919 | −745 |
| Sparse replies | 1,120 | 1,515 | +395 |

**A wider vocabulary alone did not win.** With identical 45% weighting, narrow matching produced 1,785 acceptances and expanded matching produced 1,780 in the mixed environment. The 20% expanded evidence setting produced 1,812 with the other choices fixed. The largest difference from removing one trained choice was the opening question, at 394 fewer acceptances. Removing the learned evidence choice cost 14. These are diagnostic comparisons on a test cohort. They do not promote a policy.

The simulator varies how well observable cues predict readiness and how participants respond to examples or questions. It uses invented language, menu choices and approval outcomes. A separate test after reversal produced 985 acceptances with the stale policy, 1,703 with standard choices and 1,953 after retraining on fresh, separate reversal episodes. This does not establish that market changes can be detected in advance or that a live campaign would benefit.

## Later operator workflow

Read [Human review and learning](OPERATOR.md) for the private case layout, approval commands and the difference between a proposed experiment and a validated change. Nothing from this lab is automatically deployed, sent, exported, signed, accepted, paid for or scheduled.

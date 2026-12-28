# Stress experiment | Should lead ranking restart when demand changes?

**Keep the ordinary update rule for now.** In this fictional market the ordinary learner qualified 82.75% of its top quarter, compared with 82.25% for the proposed restart. The difference was −0.50 percentage points. The paired interval included zero, and the restart lost on nine seeds, tied on four and won on seven. This experiment gives little reason to add a reset.

## Reproduce the experiment

Run from the project root without credentials or network access.

~~~sh
python -B -m studio.stress
python -B -m unittest discover -s tests -p "test_stress.py" -v
~~~

The first command runs a bounded experiment and writes demo/stress.json and demo/stress_audit.json. The summary includes the challenge results, paired estimates, delivery counts and a rollback drill. The detailed audit includes the validation scores and decision for every candidate, the number of studios used to fit each model, version snapshots, and the test results per seed. The experiment never writes to operator state. Its rollback drill uses a new temporary directory with the simulation namespace.

## What the experiment changes

The standard benchmark uses a stable fictional market. Here the market shifts in round five of eight. Before the shift, licensing language and art availability help predict a qualified quote. Afterward, independent studios with supporting documentation are favored and catalog status carries a penalty. The qualification rule is deliberately invented. No vendor was approached.

Each seed generates 480 distinct fictional studios for training, 180 separate validation studios per market and 240 different studios for one final post-shift comparison. Different partitions also use different topic sets. A studio contributes at most one labeled observation containing evidence, a randomized outreach question and a qualification outcome. Each model learns from its relevant fields. A contact's hidden preferred question stays out of the training labels.

Across seeds 7100 through 7119, there were 9,600 potential observations. The environment withheld 2,442 at random. Another 916 arrived after the deadline. Neither group contributed a training label. Of 6,242 unique observations used, 3,895 arrived one or two rounds late. The system removed 1,140 duplicate deliveries, with retries allowed one extra round. Conflicting copies raise an error. The delivery model uses random missingness and cannot establish robustness to systematic nonresponse.

## Comparisons

- **Control** uses the first eligible evidence pair, a question about scope and the original human-weighted studio score.
- **Ordinary** uses the existing update and validation process on each batch of observed outcomes, including delayed pre-shift labels.
- **Adaptive** reuses the same evidence and question updates. From round five onward it proposes new lead weights fitted on all observed post-shift studios. The shift is known to the simulator, which makes this a favorable test of a restart. Both models keep their incumbent weights unless the proposal clears fixed checks and gains at least one percentage point on the current era's validation group.

The experiment creates the test partition only after the final promotion decision. All three policies face the same test studios. The rightmost column gives a paired bootstrap interval for adaptive minus control in percentage points. It uses 2,000 resamples of the 20 seed-level differences. The intervals describe variation inside this simulator. They say nothing about likely revenue or reply rates.

| Simulated metric | Control | Ordinary | Adaptive | 95% interval for gain |
| --- | ---: | ---: | ---: | ---: |
| Correct evidence pair | 23.42% | 71.02% | 71.02% | +46.17 to +49.04 |
| Preferred question | 33.56% | 71.25% | 71.25% | +34.92 to +40.21 |
| Qualified among top 60 of 240 | 50.50% | 82.75% | 82.25% | +28.00 to +35.58 |

The more informative comparison for the new lead rule is adaptive minus ordinary. Its 95% interval was −2.34 to +1.42 points. The large gain versus the hand-weighted control partly reflects how this artificial shift was constructed. The original stable benchmark in demo/benchmark.json remains a separate experiment.

## Safeguards and failure cases

The optimizer accepts numeric weights for listed ranking features only. Eligibility and rights checks remain separate and fixed. No policy produced a draft in the nine blocked regression cases, repeated on each of the 20 seeds. There are only nine unique blocked cases, so 180 checks are not 180 independent safety tests. A deliberately inverted evidence ranking dropped from 27.78% to 1.67% on a separate validation fixture and was rejected.

The rollback drill processes a temporary batch, freezes the loop, rolls back to its prior policy and reloads it from disk. After resume, replaying the same batch makes no further update. The drill checks that the restored weights match the earlier version. No loop remains active after the command exits.

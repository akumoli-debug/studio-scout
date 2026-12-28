# Independent review of the growth workflow

**All five planned comparisons passed in both simulation waves.** That conclusion depends on access to a genuinely separate source of permission. The strongest operational change to test first is deferring work until a case qualifies. The strongest acquisition hypothesis is checking existing, independently filed mandates or opt-ins for studios with no current route.

## Recount and trace

I summed all 2,560 [seed rows](run/seeds.csv), checked seed membership, paired improvements and losses, signed and accepted counts, logged minutes, and independently calculated the Wilson limits and both workload ratios. The [planned rule](DESIGN.md) held for both waves and the pooled draws in the five primary scenarios. The same 30 profiles recur throughout, with five holds. These are synthetic decision paths. No real labor or licensing outcomes were observed.

I also traced repetitions 0–9 on each of the 80 seeds through the previous route model, covering 20,000 eligible opportunities. All 1,498 secondary lookup candidates had originally ended without a route or contact. All 121 added calls used the original response draw. None duplicated any of the 3,870 original calls. The selectors received issue references or observed topics. The simulator alone generated the underlying constraints. I found no second decision attempt or changed final gate in this check.

## Where the gains came from

The hardest planned case combined 10% false coverage with fully shared alternatives. A failure means no accepted delivery by day 365.

| Cumulative plan across 80,000 batches | Empty | Accepted | Hours per batch | Hours per acceptance |
| --- | ---: | ---: | ---: | ---: |
| Previous plan | 40,375 | 53,975 | 19.50 | 28.91 |
| Wait for qualification | 40,375 | 53,975 | 18.49 | 27.40 |
| Add independent checks | 40,367 | 53,995 | 18.63 | 27.60 |
| Add two-source scope review | 40,143 | 54,427 | 18.75 | 27.57 |
| Add a separate route source | 39,294 | 56,137 | 19.29 | 27.49 |

- The combined plan recovered 1,121 batches and lost 40. Its failure rate was 49.12% with a 95% simulation interval of 48.77–49.46%. Of the 80 individual seeds, 23 still finished at or above half.
- The full plan filtered 20,260 of 25,350 initial false claims and flagged 29,637 candidate questions as repeats. These labels depend on simulated reviewer accuracy. The operator register can also recognize earlier stage IDs. The replay credits only within-stage checks.
- The separate route source accounted for 849 of 1,081 net fewer failures and 1,710 of 2,162 additional acceptances. It also added 36,591 first contacts. Its incremental cost over scope review was 25.12 modeled hours per additional acceptance. These cumulative comparisons isolate what each step added in this order. They cannot identify independent agent effects or prove synergy.
- Deferral alone used slightly fewer hours per acceptance than the full plan but missed the failure target. The full plan saved 12.66 minutes per batch. Another 30.4 seconds of work per eligible studio would consume that advantage.

## What could fail in practice

With half the secondary records overlapping the original missing source, the failure rate reached 49.66% and the upper limit reached 50.01%. With no secondary records it reached 50.18%. Six-minute reviews increased hours per batch to 19.65. If the work cannot be deferred, hours per acceptance climbed to 28.97.

The [model](../studio/licensing/blocker_model.py) assumes 35% availability, 70% permission and 31% response on a newly documented route. As in the previous pilot model, additional replies enter with verified authority. A seller opt-in alone cannot meet that standard in the [operator workflow](WORKFLOW.md). Confirm the actual mandate and authority separately. The local helper requires human-supplied evidence and does not discover that inventory. Validate source independence, actual confirmation errors and the full cost of screening, coordination and rejected work before relying on these estimates. Keep all outreach, terms, rights and acceptance decisions under human control.

An additional diagnostic used the ordinary 21% response rate and required a separate authority receipt, assumed available after 90% of replies. It produced 1,027 additional accepted deliveries from the new source and 39,637 empty batches overall (49.55%). The pooled upper limit was 49.89%. The replication wave alone reached 49.82% with an upper limit of 50.30%, so **this diagnostic missed the two-wave consistency rule**.

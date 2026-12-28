# Where Studio Scout repeats work

**Start with the acceptance example.** The technical reviewer already defines a fixture, and the commercial plan already discusses eligible examples. A single versioned test can serve both conversations. The buyer still has to specify what would fail. The largest modeled saving within the three new tasks comes from avoiding a second preparation of that test.

## Independent reconstruction of the old overlap scenario

I replayed the [prior experiment](../buyer_lab/run/results.json) using [the same model](../studio/licensing/buyer_model.py) and seeds 101–120, with 1,000 batches each. The 30 profiles included five holds. The replay produced 10,145 empty batches out of 20,000, 13,450 accepted deliveries and 24,142,711 operator minutes. These are synthetic outcomes. No actual labor or duplicate documents were observed.

| Task | Reached | Modeled minutes per task | Repeated and relevant | Minutes spent on those repeats |
| --- | ---: | ---: | ---: | ---: |
| Acceptance example | 49,621 | 16 | 17,212 | 275,392 |
| Itemized quote | 41,246 | 12 | 14,455 | 173,460 |
| Buyer packet | 31,448 | 15 | 11,160 | 167,400 |
| Total | 122,315 | | 42,827 | 616,252 |

The model applies 50% overlap **only after** a 70% relevance check. That implies approximately 35% of reached tasks. I counted each reached task whose two underlying draws passed both checks. This retrospective count is unavailable when deciding what to do in a real case. The draws should never select an action.

All three tasks consumed 1,760,608 minutes, or 7.29% of total modeled labor. Omitting every relevant repeat at zero lookup cost would save at most 616,252 minutes within this subset, or 2.55% of total labor. Holding outcomes fixed yields 19.61 hours per batch and 29.15 hours per acceptance, down from 20.12 and 29.92. **Saving preparation time alone leaves 50.725% of batches empty.** Changing that result requires at least 146 additional productive batches net of losses. Any benefit from a better question or filling an evidence gap needs its own comparison.

## What can be prepared once

| Work | Evidence of overlap | Reuse and remaining work |
| --- | --- | --- |
| Route comparison | [Channel planning](../studio/channels.py) originally ran the same source scoring, evidence checks and coaching for every route. | Prepare common analysis once per eligible row in the current run. Keep all 15 distinct roles and route checks. The 375 route outputs require 25 common preparations. This saves program work. No operator time is credited for it. |
| Scope | The [technical review](../studio/licensing/speed_agents.py#L70) defines a test. The [existing offer](../studio/licensing/commercial_calls.py#L24) maps exports to the checklist. The [new task](../studio/buyer_tasks.py#L14) adds a passing example and a near miss. | Carry forward the existing fixture and revision. Establish only missing criteria and buyer sign-off. Recheck actual delivered files independently. |
| Quote | The [narrow terms setup](../studio/licensing/holder_trial.py#L131) costs 10 minutes per call. The [fee discussion](../studio/licensing/commercial_market.py#L120) adds five minutes after verified scope. [Quote prep](../studio/licensing/channel_trial.py#L24) already has 25 assisted minutes. | Use one worksheet for retrieval, license, payment events, exclusions and exposure. Ask for unresolved items only. Keep a voluntary indication, a seller quote and a reviewed spending limit separate. |
| Buyer decision | The [buyer tasks](../studio/buyer_tasks.py#L28) revisit test value, integration, authority and cost. | Link to the existing test, manifest, evidence index or quote using the declared concern. Add the missing comparison or exception. Escalate any unresolved mandatory requirement. Never reuse a prior approval as a new decision. |
| Work before fit | The [commercial model](../studio/licensing/commercial_market.py#L130) adds eight minutes for considering a second example on every verified call. [Fit](../studio/licensing/growth_market.py#L121) precedes scope. | In the replay 39,871 verified calls failed fit. Their example work cost 318,968 minutes. Defer it if fit is known at that stage. This is a separate sequencing opportunity outside the table above. |

## Accounting and controls

- [Commercial preparation](../studio/licensing/commercial_market.py#L60) subtracts the inherited variable stage charges before rebuilding them. Identical calculations in separate simulations do not imply duplicated human effort. The [assisted workload](../studio/licensing/channel_trial.py#L24) already discounts clerical work. Avoid deducting that saving again.
- Keep suppression, consent, identity, title, revision, buyer, authority and scope checks current. Reuse only within matching context, with dated and reviewed evidence. If evidence is stale, withdrawn, conflicting or incomplete, stop or require a fresh review. Never use a prior quote, grant or acceptance from another title or route to authorize action.
- The [operator ledger](../studio/buyer_field.py) records task use. [Time accounting](../studio/funnel.py#L21) adds checkpoint minutes and [manual activity entries](../studio/cases.py#L499). A use receipt does not prove time spent. Record lookup, corrections and failed work once, excluding time already logged by a reviewer. A log cannot prove that every activity was captured or that two entries were different work.
- Report hours per assigned batch alongside pooled hours per accepted delivery. Preserve failures, unknown outcomes and late reviews. Separate a reduction in total work from a larger denominator caused by assumed conversions.

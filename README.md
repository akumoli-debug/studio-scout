# Studio Scout

Studio Scout helps a data acquisition team decide **which game studios to pursue, who might introduce them and when to stop**. It turns public evidence into questions about licensing game code, original artwork and production records for AI evaluation.

**[Open the partner map →](https://akumoli-debug.github.io/studio-scout/#partners)** · **[Test the AI offer review →](https://akumoli-debug.github.io/studio-scout/hybrid.html)**

Try declining Hooded Horse. Mohawk Games loses its only documented partner route in this sample. Unfrozen still has two. That distinction tells a researcher where to look for a direct business contact and where another introduction might work.

## What five new studios revealed

A researcher collected public facts and project credits for five studios outside the original 30. We froze the [planning rules](https://github.com/akumoli-debug/studio-scout/commit/150b9e318b7462a0766335af50d5f660650a78c6) before reviewing the names. The input contained no pitches or recommended approaches. The agents chose questions, roles, offers and stop rules from reusable templates.

| What the evidence showed | What the team should check |
| --- | --- |
| [Hooded Horse](https://hoodedhorse.com/games/old-world) publishes *Old World* and co-publishes [*Olden Era*](https://unfrozen.studio/press-kit/). | Could a portfolio producer privately pass an invitation to Mohawk Games and Unfrozen? Both studios would decide separately. |
| [QLOC](https://q-loc.com/projects/) credits QA work on *Expedition 33* and *Olden Era*. | Count Sandfall Interactive once. Unfrozen is already covered above. QLOC credits the publishers for *Olden Era*, so a direct relationship with the developer needs verification. |
| [Mega Crit](https://store.steampowered.com/app/2868840/Slay_the_Spire_2/) publishes its own game. | Start with the studio. No outside route appeared in the reviewed evidence. |
| [Eremite Games](https://eremitegames.com/) describes a six-person team. | Pause both partner routes. Recheck staffing against this buyer’s ten-person minimum before spending time on the title. |

**Six credits point to three studios.** Two partner reviews cover all three on paper. Kepler Interactive and Ubisoft remain backups. Removing every partner credit left four direct research questions and no suggested introductions.

These are research leads. No partner has agreed to introduce anyone, no studio has confirmed licensing interest and no one was contacted. The sample deliberately includes overlap. [See the first run, its mistakes and the revised rules](licensing/network/README.md).

## How the agents work together

[Compare the AI discussions with and without memory](https://akumoli-debug.github.io/studio-scout/memory.html). In the offline experiment, two agents discuss each fictional brief and a third picks a question, an offer and a fee structure. The reader can see which suggestions were unsupported and how the choices fared against the original commercial rules.

[Follow a conversation between agents](https://akumoli-debug.github.io/studio-scout/agent-room.html) in eight offline examples. In the first case, the call coach flags a security concern. The approach agent revises its pricing question so the studio can respond without transferring files. In another, the rights check stops a referral before anyone drafts a question.

1. **Scout** checks evidence, title, staffing and exclusions. A score ranks research priority only.
2. **Referral planner** counts each studio once, flags overlap and proposes the next person to verify. Existing accounts, previous referrals and declined partners can be removed locally.
3. **Call coach and scope reviewer** use approved feedback to suggest what to ask. The studio confirms tools, years, volume, ownership and permitted uses. A person reviews each introduction and commercial offer.
4. **Delivery reviewer** checks the signed inventory against local files. Separate human reviews decide acceptance. Studio Scout cannot email, sign contracts or pay anyone.

## Does a second opinion improve the offer?

[Inspect the 16 challenges and compare workflows](https://akumoli-debug.github.io/studio-scout/hybrid.html). The commercial agent checks the proposed offer against earlier outcomes. A second agent challenges a claim, such as whether the studio can license the artwork. A person checks the evidence and decides what to do.

The model disputed all 16 claims, including six that the record supported. It also left the itemized quote out of every recommendation. The first hybrid missed the target with **50.15%** of simulated batches ending without an accepted delivery.

In a follow-up on the same 30 profiles, the team kept all three buyer checks and made AI optional. Under moderate assumptions, empty batches fell from **54.65% to 47.80%**. The same checks without AI matched that result and saved 17 minutes per accepted delivery. When half the work overlapped, the empty rate was **50.59%**. [Read the test design and limitations](RUN_REPORT.md#hybrid-offer-review) or [replay it offline](agent_room/README.md#repeat-the-hybrid-experiment).

## Try a licensing deal

[Play the fictional case](https://akumoli-debug.github.io/studio-scout/#case) as the buyer of *Clockwork Port*. Choose a route and see how the offer changes.

- **Licensing desk.** Tide reports three years of Jira and Perforce history. Of 1,280 fixes, 420 link a ticket, change and QA result. The buyer can propose a 180-day archive license or a smaller paid pilot.
- **QA partner.** An approved introduction uncovers 96 linked fixes across two releases. The art grant excludes AI evaluation. Try a 30-day pilot with 40 fixes, code and redacted tickets only.
- **Publisher.** Its distribution deal gives it no mandate to negotiate this license. The case stops until you switch routes.

The [30-day pilot](acquisition_flow/QA_PILOT.md) runs through the Python workflow from either the QA introduction or the licensing desk. It covers code and tickets only. A request that also requires art remains open. The browser rehearses those decisions with invented records.

The buyer handles extraction from one approved snapshot. Tide declines recurring access. A signature and an accepted delivery are counted separately. Change a file after acceptance to see why that matters.

The illustration follows the full archive route. All dates and volumes are fictional.

<picture>
  <source media="(max-width: 600px)" srcset="acquisition_flow/clockwork-port-mobile.svg">
  <img src="acquisition_flow/clockwork-port.svg" width="840" alt="Clockwork Port timeline. Agents prepare a studio brief, a draft question, a scope check and a quote breakdown. People approve outreach and terms. The day 44 signature becomes one accepted delivery on day 123 after file checks and final human approval.">
</picture>

<details>
<summary>Follow the agent handoffs and human decisions</summary>

1. **Discovery.** The [scout and planner](studio/channels.py) share one studio brief across 15 channel checks. An operator verifies Tide’s identity and selects the licensing desk.
2. **Outreach.** The [call coach](coach/README.md) flags how much staff time a request could consume. An operator checks the recipient, permission and draft before any manual contact.

   > We’re exploring a paid AI evaluation license for Clockwork Port. Roughly how many bug tickets still link to a fix and a test result? An estimate is enough. No exports needed.

3. **Scope.** The [scope check](blocker_lab/FIELD.md) asks who can sign for Tide, which records link together and whether the art grant covers the proposed use. The reviewer chooses the full archive.
4. **Quote.** A reviewer compares the studio’s restrictions with the buyer’s offer. A single snapshot with payment on acceptance works in this example. Any expansion needs a separate agreement.
5. **Day 44.** The operator records the signed license. The accepted delivery count remains zero.
6. **Day 123.** A verifier checks five files against the signed list. With separate legal and technical reviews on record, a reviewer gives [final approval](licensing_review/CONTROLS.md).

</details>

**What happens if a file changes?** The [workflow test](tests/test_growth_workflow.py) swaps out the source file after approval. At the next check, Studio Scout stops counting the delivery and flags the case for review.

**How feedback changes the next search.** Three other fictional licensing desks turned out to be the wrong rights holders. The planner then suggested checking the contracting entity earlier for that route and buyer brief. When one studio opted out, the evidence fell below the threshold and the suggestion disappeared.

## Three decisions from the [original 30 studios](https://akumoli-debug.github.io/studio-scout/#research)

| Studio | What the team can try | When to stop |
| --- | --- | --- |
| [11 bit studios · Frostpunk](https://akumoli-debug.github.io/studio-scout/#studio-6) | Before asking anyone to restore the [original engine](https://11bitstudios.com/pl/the-reveal-of-frostpunk-1886/), ask an archivist whether paired renders, source changes and test reports survived. Offer a paid evaluation on those records. | The buyer needs a running build or only the remake survives. |
| [SCS Software · Euro Truck Simulator 2](https://akumoli-debug.github.io/studio-scout/#studio-1) | SCS describes an [internal QA team using Mantis](https://blog.scssoft.com/2026/06/under-hood-in-game-map-qa.html?m=0). Ask how many reports for one Euro Truck release link to an asset change and a passing retest. | Testers can’t match the revisions or exclude branded objects. |
| [Introversion · Prison Architect](https://akumoli-debug.github.io/studio-scout/#studio-10) | Pause. The developer [reported selling the title](https://introversion.co.uk/prisonarchitect/). Check which party retained the historical code and artwork. | Keep the title off the approach list until rights are clear. |

The studios and public sources are real. The proposals are research hypotheses. Nobody has confirmed access, interest or permission. In the demo, switch to **Studio direct** to compare the usual business route. **Access & timing** shows how an introduction could work and what to verify first.

### What changed on the same 30 studios

The previous planner discarded the study’s title-specific questions. All 25 eligible studios received the same score and the same fallback question. The updated [research agent](studio/agents/paths.py) rebuilds priorities from the evidence and uses [reviewed notes](data/studio_paths.json) to propose an alternative. The demo displays the saved output. It runs no live searches.

| Offline comparison | Previous planner | Updated planner |
| --- | ---: | ---: |
| Distinct priority scores among 25 eligible studios | 1 | 10 |
| Distinct research questions | 1 | 50 |
| First ten with structured bug reporting | 6 | 6 |
| First ten with a documented visual fix | 10 | 9 |
| Studios approved for contact | 0 | 0 |

**The ranking results were mixed.** The previous order broke a 25-way tie alphabetically. Averaging across possible tie orders gives 3.6 versus 5.5 structured reports and 9.2 versus 9.0 visual fixes in the first ten. Both checks reuse public research. Neither measures licensing interest, conversion or time saved. [Comparison data](licensing/route_comparison.json) · [Method and limitations](RUN_REPORT.md#research-queue-and-branching-demo)

Of 375 channel checks, 325 lacked support and received no priority or message. Each eligible studio has one direct and one alternative approach. Only **three** alternatives cite a documented business relationship. Eight cite a process and fourteen rely on a weaker public clue. Every introduction requires permission.

## Run it locally

Run these commands from the repository root with Python 3.10 or later. The example uses saved public research and the standard library. It needs no API keys.

```sh
python3 -B -m studio.licensing.network --input licensing/study/new_studios.json --experiment --out private/partners
python3 -B run.py scout --input licensing/run/study.json --profile studio-scope-v1 --out private/queue.json
python3 -B run.py channels --input private/queue.json --out private/routes.json
```

The five-studio run creates `private/partners/network.json` and a queue for manual review. [Use your own reviewed evidence and exclusions](licensing/network/README.md#run-on-another-batch).

For the original 30, open `private/routes.json` and compare `direct` and `qa` for SCS Software. Look at `research_role`, `access_check`, `opening` and `stop`. Five studios remain on research hold. All 30 require review before contact.

To regenerate the public research files locally, use a fresh folder. The builder accepts only the frozen study and reviewed notes. It stops if a suppression changes the cohort.

```sh
python3 -B -m studio.licensing.board --out private/board
python3 -B -m studio.licensing.partner_board --out private/partner-board
```

To follow a fictional deal through all 15 routes, run the integration test. The second command runs the full offline suite.

```sh
python3 -B -m unittest discover -s tests -p 'test_growth_workflow.py' -v
python3 -B -m unittest discover -s tests -v
```

## Earlier simulation of operator time

In a separate [offline study](blocker_lab/README.md), we replayed the original 30 profiles 80,000 times. The scenario below assumes reviewers mistakenly treated 10% of new tasks as complete and every alternative question ran into the same obstacle.

| Simulated workflow | Hours per batch | Hours per accepted delivery | Batches with no acceptance by day 365 |
| --- | ---: | ---: | ---: |
| Previous process | 19.50 | 28.91 | 50.47% |
| Delay work until the case qualifies | 18.49 | 27.40 | 50.47% |
| Also verify prior work, check scope and look for a separate permission record | 19.29 | 27.49 | 49.12% |

**Waiting saved the most time.** Delaying detailed terms and signature paperwork, along with skipping duplicate route reviews, saved about 61 minutes per batch. It didn't produce any extra deliveries.

**Access drove most of the additional deliveries.** For studios with no existing route, the model allowed a check for an independently filed studio opt-in or licensing mandate. That step accounted for 79% of additional deliveries. Without that source, 50.18% of batches still ended empty.

No field trial has measured these savings. The full process saved about 13 minutes per batch in the model. Just 30 seconds of extra work per eligible studio would use up that margin.

Open the [interactive dashboard](blocker_lab/run/Blockers.html) in a local browser after cloning. GitHub displays the HTML source.

[Operator commands](acquisition_flow/README.md#command-map) · [Review controls](licensing_review/CONTROLS.md) · [Experiment guide](REFERENCE.md) · [Independent review](blocker_lab/REVIEW.md)

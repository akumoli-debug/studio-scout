# What to buy from a game publisher

**Start with one resolved visual bug from a game that just finished a port or a major update.** Ask for a price to license the small piece of source code, original art, scene and scripted replay needed to reproduce it. Offer the publisher a reusable regression test and a separate fee for preparing the package. The first buyer to test is a team evaluating coding agents that edit games.

Open the [fictional Night Ferry test](Docking_Test.html). Choose **Shift +4 px**, then select **Original** and **Alternate**. The one-line workaround fixes the reported screenshot and fails both other cases. **Use bow** passes all three scripted checks. This is a demonstration of what a buyer could measure. No AI model, commercial game or sales result is involved.

## Where a deal is likely to stall

The [13-record snapshot](../demo/supply/ranked.csv) contains a useful distinction. Two of three direct catalogs show offers for both code and art. None of the eight Steam or Epic records shows both offered. Only one record has a publisher label. All 13 lack a verified contracting entity and evidence of a matching trace. The intake has no separate field for layout availability. These are gaps in research. No one has approached these companies, so there is no observed refusal rate.

| Potential bottleneck | Evidence | What would test it |
| --- | --- | --- |
| The buyer might have no use for the source | DeepMind’s SIMA can play from screen images and instructions. A different research problem, GameDevBench, requires agents to edit games. In the published paper, average task success was 33.0% on 2D graphics versus 51.4% on gameplay. [SIMA](https://deepmind.google/blog/sima-generalist-ai-agent-for-3d-virtual-environments/) · [GameDevBench, ICML 2026](https://proceedings.mlr.press/v306/chi26a.html) | Before buying, show the fictional sample. Ask which evaluation decision the buyer would make differently with code, sprites and executable checks. If video suffices, drop that buyer from the code pilot. |
| Different parties control different files | Frictional released executable source for Penumbra while retaining restrictions on most art. Unity Asset Store terms also address AI inputs and datasets. [Frictional Games](https://frictionalgames.com/2010-05-penumbra-overture-goes-open-source/) · [Unity Asset Store terms](https://unity.com/legal/as-terms) | Ask who can grant the precise use for each component. Prioritize original, replaceable art and a routine separable from engine code. Hold unclear dependencies for human review. |
| A replay may be missing the input the buyer needs | Epic describes reconstructing gameplay from replicated game data. A viewable replay alone does not establish that individual actions, their timing and the expected states are available. [Epic replay documentation](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-the-replay-system-in-unreal-engine) | Ask for a fresh scripted run on the matching build, with starting state, input tick, expected output and tolerance. Record time to prepare it. Avoid player logs. |
| The team may distrust the use or have no time to package it | In GDC’s 2026 survey, 64% of visual and technical art respondents viewed generative AI’s impact negatively. That measures sentiment, not willingness to license. [GDC survey](https://gdconf.com/article/gdc-2026-state-of-the-game-industry-reveals-impact-of-layoffs-generative-ai-and-more/) | Disclose the AI use up front. Let the studio choose the case and exclusions. Distinguish a documented objection to use from a high extraction quote. Silence stays unknown. |

**One commercial constraint comes first.** The [current brief](Plain_Brief.md) limits use to 90 days of internal evaluation and excludes training and onward sharing. If the goal is to supply an outside lab, identify the intended licensee before commissioning work. A direct studio-to-lab evaluation agreement with a defined service role for Scout is one possible structure for human review. Training, redistribution, sublicensing or ownership would need separately negotiated scope. An NDA alone is insufficient evidence of those permissions.

## What the article changes

The author’s most useful points are to show proof before requesting a meeting, preserve the context that makes a task valuable and provide an ongoing service. The market forecasts and anecdotes do not establish a budget, a selling price or a specific lab’s demand.

Generic catalog access already has competition. Origin Lab advertises licensed buildable projects and SourceX lists development archives with assets and revision context. These are vendor claims, not verified sales. [Origin Lab](https://originlab.ai/labs/source) · [SourceX on AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-i6k4oel7o6yue)

The narrower opportunity is to document **real mistakes a developer had to fix**. GameDevBench draws from tutorials. SWE-Game includes deliberately introduced defects. A publisher-supplied case could add the original production constraint, a genuine failure, an approved reference fix and a second case that catches a shortcut. A buyer still has to confirm that this distinction matters. [GameDevBench](https://proceedings.mlr.press/v306/chi26a.html) · [SWE-Game](https://arxiv.org/abs/2609.33678)

## Three ways to find supply

1. **Make licensing an optional item at port sign-off.** Room 8 describes reviewing code and assets during planning, then checking gameplay on target hardware. A porting or QA partner could offer a private introduction while the build is still available. The publisher and developer choose whether to participate. The partner shares no client list, files or tickets. This is a proposed route, not a relationship. [Room 8’s porting process](https://room8group.com/solutions/technology/porting/)
2. **Ask a catalog seller for a test it already runs.** Catafractum publicly offers source and assets. Its pricing page does not establish AI evaluation permission or replay delivery. A tile-reveal bug involving a particular layout would be a useful example to scope. This is a research lead only. [Catafractum licensing options](https://www.catafractum.com/pricing/)
3. **Look for two-party introductions through playable-ad studios.** TRIA says its client keeps the build and assets while TRIA retains the source. A joint opt-in could unlock a small interactive example. Label this as ad code and exclude it when the buyer needs production game code. [TRIA ownership FAQ](https://playable.dev/)

## What each agent should do

| Existing capability | Proposed use | Signal for the next round |
| --- | --- | --- |
| [Discovery and intake](../studio/supply.py) | Rank reviewed signs of a recent port, a reproducible visual fix or an existing code-and-art package. Keep title, publisher and developer separate. | Which route produces a verified owner and an engineer able to isolate the case? |
| [Evidence and questions](../studio/pipeline.py) | Give an operator the strongest permitted evidence and the one unanswered question. For an existing code offer, ask about a matched test. For a split package, ask who controls each part. | Record a confirmed referral, an itemized quote or a documented blocker. Never credit a question that was not presented. |
| [Rights checklist](../studio/deals.py) | Request metadata first. Map code, art, layout and trace to one revision, permitted uses, evidence references and exclusions. | Human reviewers resolve authority and use. Ranking cannot override a hold. |
| [Acceptance drill](../studio/acceptance.py) | Specify an initial failure, reference pass, unaffected control and additional unseen case. In a future approved package, a technical reviewer would reproduce these independently. | Track missing assets, revision mismatches, failed replays and time to correct. The current Python drill only checks a fictional integer trace. |
| [Feedback controller](../studio/publishers.py) | Compare qualified quotes, signatures and accepted deliveries separately. Give the operator the dominant documented blocker and one proposed change. | A new group must support a change. Keep unknown outcomes separate and preserve losses. |

The current software compares source and format. Port timing, packaging effort, buyer demand and repeat orders are proposed measurements. They are not tracked automatically.

## First experiment and stopping rule

**Before any spend**, use the fictional sample to seek a buyer-defined failure category, an evaluation protocol, the intended rights and a budget for a small batch. A concrete test request and price ceiling are stronger evidence than interest in a meeting. If no buyer needs the source or can specify a decision the task supports, stop expanding the supplier list.

**With separate authorization**, try ten matched pairs as an exploratory pilot. Compare an introduction at port handoff with an introduction through a regular opt-in publisher program. Match game type, title age, team size and engine where possible. Keep the final package, pricing structure, buyer and purpose fixed. This is an observational comparison. Measure the host’s total eligible invitations and opt-ins separately so selection is visible. Do not reuse the existing catalog-versus-storefront labels for this test.

| Measure | Decision |
| --- | --- |
| Opt-ins and confirmed authority per eligible invitation | Low participation suggests testing trust or the introduction route. Many referrals with few verified owners suggest a rights problem. |
| Qualified quotes by day 7 and estimated preparation hours | If owner-confirmed teams cannot quote, separate the extraction work from licensing and inspect the missing deliverable. |
| Signed and technically accepted companies by day 60 | Count each contracting company once. Inspect signed but failed cases for reproducibility problems. Recheck any preference on fresh companies. |
| Total authorized license, preparation and review costs across all attempts divided by accepted tasks | Include failed attempts. With zero accepted tasks, report spend and zero deliveries. Do not claim a unit cost. |
| Buyer requests for another batch or a fresh evaluation | If cases pass but nobody wants more, revisit the task category before increasing volume. |

**Keep the offer easy to review.** Present one sample, the proposed contracting entity, the actual AI use, exclusions, retention and deletion plan, a separately stated preparation fee, a per-accepted-task license fee and any optional evaluation service. Terms and prices remain unconfirmed. A recurring service could rerun authorized private cases against a new model version and explain which visual behaviors regressed.

# Who might license a game project?

**Test a second product sold alongside the game.** Look for a paid, editable edition of a playable title, with the source and specific visuals listed together. Prioritize an explicit invitation to discuss other uses when it covers the proposed use. Keep a direct source licensing desk as the control. We have no verified seller commitments or real acquisition outcomes.

[Open the offline report](run/Willingness.html) · [Public observations and search terms](public_cases.json) · [Separate synthetic trials](run/simulation.json)

## Which signals are worth a human review?

| Priority | What to look for | What to verify |
| --- | --- | --- |
| First alternative to test | A studio packages the same game for players and developers. The seller describes logic, art and how the project relates to a playable build. [Tutien Path](https://aceknight97.itch.io/tutien-path-full-source-code-and-assets) describes an evolving UE project. [Salt Sun](https://baziliqgames.itch.io/salt-sun) lists a demo, Godot project, art and automated checks. | Ask for a file inventory for one scene, revision, origins and exclusions. Check AI-assisted work and third-party inputs. The strongest teaching query also returned templates. Require a specific playable title. |
| Strongest sign of openness to negotiation | An archive seller explicitly invites new terms, as in the [Flash source collection](https://gregoryaveryweir.itch.io/flash-source-code-collection). A seller might already price extended scope separately, as with [Arcade Center](https://marmisdigitech.itch.io/arcade-center). | The archive may lack art or a working build. A discussion of one use says nothing about a different use. One [art seller](https://necromatador.itch.io/catfolk-npc-set-1) entertains broadcast licensing while expressly excluding AI input and training. Stop on a relevant exclusion. |
| Second source of leads | Paid supporter editions and donation thresholds can expose development products. [DOGWALK](https://store.steampowered.com/app/3833380/DOGWALK_Supporter_Pack/) bundles its editable project and production art. [The Knight of the Golden Rose](https://kiyummi.itch.io/the-knight-of-the-golden-rose) pairs art and Ren’Py source at an extra contribution threshold. | Identify the actual content behind the price. A paid base game, optional donation, soundtrack, open release or collection of sketches alone fails the test. Original paintings may differ from in-game visuals. |
| Direct control | Check priced source licenses, reskin contracts that include editable files, and source add-ons. [Polar Games](https://polargames.com.br/marketplace/white-label/) describes changes to code and art. [Famobi](https://html5games-shop.portals.famobi.com/faq) invites discussion of extended reskin rights. | Confirm the title, original artwork, publisher authority and the exact use. Broad brand licensing and an inquiry form are routing clues. Make no assumptions from a catalog-wide statement. |
| Research only | A [retired project offered as an archive](https://parallelrealities.itch.io/orb), [art reissued separately](https://mundanepixel.itch.io/beyondassets), [prototype bundle](https://www.doublefine.com/games/amnesia-fortnight/2012) or [offline research partnership](https://www.eveonline.com/news/view/eve-online-and-ai-research) can reveal an existing delivery process. | Verify a seller-initiated offer for the specific components. A [free development kit](https://store.steampowered.com/app/202522/) can include source and art without any commercial signal. Ignore financial distress, layoffs, abandoned repositories, popularity and silence. |

The question to rehearse with a publisher is whether its production team could **quote one reproducible visual fix** already packaged for developers. Offer a separate preparation fee and a reusable regression test. Start with metadata, the logic, an art layer, scene layout, scripted inputs and expected frames from one revision. Explain internal AI evaluation up front. Exclude player data, model training, onward transfer and unrelated IP. No price, message, purchase or agreement is authorized. See the [fictional buyer example](../publisher/Docking_Test.html).

## Public search test

The initial screen used six queries that did not require art terms. The unit is a listing or seller page. Each result stays with the query that found it, including irrelevant results. The storefront query can find an SDK mention, and the tutorial query can find a seller explaining how its product differs from a tutorial.

| Search | Reviewed | Paid source | Also mentions assets | Names visuals | Also a playable title |
| --- | ---: | ---: | ---: | ---: | ---: |
| Traditional direct licensing | 9 | 7 | 2 | 1 | 0 |
| Paid source upgrade | 12 | 12 | 0 | 0 | 0 |
| Teaching project | 5 | 5 | 3 | 3 | 1 |
| Broader tutorial search | 10 | 3 | 2 | 1 | 0 |
| Second storefront mention | 3 | 2 | 2 | 1 | 1 |
| Source update mention | 10 | 8 | 3 | 1 | 1 |
| Total | 49 | 37 | 12 | 7 | 3 |

The three strict matches appeared in three different searches. The pages establish packaging claims only. A separate pass found three listings with alternative licensing options, all in direct licensing. One explicitly invited an extension discussion for reskinning. None confirmed a paid agreement for our specific AI evaluation. Unknown willingness stays unknown.

**One tempting rule failed.** Among those 37 paid code listings, 3 of 7 with evidence of maintenance named visuals, compared with 4 of 30 others. All three came from the first teaching search. Outside it the result was 0 of 3. We fixed the rule before checking the first ten distinct new sellers from a changelog query. A revised source package, a specific project fix or an explicit synchronization schedule counted. Generic update promises, a first release, a changelog filename and game-only patches did not.

Nine follow-up pages offered paid source. The maintained offers scored **0 of 3** against **2 of 6** others. Both hits were components, with no qualifying title in either group. [Solar Descent](https://qhoang.itch.io/solar-descent) even lists matching versions while warning against using the assets. Keep maintenance for checking revisions. Do not boost rankings for it.

These are small, deliberately selected, sequential web searches, dominated by independent creators. We requested up to 24 results per initial query, screened repeats and previously examined sellers, excluded third-party forum posts and used up to 12 distinct initial results or ten for the broader and update checks. The follow-up requested 35 results to find ten new seller pages. We kept the first distinct seller result, including off-topic tools. Seller identity is approximate. Six initial pages and one follow-up had indexed excerpts only. No source code, paid files or builds were acquired or inspected. The 26 handpicked examples are separate. Queries, source links, positions, classifications and caveats are in the [public audit](run/audit.json). Platform differences, changing rankings, excerpt length and manual interpretation can change these counts. They cannot establish willingness rates or which channel wins for large publishers.

## Synthetic learning test

The [discovery simulator](../studio/agents/discovery_trial.py) uses fictional opportunities only. Each of five alternatives takes one turn as the informative route per seed. No public seller or ranking informs rewards. The direct control uses every slot. The other policies preserve half of the slots for direct licensing. The learner can allocate the rest to direct or one alternative. Each policy faces the same random draws and fixed external gates.

| Assumed market | Direct | 96-slot pilot | Frozen learner | Retrained |
| --- | ---: | ---: | ---: | ---: |
| One alternative works | 3,469 | 3,926 | 5,127 | 5,127 |
| All equal | 3,469 | 3,469 | 3,469 | 3,469 |
| Quotes rise as usable delivery falls | 3,469 | 3,245 | 2,490 | 3,469 |
| Direct wins | 3,469 | 2,800 | 2,610 | 3,469 |

All numbers are **simulated day-60 accepted packages** per 48,000 held-out slots per policy and scenario. Seeds 41–60 each use five rotations and 480 slots each. Upper confidence bound exploration learns from observed acceptance after two 30-day cycles. Unresolved, withheld, silent and pending cases receive no update. The pilot picks the informative route in 27 of 100 runs. The full 32 × 96 training schedule picks it 100 times in this deliberately strong, stable scenario. The refreshed policy trains on a separate recent cohort before evaluation. These assumed market differences and plentiful qualified supply make the figures unsuitable for forecasts.

In the adverse scenario, the previously favored channel changes from 68% quote probability given a reply and 80% successful delivery given signed, reviewed work to 76% and 16%. The ordinary assumptions are 48% and 58%. The frozen learner ends up with **13,138 quotes vs 10,139** for the direct control, yet loses **979** acceptances. This is why a click, call, quote or signed but unusable delivery cannot serve as success. The simulation tests the feedback mechanism. It does not identify a real winning channel.

## Local operation

~~~sh
python3 -B run.py willingness --out private/willingness-replay
python3 -B run.py scout --willingness --out private/offers-queue.json
python3 -B run.py lessons
~~~

Use a fresh output directory for each replay. The report rebuild reads local annotations without fetching URLs. The optional scout flag adds a research note to the existing order. In the original 13 records, five have traditional licensing hints and zero have fully reviewed offers. The agent never inserts the research notes into an email.

For private work, a reviewer can annotate **one exact first-party page** in a prospect’s `sources` list. The source needs its own `reviewed_on` date within 90 days and a short factual `label` that identifies payment, source code and specific visuals together. Do not add raw page text, names, links with credentials or any private details to a label. A complete `offer` annotation has the following fields.

| Key | Meaning |
| --- | --- |
| `game` | Exact title on this prospect |
| `channel` | Preassigned discovery route, one of `direct`, `upgrade`, `project`, `store`, `updates`, `archive` |
| `first_party`, `reviewed` | Reviewer verified the source and completed the observation |
| `playable_title`, `paid_source`, `visual_files` | Separate booleans confirming the playable game and joint offer for editable code and named visuals |
| `project_maintenance` | Boolean recording a substantive project revision or update schedule. Required to be true only in the dedicated updates experiment. No scoring boost. |
| `terms` | `unknown` or `discussion` for an explicit invitation to consider other uses. Use `blocked` to hold a restricted offer. An invitation grants no rights. |

Use JSON booleans. The classifier checks consistency and depends on an honest human review of the page and the exact scope. Missing evidence stays in discovery. Conflicts, restricted uses and opt-outs must stop the case. Record restrictions even when the positive language appeared elsewhere. Never change the channel to match a successful result.

1. Follow the [existing operator guide](../evidence_lab/OPERATOR.md). Use `agent` = `discovery` and one alternative as `candidate`. Start with `project`. Both arms need a reviewed call topic, an eligible direct offer and an eligible alternative in `shortlist.json`. The standard arm selects the best eligible direct row. Guided selects the best in the preassigned alternative. Keep company domains, legal entities and recipient references distinct. Verify the real contracting group across all arms.
2. Match similar companies by publisher relationship, engine, title type and age, team size and review effort. Keep the growth-call topic, message policy and `one-move-eval-v1` fixed. Record screening hours and unsuccessful searches separately to measure the cost of finding an eligible title. Studio Scout currently measures reviewed cases, so it cannot infer cost per accepted title from the queue.
3. Before any contact a person must approve the exact draft. After manual handling, record `applied_action` as `direct` or the actual alternative. Review the commercial record and the final day-60 evidence separately. A signed, accepted case needs the human checks and matching file schedule. No mail, purchase, signing or export is triggered.
4. `lessons` recomputes the discovery comparison separately for each topic, mode and candidate. Qualified quotes, signatures and acceptances stay separate. The existing matched comparison needs at least ten complete pairs in each of two qualifying waves, the same lead surviving unresolved outcomes, and a two-sided sign test at or below 0.05 on confirmation. Use one prespecified challenger at a time. Incomplete reviews hold the recommendation. No automatic activation or transfer of simulator weights occurs.

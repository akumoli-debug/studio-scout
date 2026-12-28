# Studio Scout | Publisher acquisition review

**The biggest gap is finding a publisher that can license a matched package.** Two of 13 research leads show offers for both code and art. All 13 lack a verified contracting entity, a dated check and evidence of a matching replay. The project has no confirmed seller, signed deal or tested response rate.

**Try a buyer-led demo.** Open [License one move](publisher/One_Move.html) locally and select **Send the ferry**. The publisher sees the small piece of a game the buyer wants, can inspect its source routine, original sprite, layout and replay, and can check whether a back-catalog title might fit. The scene is original and fictional. The page collects nothing.

## How to reach a publisher

My first choice is a private buyer presentation at a **porting or QA partner’s publisher showcase**. The partner can invite interested catalog managers through its own permissioned program without handing over a client list. A publisher can bring a producer who knows the build and a business lead who can discuss rights. A second option is an opt-in buyer session run by a game trade association or catalog licensing marketplace. These are proposals. No partner has been approached.

1. **Show the buyer’s example first.** Play the crossing and open the replay. A publisher can nominate a comparable interaction it already has, such as moving a tile or opening a gate. This gives an older title a potential revenue opportunity without preparing a whole repository.
2. **Ask for a price before asking for files.** A useful first response identifies one title and build, the interaction, which party controls each component, exclusions, lead time, a license price and a separate extraction fee. A referral to the correct party is valuable, but it stays below a qualified quote.
3. **Use the official licensing route for a requested follow-up.** Confirm the publisher, developer, contracting entity, co-publishers and contractors separately. If an intermediary cannot obtain an opt-in, stop there. No client lists, guessed addresses, repository targeting or automated follow-up.
4. **Give the publisher a concrete reason to participate.** The team can price its work and keep ownership. A proposed second benefit is a short private report showing whether the supplied interaction reproduced and which dependencies prevented a match. Agree on that deliverable before promising it.

The example proposes a paid, limited **90-day internal AI evaluation license**. Training, redistribution, customer access and an IP purchase are outside that offer. If the buyer needs one of those uses, define a separate brief, price and review process before testing demand. No budget or fee is assumed.

## What the project can support

| Area | Finding from the local review | Implication |
| --- | --- | --- |
| Company research | The [saved intake](demo/supply/ranked.csv) has 10 priorities, two reserves and one contact hold. Only one row has a publisher label. Three mention an offer for code, two offer art, and two offer both. | Treat the queue as leads to verify. A developer, publisher and contracting company can be three different parties. Count the company once. |
| Prioritization | [Supply intake](studio/supply.py) ranks documented availability. [Scout](studio/deals.py) scores text mentions, including some restrictions. Their first ten overlap in nine places and seven of 13 ranks differ. | Keep the supply table as the research view. Feedback on the older scout score does not reorder the Studios tab. The original intake has no separate layout signal. |
| Personalization | The existing first-contact path needs a permitted company announcement and a speaker-attributed transcript. Invited partner follow-ups have separate rules. The regression set has three eligible cases and nine holds. | Keep those rules. The buyer presentation can explain the transaction without requiring a publisher to have appeared on a podcast. Nothing in the brief authorizes personal contact. |
| Learning | The original models rank evidence, choose a question and predict a qualifying quote. They use local numeric weights. No model has observed actual publisher demand here. | Track signed and technically accepted packages separately. A failed delivery can still have had a valid quote. Never label silence as a refusal. |
| Rights and delivery | [File checks](studio/deals.py) require a single revision, grants, clearances, parties and terms. Only one of six fictional cases reached human review. The [replay drill](studio/acceptance.py) adds integers and detects a wrong result. | It cannot validate an actual game build or establish authority. Real reviewers would need to inspect permitted evidence and test an authorized package in isolation. |
| Integrations | The offline provider drill made 21 mocked calls across 15 cases, with zero network attempts and sends. The model connector was checked with test doubles. | Provider compatibility, cost, deliverability and real permission records remain unverified. The new comparison does not use any provider. |

## What actually improved

**All performance figures below are synthetic.** The 20-seed [benchmark](demo/benchmark.json) reproduced in full. Each row reports the mean score on fictional test cases.

| Decision | Baseline | Learned | Runs better / tied / worse |
| --- | ---: | ---: | ---: |
| Intended evidence pair | 25.00% | 72.21% | 20 / 0 / 0 |
| Simulated preferred question | 34.35% | 73.77% | 20 / 0 / 0 |
| Qualified among top-ranked quarter | 76.00% | 76.67% | 9 / 5 / 6 |

The evidence result measures selection before all drafting checks. On seed 41, the raw baseline chose the intended pair in 64 of 240 fictional cases. Passing those same cases through the local renderer raised that to 77. The trained selector and renderer both matched 175. The remaining 65 mismatches show why a person must still check the evidence. Studio ranking stayed at 81.67% on that seed.

The [market-change experiment](STRESS.md) also reproduced its decisions. Starting the studio model over scored 82.25% versus 82.75% for continued learning. The paired interval for the difference ran from −2.34 to +1.42 percentage points. Keep the current human order. Repeated tuning against the same validation groups and viewing the same test chart can overstate progress. Check any real change on fresh companies.

## What changed in this review

- The [publisher comparison](studio/publishers.py) follows each company through reply, qualified quote, signature and technical acceptance. It reports blockers, requires a fresh comparison before recommending a preference, and can return to an even split. It never grants rights or changes outreach.
- The [draft pipeline](studio/pipeline.py) now records feedback for the variant actually shown. A question replaced by a generated opener receives no credit. A changed title, scope, supplied evidence or interview permission blocks reuse of a previously prepared handoff. Older drafts need to be regenerated before any future handoff.
- The [evidence checks](studio/ledger.py) recognize two anchors on one page as a single source. Human review still needs to catch mirrored pages, misleading language and stale external content.
- The [learning controller](studio/review.py) now requires the lead model to improve the qualified share of the top quarter as well as probability error. Ties are averaged and each company gets one place. Unrelated labels no longer reactivate a rolled-back model. Operator scoring also checks historical labels in older state files.
- The baseline passed 64 tests. The updated suite passed 80 on Python 3.14.2. Seed 41 matched the saved experiment exactly. All 20 stress runs kept their decisions and scores. The new rollback log adds ranking checks. The only differences in stress model weights were at floating-point precision. All 28 original demo files are unchanged.

## Which test comes first?

**Test the presentation first** if the goal is a new way to reach publishers. In one opt-in program, match companies by title age, game type, team size and likely rights complexity. Randomly assign one company in each pair to the [playable brief](publisher/One_Move.html) and the other to the [plain brief](publisher/Plain_Brief.md). Hold the offer, access to a human buyer, timing and follow-up rules constant. Include all assigned companies. This measures response among invited participants. It does not establish how many publishers a host can reach.

**Test the source separately** with the same presentation for direct catalog sellers and comparable storefront publishers. This is an observational comparison. The current list has only three direct catalog entries and seven Steam or Epic entries outside the hold, all unverified. It cannot support ten verified pairs.

Record quotes by day seven for speed. The main outcome is a distinct contracting company with a signed agreement and a package that passes human technical acceptance by day 60. The 60-day observation window is a proposed test setting, separate from the 90-day usage term. Ten completed pairs are an exploratory starting point. A second group is needed before changing the recommendation. For an eventual commercial decision, also compare the license and extraction costs per accepted package, reviewer hours and usable interactions per build. The current tool has no cost or revenue data.

See the [offline test guide](publisher/README.md) for both rehearsals, the reviewed input format and rules for keeping unknown outcomes out of training.

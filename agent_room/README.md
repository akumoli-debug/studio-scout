# Agent room

[Compare free-form AI discussions with and without memory](experiment/index.html) or [replay the original structured conversations](index.html). Each HTML file works locally without a connection. If you’re viewing the repository online, download the file and open it in a browser.

## How a case can learn from earlier cases

The Mac can run a language model locally. Each specialist gets its own brief, selected replies from colleagues and a summary of permitted prior outcomes. For example, Commercial can question a pricing assumption when several quotes reached signature but few deliveries passed verification. The call coach can challenge a discovery question and ask Approach to rewrite it.

Use these commands from the project root with Python 3.10 or later. New generation uses Apple Foundation Models on a compatible Mac with macOS 26 or later, Swift and the on-device model available. Replaying the saved experiment needs only Python.

```sh
python3 -B run.py case remember
python3 -B run.py case discuss org-3 --ai
```

The first command rebuilds `private/operator_memory.json` from current final reviews. Run it again after recording or correcting outcomes. It preserves counts of reviewed cases, qualified quotes, signatures and accepted deliveries by offer, route, call concern, assigned commercial approach and quoted pricing model. It includes reviewed losses. Pricing groups cover only cases that reached a quote.

The second command reads a single existing case. Its `ai.messages` field contains the exchange. Each message lists the earlier turns that speaker saw. The `ai.cohorts` field shows the history used. A model failure stops generation. An existing hold, opt-out or completed review skips it. A change during generation discards the advice.

- **Permission.** Contributing cases and the active case need current feedback permission for cross-case recall. The reader rechecks the evidence, review history and signed files. Stale or altered memory is ignored until rebuilt. Suppression and identity checks still apply.
- **Privacy.** Recall requires at least three other eligible cases per group for the same offer. Groups overlap, so do not add them together. Private contact details, proof references, original transcripts and model prose stay out of persistent memory. The model receives approved categories and counts. AI replies stay in the current discussion.
- **Limits.** The agents use retrieved evidence during inference. Model weights stay unchanged. Generated statements may be inaccurate. They cannot update the reviewed packet, credit a delivery, contact a studio, activate a strategy or approve a deal.

## Challenge an offer before a quote

[Inspect the 16 recorded challenges](hybrid/index.html) · [Study results](hybrid/results.json) · [How we scored it](../RUN_REPORT.md#hybrid-offer-review)

Run this on an existing case after building operator memory. It is an optional, read-only second opinion.

```sh
python3 -B run.py case discuss org-3 --hybrid
```

1. The normal case review runs first. An opt-out, a hold or a completed review stops generation. A reply without a quote still permits a challenge. Once a qualified quote exists, the agents can question assumptions only.
2. The commercial agent sees the recorded approach, a candidate tactic and any permitted counts. If many cases reached signature but few passed delivery review, it asks how the buyer will check the actual package. Without comparable history it asks what supports the choice.
3. A separate reviewer classifies a claim about authority, proposes a tactic and suggests which checks to prioritize. Compare `hybrid.model_verdict` with `hybrid.evidence_status`. Only the current case can substantiate that claim. A separate text check flags possible inventions such as a price, permission, deadline or accepted delivery. It can miss paraphrases and raise false alarms.
4. The operator keeps the passing example, itemized quote and buyer evidence on the checklist. The model cannot skip a check, replace the recorded approach or grant approval. Any alternative needs independent evidence and human review. Existing consent, rights, terms and acceptance controls still apply.

### Repeat the hybrid experiment

```sh
python3 -B -m studio.agents.hybrid_lab --replay agent_room/hybrid/recording.json --out local-hybrid-replay
```

Use an unused output directory. The command checks the [recording](hybrid/recording.json) against the regenerated fictional prompts, scores both experiments and creates a standalone `index.html`. To record a separate set of fictional exchanges on a compatible Mac, replace `--replay agent_room/hybrid/recording.json` with `--generate` and choose another directory.

The experiment uses simulated outcomes from earlier scoped cases. It tests 16 invented claims across four studio concerns and four buyer needs. The operator command uses only authorized local counts and the current authority record. Its prompts differ from the study, and it never imports the synthetic history.

## Repeat the commercial comparison

The [recorded conversations](experiment/recording.json), [synthetic training history](experiment/history.json) and [results](experiment/results.json) are separate from the operator store. The replay checks the prompts against the rebuilt training wave before scoring the recorded choices. It makes no model calls. Use a fresh local directory.

```sh
python3 -B -m studio.agents.peer_lab --replay agent_room/experiment/recording.json --out local-peer-replay
```

For new on-device conversations, run the following command. Generation can take several minutes. Responses can vary between runs.

```sh
python3 -B -m studio.agents.peer_lab --generate --out local-peer-generation
```

The simulation compares the saved [adaptive commercial policy](../commercial_lab/run/results.json) with AI peers who select a discovery question, offer and fee structure. The same two invented statements go to each AI group. Only one group sees the historical choices with the highest observed acceptance rates and their sample sizes. The experiment also scores a fixed plan and a simple lookup of those historical winners.

We reuse the same 30 studio profiles, with 25 eligible and five on hold. Training uses 2,000 batches with one randomized action per simulated conversation. Evaluation uses 1,000 new batches with the same opportunities in every comparison. Two agents discuss each of 16 combinations of studio concern and buyer need. A third selects from the menu. The evaluator freezes those selections before the evaluation draws. The eight-agent example illustrates the longer case workflow separately.

The simulator scores the selections. It cannot tell whether a real studio would respond to the wording. The historical groups share profiles with the evaluation. Repetition reduces simulation noise without adding independent studios. The intervals exclude uncertainty in model outputs and the assumed market behavior.

## Original structured replay

Start with the first two cases. Both have a buyer concerned about cost. In the first, the call coach also sees a security objection in publisher feedback. Approach revises its proposal to ask for a preparation estimate without transferring files. In the second, it asks for preparation and licensing costs separately.

Select **Replay** and step through the messages. Choose **Commercial** to see how it asks Technical about inventory and Rights about the mandate. When Approach needs those answers, Commercial passes along the limits and cites the earlier turns. Select a source to follow the exchange. The shared plan shows the next reviewer and unresolved issues.

## Using it on a case

Run from the project root with Python 3.10 or later. Use the anonymous ID of an existing local case.

```sh
python3 -B run.py case discuss org-3
```

This reads the existing case and returns a JSON conversation. It never syncs a case, saves messages or changes an approval. If the working record and the reviewed files disagree, reconcile them through the normal case workflow before running the discussion again. A withdrawal or a rejected approval stops the approach.

For a queue, select one of the 15 routes to discuss per studio. This example considers a QA partner. It adds a conversation beside the existing route briefs in the local planning result.

```sh
python3 -B run.py channels --input private/queue.json --discuss qa
```

The normal channel planner still checks the local suppression register. The full queue result can contain studio details. Keep it private. A research conversation can flag a promising lead or missing evidence. It cannot supply permission or a reviewed introduction.

## What the agents share

- **Targeting** asks **Evidence** what supports a route and **Rights** whether permission covers it. A past working relationship alone cannot qualify a referral.
- **Commercial** asks **Technical** what the inventory can support and **Rights** whether the counterparty can license it. A coverage gap can stop pricing.
- **Approach** checks those limits with Commercial, then asks the **Call coach** to challenge a proposed question against reviewed publisher feedback. Buyer and publisher signals stay separate.
- **Review** records the next step, its owner and blockers. A person still decides on outreach, commercial terms and final acceptance. A signed inventory requires an independent local file check.

The default mode uses rule-based messages. Responses can depend on other agents’ answers in this case. Each agent can recall its own direct replies. The transcript links to the turns that informed each recommendation. The room rejects circular requests and stops at 24 messages. It starts fresh with each run.

Private source text, contact details and transcripts stay outside the exchange. The replay contains eight fictional examples generated by the same conversation code. They are excluded from operator feedback. The examples demonstrate workflow behavior. They do not measure acquisition outcomes.

## Reproduce the replay

Use a fresh directory.

```sh
python3 -B -m studio.agents.room --out local-room-preview
python3 -B -m unittest discover -s tests -p 'test_agent_room.py' -v
```

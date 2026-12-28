# Call coach for growth and licensing

Open the [interactive coach](preview/Call_Coach.html), select **Publishers** or **Growth calls**, pick a concern and click **Rehearse**. Answer the fictional prospect aloud before revealing the notes. Compare **Ask a question** and **Show an example**. The [wiki preview](preview/sales_wiki.txt) is the exact plain text for a dedicated sales wiki paragraph. The [audit](preview/report.json) contains counts, statement references, predictions, corrections and outcomes. These files are self-contained.

## Where to look for a bottleneck

The rehearsal used **fictional calls and outcomes**. No publisher, buyer or sales team supplied data. Treat the following as two hypotheses to test separately.

| Call type | Most frequent concern in the rehearsal | What to try next | What would count as progress |
| --- | --- | --- | --- |
| Growth | 4 of 7 companies wanted proof of added value. Two remained blocked. | Ask which defect the buyer’s current test misses. Compare that opening with showing the [docking regression](../publisher/Docking_Test.html) first. | The buyer names a failure, a pass condition and a next step. |
| Publisher | 4 of 8 companies questioned the effort to isolate one move. One remained blocked and one was pending. | Ask whether a closed QA ticket maps to code, art and a replay. Compare that with showing the [one-move inventory](../publisher/One_Move.html) first. | The rights holder can scope the extraction effort and a qualified quote. Track signature and accepted delivery separately. |

A frequently raised question may be easy to resolve. Look for repeated **blocked** outcomes as well as reach. For example, if publishers can identify a ticket but cannot isolate the files, test a smaller request for a metadata inventory and an effort estimate. If buyers cannot name a failure mode, revisit the task before asking publishers for more data. The example license covers only a proposed 90 days of internal evaluation. No training, transfer to a buyer or onward sharing follows from these conversations.

## Run one offline cycle

Use Python 3.10+ from the project root. The portable path uses keyword rules. The second command uses the installed [Apple on-device language model](https://developer.apple.com/documentation/foundationmodels/systemlanguagemodel) through Swift on a supported Mac with macOS 26+ and an available model. There is no cloud fallback or package installation.

~~~sh
python3 -B run.py coach --out private/coach-rules
python3 -B run.py coach --engine apple --out private/coach-apple
python3 -B -m unittest discover -s tests -v
~~~

Both example commands read only the [invented batch](fixtures/batch.json) and cannot target Notion. The bundled preview was generated on this Mac using the Apple engine. Two passes produced the same report. The model initially called a harness compatibility issue and a training restriction authority concerns. The reviewed corrections on calls 6 and 12 are visible in the trace. The negation filter excluded an explicit non-objection. Four model-written practice questions passed the local filters. None of the fictional comparisons met the threshold for a preferred reply.

## Local transcript intake

Use a **complete** de-identified snapshot for each run. For an authorized operator run, keep the input and outputs under the ignored `private/` directory. A rerun replaces this coaching snapshot including reversals and exclusions. No watcher starts. The pipeline never loads a provider account or writes to the lead, outreach, licensing or deal feedback stores.

~~~sh
python3 -B run.py coach --batch private/calls/batch.json --engine apple --out private/operator-coach
~~~

The batch is an object with `namespace` set to `operator` and a `calls` array. Use the fixture for structure only. Never relabel demonstration data. Use a stable, anonymous `org-1` style company code for every call with the same ultimate entity. Supply an opaque call `id`, `source` of `gong` or `chorus`, relative `file`, `motion` of `growth` or `publisher`, and `speakers` mapping every anonymous speaker alias to `prospect` or `rep`. No names, personal details, secrets, unapproved recordings or private deal terms.

- **Gong** supports [transcript JSON](https://help.gong.io/apidocs/retrieve-transcripts-of-calls) with `callTranscripts[].callId`, `transcript[].speakerId` and `sentences[].text`. See the [example export](fixtures/gong.json).
- **Chorus** supports [this normalized JSON layout](fixtures/chorus.json) with `recordings[].id` and `utterances[].speaker_id` plus `utterance`. A single `recording` object, `transcript` instead of `utterances`, and `speaker` or `speakerId` plus `text` also work. The exact native Chorus layout has not been verified against an account.
- **Either source** can use a UTF-8 text file per call with one `alias: words` line per turn. Export locally, strip timestamps if necessary and replace speaker names with aliases. Unrecognized layouts stop the batch.

An operator must verify permission and redact the content **before** intake. Only explicit `consent: true`, `redacted: true` and `suppressed: false` qualify. A hold on any record excludes its entire company. The local checks catch some sensitive strings and instruction-like content. They cannot certify de-identification. An identical provider ID replay counts once. Conflicting records and duplicated transcripts stop for reconciliation.

The model sees only eligible prospect statements, one per isolated session. Speaker aliases, rep statements, company identifiers, feedback and stages stay outside prompts. A separate session drafts practice questions from the fixed [topic descriptions and example replies](../studio/battlecards.py). No transcript text is supplied to that writer. Output is constrained to short, relevant questions and requires review. The system picks one main topic per sentence, so it can miss context, mixed concerns or sarcasm. A question mark in the first rep reply is only a coaching cue.

## Improve the next round

1. Start with no feedback. Inspect the statement table using the one-based call position after deduplication and the one-based statement number including both speakers. For a mistaken label, add a per-call correction such as `"corrections": {"2": {"reviewed": true, "label": "scope"}}`. Recheck positions after editing input. Use `none` for no objection or `other` for an unknown issue. New themes need human review before a new card enters the library.
2. Test one difference within each motion and objection. Assign comparable companies to ask first or show first. Keep the offer, timing and follow-up window fixed. Use new companies for a repeat cohort. A reviewed result belongs to one primary objection per call, with at most one current result per company, motion and topic.
3. Record what **actually happened** in a `feedback` object. Use `reviewed: true`, a detected or corrected `topic`, `strategy` of `ask` or `show`, `wave` of `initial` or `repeat`, and `result` of `cleared`, `blocked` or `pending`. Require explicit evidence of the prospect’s position. Leave silence pending. For `stage`, use `open` or `next_step` for growth. For publishers use `open`, `qualified_quote`, `signed` or `accepted` for the latest independently verified milestone. The [publisher pilot](../publisher/README.md) keeps the full commercial timeline.
4. Rerun the complete snapshot. Each objection is ranked by distinct companies within a motion. Reply order changes only when **both cohorts** have at least five companies per approach, no unreviewed or pending outcomes, and a consistent lead of at least 20 percentage points in explicit objection clearance. Missing results or reversals return the card to the question-first default. This is a practice heuristic. It cannot establish causal lift, rewrite the model, confer rights or authorize outreach.

## Notion sync stays off by default

The normal command refreshes the local wiki automatically. No Notion workspace was accessed. The adapter uses [retrieve block](https://developers.notion.com/reference/retrieve-a-block) and [update block](https://developers.notion.com/reference/update-a-block) with an explicit [API version](https://developers.notion.com/reference/versioning). Tests use a fake transport.

For a future, separately authorized integration, dedicate one childless, plain-text paragraph directly under the sales wiki page with exactly `Studio Scout | Call coach` as its initial content. Keep team-authored notes elsewhere. On an operator preview, supply both `--notion-page PAGE_UUID` and `--notion-block BLOCK_UUID`. This step is offline and prints an approval code bound to the destination and rendered content.

Only after explicit authorization and review of the entire preview, including AI questions, can a separate invocation use the same options plus `--live --approve CODE` with `NOTION_TOKEN` supplied privately through the environment. The adapter checks the destination, skips unchanged text, replaces only the managed paragraph, and verifies the returned text. A changed preview needs a fresh approval. An unexpected edit, redirected request, wrong parent or unverifiable write stops the sync. Avoid concurrent edits between the read and write. A later local suppression does not remove a prior remote snapshot until a new sync is authorized. Never export call transcripts, contact records, source code or private examples.

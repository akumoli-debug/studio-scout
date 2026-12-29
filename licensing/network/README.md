# Can the planner handle a studio it has never seen?

We selected five developers with no prior name, title or domain match in the [previous checkout](https://github.com/akumoli-debug/studio-scout/tree/1df266cccb0c15dc3c4972f4b14110b2b660242e). We deliberately looked for shared partners, a direct option and a possible disqualification. This sample cannot tell us how common those situations are.

A separate research agent gathered [28 factual observations and eight project credits](../study/new_studios.json) from 26 public URLs. The researcher knew the evidence categories and flagged a potential staffing exclusion before the run. The five identities stayed hidden from the planner author until the [rules were committed](https://github.com/akumoli-debug/studio-scout/commit/150b9e318b7462a0766335af50d5f660650a78c6). No one wrote any studio-specific approaches for these five.

The planner uses reviewed categories and fixed rules. Research still requires someone to find sources, check their meaning and assign categories. It cannot discover a private contact or infer permission from a credit.

## What changed

| Offline check | Previous planner | [First run](first_run.json) | [Revised run](current.json) |
| --- | ---: | ---: | ---: |
| Studios eligible for further research | 4 | 4 | 4 |
| Direct question patterns after removing title names | 1 | 3 | 3 |
| Title-specific direct openings | 0 | 4 | 4 |
| Studios with a named partner path | 0 | 3 | 3 |
| Distinct requests for a partner introduction | 0 | 3 | 5 |
| Studios cleared for contact | 0 | 0 | 0 |

We ran the prior scout and channel commands using the same source URLs, staffing categories and evidence flags without the new structured evidence field. Its fallback asked one generic production question. It could not use the partner credits.

The first run interpreted any tools clue as evidence of scene editing. A mod loader does not establish an internal editor history. It also reused one request across QA and publishing partners. We changed the general tools rule to check for internal history first and made partner requests depend on the work credited. An external bug form now prompts a check for an internal tracker. We also preserved earlier research holds and private exclusions during reruns.

The revised run is a retest on the same examples. It is not an independent validation. Six partner–studio pairs yield five distinct introduction requests because two co-publishers have the same job on one title. The follow-up for a given studio stays consistent across intermediaries. No replies, requested fees, introductions, verified mandates or accepted licenses were observed.

## Which partner should an operator review first?

Count each eligible company once. Select the partner covering the most studios missing from previous selections. Break ties by total distinct coverage, then normalized partner name. This minimizes duplicate reviews in this sample. It does not estimate willingness or expected revenue.

| Partner | Documented projects after the staffing screen | Additional studios in this order |
| --- | --- | ---: |
| Hooded Horse | [Old World](https://hoodedhorse.com/games/old-world) and [Olden Era](https://unfrozen.studio/press-kit/) | 2 |
| QLOC | [Expedition 33 and Olden Era](https://q-loc.com/projects/) | 1 |
| Kepler Interactive | [Expedition 33](https://www.sandfall.co/) | 0 |
| Ubisoft | [Olden Era](https://unfrozen.studio/press-kit/) | 0 |

Hooded Horse and QLOC each have two eligible credits. Alphabetical order resolves the tie. QLOC names publishers on the Olden Era project. Verify whether an introduction can reach the developer at all. Distribution, testing and porting work do not establish authority over a studio’s records.

- **If Hooded Horse declines**, Mohawk Games needs a direct check. Sandfall and Unfrozen still have alternative credits to investigate.
- **If QLOC declines**, Kepler becomes useful for Sandfall. Three studios still have possible partner paths.
- **If all credits are withheld**, the four direct research questions survive. The planner produces no introduction request.
- **If a studio already has an owner**, remove it across every path before assigning work. Do not confuse an exclusion scenario with a studio opting out. A real opt-out belongs in the suppression register.

## Run on another batch

From the project root, use a new output directory. The standard library is sufficient.

```sh
python3 -B -m studio.licensing.network --input licensing/study/new_studios.json --experiment --out private/trial
```

The command writes `network.json` with evidence, suggested questions and removal scenarios, plus `queue.json` for the existing [case workflow](../../acquisition_flow/README.md#3-prepare-one-record). Only eligible rows enter the queue. The operator still has to select a route and verify all permissions. Only use real, independently reviewed evidence in operator cases.

For your own batch use a local JSON list with one reviewed company and title per record. Reconcile aliases and parent entities before running. Here is a fictional format example.

```json
[
  {
    "studio": "Example Studio",
    "domain": "example.test",
    "title": "Example Game",
    "facts": [
      {"kind": "release", "detail": "The studio announced the launch.", "url": "https://example.test/launch"},
      {"kind": "qa", "detail": "The developer describes a retest process.", "url": "https://example.test/testing"}
    ],
    "links": [
      {"kind": "port", "partner": "Example Ports", "detail": "The studio credits a porting company.", "url": "https://example.test/credits"}
    ]
  }
]
```

The [rules](../../studio/agents/referrals.py) accept release, sales, staffing, tickets, QA (`qa`), patch, tools, code, art, replay, port, archive and transfer facts. Only staffing accepts an optional integer `count`. Omit it when the roster or contract mix is unclear. Unverified staff, revenue and ownership still need checking. Possible partner types are `publisher`, `port`, `qa`, `tools`, `fund`, `adviser` and `freelancer`. Use an empty links list when there is no supported route. Input fields for messages, scores and approvals are rejected.

An optional private ledger takes four lists of company names. Each exclusion can remove work. None can grant access.

```json
{"existing": [], "referred": [], "blocked_studios": [], "declined_partners": []}
```

```sh
python3 -B -m studio.licensing.network --input private/evidence.json --ledger private/exclusions.json --experiment --out private/review
```

Keep the ledger and its outputs private. Check opt-outs, prior referrals, current mandates, both parties’ opt-ins and compensation conflicts. Never request a partner’s client list or project files. Contact, quote approval, signature, verification and final review remain separate human decisions.

## What would demonstrate business value?

Compare direct research with partner-assisted research on fresh, comparable companies. Assign related studios together so the same introduction cannot count in both groups. Include time spent finding and checking each credit. Measure operator minutes per verified rights-holder conversation, then accepted deliveries per 100 distinct studios contacted and hours per accepted delivery. Report zero-delivery batches and separate pilot scope from full-archive scope.

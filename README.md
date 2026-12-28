# Studio Scout

Studio Scout helps teams license game source code, artwork and production records for AI evaluation. Its agents are Python modules that share a local case record. People approve outreach, terms and final delivery. The software cannot send email, sign contracts or buy data.

**[Try the interactive demo →](https://akumoli-debug.github.io/studio-scout/)**

Choose a contact route, approve or pause the first message, and check the studio’s files. After you accept the delivery, try changing the source file to see why the case reopens. The demo runs in your browser and sends nothing.

## How the agents work together

Could an AI trace a bug report back to the code and artwork behind it? To find out, a buyer wants to license five parts of *Clockwork Port* for 180 days. The request covers source code, original art and redacted copies of chats, tickets and shared drive records.

Follow **Tide Fixture Ltd**, the fictional studio behind the game, from its licensing desk to an accepted delivery. The dates come from a [scripted rehearsal](blocker_lab/WORKFLOW.md).

<picture>
  <source media="(max-width: 600px)" srcset="acquisition_flow/clockwork-port-mobile.svg">
  <img src="acquisition_flow/clockwork-port.svg" width="840" alt="Clockwork Port timeline. Agents prepare a studio brief, a draft question, a scope check and a quote breakdown. People approve outreach and terms. The day 44 signature becomes one accepted delivery on day 123 after file checks and final human approval.">
</picture>

<details>
<summary>Read the six steps in text and see the draft question</summary>

1. **Day 0 · Discovery.** The [scout and route planner](studio/channels.py) use one studio brief to check 15 routes. A reviewer verifies Tide’s identity and chooses its licensing desk.
2. **Days 0–3 · Outreach.** The [call coach](coach/README.md) flags two concerns from reviewed calls. Buyers worry about cost and studios struggle to separate files. The [approach agent](studio/agents/approach.py) turns both into one question. A reviewer checks permission and approves the draft. An operator contacts Tide manually and gets a reply on day 3.

   > Could you estimate preparation separately without transferring files?

3. **Days 4–6 · Rights and scope.** The [scope check](blocker_lab/FIELD.md) pauses until a reviewer verifies who can sign for Tide and which materials the studio controls. Both sides confirm the five items.
4. **Days 9–10 · Quote.** The pricing worksheet separates preparation costs from the license fee. Tide quotes the work. A reviewer approves the terms. The buyer review skips two questions already answered during scope and pricing.
5. **Day 44 · Signature.** Both parties sign outside Studio Scout. The license allows only the buyer to evaluate the files. The accepted delivery count is still zero.
6. **Day 123 · Delivery.** An independent verifier checks the five files against the signed list. With legal and technical reviews on record, a separate reviewer gives [final approval](licensing_review/CONTROLS.md). The case now counts as one accepted delivery.

</details>

**What happens if a file changes?** The [workflow test](tests/test_growth_workflow.py) swaps out the source file after approval. At the next check, Studio Scout stops counting the delivery and flags the case for review.

**How feedback changes the next search.** Three other fictional licensing desks turned out to be the wrong rights holders. The planner then suggested checking the contracting entity earlier for that route and buyer brief. When one studio opted out, the evidence fell below the threshold and the suggestion disappeared.

## Try it on 30 studios

Run these commands from the repository root with Python 3.10 or later. The example uses saved public research and the standard library. It needs no API keys.

```sh
python3 -B run.py scout --input licensing/run/study.json --profile studio-scope-v1 --out private/queue.json
python3 -B run.py channels --input private/queue.json --out private/routes.json
```

On a fresh checkout, **25 studios qualify for research and none are cleared for contact**. Open `private/routes.json` and compare the `publisher`, `desk` and `freelancer` entries for one studio. The planner runs the shared analysis 25 times to produce 375 route plans across 15 channels.

To follow a fictional deal through all 15 routes, run the integration test. The second command runs the full offline suite.

```sh
python3 -B -m unittest discover -s tests -p 'test_growth_workflow.py' -v
python3 -B -m unittest discover -s tests -v
```

## Where the time goes

In an [offline study](blocker_lab/README.md), we replayed the same 30 profiles 80,000 times. The scenario below assumes reviewers mistakenly treated 10% of new tasks as complete and every alternative question ran into the same obstacle.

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

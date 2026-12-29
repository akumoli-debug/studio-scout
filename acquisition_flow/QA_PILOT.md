# A paid pilot for code and redacted tickets

In the [fictional Clockwork Port case](https://akumoli-debug.github.io/studio-scout/#case), a QA partner can introduce the producer. The studio cannot license the port’s art for AI evaluation. A smaller sample can still answer a different question. Can an evaluator connect a reported defect to the code change and a test outcome?

Use [code-tickets-pilot-v1](../data/offers/code-tickets-pilot-v1.json) only if the buyer agrees to that narrower question. The pilot leaves any request for artwork unfulfilled. Keep archive and pilot counts separate.

## Replay the workflow

From the project root, run the [offline tests](../tests/test_qa_pilot.py). They use invented operator decisions, an isolated case directory and inert local files. The browser and Python rehearse the same decisions separately. The browser never writes an operator record.

```sh
python3 -B -m unittest discover -s tests -p 'test_qa_pilot.py' -v
```

Both the QA introduction and licensing desk reach final review. The fictional studio reports 96 linked fixes across 310 issues. The buyer approves 40 fixes on one revision. Signature on day 14 leaves the delivery pending. The day 30 acceptance requires verification of both files and a separate final decision. The test also changes a file after acceptance and checks that the case loses credit.

## Operating limits

1. **Route and authority.** Follow the [case commands](README.md#command-map). Select `--profile code-tickets-pilot-v1` in research and case creation. Use `--channel qa --method partner` for a reviewed QA introduction or `--channel desk --method desk` for a licensing desk. A partner needs both opt-ins, documented permission, a mandate and fee/conflict review. An operator separately verifies the studio’s signatory and each right before a qualified quote. No route authorizes contact.
2. **Scope.** The buyer must be the direct licensee. Only that recipient may evaluate the material for 30 calendar days, starting on signature. The [reviewed register](../licensing/SCOPE.md) uses the campaign ID `code-tickets-pilot-v1`. Verify team and release eligibility, code and ticket ownership and exclusions. Keep the chat and drive fields in the register. A false or unknown value there has no bearing on this pilot. A confirmed scope requires a positive count in `coverage.linked_build_code_qa`.
3. **Terms.** Put the agreed sample size in `terms.pilot_fixes` at quote time. It must be a positive integer within the reviewed coverage. The pilot requires a positive fixed fee and a human-approved quote. The example’s 40 fixes are illustrative. The same quantity and quote reference must appear on the signed schedule.
4. **Delivery.** Require a single snapshot of studio-owned code and redacted tickets. Exclude art, attachments, chat and shared drive files. Reject recurring access, training and onward sharing. Match the scoped buyer, revision, term, agreement and file grants. The inclusive `agreement_expires` date falls 29 days after signature. Require independent privacy, legal, technical and final reviews. Keep opt-outs and separate feedback permissions in force.

The [grant schedule](../licensing_review/CONTROLS.md) must also contain these fields. This fragment illustrates the fictional example only.

```json
{
  "offer": "code-tickets-pilot-v1",
  "pilot_review": {
    "linked_fixes": 40,
    "studio_owned": true,
    "attachment_free": true,
    "single_snapshot": true,
    "review_ref": "qa-3",
    "quote_ref": "quote-3"
  }
}
```

File verification compares the approved inventory with local bytes and rejects extra files. It cannot establish authorship, check the accuracy of claimed fix counts or detect attachments hidden inside a listed file. A reviewer must inspect the material and document those checks. Nothing here sends a message, signs an agreement, transfers data or pays a fee.

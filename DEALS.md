# Studio sourcing and deal review

These three Python functions use public research entered by a reviewer. They make no external requests, send no messages and cannot acquire rights. Start in the project directory.

## Try an offline import

This synthetic example uses a placeholder store URL. Paste permitted public text or an HTML extract from a real listing when testing actual leads. The importer expects English Developer and Publisher labels, each on its own line or followed by a colon and a name. Specify a single game and developer per record. Check extracted names and domains against the originals.

```python
from studio.deals import import_listing, source, route, rights, sample_manifest

lead = import_listing(
    "Developer: Example Studio\nPublisher: Fictional Publishing",
    "https://store.epicgames.com/en-US/p/example-placeholder",
    game="Test Puzzle",
    official_url="https://example.com/contact",
    official_text="Press: press@example.com\nLicensing: licensing@example.com",
)
print(source([lead])[0]["rationale"])
print(route(lead))
print(rights(lead))
mock = sample_manifest(lead)
print(rights(lead, mock))
print(rights(lead, mock, use="training"))
```

The example prioritizes the licensing inbox. Its route remains unverified. Without a manifest the deal stays on hold. The hypothetical evaluation package reaches human review. Asking for training instead blocks it again. Avoid pasting private material, source files or credentials.

## How the queue works

- **Sourcing.** The scorer returns the original fields plus a score, feature values, rationale, matched titles, merged-row count and shared-publisher flag. Commercial catalogs, public mentions of code and art, cited contacts, licensing language, publisher information and source coverage inform ranking. These cues measure research priority only. A mention of an asset can describe a restriction. The top-scoring title represents each group.
- **Entity checks.** Matching normalized company names, explicit `legal_entity` fields and `studio_aliases` lists group records. Distinct developers sharing a publisher stay separate with a flag. The deduplication is a heuristic. Recheck the legal entities before counting ten deals. A missing publisher gets a neutral feature value of 0.5.
- **Contact routing.** The importer selects listed role addresses such as licensing or business and ignores scripts and unknown inboxes. A reviewer can supply a studio-published contact page directly by setting both `contact` and `source_contact` to the cited URL. Every source record needs a `sources` list of objects with a label and HTTPS URL. The domain check compares the cited page with the inbox. For instance, Klei lists an address on a different domain, so a human needs to verify it. A domain match cannot establish signing authority.
- **Rights review.** The default scope is evaluation. Training and client transfer are independent requests. Each needs an explicit entry in both the overall uses and every corresponding file's uses. The manifest must name the studio, title, agreement and recipient, document authority, execution, third-party review, access controls, automated use and commercial terms, and itemize matching code, art and trace files from one revision. Extra files require grants too. The record is a checklist of assertions. People still need to inspect the evidence, review the terms and validate delivery.

## Testing and tuning

Run `python -B -m unittest discover -s tests -p test_deals.py -v`. See `sample_manifest()` for the complete synthetic input format. Its example flags are fabricated. Keep them out of real records.

The default weights are in `studio.deals.WEIGHTS`. A partial override such as `source(rows, {"catalog": 10})` changes one feature. The scorer multiplies each feature by its weight and divides by total absolute weight to normalize to 0–100. Negative weights favor the complementary signal. Evaluate changes on fresh outcomes and keep contact and rights gates independent of rank.

## Expanded file review

Use python -m studio.acceptance for six offline scenarios and a deterministic metadata drill. data/manifest.json contains only invented references. Each code, art, layout and trace file requires its own version, evidence reference, valid expiry and intended use. The signed agreement, recipient, legal entity, signatory evidence, third-party inventory and publisher and contractor decisions are checked separately. Dates are inclusive. The long-dated example is a test fixture, not a proposed contract term. Rights terms in drafts are hypothetical.

The technical example in data/trace.json records a starting position and five integer changes. A fixed build label must match all four files. The check adds the changes, compares the sequence with the expected result, repeats the calculation and rejects a deliberately wrong result. It never executes a vendor binary or loads actual game data. Real verification would require appropriately authorized human reviewers and an isolated build environment.

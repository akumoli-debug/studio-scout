# Studio intake and qualification

From the project root, run the first command to rebuild the 13 earlier research records. The second demonstrates four invented listings using an isolated output folder. Both work offline in Python 3.10+.

~~~sh
python -B -m studio.supply --out demo/supply
python -B -m studio.supply --csv data/example_intake.csv --csv-only --out demo/intake_example
~~~

For an approved export, copy the header in data/example_intake.csv and replace every fictional row. Use --csv private/listings.csv --out private/intake with the same command to combine it with the earlier list. Add --csv-only to exclude the earlier list. Each run replaces the five files in the chosen output folder.

## Output

- **ranked.csv** lists a preliminary contracting group per line. It records source links, contact status, acquisition question and the basis for the score. The first ten eligible rows appear in **top_ten.csv**. Research priorities remain unverified.
- **reserves.csv** distinguishes other prospects from holds. A hold needs resolution before contact. The earlier Klei business address uses a domain different from the linked studio site, so its published alias goes to manual review.
- **merge_audit.csv** ties every input row, game and original publisher label to the chosen group, merge reason and source page. An explicit legal entity groups multiple names. If an entity is absent, the program uses a provisional normalized name plus company domain. A shared publisher or domain never establishes common ownership. Check legal names and agreements independently.
- **parent_review.csv** flags shared domains, related or co-publishing companies, alias issues and uncertain control. A differing publisher requires checking who controls licensing. The earlier records flag Blendo's co-publisher. A blank queue entry cannot establish independence.

The score prioritizes leads to research. It does not estimate the chance of signature. Each of three signals (matching code, original art and replay traces) earns 25 for an offered package component, 12 for a documented technical clue, and zero for unknown, excluded or contractor-only rights. A catalog adds 10, a cited contact route adds 10 and a dedicated licensing desk with a cited route adds 5. Holds rank after the other leads. The program never combines partial asset signals across titles to claim a complete package.

The annotations in studio/supply.py reflect the earlier offline studio snapshot only. No new lookup ran. The earlier records have no exact check date, so those cells are intentionally blank. GitHub sources play no part in this business queue. All 13 lack proof of ready-to-license matching traces. First verify the official contact, then ask for an itemized quote and a metadata-only inventory of code, original art and replay traces. Check contracting authority separately. No emails, file transfers, orders or legal approvals occur.

## Input

Supply a UTF-8 CSV containing one row per title and developer. Only include public business details authorized for use. Use pipe characters between multiple publisher labels. If a label is simultaneously tied to competing entities, the program holds it for manual review. Supply each contracting entity in a consistent form, including its company suffix.

| Required column | Value |
|---|---|
| channel | Steam, Epic, Direct catalog or Licensing page |
| title, developer | Public product title and developer label |
| publisher | Published label or labels. Leave empty when unknown. |
| domain | Bare company domain |
| listing_url | HTTPS storefront, catalog or licensing URL |
| terms_url | Terms or offer URL when available |
| contact_page | Official HTTPS business contact page when available |
| evidence_date | Last actual verification date in YYYY-MM-DD form. Leave empty if unknown. |

Optional fields include legal_entity, aliases (pipe separated), parent, contact, contact_name, licensing_desk (yes or no), code, art, trace, request and risk. The three asset columns accept offered, documented, unknown, contractor and excluded. Use contractor when only a third party can license the file. Only specify contact details that appear on the cited official page. Recheck any contradictory or outdated claims manually. A proposed request never counts as an observed inventory.

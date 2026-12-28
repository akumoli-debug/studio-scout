# Review destination

This version has no email delivery integration. The rehearsal in studio/contracts.py uses an isolated transport and blocks DNS and socket connections. It tests a separate first-party workflow and a consented partner workflow. Run it with python -B -m studio.contracts. The 15 cases exercise 14 Apollo, two GitHub and five Clay mock requests. The two-source drafts and separate attribution records are in demo/contracts.json, demo/partner_ledger.json and demo/business_ledger.json. This count excludes the separate legacy rehearsal and unit tests.

| Payload | Destination column | Rule |
| --- | --- | --- |
| studio | Studio | Company label only |
| person | Professional name | Confirm exact identity and company |
| title | Professional role | Confirm role independently |
| subject | Subject | Draft only |
| body | Review text | Human inspection before any other use |
| source_urls[0] | Official announcement or approved commit | Commit evidence only for a permitted follow-up |
| source_urls[1] | Episode URL | Check speaker and transcript permissions |
| status | Queue | Must equal review_only |
| draft_id | External ID | Stable across an ambiguous submission |

Before considering an actual write, arrange a dedicated destination without sequences or connected automation. The project cannot inspect a live table. The operator must attest review_destination.mode equals manual_review, sequences_enabled and downstream_automation are both false and clay_review_allowed is true. The complete approval conditions in INTEGRATIONS.md still apply. These declarations are local operational controls. They cannot verify a provider configuration.

A timeout preserves a local attempt marker and blocks reuse. Inspect the destination independently and record exactly one resolution using the following local command with the actual ID and a nonpersonal audit reference.

~~~sh
python -m studio.handoff private/clay-log DRAFT_ID confirmed_absent AUDIT_ID
~~~

Use confirmed_present, confirmed_absent or abandon. No choice contacts a provider, removes the marker or retries the write. Any subsequent action requires manual investigation and a new decision. A blocked lookup, mismatched personal identity, invalid credential, redirect or quota error never proceeds to the Clay mock.

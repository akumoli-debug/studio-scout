# Studio scoping and delivery review

Use [scope.review(snapshot)](../studio/licensing/scope.py) for a future, separately authorized internal review. Pass one in-memory dictionary. The function returns anonymous metadata and a funnel summary. It performs no file, network, contact, approval or model update operations. The public study, synthetic experiments and [earlier evaluation campaign](../licensing_review/CONTROLS.md) stay separate.

**Readiness means a human can review the scope.** It establishes neither willingness nor rights. The criteria below are provisional. A person must establish authority, consent, permission for each data category and exact intended uses. Any approach, commercial decision or final acceptance requires separate human review.

## Input

Use exactly four top-level keys. Set `namespace` to `operator`, `campaign` to `studio-scope-v1`, `as_of` to the review cutoff in YYYY-MM-DD format and `records` to a list. Use one cumulative record per contracting group, one controlled title and a single measurement window. Reconcile parent companies and aliases before assigning IDs. Identical repeats count once. Conflicting records stop the comparison.

| Record fields | Meaning |
| --- | --- |
| `group`, `title_ref`, `review_ref` | Anonymous `org-N`, `title-N`, `review-N` references. Use positive integers for N. Store the supporting evidence in the authorized system. |
| `reviewed`, `metadata_permitted`, `suppressed` | Require true, true and false. Exclude revoked or restricted records before summarizing. |
| `fit`, `coverage`, `events` | Objects defined below. No raw messages, identities, files, sales values, player data or free text. |
| `review_minutes` | Nonnegative integer minutes across all review activity for that group. |
| `costs_usd_cents` | Integer cents per category for `sourcing`, `preparation`, `licensing`, `security` and `qa`. Include loaded reviewer costs once, in the applicable category. Include failed attempts. Never enter zero to stand for an unknown cost. |

## Review eligibility and coverage separately

In `fit`, include an integer `team_size` plus the following booleans. Use null for any unknown field. The study uses 10–500 employees as its size band and holds exceptions for separate review.

- Confirm `stable_team`, `shipped_revenue_title`, `owns_chat`, `owns_tickets`, `owns_code` and `owns_drives`. Ownership refers to the relevant company records within each system. Verify sustained collaboration and current title revenue.
- Flag `asset_store_or_template`, `other_studio_footage` and `crypto_or_token` when the proposed inventory falls under those exclusions.

In `coverage`, supply `start` and `end` dates and nested counts for `internal_issues` → `linked_build_code_qa` → `original_art` → `synchronized_inputs`. Count the same internally reproduced defects throughout. Require an identifiable build, code change and QA result for the first subset. Each subsequent count refers only to cases surviving the previous steps. Preserve unknown counts as null. Use all nulls for an unmeasured window. Ratios use the initial population, with null for a missing numerator or a missing or zero denominator. An absent replay limits one use case and leaves the broader workflow assessment intact.

## Record observed milestones

Start with an empty `events` object. After eligibility is resolved, supply only independently reviewed milestones in chronological order. Every event needs an `on` date and a distinct `review_ref` in the same anonymous format. Equal dates are permitted.

1. `scope_confirmed` records actual confirmation by a person.
2. `commercial_offer` records an offer to the studio. A separate, optional `seller_quote` can fall anywhere from scope confirmation through signing.
3. `signed` also requires a `legal_ref` of the form `legal-N`.
4. `accepted_delivery` also requires a `technical_ref` of the form `technical-N`. Count the first accepted delivery once per group.
5. `repeat_request` records explicit demand for another delivery.

The report counts eligibility gaps, failed checks and the next unobserved milestone separately. A missing milestone does not establish a refusal. Divide all included costs and review hours by the number of groups with an accepted delivery. When that count is zero the report retains totals and leaves both unit metrics undefined. The function checks structure and chronology. Reviewers remain accountable for the facts and evidence behind every reference.

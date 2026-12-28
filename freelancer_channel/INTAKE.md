# Freelancer intake for human review

Use an introducer only when a named studio has opted in and the reviewer has ruled out a direct licensing desk, existing relationship and inbound route. A helper can reduce preparation time on a case the studio has already scoped. An independent creator's own IP belongs in a separate buyer review.

| Role | Required evidence | Reviewer's next decision |
| --- | --- | --- |
| `introducer` | `agreement-N` refers to a signed or confirmed referral arrangement covering this title and both parties' opt-in. | `introduction_review` asks a human to check title control and consider one introduction. |
| `helper` | `authority-N` refers to the studio's written authorization for a count-only work plan. The exact group, title and scope must be listed in `prior_scopes`. | `preparation_review` is for an existing case only. It adds no lead and grants no file access. |
| `owner` | `provenance-N` refers to reviewed evidence of original creation and retained rights. | `separate_owner_review` requires a separate buyer brief and rights review. Keep it out of the studio funnel. |

Work for hire, portfolios, client or third-party assets and unclear provenance go on hold. A former contractor's familiarity with a game is insufficient evidence of ownership or authority.

## Run locally

For fictional cards, run the following from the project root. These cards never enter the operator path.

```sh
python3 -B -c 'from studio.licensing.freelancers import examples; from pprint import pprint; pprint(examples())'
```

For an authorized, independently reviewed local snapshot, replace the path in this command with its location. Keep operator files private and outside the repository.

```sh
python3 -B -m studio.licensing --freelancers /path/to/reviewed-freelancers.json
```

The command prints one advisory card per group and summary counts. It cannot draft or send a message, grant access, authorize payment, approve a license, mark a delivery accepted or train a policy. Any future approach and final acceptance need separate human review.

### Reusing an existing studio case

To avoid retyping active scopes, supply the original [anonymous studio register](../licensing/SCOPE.md) from the same review date. Keep the separate `prior` and `suppressed` lists for all channels. Omit `prior_scopes` entirely when using this command.

```sh
python3 -B -m studio.licensing --freelancers /path/to/reviewed-freelancers.json --studio-register /path/to/studio-scope.json
```

Studio Scout validates the register using the existing scoping rules. Every recorded studio and title blocks a new referral, including cases on hold. For a helper, the role authorization must match the same group, title and confirmed scope. Use `scope-27` for a `scope_confirmed` event with `review_ref` equal to `review-27`. A signed case is past preparation. A general record review alone is insufficient. The tool returns no ledger costs, underlying coverage or milestone data.

## Snapshot format

Use one JSON object with the exact keys below. Duplicate keys anywhere in the file cause rejection. Each `N` denotes a positive anonymous integer of up to nine digits with no leading zero. Reuse stable IDs across roles and channels. Exclude names, contacts, domains in plain text, notes, source files, credentials and evidence contents.

| Key | Value |
| --- | --- |
| `namespace`, `campaign` | `"operator"` and `"licensing-freelancers-v1"` |
| `as_of` | Local review date as `YYYY-MM-DD`. Past snapshots hold all cards. Future dates are invalid. |
| `register_reviewed` | `true` confirms a human reconciled identity aliases, all channels, open cases, permissions and opt-outs today. |
| `prior`, `suppressed` | Separate arrays of all known keys for existing cases and opt-outs respectively. Allowed references are `org-N`, `entity-N`, `domain-N`, `recipient-N`, `title-N`, `freelancer-N`. Include every relevant alias from direct, inbound and partner routes. |
| `prior_scopes` | Optional array of confirmed active cases, each with exactly `group` (`org-N`), `title_ref` (`title-N`) and `scope_ref` (`scope-N`). A title or scope cannot have conflicting bindings. Flat prior IDs alone cannot qualify a helper. |
| `records` | Array of reviewed candidate records. Use the fields below for every record. |

### Candidate record

All fields are required. For boolean checks use JSON `true`, `false` or `null` for unknown. Unknown required checks hold the case.

| Fields | Meaning |
| --- | --- |
| `group`, `title_ref`, `freelancer_ref`, `review_ref` | `org-N`, `title-N`, `freelancer-N` and a unique `review-N`. For an independent owner, `group` identifies the contracting party. |
| `aliases` | Array of every matching `org-N`, `entity-N`, `domain-N` and `recipient-N`. Require a legal entity key for every role and a domain key for studios. |
| `reviewed`, `metadata_permitted` | Both must be `true` for the record to be processed. |
| `role`, `material` | Use a role from the first table. Owners require `"original"`. Other roles require `"none"`. Other allowed values are `"client"`, `"portfolio"`, `"third_party"` and `"unknown"`, all held. |
| `offer_kind` | For an owner use `"art"`, `"code"` or `"paired"` for matching code and visuals. Unknown scope (`null`) holds the owner. Use `null` for all other roles. |
| `suppressed`, `freelancer_opt_in` | Require explicit `false` and `true` respectively. A freelancer refusal follows that person across clients. |
| `studio_opt_in`, `studio_authorized` | Both `true` for studio roles with current role-specific permission. Both `null` for independent owners. |
| `direct_route_available` | Only `false` permits introduction review. Use `true` if a direct or inbound option exists, `null` for unknown or inapplicable. |
| `fee_disclosed`, `conflict_clear` | Both `true` after disclosing the fee, including zero, and reviewing conflicts. |
| `evidence_ref`, `valid_through` | Unique role-specific reference from the first table and earliest expiry of all required permissions as `YYYY-MM-DD`, inclusive. Use `null` for missing evidence or dates. |
| `scope_ref` | A unique `scope-N` for a helper, `null` when missing or for other roles. |

Identical repeated reviews count once. Conflicting review IDs or reused evidence reject the input. Linked groups, titles and aliases share holds, including suppression on another title in a confirmed scope. Multiple competing records collapse into one hold. Existing pipeline matches block new leads. Only a confirmed scope can qualify a preparation plan.

**Limitations.** Register completeness, role evidence and permissions are human assertions. The command checks consistency within one snapshot. It cannot authenticate evidence, find omitted aliases or maintain global suppression across runs. Refresh the full register before every decision and recheck opt-outs before any future action.

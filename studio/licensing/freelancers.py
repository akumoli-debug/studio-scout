"""Review anonymous freelancer routes. No draft, file intake, approval or learning."""
from .. import clock
from collections import defaultdict
from datetime import date
import json
import re


CAMPAIGN = "licensing-freelancers-v1"
FIELDS = {"namespace", "campaign", "as_of", "register_reviewed", "prior", "suppressed", "records"}
FLAGS = {"reviewed", "metadata_permitted", "suppressed", "freelancer_opt_in", "studio_opt_in",
         "fee_disclosed", "conflict_clear", "studio_authorized", "direct_route_available"}
RECORD = FLAGS | {"group", "aliases", "title_ref", "freelancer_ref", "role", "material", "offer_kind",
                  "review_ref", "valid_through", "evidence_ref", "scope_ref"}
ALIASES = ("org", "domain", "entity", "recipient")
REGISTER = (*ALIASES, "title", "freelancer")
PROOFS = {"introducer": "agreement", "helper": "authority", "owner": "provenance"}
MATERIAL = ("none", "original", "client", "portfolio", "third_party", "unknown")
OWNER_CHECKS = {
    "art": "Check the original artwork and each underlying layer. No source code is offered.",
    "code": "Check the original source and dependency exclusions. No visual rights are offered.",
    "paired": "Check rights to code and visuals separately, then confirm they match the same revision.",
}
REVIEW = {
    "introducer": ("introduction_review", "Check studio fit and title control, then seek separate human approval for one introduction."),
    "helper": ("preparation_review", "Attach a count-only work plan to the existing scope for human review. No new lead or file access."),
    "owner": ("separate_owner_review", "Outside the studio brief. Review original IP under a separate buyer request and verify chain of title."),
}
SAFETY = dict(human_review_only=True, sending_enabled=False, approved_for_contact=False,
              clearance_granted=False, purchasing_enabled=False, file_access_granted=False,
              automatic_activation=False, learning_enabled=False)


def _check(ok, field, reason):
    if not ok:
        raise ValueError(f"{field} requires {reason}.")


def loads(text):
    """Reject ambiguous input before a duplicate field can hide a refusal."""
    def unique(pairs):
        row = dict(pairs)
        _check(len(row)==len(pairs), "snapshot", "distinct JSON keys in every object")
        return row

    def invalid_constant(_):
        raise ValueError("Use standard JSON values in the snapshot.")

    snapshot = json.loads(text, object_pairs_hook=unique, parse_constant=invalid_constant)
    _check(isinstance(snapshot, dict), "snapshot", "one JSON object")
    return snapshot


def _ref(value, prefixes, field):
    _check(isinstance(value, str) and re.fullmatch(
        rf"(?:{'|'.join(prefixes)})-[1-9][0-9]{{0,8}}", value), field,
        "an anonymous " + " or ".join(prefixes) + " reference ending in -N")


def _refs(values, prefixes, field):
    _check(isinstance(values, list), field, "a list of anonymous references")
    for value in values:
        _ref(value, prefixes, field)
    return set(values)


def _day(value, field):
    _check(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
           field, "a date in YYYY-MM-DD format")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{field} requires a valid calendar date.") from None


def _validate(row, index):
    field = f"records[{index}]"
    _check(isinstance(row, dict) and set(row)==RECORD, field, "exactly the fields in freelancer_channel/INTAKE.md")
    _check(row["reviewed"] is True and row["metadata_permitted"] is True, field, "reviewed, permitted metadata")
    for key in FLAGS:
        _check(row[key] is None or type(row[key]) is bool, f"{field}.{key}", "true, false or null")
    for key,prefix in (("group","org"),("title_ref","title"),("review_ref","review"),("freelancer_ref","freelancer")):
        _ref(row[key], (prefix,), f"{field}.{key}")
    _refs(row["aliases"], ALIASES, field+".aliases")
    _check(row["role"] in tuple(PROOFS), field+".role", "introducer, helper or owner")
    _check(row["material"] in MATERIAL, field+".material", "a listed material category")
    _check(row["offer_kind"] is None or (row["role"]=="owner" and row["offer_kind"] in tuple(OWNER_CHECKS)),
           field+".offer_kind","art, code or paired for an owner, otherwise null")
    if row["evidence_ref"] is not None:
        _ref(row["evidence_ref"], (PROOFS[row["role"]],), field+".evidence_ref")
    if row["scope_ref"] is not None:
        _check(row["role"]=="helper", field+".scope_ref", "null except for a helper")
        _ref(row["scope_ref"], ("scope",), field+".scope_ref")
    if row["valid_through"] is not None:
        _day(row["valid_through"], field+".valid_through")


def _groups(records, prior_scopes, ledger_links):
    """Follow transitive aliases. A common introducer alone does not merge clients."""
    graph, by_group = defaultdict(set), defaultdict(list)
    # A refusal recorded only against another title in the studio's existing
    # scope must follow the studio, including into preparation-only reviews.
    for group, title in ledger_links | {(g,t) for g,t,_ in prior_scopes}:
        graph[group].add(title)
        graph[title].add(group)
    for row in records:
        group = row["group"]
        keys = set(row["aliases"]) | {row["title_ref"]}
        if row["role"]=="owner":
            keys.add(row["freelancer_ref"])
        for k in keys:
            graph[group].add(k)
            graph[k].add(group)
        by_group[group].append(row)
    visited = set()
    for key in sorted(by_group):
        if key in visited:
            continue
        todo, related = [key], set()
        while todo:
            node = todo.pop()
            if node not in related:
                related.add(node)
                todo.extend(graph[node] - related)
        visited.update(related)
        yield related, [r for k in sorted(related) for r in by_group.get(k,())]


def _scope_key(row):
    return row["group"], row["title_ref"], row["scope_ref"]


def _prior_scopes(values):
    _check(isinstance(values,list),"prior_scopes","a list of confirmed scope records")
    keys, titles, refs = set(), set(), set()
    for i,record in enumerate(values):
        field = f"prior_scopes[{i}]"
        _check(isinstance(record,dict) and set(record)=={"group","title_ref","scope_ref"},
               field,"exactly group, title_ref and scope_ref")
        for key,prefix in (("group","org"),("title_ref","title"),("scope_ref","scope")):
            _ref(record[key],(prefix,),field+"."+key)
        binding = _scope_key(record)
        if binding not in keys:
            _check(record["scope_ref"] not in refs and record["title_ref"] not in titles,field,
                   "one unambiguous current studio, title and scope binding")
            keys.add(binding)
            titles.add(record["title_ref"])
            refs.add(record["scope_ref"])
    return keys


def _studio_history(snapshot, as_of):
    """Reuse the scoping ledger without copying its private coverage or costs."""
    from . import scope
    ledger = scope.review(snapshot,strict=True)
    _check(ledger["as_of"] == as_of, "studio register", "the same review date as freelancer intake")
    prior, bindings, seen_titles = set(), [], {}
    for record in snapshot["records"]:
        group, title = record["group"], record["title_ref"]
        _check(seen_titles.setdefault(title,group)==group, "studio register", "one group per title")
        prior.update((group,title))
        events = record["events"]
        # Only an existing scope awaiting a commercial decision can use count-only help.
        # Never turn an old signature or a delivery into another referral or work plan.
        if "scope_confirmed" in events and "signed" not in events:
            ref = events["scope_confirmed"]["review_ref"]
            bindings.append(dict(group=group,title_ref=title,scope_ref="scope-"+ref.removeprefix("review-")))
    return prior, _prior_scopes(bindings), {(g,t) for t,g in seen_titles.items()}


def _blocker(row, prior_scopes, today):
    role = row["role"]
    aliases = {key.split("-")[0] for key in row["aliases"]}
    if "entity" not in aliases or (role!="owner" and "domain" not in aliases):
        return "Reconcile entity and applicable studio domain aliases."
    if row["freelancer_opt_in"] is not True:
        return "Hold for explicit freelancer opt-in."
    if role!="owner" and (row["studio_opt_in"] is not True or row["studio_authorized"] is not True):
        return "Hold for studio opt-in and role-specific authority."
    if role=="owner" and (row["studio_opt_in"] is not None or row["studio_authorized"] is not None):
        return "Separate an independent work from client relationships."
    if role=="introducer" and row["direct_route_available"] is not False:
        return "Check existing direct and inbound routes first. Reserve referrals for confirmed gaps."
    if row["material"] != ("original" if role=="owner" else "none"):
        return "Exclude client work, portfolios, unverified or third-party material. Referrals and helpers supply no assets."
    if role=="owner" and row["offer_kind"] is None:
        return "Identify the original visual assets, source code or matched pair offered for separate review."
    if row["fee_disclosed"] is not True or row["conflict_clear"] is not True:
        return "Disclose fees including zero and resolve conflicts with a reviewer."
    if not row["evidence_ref"]:
        return f"Record reviewed {PROOFS[role]} evidence for this role and title."
    if not row["valid_through"] or row["valid_through"]<today:
        return "Refresh expired or undated evidence before review."
    if role=="helper" and _scope_key(row) not in prior_scopes:
        return "Require a confirmed existing studio case and title scope before preparation."


def _cards(records, prior, suppressed, current, today, prior_scopes, ledger_links=frozenset()):
    # A freelancer refusal blocks their participation across clients. A studio
    # refusal should not suppress every other studio the same producer represents.
    denied = suppressed | {r["freelancer_ref"] for r in records if r["freelancer_opt_in"] is False}
    prior = prior | {ref for group,title,_ in prior_scopes for ref in (group,title)}
    cards = []
    ledger_groups = {g for g,_ in ledger_links}
    for keys, rows in _groups(records, prior_scopes, ledger_links):
        row = rows[0]
        blockers = []
        if (keys & suppressed or any(r["freelancer_ref"] in denied or
                r["suppressed"] is not False or r["studio_opt_in"] is False for r in rows)):
            blockers.append("Suppression or refusal applies. Stop all approaches for this group.")
        if not current:
            blockers.append("Refresh the complete pipeline and suppression check today.")
        if len(rows)>1 or len(keys & ledger_groups)>1:
            blockers.append("Resolve overlapping identities, titles or competing roles in a single case.")
        if row["role"]!="helper" and (keys & prior or row["freelancer_ref"] in prior):
            blockers.append("Existing pipeline match. Reconcile with its owner and avoid another introduction.")
        if reason := _blocker(row,prior_scopes,today):
            blockers.append(reason)
        status, step = ("hold",blockers[0]) if blockers else REVIEW[row["role"]]
        if status=="separate_owner_review":
            step += " " + OWNER_CHECKS[row["offer_kind"]]
        cards.append(dict(group=row["group"], title_ref=row["title_ref"] if len(rows)==1 else "",
                          role=row["role"] if len(rows)==1 else "multiple", status=status,
                          blockers=blockers, next_step=step))
    return cards


def review(snapshot, *, studio_register=None):
    """Review one complete current register in memory. Results confer no authority."""
    _check(isinstance(snapshot,dict) and set(snapshot)-{"prior_scopes"}==FIELDS, "snapshot",
           "exactly the fields in freelancer_channel/INTAKE.md")
    _check(snapshot["namespace"]=="operator" and snapshot["campaign"]==CAMPAIGN,
           "snapshot", "the operator freelancer campaign")
    _check(snapshot["register_reviewed"] is True,"register_reviewed","a human check of the full register")
    today = clock.today().isoformat()
    _day(snapshot["as_of"],"as_of")
    _check(snapshot["as_of"]<=today,"as_of","a current or past snapshot")
    prior = _refs(snapshot["prior"],REGISTER,"prior")
    if studio_register is None:
        prior_scopes = _prior_scopes(snapshot.get("prior_scopes",[]))
        ledger_links = set()
    else:
        _check("prior_scopes" not in snapshot, "prior_scopes", "omission when using the studio register")
        matches, prior_scopes, ledger_links = _studio_history(studio_register,snapshot["as_of"])
        prior |= matches
    suppressed = _refs(snapshot["suppressed"],REGISTER,"suppressed")
    _check(isinstance(snapshot["records"],list),"records","a list of reviewed records")
    seen, proofs = {}, set()
    for i,row in enumerate(snapshot["records"]):
        _validate(row,i)
        ref = row["review_ref"]
        if ref in seen:
            _check(seen[ref]==row,f"records[{i}].review_ref","one distinct record per review")
            continue
        seen[ref] = row
        for key in ("evidence_ref","scope_ref"):
            if row[key]:
                _check(row[key] not in proofs,f"records[{i}].{key}","a distinct title-specific reference")
                proofs.add(row[key])
    cards = _cards(seen.values(),prior,suppressed,snapshot["as_of"]==today,today,prior_scopes,ledger_links)
    totals = dict.fromkeys(("hold",*(value[0] for value in REVIEW.values())),0)
    for card in cards:
        totals[card["status"]] += 1
    return dict(namespace="operator",campaign=CAMPAIGN,as_of=snapshot["as_of"],cards=cards,
                totals=totals,groups=len(cards),duplicates=len(snapshot["records"])-len(seen),**SAFETY)


def examples():
    """Fictional inputs use the same pure gates without creating an operator snapshot."""
    def row(i,role="introducer",**changes):
        owner = role=="owner"
        record = dict(group=f"org-{i}",title_ref=f"title-{i}",aliases=[f"entity-{i}",f"domain-{i}"],
                      freelancer_ref=f"freelancer-{i}",role=role,material="original" if owner else "none",
                      offer_kind="paired" if owner else None,
                      suppressed=False,freelancer_opt_in=True,studio_opt_in=None if owner else True,
                      direct_route_available=False if role=="introducer" else None,
                      studio_authorized=None if owner else True,fee_disclosed=True,conflict_clear=True,
                      evidence_ref=f"{PROOFS[role]}-{i}",scope_ref=f"scope-{i}" if role=="helper" else None,
                      valid_through="2026-12-31")
        return {**record,**changes}
    records = [row(1), row(2,"helper"), row(3,"owner"), row(4,"owner",material="client"),
               row(5,"owner",material="portfolio"), row(6,evidence_ref=None),row(7),row(8)]
    result = _cards(records,{"entity-7"},{"domain-8"},True,"2026-12-01",{("org-2","title-2","scope-2")})
    stories = [
        "A freelance release producer offers an introduction after a port ships. Both sides opted in and there is no direct route.",
        "A studio authorizes a QA specialist to plan an aggregate coverage count for an existing scope.",
        "A solo developer offers the original sprite sheets and matching source for a self-funded game.",
        "A contractor offers a former client's unreleased game assets.",
        "An artist presents a portfolio as evidence of permission to license the work.",
        "A publishing consultant has no documented referral arrangement for this title.",
        "A producer offers an introduction to a studio already in the pipeline under another name.",
        "A studio previously opted out through its business domain.",
    ]
    return [dict(card,namespace="simulation",synthetic=True,story=story)
            for card,story in zip(result,stories,strict=True)]

"""Read-only review of independently confirmed, anonymous studio metadata."""
from .. import clock, offers
from collections import Counter
from datetime import date
import re

CAMPAIGN = offers.STUDIO_SCOPE
REQUIRED = ("stable_team", "shipped_revenue_title", "owns_chat", "owns_tickets", "owns_code", "owns_drives")
EXCLUSIONS = ("asset_store_or_template", "other_studio_footage", "crypto_or_token")
COUNTS = ("internal_issues", "linked_build_code_qa", "original_art", "synchronized_inputs")
FUNNEL = ("scope_confirmed", "commercial_offer", "signed", "accepted_delivery", "repeat_request")
EARLY = ("contacted", "replied", "declined", "opted_out")
STAGES = (*EARLY, *FUNNEL, "seller_quote")
COSTS = ("sourcing", "preparation", "licensing", "security", "qa")
FIELDS = {"group", "title_ref", "reviewed", "review_ref", "metadata_permitted", "suppressed",
          "fit", "coverage", "events", "review_minutes", "costs_usd_cents"}


def _fields(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError("Use the exact anonymous fields in licensing/SCOPE.md.")


def _reference(value, prefix):
    if not isinstance(value, str) or not re.fullmatch(prefix + r"-[1-9][0-9]{0,8}", value):
        raise ValueError("Supply an anonymous " + prefix + "-N reference.")


def _day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("Use a calendar date in YYYY-MM-DD format.")
    return date.fromisoformat(value)


def _count(value):
    if type(value) is not int or not 0 <= value <= 10**15:
        raise ValueError("Use a nonnegative integer count, minutes or cost in cents.")
    return value


def _fit(fit, campaign=CAMPAIGN):
    _fields(fit, ("team_size", *REQUIRED, *EXCLUSIONS))
    required = ("stable_team", "shipped_revenue_title", *offers.ownership(campaign))
    unknown = sorted(k for k in ("team_size", *required, *EXCLUSIONS) if fit[k] is None)
    failed = []
    if fit["team_size"] is not None and not 10 <= _count(fit["team_size"]) <= 500:
        failed.append("outside_size_band")
    for key in (*REQUIRED, *EXCLUSIONS):
        value = fit[key]
        if value is None:
            continue
        if type(value) is not bool:
            raise ValueError("Use reviewed booleans or null for unresolved criteria.")
        if key in (*required, *EXCLUSIONS) and value != (key in required):
            failed.append(key)
    return failed, unknown


def _ratio(numerator, denominator):
    return None if numerator is None or not denominator else round(numerator / denominator, 6)


def _coverage(row, as_of):
    _fields(row, ("start", "end", *COUNTS))
    if any(v is not None for v in row.values()) and not _day(row["start"]) <= _day(row["end"]) <= as_of:
        raise ValueError("Use a single completed observation window for this title.")
    # Art may have a stand-alone inventory independent of linked code.
    if row["original_art"] is not None:
        _count(row["original_art"])
    previous = None
    for key in ("internal_issues","linked_build_code_qa","synchronized_inputs"):
        if row[key] is not None:
            count = _count(row[key])
            if previous is not None and count > previous:
                raise ValueError("Each known subset must fit every earlier known count.")
            previous = count
    return {"start": row["start"], "end": row["end"], "counts": {k:row[k] for k in COUNTS},
            "share_of_internal": {k:(_ratio(row[k], row[COUNTS[0]]) if k!="original_art"
                                     or row[k] is None or row[COUNTS[0]] is None or row[k]<=row[COUNTS[0]]
                                     else None) for k in COUNTS[1:]}}


def _events(events, as_of, receipts):
    if not isinstance(events, dict) or not set(events).issubset(STAGES):
        raise ValueError("Record only supported, independently reviewed milestones.")
    days = {}
    for stage, event in events.items():
        extra = {"signed": "legal_ref", "accepted_delivery": "technical_ref"}.get(stage)
        _fields(event, ("on", "review_ref", extra) if extra else ("on", "review_ref"))
        if extra:
            _reference(event[extra], extra.removesuffix("_ref"))
            if event[extra] in receipts:
                raise ValueError("Verify the distinct legal and technical evidence for this company.")
            receipts.add(event[extra])
        _reference(event["review_ref"], "review")
        if event["review_ref"] in receipts:
            raise ValueError("Each stage needs a distinct human review reference.")
        receipts.add(event["review_ref"])
        days[stage] = _day(event["on"])
        if days[stage] > as_of:
            raise ValueError("A milestone cannot follow the snapshot.")
    for prior, stage in zip(FUNNEL, FUNNEL[1:]):
        if stage in days and (prior not in days or days[prior] > days[stage]):
            raise ValueError("Review scope, offer, signature, acceptance and repeat request in order.")
    for stage in ("replied","declined"):
        if stage in days and ("contacted" not in days or days[stage]<days["contacted"]):
            raise ValueError("Record contact before a reply or decline.")
    if any(days[k]>days["scope_confirmed"] for k in ("contacted","replied") if k in days and "scope_confirmed" in days):
        raise ValueError("Contact or reply cannot follow the confirmed scope.")
    if "declined" in days and any(v>days["declined"] for v in days.values()):
        raise ValueError("Do not advance a declined case.")
    if "seller_quote" in days and ("scope_confirmed" not in days or
            not days["scope_confirmed"] <= days["seller_quote"] <= days.get("signed", as_of)):
        raise ValueError("Record a seller quote separately between scope confirmation and signature.")


def _review(snapshot):
    """Summarize one authorized snapshot. No side effects, action permissions or learning writes."""
    _fields(snapshot, ("namespace", "campaign", "as_of", "records"))
    if (snapshot["namespace"] != "operator" or snapshot["campaign"] not in offers.STUDIO_PROFILES
            or not isinstance(snapshot["records"], list)):
        raise ValueError("Use separate, authorized studio scoping records for this campaign.")
    as_of = _day(snapshot["as_of"])
    if as_of > clock.today():
        raise ValueError("Use a dated review of already observed outcomes.")
    seen, receipts, cards = {}, set(), []
    totals = dict.fromkeys(("studios", "unknown", "held", "ready_for_scope_review", *STAGES), 0)
    costs, minutes = dict.fromkeys(COSTS, 0), 0
    unresolved, failed, pending = Counter(), Counter(), Counter()
    for row in snapshot["records"]:
        _fields(row, FIELDS)
        if row["reviewed"] is not True or row["metadata_permitted"] is not True or row["suppressed"] is not False:
            raise ValueError("Use only permitted, unsuppressed, human-reviewed metadata.")
        group = row["group"]
        _reference(group, "org")
        _reference(row["title_ref"], "title")
        _reference(row["review_ref"], "review")
        issues, gaps = _fit(row["fit"], snapshot["campaign"])
        coverage = _coverage(row["coverage"], as_of)
        _fields(row["costs_usd_cents"], COSTS)
        _count(row["review_minutes"])
        for amount in row["costs_usd_cents"].values():
            _count(amount)
        if group in seen:
            if seen[group] != row:
                raise ValueError("Resolve conflicting snapshots for the same contracting company.")
            continue
        seen[group] = row
        if row["review_ref"] in receipts:
            raise ValueError("Use a distinct review reference per company.")
        receipts.add(row["review_ref"])
        events = row["events"]
        _events(events, as_of, receipts)
        if (snapshot["campaign"] == offers.PILOT and "scope_confirmed" in events
                and not coverage["counts"]["linked_build_code_qa"]):
            raise ValueError("A confirmed pilot scope requires reviewed linked fixes.")
        if set(events).difference(EARLY) and (issues or gaps):
            raise ValueError("Resolve studio eligibility before recording milestones for this campaign.")
        status = "held" if issues else "unknown" if gaps else "ready_for_scope_review"
        totals["studios"] += 1
        totals[status] += 1
        for stage in events:
            totals[stage] += 1
        failed.update(issues)
        unresolved.update(gaps)
        if status == "ready_for_scope_review" and not {"declined","opted_out"} & events.keys():
            next_stage = next((k for k in FUNNEL if k not in events), None)
            if next_stage:
                pending[next_stage] += 1
        minutes += row["review_minutes"]
        for category in COSTS:
            costs[category] += row["costs_usd_cents"][category]
        cards.append(dict(group=group, title_ref=row["title_ref"], status=status, failed=issues,
                          unknown=gaps, coverage=coverage, observed_stages=[s for s in STAGES if s in events]))
    accepted = totals["accepted_delivery"]
    return dict(namespace="operator", campaign=snapshot["campaign"], as_of=as_of.isoformat(), totals=totals,
                duplicates=len(snapshot["records"])-len(seen), studios=sorted(cards, key=lambda c:c["group"]),
                unresolved=dict(unresolved), failed=dict(failed), awaiting_stage=dict(pending),
                review_minutes=minutes, reviewer_hours=_ratio(minutes, 60),
                hours_per_accepted=_ratio(minutes, 60*accepted),
                costs_usd_cents=costs, total_usd_cents=sum(costs.values()),
                cost_per_accepted_usd=_ratio(sum(costs.values()), 100*accepted),
                human_review_only=True, sending_enabled=False, clearance_granted=False, automatic_activation=False)


def review(snapshot, *, strict=False, campaign=CAMPAIGN):
    """Report usable rows and named exclusions. Downstream authorization requires strict mode."""
    _fields(snapshot, ("namespace", "campaign", "as_of", "records"))
    if snapshot["campaign"] != campaign:
        raise ValueError("Use the studio register for the selected offer.")
    if not isinstance(snapshot["records"], list):
        raise ValueError("Expected a list of scoping records.")
    _review(dict(snapshot,records=[]))
    usable, problems, excluded, groups, receipts = [], [], [], {}, {}
    conflicts = set()
    for index,row in enumerate(snapshot["records"]):
        try:
            group = row.get("group") if isinstance(row,dict) else None
            _reference(group,"org")
            if groups.setdefault(group,row)!=row:
                conflicts.add(group)
            if row.get("suppressed") is True or "opted_out" in (row.get("events") or {}):
                excluded.append(dict(group=group,index=index,reason="suppressed"))
                continue
            _review(dict(snapshot,records=[row]))
            refs = [row["review_ref"]]+[value for ev in row["events"].values()
                                           for key,value in ev.items() if key.endswith("_ref")]
            for ref in refs:
                owner = receipts.setdefault(ref,group)
                if owner!=group:
                    conflicts.update((owner,group))
            usable.append(row)
        except (ValueError,TypeError,KeyError,AttributeError):
            problems.append(dict(index=index, reason="Check the record fields, dates, fit and evidence references."))
    if conflicts:
        usable = [row for row in usable if row["group"] not in conflicts]
        problems.extend(dict(group=g, reason="Reconcile conflicting cases or reused evidence.") for g in sorted(conflicts))
    if (strict and (problems or excluded)) or (problems and not usable and not excluded):
        raise ValueError("Resolve excluded or invalid studio records before using this register.")
    result = _review(dict(snapshot,records=usable))
    result["totals"]["opted_out"] = len({item["group"] for item in excluded})
    return dict(result, excluded=excluded, problems=problems, evidence_level="asserted",learning_enabled=False)

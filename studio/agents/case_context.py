"""Project a local operator case into the small fact vocabulary shared by agents."""
from .. import authority, cases, channels, checkpoints as gates, clock, eligibility, offers, suppression
from . import calls, signals


def _coverage(record):
    register = record["studio_register"]
    if register is None:
        return "unknown"
    # _check has already validated this register and its binding to the case.
    card, = register["records"]
    kinds = set(offers.load(record["offer"])["required_kinds"])
    fields = {"art": "original_art", "tickets": "internal_issues", "trace": "synchronized_inputs"}
    checks = [fields[k] for k in kinds if k in fields]
    if {"code", "tickets"} <= kinds:
        checks.append("linked_build_code_qa")
    counts = [card["coverage"][k] for k in checks]
    if 0 in counts:
        return "gap"
    if "scope_confirmed" in card["events"]:
        return "confirmed"
    return "linked" if counts and all(counts) else "unknown"


def _stage(folder):
    # Use the same packet and approval checks as the operator workflow. Calling
    # checkpoint() or status() here would also write previews or suppression data.
    history = gates._history(folder)
    if any((gates._latest(history, step) or {}).get("decision") in ("reject", "revoke")
           for step in gates.STEPS):
        # A revocation still applies if the withdrawn package is no longer on disk.
        return "revoked"
    try:
        state = gates._check(folder)[0]
    except ValueError as error:
        if str(error).startswith("technical.json package check missing"):
            return "verify"
        raise
    status = state["status"]
    if status in ("changed", "revise"):
        return "stale"
    if status == "reviewed":
        return "reviewed" if state["reason"] == "accepted" else "closed"
    if status in ("awaiting_terms", "awaiting_outcome"):
        return status
    if status == "pending":
        return state["stage"]
    raise ValueError("Unknown checkpoint state.")


def _intake_stage(folder, record):
    """Explain missing permission only when the operator's copies agree."""
    names = ("case", "prospect", "terms", "outcome", "manifest")
    if any((folder / (name + ".json")).is_symlink() for name in names):
        return "invalid"
    if not any((folder / (name + ".json")).exists() for name in (*names, "reviews", "technical")):
        return "intake"
    expected = cases._project(record)
    for name in names:
        if (folder / (name + ".json")).exists() != (name in expected):
            return "invalid"
        if name in expected and gates.digest(gates._read(folder, name)) != gates.digest(expected[name]):
            return "invalid"
    return "intake"


def _context(folder):
    record = gates._read(folder, "opportunity")
    cases._validate(record, folder.name)
    authority.check_assignment(folder, record)
    prospect = record["prospect"]
    # New intake templates have null suppression fields. They convey no permission.
    flags = {k: v for k, v in prospect.items() if v is not None or k not in cases.CONTACT}
    if eligibility.suppressed(flags) or record["outcome"]["reason"] in ("opt_out", "opted_out"):
        return dict(stage="suppressed")
    if record["referrals"] and suppression.suppressed(
            dict(freelancer_ref=record["referrals"]["record"]["freelancer_ref"])):
        return dict(stage="suppressed")
    channel = record["channel"]
    proof = record.get("authority")
    if proof and proof["status"] != "verified":
        return dict(stage="closed", channel=channel, authority=proof["reason"])
    if record["outcome"]["reason"] == "declined":
        return dict(stage="closed")
    if record.get("recheck") or cases._stage_missing(record):
        return dict(stage="invalid")

    partner = channel in channels.PARTNERS - {"freelancer"}
    missing = cases._missing(record)
    needs_opt_in = partner and record["route"].get("partner_opt_in") is not True
    if missing or needs_opt_in:
        if _intake_stage(folder, record) == "invalid":
            return dict(stage="invalid")
        if (record["terms"]["contacted_on"] or record["outcome"]["reason"]
                or gates._history(folder) or record["schedule"]):
            return dict(stage="invalid")
        if not needs_opt_in and not any(k.startswith("route.") or k == "referrals" for k in missing):
            return dict(stage="incomplete")
        return dict(stage="intake", channel=channel, permission=False)
    stage = _stage(folder)
    if stage in ("stale", "revoked"):
        return dict(stage=stage)
    if stage == "outreach" and (record["terms"]["contacted_on"] or record["outcome"]["reason"]):
        return dict(stage="invalid")
    # Before a terms packet exists, _check returns before authority.check_terms.
    # Never present an expired or conflicted review to peers as current proof.
    # Later stages retain the original terms review's effective date.
    if proof and stage in ("outreach", "awaiting_terms"):
        reviewed = gates._day(proof["reviewed_on"], "authority.reviewed_on")
        outreach = gates._latest(gates._history(folder), "outreach")
        conflict = (outreach and outreach["decision"] == "approve"
                    and outreach["reviewer"] == proof["reviewer"])
        if conflict or not 0 <= (clock.today() - reviewed).days <= 90:
            proof = None
    if gates.digest(gates._read(folder, "opportunity")) != gates.digest(record):
        return dict(stage="invalid")
    context = calls.extract(record["coach"], simulated=False) if record["coach"] is not None else None
    pages, _ = signals.sources(prospect)
    kinds = tuple(offers.load(record["offer"])["required_kinds"])
    return dict(channel=channel, stage=stage, permission=stage != "closed", kinds=kinds,
                authority="verified" if proof else "pending", coverage=_coverage(record),
                focus=context.focus if context else None, obstacle=context.obstacle if context else None,
                pages=sum(bool(page["fresh"]) for page in pages.values()),
                quoted=stage not in ("outreach", "awaiting_terms") and bool(record["terms"]["qualified_quote_on"]),
                signed=stage in ("verify", "final", "reviewed", "closed") and bool(record["outcome"]["signed_on"]))


def case_context(group):
    """Read one operator case without copying private text, contacts or receipts."""
    try:
        return _context(gates.location(group))
    except (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError, OverflowError, RecursionError):
        return dict(stage="invalid")

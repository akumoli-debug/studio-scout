"""Opt-in operator history. The local snapshot stores counts, never case records."""
from .. import authority, checkpoints as gates, clock, publishers, review, suppression
from . import calls
from .case_context import case_context


MIN_COHORT = 3
DIMENSIONS = ("channels", "topics", "obstacles", "approaches", "pricing")
_NAME = "operator_memory"
_INVALID = (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError, OverflowError, RecursionError)


def _path():
    path = gates.ROOT.parent / (_NAME + ".json")
    if (path.is_symlink() or path.parent.is_symlink() or gates.ROOT.is_symlink()
            or (path.exists() and not path.is_file())):
        raise ValueError("Operator memory requires a regular file in the local private directory.")
    return path


def _eligible(folder):
    row = gates._read(folder, "opportunity")
    prospect = row["prospect"]
    if (row["namespace"] != "operator" or row.get("synthetic") or row.get("simulation")
            or not authority.feedback_allowed(prospect) or prospect.get("identity_verified") is not True
            or any(prospect.get(key) for key in ("identity_ambiguous", "name_ambiguous",
                                                  "merged_rows", "shared_publisher"))):
        raise ValueError("No current permission for this case.")
    return row


def _observations():
    for candidate in sorted(gates.ROOT.glob("org-*")):
        try:
            folder = gates.location(candidate.name)
            if not (folder / "outcome.json").is_file():
                continue
            row = _eligible(folder)
            # Current replay rechecks duplicate identities (including unprojected
            # cases), opt-outs, reviewer decisions, grant dates and actual bytes.
            state, packet, outcome = gates._check(folder)
            if (state["status"] != "reviewed" or outcome["reason"] in publishers.UNKNOWN
                    or (outcome["signed_day"] is not None and packet["evidence_level"] != "hashed")
                    or gates.digest(row) != gates.digest(gates._read(folder, "opportunity"))):
                continue
            context = calls.extract(row["coach"], simulated=False) if row["coach"] is not None else None
            price = row["terms"]["pricing_model"]
            yield dict(offer=row["offer"], identities=suppression.keys(row["prospect"]),
                       channels=row["channel"], topics=context.focus if context else None,
                       obstacles=context.obstacle if context else None, reviewed=1,
                       approaches=row.get("approach") if row.get("approach") in authority.APPROACHES else None,
                       pricing=price if price in gates.PRICING_MODELS and outcome["qualified_quote_day"] is not None else None,
                       quoted=int(outcome["qualified_quote_day"] is not None),
                       signed=int(outcome["signed_day"] is not None),
                       accepted=int(outcome["reason"] == "accepted"))
        except _INVALID:
            continue


def _counts(rows, minimum=1):
    result = {dimension: {} for dimension in DIMENSIONS}
    for row in rows:
        for dimension, groups in result.items():
            if row[dimension] is not None:
                counts = groups.setdefault(row[dimension], dict(reviewed=0, quoted=0, signed=0, accepted=0))
                for metric in counts:
                    counts[metric] += row[metric]
    return {key: {k: v for k, v in groups.items() if v["reviewed"] >= minimum}
            for key, groups in result.items()}


def _snapshot(rows):
    by_offer = {}
    for row in rows:
        by_offer.setdefault(row["offer"], []).append(row)
    return dict(namespace="operator", version=1, offers={k: _counts(items) for k, items in by_offer.items()})


def rebuild():
    """Explicit local write. review.write uses a private temporary file and atomic replacement."""
    with clock.at():
        path = _path()
        snapshot = _snapshot(_observations())
        review.write(path, snapshot)
        return snapshot["offers"]


def recall(group):
    """Only fresh same-offer cohorts may inform another case. Never update on read."""
    with clock.at():
        try:
            saved = gates._read(_path().parent, _NAME)
            folder = gates.location(group)
            target = _eligible(folder)
            if not case_context(group).get("permission"):
                return _counts(())
            rows = list(_observations())
            # Compare canonical JSON, not loose equality (True and 1 differ here).
            if (gates.digest(saved) != gates.digest(_snapshot(rows))
                    or gates.digest(target) != gates.digest(gates._read(folder, "opportunity"))):
                return _counts(())
            identities = suppression.keys(target["prospect"])
            peers = [r for r in rows if r["offer"] == target["offer"] and r["identities"].isdisjoint(identities)]
            # No stored aggregate may include this studio or an alias.
            cohort = saved["offers"].get(target["offer"])
            if not cohort or gates.digest(cohort) != gates.digest(_counts(peers)):
                return _counts(())
            return {key: {label: stats for label, stats in group.items() if stats["reviewed"] >= MIN_COHORT}
                    for key, group in cohort.items()}
        except _INVALID:
            return _counts(())

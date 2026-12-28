"""Local review plans only. No contact, retry, clearance, assignment or reward."""
import argparse
from datetime import date
import json
import re
from pathlib import Path

from . import cases, checkpoints as gates, clock, eligibility, offers, review, reuse_field, suppression
from .licensing.commercial_calls import QUESTIONS, STUDIO


def lookup_allowed(*, held, contacted, route, candidate, refused):
    """Missing or ambiguous answers fail closed. A lookup never grants permission."""
    return held is False and contacted is False and route is False and candidate is False and refused is False


def scope_topic(original, first, second):
    """Use a correction only when two separately recorded observations agree."""
    if original not in STUDIO or any(x is not None and x not in STUDIO for x in (first, second)):
        raise ValueError("Use a registered studio constraint or a missing observation.")
    return first if first is not None and first == second else original


def _require(valid):
    if not valid:
        raise ValueError("Hold for review. Check the current stage, identity, evidence and permissions.")


def _id(value, prefix):
    return isinstance(value, str) and re.fullmatch(prefix + r"-[1-9][0-9]{0,8}", value)


def _plan(status, **fields):
    return dict(namespace="operator", status=status, approved_for_contact=False, **cases.SAFE, **fields)


def _form(kind, snapshot, **fields):
    return dict(namespace="operator", stage=kind, reviewed_on=clock.today().isoformat(),
                snapshot=snapshot, reviewed=False, reviewer=None, fit_confirmed=False, **fields)


def _reviewed(form, template):
    _require(isinstance(form, dict) and set(form)==set(template) and
             all(form[k]==template[k] for k in ("stage","namespace","snapshot","reviewed_on")) and
             form["reviewed"] is True and form["fit_confirmed"] is True and gates._reviewer(form["reviewer"]))


def _unworked(row):
    """Check both the editable record and the projection, including an old route or alias."""
    keys = suppression.keys(row)
    _require(keys and not gates.ROOT.is_symlink() and not gates.ROOT.parent.is_symlink())
    for case in gates.ROOT.glob("org-*"):
        folder = gates.location(case.name)
        found = False
        for name in ("prospect", "opportunity"):
            path = folder/(name+".json")
            if path.exists() or path.is_symlink():
                saved = gates._read(folder, name)
                if name=="opportunity":
                    saved = saved["prospect"]
                _require(isinstance(saved, dict) and suppression.keys(saved))
                found = True
                if keys & suppression.keys(saved):
                    return False
        _require(found)
    return True


def lookup(queue, index, form=None):
    """Review a missing route using a single current, human-screened queue row."""
    with clock.at():
        _require(type(index) is int and isinstance(queue, list) and 1<=index<=len(queue))
        row = queue[index-1]
        _require(isinstance(row, dict) and row.get("namespace")=="operator" and
                 all(isinstance(row.get(k), str) and row[k].strip() for k in ("studio","legal_entity","game"))
                 and _id(row.get("title_ref"), "title") and row.get("identity_verified") is True
                 and row.get("sources_permitted") is True and row.get("reviewed_on")==clock.today().isoformat()
                 and row.get("do_not_contact") is False and row.get("suppressed") is False)
        suppression.reconcile()
        veto = (eligibility.suppressed(row) or row.get("bucket")=="excluded" or
                offers.exclusion(row, row.get("offer", offers.STUDIO_SCOPE)) or
                any(row.get(k) for k in ("synthetic","simulation","hold","held","merged_rows","shared_publisher",
                    "identity_ambiguous","name_ambiguous","contacted","contacted_on","manual_contact_ref","replied_on",
                    "published_business_route","source_contact","contact","invitation_ref","permission_ref","route_proof",
                    "route","candidate","refused","declined","permission_failed","prior_attempt","introduction",
                    "mandate_ref","freelancer_ref","terms","outcome","events")))
        # A queue can contain another representation of this prospect. Require reconciliation first.
        if veto or not _unworked(row) or any(
                other!=index and suppression.keys(row) & suppression.keys(item)
                for other,item in enumerate(queue,1)):
            return _plan("hold")
        template = _form("route", gates.digest(["route-v1",row]), title_ref=row["title_ref"],
                         first_source=None, held=None, contacted=None, route=None, candidate=None, refused=None,
                         alternate=None)
        if form is None:
            return _plan("review_required", template=template)
        _reviewed(form, template)
        _require(form["title_ref"]==row["title_ref"] and _id(form["first_source"], "source"))
        if not lookup_allowed(**{k:form[k] for k in ("held","contacted","route","candidate","refused")}):
            return _plan("hold")
        alternate = form["alternate"]
        if alternate is None:
            return _plan("inspect_local_index", check="Check only a separately originated, already filed mandate or seller opt-in.")
        _require(isinstance(alternate, dict) and set(alternate)=={
            "kind","title_ref","source_ref","reviewer","reviewed","allowed","withdrawn","permission_ref","valid_through"})
        _require(alternate["kind"] in ("mandate","seller_opt_in") and alternate["title_ref"]==row["title_ref"]
                 and _id(alternate["source_ref"], "source") and alternate["source_ref"]!=form["first_source"]
                 and gates._reviewer(alternate["reviewer"]) and alternate["reviewer"]!=form["reviewer"]
                 and alternate["reviewed"] is True and alternate["allowed"] is True and alternate["withdrawn"] is False
                 and _id(alternate["permission_ref"], "permission")
                 and isinstance(alternate["valid_through"], str)
                 and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", alternate["valid_through"])
                 and date.fromisoformat(alternate["valid_through"])>=clock.today())
        return _plan("manual_route_review", kind=alternate["kind"],
                     check="Verify the mandate, holder and permission in the original record before separate intake.")


def readback(group, revision, form=None):
    """Review an open, verified case immediately before its one scope task."""
    folder = gates.location(group)
    with clock.at(), review.lock(folder):
        context = reuse_field._context(folder)
        enrollment, entries = reuse_field._ledger(folder, context)
        snapshot, _ = reuse_field._snapshot(folder, context, "scope", revision)
        record = context[1]
        _require(enrollment.get("protocol")==reuse_field.VERIFIED and not entries and "scope" not in context[3]
                 and record.get("studio_register") and record["authority"]["title_ref"]==record["route"]["title_ref"])
        # The case replay above checks the original scope register and current title, fit and authority.
        template = _form("scope", gates.digest(["scope-v1",snapshot,enrollment]), original=None, first=None, second=None)
        if form is None:
            return _plan("review_required", template=template, topics=sorted(STUDIO))
        _reviewed(form, template)
        observations = [form[k] for k in ("original","first","second")]
        _require(observations[0] is not None)
        for item in observations:
            if item is not None:
                _require(isinstance(item, dict) and set(item)=={"source_ref","topic","reviewer","reviewed"}
                         and _id(item["source_ref"], "source") and item["topic"] in STUDIO
                         and item["reviewed"] is True and gates._reviewer(item["reviewer"]))
        original = observations[0]["topic"]
        independent = (all(observations) and len({o["source_ref"] for o in observations})==3
                       and observations[1]["reviewer"]!=observations[2]["reviewer"])
        pair = (observations[1]["topic"], observations[2]["topic"]) if independent else (None,None)
        selected = scope_topic(original, *pair)
        return _plan("manual_scope_review", topic=selected, corrected=selected!=original,
                     independent_pair=independent, question=QUESTIONS[selected].text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    route = commands.add_parser("lookup")
    route.add_argument("queue", type=Path)
    route.add_argument("--row", type=int, required=True)
    scope = commands.add_parser("scope")
    scope.add_argument("group")
    scope.add_argument("revision")
    for cmd in (route, scope):
        cmd.add_argument("--review", type=Path, help="Completed local review, omit for a blank template.")
    args = parser.parse_args()
    try:
        form = cases.read(args.review) if args.review is not None else None
        if args.review is not None:
            _require(isinstance(form, dict))
        result = (lookup(cases.read(args.queue), args.row, form) if args.command=="lookup"
                  else readback(args.group, args.revision, form))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError):
        parser.error("Hold. Recheck the local record, current review and permissions.")
    print(json.dumps(result, indent=2))


if __name__=="__main__":
    main()

"""Local prospective buyer study. Assignment and observations never authorize case actions."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import timedelta
import json
import re

from . import access_learning, authority, buyer_clusters, buyer_tasks, cases, checkpoints as gates, clock, funnel, review, suppression


NEEDS = (*buyer_tasks.NEEDS, "other", "unknown")
STOPS = ("cap", "rights", "recipient", "security", "technical", "other")
STEPS = tuple(buyer_tasks.TASKS)
DESIGNS = {"paired": ("control", buyer_tasks.FULL), "factorial": buyer_tasks.ARMS}
KINDS = ("assign", "concern", *STEPS, "decline", "stop")
VERSION = "buyer-field-v1"


def _require(test, message):
    if not test:
        raise ValueError(message)


def _file(kind):
    return "buyer_" + kind


def _arm(group, design):
    # A repeatable split, independent of outcome, stage labels or observed concern.
    options = DESIGNS[design]
    return options[int(gates.digest([VERSION, group]), 16) % len(options)]


def _replay(folder, new=None, allocation=None):
    """Under a case lock, recheck every receipt against current case data and approval history."""
    item = gates._observation(folder)
    row = access_learning.event(item)
    _require(row and row["approach"] == "narrow" and not item["problem"] and not item["suppressed"]
             and "outreach" in item["approved"], "Check tracked narrow case, permission, suppression and approvals.")
    opportunity = gates._read(folder, "opportunity")
    _require(not opportunity.get("simulation") and not opportunity.get("synthetic"), "Operator cases only.")
    history = item["history"]
    outreach = gates._latest(history, "outreach")
    terms = opportunity["terms"]
    outcome = opportunity["outcome"]
    register = opportunity.get("studio_register")
    events = register["records"][0]["events"] if register else {}
    saved = {}
    stamps = {}
    for kind in KINDS:
        path = folder / (_file(kind) + ".json")
        if kind=="assign" and allocation is not None:
            _require(not path.exists() and not path.is_symlink() and not (new and new["kind"]=="assign"),
                     "A batch assignment cannot be replaced by an individual assignment.")
            receipt=allocation
        elif new and kind == new["kind"]:
            _require(not path.exists() and not path.is_symlink(), "A field receipt is already recorded.")
            receipt = new
        elif path.exists() or path.is_symlink():
            receipt = gates._read(folder, _file(kind))
        else:
            continue
        _require(set(receipt) == {"namespace","kind","value","at","reviewer","reference","bound","digest"}
                 and receipt["namespace"] == "operator" and receipt["kind"] == kind
                 and gates._reviewer(receipt["reviewer"])
                 and re.fullmatch(r"buyer-[1-9][0-9]{0,8}", receipt["reference"] or "")
                 and receipt["reference"] not in {r["reference"] for r in saved.values()},
                 "Use a distinct buyer-N evidence reference and a reviewer-N for each recorded event.")
        stamp = gates._timestamp(receipt["at"], "field receipt")
        _require(gates._timestamp(outreach["at"], "outreach") <= stamps.get("assign", stamp) <= stamp <= clock.now(),
                 "Check field receipt dates against the original outreach approval.")
        stamps[kind] = stamp
        if kind == "assign":
            design=receipt["value"]
            clustered=bool(re.fullmatch(buyer_clusters.BATCH,design))
            _require((clustered and (receipt is allocation or receipt is new)) or design in DESIGNS,
                     "Choose a registered assignment.")
            arm = _arm(design,"paired") if clustered else _arm(folder.name,design)
            binding = [VERSION, folder.name, outreach, arm, buyer_tasks.instructions(arm)]
            if receipt is new:
                _require(not any(v is not None for v in terms.values()) and not events
                         and all(e["stage"] == "outreach" for e in history),
                         "Assign after outreach approval and before any contact, scope or terms.")
            if terms["contacted_on"]:
                _require(stamp.date().isoformat() <= terms["contacted_on"], "Contact predates enrollment.")
        else:
            _require("assign" in saved, "Enroll the case first.")
            binding = [saved["assign"]["digest"]]
            if kind in STEPS:
                _require(kind in arm.split("_") and receipt["value"] == "used",
                         "Log only a completed step assigned to this case.")
                from . import reuse_field
                preparation=reuse_field.use_binding(folder,(item,opportunity,arm,saved),kind,receipt is new)
                if preparation:
                    binding.append(preparation)
            elif kind == "stop":
                _require(receipt["value"] in STOPS and "decline" not in saved,
                         "A documented mandatory hold is distinct from a voluntary decline.")
            else:
                _require(receipt["value"] in NEEDS, "Use a stated buyer reason or unknown.")
            if kind in ("concern", "scope", "quote"):
                quote = terms["qualified_quote_on"]
                _require(not quote or stamp.date().isoformat() <= quote, "A pre-quote record cannot follow a quote.")
                if kind in ("scope","quote"):
                    proof=opportunity["authority"]
                    _require(proof and proof["status"] == "verified" and proof["reviewer"] != outreach["reviewer"]
                             and terms["replied_on"] and terms["replied_on"] <= stamp.date().isoformat()
                             and 0 <= (stamp.date()-gates._day(proof["reviewed_on"],"authority")).days <= 90,
                             "Require a reply and current documented holder before this task.")
                    binding.append(proof)
                    if kind == "scope" and "scope_confirmed" in events:
                        _require(stamp.date().isoformat() <= events["scope_confirmed"]["on"],
                                 "The acceptance example must precede scope confirmation.")
                    if kind == "quote" and register:
                        _require("scope_confirmed" in events and events["scope_confirmed"]["on"] <= stamp.date().isoformat(),
                                 "Confirm scope before logging the worksheet.")
                if receipt is new:
                    _require(not quote and not any(terms[k] is not None for k in cases.PRICES)
                             and "seller_quote" not in events and not any(e["stage"] != "outreach" for e in history),
                             "Record this before the first quote or terms decision.")
                    if kind == "scope":
                        _require("scope_confirmed" not in events, "Define the test before scope confirmation.")
            else:
                latest = gates._latest(history, "terms")
                _require("terms" in item["approved"] and (kind=="stop" or row["verified"] and terms["qualified_quote_on"])
                         and gates._timestamp(latest["at"], "terms") <= stamp,
                         "Requires a reviewed quote and verified holder.")
                binding.append(latest)
                if kind == "buyer":
                    _require("concern" in saved and saved["concern"]["value"] in buyer_tasks.NEEDS
                             and stamps["concern"] <= stamp, "A buyer packet requires an assigned stated topic.")
                    binding.append(saved["concern"]["digest"])
                    _require(not outcome["observed_on"] or stamp.date().isoformat() <= outcome["observed_on"],
                             "The buyer packet must precede a decision.")
                else:
                    final = gates._latest(history, "final")
                    voluntary=("declined" not in events and not outcome["signed_on"]
                               and outcome["reason"] in ("price", "scope", "declined"))
                    _require(row["delivery"] == 0 and (kind=="stop" or voluntary)
                             and gates._timestamp(final["at"], "final") <= stamp
                             and receipt["reviewer"] not in (latest["reviewer"], final["reviewer"]),
                             "Independently confirm a final blocker or explicit unsigned buyer refusal.")
                    binding.append(final)
        if receipt is new:
            if kind not in ("decline","stop"):
                proof = opportunity.get("authority")
                _require(not any(v is not None for v in outcome.values()) and not opportunity["schedule"]
                         and "declined" not in events and (not proof or proof["status"] == "verified")
                         and not any(e["stage"] == "final" for e in history),
                         "Stop at a refusal, rights hold, signature or outcome. Do not backfill.")
            receipt["bound"] = gates.digest(binding)
            receipt["digest"] = gates.digest({k:v for k,v in receipt.items() if k != "digest"})
        _require(receipt["bound"] == gates.digest(binding) and
                 receipt["digest"] == gates.digest({k:v for k,v in receipt.items() if k != "digest"}),
                 "Field receipt changed or no longer matches current reviews.")
        saved[kind] = receipt
    _require("assign" in saved, "No enrollment.")
    return item, row, arm, saved, stamps


def record(group, kind, value, reviewer, reference):
    """Single-use local evidence receipts. No external path, arbitrary timestamp or outcome input."""
    _require(kind in KINDS and (kind!="assign" or value in DESIGNS), "Unknown field event.")
    folder = gates.location(group)
    with clock.at(), review.lock(folder):
        suppression.reconcile()
        receipt = dict(namespace="operator",kind=kind,value=value,at=clock.now().isoformat(),
                       reviewer=reviewer,reference=reference,bound=None,digest=None)
        _, _, arm, _, _ = _replay(folder, receipt, buyer_clusters.index()[1].get(group))
        review.write(folder/(_file(kind)+".json"), receipt)
    tasks = buyer_tasks.instructions(arm, value) if kind in ("assign","concern") else []
    return dict(recorded=kind, arm=arm, operator_checks=tasks, **cases.SAFE)


def register_batch(batch,groups,held,reviewer,reference):
    """Assign a whole screened cohort before any case has a known response."""
    _require(re.fullmatch(buyer_clusters.BATCH,batch) and type(held) is int and 0<=held<30
             and len(groups)==len(set(groups))==30-held,
             "Use a batch-N ID and 30 distinct eligible groups plus holds in total.")
    folders=[gates.location(g) for g in sorted(groups)]
    with clock.at(),review.lock(gates.ROOT),ExitStack() as locks:
        plans,members=buyer_clusters.index()
        _require(batch not in plans and set(groups).isdisjoint(members), "Duplicate batch or group.")
        for folder in folders:
            locks.enter_context(review.lock(folder))
        suppression.reconcile()
        seen=set()
        scopes=set()
        receipts={}
        now=clock.now().isoformat()
        for folder in folders:
            receipt=dict(namespace="operator",kind="assign",value=batch,at=now,reviewer=reviewer,
                         reference=reference,bound=None,digest=None)
            item,row,arm,_,_=_replay(folder,receipt)
            scopes.add(row["scope"])
            keys=suppression.keys({k:item["prospect"].get(k) for k in ("studio","legal_entity","studio_aliases")})
            _require(keys and not seen.intersection(keys) and len(scopes)==1,
                     "Check distinct contracting groups and a single reviewed buyer brief.")
            seen.update(keys)
            receipts[folder.name]=receipt
        plan=dict(namespace="operator",batch=batch,at=now,held=held,assignments=receipts,scope=scopes.pop())
        plan["digest"]=gates.digest(plan)
        buyer_clusters.validate(plan)
        review.write(gates.ROOT/("buyer-"+batch+".json"),plan)
    return dict(assigned=len(receipts),held=held,arm=arm,operator_checks=buyer_tasks.instructions(arm),**cases.SAFE)


def _measure(folder,allocation=None):
    item, row, arm, saved, stamps = _replay(folder,allocation=allocation)
    start = stamps["assign"].date()
    end = start + timedelta(days=365)
    terms = item["terms"] or {}
    outcome = item["outcome"] or {}
    def seen(day):
        return bool(day and day <= end.isoformat())
    verified = authority.observation(item)
    quote = verified["status"] == "verified" and seen(terms.get("qualified_quote_on"))
    closed = row["delivery"] is not None and seen(outcome.get("observed_on"))
    signed = quote and "final" in item["approved"] and seen(outcome.get("signed_on"))
    accepted = signed and row["delivery"] == 1 and seen(outcome.get("accepted_on"))
    counts = Counter(assigned=1, contacted=int(seen(terms.get("contacted_on"))), quoted=int(quote),
                     signed=int(signed), accepted=int(accepted), declined_or_blocked=int(closed and not accepted),
                     unresolved=int(not closed and not accepted), immature=int(clock.today()<end and not closed),
                     authority_stop=int(verified["status"]=="unverified" and seen(verified["reviewed_on"])),
                     holder_declined=int(verified["status"]=="declined" and seen(verified["reviewed_on"])))
    for kind in STEPS:
        if kind in stamps and stamps[kind].date() <= end:
            counts["used_"+kind] += 1
    if "concern" in saved and stamps["concern"].date() <= end:
        counts["stated_"+saved["concern"]["value"]] += 1
    if closed and "decline" in saved and stamps["decline"].date()<=end:
        counts["buyer_declined_"+saved["decline"]["value"]] += 1
    if closed and "stop" in saved and stamps["stop"].date()<=end:
        counts["mandatory_stop_"+saved["stop"]["value"]] += 1
    work = [m for on,_,m in funnel._work(folder,item["history"]) if on <= end.isoformat()]
    counts["logged_minutes"] = sum(m for m in work if m is not None)
    counts["missing_minutes"] = int(not work or None in work)
    # Keep preparation study enrollment distinct even when the original
    # randomization assigned the same three tasks. Time already lives in work.
    study=""
    register=folder/"preparation.json"
    _require(register.exists() or not (any(folder.glob("prep-*.json")) or any(folder.glob("work-*.json"))),
             "Reconcile preparation evidence missing its study register.")
    if register.exists() or register.is_symlink():
        from . import reuse_field
        from .reuse_tasks import KEYS
        enrollment,entries=reuse_field._ledger(folder,(item,None,arm,saved))
        study=enrollment["study"]
        if enrollment.get("protocol")==reuse_field.VERIFIED:
            study=reuse_field.VERIFIED+"/"+study
            counts["verified_protocol"]+=1
        counts["preparation_enrolled"]=1
        for entry in entries:
            if not seen(entry["work"]["on"]):
                continue
            counts["preparation_minutes"]+=entry["work"]["minutes"]
            if entry["kind"]=="check":
                counts["coverage_checks"]+=1
                if "audit" in entry:
                    audit=entry["audit"]
                    counts["shared_blockers_skipped"]+=audit["skipped"]
                    counts["rejected_candidates"]+=int(audit["rejected"])
                    if audit["decision"]!="confirm":
                        counts["primary_required"]+=1
                        counts["combined_primary"]+=int(audit["decision"]=="prepared")
                        continue
                    counts["confirmed_matches"]+=1
                    counts["confirmation_minutes"]+=entry["work"]["minutes"]
                if entry["next_step"] is None:
                    counts["prior_work_reused"]+=1
                elif KEYS[entry["stage"]][0] in entry["covered"]:
                    counts["prior_work_reused"]+=1
                    counts["gap_tasks_proposed"]+=1
            elif KEYS[entry["stage"]][0] not in entry["covered"]:
                counts["gap_tasks_completed"]+=1
    key = (row["scope"], row["offer"], row["channel"], row["method"],
           "batch" if allocation else saved["assign"]["value"], arm, study)
    return key, counts


def report():
    """Assignment-based snapshots. Never infer buyer intent from a lost or silent case."""
    groups = defaultdict(Counter)
    withheld = 0
    observations={}
    studies={}
    with clock.at():
        suppression.reconcile()
        plans,members=buyer_clusters.index()
        for folder in sorted(gates.ROOT.glob("org-*")):
            try:
                path = gates.location(folder.name)
                if path.name not in members and not any((path/(_file(k)+".json")).exists() or (path/(_file(k)+".json")).is_symlink() for k in KINDS):
                    continue
                with review.lock(path):
                    key, counts = _measure(path,members.get(path.name))
                groups[key].update(counts)
                observations[path.name]=counts
                studies[path.name]=key[-1]
            except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError):
                withheld += 1
        summary=buyer_clusters.summarize(plans,observations,_arm,studies)
    rows = []
    for (scope,offer,channel,method,design,arm,study), counts in sorted(groups.items()):
        wins = counts["accepted"]
        rows.append(dict(scope=scope,offer=offer,channel=channel,method=method,design=design,arm=arm,
                         reuse_study=study or None,
                         accepted_per_assigned=wins/counts["assigned"],
                         accepted_per_100_contacts=100*wins/counts["contacted"] if counts["contacted"] else None,
                         counts=dict(counts),logged_hours_per_acceptance=counts["logged_minutes"]/(60*wins)
                         if wins and not counts["missing_minutes"] else None))
    return dict(namespace="operator",as_of=clock.today().isoformat(),days_from_assignment=365,
                cohorts=rows,batches=summary,withheld=withheld,
                incomplete=bool(withheld or any(not r["complete"] for r in summary)),**cases.SAFE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("report")
    batch=commands.add_parser("batch")
    batch.add_argument("batch")
    batch.add_argument("groups",nargs="+")
    batch.add_argument("--held",required=True,type=int)
    batch.add_argument("--reviewer",required=True)
    batch.add_argument("--ref",required=True)
    options={"assign":tuple(DESIGNS),"concern":NEEDS,"used":STEPS,"decline":NEEDS,"stop":STOPS}
    for action,values in options.items():
        cmd = commands.add_parser(action)
        cmd.add_argument("group")
        cmd.add_argument("value", choices=values)
        cmd.add_argument("--reviewer",required=True)
        cmd.add_argument("--ref",required=True)
    args=parser.parse_args()
    try:
        if args.command == "report":
            result = report()
        elif args.command == "batch":
            result=register_batch(args.batch,args.groups,args.held,args.reviewer,args.ref)
        else:
            kind,value = (args.value,"used") if args.command=="used" else (args.command,args.value)
            result = record(args.group,kind,value,args.reviewer,args.ref)
    except (ValueError,KeyError,TypeError,AttributeError,IndexError,OSError) as error:
        parser.error(str(error) if type(error) is ValueError else "Review the local case before continuing.")
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()

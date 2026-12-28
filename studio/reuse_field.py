"""Reuse current, reviewed preparation within one case. No actions or approvals."""
import argparse
from collections import Counter
from datetime import timedelta
import json
import os
import re

from . import buyer_clusters, buyer_field, buyer_tasks, cases, checkpoints as gates, clock, review
from . import reuse_tasks as tasks, suppression

REGISTER="preparation"
VERSION="preparation-v1"
WORK={"scope":"coverage","quote":"quote","buyer":"other"}
RECEIPT=r"prep-[1-9][0-9]{0,8}"
VERIFIED="verified-v1"
SOURCE=r"work-[1-9][0-9]{0,8}"
ISSUE=r"issue-[1-9][0-9]{0,8}"
ITEMS={"scope":("passing_test","near_miss"),
       "quote":("retrieval_and_license","triggers_and_limit"),
       "buyer":("concern_comparison","decision_owner")}


def require(test,message):
    if not test:
        raise ValueError(message)


def _context(folder):
    """Recheck the current operator workflow, including cluster assignment and consent."""
    suppression.reconcile()
    allocation=buyer_clusters.index()[1].get(folder.name)
    item,_,arm,saved,stamps=buyer_field._replay(folder,allocation=allocation)
    record=gates._read(folder,"opportunity")
    require(clock.today()<=stamps["assign"].date()+timedelta(days=365),
            "The assigned observation period ended.")
    return item,record,arm,saved


def enroll(group,reviewer,reference,*,verify_coverage=False):
    """Bind reuse to a separate prospective cohort, never to an old or partial treatment."""
    folder=gates.location(group)
    with clock.at(),review.lock(folder):
        item,r,arm,saved=_context(folder)
        path=folder/(REGISTER+".json")
        require(not path.exists() and not path.is_symlink() and arm==buyer_tasks.FULL
                and set(saved)=={"assign"} and not any(v is not None for v in r["terms"].values())
                and not any(v is not None for v in r["outcome"].values()) and not r["schedule"]
                and not (r["studio_register"] and r["studio_register"]["records"][0]["events"])
                and all(e["stage"]=="outreach" for e in item["history"]),
                "Enroll a fresh full assignment before any contact, observation or other task.")
        require(gates._reviewer(reviewer) and re.fullmatch(r"study-[1-9][0-9]{0,8}",reference or ""),
                "Use an approved study-N reference and reviewer-N.")
        enrollment=dict(assigned=saved["assign"]["digest"],reviewer=reviewer,study=reference,
                        at=clock.now().isoformat())
        if verify_coverage:
            enrollment["protocol"]=VERIFIED
        _write(folder,enrollment,[])
    return dict(namespace="operator",status="enrolled",**cases.SAFE)


def _write(folder,enrollment,entries):
    review.write(folder/(REGISTER+".json"),dict(group=folder.name,namespace="operator",
                 enrollment=enrollment,entries=entries,digest=gates.digest([VERSION,folder.name,enrollment,entries])))


def _prior_issues(entries,revision):
    # Reserve proposed items too. An unfinished question is a handoff to
    # its owner, never a second attempt under a different stage name.
    return {e["receipt"]:list(dict.fromkeys(k for k in (a["primary"],a["assigned"]) if k))
            for e in entries if (a:=e.get("audit")) and a["revision"]==revision}


def _worksheet(template):
    stage=template["stage"]
    return dict(**{k:template[k] for k in ("namespace","group","stage","revision","snapshot",
                                        "protocol","reviewed_on","source_ref")},
                reviewer=None,reviewed=False,primary=None,
                evidence=dict.fromkeys(ITEMS[stage]),questions=dict.fromkeys(tasks.KEYS[stage][1:]))


def _candidate(folder,template):
    name=template["source_ref"]
    require(re.fullmatch(SOURCE,name or ""),"Use a case-local work-N source.")
    source=gates._read(folder,name)
    expected=_worksheet(template)
    editable={"reviewer","reviewed","primary","evidence","questions"}
    require(set(source)==set(expected) and all(source[k]==expected[k] for k in expected.keys()-editable)
            and source["reviewed"] is True and gates._reviewer(source["reviewer"])
            and re.fullmatch(ISSUE,source["primary"] or "")
            and type(source["evidence"]) is dict and source["evidence"].keys()==expected["evidence"].keys()
            and all(re.fullmatch(r"evidence-[1-9][0-9]{0,8}",v or "") for v in source["evidence"].values())
            and type(source["questions"]) is dict and source["questions"].keys()==expected["questions"].keys()
            and all(v is None or re.fullmatch(ISSUE,v) for v in source["questions"].values()),
            "Source incomplete or stale. Recheck evidence or prepare the primary task without this source.")
    return source


def _decision(folder,doc,entries,need):
    stage=doc["stage"]
    primary,*extras=tasks.options(stage,need)
    status=doc["decision"]
    issue=doc["primary"]
    require(status in ("confirm","prepare","prepared") and re.fullmatch(ISSUE,issue or "")
            and (doc["fingerprint"] is None or re.fullmatch(r"[a-f0-9]{64}",doc["fingerprint"]))
            and doc["protocol"]==VERIFIED and doc["kind"]=="check" and not doc["covered"] and not doc["gaps"],
            "Choose confirm, prepare or prepared and a stable issue-N. The checklist supplies coverage.")
    candidates=(None,None)
    confirmed=status=="confirm"
    if confirmed:
        source=_candidate(folder,doc)
        require(source["reviewer"]!=doc["reviewer"] and issue==source["primary"]
                and doc["fingerprint"]==gates.digest(source),
                "Require independent confirmation of the exact current source. Otherwise prepare the primary.")
        candidates=tuple(source["questions"][k] for k in extras)
    elif status=="prepared":
        require(doc["fingerprint"] is None,
                "An existing checklist cannot serve as proof of newly prepared work.")
    prior=_prior_issues(entries,doc["revision"])
    reserved={issue}.union(*prior.values())
    selected=tasks.select_verified(stage,confirmed,candidates,reserved,need)
    audit=dict(revision=doc["revision"],primary=issue,decision=status,
               assigned=candidates[extras.index(selected)] if selected in extras else None,
               skipped=sum(ref in reserved for ref in candidates),
               rejected=not confirmed and doc["fingerprint"] is not None)
    if status=="prepared":
        # One combined receipt for the lookup and primary preparation. No
        # additional credit for reuse and no optional work without a match.
        selected=None
    return selected,([primary] if status!="prepare" else []),audit


def _snapshot(folder,context,stage,revision):
    item,record,arm,saved=context
    require(stage in tasks.STAGES and stage in arm.split("_"),"Task outside the prospective assignment.")
    require(re.fullmatch(r"revision-[1-9][0-9]{0,8}",revision or ""),
            "Supply a reviewed revision-N for the exact proposed build.")
    history=item["history"]
    terms=record["terms"]
    register=record.get("studio_register")
    events=register["records"][0]["events"] if register else {}
    require(not ({"decline","stop"} & saved.keys()) and not ({"declined","opted_out"} & events.keys())
            and not record["schedule"] and not any(v is not None for v in record["outcome"].values())
            and not gates._latest(history,"final"),"Stop on a refusal, hold, signature or outcome.")
    proof=record.get("authority")
    require(proof and proof["status"]=="verified" and proof["reviewer"]!=gates._latest(history,"outreach")["reviewer"]
            and 0<=(clock.today()-gates._day(proof["reviewed_on"],"authority")).days<=90
            and terms["replied_on"] and terms["replied_on"]<=clock.today().isoformat(),
            "Require a reply and fresh verified authority for this title.")
    need=None
    if stage=="buyer":
        need=saved.get("concern",{}).get("value")
        require(need in buyer_tasks.NEEDS and "terms" in item["approved"] and terms["qualified_quote_on"],
                "Require a stated concern and current reviewed quote.")
    else:
        require(not terms["qualified_quote_on"] and not any(terms[k] is not None for k in cases.PRICES)
                and "seller_quote" not in events and not gates._latest(history,"terms"),
                "Do not prepare or backfill scope or quote work after a quote or terms decision.")
        if stage=="scope":
            require("scope_confirmed" not in events and "quote" not in saved,"Scope is already closed.")
        elif register:
            require("scope_confirmed" in events and events["scope_confirmed"]["on"]<=clock.today().isoformat(),
                    "Confirm scope before preparing the quote.")
    # The full current opportunity includes exact title, assignment, buyer brief,
    # revision-independent authority, terms, route and any linked scope record.
    snapshot=gates.digest([VERSION,folder.name,record,history,saved["assign"],
                           saved.get("concern"),stage,revision,tasks.describe(stage,need)])
    return snapshot,need


def _ledger(folder,context):
    """Validate the single local index and every referenced review and activity."""
    data=gates._read(folder,REGISTER)
    enrollment=data["enrollment"]
    stamp=gates._timestamp(enrollment["at"],"enrollment")
    require(set(enrollment) in ({"assigned","reviewer","study","at"},{"assigned","reviewer","study","at","protocol"})
            and enrollment.get("protocol",VERIFIED)==VERIFIED and
            set(data)=={"group","namespace","enrollment","entries","digest"} and data["group"]==folder.name
            and data["namespace"]=="operator" and isinstance(data["entries"],list)
            and context[2]==buyer_tasks.FULL and enrollment["assigned"]==context[3]["assign"]["digest"]
            and gates._reviewer(enrollment["reviewer"]) and re.fullmatch(r"study-[1-9][0-9]{0,8}",enrollment["study"])
            and gates._timestamp(context[3]["assign"]["at"],"assignment")<=stamp<=clock.now()
            and gates.digest([VERSION,folder.name,enrollment,data["entries"]])==data["digest"],
            "The preparation register changed. Reconcile it before proceeding.")
    entries=data["entries"]
    logged=cases.read(folder/"activity.json") if entries else []
    used=set()
    for index,entry in enumerate(entries):
        name,line=entry["receipt"],entry["line"]
        require(re.fullmatch(RECEIPT,name) and type(line) is int and
                1<=line<=len(logged) and line not in used and name not in used,
                "Review the preparation receipt and activity index.")
        source=gates._read(folder,name)
        when=gates._timestamp(entry["at"],"preparation")
        require(gates.digest(source)==entry["evidence"] and source["group"]==folder.name and
                source["namespace"]=="operator" and source["snapshot"]==entry["snapshot"] and
                source["source_ref"]==entry["source"] and entry["source"] not in used and
                gates.digest(entry["work"])==gates.digest(logged[line-1]) and stamp<=when<=clock.now(),
                "A source or time entry changed. Withhold reuse until reconciled.")
        verified=enrollment.get("protocol")==VERIFIED and entry["kind"]=="check"
        require(verified==("audit" in entry)==(source.get("protocol")==VERIFIED),
                "Do not mix confirmed and legacy preparation records.")
        if verified:
            need=context[3].get("concern",{}).get("value")
            step,covered,audit=_decision(folder,source,entries[:index],need)
            require(audit==entry["audit"] and step==entry["next_step"] and covered==entry["covered"],
                    "Reconcile the original issue and the independent evidence review.")
        stamp=when
        used.update((line,name,entry["source"]))
    return enrollment,entries


def _result(folder,context,stage,revision,entries,enrollment):
    snapshot,need=_snapshot(folder,context,stage,revision)
    already=stage in context[3]
    require(not any(tasks.STAGES.index(e["stage"])>tasks.STAGES.index(stage) for e in entries),
            "Do not reopen an earlier preparation stage.")
    previous=[v for v in entries if v["stage"]==stage]
    if previous and previous[-1]["snapshot"]!=snapshot:
        previous=[]
    actions=tasks.describe(stage,need)
    base=dict(namespace="operator",stage=stage,revision=revision,**cases.SAFE)
    if already:
        return dict(base,status="already_recorded",next_step=None)
    if previous and previous[-1]["next_step"] is None:
        last=previous[-1]
        completed=last["kind"]=="complete" or last.get("audit",{}).get("decision")=="prepared"
        return dict(base,status="completed" if completed else "reuse",
                    next_step=None,receipt=last["receipt"],covered=last["covered"])
    step=previous[-1]["next_step"] if previous else None
    # The human evidence record ties the exact fields to external reviewed material.
    # A reference by itself is never enough to declare a task covered.
    template=dict(namespace="operator",group=folder.name,stage=stage,revision=revision,snapshot=snapshot,
                  kind="complete" if step else "check",reviewed=False,reviewer=None,source_ref=None,
                  reviewed_on=clock.today().isoformat(),fit_confirmed=False,covered=[step] if step else [],gaps=[])
    if stage=="quote":
        template["scope_confirmed"]=False
    if enrollment.get("protocol")==VERIFIED:
        base["prior_issues"]=_prior_issues(entries,revision)
        if not step:
            template.update(protocol=VERIFIED,primary=None,decision=None,fingerprint=None)
            base["evidence_items"]=ITEMS[stage]
        else:
            base["assigned_issue"]=previous[-1]["audit"]["assigned"] or previous[-1]["audit"]["primary"]
    return dict(base,status="prepare" if step else "review_coverage",next_step=step,
                action=actions.get(step),checks=actions,activity_task=WORK[stage],template=template)


def use_binding(folder,context,stage,current):
    """Bind use to the specific study and work, without requiring later stages to stay open."""
    path=folder/(REGISTER+".json")
    if not path.exists() and not path.is_symlink():
        require(not any(folder.glob("prep-*.json")) and not any(folder.glob("work-*.json")),
                "Restore the related preparation register before recording use.")
        return
    data=gates._read(folder,REGISTER)
    enrollment,entries=data["enrollment"],data["entries"]
    if "protocol" not in enrollment:
        require(not any("audit" in e for e in entries),"Reconcile missing study protocol.")
        return
    require(enrollment["protocol"]==VERIFIED,"Unknown preparation protocol.")
    if current:
        enrollment,entries=_ledger(folder,context)
        check=next((e for e in reversed(entries) if e["stage"]==stage and e["kind"]=="check"),None)
        start=gates._timestamp(context[3]["assign"]["at"],"assignment").date()
        require(check and clock.today()<=start+timedelta(days=365)
                and _result(folder,context,stage,check["audit"]["revision"],entries,enrollment)["status"]
                in ("completed","reuse"),"Finish current verified preparation before recording use.")
    return gates.digest([VERIFIED,enrollment,[e for e in entries if e["stage"]==stage]])


def _append(folder,context,current,enrollment,entries,name,line):
    require(current.get("template"),"The assigned preparation is already accounted for.")
    require(re.fullmatch(RECEIPT,name or "") and type(line) is int and line>=1,
            "Supply a case-local prep-N and its one-based time entry.")
    doc=gates._read(folder,name)
    template=current["template"]
    editable={"reviewed","reviewer","source_ref","covered","gaps","scope_confirmed","fit_confirmed"}
    if "protocol" in template:
        editable.update(("primary","decision","fingerprint"))
    require(set(doc)==set(template) and all(doc[k]==v for k,v in template.items() if k not in editable)
            and doc["reviewed"] is True and doc["fit_confirmed"] is True and gates._reviewer(doc["reviewer"])
            and re.fullmatch(SOURCE,doc["source_ref"] or "")
            and doc.get("scope_confirmed",True) is True,
            "Check the assignment, revision, current evidence, review date and confirmed scope.")
    require(not any(v["receipt"]==name or v["line"]==line or v["source"]==doc["source_ref"] for v in entries),
            "This receipt, evidence reference or activity has already been counted.")
    if enrollment.get("protocol")==VERIFIED and (doc["kind"]=="complete" or doc["decision"]=="prepared"):
        artifact=folder/(doc["source_ref"]+".json")
        require(not artifact.exists() and not artifact.is_symlink(),
                "Record a distinct work reference for newly completed preparation.")
    covered,gaps=doc["covered"],doc["gaps"]
    require(type(covered) is list and type(gaps) is list and all(type(s) is str for s in covered+gaps)
            and len(set(covered+gaps))==len(covered+gaps) and set(covered+gaps)<=current["checks"].keys(),
            "List only distinct, reviewed work or open gaps for this stage.")
    extra={}
    if doc["kind"]=="complete":
        require(covered==[current["next_step"]] and not gaps,"Record the one assigned action only.")
        step=None
    else:
        need=context[3].get("concern",{}).get("value") if doc["stage"]=="buyer" else None
        if enrollment.get("protocol")==VERIFIED:
            step,covered,extra["audit"]=_decision(folder,doc,entries,need)
        else:
            step=tasks.choose(doc["stage"],covered,gaps,need)
    activity=cases.read(folder/"activity.json")
    require(type(activity) is list and line<=len(activity),"Log actual time before recording preparation.")
    work=activity[line-1]
    require(set(work)=={"task","on","minutes"} and work["task"]==current["activity_task"]
            and work["on"]==doc["reviewed_on"] and type(work["minutes"]) is int and 1<=work["minutes"]<=1440,
            "Use the actual time entry from today for this stage.")
    entries.append(dict(receipt=name,line=line,work=work,source=doc["source_ref"],kind=doc["kind"],
                        stage=doc["stage"],snapshot=doc["snapshot"],at=clock.now().isoformat(),
                        evidence=gates.digest(doc),covered=covered,next_step=step,**extra))
    _write(folder,enrollment,entries)


def run(group,stage=None,revision=None,*,receipt=None,line=None,template=None,worksheet=None,source=None):
    folder=gates.location(group)
    with clock.at(),review.lock(folder):
        context=_context(folder)
        enrollment,entries=_ledger(folder,context)
        if stage is None:
            require(all(v is None for v in (receipt,line,template,worksheet,source)),
                    "Choose a stage before recording review.")
            minutes=Counter()
            for entry in entries:
                minutes[entry["stage"]]+=entry["work"]["minutes"]
            return dict(namespace="operator",entries=len(entries),minutes_by_stage=dict(minutes),
                        logged_minutes=sum(minutes.values()),**cases.SAFE)
        current=_result(folder,context,stage,revision,entries,enrollment)
        if worksheet is not None or source is not None:
            work_ref=worksheet if worksheet is not None else source
            require((worksheet is None or source is None and template is None) and receipt is None and line is None
                    and re.fullmatch(SOURCE,work_ref) and not any(v["source"]==work_ref for v in entries)
                    and current.get("template",{}).get("protocol")==VERIFIED,
                    "Choose one work-N source or worksheet for a verified coverage check.")
            draft=current["template"]
            draft["source_ref"]=worksheet or source
            if source:
                owner=_candidate(folder,draft)
                draft.update(primary=owner["primary"],fingerprint=gates.digest(owner))
                current["candidate"]=owner
            else:
                current["template"]=_worksheet(draft)
        if template is not None or worksheet is not None:
            name=worksheet or template
            require(receipt is None and line is None and current.get("template")
                    and (worksheet or re.fullmatch(RECEIPT,name)),"Use a fresh prep-N for an outstanding review.")
            # An unreviewed form carries no evidence. Never replace an existing
            # receipt, even if a concurrent editor created it after planning.
            try:
                fd=os.open(folder/(name+".json"),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            except FileExistsError:
                raise ValueError("Choose a new file reference. The existing file was preserved.") from None
            with os.fdopen(fd,"w",encoding="utf-8") as stream:
                json.dump(current["template"],stream,indent=2)
            current["unreviewed_form"]=name+".json"
        if receipt is None and line is None:
            return current
        _append(folder,context,current,enrollment,entries,receipt,line)
        return _result(folder,context,stage,revision,entries,enrollment)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    start=sub.add_parser("enroll")
    start.add_argument("group")
    start.add_argument("--reviewer",required=True)
    start.add_argument("--ref",dest="reference",required=True)
    start.add_argument("--verify-coverage",action="store_true",help="Require independent source and issue checks.")
    for name in ("plan","record","report"):
        cmd=sub.add_parser(name)
        cmd.add_argument("group")
        if name!="report":
            cmd.add_argument("stage",choices=tasks.STAGES)
            cmd.add_argument("revision")
        if name=="plan":
            cmd.add_argument("--template",help="Prefill a new unreviewed prep-N inside this case.")
            cmd.add_argument("--worksheet",help="Prefill a work-N checklist for the source owner.")
            cmd.add_argument("--source",help="Bind the coverage form to a checked work-N.")
        if name=="record":
            cmd.add_argument("receipt")
            cmd.add_argument("--line",required=True,type=int)
    args=vars(parser.parse_args())
    execute=enroll if args.pop("action")=="enroll" else run
    try:
        print(json.dumps(execute(**args),indent=2))
    except (ValueError,KeyError,IndexError,TypeError,AttributeError,OSError) as exc:
        parser.error(str(exc) if type(exc) is ValueError else "Check the local case, evidence and work log.")


if __name__=="__main__":
    main()

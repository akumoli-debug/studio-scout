"""Commands for local operator review. No connectors or external effects."""
import json
from pathlib import Path

from . import access_learning, authority, cases, channels, checkpoints, funnel, offers, review


def options(cmd):
    root=cmd.add_parser("case",help="Prepare and inspect one local opportunity")
    sub=root.add_subparsers(dest="operation",required=True)
    new=sub.add_parser("new")
    new.add_argument("group")
    new.add_argument("--from-queue",type=Path,required=True)
    new.add_argument("--row",type=int,required=True,help="One-based queue position")
    new.add_argument("--channel",choices=channels.CHANNELS,default="direct")
    new.add_argument("--method",choices=authority.METHODS,help="Track an independent authority review before quote")
    new.add_argument("--approach",choices=authority.APPROACHES,help="Preassign a commercial comparison with --method")
    new.add_argument("--signal",choices=channels.SIGNALS,default="now")
    new.add_argument("--origin",choices=channels.ORIGINS)
    new.add_argument("--profile",choices=offers.IDS)
    attach=sub.add_parser("attach")
    attach.add_argument("group")
    for parser in (new,attach):
        for item in cases.SUPPORT:
            parser.add_argument("--"+item.replace("_","-"),type=Path)
    status=sub.add_parser("status")
    status.add_argument("group",nargs="?")
    status.add_argument("--all",action="store_true")
    discuss=sub.add_parser("discuss",help="Read a fresh, internal agent conversation for one case")
    discuss.add_argument("group")
    engine=discuss.add_mutually_exclusive_group()
    engine.add_argument("--ai",action="store_true",help="Add a free-form discussion with the on-device language model")
    engine.add_argument("--hybrid",action="store_true",help="Challenge the rule-selected offer with local AI and reviewed history")
    sub.add_parser("remember",help="Rebuild private aggregate memory from feedback-permitted final reviews")
    for name in ("sync","opt-out","log","authority-form"):
        child=sub.add_parser(name)
        child.add_argument("group")
        if name=="log":
            child.add_argument("--task",choices=cases.TASKS,required=True)
            child.add_argument("--minutes",type=int,required=True)
    verify=cmd.add_parser("verify-package",help="Hash a local directory without running any delivered files")
    verify.add_argument("group")
    verify.add_argument("--path",required=True,type=Path)
    verify.add_argument("--reviewer",required=True)
    verify.add_argument("--minutes",type=int)
    cmd.add_parser("funnel",help="Aggregate dated cases and preview feedback without activation")
    plan=cmd.add_parser("channels",help="Prepare internal agent checks for every acquisition route")
    plan.add_argument("--input",type=Path,required=True)
    plan.add_argument("--profile",choices=offers.IDS,default=offers.STUDIO_SCOPE)
    plan.add_argument("--coach-report",type=Path)
    plan.add_argument("--brief",type=Path,help="Recompute matching operator evidence for this buyer request")
    plan.add_argument("--out",type=Path)
    plan.add_argument("--discuss",choices=channels.CHANNELS,help="Include peer review of one route per lead")


def execute(a):
    if a.action=="channels":
        rows=cases.candidates(cases.read(a.input))
        result=channels.plan(rows,a.profile,cases.read(a.coach_report) if a.coach_report else None)
        if a.brief:
            flow=funnel.report()
            result["current_checks"]=access_learning.instructions(flow["access_learning"],a.profile,cases.read(a.brief))
            result["problems"]=flow["problems"]
            for entry in result["rows"]:
                for name,plan in entry["channels"].items():
                    if name in result["current_checks"]:
                        plan["operator_feedback"]=result["current_checks"][name]
        if getattr(a,"discuss",None):
            from .agents.conversation import discuss_route
            for entry in result["rows"]:
                entry["conversation"]=discuss_route(entry,a.discuss)
        if a.out:
            if a.out.exists() or a.out.is_symlink():
                raise ValueError("Choose a fresh file for the internal planning report.")
            review.write(a.out,result)
            return dict(studios=len(rows),eligible=result["eligible"],channels=len(channels.CHANNELS),
                        problems=result.get("problems",[]),**cases.SAFE)
        return result
    if a.action=="funnel":
        return funnel.report()
    if a.action=="lessons":
        result=checkpoints.lessons()
        flow=funnel.report()
        result.update(learning_preview=flow["learning_preview"],feedback_events=flow["feedback_events"],
                      access_learning=flow["access_learning"])
        result["problems"].extend(x for x in flow["problems"] if x not in result["problems"])
        return result
    if a.action=="checkpoint":
        if a.decision!="revoke":
            cases.sync(a.group)
        return checkpoints.checkpoint(a.group,stage=a.stage,decision=a.decision,reviewer=a.reviewer,
                                      confirm=a.confirm,minutes=a.minutes)
    if a.action=="verify-package":
        cases.sync(a.group)
        if a.minutes is not None:
            cases.minutes(a.group,"verification",a.minutes)
        return checkpoints.verify_package(a.group,a.path,a.reviewer)
    if a.operation=="remember":
        from .agents import operator_memory
        return dict(namespace="operator",counts=operator_memory.rebuild(),**cases.SAFE)
    if a.operation=="discuss":
        if getattr(a,"ai",False) or getattr(a,"hybrid",False):
            from .agents import peer_ai
            return peer_ai.discuss(a.group,challenge_offer=getattr(a,"hybrid",False))
        from .agents.conversation import discuss_case
        return discuss_case(a.group)
    if a.operation=="status":
        if bool(a.group)==a.all:
            raise ValueError("Choose either an org-N or --all.")
        if a.all:
            rows=cases.statuses()
            return dict(cases=rows,problems=[r["problem"] for r in rows if r.get("problem")],**cases.SAFE)
        return cases.status(a.group)
    if a.operation=="opt-out":
        return cases.opt_out(a.group)
    if a.operation=="authority-form":
        return cases.authority_form(a.group)
    if a.operation=="sync":
        cases.sync(a.group)
        return cases.status(a.group)
    if a.operation=="log":
        return cases.minutes(a.group,a.task,a.minutes)
    attachments={k:cases.read(getattr(a,k)) for k in cases.SUPPORT if getattr(a,k)}
    if a.operation=="new":
        return cases.new(a.group,cases.candidates(cases.read(a.from_queue)),a.row,channel=a.channel,
                         signal=a.signal,origin=a.origin,profile=a.profile,method=a.method,approach=a.approach,**attachments)
    if not attachments:
        raise ValueError("case attach requires at least one reviewed input.")
    return cases.attach(a.group,**attachments)


def run(args):
    result=execute(args)
    print(json.dumps(result,indent=2,allow_nan=False))
    if result.get("problem") or result.get("problems"):
        raise SystemExit(1)

"""Read-only, case-level operational measurement and isolated learning proposals."""
from collections import Counter, defaultdict
from datetime import date
from math import sqrt
from statistics import median

from . import access_learning
from . import cases, channels, checkpoints as gates, clock, deals, learning, offers, outreach, pipeline, publishers, review, suppression


def wilson(n,total):
    if not total:
        return None
    z=1.95996398454
    p=n/total
    center=p+z*z/(2*total)
    width=z*sqrt(p*(1-p)/total+z*z/(4*total*total))
    return [round(max(0,(center+sign*width)/(1+z*z/total)),6) for sign in (-1,1)]


def _work(folder, history):
    log=[(e["at"][:10],e["stage"],e.get("minutes")) for e in history]
    file=folder/"activity.json"
    if file.exists():
        for e in cases.read(file):
            if (set(e)!={"task","on","minutes"} or e["task"] not in cases.TASKS or
                    type(e["minutes"]) is not int or not 0<e["minutes"]<=1440):
                raise ValueError("activity.json minutes require a dated task.")
            gates._day(e["on"],"activity.json on")
            log.append((e["on"],e["task"],e["minutes"]))
    return log


def _item(folder):
    if not (folder/"case.json").exists() and cases._path(folder).exists():
        pending=cases.read(cases._path(folder))
        cases._validate(pending,folder.name)
        p=pending["prospect"]
        return dict(case=pending,prospect=p,history=[],terms=None,outcome=None,tier=p.get("evidence_tier"),
                    record=None,approved=[],suppressed=suppression.suppressed(p),problem=None,credited=False,
                    evidence_level="asserted")
    return gates.observation(folder.name)


def _relative(day,start):
    if not day:
        return None
    delta=(gates._day(day,"events.json date")-start).days
    if delta<0:
        raise ValueError("terms.json contacted_on must precede subsequent events.")
    return delta


def _row(item,folder):
    c,p = item["case"],item["prospect"]
    t,o = item["terms"] or {},item["outcome"] or {}
    record = item["record"] or {}
    start = gates._day(t["contacted_on"],"terms.json contacted_on") if t.get("contacted_on") else None
    def offset(src,stem):
        return _relative(src.get(stem+"_on"),start) if start else src.get(stem+"_day")
    dated = bool(start or "reply_day" in t)
    reported = o.get("reason")=="accepted"
    verified = bool(record.get("reason")=="accepted" and item["evidence_level"]=="hashed"
                    and not item["suppressed"] and not item["problem"])
    reply,quote = gates._elapsed(t) if dated else (None,None)
    signed=offset(o,"signed")
    accepted=offset(o,"accepted") if verified else None
    checked=_relative(item.get("verified_on"),start) if start else None
    scoped=None
    if start and cases._path(folder).exists() and not item["problem"] and not item["suppressed"]:
        register=cases.read(cases._path(folder)).get("studio_register")
        if register:
            event=register["records"][0]["events"].get("scope_confirmed")
            if event:
                scoped=_relative(event["on"],start)
    if any(x is not None and (type(x) is not int or x<0) for x in (reply,quote,signed,accepted)):
        raise ValueError("terms.json dates must follow contact.")
    if quote is not None and (reply is None or quote<reply):
        raise ValueError("terms.json qualified_quote_on needs an earlier reply.")
    if signed is not None and (quote is None or signed<quote):
        raise ValueError("outcome.json signed_on needs a prior quote.")
    if not dated and any((signed,accepted,reported)):
        raise ValueError("terms.json contacted_on is missing.")
    reason="opt_out" if item["suppressed"] else o.get("reason") or "open"
    if reason not in publishers.UNKNOWN|set(publishers.BLOCKERS)|{"accepted"}:
        raise ValueError("outcome.json reason requires a documented disposition.")
    offer=c.get("offer",offers.LEGACY)
    channel,signal=c.get("channel") or "direct",c.get("signal") or "now"
    if channel not in channels.CHANNELS or signal not in channels.SIGNALS or item["tier"] not in ("A","B","C"):
        raise ValueError("case.json channel, signal or tier is unknown.")
    work=_work(folder,item["history"])
    end=offset(o,"observed") if start else o.get("age_days")
    if reason=="opt_out" and end is None and start:
        end=(clock.today()-start).days
    origin=p.get("origin") or c.get("origin") or "unspecified"
    if origin not in (*channels.ORIGINS,"unspecified"):
        raise ValueError("prospect.json origin is unknown.")
    asserted_quote=None
    authority_on=None
    if c.get("method"):
        proof=item.get("authority")
        if (proof and proof["status"]=="verified" and reply is not None and "terms" in item["approved"]
                and not item["suppressed"] and not item["problem"]):
            # The access milestone requires both documentary evidence and a reply.
            authority_on=max(reply,(date.fromisoformat(proof["reviewed_on"])-start).days) if start else None
        else:
            asserted_quote=quote
            quote=signed=None
    return dict(group=folder.name,offer=offer,channel=channel,signal=signal,tier=item["tier"],origin=origin,
                method=c.get("method","untracked"),approach=c.get("approach","untracked"),
                verified_access=authority_on,asserted_quote=asserted_quote,
                windows=offers.load(offer)["windows"],work=work,contacted=dated,start=start,
                reply=reply,scope_confirmed=scoped,quote=quote,signed=signed,package_checked=checked,
                accepted=accepted,reason=reason,
                observed=end,reported=reported,evidence=item["evidence_level"],
                approved=item["approved"],problem=item["problem"],terms=t)


def _snapshot(rows, horizon=None):
    n=len(rows)
    stages=("reply","verified_access","scope_confirmed","quote","signed","package_checked","accepted")
    counts=Counter()
    effort=Counter()
    unmeasured=0
    lags=defaultdict(list)
    bands=defaultdict(list)
    for r in rows:
        def seen(v):
            return v is not None and (horizon is None or v<=horizon)
        work=[(k,v) for day,k,v in r["work"] if horizon is None or not r["contacted"] or
              (r["start"] and (date.fromisoformat(day)-r["start"]).days<=horizon)]
        if not work or any(v is None for _,v in work):
            unmeasured+=1
        for k,v in work:
            if v is not None:
                effort[k]+=v
        counts["contacted"]+=r["contacted"]
        counts["asserted_quotes"]+=int(seen(r["asserted_quote"]))
        counts["asserted_acceptances"]+=int(r["reported"] and r["accepted"] is None and seen(r["observed"]))
        for stage in stages:
            if seen(r[stage]):
                counts[stage]+=1
                lags[stage].append(r[stage])
        if seen(r["quote"]) and "terms" in r["approved"]:
            t=r["terms"]
            if t.get("amount_minor") is not None:
                bands[(t["currency"],t["pricing_model"],t["term_days"],t["exclusivity"])].append(t["amount_minor"])
        if seen(r["accepted"]):
            continue
        if seen(r["observed"]) or horizon is None:
            if r["reason"]=="opt_out":
                counts["opted_out"]+=1
                continue
            if r["reason"] in publishers.BLOCKERS:
                counts["declined" if r["reason"]=="declined" else "blocked"]+=1
                continue
        counts["open"]+=1
    contacted,wins=counts["contacted"],counts["accepted"]
    return dict(assigned=n,counts={k:counts[k] for k in ("contacted",*stages,
                        "asserted_quotes","asserted_acceptances","declined","opted_out","blocked","open")},
                per100_contacted=100*wins/contacted if contacted else None,
                per100_assigned=100*wins/n if n else None,
                interval95={k:wilson(counts[k],n if k=="contacted" else contacted)
                            for k in ("contacted",*stages)},
                median_days_from_contact={k:median(lags[k]) if lags[k] else None for k in stages},
                logged_minutes_by_task=dict(effort),logged_minutes=sum(effort.values()),missing_time_cases=unmeasured,
                logged_hours_per_accepted=sum(effort.values())/(60*wins) if wins and not unmeasured else None,
                quote_bands=[dict(currency=c,pricing_model=m,term_days=d,exclusivity=e,n=len(a),minimum_minor=min(a),
                                  median_minor=median(a),maximum_minor=max(a)) for (c,m,d,e),a in sorted(bands.items())])


def _events(item):
    """Rebuild observations on demand. Revoked or changed receipts yield no cached labels."""
    if not item["credited"] or item["suppressed"] or item["problem"] or item["evidence_level"]!="hashed":
        return []
    c,p=item["case"],item["prospect"]
    if not item["record"] or item["record"]["reason"] in publishers.UNKNOWN:
        return []
    y=int(item["record"]["reason"]=="accepted")
    labels=[("lead",deals._signals(p,bool(p.get("shared_publisher"))))]
    # The legacy paired/draft models can use only the exact baseline evidence and style actually shown.
    if item["tier"]=="A" and not c.get("agent") and not p.get("coach_digest"):
        reviewed=gates._latest(item["history"],"outreach")["at"][:10]
        with clock.at(reviewed), outreach.reviewed_case(p):
            draft=pipeline.research(p,learning.policy(),mode=c["mode"],profile=c.get("offer"))
            labels.extend((e["agent"],e["x"]) for e in draft.get("feedback",[]))
    return [dict(event_id="case-"+c["group"]+"-"+name,agent=name,x=x,y=y,group=c["group"])
            for name,x in labels]


def report():
    suppression.reconcile()
    items,problems,seen,duplicates=[],[],{},set()
    errors=(ValueError,KeyError,TypeError,AttributeError,OSError,IndexError)
    for folder in sorted(gates.ROOT.glob("org-*")):
        try:
            gates.location(folder.name)
            item=_item(folder)
            for identity in suppression.keys(item["prospect"]):
                other=seen.setdefault(identity,folder.name)
                if other!=folder.name:
                    duplicates.update((other,folder.name))
            row=_row(item,folder)
            if item["problem"]:
                problems.append(dict(group=folder.name,problem=item["problem"]))
            items.append((item,row))
        except errors as exc:
            problems.append(dict(group=folder.name,problem=str(exc)))
    rows,events,access_items=[],[],[]
    for item,row in items:
        if row["group"] in duplicates:
            problems.append(dict(group=row["group"],problem="prospect.json duplicate identity. Reconcile before counting."))
            continue
        rows.append(row)
        access_items.append(item)
        try:
            events.extend(_events(item))
        except errors as exc:
            problems.append(dict(group=row["group"],problem="feedback features require review. "+str(exc)))
    slices={}
    for key in ("channel","origin","signal","tier","offer","method","approach"):
        slices[key]={value:_snapshot([r for r in rows if r[key]==value]) for value in sorted({r[key] for r in rows})}
    windows=sorted({d for r in rows for d in r["windows"]} or {60,180,365})
    return dict(namespace="operator",as_of=clock.today().isoformat(),summary=_snapshot(rows),by=slices,
                windows={str(d):_snapshot([r for r in rows if d in r["windows"]],d) for d in windows},
                evidence_levels=dict(Counter(r["evidence"] for r in rows)),problems=problems,
                feedback_events=events,learning_preview=review.preview(events),
                access_learning=access_learning.analyze(access_items,incomplete=bool(problems)),**cases.SAFE)

"""One editable opportunity. All other stage inputs are deterministic projections."""
from copy import deepcopy
from datetime import date
from pathlib import Path
import json
import re

from . import authority, channels, checkpoints as gates, clock, deals, eligibility, offers, review, suppression
from .licensing import freelancers, scope

SAFE = dict(human_review_only=True, sending_enabled=False, purchase_enabled=False,
            automatic_activation=False, clearance_granted=False)
CONTACT = ("studio","game","domain","legal_entity","recipient_ref","source_contact","contact",
           "reviewed_on","identity_verified","published_business_route","contact_reviewed",
           "sources_permitted","suppressed","do_not_contact")
PRICES = ("quote_ref","commercial_ref","entity_ref","amount_minor","currency","pricing_model","exclusivity")
TERMS = ("contacted_on","manual_contact_ref","replied_on","qualified_quote_on",*PRICES)
RESULT = ("observed_on","signed_on","accepted_on","reason","outcome_ref","legal_ref","technical_ref")
BUYER = ("request_ref","recipient","buyer_role","duration_days")
TASKS = ("sourcing","screen","check","introduction","approach","discussion","coverage",
         "quote","signature","delivery","verification","other")
SUPPORT = ("brief","studio_register","referrals","coach","schedule","authority")
INVITED = channels.PARTNERS | {"inbound","workshop","archive"}


def read(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{path.name} requires a local regular file.")
    def unique(items):
        record = dict(items)
        if len(record)!=len(items):
            raise ValueError("Duplicate key")
        return record
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"),object_pairs_hook=unique)
        gates.digest(value)
        return value
    except (OSError,ValueError) as exc:
        raise ValueError(f"{path.name} fields must be standard JSON with unique keys.") from exc


def discovery(args, queries):
    """Save only public candidates. A reviewed mapping is needed to make a queue."""
    data = dict(namespace="discovery",origin=args.channel,as_of=clock.today().isoformat(),
                queries=queries,candidates=[],**SAFE)
    for query in queries:
        for hit in query["hits"]:
            data["candidates"].append(dict(reviewed=False,studio=None,game=None,domain=None,
                                           sources=[dict(url=hit["url"],label=hit["title"])]))
    path = gates.ROOT.parent/"discovery"/(clock.now().strftime("%Y%m%dT%H%M%S%f")+"-"+args.channel+".json")
    if path.exists() or path.parent.is_symlink() or path.parent.parent.is_symlink():
        raise ValueError("discovery path requires a fresh file under private/discovery.")
    review.write(path,data)
    return path


def candidates(data):
    if isinstance(data,list):
        return data
    if isinstance(data,dict) and data.get("namespace")=="discovery" and data.get("origin") in channels.ORIGINS:
        result=[]
        for i,row in enumerate(data["candidates"],1):
            if row.get("reviewed") is not True:
                continue
            if not row.get("game") or not row.get("studio") or not deals._links(row):
                raise ValueError(f"discovery candidates[{i}] requires studio, game and cited sources.")
            result.append(dict(row,origin=data["origin"],namespace="public_research"))
        if not result:
            raise ValueError("discovery candidates need a human-reviewed studio, title and sources first.")
        return result
    if isinstance(data,dict) and data.get("namespace")=="offline_study":
        return [dict(row,game=row["title"],sources=[dict(url=url,label="Public study evidence")
                                                    for url in row["urls"]]) for row in data["rows"]]
    raise ValueError("input requires a queue, reviewed discovery file or public study.")


def _reference(group):
    if not isinstance(group,str) or not re.fullmatch(r"org-[1-9][0-9]{0,8}",group):
        raise ValueError("case group must be org-N.")
    return group


def _path(folder):
    return folder/"opportunity.json"


def _stop(condition, field, advice):
    if condition:
        raise ValueError(f"opportunity.json {field} — {advice}")


def new(group, queue, index, *, channel="direct", signal="now", profile=None, origin=None,
        method=None, approach=None, **inputs):
    _reference(group)
    _stop(type(index) is not int or not 1<=index<=len(queue),"row","choose a one-based queue row.")
    row = deepcopy(queue[index-1])
    if not isinstance(row,dict) or row.get("namespace") not in (None,"operator","public_research") or any(
            row.get(x) for x in ("simulation","synthetic")):
        raise ValueError("queue row namespace must be operator or public research. Exclude simulated examples.")
    profile = profile or row.get("offer") or offers.STUDIO_SCOPE
    offers.load(profile)
    _stop(channel not in channels.CHANNELS or signal not in channels.SIGNALS,"channel/signal","use registered options.")
    _stop(bool(row.get("hold")) or row.get("bucket")=="excluded" or bool(offers.exclusion(row,profile)),
          "profile","excluded or held. Resolve eligibility before starting a case.")
    suppression.reconcile()
    _stop(eligibility.suppressed(row),"suppressed","stop all approaches.")
    _stop(row.get("merged_rows") or row.get("shared_publisher"),"studio","reconcile aliases and publisher first.")
    folder = gates.ROOT/group
    _stop(folder.exists() or folder.is_symlink() or gates.ROOT.is_symlink() or folder.parent.parent.is_symlink(),
          "group","use a fresh local case ID.")
    # Public sources are hints only. Never promote their consent or identity flags.
    allowed = {"studio","game","domain","source_contact","contact","sources","route","source_bucket",
               "studio_aliases","official_url","publisher","signal","kind","legal_entity"}
    if row.get("namespace")=="operator":
        allowed.update((*CONTACT,*eligibility.FLAGS,"consent","announcements","transcript","job_title",
                        "person","topic","ask","podcast_domain","evidence_tier","profile_fit_ref",
                        "identity_ambiguous","name_ambiguous","feedback_until"))
    prospect = {k:v for k,v in row.items() if k in allowed}
    for key in CONTACT:
        prospect.setdefault(key,None)
    if not prospect["domain"]:
        prospect["domain"] = deals._host(row.get("official_url")) or deals._host(row.get("source_contact")) or None
    prospect.setdefault("sources",[])
    prospect.setdefault("evidence_tier","C")
    if profile in offers.STUDIO_PROFILES:
        prospect.setdefault("profile_fit_ref",None)
    # Reuse supplied buyer metadata only if independently reviewed, never from research.
    brief = row.get("buyer_scope") if row.get("namespace")=="operator" else None
    route = {"permission_ref":None}
    if channel in INVITED and not prospect.get("published_business_route"):
        route.update(invitation_ref=None,title_ref=None)
    if channel in channels.PARTNERS-{"freelancer"}:
        route.update(mandate_ref=None,fee_conflict_ref=None,partner_opt_in=None)
    if channel=="wind_down":
        route.update(current_holder_ref=None)
    if signal!="now":
        route.update(signal_ref=None)
    if channel=="freelancer" or profile in offers.STUDIO_PROFILES:
        route.update(title_ref=None)
    record = dict(namespace="operator",group=group,channel=channel,signal=signal,
                  origin=origin or row.get("origin") or "direct",offer=profile,prospect=prospect,route=route,
                  brief=brief or dict(dict.fromkeys(BUYER),use="evaluation",access="recipient_only"),
                  terms=dict.fromkeys(TERMS),outcome=dict.fromkeys(RESULT),
                  studio_register=None,referrals=None,coach=None,schedule=None)
    if profile == offers.PILOT:
        record["terms"]["pilot_fixes"] = None
    _stop(approach is not None and method is None,"approach","select the verification method first.")
    if method is not None:
        record.update(method=method,approach="standard" if approach is None else approach,
                      assigned_on=clock.today().isoformat(),authority=None)
    _inputs(record,inputs)
    _validate(record,group)
    folder.mkdir(parents=True,exist_ok=False)
    if method is not None:
        review.write(folder/"assignment.json",authority.assignment(record))
    review.write(_path(folder),record)
    return status(group)


def _campaign(record):
    return offers.PILOT if record["offer"] == offers.PILOT else scope.CAMPAIGN


def _inputs(record, values):
    # An explicit veto in an operator register applies even if another attachment
    # is invalid. Do not infer a studio-wide opt-out from a helper's refusal.
    ledger = values.get("studio_register")
    if (isinstance(ledger,dict) and ledger.get("namespace")=="operator"
            and ledger.get("campaign") in offers.STUDIO_PROFILES and isinstance(ledger.get("records"),list)):
        for entry in ledger["records"]:
            if (isinstance(entry,dict) and entry.get("group")==record["group"] and entry.get("reviewed") is True
                    and (entry.get("suppressed") is True or
                         isinstance(entry.get("events"),dict) and "opted_out" in entry["events"])):
                suppression.register(record["prospect"])
                raise ValueError("studio_register suppressed this studio. Stop all approaches.")
    for name,value in values.items():
        _stop(name not in SUPPORT,name,"unknown input.")
        if value is None:
            continue
        _stop(not isinstance(value,dict),name,"supply one reviewed JSON object.")
        if name=="coach":
            # Keep only the reviewed topic counts. No raw transcript is stored here.
            value = channels.calls.aggregate(value)
        if name=="studio_register":
            scope.review(value,strict=True,campaign=_campaign(record))
            matches=[r for r in value["records"] if r["group"]==record["group"]]
            _stop(len(matches)!=1,name,"identify exactly one matching studio.")
            entry=matches[0]
            _stop(record["route"].get("title_ref") not in (None,entry["title_ref"]),name,"check the title reference.")
            record["route"]["title_ref"]=entry["title_ref"]
            if not record["prospect"].get("profile_fit_ref"):
                record["prospect"]["profile_fit_ref"]=entry["review_ref"]
            value=dict(value,records=matches)
        if name=="referrals":
            result=freelancers.review(value)
            denied=set(value["suppressed"])
            for row in value["records"]:
                if row["freelancer_opt_in"] is False or row["freelancer_ref"] in denied:
                    suppression.register(dict(freelancer_ref=row["freelancer_ref"]))
                if row["group"]!=record["group"]:
                    continue
                identities={row["group"],row["title_ref"],*row["aliases"]}
                if row["suppressed"] is True or identities & denied:
                    suppression.register(record["prospect"])
                    raise ValueError("referrals suppressed this studio. Stop all approaches.")
            matches=[card for card in result["cards"] if card["group"]==record["group"]]
            _stop(len(matches)!=1 or matches[0]["status"]!="introduction_review",name,"require one opted-in introduction.")
            title=matches[0]["title_ref"]
            _stop(record["route"].get("title_ref") not in (None,title),name,"check the title reference.")
            record["route"]["title_ref"]=title
            # Keep only the selected permission and digest after a full register check.
            match=next(row for row in value["records"] if row["group"]==record["group"])
            _stop(suppression.suppressed(dict(freelancer_ref=match["freelancer_ref"])),name,
                  "the introducer withdrew permission. Stop this introduction.")
            value=dict(checked_on=result["as_of"],record=match,register_digest=gates.digest(value))
        record[name]=deepcopy(value)


def attach(group, **inputs):
    folder=gates.location(group)
    with review.lock(folder):
        if (folder/"preview.json").exists():
            review.write(folder/"preview.json",dict(status="hold",**SAFE))
        original=read(_path(folder))
        authority.check_assignment(folder,original)
        record=deepcopy(original)
        try:
            _inputs(record,inputs)
            _validate(record,group)
        except (ValueError,TypeError,KeyError,IndexError,AttributeError):
            # A failed permission refresh must never silently restore an old opt-in.
            refresh=set(inputs) & {"referrals","studio_register","authority"}
            if "method" not in original:
                refresh.discard("authority")
            if refresh:
                original["recheck"]=sorted(set(original.get("recheck",[])) | refresh)
                review.write(_path(folder),original)
            raise
        if "recheck" in record:
            record["recheck"]=sorted(set(record["recheck"])-set(inputs))
        review.write(_path(folder),record)
    return status(group)


def authority_form(group):
    """Copy case identifiers once. Leave every independent decision and reference blank."""
    folder=gates.location(group)
    suppression.reconcile()
    with review.lock(folder):
        r=read(_path(folder))
        _validate(r,group)
        _stop(not r.get("method"),"method","start with a prospectively tracked case.")
        _authorize(folder,r)
        _stop(r.get("authority") and r["authority"]["status"]!="verified","authority","stop after a negative review.")
        _stop(not deals.buyer_scope_valid(r["brief"],"evaluation",profile=r["offer"]),
              "brief","supply the reviewed buyer scope.")
        form=dict.fromkeys(sorted(authority.FIELDS))
        form.update({k:r[k] for k in ("namespace","group","channel","offer","method")})
        form.update({k:r["prospect"][k] for k in ("studio","game","legal_entity","recipient_ref")})
        form.update(buyer_scope=r["brief"],permission_ref=r["route"]["permission_ref"],
                    title_ref=r["route"].get("title_ref"),reviewed=False,
                    rights=dict.fromkeys(offers.load(r["offer"])["required_kinds"]))
        path=folder/("authority-review-"+clock.now().strftime("%Y%m%dT%H%M%S%f")+".json")
        _stop(path.exists() or path.is_symlink(),"authority","use a fresh review file.")
        review.write(path,form)
    return dict(group=group,path=str(path),status="unreviewed",**SAFE)


def _validate(record, group):
    _stop(record.get("namespace")!="operator" or record.get("group")!=group,"group","check namespace and folder.")
    _stop(record.get("origin") not in channels.ORIGINS or record.get("channel") not in channels.CHANNELS or
          record.get("signal") not in channels.SIGNALS,"origin/channel/signal","choose registered values.")
    for field in ("prospect","brief","route","terms","outcome"):
        _stop(not isinstance(record.get(field),dict),field,"supply a JSON object.")
    pilot = record["offer"] == offers.PILOT
    _stop(pilot and not record.get("method"), "method", "assign the pilot authority method before review.")
    for field,keys in (("terms",(*TERMS,"pilot_fixes") if pilot else TERMS),("outcome",RESULT)):
        _stop(set(record[field])!=set(keys),field,"use exactly "+", ".join(keys)+".")
    offers.load(record["offer"])
    p = record["prospect"]
    _stop(p.get("namespace","operator")!="operator" or p.get("synthetic") or p.get("simulation"),
          "prospect.namespace","never enter simulations.")
    _stop(bool(offers.exclusion(p,record["offer"])),"offer","resolve the product exclusion.")
    authority.validate(record)


def _missing(r):
    p = r["prospect"]
    required = list(CONTACT)
    if "invitation_ref" in r["route"]:
        required=[k for k in required if k not in ("contact","source_contact","published_business_route")]
    if p.get("evidence_tier")=="A":
        required = [k for k in required if k not in ("contact","source_contact","published_business_route")]
        required += ["announcements","transcript","job_title","person","topic"]
        if r["offer"]==offers.LEGACY:
            required.append("ask")
    elif p.get("evidence_tier")=="B":
        required.append("announcements")
    if r["offer"] in offers.STUDIO_PROFILES:
        required += ["profile_fit_ref"]
    fields = ["prospect."+k for k in required if p.get(k) in (None,"",[])]
    fields.extend("brief."+k for k in BUYER if r["brief"].get(k) in (None,""))
    fields.extend("route."+k for k,v in r["route"].items() if v in (None,""))
    if r["channel"]=="freelancer" and not r.get("referrals"):
        fields.append("referrals")
    fields.extend("recheck."+name for name in r.get("recheck",[]))
    return fields


def _stage_missing(r):
    """Show incomplete events without asking for data from future stages."""
    t,o = r["terms"],r["outcome"]
    fields=[]
    if any(v is not None for v in (*t.values(),*o.values())):
        expected=["contacted_on","manual_contact_ref"]
        if t["qualified_quote_on"] or any(t[k] is not None for k in PRICES) or o["signed_on"]:
            expected.extend(("replied_on","qualified_quote_on",*PRICES))
            if r["offer"] == offers.PILOT:
                expected.append("pilot_fixes")
            if r.get("studio_register"):
                expected.remove("commercial_ref")
            if r["offer"] in offers.STUDIO_PROFILES and not r.get("studio_register"):
                fields.append("studio_register")
        fields.extend("terms."+k for k in expected if t[k] in (None,""))
    if any(v is not None for v in o.values()):
        expected=["reason","observed_on","outcome_ref"]
        if o["signed_on"] or o["reason"] in ("accepted","build"):
            expected.extend(("signed_on","legal_ref"))
            if not r.get("schedule"):
                fields.append("schedule")
        if o["reason"]=="accepted":
            expected.extend(("technical_ref","accepted_on"))
        fields.extend("outcome."+k for k in expected if o[k] in (None,""))
    return fields


def _first_review(folder):
    history = gates._history(folder)
    last = gates._latest(history,"outreach")
    return date.fromisoformat(last["at"][:10]) if last and last["decision"]=="approve" else clock.today()


def _authorize(folder, r):
    p, route, channel = r["prospect"], r["route"], r["channel"]
    _stop(eligibility.suppressed(p) or r["outcome"]["reason"]=="opt_out","suppressed","stop all approaches.")
    authority.check_assignment(folder,r)
    _stop(_missing(r),"required fields","complete "+", ".join(_missing(r)))
    refs = ["permission_ref"]
    if "invitation_ref" in route:
        _stop(channel not in INVITED or p.get("evidence_tier")!="C" or p.get("published_business_route") is True,
              "route.invitation_ref","use a studio-requested introduction, plain brief and no public route.")
        refs.append("invitation_ref")
    if channel in channels.PARTNERS-{"freelancer"}:
        refs.extend(("mandate_ref","fee_conflict_ref"))
        _stop(route.get("partner_opt_in") is not True,"route.partner_opt_in","verify both sides before introduction.")
    if channel=="wind_down":
        refs.append("current_holder_ref")
    if r["signal"]!="now":
        refs.append("signal_ref")
    for name in refs:
        _stop(not offers.reviewed_ref(route.get(name)),"route."+name,"supply reviewed evidence.")
    if channel=="freelancer" or r["offer"] in offers.STUDIO_PROFILES or "invitation_ref" in route:
        _stop(not re.fullmatch(r"title-[1-9][0-9]{0,8}",str(route.get("title_ref"))),"route.title_ref","supply title-N.")
    if channel=="freelancer":
        ref=r["referrals"]
        _stop(set(ref)!={"checked_on","record","register_digest"} or
              not re.fullmatch("[0-9a-f]{64}",ref["register_digest"]),"referrals","reimport the reviewed register.")
        _stop(suppression.suppressed(dict(freelancer_ref=ref["record"]["freelancer_ref"])),
              "referrals","the introducer withdrew permission. Stop this introduction.")
        with clock.at(_first_review(folder)):
            card = freelancers.review(dict(namespace="operator",campaign=freelancers.CAMPAIGN,
                                      as_of=ref["checked_on"],register_reviewed=True,prior=[],suppressed=[],
                                      records=[ref["record"]]))["cards"][0]
        _stop(card["status"]!="introduction_review" or card["group"]!=r["group"] or
              card["title_ref"]!=route["title_ref"],"referrals","recheck title, route gap, opt-ins and conflicts.")
    if r["studio_register"]:
        check = scope.review(r["studio_register"],strict=True,campaign=_campaign(r))
        _stop(len(check["studios"])!=1,"studio_register","match just one scope.")
        card = check["studios"][0]
        _stop(card["status"]!="ready_for_scope_review" or card["group"]!=r["group"] or
              card["title_ref"]!=route["title_ref"],
              "studio_register","resolve the fit and title binding.")
        events=r["studio_register"]["records"][0]["events"]
        _stop("declined" in events and r["outcome"]["reason"]!="declined",
              "studio_register","studio declined. Record its disposition and stop the approach.")
        for event,key in (("contacted","contacted_on"),("replied","replied_on"),("seller_quote","qualified_quote_on")):
            _stop(event in events and events[event]["on"]!=r["terms"][key],
                  "terms."+key,"reconcile the observed date with the studio register.")
    if r["terms"]["qualified_quote_on"] and r["offer"] in offers.STUDIO_PROFILES:
        _stop(not r["studio_register"] or "scope_confirmed" not in card["observed_stages"],
              "studio_register","attach the confirmed scope before a quote.")
        if r["offer"] == offers.PILOT:
            count = r["terms"]["pilot_fixes"]
            linked = card["coverage"]["counts"]["linked_build_code_qa"]
            _stop(type(count) is not int or not 0 < count <= (linked or 0), "terms.pilot_fixes",
                  "limit the paid sample to the confirmed count of linked fixes.")
    # A second case for an already worked company must never become a retry.
    identities=suppression.keys(p)
    for other in gates.ROOT.glob("org-*"):
        if other==folder or other.is_symlink() or not other.is_dir():
            continue
        for filename in ("prospect","opportunity"):
            if not (other/(filename+".json")).is_file():
                continue
            try:
                candidate = gates._read(other,filename)
            except (ValueError,OSError):
                # A broken unrelated file is reported separately. Never import its claims.
                continue
            if filename=="opportunity":
                candidate=candidate.get("prospect")
            if not isinstance(candidate,dict):
                continue
            if identities & suppression.keys(candidate):
                _stop(True,"group","existing case "+other.name+" matches this company or recipient. Reconcile it first.")


def _project(r):
    p = dict(r["prospect"],namespace="operator",id=r["group"],offer=r["offer"],buyer_scope=r["brief"],
             route_proof=r["route"],origin=r["origin"])
    if (p.get("published_business_route") is True and p.get("contact_reviewed") is True
            and deals._host(p.get("source_contact")) and p["source_contact"] not in deals._links(p)):
        p["sources"]=[*p.get("sources",[]),dict(url=p["source_contact"],label="Reviewed business route")]
    if r["referrals"]:
        p["referral_digest"]=gates.digest(r["referrals"])
    if "invitation_ref" in r["route"]:
        p["invited_case"]=r["group"]
        p["contact"]=p["source_contact"]=None
    if r["coach"]:
        p["coach_digest"]=gates.digest(r["coach"])
    if p.get("reviewed_on") and p.get("studio"):
        checked = gates._day(p["reviewed_on"],"opportunity.json prospect.reviewed_on")
        with clock.at(checked):
            p["agent_plan"]=channels.brief(p,r["channel"],r["coach"],r["offer"])
    case=dict(namespace="operator",group=r["group"],mode="business",offer=r["offer"],
              channel=r["channel"],signal=r["signal"],recipient_ref=p.get("recipient_ref"))
    if "method" in r:
        case.update(method=r["method"],approach=r["approach"],assigned_on=r["assigned_on"])
    files={"case":case,"prospect":p}
    if r["terms"]["contacted_on"]:
        t = dict(r["terms"],offer=r["offer"],applied_action=None,term_days=None,uses=None)
        if t["qualified_quote_on"]:
            t.update(term_days=r["brief"]["duration_days"],uses=[r["brief"]["use"]])
            if r.get("studio_register"):
                proof = r["studio_register"]["records"][0]
                confirmed = proof["events"].get("scope_confirmed")
                _stop(not confirmed or confirmed["on"]>t["qualified_quote_on"],
                      "studio_register","confirm scope before the qualified quote.")
                _stop(t["commercial_ref"] not in (None,confirmed["review_ref"]),"terms.commercial_ref","match the confirmed scope receipt.")
                t["commercial_ref"]=confirmed["review_ref"]
        files["terms"]=t
    if r["schedule"] is not None:
        m = deepcopy(r["schedule"])
        _stop(m.get("simulation") is not False,"schedule.simulation","import an independent operator grant schedule.")
        # Check identity and buyer scope on import. Never silently replace a conflicting seller assertion.
        for k,v in dict(studio=p["studio"],game=p["game"],legal_entity=p["legal_entity"],
                        buyer_scope=r["brief"],recipient=r["brief"]["recipient"]).items():
            _stop(m.get(k)!=v,"schedule."+k,"match the exact signed schedule to this case.")
        files["manifest"]=m
    if r["outcome"]["reason"]:
        final=dict(r["outcome"],revision=None)
        if final["signed_on"]:
            _stop("manifest" not in files or not m.get("files"),"schedule.files","attach the signed schedule.")
            final["revision"]=m["files"][0].get("revision")
        files["outcome"]=final
    return files


def _materialize(folder, record):
    _validate(record,folder.name)
    authority.check_assignment(folder,record)
    files=_project(record)
    for name in ("case","prospect","terms","outcome","manifest"):
        target=folder/(name+".json")
        _stop(target.is_symlink(),name,"remove the link and inspect the folder.")
        if name in files:
            if not target.exists() or gates.digest(gates._read(folder,name))!=gates.digest(files[name]):
                if (folder/"preview.json").exists():
                    review.write(folder/"preview.json",dict(status="hold",**SAFE))
                review.write(target,files[name])
        elif target.exists():
            _stop(True,name,"prior data is missing from the opportunity. Resolve the conflict before review.")
    return files


def sync(group):
    folder=gates.location(group)
    if not _path(folder).exists():
        return
    with review.lock(folder):
        try:
            suppression.reconcile()
            _materialize(folder,read(_path(folder)))
        except (ValueError,KeyError,TypeError,AttributeError,IndexError,OSError):
            review.write(folder/"preview.json",dict(status="hold",**SAFE))
            raise


def check_route(folder,case,row):
    """Called inside checkpoints. Never trust stale generated files or an obsolete route."""
    r=read(_path(folder))
    _validate(r,folder.name)
    _authorize(folder,r)
    expected=_project(r)
    for key in ("case","prospect","terms","outcome","manifest"):
        if key in expected:
            _stop(gates.digest(gates._read(folder,key))!=gates.digest(expected[key]),key,"run case sync and review changed inputs.")
        else:
            _stop((folder/(key+".json")).exists(),key,"resolve unexpected case data.")
    return r


def minutes(group,task,count):
    folder=gates.location(group)
    if task not in TASKS or type(count) is not int or not 0<count<=1440:
        raise ValueError("activity.json minutes require a known task and 1–1440 minutes.")
    with review.lock(folder):
        path=folder/"activity.json"
        entries=read(path) if path.exists() else []
        entries.append(dict(task=task,minutes=count,on=clock.today().isoformat()))
        review.write(path,entries)
    # Expose the exact activity position without changing the on-disk schema.
    return dict(entries[-1],line=len(entries))


def opt_out(group):
    folder=gates.location(group)
    with review.lock(folder):
        if _path(folder).exists():
            record=read(_path(folder))
            p = record["prospect"]
            suppression.register(p)
            p["opt_out"]=True
            review.write(_path(folder),record)
        else:
            suppression.register(gates._read(folder,"prospect"))
        review.write(folder/"preview.json",dict(status="hold",**SAFE))
    return dict(group=group,status="opted_out",**SAFE)


def status(group):
    folder=gates.location(group)
    result=dict(group=group,stage="intake",missing=[],**SAFE)
    try:
        suppression.capture(folder)
        if _path(folder).exists():
            r=read(_path(folder))
            _validate(r,group)
            result["channel"]=r["channel"]
            result["offer"]=r["offer"]
            if suppression.suppressed(r["prospect"]):
                return dict(result,stage="opted_out",next_action="Stop all approaches.")
            if "method" in r:
                result.update(method=r["method"],approach=r["approach"],assigned_on=r["assigned_on"],
                              authority=(r["authority"] or {}).get("status","pending"))
            missing=_missing(r)
            if missing:
                return dict(result,missing=["opportunity.json "+x for x in missing],
                            next_action="Complete the reviewed intake. No draft is available.")
            missing=_stage_missing(r)
            if missing:
                return dict(result,stage="terms" if any(k.startswith("terms.") or k=="studio_register" for k in missing)
                            else "final",missing=["opportunity.json "+x for x in missing],
                            next_action="Complete the observed event or leave unobserved fields null.")
            _authorize(folder,r)
            expected=_project(r)
            result["agents"]=expected["prospect"].get("agent_plan")
            if any(not (folder/(name+".json")).is_file() or gates.digest(gates._read(folder,name))!=gates.digest(value)
                   for name,value in expected.items()):
                return dict(result,stage="sync",next_action="Run case sync, then inspect the checkpoint.")
        with review.lock(folder):
            try:
                state=gates._check(folder)[0]
            except ValueError as exc:
                if str(exc).startswith("technical.json package check missing"):
                    return dict(result,stage="verification",missing=["technical.json"],
                                next_action="Use verify-package with the authorized delivery and an independent reviewer.")
                raise
        result["stage"]=state["stage"]
        result["state"]=state["status"]
        if state.get("status")=="awaiting_terms":
            result.update(missing=["opportunity.json terms.contacted_on","opportunity.json terms.manual_contact_ref"],
                          next_action="Record only actual human contact, reply and quote milestones.")
        elif state.get("status")=="awaiting_outcome":
            result.update(missing=["opportunity.json outcome."+k for k in ("reason","observed_on","outcome_ref")],
                          next_action="Keep open until an observed outcome. Verify any accepted package independently.")
        elif state.get("status")=="reviewed":
            result["next_action"]="Review the funnel and feedback proposals."
        else:
            result["next_action"]="Inspect the exact local packet and obtain an explicit human decision."
        return result
    except (ValueError,KeyError,TypeError,OSError,AttributeError,IndexError) as exc:
        return dict(result,problem=f"{group} case fields — {exc}",next_action="Correct the named input before continuing.")


def statuses():
    return [status(p.name) for p in sorted(gates.ROOT.glob("org-*")) if re.fullmatch(r"org-[1-9][0-9]{0,8}",p.name)]

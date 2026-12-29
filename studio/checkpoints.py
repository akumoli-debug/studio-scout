"""Three explicit human checkpoints. No transport, signing, payment or file transfer code."""
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re

from . import authority, clock, deals, learning, offers, outreach, package_check, pipeline, publishers, review, suppression
from .eligibility import suppressed
from .agents import arena, calls, choices, coordinator, signals, willingness

ROOT = Path(__file__).resolve().parents[1] / "private" / "cases"
STEPS = ("outreach", "terms", "final")
DECISIONS = ("approve", "reject", "revise", "revoke")
CASE_FIELDS = {"namespace", "group", "match", "wave", "mode", "recipient_ref", "agent", "candidate", "arm"}
ASSIGNMENT = {"match", "wave", "agent", "candidate", "arm"}
OPTIONAL = {"offer", "channel", "signal", "method", "approach", "assigned_on"}
PRICING_MODELS = ("fixed", "per_unit", "milestone", "royalty", "subscription", "capped_feasibility", "custom")
SAFETY = dict(sending_enabled=False, purchase_enabled=False, automatic_activation=False,
              human_review_only=True, clearance_granted=False)
EXPERIMENTS = {**choices.ACTIONS, "discovery": tuple(willingness.CHANNELS)}


def digest(obj):
    data = json.dumps(obj, ensure_ascii=True, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def _ref(value):
    if not offers.reviewed_ref(value):
        raise ValueError("Supply a nonpersonal reference from a human review.")
    return value


def _read(folder, name):
    path = folder / (name + ".json")
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{path.name} file is missing or unsafe. Supply a regular local case file.")
    def unique(items):
        row = dict(items)
        if len(row)!=len(items):
            raise ValueError("Duplicate JSON field.")
        return row
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        if not isinstance(data, list if name in ("reviews","shortlist") else dict):
            raise ValueError("Unexpected data type.")
        digest(data)
        return data
    except (ValueError,OSError) as error:
        raise ValueError(f"{path.name} fields need one valid JSON record with unique keys.") from error


def location(group):
    if not isinstance(group, str) or not re.fullmatch(r"org-[1-9]\d{0,8}", group):
        raise ValueError("Use the anonymous org-N case ID.")
    folder = ROOT / group
    if not folder.is_dir() or folder.is_symlink() or ROOT.is_symlink() or ROOT.parent.is_symlink():
        raise ValueError("Use a local operator folder under private/cases.")
    return folder


def spec(folder):
    case = _read(folder, "case")
    if {"method","assigned_on","approach"}.intersection(case) and (
            case.get("method") not in authority.METHODS or "assigned_on" not in case
            or case.get("approach") not in authority.APPROACHES or "channel" not in case or "agent" in case):
        raise ValueError("case.json method requires a prospectively assigned channel case.")
    if (set(case)-OPTIONAL not in (CASE_FIELDS, CASE_FIELDS-ASSIGNMENT)
            or case["namespace"] != "operator" or case["group"] != folder.name
            or case["mode"] not in ("business","partner")
            or case.get("offer",publishers.OFFER) not in offers.IDS
            or not offers.reviewed_ref(case.get("recipient_ref"))):
        raise ValueError("case.json fields require a valid group, namespace, mode, recipient_ref and offer.")
    if case.get("offer") == offers.PILOT and "method" not in case:
        raise ValueError("case.json method requires a tracked authority review for the pilot.")
    if "agent" not in case:
        return case, calls.Context(None,None,False), None
    if (not isinstance(case["agent"],str) or case["agent"] not in EXPERIMENTS
            or case["candidate"] not in EXPERIMENTS[case["agent"]][1:]
            or case["arm"] not in ("standard", "guided")
            or type(case["wave"]) is not int or case["wave"] < 1
            or not isinstance(case["match"],str) or not re.fullmatch(r"pair-[1-9]\d{0,8}", case["match"])):
        raise ValueError("case.json assignment requires a valid arm, wave, match and non-default candidate.")
    coach = _read(folder, "coach")
    context = calls.extract(coach, simulated=False)
    if not context.focus:
        raise ValueError("coach.json growth requires a reviewed blocker for an experiment.")
    return case, context, coach


def _route(folder,case,row):
    if suppressed(row):
        raise ValueError("prospect.json suppressed. Opt-out or missing contact status. Stop all approaches.")
    if ("channel" in case or "route_proof" in row or "invited_case" in row
            or (folder/"opportunity.json").exists() or (folder/"assignment.json").exists()):
        from .cases import check_route
        return check_route(folder,case,row)


def _outreach(folder, case, context, coach, row):
    profile = case.get("offer",publishers.OFFER)
    if row.get("offer",profile)!=profile:
        raise ValueError("prospect.json offer must match case.json offer.")
    error = outreach.validate(row, case["mode"],as_of=clock.today(),profile=profile)
    if (error or row.get("recipient_ref") != case["recipient_ref"] or row.get("suppressed") is not False
            or row.get("contact_reviewed") is not True
            or row["domain"].lower().endswith((".test", ".invalid", ".example"))):
        raise ValueError("prospect.json route. "+(error or "Check the exact recipient, suppression and operator namespace."))
    if not deals.buyer_scope_valid(row.get("buyer_scope"), "evaluation", limited=True,profile=profile):
        raise ValueError("prospect.json buyer_scope requires a named evaluation buyer, offer term, role and recipient-only access.")
    _ref(row["buyer_scope"]["request_ref"])
    inputs = dict(case=digest(case), prospect=digest(row), coach=digest(coach),offer=digest(offers.load(profile)))
    agent, arm = case.get("agent"), case.get("arm")
    if not agent:
        guidance = None
        if "channel" in case and row.get("coach_digest"):
            report = _read(folder,"opportunity").get("coach")
            if not report or digest(report)!=row["coach_digest"]:
                raise ValueError("opportunity.json coach changed. Refresh the projections and review the new packet.")
            ctx = calls.extract(report,simulated=False)
            guidance = coordinator.Guidance(ctx,frozenset(("approach","evidence")),True)
        draft = pipeline.research(row,learning.policy(),mode=case["mode"],as_of=clock.today(),profile=profile,
                                  guidance=guidance)
        if draft["status"]!="draft":
            raise ValueError("prospect.json evidence. "+draft["reason"])
        packet = dict(recipient_ref=case["recipient_ref"],subject=draft["subject"],body=draft["body"],
                    sources=draft["ledger"],actions={},agent=None,arm=None,different_output=False,
                    evidence_tier=draft.get("evidence_tier","A"),buyer_scope=row["buyer_scope"],
                    channel=case.get("channel"), signal=case.get("signal"),
                    offer=profile,status="human_review_only",**SAFETY)
        if "channel" in case and row.get("agent_plan") is not None:
            packet["agent_plan"] = row["agent_plan"]
        return packet,inputs
    discovery = agent == "discovery"
    plans = {}
    for key in ("guided", "standard"):
        actions = choices.baseline()
        if key == "guided" and not discovery:
            actions[agent] = case["candidate"]
        plans[key] = coordinator.Guidance(context, frozenset(), True, actions)
    plan = plans[arm]
    if agent == "targeting" or discovery:
        shortlist = _read(folder, "shortlist")
        if not isinstance(shortlist, list) or len(shortlist) < 2:
            raise ValueError("A targeting test needs a comparable shortlist.")
        inputs["shortlist"] = digest(shortlist)
        choices_by_arm = {}
        for key, option in plans.items():
            queue = pipeline.scout(shortlist, guidance=option,profile=profile)
            if len(queue) < 2 or any(suppressed(r) for r in queue):
                raise ValueError("A shortlist needs distinct companies with no suppression conflicts.")
            choices_by_arm[key] = willingness.select(queue, case["candidate"], key) if discovery else queue[0]
        selected = choices_by_arm[arm]
        differs = (deals._company(choices_by_arm["standard"]["studio"]) !=
                   deals._company(choices_by_arm["guided"]["studio"]))
        fields = ("studio", "game", "domain")
        if discovery:
            fields += ("sources", "legal_entity", "contact", "source_contact", "recipient_ref")
            if willingness.inspect(row) != willingness.inspect(selected):
                raise ValueError("The offer must match the reviewed shortlist exactly.")
        if (any(selected.get(k) != row.get(k) for k in fields)
                or selected["routing"]["status"] == "hold"):
            raise ValueError("The reviewed prospect must match the top eligible research candidate.")
    # Compare local outputs for the assigned decision. An identical output isn't
    # evidence that changing the agent's action produced a different result.
    drafts = {}
    for key in ([arm] if agent in ("targeting", "discovery") else plans):
        draft = pipeline.research(row, learning.policy(), mode=case["mode"], guidance=plans[key],
                                  profile=profile,as_of=clock.today())
        if draft["status"] != "draft":
            raise ValueError(draft["reason"])
        drafts[key] = draft
    if agent == "evidence":
        differs = drafts["standard"]["evidence"] != drafts["guided"]["evidence"]
    elif agent == "approach":
        differs = drafts["standard"]["body"] != drafts["guided"]["body"]
    elif agent == "coach":
        differs = (drafts["standard"]["call_guidance"]["practice"] !=
                   drafts["guided"]["call_guidance"]["practice"])
    draft = drafts[arm]
    support = 0.
    if len(draft["evidence"])==2:
        left,right = draft["evidence"]
        support = signals.pair_fit({"left":left, "right":right}, context.focus)
    packet = dict(recipient_ref=case["recipient_ref"], subject=draft["subject"], body=draft["body"],
                  sources=draft["ledger"], actions=plan.actions, rehearsal=draft["call_guidance"]["practice"],
                  buyer_scope=row["buyer_scope"], agent=agent, arm=arm, candidate=case["candidate"],
                  different_output=differs, version=choices.VERSION,
                  topic=context.focus, evidence_support=support,evidence_tier=draft.get("evidence_tier","A"),
                  offer=profile, status="human_review_only", **SAFETY)
    if discovery:
        # This choice affects which offer to research, never the evidence or wording of the message.
        packet["discovery"] = willingness.inspect(selected)
        packet["actions"] = {**plan.actions, "discovery": packet["discovery"]["channel"]}
    # Bind the exact source snapshot, recipient reference and ranking inputs, not just the draft ID.
    return packet, inputs


def _day(value, field):
    try:
        day = date.fromisoformat(value)
        if day.isoformat()!=value or day > clock.today():
            raise ValueError
        return day
    except (TypeError,ValueError):
        raise ValueError(f"{field} requires an observed UTC date in YYYY-MM-DD format.") from None


def _timestamp(value,field):
    try:
        instant = datetime.fromisoformat(value)
        if instant.tzinfo is None:
            raise ValueError
        return instant.astimezone(timezone.utc)
    except (TypeError,ValueError):
        raise ValueError(f"{field} requires a timezone-aware review timestamp.") from None


def _reviewer(value):
    return isinstance(value,str) and re.fullmatch(r"reviewer-[1-9][0-9]{0,8}", value) is not None


def _elapsed(terms):
    if "contacted_on" not in terms:
        return terms["reply_day"],terms["qualified_quote_day"]
    contact = _day(terms["contacted_on"],"terms.json contacted_on")
    return tuple((_day(terms[field],"terms.json "+field)-contact).days
                 if terms[field] is not None else None for field in ("replied_on","qualified_quote_on"))


def _terms(folder, action, case, outreach_approval):
    terms = _read(folder,"terms")
    common = {"offer","manual_contact_ref","quote_ref","commercial_ref","entity_ref","applied_action"}
    quote_fields = {"amount_minor","currency","pricing_model","term_days","uses","exclusivity"}
    dates = {"contacted_on","replied_on","qualified_quote_on"}
    profile = case.get("offer",publishers.OFFER)
    if profile == offers.PILOT:
        quote_fields.add("pilot_fixes")
    dated = "contacted_on" in terms
    required = common | (dates | quote_fields if dated else {"reply_day","qualified_quote_day"})
    if set(terms)!=required or terms.get("offer")!=profile:
        raise ValueError("terms.json fields must match the reviewed offer, dates, references and commercial terms.")
    if not dated and (profile!=publishers.OFFER or "channel" in case):
        raise ValueError("terms.json contacted_on and dated quote fields are required for this case.")
    if terms["applied_action"]!=action:
        raise ValueError("terms.json applied_action. The recorded action differs from the reviewed experiment.")
    if not offers.reviewed_ref(terms["manual_contact_ref"]):
        raise ValueError("terms.json manual_contact_ref requires a human contact reference.")
    if dated and _day(terms["contacted_on"],"terms.json contacted_on") < _timestamp(
            outreach_approval["at"],"reviews.json at").date():
        raise ValueError("terms.json contacted_on must follow the reviewed outreach approval.")
    reply, quote = _elapsed(terms)
    if reply is not None and (type(reply) is not int or reply < 0):
        raise ValueError("terms.json replied_on requires a reply after contact.")
    refs = ("quote_ref","commercial_ref","entity_ref")
    if quote is None:
        if any(terms[k] is not None for k in (*refs,*(quote_fields if dated else ()))):
            raise ValueError("terms.json quote_ref and quote details must be null until a qualified quote.")
        return terms
    if type(quote) is not int or reply is None or quote < reply:
        raise ValueError("terms.json qualified_quote_on requires a prior reply.")
    for field in refs:
        if not offers.reviewed_ref(terms[field]):
            raise ValueError(f"terms.json {field} requires a distinct human evidence reference.")
    if dated:
        scope = _read(folder,"prospect")["buyer_scope"]
        if profile == offers.PILOT and (terms["pricing_model"] != "fixed" or not terms["amount_minor"]):
            raise ValueError("terms.json pilot requires a positive fixed fee for one approved snapshot.")
        if type(terms["amount_minor"]) is not int or not 0<=terms["amount_minor"]<=10**15:
            raise ValueError("terms.json amount_minor requires a nonnegative integer in minor currency units.")
        if not isinstance(terms["currency"],str) or not re.fullmatch("[A-Z]{3}",terms["currency"]):
            raise ValueError("terms.json currency requires a three-letter uppercase currency code.")
        if terms["pricing_model"] not in PRICING_MODELS or terms["exclusivity"] not in ("non_exclusive","exclusive"):
            raise ValueError("terms.json pricing_model and exclusivity require a reviewed quote option.")
        if (type(terms["term_days"]) is not int or terms["term_days"] != scope["duration_days"]
                or terms["uses"] != [scope["use"]]):
            raise ValueError("terms.json term_days and uses must match the reviewed buyer scope.")
    return terms


def _outcome(folder, case, terms, terms_approval):
    final = _read(folder,"outcome")
    common = {"reason","outcome_ref","legal_ref","technical_ref","revision"}
    dated = "contacted_on" in terms
    dates = {"observed_on","signed_on","accepted_on"} if dated else {"age_days","signed_day","accepted_day"}
    if set(final)!=common|dates or not offers.reviewed_ref(final["outcome_ref"]):
        raise ValueError("outcome.json fields require the matching event dates, outcome_ref, reason and review fields.")
    if dated:
        contact = _day(terms["contacted_on"],"terms.json contacted_on")
        observed = _day(final["observed_on"],"outcome.json observed_on")
        signed = _day(final["signed_on"],"outcome.json signed_on") if final["signed_on"] is not None else None
        if signed and signed < _timestamp(terms_approval["at"],"reviews.json at").date():
            raise ValueError("outcome.json signed_on must follow the terms approval.")
        accepted = _day(final["accepted_on"],"outcome.json accepted_on") if final["accepted_on"] is not None else None
        days = [(d-contact).days if d is not None else None for d in (observed,signed,accepted)]
    else:
        days = [final[k] for k in ("age_days","signed_day","accepted_day")]
    reply, quote = _elapsed(terms)
    # Validation of stage order is identical for plain and comparison cases.
    record = dict(group=case["group"],offer=terms["offer"],reply_day=reply,qualified_quote_day=quote,
                  reviewed=True,age_days=days[0],signed_day=days[1],accepted_day=days[2],reason=final["reason"])
    if "agent" in case:
        record.update({k:case[k] for k in ("match","wave","arm")})
    try:
        publishers.validate(record,False,publishers.COMPARISONS["guidance"],profile=terms["offer"],
                            assigned="agent" in case)
    except ValueError as error:
        raise ValueError("outcome.json event dates and reason. "+str(error)) from error
    return record,final


def _manifest(folder, final, profile, *, as_of=None, delivery=False):
    manifest = _read(folder,"manifest")
    prospect = _read(folder,"prospect")
    if (not offers.reviewed_ref(final.get("legal_ref")) or not offers.reviewed_ref(final.get("revision"))
            or manifest.get("simulation") is not False or not prospect.get("legal_entity")
            or manifest.get("legal_entity")!=prospect["legal_entity"] or manifest.get("studio")!=prospect["studio"]
            or manifest.get("game")!=prospect["game"] or manifest.get("executed") is not True
            or not manifest.get("agreement_id")
            or not deals.matches_buyer(prospect,manifest,"evaluation",profile=profile)):
        raise ValueError("manifest.json agreement_id requires the asserted agreement, legal_ref, title, buyer and scope.")
    if profile == offers.PILOT:
        terms = _read(folder,"terms")
        pilot = manifest.get("pilot_review")
        # The pilot starts on signature. Its final calendar day is inclusive.
        signed = _day(final["signed_on"], "outcome.json signed_on")
        expires = signed + timedelta(days=terms["term_days"] - 1)
        if manifest.get("agreement_expires") != expires.isoformat():
            raise ValueError("manifest.json pilot requires a 30-day term starting on the signature date.")
        if (not isinstance(pilot, dict) or pilot.get("linked_fixes") != terms["pilot_fixes"]
                or pilot.get("quote_ref") != terms["quote_ref"]
                or final.get("technical_ref") == final.get("legal_ref")):
            raise ValueError("manifest.json pilot requires the approved quote, count and separate reviews.")
    if delivery and not offers.reviewed_ref(final["technical_ref"]):
        raise ValueError("outcome.json technical_ref requires a separate technical review.")
    if delivery or profile == offers.PILOT:
        if (deals.rights(prospect,manifest,"evaluation",as_of=as_of or clock.today(),profile=profile)["status"]!="review"
                or any(f["revision"]!=final["revision"] or f["uses"]!=["evaluation"] for f in manifest["files"])):
            raise ValueError("manifest.json files require human rights review, matching revisions and grants.")
    return manifest


def _evidence(manifest,final,approval,path,reviewer,stamp):
    if not _reviewer(reviewer) or reviewer==approval["reviewer"]:
        raise ValueError("technical.json verified_by must differ from the terms reviewer.")
    when = _timestamp(stamp,"technical.json verified_at")
    if when.date()>clock.today() or when<_timestamp(approval["at"],"reviews.json at"):
        raise ValueError("technical.json verified_at must follow the approved terms.")
    if "signed_on" in final and when.date()<_day(final["signed_on"],"outcome.json signed_on"):
        raise ValueError("technical.json verified_at must follow the asserted signature.")
    if not isinstance(path,(str,Path)) or not str(path).strip():
        raise ValueError("technical.json package check requires verify-package and a local directory.")
    location = package_check.verify(path,manifest["files"])
    return dict(technical_ref=final["technical_ref"],revision=final["revision"],
                agreement_id=manifest["agreement_id"],recipient=manifest["recipient"],
                manifest_sha256=digest(manifest),terms_receipt=digest(approval),result="hashed",
                evidence_level="hashed",verified_by=reviewer,verified_at=stamp,package=location)


def _final(folder,case,terms,approval,*,as_of=None):
    record,final = _outcome(folder,case,terms,approval)
    evidence = {"outcome":final}
    if record["signed_day"] is not None:
        delivery = record["accepted_day"] is not None or (folder/"technical.json").exists()
        manifest = _manifest(folder,final,terms["offer"],as_of=as_of,delivery=delivery)
        evidence["manifest"] = manifest
        if delivery:
            if not (folder/"technical.json").is_file():
                raise ValueError("technical.json package check missing. Run verify-package with a separate reviewer.")
            receipt = _read(folder,"technical")
            if (receipt.get("manifest_sha256")!=digest(manifest) or receipt.get("terms_receipt")!=digest(approval)
                    or receipt.get("evidence_level")!="hashed"):
                raise ValueError("technical.json package check requires a current technical receipt. Run verify-package.")
            expected = _evidence(manifest,final,approval,receipt.get("package"),receipt.get("verified_by"),
                                 receipt.get("verified_at"))
            if receipt!=expected:
                raise ValueError("technical.json technical receipt mismatch. Repeat the package check.")
            evidence["technical"] = receipt
    elif any(final[k] is not None for k in ("legal_ref","technical_ref","revision")):
        raise ValueError("outcome.json legal_ref, technical_ref and revision must be null without a signature.")
    return record,evidence


def _history(folder):
    path = folder/"reviews.json"
    history = _read(folder,"reviews") if path.exists() or path.is_symlink() else []
    previous = None
    for entry in history:
        if (not isinstance(entry,dict)
                or set(entry)-{"audit","minutes"}!={"stage","fingerprint","decision","reviewer","at"}
                or entry["stage"] not in STEPS or entry["decision"] not in DECISIONS
                or not _reviewer(entry["reviewer"]) or not isinstance(entry["fingerprint"],str)
                or not re.fullmatch(r"[0-9a-f]{64}",entry["fingerprint"])):
            raise ValueError("reviews.json receipt requires the original stage, reviewer, decision and fingerprint.")
        _minutes(entry.get("minutes"))
        if "audit" in entry:
            audit = entry["audit"]
            if (not isinstance(audit,dict) or set(audit)!={"stage","inputs","previous","content","different_output"}
                    or type(audit["different_output"]) is not bool or not isinstance(audit["inputs"],dict)
                    or audit["stage"]!=entry["stage"] or digest(audit)!=entry["fingerprint"]):
                raise ValueError("reviews.json audit no longer matches its fingerprint. Reconcile the local receipts.")
        stamp = _timestamp(entry["at"],"reviews.json at")
        if stamp.date()>clock.today() or (previous and stamp<previous):
            raise ValueError("reviews.json at requires chronological UTC timestamps through the review date.")
        previous = stamp
    return history


def _latest(history, stage):
    return next((r for r in reversed(history) if r["stage"]==stage),None)


def _minutes(value):
    if value is not None and (type(value) is not int or not 0<=value<=10**6):
        raise ValueError("reviews.json minutes requires a nonnegative integer or null for unknown.")


def _separate(stage,reviewer,previous,packet):
    if previous and reviewer==previous["reviewer"]:
        raise ValueError("reviews.json reviewer must differ from the previous stage approver.")
    if stage=="final" and packet.get("technical",{}).get("verified_by")==reviewer:
        raise ValueError("reviews.json reviewer must differ from the technical verifier.")
    if stage=="terms" and (packet.get("authority") or {}).get("reviewer")==reviewer:
        raise ValueError("reviews.json reviewer must differ from the authority reviewer.")


def _check(folder,stage=None,*,approved=None,historical=False):
    case,context,coach = spec(folder)
    history = _history(folder)
    row = _read(folder,"prospect")
    opportunity = _route(folder,case,row)
    first = _latest(history,"outreach")
    if "method" in case:
        authority.check_outreach(opportunity,first,stage)
    saved = first.get("audit",{}).get("inputs",{}) if first else {}
    # Freeze evidence age at its actual review for an unchanged outreach packet.
    # Suppression, current channel constraints and package checks are always live locally.
    reuse = (stage!="outreach" and first and first["decision"]=="approve" and
             saved.get("case")==digest(case) and saved.get("prospect")==digest(row)
             and saved.get("coach")==digest(coach))
    when = _timestamp(first["at"],"reviews.json at").date() if reuse else None
    with clock.at(when), outreach.reviewed_case(row):
        packet,inputs = _outreach(folder,case,context,coach,row)
    if "method" in case:
        packet["assignment"]=authority.assignment(opportunity)
        inputs["assignment"]=digest(packet["assignment"])
        packet["operator_checks"]=[authority.METHOD_CHECKS[case["method"]],
                                   authority.APPROACH_CHECKS[case["approach"]]]
    previous, record, terms = None,None,None
    for step in STEPS:
        last = _latest(history,step)
        if step!="outreach":
            required = "terms" if step=="terms" else "outcome"
            if not (folder/(required+".json")).exists():
                return (dict(stage=step,status="awaiting_"+required),
                        dict(packet,stage=step,awaiting=required,previous_review=previous),None)
            if step=="terms":
                terms = _terms(folder,packet["actions"].get(case.get("agent")),case,previous)
                packet["terms"] = terms
                inputs = {"terms":digest(terms)}
                if "method" in case:
                    authority.check_terms(opportunity,terms,previous,last)
                    packet["authority"]=opportunity["authority"]
                    inputs["authority"]=digest(packet["authority"])
            else:
                at = (_timestamp(last["at"],"reviews.json at").date()
                      if historical and last and last["decision"]=="approve" else clock.today())
                record,evidence = _final(folder,case,terms,previous,as_of=at)
                packet.update(evidence)
                packet["evidence_level"] = evidence.get("technical",{}).get("evidence_level","asserted")
                inputs = {k:digest(v) for k,v in evidence.items()}
        audit = dict(stage=step,inputs=inputs,previous=digest(previous) if previous else None,
                     content=digest(packet),different_output=packet["different_output"])
        fingerprint = digest(audit)
        old = last.get("audit",{}).get("inputs",{}) if last else {}
        changes = sorted(k for k in set(old)|set(inputs) if old.get(k)!=inputs.get(k))
        preview = dict(packet,stage=step,audit=audit,fingerprint=fingerprint,
                       previous_review=previous,changed_inputs=changes)
        state = "pending" if last is None else (
            last["decision"] if last["fingerprint"]==fingerprint and "audit" in last else "changed")
        if (step=="outreach" and state!="approve" and opportunity and opportunity.get("authority")
                and opportunity["authority"]["status"]!="verified"):
            raise ValueError("opportunity.json authority.status requires a stop after a negative access review.")
        if state=="approve":
            _separate(step,last["reviewer"],previous,packet)
            if approved is not None:
                approved.append(step)
        status = dict(stage=step,status=state,fingerprint=fingerprint)
        if stage==step or state!="approve":
            return status,preview,None
        previous = last
    return dict(stage="final",status="reviewed",reason=record["reason"]),preview,record


def verify_package(group,path,reviewer,*,as_of=None):
    """Bind a hashed receipt to one reviewed manifest. Never execute or export files."""
    folder = location(group)
    with clock.at(as_of),review.lock(folder):
        suppression.reconcile()
        try:
            status,packet,_ = _check(folder,"terms")
            if status["stage"]!="terms" or status["status"]!="approve":
                raise ValueError("reviews.json terms requires current outreach and terms approvals.")
            approval = _latest(_history(folder),"terms")
            case,_,_ = spec(folder)
            terms = packet["terms"]
            record,final = _outcome(folder,case,terms,approval)
            if record["signed_day"] is None:
                raise ValueError("outcome.json signed_on requires the externally executed agreement.")
            manifest = _manifest(folder,final,terms["offer"],delivery=True)
            receipt = _evidence(manifest,final,approval,path,reviewer,clock.now().isoformat())
            review.write(folder/"technical.json",receipt)
            # Invalidate any final preview while retaining the reviewed terms.
            review.write(folder/"preview.json",packet)
            return dict(status="hashed",evidence_level="hashed",manifest_sha256=receipt["manifest_sha256"],**SAFETY)
        except (ValueError,KeyError,TypeError,AttributeError,OSError):
            review.write(folder/"preview.json",dict(status="hold",**SAFETY))
            raise


def checkpoint(group,*,stage=None,decision=None,reviewer=None,confirm=None,minutes=None,as_of=None):
    """Explicit operator decisions only. Approval documents review, never delivery."""
    folder = location(group)
    with clock.at(as_of),review.lock(folder):
        _minutes(minutes)
        if decision=="revoke":
            # Suppression, source age and a missing package cannot prevent revocation.
            events = _history(folder)
            last = _latest(events,stage)
            if not last or last["decision"]!="approve" or confirm!=last["fingerprint"] or not _reviewer(reviewer):
                raise ValueError("reviews.json fingerprint requires the latest approval and revoking reviewer.")
            events.append(dict(last,decision="revoke",reviewer=reviewer,minutes=minutes,at=clock.now().isoformat()))
            review.write(folder/"reviews.json",events)
            status = dict(stage=stage,status="revoke",**SAFETY)
            review.write(folder/"preview.json",status)
            return status
        try:
            suppression.reconcile()
            status,packet,_ = _check(folder,stage)
        except (ValueError,KeyError,TypeError,AttributeError,OSError) as error:
            review.write(folder/"preview.json",dict(status="hold",**SAFETY))
            if isinstance(error,ValueError) and ".json" in str(error):
                raise
            raise ValueError("case.json review failed. Check the named inputs. "+str(error)) from error
        if decision is not None:
            if (stage not in STEPS or status["stage"]!=stage or decision not in DECISIONS
                    or not _reviewer(reviewer) or not confirm or confirm!=status.get("fingerprint")
                    or (status["status"] in ("reject","revise","revoke") and decision=="approve")
                    or status["status"]=="approve"):
                raise ValueError("reviews.json fingerprint. Review the current stage and confirm the exact reviewer and packet.")
            if decision=="approve":
                if not (folder/"preview.json").is_file() or _read(folder,"preview")!=packet:
                    raise ValueError("preview.json packet is missing or changed. Reinspect before approval.")
                _separate(stage,reviewer,packet["previous_review"],packet)
            events = _history(folder)
            events.append(dict(stage=stage,decision=decision,reviewer=reviewer,fingerprint=confirm,audit=packet["audit"],
                               minutes=minutes,at=clock.now().isoformat()))
            review.write(folder/"reviews.json",events)
            status = dict(stage=stage,status=decision)
        elif confirm or reviewer or minutes is not None:
            raise ValueError("reviews.json decision requires an explicit decision.")
        review.write(folder/"preview.json",packet)
        return dict(**status,**SAFETY)


def _observation(folder):
    if not (folder/"case.json").exists() and (folder/"opportunity.json").exists():
        from .cases import _validate
        opportunity = _read(folder,"opportunity")
        _validate(opportunity,folder.name)
        prospect = opportunity["prospect"]
        return dict(case={k:opportunity[k] for k in ("group","channel","offer","signal","method","approach","assigned_on")
                          if k in opportunity},
                    prospect=prospect,terms=None,outcome=None,history=[],approved=[],
                    suppressed=suppression.suppressed(prospect),credited=False,evidence_level="asserted",
                    problem=None,tier=prospect.get("evidence_tier","A"),record=None,different_output=False,
                    topic=None)
    case,context,_ = spec(folder)
    prospect = _read(folder,"prospect")
    history = _history(folder)
    terms = _read(folder,"terms") if (folder/"terms.json").exists() else None
    outcome = _read(folder,"outcome") if (folder/"outcome.json").exists() else None
    approved = []
    info = dict(case=case,prospect=prospect,terms=terms,outcome=outcome,history=history,approved=approved,
                suppressed=suppression.suppressed(prospect),credited=False,evidence_level="asserted",problem=None,
                tier=prospect.get("evidence_tier","A"),record=None,different_output=False,topic=context.focus)
    if info["suppressed"]:
        return info
    try:
        _,packet,record = _check(folder,approved=approved,historical=True)
        if packet.get("authority"):
            info["authority"]={k:packet["authority"][k] for k in ("status","role","reason","reviewed_on")}
        info.update(tier=packet["evidence_tier"],record=record,different_output=packet["different_output"],
                    evidence_level=packet.get("evidence_level","asserted"),
                    verified_on=packet.get("technical",{}).get("verified_at","")[:10] or None)
        if "method" in case and not authority.feedback_allowed(prospect):
            return info
        if "feedback_until" in prospect and date.fromisoformat(prospect["feedback_until"])<clock.today():
            return info
        info["credited"] = bool(record and record["reason"] not in publishers.UNKNOWN and
                                (record["signed_day"] is None or info["evidence_level"]=="hashed"))
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as error:
        info["problem"] = str(error)
    return info


def observation(group,*,as_of=None):
    """Local operator context only. Never copy raw prospect or case data to a model."""
    folder = location(group)
    with clock.at(as_of),review.lock(folder):
        suppression.reconcile()
        return _observation(folder)


def lessons(*,as_of=None):
    """Report isolated failures and remove both sides of a duplicate before credit."""
    with clock.at(as_of):
        suppression.reconcile()
        return _lessons()


def _lessons():
    groups,holds,stale,models,problems,completed = {},[],[],{},[],[]
    pending, seen, duplicates, unfinished = [],{},set(),[]
    for folder in sorted(ROOT.glob("org-*")):
        try:
            location(folder.name)
            with review.lock(folder):
                item = _observation(folder)
                if item["problem"]:
                    problems.append(dict(group=folder.name,problem=item["problem"]))
                for identity in suppression.keys(item["prospect"]):
                    other = seen.setdefault(identity,folder.name)
                    if other!=folder.name:
                        duplicates.update((other,folder.name))
                pending.append(item)
        except (ValueError,KeyError,TypeError,AttributeError,OSError) as error:
            problems.append(dict(group=folder.name,problem=str(error)))
            holds.append(folder.name)
    for item in pending:
        case, prospect = item["case"],item["prospect"]
        group = case["group"]
        if group in duplicates:
            problems.append(dict(group=group,problem="prospect.json identity duplicate. Reconcile company and recipient aliases."))
            holds.append(group)
            continue
        record = item["record"]
        complete = bool(record and (item["credited"] or record["reason"] in publishers.UNKNOWN)
                        and not item["problem"] and not item["suppressed"])
        if not complete:
            holds.append(group)
        if not item["suppressed"] and not item["problem"] and (not record or record["reason"] in publishers.UNKNOWN):
            unfinished.append(group)
        elif complete:
            completed.append(group)
        if "agent" not in case:
            continue
        scope = digest((case.get("offer",publishers.OFFER),prospect.get("buyer_scope")))
        topic = item["topic"]
        key = (scope,topic,case["mode"],case["agent"],case["candidate"])
        entry = groups.setdefault(key,{"rows":[],"waiting":0,"stale":0,"offer":case.get("offer",publishers.OFFER),
                            "exposure":{arm:{"distinct":0,"identical":0} for arm in ("standard","guided")}})
        if not complete:
            entry["waiting"] += 1
            continue
        differs = item["different_output"]
        entry["rows"].append(record)
        entry["exposure"][case["arm"]]["distinct" if differs else "identical"] += 1
        if differs and case["agent"]!="discovery" and item["credited"]:
            learner = models.setdefault((scope,topic,case["mode"],case["agent"]),arena.Learner())
            agent = case["agent"]
            action = case["candidate"] if case["arm"]=="guided" else choices.baseline()[agent]
            learner.credit(topic,agent,action,int(record["reason"]=="accepted"))
    results = []
    for (scope,topic,mode,agent,candidate),entry in sorted(groups.items()):
        label = dict(buyer_scope_digest=scope,topic=topic,mode=mode,agent=agent,candidate=candidate,
                     waiting=entry["waiting"],stale=entry["stale"],exposure=entry["exposure"])
        try:
            stats = publishers.replay(entry["rows"],simulated=False,comparison="guidance",profile=entry["offer"])
        except ValueError as error:
            problems.append(dict(group="comparison",problem=str(error)))
            results.append(dict(**label,recommendation="hold for missing comparisons"))
            continue
        preferred = (stats["research"]=="guided" and not entry["waiting"] and not entry["stale"]
                     and all(arm["distinct"] for arm in entry["exposure"].values()))
        results.append(dict(**label,by_arm=stats["by_arm"],waves=stats["history"],
                            blockers=stats["blockers"],recommendation=candidate if preferred else "retain baseline"))
    proposals = []
    for (scope,topic,mode,agent),model in sorted(models.items()):
        samples = {a:dict(observed=model.counts[topic,agent,a],accepted=model.returns[topic,agent,a])
                   for a in choices.ACTIONS[agent]}
        proposals.append(dict(buyer_scope_digest=scope,topic=topic,mode=mode,agent=agent,samples=samples,
                              next_test=model.policy(topic,explore=True)[agent] if
                              sum(s["observed"] for s in samples.values())>=40 else None))
    return dict(namespace="operator",comparisons=results,proposals=proposals,held=holds,stale=stale,problems=problems,
                completed=completed,open=unfinished,**SAFETY)

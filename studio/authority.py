"""Case-bound, human-reviewed access evidence. No contact or rights clearance."""
from datetime import date
import re

from . import clock, deals, offers


METHODS = ("direct", "desk", "publisher", "partner", "inbound", "archive")
APPROACHES = ("standard", "narrow")
METHOD_CHECKS = {
    "direct":"Confirm the studio controls this title, identify who signs and review each required right.",
    "desk":"Check the licensing desk’s mandate for this title and the buyer’s exact evaluation use.",
    "publisher":"Separate publishing and distribution rights from the rights to license original material.",
    "partner":"Verify a studio-approved introduction. Independently establish the holder and its signatory.",
    "inbound":"Trace the request to the contracting entity and confirm the sender can represent the holder.",
    "archive":"Trace the title to its current rights holder. Check transfers, reversions and exclusions.",
}
APPROACH_CHECKS = {
    "standard":"Compare the seller’s proposed terms with the reviewed buyer request.",
    "narrow":"Check whether one title and one revision can satisfy every required category. "
             "Separate retrieval fees from license terms and list exclusions.",
}
NEGATIVES = ("wrong_holder", "split_rights", "no_mandate", "missing_rights", "wrong_title")
FIELDS = {"namespace","group","method","channel","offer","studio","game","legal_entity",
          "recipient_ref","permission_ref","buyer_scope","reviewed","reviewed_on","reviewer",
          "review_ref","status","reason","role","title_ref","signatory_ref","mandate_ref","rights"}


def _require(value, field, instruction):
    if not value:
        raise ValueError(f"opportunity.json authority.{field} — {instruction}")


def assignment(record):
    """The selected method is recorded before evaluating any evidence."""
    from . import checkpoints as gates

    if not {"method","approach","assigned_on","authority"}.intersection(record):
        return None
    _require(record.get("method") in METHODS and "authority" in record,
             "method","choose a method when creating the case.")
    _require(record.get("approach") in APPROACHES,"approach","choose a registered commercial approach.")
    gates._day(record.get("assigned_on"),"opportunity.json assigned_on")
    return {key:record[key] for key in ("group","method","approach","assigned_on","channel","offer")}


def check_assignment(folder, record):
    """Reject retroactive enrollment, removal and reassignment across projections."""
    from . import checkpoints as gates

    chosen=assignment(record)
    path=folder/"assignment.json"
    saved=gates._read(folder,"assignment") if path.exists() or path.is_symlink() else None
    _require(chosen==saved,"method","keep the original prospective assignment.")
    original=gates._latest(gates._history(folder),"outreach")
    if original:
        bound=original.get("audit",{}).get("inputs",{}).get("assignment")
        _require(bound==(gates.digest(chosen) if chosen else None),
                 "method","do not change assignments after an outreach review.")


def validate(record):
    """An access review names its exact counterparty, buyer request and material."""
    from . import checkpoints as gates

    chosen=assignment(record)
    proof=record.get("authority")
    if proof is None:
        return
    _require(chosen and isinstance(proof,dict) and set(proof)==FIELDS and
             proof["namespace"]=="operator" and proof["reviewed"] is True,
             "fields","supply a human-reviewed operator record with the exact fields.")
    for key in ("method","channel","offer","group"):
        _require(proof[key]==record[key],key,"match this assignment.")
    for key in ("studio","game","legal_entity","recipient_ref"):
        value=record["prospect"].get(key)
        _require(isinstance(value,str) and value.strip() and proof[key]==value,key,
                 "match the reviewed studio, title, legal entity and business route.")
    _require(deals.buyer_scope_valid(proof["buyer_scope"],"evaluation",profile=record["offer"])
             and gates.digest(proof["buyer_scope"])==gates.digest(record["brief"]),
             "buyer_scope","match the exact buyer request, recipient, use, term and access.")
    route=record["route"]
    _require(offers.reviewed_ref(proof["permission_ref"]) and
             route.get("permission_ref") in (None,proof["permission_ref"]),
             "permission_ref","match the independent permission for this route.")
    checked=gates._day(proof["reviewed_on"],"opportunity.json authority.reviewed_on")
    _require(checked.isoformat()>=chosen["assigned_on"],"reviewed_on","review after assignment.")
    _require(gates._reviewer(proof["reviewer"]),"reviewer","supply an independent reviewer-N.")
    refs=[proof["review_ref"]]
    if proof["status"]=="verified":
        _require(proof["reason"] is None and proof["role"] in ("holder","mandate"),"role",
                 "identify the rights holder or its authorized representative.")
        title=proof["title_ref"]
        _require(isinstance(title,str) and re.fullmatch("title-[1-9][0-9]{0,8}",title) and
                 route.get("title_ref") in (None,title),"title_ref","identify this title as title-N.")
        kinds=offers.load(record["offer"])["required_kinds"]
        _require(isinstance(proof["rights"],dict) and set(proof["rights"])==set(kinds),
                 "rights","document control separately for "+", ".join(kinds)+".")
        refs.extend((proof["signatory_ref"],*proof["rights"].values()))
        if proof["role"]=="mandate":
            refs.append(proof["mandate_ref"])
        else:
            _require(proof["mandate_ref"] is None,"mandate_ref","leave null for the rights holder.")
    else:
        _require((proof["status"]=="declined" and proof["reason"]=="declined") or
                 (proof["status"]=="unverified" and proof["reason"] in NEGATIVES),
                 "reason","document an explicit decline or confirmed gap. Leave unanswered cases pending.")
        _require(proof["rights"]=={} and all(proof[k] is None for k in (
                 "role","title_ref","signatory_ref","mandate_ref")),"status",
                 "keep a negative decision separate from positive authority evidence.")
    # A referral or a public business page is not the right to license any file.
    reserved=[proof["permission_ref"],proof["recipient_ref"],proof["buyer_scope"]["request_ref"],
              proof["title_ref"],proof["reviewer"],*route.values()]
    _require(all(offers.reviewed_ref(ref) and ref not in reserved for ref in refs)
             and len(set(refs))==len(refs),"references",
             "supply distinct review, signatory, mandate and per-kind evidence references.")


def check_outreach(record, first, stage):
    """Never use a failed access check to prepare a new approach."""
    proof=record.get("authority")
    if proof and proof["status"]!="verified":
        contact=record["terms"].get("contacted_on")
        _require(first and first["decision"]=="approve" and stage!="outreach" and
                 isinstance(contact,str) and contact<=proof["reviewed_on"],"status",
                 "stop the approach. A negative review can only close a previously contacted case.")


def check_terms(record, terms, outreach, last):
    """Recheck freshness when approving terms. Preserve completed historical reviews."""
    from . import checkpoints as gates

    proof=record["authority"]
    inputs={"terms":gates.digest(terms),"authority":gates.digest(proof)}
    prior=last and last.get("audit",{})
    corrected=bool(prior and last["decision"]=="approve" and prior["previous"]==gates.digest(outreach)
                   and prior["inputs"].get("terms")==inputs["terms"]
                   and prior["inputs"].get("authority") not in (None,gates.digest(None)))
    quote=terms.get("qualified_quote_on")
    if quote:
        _require(proof and proof["status"]=="verified","status",
                 "review positive title, signatory and per-kind authority before qualifying a quote.")
        _require(proof["reviewed_on"]<=quote or corrected,"reviewed_on",
                 "establish authority by the first qualified quote. A correction needs the same approved terms.")
    if proof is None:
        return
    _require(proof["reviewer"]!=outreach["reviewer"],"reviewer",
             "the authority reviewer must differ from the outreach reviewer.")
    if proof["status"]=="declined":
        _require(terms.get("replied_on") and terms["replied_on"]<=proof["reviewed_on"],
                 "reason","a confirmed decline requires a recorded response.")
    if proof["status"]!="verified":
        disposition="declined" if proof["status"]=="declined" else "authority"
        _require(record["outcome"]["reason"] in (None,disposition),"reason",
                 f"keep the case open or record the matching disposition {disposition}.")
    # Only the exact, already approved terms and proof may reuse their review date.
    frozen=corrected and prior["inputs"]==inputs
    when=gates._timestamp(last["at"],"reviews.json at").date() if frozen else clock.today()
    _require(0<=(when-date.fromisoformat(proof["reviewed_on"])).days<=90,
             "reviewed_on","refresh stale evidence before terms approval.")


def feedback_allowed(prospect):
    """Separate, dated permission to learn. Contact permission never implies feedback use."""
    value=prospect.get("feedback_until")
    try:
        until=date.fromisoformat(value)
    except (TypeError,ValueError):
        return False
    return until.isoformat()==value and until>=clock.today()


def observation(item):
    """Return only a bounded access label from a freshly replayed local case."""
    case=item["case"]
    result=dict(method=case.get("method"),approach=case.get("approach"),assigned_on=case.get("assigned_on"),
                status="untracked",eligible=False,feedback_allowed=False,reviewed_on=None,reason=None,role=None)
    if not result["method"]:
        return result
    if item["suppressed"]:
        return dict(result,status="suppressed")
    if item["problem"]:
        return dict(result,status="expired" if "refresh stale evidence" in item["problem"] else "invalid")
    result["feedback_allowed"]=feedback_allowed(item["prospect"])
    if item["prospect"].get("feedback_until") and not result["feedback_allowed"]:
        return dict(result,status="expired")
    proof=item.get("authority")
    if not proof or not {"outreach","terms"}.issubset(item["approved"]):
        return dict(result,status="pending")
    if proof["status"]=="verified" and not (item.get("terms") or {}).get("replied_on"):
        # A signatory on paper can still be unreachable.
        return dict(result,status="pending")
    return dict(result,eligible=result["feedback_allowed"],
                **{k:proof[k] for k in ("status","role","reason","reviewed_on")})

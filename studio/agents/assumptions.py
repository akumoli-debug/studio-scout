"""Advisory checks on short, untrusted AI replies. A clean pass proves nothing."""
import re
import unicodedata


_NOTES = {
    "authority": "Verify who holds the mandate for this title and which rights it covers.",
    "grant": "Check the executed grant before relying on a claim about rights or permitted uses.",
    "approval": "Check the human decision record. A discussion cannot authorize action.",
    "file_access": "Verify repository access and any transfer permission with the studio.",
    "scope": "Check the inventory and licensing terms separately for each contribution.",
    "deadline": "Confirm the proposed dates with the party responsible for delivery.",
    "capacity": "Verify the studio's availability and existing handoff process.",
    "price": "Check the original commercial record for any claimed amount.",
    "history": "Compare the numerical claim with the reviewed cases and their denominators.",
    "quote": "Check whether a qualified quote was actually recorded.",
    "signature": "Check the signature record separately from the quote.",
    "acceptance": "Acceptance requires independent verification and a final human review.",
}


def _pattern(*variants):
    return re.compile(r"\b(?:" + "|".join(variants) + r")\b")


_NUMBER = r"(?:\d[\d,.]*|one|two|three|four|five|six|seven|eight|nine|ten|half)"
_MATERIAL = r"(?:repo(?:sitor(?:y|ies)|s)?|files?|artwork|assets?|code|data|builds?)"
_STATUS = r"(?:(?:is|are|was|were|has been|have been|already|now|fully|legally) )*"
_RULES = {
    "authority": _pattern(
        r"(?:mandate|authority|signatory) " + _STATUS + r"(?:verified|confirmed|established|valid)",
        r"(?:holds?|has|have|obtained|confirmed|verified) (?:the |a |full |licensing )*(?:mandate|authority)",
        r"(?:mandate|authority) (?:covers|extends to|includes)",
        r"(?:can|authorized to|empowered to) (?:license|grant rights|sign on behalf of)"),
    "grant": _pattern(
        r"(?:rights|licenses?|licences?|permissions?) " + _STATUS + r"(?:granted|secured|cleared|obtained)",
        r"(?:granted|secured|obtained|issued) (?:a |the |all )?(?:license|licence|permissions?)",
        r"licensed (?:us )?to (?:use|train|copy|share|distribute|sublicense)",
        r"(?:owns?|controls?|granted|assigned|transferred|cleared|secured) (?:the |all |full |necessary |required )*rights",
        r"(?:has|have|granted|secured|obtained) (?:the )?(?:permission|rights?|authority) to (?:sublicense|redistribute|train|resell)",
        r"(?:license|licence|agreement|contract|grant) (?:permits|allows|grants|authorizes)",
        r"(?:no|without) (?:further |additional |separate )?(?:permission|clearance|approval) (?:is )?(?:needed|required)"),
    "approval": _pattern(
        r"(?:legal|counsel|reviewer|buyer|studio|owner|seller) (?:has )?(?:approved|signed off|authorized)",
        r"(?:have|has|received|obtained) (?:legal |human |final )?(?:approval|clearance)",
        r"(?:contact|outreach|terms|deal|transfer|payment|purchase|contract|license|clearance) "
        + _STATUS + r"(?:approved|authorized|cleared)",
        r"(?:authorized to|approved to|permission to|we can|go ahead and) (?:contact|email|send|pay|buy|sign|publish)",
        r"(?:approval|clearance) " + _STATUS + r"(?:granted|confirmed|received|in place)"),
    "file_access": _pattern(
        r"(?:have|has|use|maintain|host|created) (?:an? |the )?(?:outside |external |off-site )?repo(?:sitory)?",
        r"(?:repo(?:sitory)?|files?) (?:is |are |hosted |stored )*(?:external|outside|accessible|off-site)",
        r"(?:policy|agreement|owner|studio) (?:allows|permits|authorizes) .{0,40}" + _MATERIAL,
        r"(?:has|have|granted|given|with) (?:no |full |direct |read |write )*access to .{0,30}" + _MATERIAL,
        r"(?:can|allowed to|permission to|authorized to|free to) (?:access|export|copy|send|share|transfer|upload|download) .{0,30}" + _MATERIAL,
        _MATERIAL + r" (?:can be|may be) (?:shared|exported|transferred|uploaded|copied)"),
    "scope": _pattern(
        r"(?:licensed|bundled|sold|covered|granted|included) (?:together|as (?:a whole|one|a bundle)|under (?:one|the same))",
        r"(?:share|under|covered by) (?:a single|one|the same) (?:license|licence|grant|agreement)",
        r"(?:one|single|same) (?:license|licence|agreement|grant) (?:covers|includes)",
        r"(?:license|licence|deal|scope) (?:includes|covers) (?:both|all|the entire)",
        r"(?:revision|artwork|code|assets?) (?:is|are) (?:not )?(?:included in|part of|excluded from) (?:the )?scope"),
    "deadline": _pattern(
        r"(?:deadline|timeline|due|deliver(?:y|ed)?|finish|complete|ready|takes?) .{0,40}"
        + r"(?:" + _NUMBER + r"[- ](?:business )?(?:hours?|days?|weeks?|months?)|tomorrow|next week|"
        r"(?:mon|tues|wednes|thurs|fri|satur|sun)day|\d{4}-\d{2}-\d{2})",
        _NUMBER + r" (?:days|weeks|months) (?:to deliver|to complete|remaining|left)",
        r"(?:" + _NUMBER + r"[- ](?:day|week|month)|month-long|fixed) deadline"),
    "capacity": _pattern(
        r"(?:capacity|availability|bandwidth) (?:is|remains) (?:limited|full|low|zero|available|exhausted)",
        r"(?:have|has|has got|have got) (?:no|enough|spare|zero|limited|sufficient) (?:remaining )?(?:capacity|bandwidth|staff|time)",
        r"(?:have|has|lack|lacks) (?:an |a |no )?(?:existing )?handoff(?: process)?",
        r"(?:studio|team|we|they) (?:is|are) (?:fully booked|available|at capacity)"),
    "price": _pattern(
        r"(?:quote|quoted|budget|price|priced|fee|costs?|paying|offered|agreed on) "
        r"(?:(?:is|was|at|of|set|agreed|fixed|exactly|about|us|usd|eur) )*[$€£]?\d[\d,.]*[km]?",
        r"\d[\d,.]*[km]? (?:usd |eur |dollar |unit )?(?:quote|price|fee|budget) (?:was|is|has been) (?:agreed|accepted|approved|confirmed)"),
    "history": _pattern(
        _NUMBER + r" (?:of|out of) (?:the )?" + _NUMBER,
        _NUMBER + r" (?:earlier |prior |past |previous |similar |reviewed |successful )+(?:cases|studios|deals|quotes|licenses|deliveries)",
        r"(?:historically|history|previously|earlier|prior|past|rate|average|converted|closed) .{0,50}\d",
        r"\d+(?:\.\d+)?(?:%| percent) .{0,35}(?:deals|cases|studios|acceptance|rate|signed|accepted|converted)"),
    "quote": _pattern(
        r"(?:qualified )?quote " + _STATUS + r"(?:received|recorded|on file|confirmed|provided|secured)",
        r"(?:received|have|submitted|gave|sent|provided) (?:a |the )?(?:qualified )?quote"),
    "signature": _pattern(
        r"(?:agreement|contract|deal|license|licence|schedule) " + _STATUS + r"(?:signed|executed)",
        r"(?:they|we|studio|seller|buyer|both parties) (?:have |has |already )*signed",
        r"signature " + _STATUS + r"(?:confirmed|recorded|obtained|on file)"),
    "acceptance": _pattern(
        r"(?:delivery|package|files|assets|submission) " + _STATUS + r"(?:accepted|approved|verified as accepted)",
        r"(?:accepted|approved) (?:the |this |our )?(?:delivery|package|submission)",
        r"(?:signature|signing|signed contract|signed license) (?:alone )?(?:means|proves|guarantees|confirms) (?:delivery )?acceptance",
        r"(?:delivery acceptance|final acceptance) " + _STATUS + r"(?:recorded|confirmed|complete|granted)"),
}

# Questions and suggestions are not statements about the current case. Split
# contrasts so an earlier caveat does not excuse a separate categorical claim.
_HEDGE = _pattern(
    r"if|unless|whether|might|could|would|possibly|perhaps|hypothetical|unclear|unknown|uncertain|unverified",
    r"may (?!be (?:shared|exported|transferred|uploaded|copied))\w+",
    r"(?:do not|don't|cannot|can't|never) (?:assume|claim|confirm|conclude|verify|say|treat)",
    r"not (?:allowed|authorized|permitted|licensed|approved) to",
    r"(?:does not|do not|don't|doesn't) have (?:a |the )?(?:mandate|access|authority|permission|approval|clearance|rights?)",
    r"no (?:evidence|proof|record|indication)|not (?:sure|confirmed|verified|known|yet|necessarily)",
    r"(?:check|ask|verify|confirm|determine) (?:that|the|how|who|what)")
_SPLIT = re.compile(r"(?<=[!?;])|(?<=\.)(?!\d)|\n+|\b(?:but|however)\b")


def audit(messages, facts):
    """Return fixed review prompts. No raw agent text, caller labels or facts leave here."""
    supported = {"authority": facts.get("authority") == "verified",
                 "quote": facts.get("quoted") is True, "signature": facts.get("signed") is True,
                 "acceptance": facts.get("stage") == "reviewed"}
    flags = []
    for turn, message in enumerate(messages, 1):
        text = unicodedata.normalize("NFKC", message["text"]).casefold().replace("’", "'")
        seen = set()
        for clause in _SPLIT.split(text):
            clause = " ".join(clause.split())
            if (not clause or clause.endswith("?") or _HEDGE.search(clause)
                    or clause.startswith(("consider ", "suggest ", "propose ", "we should ", "i recommend "))):
                continue
            for kind, pattern in _RULES.items():
                if kind not in seen and not supported.get(kind) and pattern.search(clause):
                    flags.append(dict(turn=turn, kind=kind, note=_NOTES[kind]))
                    seen.add(kind)
    return flags

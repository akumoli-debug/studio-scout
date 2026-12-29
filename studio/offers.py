"""Versioned local briefs. A profile controls eligibility, never approval."""
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1] / "data" / "offers"
LEGACY = "one-move-eval-v1"
STUDIO_SCOPE = "studio-scope-v1"
PILOT = "code-tickets-pilot-v1"
STUDIO_PROFILES = (STUDIO_SCOPE, PILOT)
IDS = (LEGACY, *STUDIO_PROFILES, "code-and-art-v1", "art-only-v1", "code-only-v1")
LABELS = {"code": "source code", "art": "original artwork", "layout": "level layout",
          "trace": "input and output trace", "chat": "redacted chat", "tickets": "redacted tickets",
          "drives": "redacted shared drive records"}
_FIELDS = {"id", "allowed_uses", "min_days", "max_days", "required_kinds", "access", "windows",
           "privacy_required", "provisional", "phrase"}
_OUTSIDE = re.compile(r"\b(?:direct catalog(?:ue)?|asset store|templates?|white label|reskin)\b", re.I)


def load(profile=None):
    """Accept a registered ID only. Do not load arbitrary paths from a queue record."""
    key = LEGACY if profile is None else profile
    if key not in IDS:
        raise ValueError("offer must be a registered profile ID from data/offers.")
    path = ROOT / (key + ".json")
    if path.is_symlink() or ROOT.is_symlink():
        raise ValueError("Use a regular offer profile inside data/offers.")
    brief = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(brief, dict) or set(brief) != _FIELDS or brief["id"] != key
            or brief["allowed_uses"] != ["evaluation"] or brief["access"] != "recipient_only"
            or type(brief["min_days"]) is not int or type(brief["max_days"]) is not int
            or not 1 <= brief["min_days"] <= brief["max_days"]
            or not isinstance(brief["required_kinds"], list) or not brief["required_kinds"]
            or not all(isinstance(k,str) and k in LABELS for k in brief["required_kinds"])
            or len(set(brief["required_kinds"])) != len(brief["required_kinds"])
            or not isinstance(brief["windows"], list) or not brief["windows"]
            or not all(type(day) is int and day > 0 for day in brief["windows"])
            or sorted(set(brief["windows"])) != brief["windows"]
            or brief["privacy_required"] is not (key != LEGACY)
            or type(brief["provisional"]) is not bool
            or not isinstance(brief["phrase"], str) or not brief["phrase"].strip()):
        raise ValueError(f"{path.name} must define a complete, limited recipient-only evaluation profile.")
    if key == PILOT and (brief["required_kinds"] != ["code", "tickets"]
                         or (brief["min_days"], brief["max_days"]) != (30, 30)):
        raise ValueError("The pilot requires exactly code and tickets for a 30-day evaluation.")
    return brief


def reviewed_ref(value):
    return (isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{3,80}", value) is not None
            and value.casefold() not in {"unknown", "pending", "replace", "todo", "placeholder", "none", "null"})


def ownership(profile):
    return ("owns_tickets", "owns_code") if profile == PILOT else (
        "owns_chat", "owns_tickets", "owns_code", "owns_drives")


def exclusion(row, profile=None):
    """Only observed exclusions apply. Unknown facts still need human confirmation."""
    key = LEGACY if profile is None else profile
    if key not in IDS:
        raise ValueError("Check the offer profile before screening candidates.")
    if key not in STUDIO_PROFILES:
        return ""
    labels = [str(row.get(k,"")).casefold().replace("_"," ").replace("-"," ").strip()
              for k in ("route","channel","source","kind","bucket","source_bucket","signal","exclusion")]
    if (any(_OUTSIDE.search(label) or label in ("catalog","catalogue") for label in labels)
            or any(row.get(k) is True for k in ("asset_store_or_template","asset_store","template",
                                                "other_studio_footage","crypto_or_token"))
            or row.get("exclusion")):
        return "Excluded for the studio records brief. Check the rights holder and product category."
    fit = row.get("fit")
    if isinstance(fit,dict):
        if any(fit.get(k) is True for k in ("asset_store_or_template","other_studio_footage","crypto_or_token")):
            return "Excluded material under the studio records brief."
        if ((type(fit.get("team_size")) is int and not 10 <= fit["team_size"] <= 500)
                or any(fit.get(k) is False for k in ("stable_team","shipped_revenue_title",
                                                      *ownership(key)))):
            return "Studio record requirements fail. Recheck team, release and control."
    return ""


def fit_points(row, profile=None):
    """Bounded research credit for a documented studio fit. Unknowns earn zero."""
    if profile not in STUDIO_PROFILES or exclusion(row, profile) or not reviewed_ref(row.get("profile_fit_ref")):
        return 0
    fit = row.get("fit")
    if not isinstance(fit,dict):
        return 0
    team = fit.get("team_size")
    return (5 * int(type(team) is int and 10 <= team <= 500)
            + 5 * sum(fit.get(k) is True for k in ("stable_team","shipped_revenue_title"))
            + 2 * sum(fit.get(k) is True for k in ownership(profile)))

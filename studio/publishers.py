"""Replay matched publisher cohorts locally. No contacts, game files or model writes."""
from collections import Counter, defaultdict
from math import comb
import re

from . import offers

OFFER = offers.LEGACY
COMPARISONS = {"source": ("catalog", "storefront"), "format": ("playable", "text"),
               "guidance": ("standard", "guided")}
WINDOW = 60  # Historical rehearsal horizon only.
MIN_PAIRS = 10
STAGES = ("reply_day", "qualified_quote_day", "signed_day", "accepted_day")
FIELDS = {"group", "match", "wave", "arm", "offer", "reviewed", "age_days", "reason", *STAGES}
UNKNOWN = {"pending", "missing", "silence", "opt_out", "open"}
BLOCKERS = {
    "authority": "Map the publisher, developer and any other party needed for a quote.",
    "code": "Check whether the routine can be separated from the engine.",
    "art": "Identify who controls the original art for this interaction.",
    "layout": "Check for a small layout from the same build.",
    "trace": "Check whether the team can reproduce one input and its expected output.",
    "scope": "Clarify the intended use with a human reviewer before another test.",
    "price": "Separate the extraction fee from the license fee in the next test.",
    "build": "Check the revision and expected replay output before discussing delivery.",
    "declined": "Preserve the refusal. Do not infer a reason or retry.",
}


def validate(row, simulated, arms, *, profile=None, assigned=True):
    fields = FIELDS if assigned else FIELDS-{"match","wave","arm"}
    if not isinstance(row, dict) or set(row) != fields or row["reviewed"] is not True:
        raise ValueError("Use only reviewed, anonymous publisher snapshots with the exact fields.")
    prefixes = ("fiction", "demo") if simulated else ("org", "pair")
    for key, prefix in zip(("group", "match"), prefixes):
        if key=="match" and not assigned:
            continue
        if not isinstance(row[key], str) or not re.fullmatch(prefix + r"-[1-9][0-9]{0,8}", row[key]):
            raise ValueError("Use distinct anonymous IDs for operator and fictional cohorts.")
    if row["offer"] != (profile or OFFER) or row["offer"] not in offers.IDS or (assigned and row["arm"] not in arms):
        raise ValueError("Keep the same offer and use only the two arms of this comparison.")
    if assigned and (type(row["wave"]) is not int or row["wave"] < 1):
        raise ValueError("Supply a positive cohort number.")
    age = row["age_days"]
    if type(age) is not int or age < 0:
        raise ValueError("Use nonnegative days observed since first contact.")
    previous = 0
    for field in STAGES:
        day = row[field]
        if day is not None and (type(day) is not int or previous is None or not previous <= day <= age):
            raise ValueError("Record reply, qualified quote, signature and acceptance in order.")
        previous = day
    reason = row["reason"]
    if not isinstance(reason, str) or reason not in UNKNOWN | set(BLOCKERS) | {"accepted"}:
        raise ValueError("Use a documented outcome code only.")
    if (reason == "accepted") != (row["accepted_day"] is not None):
        raise ValueError("Acceptance requires an explicit reviewed result after signature.")
    if reason in BLOCKERS and row["reply_day"] is None:
        raise ValueError("A confirmed blocker requires an observed response.")
    if reason == "silence" and row["reply_day"] is not None:
        raise ValueError("An observed reply cannot be silence.")
    if reason == "build" and row["signed_day"] is None:
        raise ValueError("Record a failed delivery only after a signed agreement.")


def funnel(rows):
    counts = Counter(r["reason"] for r in rows)
    return dict(companies=len(rows),
                replies=sum(r["reply_day"] is not None and r["reason"] != "opt_out" for r in rows),
                quotes_7d=sum(r["qualified_quote_day"] is not None and r["qualified_quote_day"] <= 7
                              for r in rows),
                qualified_quotes=sum(r["qualified_quote_day"] is not None for r in rows),
                signed=sum(r["signed_day"] is not None for r in rows),
                accepted=counts["accepted"],
                reasons=dict(sorted(counts.items())))


def snapshot(row, cutoff):
    """Censor future milestones. An unfinished observation is never a rejection."""
    if type(cutoff) is not int or cutoff < 0:
        raise ValueError("Use a nonnegative calendar cutoff.")
    record = dict(row,age_days=min(row["age_days"],cutoff))
    for key in STAGES:
        if row[key] is not None and row[key] > cutoff:
            record[key] = None
    if row["age_days"] > cutoff and record["accepted_day"] is None:
        record["reason"] = "open"
    return record


def compare(pairs, arms, window=WINDOW):
    """Count matched wins. Missing outcomes never become negative labels."""
    wins = dict.fromkeys(arms, 0)
    unknown = ties = 0
    for pair in pairs.values():
        if len(pair) != 2 or any(r["age_days"] < window or r["reason"] in UNKNOWN for r in pair.values()):
            unknown += 1
            continue
        won = [arm for arm, r in pair.items() if r["reason"] == "accepted"]
        if len(won) == 1:
            wins[won[0]] += 1
        else:
            ties += 1
    # Two-sided exact sign test on observed, non-tied pairs. Separate sensitivity
    # check requires the lead to survive even if every unknown favors the other side.
    n = sum(wins.values())
    low = min(wins.values())
    p = min(1.0, 2 * sum(comb(n, i) for i in range(low + 1)) / 2**n)
    leader = max(wins, key=wins.get) if n - 2 * low > unknown else None
    return dict(wins=wins, ties=ties, unresolved=unknown, complete=n + ties,
                leader=leader, sign_p=p)


def replay(rows, *, simulated=False, comparison="source", profile=None, cutoff=None):
    """Use each finished wave once, in order. Suggestions only affect research planning."""
    if type(simulated) is not bool or not isinstance(rows, list):
        raise ValueError("Expected a list of publisher observations.")
    arms = COMPARISONS[comparison]
    windows = offers.load(profile)["windows"]
    if cutoff is not None and cutoff not in windows:
        raise ValueError("Select a configured offer observation window.")
    window = cutoff or (WINDOW if simulated else windows[0])
    companies = {}
    waves = defaultdict(lambda: defaultdict(dict))
    pair_waves = {}
    for row in rows:
        validate(row, simulated, arms, profile=profile)
        if cutoff is not None:
            row = snapshot(row,cutoff)
        group, match, wave = row["group"], row["match"], row["wave"]
        if group in companies:
            if companies[group] != row:
                raise ValueError("One snapshot per contracting company across the entire comparison.")
            continue
        companies[group] = row
        pair = waves[wave][match]
        if pair_waves.setdefault(match, wave) != wave or row["arm"] in pair:
            raise ValueError("Each match needs one distinct company per arm in the same wave.")
        pair[row["arm"]] = row

    history = []
    active, candidate = "balanced", None
    for wave in sorted(waves):
        pairs = waves[wave]
        stats = compare(pairs, arms, window)
        leader = stats["leader"]
        open_wave = any(len(pair) != 2 or any(r["age_days"] < window for r in pair.values())
                        for pair in pairs.values())
        if open_wave:
            if wave != max(waves):
                raise ValueError("Finish matching and observing earlier cohorts before the next wave.")
            decision = f"wait for pairs and day {window}"
        elif stats["complete"] < MIN_PAIRS or not leader:
            decision = "return to balance" if active != "balanced" else "insufficient evidence"
            active, candidate = "balanced", None
        elif leader == active:
            decision = "retain research preference"
        elif leader == candidate:
            if stats["sign_p"] <= .05:
                active, decision = candidate, "confirm research preference"
            else:
                decision = "reject weak confirmation"
            candidate = None
        else:
            decision = "propose" if active == "balanced" else "return to balance and propose"
            active, candidate = "balanced", leader
        history.append(dict(wave=wave, **stats, decision=decision, candidate=candidate, research=active))

    totals = {arm: funnel([r for r in companies.values() if r["arm"] == arm]) for arm in arms}
    failures = Counter(r["reason"] for r in companies.values() if r["reason"] in BLOCKERS)
    checks = [dict(reason=k, companies=failures[k], next_check=BLOCKERS[k])
              for k in sorted(failures, key=lambda k: (-failures[k], k))]
    return dict(mode="Synthetic rehearsal" if simulated else "Reviewed local observations",
                offer=profile or OFFER, comparison=comparison, window_days=window, duplicates=len(rows) - len(companies),
                by_arm=totals, history=history, research=active, blockers=checks)


def advisory(rows, *, comparison="source"):
    """Unlinked operator snapshots are reports only, regardless of a claimed win."""
    report = replay(rows,comparison=comparison)
    report.update(mode="Reviewed local observations · asserted only", evidence_level="asserted",
                  research="balanced", automatic_activation=False, history=[])
    for totals in report["by_arm"].values():
        totals["asserted_acceptances"] = totals["accepted"]
        totals["accepted"] = 0
        if "accepted" in totals["reasons"]:
            totals["reasons"]["asserted_acceptance"] = totals["reasons"].pop("accepted")
    return report


def rehearsal(comparison="source"):
    """Deliberately exercise misleading early quotes, confirmation and reversal."""
    common = [(1, "accepted", "accepted"), (2, "price", "declined"), (1, "silence", "authority"),
              (1, "price", "price"), (2, "build", "art"), (1, "declined", "code")]
    waves = [
        [*common, (7, "build", "accepted"), (1, "price", "accepted")],
        [*common, (8, "price", "accepted")],
        [*common, (2, "art", "accepted"), (2, "accepted", "art"), (4, "build", "declined")],
        [(1, "pending", "pending")],
    ]
    if comparison == "format":
        # More replies to the playable brief, but no additional accepted packages.
        waves = [[(2, "accepted", "accepted"), (1, "accepted", "art"), (1, "build", "accepted"),
                  (4, "price", "declined"), (2, "trace", "code"), (2, "art", "silence")]]
    rows = []
    for wave, cases in enumerate(waves, 1):
        for count, left, right in cases:
            for _ in range(count):
                match = f"demo-{len(rows)//2 + 1}"
                for arm, reason in zip(COMPARISONS[comparison], (left, right)):
                    stages = (None, None, None, None)
                    if reason in BLOCKERS or reason == "accepted":
                        stages = (2, 5 if reason in ("accepted", "price", "build") else None,
                                  18 if reason in ("accepted", "build") else None,
                                  33 if reason == "accepted" else None)
                    rows.append(dict(group=f"fiction-{len(rows)+1}", match=match, wave=wave,
                                     offer=OFFER, reviewed=True, arm=arm, reason=reason,
                                     age_days=3 if reason == "pending" else WINDOW,
                                     **dict(zip(STAGES, stages))))
    return rows


def summary(report):
    left, right = COMPARISONS[report["comparison"]]
    lines = [report["mode"] + " | One move | Research only",
             "Arm          Companies   Replies   Quotes by day 7   All qualified   Signed   Accepted"]
    for name, f in report["by_arm"].items():
        lines.append(f"{name:<12} {f['companies']:9} {f['replies']:9} {f['quotes_7d']:17}"
                     f" {f['qualified_quotes']:15} {f['signed']:8} {f['accepted']:10}")
    if report.get("evidence_level")=="asserted":
        lines.append("Unverified acceptance claims · "+" · ".join(
            f"{name} {f['asserted_acceptances']}" for name,f in report["by_arm"].items()))
        lines.append("Use checked case receipts and final human review for learning credit.")
    else:
        lines.append(f"Matched wins by accepted package, {left} / {right}")
    for h in report["history"]:
        w = h["wins"]
        lines.append(f"Wave {h['wave']}   {w[left]} / {w[right]}   {h['ties']} ties   "
                     f"{h['unresolved']} unresolved   {h['decision']}   "
                     f"({h['candidate'] or h['research']})")
    lines.append("Research preference for human review · " + report["research"])
    for item in report["blockers"][:3]:
        lines.append(f"{item['companies']} × {item['reason']} · {item['next_check']}")
    return "\n".join(lines)

"""Rank one company at a time. The original priority and all routing checks remain visible."""
import re
from .. import deals

VERSION = "target-1"
# Relative weights inside a bounded 35% reranking component. These are test hypotheses.
FIT = {
    "proof": {"trace": .60, "art": .20, "code": .20},
    "adoption": {"trace": .4, "code": .4, "evidence": .2},
    "budget": {"licensing": .55, "catalog": .45},
    "timing": {"catalog": .45, "trace": .35, "evidence": .2},
    "isolation": {"art": .35, "code": .35, "trace": .3},
    "authority": {"licensing": .6, "independent": .4},
    "scope": {"licensing": .7, "evidence": .3},
    "security": {"evidence": .6, "licensing": .4},
}


def score(base, features, trace, topic):
    if not topic:
        return base
    fit = sum(weight * (trace if field == "trace" else features[field])
              for field, weight in FIT[topic].items())
    return round(.65 * base + 35 * fit, 2)


def rerank(rows, topic):
    for row in rows:
        # A cited mention is strictly a research lead. Never infer access or rights.
        cited = deals._links(row)
        labels = [s["label"] for s in row.get("sources", []) if isinstance(s, dict)
                  and isinstance(s.get("label"), str) and s.get("url") in cited]
        trace = any(re.search(r"\b(replays?|traces?|regression|expected frames?)\b", text, re.I)
                    and not re.search(r"\b(no|without|unavailable|missing|not)\b", text, re.I) for text in labels)
        row["base_priority"] = row["priority_score"]
        row["trace_mention"] = trace
        row["priority_score"] = score(row["base_priority"], row["features"], trace, topic)
        row["rationale"] += " Call hypothesis applied to research priority only."
    return sorted(rows, key=lambda r: (-r["priority_score"], r["studio"].casefold()))


def expanded(rows, topic, action):
    from . import choices, signals
    for row in rows:
        base = row["priority_score"]
        support = signals.company_fit(row, topic)
        score = signals.mix(base/100, support, choices.LEVELS[action])
        row.update(base_priority=base, evidence_support=support, research_only=True,
                   priority_score=round(100 * score, 6))
    return sorted(rows, key=lambda r: (-r["priority_score"], -r["base_priority"], r["studio"].casefold()))

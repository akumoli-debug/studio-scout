"""Reduce a coach snapshot to reviewed, aggregate hypotheses. No buyer becomes a publisher label."""
from dataclasses import dataclass

from ..battlecards import CARDS
from ..coach import WAVES, STRATEGIES


@dataclass(frozen=True)
class Signal:
    topic: str
    blocked: int
    cleared: int
    pending: int


@dataclass(frozen=True)
class Context:
    growth: Signal | None
    publisher: Signal | None
    simulated: bool

    @property
    def focus(self):
        return self.growth.topic if self.growth else None

    @property
    def obstacle(self):
        return self.publisher.topic if self.publisher else None


def _leading(group):
    """Only a human-confirmed blocker can propose a change. Ties favor more reviewed evidence."""
    if type(group["companies"]) is not int or not 0 <= group["companies"] <= 10**7:
        raise ValueError("Invalid company total.")
    seen, signals = set(), []
    for card in group["cards"]:
        key, count, totals = card["topic"], card["companies"], card["outcomes"]
        if key in seen or key not in {*CARDS, "other"}:
            raise ValueError("Unknown or duplicate coach topic.")
        seen.add(key)
        if (type(count) is not int or not 1 <= count <= group["companies"]
                or type(card["unreviewed"]) is not int or card["unreviewed"] < 0
                or set(totals) != {"cleared", "blocked", "pending"}):
            raise ValueError("Invalid reviewed outcome counts.")
        for result, num in totals.items():
            cells = [card["scores"][s][w][result] for s in STRATEGIES for w in WAVES]
            if (type(num) is not int or any(type(n) is not int or n < 0 for n in cells)
                    or sum(cells) != num):
                raise ValueError("Coaching totals disagree with the reviewed responses.")
        if sum(totals.values()) + card["unreviewed"] != count:
            raise ValueError("One reviewed result per company and topic.")
        if key != "other" and totals["blocked"]:
            signals.append(Signal(key, **totals))
    return min(signals, key=lambda s: (-s.blocked, -s.cleared, s.topic), default=None)


def extract(report, *, simulated):
    if type(simulated) is not bool or report.get("namespace") != ("simulation" if simulated else "operator"):
        raise ValueError("Do not mix synthetic and operator coaching reports.")
    motions = report["motions"]
    return Context(_leading(motions["growth"]), _leading(motions["publisher"]), simulated)


def aggregate(report):
    """Allow only reviewed topics and counts into an operator case."""
    extract(report,simulated=False)
    motions={}
    for name in ("growth","publisher"):
        source=report["motions"][name]
        cards=[]
        for row in source["cards"]:
            card={k:row[k] for k in ("topic","companies","unreviewed","outcomes")}
            card["scores"]={s:{wave:{key:row["scores"][s][wave][key] for key in card["outcomes"]}
                               for wave in WAVES} for s in STRATEGIES}
            cards.append(card)
        motions[name]=dict(companies=source["companies"],cards=cards)
    return dict(namespace="operator",motions=motions)

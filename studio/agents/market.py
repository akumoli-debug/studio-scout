"""Invented 60-day invitation cohorts. Outcome draws see decisions, never agent or arm IDs."""
from dataclasses import dataclass
import random

from .. import deals, learning, pipeline, publishers
from . import targeting
from .coordinator import Guidance

ROLES = ("Studio founder", "Technical producer", "Business lead")
# P(exportable | trace cited), P(exportable | no citation), P(wants a demonstration),
# P(wants a metadata question), P(no observed answer by day 60).
MARKETS = {
    "aligned": (.84, .24, .80, .76, .01),
    "unrelated": (.54, .54, .50, .50, .01),
    "reversed": (.24, .84, .20, .24, .01),
    "sparse": (.84, .24, .80, .76, .25),
}


def example(role=ROLES[1], replay_first=False):
    """Two permissible evidence pairs about the same game. Synthetic, invited context only."""
    row = dict(id="demo-brief", studio="Bay Table", game="Tide Marker", domain="bay.example",
               person="Quinn", job_title=role, topic="docking", ask="one docking routine and matching ferry art",
               identity_verified=True, do_not_contact=False, partner_opt_in=True, repo="fiction/bay",
               github_login="fictional", commits=[], transcript=[])
    pairs = [
        ("Tune ferry docking turns near the lighthouse", "We adjusted ferry docking turns near the lighthouse."),
        ("Check ferry docking replay at the pier", "We compare the ferry docking replay with the expected frame."),
    ]
    for i, (left, right) in enumerate(reversed(pairs) if replay_first else pairs):
        tag = str(i+1) * 8
        row["commits"].append(dict(id=tag, text=left, author="fictional",
                                   url="https://github.com/fiction/bay/commit/" + tag))
        row["transcript"].append(dict(id="cue-" + tag, text=right, author="Quinn",
                                      url="https://bay.example/episode/" + tag))
    return row


def language(model, context):
    """Cache real pipeline choices for the six possible fictional evidence and role combinations."""
    if not context.simulated:
        raise ValueError("The simulated market cannot use operator calls.")
    result = {}
    for role in ROLES:
        for first in (True, False):
            row = example(role, first)
            for pair in (False, True):
                for ask in (False, True):
                    names = frozenset(n for n, on in (("evidence", pair), ("approach", ask)) if on)
                    draft = pipeline.research(row, model, guidance=Guidance(context, names))
                    if draft["status"] != "draft":
                        raise ValueError("Fictional example failed the draft gates.")
                    question = next(line for line in draft["body"].splitlines() if "?" in line)
                    result[role, first, pair, ask] = dict(
                        demo=all("replay" in e["text"] for e in draft["evidence"]),
                        metadata=any(word in question.lower() for word in ("ticket", "frame", "inventory", "metadata")),
                        style=draft["style"], question=question,
                        sources=[e["text"] for e in draft["evidence"]])
    return result


@dataclass(frozen=True)
class Prospect:
    features: dict
    trace: bool
    role: str
    first: bool
    draws: tuple


def shortlist(seed, phase, index):
    # A decision always costs one research slot. Four pre-eligible companies compete for it.
    rng = random.Random(f"publisher-v1/{seed}/{phase}/{index}")
    options = []
    for _ in range(4):
        x = {key: float(rng.random() < .55) for key in deals.WEIGHTS}
        x["contact"] = 1.0  # fictional invited pool, never a learned contact gate
        options.append(Prospect(x, rng.random() < .50, rng.choice(ROLES),
                                rng.random() < .5, tuple(rng.random() for _ in range(9))))
    return options


def scores(pool, model, context):
    config = {k: v for k, v in model["lead"].items() if k in deals.WEIGHTS}
    scoring = {**deals.WEIGHTS, **config} if any(config.values()) else deals.WEIGHTS
    standard = [deals.priority(p.features, scoring)[0] for p in pool]
    guided = [targeting.score(s, p.features, p.trace, context.focus) for s, p in zip(standard, pool)]
    return tuple(max(range(len(pool)), key=rank.__getitem__) for rank in (standard, guided))


def decide(pool, ranks, words, enabled):
    p = pool[ranks["targeting" in enabled]]
    message = words[p.role, p.first, "evidence" in enabled, "approach" in enabled]
    return p, message


def outcome(p, message, market):
    """A synthetic draw represents a historical human decision. This never clears real rights."""
    cited, uncited, demo, metadata, missing = MARKETS[market]
    export, need_demo, need_meta, reply, quote, sign, build, rights, speed = p.draws
    ready = export < (cited if p.trace else uncited)
    example_fit = (need_demo < demo) == message["demo"]
    ask_fit = (need_meta < metadata) == message["metadata"]
    f = p.features
    prefers = dict(zip(ROLES, ("handoff", "scope", "budget")))[p.role]
    role_fit = not message["metadata"] and message["style"] == prefers
    quote_rate = (.06 + .12*f["art"] + .13*f["code"] + .10*f["licensing"] + .12*ready
                  + .22*example_fit + .17*ask_fit + .04*role_fit)
    stages = [None] * 4
    if reply < missing:
        reason = "silence"
    else:
        stages[0] = 2
        reason = "declined"
        if quote < quote_rate:
            stages[1] = 5 if speed < .7 else 14
            reason = "authority" if rights >= .90 else "price"
            if rights < .90 and sign < .62 + .12*f["licensing"] + .08*ask_fit:
                stages[2] = 23
                reason = "build"
                if build < (.90 if ready else .10):
                    stages[3] = 44
                    reason = "accepted"
    return dict(reason=reason, **dict(zip(publishers.STAGES, stages)))


def observed(number, match, wave, arm, result):
    return dict(group=f"fiction-{number}", match=f"demo-{match}", wave=wave, arm=arm,
                reviewed=True, age_days=publishers.WINDOW, offer=publishers.OFFER, **result)

"""Delayed, balanced exploration with a separate confirmation wave for each choice."""
from collections import Counter
from dataclasses import asdict, dataclass, field
from random import Random

from .growth_calls import BUYER, STUDIO, MENU, SEGMENTS, BUNDLES, CONTROL, Profile, dialogue
from .growth_market import HORIZON, adapt, simulate, situation

CONTEXTS = {"route":SEGMENTS, "question":{k:v[0] for k,v in BUYER.items()},
            "offer":{k:v[0] for k,v in STUDIO.items()}}
FLOOR = 100
COHORT_DAYS = 30
WAVE = 12
BLOCKS = 128
SHADOW_SIZE = 160


@dataclass
class Policy:
    routes: dict = field(default_factory=dict)
    questions: dict = field(default_factory=dict)
    offers: dict = field(default_factory=dict)

    def route(self, profile):
        return self.routes.get(profile.segment, CONTROL.route)

    def question(self, buyer_need):
        return self.questions.get(buyer_need, CONTROL.question)

    def offer(self, studio_concern):
        return self.offers.get(studio_concern, CONTROL.offer)


@dataclass
class Evidence:
    exposed: Counter = field(default_factory=Counter)
    accepted: Counter = field(default_factory=Counter)
    unresolved: Counter = field(default_factory=Counter)

    def record(self, opportunity, arm, path):
        if path.reason == "manual_outreach_hold":
            return
        # Denominators measure yield per assigned opportunity. No response or
        # pending at the horizon remains unobserved, never an individual refusal.
        keys = [arm, ("route",opportunity.profile.segment,arm.route)]
        if path.days and path.days[0] <= HORIZON:
            context = dialogue(opportunity.buyer,opportunity.blocker)
            keys.extend([("question",context.focus,arm.question),("offer",context.obstacle,arm.offer)])
        self.exposed.update(keys)
        if path.accepted():
            self.accepted.update(keys)
        elif path.end > HORIZON or not path.days:
            self.unresolved.update(keys)

    def merge(self, batch):
        for attr in ("exposed","accepted","unresolved"):
            getattr(self,attr).update(getattr(batch,attr))

    def rate(self,key):
        return self.accepted[key]/self.exposed[key] if self.exposed[key] else 0

    def describe(self,key):
        return dict(exposed=self.exposed[key],accepted=self.accepted[key],unresolved=self.unresolved[key])

    def best(self, keys, base, confirmation=None):
        if any(self.exposed[k]<FLOOR for k in keys):
            return base
        top = max(self.rate(k) for k in keys)
        leaders = [k for k in keys if self.rate(k)==top]
        if len(leaders)!=1:
            return base
        selected = leaders[0]
        if confirmation is not None:
            if (min(confirmation.exposed[selected],confirmation.exposed[base]) < FLOOR
                    or confirmation.rate(selected) <= confirmation.rate(base)):
                return base
        return selected


def select(first, second=None):
    """Choose one global bundle and separate decisions using only their own context."""
    policy = Policy()
    fixed = first.best(BUNDLES, CONTROL, second)
    table = []
    for kind, contexts in CONTEXTS.items():
        for context, label in contexts.items():
            options = [(kind,context,k) for k in sorted(MENU[kind])]
            default = (kind,context,getattr(CONTROL,kind))
            key = first.best(options,default,second)
            getattr(policy,kind+"s")[context] = key[-1]
            table.append({**dict.fromkeys(MENU),kind:key[-1],"context":kind.title()+" · "+label,
                          "support":first.exposed[key]+(second.exposed[key] if second is not None else 0)})
    return fixed, policy, table


def invented(rng):
    profile = Profile(rng.choice(sorted(SEGMENTS)),rng.random()<.55,rng.random()<.55)
    return situation(rng,profile,7*rng.randrange(5))


def details(data):
    return dict(fixed=[dict(**asdict(k), **data.describe(k)) for k in BUNDLES],
                decisions=[dict(agent=kind,context=ctx,action=k,**data.describe((kind,ctx,k)))
                           for kind,contexts in CONTEXTS.items() for ctx in contexts for k in MENU[kind]])


def train(seed=41, blocks=BLOCKS, wave=WAVE, market="base"):
    """Use only assigned actions for updates. Frozen test rows are never an argument."""
    if not (type(blocks) is int and 1 <= blocks <= 512 and type(wave) is int and 1 <= wave <= 36):
        raise ValueError("Use 1–512 complete blocks and 1–36 cohorts per wave.")
    pending, trace, evidence = [], [], [Evidence(),Evidence()]
    lag = HORIZON//COHORT_DAYS
    for batch_i in range(2*wave + lag):
        if batch_i >= lag:
            wave_id, result = pending.pop(0)
            evidence[wave_id].merge(result)
        fixed, policy, _ = select(evidence[0], evidence[1] if batch_i >= wave+lag else None)
        record = dict(day=batch_i*COHORT_DAYS,matured_batches=max(0,batch_i-lag+1),
                      fixed=asdict(fixed),policy=asdict(policy))
        if batch_i < 2*wave:
            rng = Random(f"calls/assign/{seed}/{batch_i}")
            samples = Random(f"calls/invent/{seed}/{batch_i}")
            batch = Evidence()
            for _ in range(blocks):
                shuffled = list(BUNDLES)
                rng.shuffle(shuffled)
                for arm in shuffled:
                    case = invented(samples)
                    batch.record(case,arm,simulate(case,arm,market))
            pending.append((batch_i//wave,batch))
            # Execute the current learned choices on a separate synthetic stream.
            # Its eventual outcomes are diagnostics only and never influence learning.
            checks = Random(f"calls/shadow/{seed}/{batch_i}")
            outcomes = Counter(control=0,fixed=0,learned=0)
            for _ in range(SHADOW_SIZE):
                s = invented(checks)
                for name,a in (("control",CONTROL),("fixed",fixed),("learned",adapt(policy,s))):
                    outcomes[name] += int(simulate(s,a,market).accepted())
            record["shadow"] = dict(runs=SHADOW_SIZE,available_day=record["day"]+HORIZON,**outcomes)
        trace.append(record)
    fixed, policy, table = select(*evidence)
    log = dict(namespace="simulation",synthetic=True,seed=seed,market=market,blocks=blocks,wave=wave,
               assigned=2*wave*blocks*len(BUNDLES), maturity_days=HORIZON,
               exposure_floor=FLOOR,history=trace,exploration=details(evidence[0]),
               confirmation=details(evidence[1]))
    return fixed, policy, table, log


def small_trial(seed, n):
    """What could a single fictional cohort establish with one assignment per company?"""
    rng = Random(f"calls/tiny/{seed}")
    arms = list(BUNDLES)
    rng.shuffle(arms)
    info = Evidence()
    paths = []
    for arm in arms[:n]:
        s = invented(rng)
        path = simulate(s,arm)
        paths.append(path)
        info.record(s,arm,path)
    fixed, policy, _ = select(info)
    return dict(assigned=len(paths), arms_unassigned=len(arms)-len(paths),
                calls=sum(bool(p.days) for p in paths),
                accepted=sum(p.accepted() for p in paths),
                changes=sum(a != getattr(CONTROL,key) for key in MENU
                            for a in getattr(policy,key+"s").values()),
                fixed=asdict(fixed),confirmation_available=False)

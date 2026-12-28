"""Train on synthetic full-factorial replays. Freeze each choice on a second, independent wave."""
from .commercial_calls import ARMS, AXES, CONTROL, OPTIONS, arm_dict, contexts, starting_policy
from .commercial_market import WORLDS, decide


def screen(batches,arm):
    empty=wins=units=minutes=0
    for batch in batches:
        hits=0
        for c in batch.calls:
            result=decide(c,arm,WORLDS["base"])
            hits+=result.path.accepted(365)
            units+=result.units
            minutes+=result.minutes
        wins+=hits
        empty+=hits==0
    return dict(**arm_dict(arm),empty=empty,accepted=wins,units=units,variable_minutes=minutes)


def _score(calls,axis,option):
    arm=list(CONTROL)
    arm[axis]=option
    results=[decide(c,arm,WORLDS["base"]) for c in calls]
    return dict(option=option,accepted=sum(r.path.accepted(365) for r in results),
                units=sum(r.units for r in results),minutes=sum(r.minutes for r in results))


def train(discovery,confirmation):
    # Global fixed benchmark optimizes empty cohorts. Context agents see only the
    # corresponding stated concern or buyer need and maximize accepted packages.
    grid=[screen(discovery,arm) for arm in ARMS]
    grid.sort(key=lambda r:(r["empty"],-r["accepted"],r["units"],r["variable_minutes"]))
    first=tuple(grid[0][axis] for axis in AXES)
    initial,trial=(screen(confirmation,arm) for arm in (CONTROL,first))
    keep=trial["empty"]<initial["empty"] and trial["accepted"]>initial["accepted"]
    fixed=first if keep else CONTROL
    log=dict(confirmation=dict(candidate=trial,control=initial,kept=keep),agents=[])
    policy=starting_policy()
    for i,axis in enumerate(AXES):
        for context in contexts(axis):
            def segment(batches):
                return [c for b in batches for c in b.calls if (c.need if axis=="price" else c.obstacle)==context]
            before,after=segment(discovery),segment(confirmation)
            ladder=[_score(before,i,option) for option in OPTIONS[i]]
            top=min(ladder,key=lambda r:(-r["accepted"],r["units"],r["minutes"]))
            reference=_score(after,i,CONTROL[i])
            repeat=_score(after,i,top["option"])
            baseline=next(row for row in ladder if row["option"]==CONTROL[i])
            if (min(len(before),len(after))>=40 and top["accepted"]>baseline["accepted"]
                    and repeat["accepted"]>reference["accepted"]):
                policy[axis][context]=top["option"]
            log["agents"].append(dict(axis=axis,context=context,training_n=len(before),confirmation_n=len(after),
                                      discovery=ladder,repeat=repeat,control=reference,choice=policy[axis][context]))
    return fixed,policy,grid,log

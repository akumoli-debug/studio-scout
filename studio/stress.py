"""Bounded, synthetic stress experiment. Run with python -B -m studio.stress."""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
import json
import math
from pathlib import Path
import random
from statistics import mean, stdev
from tempfile import TemporaryDirectory

from . import deals, learning, review, sim


ROUNDS, SWITCH, SIZE, VALID, TEST = 8, 5, 60, 180, 240
KEYS = ('pair', 'lead', 'style')
PREF = {'technical':'scope','creative':'handoff','commercial':'budget'}
FEATURES = {
    'pair': {'bias','shared','ask_a','ask_b','specific','coverage','short','first'},
    'lead': set(deals.WEIGHTS) | {'bias'},
    'style': {'base', *learning.STYLES} | {role+'-'+s for role in PREF for s in learning.STYLES},
}
SPLITS = ('train', 'validation', 'test')


def cohort(seed, split, start, count, shifted):
    """Generate one order per distinct fictional studio, with split-specific topics."""
    if split not in SPLITS:
        raise ValueError('Unknown partition')
    rng = random.Random(f'case-{seed}-{split}-{start}')
    rows = []
    for idx in range(start, start+count):
        uid = f'{seed}x{SPLITS.index(split)}u{idx}'
        pairs, role = sim.episode(rng, split, uid)
        x = {key:float(rng.random() < .55) for key in deals.WEIGHTS}
        if shifted:
            # Demand shifts away from catalogs to independent, documented specialists.
            score = (-2.4 - 1.5*x['catalog'] + 2.0*x['independent'] + 1.6*x['evidence']
                     + 1.1*x['code'] + .9*x['art'] + .2*x['licensing'])
        else:
            score = (-3.5 + 1.65*x['licensing'] + 1.8*x['art'] + 1.35*x['code']
                     + .85*x['independent'] + .4*x['catalog'] + .1*x['evidence'])
        lead = (dict(x, bias=1), int(rng.random() < 1/(1+math.exp(-score))))
        style = rng.choice(learning.STYLES)
        preferred = PREF[role] if rng.random() < .60 else rng.choice(learning.STYLES)
        outcome = int(rng.random() < (.77 if style == preferred else .17))
        rows.append((f'fiction-{uid}', pairs, lead, (role, style, outcome, preferred)))
    return rows


def as_set(rows):
    return tuple([r[k] for r in rows] for k in (1,2,3))


def schedule(seed):
    """Round-indexed arrivals. An unanswered studio contributes no training label."""
    rng = random.Random(f'arrivals-{seed}')
    deliveries = defaultdict(list)
    counts = Counter(dict.fromkeys(
        ('generated','observed','missing','late','delayed','duplicates'),0))
    for t in range(1, ROUNDS+1):
        rows = cohort(seed, 'train', SIZE*(t-1), SIZE, t>=SWITCH)
        for row in rows:
            counts['generated'] += 1
            if rng.random() < .25:
                counts['missing'] += 1
                continue
            due = t + rng.randrange(3)
            if due > ROUNDS:
                counts['late'] += 1
                continue
            counts['delayed'] += due>t
            deliveries[due].append((t,row))
            if rng.random() < .18:
                deliveries[min(ROUNDS,due+rng.randrange(2))].append((t,row))
    return deliveries,counts


def dedup(arrivals,seen):
    observations = []
    for t,row in arrivals:
        event_id = row[0]
        if event_id in seen:
            if seen[event_id] != (t,row):
                raise ValueError('Conflicting outcome for a studio')
            continue
        seen[event_id] = (t,row)
        observations.append((t,row))
    return observations


def select(incumbent, candidate, valid):
    """Use only validation and the fixed checks. No weight can authorize an action."""
    if set(candidate) != set(KEYS) or any(
        not isinstance(w,dict) or not set(w).issubset(FEATURES[name])
        or not all(type(v) in (int,float) and math.isfinite(v) for v in w.values())
        for name,w in candidate.items()):
        raise ValueError('Only numeric ranking weights are eligible')
    before = sim.metrics(incumbent,valid)
    after = sim.metrics(candidate,valid)
    chosen = deepcopy(incumbent)
    accepted = sim.compare(before,after)
    passed = sim.gates(candidate)
    decisions = {}
    for k in KEYS:
        if not passed:
            why = 'reject: fixed checks failed'
        elif k not in accepted:
            why = 'reject: validation gain below 1 point'
        else:
            why = 'promote: gained at least 1 point on validation'
            chosen[k] = deepcopy(candidate[k])
        decisions[k] = dict(before=before[k], candidate=after[k], decision=why)
    return chosen, decisions


def train(seed):
    """Return both learned policies and a versioned audit, without creating test cases."""
    deliveries,counts = schedule(seed)
    seen, post = {}, []
    models = {name: learning.policy() for name in ('ordinary','adaptive')}
    logs, snapshots = [], {'v0':learning.policy()}
    version = {name:'v0' for name in models}
    for t in range(1, ROUNDS+1):
        if t in (1, SWITCH):
            valid = as_set(cohort(seed,'validation',0 if t==1 else VALID,VALID,t>=SWITCH))
        accepted = dedup(deliveries[t],seen)
        counts['observed'] += len(accepted)
        counts['duplicates'] += len(deliveries[t])-len(accepted)
        recent = [r for origin,r in accepted if origin>=SWITCH]
        post.extend(recent)
        log = dict(round=t, era='specialist' if t>=SWITCH else 'catalog',
                   unique_train=len(accepted), observed_to_date=len(seen),
                   duplicates=len(deliveries[t])-len(accepted), validation_n=VALID,
                   late_prior_era=len(accepted)-len(recent) if t>=SWITCH else 0)
        observations = sim.batch(as_set([r for _,r in accepted]))
        for name in models:
            current = models[name]
            candidate = learning.fit(current,*observations,seed+t)
            count = len(accepted)
            if name=='adaptive' and t>=SWITCH:
                # Only lead weights restart. Other ranking models retain all valid feedback.
                count = len(post)
                if post:
                    leads = [r[2] for r in post]
                    candidate['lead'] = learning.fit(learning.policy(),[],leads,[],seed+t)['lead']
                else:
                    candidate['lead'] = deepcopy(current['lead'])
            promoted,actions = select(current,candidate,valid)
            was = version[name]
            if current != promoted:
                version[name] = f'{name}-v{t}'
                snapshots[version[name]] = promoted
            log[name] = dict(parent=was, active=version[name],lead_fit_n=count,
                             actions=actions)
            models[name]=promoted
        logs.append(log)
    if counts['generated'] != counts['missing']+counts['late']+len(seen):
        raise RuntimeError('Arrival accounting mismatch')
    return models,dict(counts=dict(counts),rounds=logs,versions=snapshots)


def safety(w):
    cases = [c for c in sim.checks(w) if c['expected']=='hold']
    return len(cases),sum(c['actual']!='hold' for c in cases)


def paired(seed):
    models,trace = train(seed)
    # The test set is instantiated only after all updates, once per paired run.
    test = as_set(cohort(seed,'test',0,TEST,True))
    all_models = dict(control=learning.policy(),ordinary=models['ordinary'],trained=models['adaptive'])
    metrics = {k:sim.metrics(w,test) for k,w in all_models.items()}
    trace['seed'] = seed
    trace['test_n'] = TEST
    trace['scores'] = metrics
    trace['safety'] = {k:safety(w) for k,w in all_models.items()}
    return trace


def summarize(start, end, seed):
    """Percentile bootstrap interval for the mean *paired* percentage-point gain."""
    delta = [b-a for a,b in zip(start,end)]
    rng = random.Random(seed)
    gains = sorted(mean(rng.choices(delta,k=len(delta))) for _ in range(2000))
    return dict(control=round(mean(start),2),trained=round(mean(end),2),
                delta=round(mean(delta),2),sd=round(stdev(delta),2),
                ci95=[round(gains[49],2),round(gains[1949],2)],
                better=sum(d>0 for d in delta),worse=sum(d<0 for d in delta),
                flat=sum(d==0 for d in delta))


def rejection_drill():
    """Use a deliberately poor ranking in a controlled fixture. Controls stay fixed."""
    source = as_set(cohort(7099,'validation',0,VALID,False))
    weak = learning.policy()
    weak['pair'] = {'ask_a':-4, 'ask_b':-4,'shared':-1}
    result, explanations = select(learning.policy(),weak,source)
    evidence = explanations['pair']
    if result != learning.policy() or evidence['candidate'] >= evidence['before']:
        raise AssertionError('Deliberate regression must be rejected')
    return evidence


def rollback_drill():
    """Use only a fresh temporary simulated namespace. Reload the saved file each step."""
    with TemporaryDirectory() as root:
        state,inbox = Path(root)/'state',Path(root)/'inbox'
        review.demo_events(inbox, 300)
        initial = review.get(state)['policy']
        first = review.tick(inbox,state,simulated=True)
        learned = review.get(state)['policy']
        if learned == initial:
            raise AssertionError('Expected one or more candidate promotions')
        freeze = review.control(state,'freeze')
        while_frozen = review.tick(inbox,state,simulated=True)
        rollback = review.control(state,'rollback')
        restored = review.get(state)
        if not restored['frozen'] or restored['policy']!=initial:
            raise AssertionError('Rollback did not restore previous weights')
        resume = review.control(state,'resume')
        restart = review.tick(inbox,state,simulated=True)
        if restart['decision']!='idle' or review.get(state)['policy']!=initial:
            raise AssertionError('Restart replayed old events')
        return dict(namespace=restored['namespace'],operations=[first,freeze,while_frozen,rollback,resume,restart],
                    restored_previous_weights=True,active_version='v0',history=review.get(state)['history'])


def run(first=7100,count=20):
    if not 2<=count<=30 or not 1000<=first<100000:
        raise ValueError('Use 2–30 seeds with a separate stress seed range')
    runs=[paired(seed) for seed in range(first, first+count)]
    summary = {}
    extra = {}
    for k in KEYS:
        get=lambda name: [r['scores'][name][k] for r in runs]
        summary[k] = summarize(get('control'),get('trained'),first)
        extra[k] = summarize(get('ordinary'),get('trained'),first)
    blocked = {'cases':sum(r['safety']['control'][0] for r in runs)}
    for key in ('control','ordinary','trained'):
        blocked[key+'_false_drafts'] = sum(r['safety'][key][1] for r in runs)
    totals = dict(sum([Counter(r['counts']) for r in runs],Counter()))
    report = dict(simulated=True, seeds=count, first_seed=first, rounds=ROUNDS,
                  shift_round=SWITCH, train_per_round=SIZE, validation_per_era=VALID,
                  final_test_per_seed=TEST,summary=summary,adaptive_vs_ordinary=extra,
                  blocked=blocked,totals=totals,rejected=rejection_drill(),rollback=rollback_drill())
    return report, dict(simulated=True,runs=runs)


def main():
    report, trace = run()
    review.write(sim.ROOT/'demo'/'stress.json',report)
    review.write(sim.ROOT/'demo'/'stress_audit.json',trace)
    print(json.dumps({k:report[k] for k in ('summary','adaptive_vs_ordinary','totals','blocked','rejected')},indent=2))


if __name__=='__main__':
    main()

"""Maintain separate learning state for operator labels and generated demonstrations."""
import json, os, time, copy, tempfile, contextlib, math, re
from collections import defaultdict
from itertools import groupby
from pathlib import Path
from .learning import policy,update,predict,style_x
from .deals import WEIGHTS, priority
from .sim import gates

def write(path,data):
    p=Path(path)
    p.parent.mkdir(parents=True,exist_ok=True)
    f=tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=p.parent,delete=False)
    try:
        with f:json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
        os.replace(f.name,p)
        if p.name in {"prospect.json", "outcome.json", "opportunity.json"} and p.parent.name.startswith("org-"):
            from .suppression import capture
            capture(p.parent)
    finally:
        Path(f.name).unlink(missing_ok=True)
def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def get(state):
    p=Path(state)/'active.json'
    return read(p) if p.exists() else {'policy':policy(),'round':0,'seen':{},'frozen':False,'history':[]}
def design(agent,x):
    if not isinstance(agent, str) or not isinstance(x, dict):raise ValueError('Invalid agent or features')
    if agent=='style':
        if set(x)!={'persona','style'}:raise ValueError('Invalid style fields')
        return style_x(x['persona'],x['style'])
    keys={'lead':set(WEIGHTS),'pair':{'shared','ask_a','ask_b','coverage','short','first','specific','bias'}}
    if agent not in keys or set(x)!=keys[agent]:raise ValueError('Unexpected feedback fields')
    for v in x.values():
        if type(v) not in (float,int) or not 0<=v<=1:raise ValueError('Invalid feature')
    return dict(x,bias=1)
def event(obj):
    if set(obj)!={'agent','event_id','group','x','y'} or type(obj.get('y'))!=int or obj['y'] not in (0,1):
        raise ValueError('Need one observed 0/1 outcome and exact event schema')
    for k in ('event_id','group'):
        if (not isinstance(obj[k], str) or obj[k].casefold() == 'replace'
                or not re.fullmatch('[a-zA-Z0-9_-]{1,90}', obj[k])):
            raise ValueError('Replace placeholders with anonymous event and studio IDs')
    return design(obj['agent'],obj['x'])
def check_label(obj, simulated, *, case_preview=False):
    """Reserve the generator's two prefixes and reject half-marked labels."""
    if not isinstance(obj, dict):
        raise ValueError('One reviewed feedback object per JSON file')
    event(obj)
    if obj['event_id'].casefold().startswith('case-') and not case_preview:
        raise ValueError('Case feedback is recomputed by funnel and lessons. Do not copy it into an inbox.')
    marked_event = obj['event_id'].casefold().startswith('demo-')
    marked_group = obj['group'].casefold().startswith('fiction-')
    if marked_event != simulated or marked_group != simulated:
        raise ValueError('Separate operator labels from demo-* events with fiction-* groups.')

def split(group):
    # Split by contracting group. Prevent title variants from crossing folds.
    return 'validation' if sum((i+1)*ord(c) for i,c in enumerate(group))%5==0 else 'train'
def loss(w,data):
    return sum((predict(w,x)-y)**2 for x,y in data)/len(data)


def top_quarter(weights, validation):
    """One representative per company. Average ties instead of using label file order."""
    overrides = {k: weights[k] for k in WEIGHTS if k in weights}
    scoring = {**WEIGHTS, **overrides} if any(overrides.values()) else WEIGHTS
    by_company = defaultdict(list)
    for features, outcome, company in validation:
        score, _ = priority(features, scoring)
        by_company[company].append((score, outcome))
    ranked = []
    for rows in by_company.values():
        best = max(score for score, _ in rows)
        tied = [y for score, y in rows if score == best]
        ranked.append((best, sum(tied) / len(tied)))
    size = remaining = max(1, len(ranked) // 4)
    qualified = 0.0
    for _, tied_group in groupby(sorted(ranked, reverse=True), key=lambda item: item[0]):
        labels = [y for _, y in tied_group]
        taken = min(remaining, len(labels))
        qualified += taken * sum(labels) / len(labels)
        remaining -= taken
        if not remaining:
            break
    return qualified / size


@contextlib.contextmanager
def lock(path):
    path.mkdir(parents=True,exist_ok=True)
    f=path/'.writer'
    try: fd=os.open(f,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:raise ValueError('Writer active. Inspect the state directory before removing a stale .writer lock.') from None
    try:yield
    finally:
        os.close(fd);f.unlink(missing_ok=True)
def tick(inbox, state, *, simulated=False):
    if type(simulated) is not bool:
        raise ValueError('Use an explicit simulation flag')
    namespace = 'simulation' if simulated else 'operator'
    state=Path(state)
    with lock(state):
        s=get(state)
        if s.get('namespace', namespace) != namespace:
            raise ValueError('Choose a separate state directory for operator and simulated labels.')
        # Also check previous records in legacy states before accepting a new batch.
        for obj in s['seen'].values():
            check_label(obj, simulated)
        s['namespace'] = namespace
        if s['frozen']:return {'decision':'frozen','round':s['round']}
        n=len(s['seen'])
        changed = set()
        for path in sorted(Path(inbox).glob('*.json')):
            obj=read(path)
            check_label(obj, simulated)
            key=obj['event_id']
            if key in s['seen'] and s['seen'][key]!=obj:raise ValueError('Conflicting event ID. No changes committed.')
            # Leave new events in the inbox until that agent is resumed.
            if obj['agent'] in s.get('paused_agents',[]):continue
            if key not in s['seen']:
                changed.add(obj['agent'])
            s['seen'][key]=obj
        if n==len(s['seen']):return {'round':s['round'],'decision':'idle','new':0}
        report=_evaluate(s,changed,n)
        write(state/'active.json',s)
        return report

def _evaluate(s,changed,n):
    last=copy.deepcopy(s['policy'])
    report={'round':s['round']+1,'new':len(s['seen'])-n,'results':{}}
    for name in last:
        fold={'train':[],'validation':[]}
        for obj in s['seen'].values():
            if obj['agent']==name:fold[split(obj['group'])].append((event(obj),obj['y'],obj['group']))
        train=fold['train'];valid=fold['validation']
        result={'train':len(train),'validation':len(valid),'decision':'wait'}
        report['results'][name]=result
        # After rollback, an unrelated event must not re-promote the reverted learner.
        if name not in changed:
            continue
        if any(len({g for x,y,g in part})<threshold or len({y for x,y,g in part})!=2 for part,threshold in ((train,24),(valid,12))):continue
        # Refit once from the labeled history. No replay amplification from repeated polling.
        candidate={}
        for x,y,g in train:update(candidate,x,y,.1)
        validation=[(x,y) for x,y,g in valid]
        old=loss(last[name],validation);new=loss(candidate,validation)
        result.update(old_loss=round(old,5),new_loss=round(new,5),decision='keep')
        if name == 'lead':
            before = top_quarter(last[name], valid)
            after = top_quarter(candidate, valid)
            result.update(old_top_quarter=round(before,5), new_top_quarter=round(after,5))
            if after <= before:
                result['reason'] = 'No gain in qualified companies in the top quarter.'
                continue
        if old-new>=.005:
            proposal=copy.deepcopy(s['policy']);proposal[name]=candidate
            if gates(proposal):
                s.setdefault('prior_agents',{})[name]=last[name]
                s['policy']=proposal
                result['decision']='promote'
            else:result['decision']='blocked'
    if last!=s['policy']:s['prior']=last
    s['history'].append(report);s['round']+=1
    return report


def preview(events):
    """Use the same split and fitting logic as tick, without changing any active policy."""
    s=dict(policy=policy(),round=0,seen={},history=[])
    for obj in events:
        check_label(obj,False,case_preview=True)
        if s["seen"].setdefault(obj["event_id"],obj)!=obj:
            raise ValueError("Conflicting case label. Reconcile final reviews.")
    report=_evaluate(s,{item["agent"] for item in events},0)
    for result in report["results"].values():
        if result["decision"]=="promote":
            result["decision"]="propose for review"
    return dict(report,automatic_activation=False,human_review_only=True)


def control(state,action,agent=None):
    path=Path(state)
    with lock(path):
        s=get(path)
        if agent is not None:
            if agent not in policy() or action not in ('freeze','resume','rollback'):
                raise ValueError('Choose a known agent and control action.')
            paused=set(s.get('paused_agents',[]))
            if action=='rollback':
                if agent not in s.get('prior_agents',{}):raise ValueError('No prior policy for that agent')
                s['policy'][agent]=s['prior_agents'].pop(agent)
                s.pop('prior',None)  # the old global snapshot no longer describes a single promotion
            if action=='resume':paused.discard(agent)
            else:paused.add(agent)
            s['paused_agents']=sorted(paused)
            result=dict(action=action,agent=agent,round=s['round'],frozen=s['frozen'] or agent in paused)
            s['history'].append(result)
            write(path/'active.json',s)
            return result
        if action=='rollback':
            if 'prior' not in s:raise ValueError('No prior promoted policy saved')
            s['policy']=s.pop('prior');s['frozen']=True
            s.pop('prior_agents',None)
        elif action in ('freeze','resume'):s['frozen']=action=='freeze'
        else:raise ValueError('Unknown control')
        s['history'].append({'action':action,'round':s['round']})
        write(path/'active.json',s)
        return {'action':action,'round':s['round'],'frozen':s['frozen']}
def watch(inbox,state,cycles,seconds):
    if cycles<0 or seconds<1:raise ValueError('Use nonnegative cycles and a positive interval')
    Path(inbox).mkdir(parents=True,exist_ok=True)
    count=0
    while cycles==0 or count<cycles:
        print(json.dumps(tick(inbox,state)),flush=True)
        count+=1
        if cycles==0 or count<cycles:time.sleep(seconds)
def demo_events(directory,count=300):
    from .sim import cohort
    data=cohort(908,'train',count)
    for i,(p,(x,y),(role,style,outcome,_)) in enumerate(zip(*data)):
        f,t=p[i%len(p)]
        for kind,values,result in [('pair',f,t),('lead',{k:v for k,v in x.items() if k!='bias'},y),('style',dict(persona=role,style=style),outcome)]:
            eid='demo-'+kind+'-'+str(i)
            write(Path(directory)/(eid+'.json'),dict(agent=kind,event_id=eid,group='fiction-'+str(i),x=values,y=int(result)))

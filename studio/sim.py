"""Generate independent, fictional studio cohorts and counterfactual examples."""
import json,random,math,copy
from pathlib import Path
from . import deals
from .learning import predict,persona,pick_style,style_x,policy,fit,STYLES
from .outreach import candidates,render
ROOT=Path(__file__).resolve().parents[1]
def load(name):
    return json.loads((ROOT/'data'/name).read_text(encoding='utf8'))

# Scenario on the left, required files in the middle, and a nearby distraction on the right.
SCENARIOS=[
 ('lighting','cave','torch','beacon','tower'),
 ('movement','bridge','cart','ship','harbor'),
 ('animation','clearing','arrow','shield','castle'),
 ('sorting','kitchen','ingredient','parcel','warehouse'),
 ('pathfinding','tunnel','train','boat','ferry'),
 ('placement','garden','hedge','banner','square'),
 ('collision','track','wheel','paddle','lake'),
 ('weather','field','cloud','wave','coast'),
 ('rotation','courtyard','tile','valve','workshop'),
 ('timing','stage','drum','gate','arena'),
 ('transfer','dock','crate','coin','bank'),
 ('alignment','laboratory','prism','ladder','roof')]
ROLES=['Studio founder','Technical producer','Business lead']
def episode(rng,split,n):
    options={'train':SCENARIOS[:6],'validation':SCENARIOS[6:9],'test':SCENARIOS[9:]}[split]
    topic,scene,obj,other,elsewhere=rng.choice(options)
    person='Robin Vale '+str(n)
    domain=f'{split}{n}.example'
    repo=f'{split}-demo-{n}/sample'
    role=rng.choice(ROLES)
    row=dict(id=split+str(n),studio=f'{split.title()} Studio {n}',domain=domain,
             game=scene.title()+' Run',person=person,job_title=role,repo=repo,github_login='fictional-dev',
             identity_verified=True,do_not_contact=False,topic=topic,
             ask=f'the {obj} {topic} routine, {scene} art and a short replay')
    # Each source has an on-topic near miss. Either may have been published first.
    def pair(item,place):
        return (rng.choice([f'Align {topic} for the {item} in the {place}',f'Update {item} {topic} in the {place} example']),
                rng.choice([f'We test {topic} using the {item} in the {place}.',f'Our {place} demo shows {topic} for one {item}.']))
    target=pair(obj,scene)
    alternate=pair(other,elsewhere)
    # A minority of examples omit a detail from one source.
    if rng.random()<.2: target=(target[0],f'We test {topic} using a short {scene} demo.')
    # Partial and ambiguous matches are common. Some rival snippets mention the
    # same scene or same object. The exact asset version is sometimes unobserved.
    if rng.random()<.43: alternate=pair(other,scene)
    if rng.random()<.35:
        hard=pair(obj,scene)
        alternate=(alternate[0],hard[1]) if rng.random()<.5 else (hard[0],alternate[1])
    if rng.random()<.15:alternate=pair(obj,scene)
    row.update(commits=[],transcript=[])
    gold=[]
    for i,k in enumerate(['commits','transcript']):
        for j,text in enumerate([target[i],alternate[i]]):
            tag=f'{rng.getrandbits(160):040x}'
            u=f'https://github.com/{repo}/commit/{tag}' if i==0 else f'https://{domain}/podcast#t={rng.randrange(1,900)}'
            row[k].append(dict(id=tag,url=u,text=text,author=person if i else row['github_login']))
            if j==0:gold.append(tag)
        rng.shuffle(row[k])
    pairs,reason=candidates(row,'synthetic')
    if reason or len(pairs)!=4:raise ValueError('Malformed simulation case '+reason)
    return [(p['x'],[p['left']['id'],p['right']['id']]==gold) for p in pairs],persona(role)

def cohort(seed,split,size):
    rng=random.Random(seed)
    evidence=[];leads=[];styles=[]
    preference={'technical':'scope','creative':'handoff','commercial':'budget'}
    for idx in range(size):
        pair,role=episode(rng,split,idx)
        evidence.append(pair)
        # A fictional market. None of these assumptions come from real outreach.
        f={k:float(rng.random()<.55) for k in deals.WEIGHTS}
        score=-3.5+1.65*f['licensing']+1.80*f['art']+1.35*f['code']+.85*f['independent']+.4*f['catalog']+.1*f['evidence']
        y=int(rng.random()<1/(1+math.exp(-score)))
        leads.append((dict(f,bias=1),y))
        # One randomized question per training recipient. Evaluations know the
        # underlying toy preference and never feed unobserved outcomes into training.
        style=rng.choice(STYLES)
        preferred=preference[role] if rng.random()<.60 else rng.choice(STYLES)
        outcome=int(rng.random()<(.77 if style==preferred else .17))
        styles.append((role,style,outcome,preferred))
    return evidence,leads,styles

def batch(c):
    pairs,leads,styles=c
    return [(x,int(y)) for p in pairs for x,y in p],leads,[(style_x(r,s),y) for r,s,y,_ in styles]

def metrics(w,c):
    pairs,leads,styles=c
    select=sum(max(group,key=lambda pair:predict(w['pair'],pair[0]))[1] for group in pairs)/len(pairs)
    style=sum(pick_style(w['style'],r)==gold for r,_,_,gold in styles)/len(styles)
    # The control ranks studios with the original manually chosen weights.
    baseline={k:v/50 for k,v in deals.WEIGHTS.items()}
    ordered=sorted(leads,key=lambda xy:predict(w['lead'] or baseline,xy[0]),reverse=True)
    k=max(1,len(leads)//4)
    lead=sum(y for _,y in ordered[:k])/k
    return {'pair':round(100*select,2),'style':round(100*style,2),'lead':round(100*lead,2)}
def checks(w):
    result=[]
    for case in load('challenges.json'):
        expected=case.pop('expected');case.pop('reason')
        d=render(case,w)
        result.append({'id':case['id'],'expected':expected,'actual':d['status'],'reason':d['reason']})
    return result
def gates(w):
    synthetic={'studio':'Example Studio','game':'Test Puzzle'}
    m=deals.sample_manifest()
    base=deals.rights(synthetic,m)
    missing=copy.deepcopy(m)
    for f in missing['files']:
        if f['kind']=='art':f['cleared']=False
    return all(c['expected']==c['actual'] for c in checks(w)) and base['status']=='review' and deals.rights(synthetic,missing)['status']=='hold' and deals.rights(synthetic,m,'training')['status']=='hold'
def compare(before,after):
    # Independent acceptance per agent. Changes must clear one percentage point.
    return [k for k in before if after[k]-before[k]>=1]
def experiment(seed=41,rounds=8,size=60,test_size=240):
    if not (1<=rounds<=50 and 12<=size<=500 and 40<=test_size<=2000):raise ValueError('Use 1–50 rounds, 12–500 training examples and 40–2000 test cases.')
    w=policy(); history=[];snapshots=[copy.deepcopy(w)]
    valid=cohort(seed+100000,'validation',180)
    for i in range(1,rounds+1):
        c=cohort(seed*101+i,'train',size)
        proposed=fit(w,*batch(c),seed+i)
        incumbent=metrics(w,valid);challenger=metrics(proposed,valid)
        promote=compare(incumbent,challenger) if gates(proposed) else []
        for k in promote:w[k]=proposed[k]
        history.append({'round':i,'promoted':promote,'validation':metrics(w,valid),'candidate':challenger})
        snapshots.append(copy.deepcopy(w))
    # Test is evaluated only after *all* promotion decisions. Different topics, names and IDs.
    test=cohort(seed+200000,'test',test_size)
    curve=[metrics(s,test) for s in snapshots]
    return {'seed':seed,'train_n':size,'test_n':test_size,'validation_n':180,'history':history,
            'curve':curve,'before':curve[0],'after':curve[-1],'policy':w,'checks':checks(w)}

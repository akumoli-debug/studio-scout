"""Build an interactive offline notebook. No external scripts, analytics, or requests."""
import json,random,copy,math
from . import sim,deals,learning,pipeline,outreach,review
from .sim import ROOT
from . import supply, acceptance
def compact(args,run):
    names=['pair','lead','style']
    keys=[list(sim.batch(sim.cohort(42,'train',1))[0][0][0]),
          list(deals.WEIGHTS)+['bias'],['base']+list(learning.STYLES)+[r+'-'+s for r in ('technical','commercial','creative') for s in learning.STYLES]]
    def vector(x,k):return [x.get(v,0) for v in keys[k]]
    def packs(seed,split,n):
        p,l,s=sim.cohort(seed,split,n)
        return [[[vector(x,0)+[int(y)] for x,y in pairs] for pairs in p],
                [vector(x,1)+[y] for x,y in l],
                [[role,correct] for role,_,_,correct in s]]
    steps=[]
    for i in range(1,args.rounds+1):
        train=sim.batch(sim.cohort(args.seed*101+i,'train',args.size))
        rng=random.Random(args.seed+i)
        for pool in train:rng.shuffle(pool)
        steps.append([[vector(x,k)+[y] for x,y in pool] for k,pool in enumerate(train)])
    baseline=vector({k:v/50 for k,v in deals.WEIGHTS.items()},1)
    stock=sim.load('challenges.json')
    vignette=copy.deepcopy(stock[0])
    for key in ('expected','reason'):vignette.pop(key)
    vignette['commits'].insert(0,{**vignette['commits'][0],'text':'Update replay menu and language settings','id':'other-demo','url':'https://github.com/'+vignette['repo']+'/commit/'+'c'*40})
    vignette['transcript'].insert(0,{**vignette['transcript'][0],'text':'Our replay menu now has larger text.','id':'other-demo-2','url':'https://vellumkite.example/podcast#t=3'})
    templates=[]
    for row in [vignette]+stock[1:]:
        candidates,reason=outreach.candidates(row,'synthetic')
        if reason:
            templates.append(dict(id=row['id'],person=row['person'],status='hold',reason=reason))
            continue
        options=[]
        for p in candidates:
            isolated=dict(row,commits=[p['left']],transcript=[p['right']])
            variants=[outreach.render(isolated,learning.policy(),style=s) for s in learning.STYLES]
            if any(v['status']!='draft' for v in variants):continue
            options.append(dict(x=vector(p['x'],0),evidence=[p['left']['text'],p['right']['text']],subject=variants[0]['subject'],
                               drafts=[r['body'] for r in variants],copy=[r['variants'] for r in variants]))
        if not options:
            templates.append(dict(id=row['id'],person=row['person'],status='hold',reason='No corroborated pairing.'))
            continue
        templates.append(dict(id=row['id'],person=row['person'],title=row['job_title'],status='draft',role=learning.persona(row['job_title']),options=options))
    pref={r:[vector(learning.style_x(r,s),2) for s in learning.STYLES] for r in ('technical','creative','commercial')}
    return dict(seed=args.seed,train=steps,validation=packs(args.seed+100000,'validation',180),
           test=packs(args.seed+200000,'test',args.test_size),base=baseline,keys=keys,pref=pref,styles=list(learning.STYLES),
           cases=templates,steps=args.rounds,count=args.size,reference=run['after'],safe=sim.gates(run['policy']))
def run(args):
    report=sim.experiment(args.seed,args.rounds,args.size,args.test_size)
    out=args.out
    out.mkdir(parents=True,exist_ok=True)
    review.write(out/'experiment.json',report)
    queue=pipeline.scout(sim.load('studios.json'))
    review.write(out/'queue.json',queue)
    pack=compact(args,report)
    pack['studios']=[]
    leads={r['studio']:r for r in queue}
    for entry in supply.export(list(supply.seed()),out/'supply'):
        r=leads[entry['Studio']]
        pack['studios'].append(dict(studio=r['studio'],game=r['game'],routing=r['routing'],
            priority_score=entry['Priority score'],signal=entry['Batch']+' · '+entry['Source'],
            risk=entry['Open question'],ask=entry['Pilot to discuss'],terms=entry['Supply evidence'],
            details=entry['Evidence behind score'],trace=entry['Trace']))
    pack['scope']=acceptance.scenarios()
    for name in ('contracts','stress','benchmark'):
        pack[name]=review.read(ROOT/'demo'/(name+'.json'))
    js=json.dumps(pack,separators=(',',':'),ensure_ascii=False).replace('<',r'\u003c')
    template=(ROOT/'studio'/'notebook.template').read_text(encoding='utf8')
    (out/'Studio_Scout_Lab.html').write_text(template.replace('@@PACK@@',js),encoding='utf8')
    return {'report':str(out/'Studio_Scout_Lab.html'),'train':args.size*args.rounds,'validation':180,'test':args.test_size,
            'start':report['before'],'finish':report['after'],'regressions_passed':sum(x['expected']==x['actual'] for x in report['checks']),
            'studio_count':len(queue),'licensed':0,'outbound_sent':0}

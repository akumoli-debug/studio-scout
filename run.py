#!/usr/bin/env python3
"""Studio Scout agent lab. Default is local and offline."""
from pathlib import Path
import argparse,sys,json
from studio import sim,review,learning,pipeline,deals,clock,cases,channels,flow_cli,offers,suppression
from studio.sim import ROOT
def operator_policy(folder):
    current=review.get(folder)
    if current.get('namespace','operator')!='operator':raise ValueError('Simulation state cannot score live records.')
    for item in current['seen'].values():
        review.check_label(item, simulated=False)
    return current['policy']
def agent_guidance(args, model):
    if not args.coach_report:
        if args.trials or args.preview_agent:raise ValueError('Supply a current operator coach report first.')
        return None
    if args.action=='draft' and (args.mode=='synthetic' or args.live):
        raise ValueError('Operator call guidance is for offline operator comparisons only.')
    from studio.agents import coordinator
    return coordinator.load(model,args.coach_report,args.trials,args.preview_agent)[0]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    cmd=parser.add_subparsers(dest='action')
    flow_cli.options(cmd)
    demo=cmd.add_parser('simulate',help='Generate a new offline experiment and a standalone report')
    demo.add_argument('--seed',type=int,default=41);demo.add_argument('--rounds',type=int,default=8)
    demo.add_argument('--size',type=int,default=60);demo.add_argument('--test-size',type=int,default=240)
    demo.add_argument('--out',type=Path,default=Path('demo'))
    scout=cmd.add_parser('scout',help='Rank cited studios against the active brief and list next checks')
    scout.add_argument('--profile',choices=offers.IDS,default=offers.STUDIO_SCOPE)
    scout.add_argument('--input',type=Path,default=ROOT/'data/studios.json')
    scout.add_argument('--willingness',action='store_true',help='Annotate public offer clues for research without changing rank')
    scout.add_argument('--out',type=Path,default=Path('private/queue.json'))
    draft=cmd.add_parser('draft',help='Draft one attributed message. Local by default, never sends an email.')
    draft.add_argument('file',type=Path)
    draft.add_argument('--mode',choices=['synthetic','partner','business'],default='synthetic')
    draft.add_argument('--remote-transcript');draft.add_argument('--transcript',type=Path);draft.add_argument('--episode-url')
    draft.add_argument('--engine',choices=['local','openai'],default='local')
    for item in ('apollo','github','live'):draft.add_argument('--'+item,action='store_true')
    draft.add_argument('--out',type=Path,default=Path('private/draft.json'))
    export=cmd.add_parser('clay-review',help='Write one confirmed draft to a review-only table with all sends disabled')
    export.add_argument('draft',type=Path);export.add_argument('prospect',type=Path);export.add_argument('--live',action='store_true')
    export.add_argument('--confirm',required=True)
    gates=cmd.add_parser('rights',help='Check one file-level manifest')
    gates.add_argument('--profile',choices=offers.IDS)
    gates.add_argument('prospect',type=Path);gates.add_argument('manifest',type=Path)
    gates.add_argument('--use',choices=['evaluation','training','client_transfer'],default='evaluation')
    watch=cmd.add_parser('watch',help='Consume only local human-reviewed labels')
    watch.add_argument('--inbox',type=Path,default=Path('private/inbox'))
    watch.add_argument('--cycles',type=int,default=1,help='Zero runs until Ctrl+C')
    watch.add_argument('--seconds',type=int,default=30)
    control=cmd.add_parser('control');control.add_argument('operation',choices=['freeze','resume','rollback'])
    control.add_argument('--agent', choices=['lead','pair','style'], help='Control only this learner')
    agents=cmd.add_parser('agents',help='Audit the call coach and separate publisher decisions, offline only')
    agents.add_argument('--agent',choices=['calls','targeting','evidence','approach'])
    for c in [watch,control,scout,draft,agents]:c.add_argument('--state',type=Path,default=Path('private/state'))
    for c in [agents,scout,draft]:
        c.add_argument('--coach-report',type=Path,help='Local operator coach report.json')
        c.add_argument('--trials',type=Path,help='Reviewed publisher comparisons, separated by agent')
    scout.add_argument('--preview-agent',choices=['targeting'])
    draft.add_argument('--preview-agent',choices=['evidence','approach'])
    acquisition=cmd.add_parser('acquisition',help='Run paired, synthetic acquisition trials and held-out comparisons')
    acquisition.add_argument('--first',type=int,default=41)
    acquisition.add_argument('--seeds',type=int,default=20)
    acquisition.add_argument('--pairs',type=int,default=250)
    acquisition.add_argument('--slots',type=int,default=240)
    acquisition.add_argument('--out',type=Path,default=Path('private/acquisition'))
    signals=cmd.add_parser('signals',help='Audit local source labels without fetching URLs')
    signals.add_argument('--input',type=Path,default=ROOT/'data/studios.json')
    signals.add_argument('--json',action='store_true')
    intent=cmd.add_parser('willingness',help='Replay the public page audit and a separate fictional discovery experiment')
    intent.add_argument('--out',type=Path,default=Path('private/willingness'))
    intent.add_argument('--first',type=int,default=41)
    intent.add_argument('--seeds',type=int,default=20)
    intent.add_argument('--slots',type=int,default=480)
    rl=cmd.add_parser('rl',help='Train and stress-test four offline decision agents on fictional invitations')
    for key,value in [('first',41),('seeds',20),('cycles',64),('slots',480)]:
        rl.add_argument('--'+key,type=int,default=value)
    rl.add_argument('--out',type=Path,default=Path('private/rl'))
    gate=cmd.add_parser('checkpoint',help='Review one operator case locally. No email or transaction connector.')
    gate.add_argument('group',help='Anonymous org-N folder under private/cases')
    gate.add_argument('--stage',choices=['outreach','terms','final'])
    gate.add_argument('--decision',choices=['approve','reject','revise','revoke'])
    gate.add_argument('--reviewer',help='Local reviewer-N reference')
    gate.add_argument('--confirm',help='Exact fingerprint shown during inspection')
    gate.add_argument('--minutes',type=int,help='Actual operator minutes for this decision')
    cmd.add_parser('lessons',help='Replay only final human-reviewed operator cases. Recommendations only.')
    playground=cmd.add_parser('sandbox',help='Run a separate feedback, duplicate protection and rollback drill')
    from studio import coach_run
    coach_run.options(cmd.add_parser('coach',help='Analyze local call exports and refresh sales battlecards'))
    publishers=cmd.add_parser('publishers',help='Replay a matched publisher pilot offline, fictional by default')
    publishers.add_argument('--compare',choices=['source','format'],default='source',
                            help='Compare catalog vs storefront or playable vs text')
    publishers.add_argument('--reviewed',type=Path,help='Read a separate anonymous operator snapshot list')
    publishers.add_argument('--json',action='store_true',help='Print the aggregate audit and all blocker counts')
    discover=cmd.add_parser('discover',help='Search channels and primary sources with an optional Brave API key')
    discover.add_argument('channel',choices=channels.ORIGINS);discover.add_argument('term')
    discover.add_argument('--studio',default='');discover.add_argument('--domain',default='')
    discover.add_argument('--live',action='store_true')
    args=parser.parse_args(sys.argv[1:] or ['simulate'])
    if args.action=='simulate':
        from studio.report import run
        print(json.dumps(run(args),indent=2))
    elif args.action=='signals':
        from studio.agents.signals import audit
        audit_result=audit(review.read(args.input))
        if args.json:print(json.dumps(audit_result,indent=2))
        else:
            print(audit_result["records"],'records ·',audit_result["pages"],'pages · excluded',audit_result["excluded"])
            for item in audit_result["families"]:
                print(item['topic'], '·', item['family'], '·', item['records'], 'matched ·', item['fresh'], 'current')
    elif args.action=='willingness':
        from studio.agents import willingness_report
        willingness_report.run(args)
    elif args.action=='rl':
        from studio.agents import rl_report
        rl_report.run(args)
    elif args.action in ('case','channels','funnel','verify-package','checkpoint','lessons'):
        flow_cli.run(args)
    elif args.action=='agents':
        from studio.agents import coordinator
        model=operator_policy(args.state) if args.coach_report else learning.policy()
        _, report=coordinator.load(model,args.coach_report,args.trials)
        if args.agent=='calls':report.pop('agents')
        elif args.agent:report['agents']={args.agent:report['agents'][args.agent]}
        print(json.dumps(report,indent=2))
    elif args.action=='acquisition':
        from studio.agents import report
        report.run(args)
    elif args.action=='scout':
        suppression.reconcile()
        model=operator_policy(args.state)
        rows=pipeline.scout(cases.candidates(cases.read(args.input)),model['lead'],
                            guidance=agent_guidance(args,model),profile=args.profile)
        if args.willingness:
            from studio.agents import willingness
            for row in rows:
                row['willingness']=willingness.inspect(row)
        review.write(args.out,rows)
        print('Studio queue:',args.out,' / ',len(rows),'distinct prospects,',sum(r['routing']['status']=='hold' for r in rows),'contact holds')
    elif args.action=='draft':
        suppression.reconcile()
        prospect=cases.read(args.file)
        w=operator_policy(args.state)
        result=pipeline.research(prospect,w,mode=args.mode,live=args.live,apollo=args.apollo,github=args.github,
                 engine=args.engine,transcript=args.transcript,episode_url=args.episode_url,remote_transcript=args.remote_transcript,
                 guidance=agent_guidance(args,w))
        review.write(args.out,result);print(result['status'],result['reason'],args.out)
        if result['status']=='draft':print(result['subject']+'\n\n'+result['body'])
    elif args.action=='clay-review':
        print(pipeline.publish_review(args.draft,args.prospect,live=args.live,confirm=args.confirm))
    elif args.action=='rights':
        row=cases.read(args.prospect)
        print(json.dumps(deals.rights(row,cases.read(args.manifest),args.use,profile=args.profile or row.get('offer')),indent=2))
    elif args.action=='watch':review.watch(args.inbox,args.state,args.cycles,args.seconds)
    elif args.action=='control':print(review.control(args.state,args.operation,args.agent))
    elif args.action=='coach':
        coach_run.run(args)
    elif args.action=='publishers':
        from studio import publishers
        synthetic = args.reviewed is None
        rows = publishers.rehearsal(args.compare) if synthetic else review.read(args.reviewed)
        result = (publishers.replay(rows,simulated=True,comparison=args.compare) if synthetic
                  else publishers.advisory(rows,comparison=args.compare))
        print(json.dumps(result,indent=2) if args.json else publishers.summary(result))
    elif args.action=='sandbox':
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            inbox=root/'labels';state=root/'separate-simulation'
            review.demo_events(inbox)
            print("Synthetic feedback rehearsal · temporary state only")
            print(json.dumps(review.tick(inbox,state,simulated=True),indent=2));print(review.tick(inbox,state,simulated=True))
            if 'prior' in review.get(state):print(review.control(state,'rollback'))
    elif args.action=='discover':
        from studio.discovery import discover
        print("Saved for manual review",cases.discovery(args,discover(args)))
if __name__=='__main__':
    try:
        with clock.at():
            main()
    except (ValueError,KeyError,AttributeError,TypeError,OSError,IndexError) as error:
        print('Stopped:',error,file=sys.stderr);sys.exit(1)
    except KeyboardInterrupt:print('Paused.')

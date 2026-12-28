"""Offline contract checks using the real adapters and invented transport responses."""
from . import clock
import os,json,io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlsplit
from . import sim,pipeline,review,handoff,connectors

class Reply(io.BytesIO):
    status=200

def exercise(name):
    row=sim.load("business.json")
    row.update(domain='example.org',id='case-'+name,reviewed_on=clock.today().isoformat(),
        external_processing_allowed=True,clay_review_allowed=True)
    for kind in ('announcements','transcript'):
        row[kind][0]['url']='https://example.org/'+kind
    row['transcript'].insert(0,dict(id='pod-0',author='Host',url='https://example.org/transcript',
        text='I rewrite the castle replay after a loss.'))
    row['interview_permitted']=True
    row['interview']=[dict(id='studio-01',url='https://example.org/interview',author=row['person'],
                           text='We reproduce replay drift using one boat crossing.')]
    if name=='partner':
        row.pop('announcements')
        for k in ('github_login','repo'):row[k]=sim.load('invited.json')[k]
        row['partner_opt_in']=True
        row['transcript'][1]['text']='We replay a single boat crossing to check for drift.'
    if name=='optout':row['do_not_contact']=True
    if name=='automation':row['review_destination']['sequences_enabled']=True
    contact=dict(name=row['person'],title=row['job_title'],organization=dict(primary_domain=row['domain']))
    calls=[];received=[]
    blocked_network=[]
    def prevent(*a,**kw):
        blocked_network.append(True)
        raise AssertionError('No external traffic in an offline test')
    def respond(request,timeout):
        host=urlsplit(request.full_url).hostname
        calls.append(host)
        if host=='api.apollo.io':
            if name in ('quota','invalid_key','redirect'):
                raise HTTPError(request.full_url,dict(quota=429,invalid_key=401,redirect=302)[name],'mock',{},None)
            if name=='wrong_name':contact['name']='K. Other'
            if name=='wrong_domain':contact['organization']['primary_domain']='other.example'
            if name=='wrong_role':contact['title']='Editorial lead'
            match=dict(match_confidence='low' if name=='ambiguous' else 'high',person=contact)
            return Reply(json.dumps(match).encode())
        if host=='api.github.com' and name=='partner':
            if '/commits?' in request.full_url:
                objects=[{'author':{'login':row['github_login']},'sha':'a'*40,'commit':{'message':'Record boat replay inputs to diagnose drift'}},
                         {'author':{'login':'unrelated'},'sha':'b'*40,'commit':{'message':'Update replay menu'}}]
            else:objects={'private':False,'full_name':row['repo']}
            return Reply(json.dumps(objects).encode())
        if host!='api.clay.com':raise AssertionError('Unplanned provider')
        received.append(json.loads(request.data))
        if name=='timeout':raise TimeoutError('Simulated timeout')
        return Reply(b'' if name=='empty' else b'{"success":true}')
    secrets={'APOLLO_API_KEY':'mock-only','CLAY_WEBHOOK_URL':'https://api.clay.com/v3/sources/webhook/offline',
             'CLAY_WEBHOOK_TOKEN':'mock-only'}
    with TemporaryDirectory() as folder,patch.dict(os.environ,secrets,clear=True),patch('socket.socket.connect',side_effect=prevent),patch('socket.getaddrinfo',side_effect=prevent),patch('studio.connectors.build_opener') as factory:
        factory.return_value.open.side_effect=respond
        base=Path(folder)
        d=pipeline.research(row,mode='partner' if name=='partner' else 'business',live=True,apollo=True,github=name=='partner')
        attempts=base/'markers'
        writeout=dict(case=name,status=d['status'],reason=d['reason'])
        if d['status']=='draft':
            review.write(base/'d.json',d)
            if name=='withdrawn':row['do_not_contact']=True
            review.write(base/'p.json',row)
            for i in range(2 if name in ('duplicate','timeout') else 1):
                try:
                    pipeline.publish_review(base/'d.json',base/'p.json',live=True,confirm=row['id'],ledger=attempts)
                    writeout.update(status='review_only')
                except ValueError as exc:
                    if i==1:writeout['duplicate_blocked']=True
                    else:writeout.update(status='hold',reason=str(exc))
            if name=='timeout':
                writeout['resolution']=handoff.resolve(attempts,row['id'],'confirmed_absent','operator-check-001')
            if name in ('business','partner'):
                writeout.update(variants=d.get('variants',[]),evidence=d['evidence'],interview=row['interview'],payload=received[0] if received else None)
    writeout.update(calls=calls,mocked_calls=len(calls),network_attempts=len(blocked_network),clay_attempts=len(received))
    return writeout

def run():
    names=['business','partner','empty','invalid_key','quota','redirect','ambiguous','wrong_name','wrong_domain',
           'wrong_role','optout','withdrawn','automation','timeout','duplicate']
    rows=[exercise(n) for n in names]
    for row in rows:
        name=row['case']
        expected=int(name in ('business','partner','empty','timeout','duplicate'))
        if row['clay_attempts']!=expected or row['network_attempts'] or row['status']!=('review_only' if expected and name!='timeout' else 'hold'):
            raise AssertionError((name,row['reason']))
        if name in ('duplicate','timeout') and not row.get('duplicate_blocked'):raise AssertionError(name)
    return dict(cases=rows,mocked_calls=sum(r['mocked_calls'] for r in rows),
                counts={host:sum(r['calls'].count(host) for r in rows) for host in ('api.apollo.io','api.github.com','api.clay.com')},
                network_attempts=sum(r['network_attempts'] for r in rows),sends=0)
if __name__=='__main__':
    results=run()
    review.write('demo/contracts.json',results)
    for r in results['cases'][:2]:
        review.write('demo/'+r['case']+'_ledger.json',[v['ledger'] for v in r['variants']])
    print({k:v for k,v in results.items() if k!='cases'})

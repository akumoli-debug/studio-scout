"""End-to-end fictional partner handoff with all provider traffic replaced locally."""
import tempfile,os
from pathlib import Path
from unittest.mock import patch
from studio import sim,connectors,review,pipeline,learning
def run():
    row=sim.load('invited.json')
    calls=[];outbox=[]
    def transport(url,headers,body=None,**kwargs):
        import json
        if url.startswith('https://api.apollo.io/'):
            calls.append('Apollo · exact name, domain and business role')
            return {'match_confidence':'high','person':{'name':row['person'],'title':row['job_title'],'organization':{'primary_domain':row['domain']}}}
        if url.startswith('https://api.github.com/') and '/commits?' not in url:
            calls.append('GitHub · public repository check')
            return {'full_name':row['repo'],'private':False}
        if url.startswith('https://api.github.com/'):
            calls.append('GitHub · verified handle, commit subjects only')
            return [{'sha':'c'*40,'author':{'login':'someone-else'},'commit':{'message':'Update other project'}},
                    {'sha':'b'*40,'author':{'login':row['github_login']},'commit':{'message':'Change replay settings menu'}},
                    {'sha':'a'*40,'author':{'login':row['github_login']},'commit':{'message':row['commits'][0]['text']}}]
        if url.startswith('https://api.clay.com/'):
            payload=json.loads(body)
            if payload['status']!='review_only':raise AssertionError('Review-only record expected')
            outbox.append(payload);calls.append('Clay · simulated review record')
            return {'success':True}
        raise AssertionError('Unrecognized fixture provider')
    with patch.dict(os.environ,{'GITHUB_TOKEN':'','APOLLO_API_KEY':'dummy','CLAY_WEBHOOK_URL':'https://api.clay.com/v3/sources/webhook/fake-demo','CLAY_WEBHOOK_TOKEN':'demo'},clear=True),patch('studio.connectors._http',side_effect=transport),patch('socket.socket.connect',side_effect=AssertionError('Offline only')):
        match=connectors.apollo_match(row['person'],row['domain'])
        row['commits']=connectors.github_commits(row['repo'],row['github_login'],authorized=True)
        row['transcript']=connectors.read_transcript(str(sim.ROOT/'data'/'episode.txt'),row['person'],row['transcript'][0]['url'])
        calls.append('Podcast · exact speaker, local transcript')
        model=review.read(sim.ROOT/'demo'/'experiment.json')['policy']
        result=pipeline.research(row,model)
        if result['status']!='draft':raise ValueError('Hold before routing')
        calls.append('Local model · evidence and question selection')
        payload=dict(studio=row['studio'],person=match['name'],title=match['title'],subject=result['subject'],
                     body=result['body'],source_urls=[e['url'] for e in result['evidence']],draft_id='demo-1',status='review_only')
        connectors.clay_push(payload)
    return dict(mode='fictional, offline adapters',steps=calls,preview=outbox[0],network_calls=0,emails_sent=0)
if __name__=='__main__':
    import json
    result=run()
    review.write('demo/rehearsal.json',result)
    print(json.dumps(result,indent=2,ensure_ascii=False))

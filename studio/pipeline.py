"""Controlled integration layer. All side effects require an explicit live switch."""
import re,copy,hashlib,json
from pathlib import Path
from . import deals,outreach,connectors,offers,podcast
from .eligibility import suppressed
from .review import read,write,get
from .learning import policy
from .agents import targeting, paths

def _next(row,offer):
    """Ask only for the next review. A discovered lead has no delivery inventory yet."""
    routing=deals.route(row)
    card=dict(row,offer=offer,routing=routing,rights_verified=False,
              approved_for_contact=False,sending_enabled=False,purchase_enabled=False,
              automatic_activation=False,human_review_only=True)
    card.pop('licensing',None)
    if row.get('bucket') and row['bucket'] not in ('hold','excluded','review'):
        card['source_bucket']=row['bucket']
    if row.get('offer') and row['offer'] not in offers.IDS:
        card['source_offer']=row['offer']
    reason=offers.exclusion(row,offer)
    if suppressed(row):
        card.update(bucket='hold',missing=['suppression'],next_action='Stop. An opt-out or permission conflict applies.')
    elif reason or row.get('hold'):
        card.update(bucket='excluded' if reason else 'hold',missing=['profile_fit' if reason else 'review_hold'],
                    next_action=reason or 'Resolve the existing research hold before considering any route.')
        card['routing']=dict(routing,status='hold',contact='',reason=card['next_action'])
    else:
        checks=[('game',bool(row.get('game')),'Identify a title controlled by this studio.'),
                ('legal_entity',bool(row.get('legal_entity')),'Confirm the contracting entity for this title.'),
                ('profile_fit_ref',offer not in offers.STUDIO_PROFILES or offers.reviewed_ref(row.get('profile_fit_ref')),
                 'Review staffing, shipped revenue title and control of studio records.'),
                ('source_contact',routing['status']!='hold',routing['reason']),
                ('contact_reviewed',row.get('contact_reviewed') is True,'Review the business route and contact basis.'),
                ('identity_verified',row.get('identity_verified') is True,'Verify the studio and recipient identity.'),
                ('do_not_contact',row.get('do_not_contact') is False,'Reconcile opt-outs and aliases for this recipient.'),
                ('sources_permitted',row.get('sources_permitted') is True,'Review permission for cited sources.'),
                ('buyer_scope',deals.buyer_scope_valid(row.get('buyer_scope'),'evaluation',profile=offer),
                 'Confirm buyer, evaluation scope and term.')]
        missing=[(key,step) for key,ok,step in checks if not ok][:5]
        card.update(bucket='review' if routing['status']!='hold' else 'hold',
                    missing=[key for key,_ in missing],
                    next_action=missing[0][1] if missing else 'Review the case and evidence tier before any draft.')
    return card

def scout(rows,weights=None,*,guidance=None,profile=None):
    offer=offers.load(profile)['id']
    config={k:v for k,v in (weights or {}).items() if k in deals.WEIGHTS}
    ranking=deals.source(rows,config if any(config.values()) else None,profile=offer)
    if any(paths.annotated(r, offer) for r in ranking):
        ranking = paths.prioritize(ranking, offer)
    results=[_next(r,offer) for r in ranking]
    if guidance and guidance.actions:
        results=targeting.expanded(results,guidance.context.focus,guidance.actions["targeting"])
    elif guidance and guidance.topic('targeting'):
        results=targeting.rerank(results,guidance.context.focus)
        for row in results:
            row['research_only']=True
            row['preview']=guidance.preview
    # Neither a learned weight nor a call signal can reinstate an excluded offer.
    return sorted(results,key=lambda r:r['bucket']=='excluded')
def feedback_stubs(row,draft,variant=None):
    if draft['status']!='draft' or draft.get('evidence_tier','A')!='A':return []
    version = draft if variant is None else variant
    features = [('pair', draft['features'])]
    # A generated opener can use the only question slot. Never credit an unasked question.
    if outreach.QUESTIONS[version['style']] in version['body']:
        features.append(('style', {'persona':draft['persona'], 'style':version['style']}))
    return [{'group':'REPLACE','event_id':'REPLACE','agent':a,'x':x,'y':None} for a,x in features]
def fingerprint(record, fields):
    return hashlib.sha256(json.dumps({k:record.get(k) for k in fields},sort_keys=True).encode()).hexdigest()

def research_snapshot(row):
    # Capture the operator's input before any adapter replaces an evidence list.
    return fingerprint(row, ('game','topic','ask','announcements','commits','repo','github_login',
                             'transcript','podcast_domain','remote_transcript_allowed',
                             'interview','interview_domain','interview_permitted','evidence_tier',
                             'offer','buyer_scope','profile_fit_ref','recipient_ref','source_contact',
                             'published_business_route','contact','sources'))

def snapshot(d):
    keys=('record_id','person','title','studio','domain','reviewed_on','body',
          'subject','evidence','evidence_tier','mode','apollo_checked','research_snapshot')
    return fingerprint(d, keys + (('call_guidance',) if 'call_guidance' in d else ()))
def research(row,model=None,*,mode='synthetic',live=False,apollo=False,github=False,engine='local',transcript=None,episode_url=None,remote_transcript=None,guidance=None,profile=None,as_of=None):
    row=copy.deepcopy(row)
    if 'route_proof' in row and (live or engine!='local'):
        return outreach.hold('Case review stays local')
    if guidance and (live or engine!='local' or guidance.context.simulated != (mode=='synthetic')):
        raise ValueError('Call-guided research is offline and namespace-specific.')
    if (github or apollo or remote_transcript or engine=='openai') and not live:raise ValueError('External requests require --live')
    if live and (mode=='synthetic' or row.get('domain','').lower().endswith(('.example','.invalid','.test'))):
        raise ValueError('Fictional examples cannot call live providers')
    if github and mode!='partner':raise ValueError('Commit retrieval is for invited follow-ups only')
    err=outreach.validate(row,mode,as_of=as_of,profile=profile)
    if err:return outreach.hold(err)
    tier=row.get('evidence_tier','A')
    if tier!='A' and (live or transcript or episode_url or remote_transcript or engine!='local'):
        return outreach.hold('Role-inbox drafts are local only and require no transcript or enrichment')
    if tier!='A' and not offers.reviewed_ref(row.get('id')):
        return outreach.hold('Review a nonpersonal record ID')
    if live and row.get('external_processing_allowed') is not True:return outreach.hold('Review disclosure to external services')
    inputs = research_snapshot(row)
    if remote_transcript:
        if transcript or episode_url:raise ValueError('Use either remote or local transcript mode.')
        if row.get('remote_transcript_allowed') is not True:return outreach.hold('Confirm transcript access permission')
        row['transcript']=podcast.extract(remote_transcript,row['person'],row.get('podcast_domain',''))
    if transcript:
        row['transcript']=connectors.read_transcript(transcript,row['person'],episode_url or '')
    if tier=='A' and not row.get('transcript'):return outreach.hold('Missing permitted podcast source')
    if apollo:
        try:
            confirmed=connectors.apollo_match(row['person'],row['domain'])
        except ValueError:
            return outreach.hold('Apollo did not confirm a unique match. Check the provider before retrying.')
        expected=dict(name=row['person'],domain=row['domain'],title=row['job_title'])
        if not isinstance(confirmed,dict) or any(
            str(confirmed.get(k,'')).strip().casefold()!=v.strip().casefold() for k,v in expected.items()):
            return outreach.hold('Review differing Apollo name, domain or role before drafting')
    if github:row['commits']=connectors.github_commits(row['repo'],row['github_login'],authorized=True)
    draft=outreach.render(row,model or policy(),mode,engine,guidance=guidance,profile=profile,as_of=as_of)
    if draft['status']!='draft':return draft
    by_variant = [feedback_stubs(row,draft,v) for v in draft['variants']]
    draft.update(feedback=by_variant[0],variant_feedback=by_variant,record_id=row['id'],
                 person=row['person'] if tier=='A' else '',studio=row['studio'],domain=row['domain'],
                 title=row['job_title'] if tier=='A' else 'Business route',
                 reviewed_on=row.get('reviewed_on'),apollo_checked=apollo)
    draft['research_snapshot']=inputs
    draft['outreach_review']='pending'
    draft['sending_enabled']=False
    if guidance:
        draft['call_guidance']=dict(agents=sorted(guidance.enabled),preview=guidance.preview)
        if guidance.actions:
            from .agents import choices
            draft['call_guidance'].update(actions=guidance.actions, topic=guidance.context.focus,
                practice=choices.rehearsal(guidance.context.focus, guidance.actions["coach"]))
        draft['reason']='Offline comparison only. No export.'
        if guidance.enabled or guidance.actions:
            # A guided variant gets credit only in its versioned publisher comparison.
            draft['feedback']=[]
            draft['variant_feedback']=[[] for variant in draft['variants']]
    draft['snapshot']=snapshot(draft)
    return draft
def publish_review(file,prospect,*,live=False,confirm='',ledger=Path('private/clay-log')):
    """No outbound provider. A reviewed, exact stored draft may be handed to a human queue."""
    from .handoff import destination_ok
    if not live or not confirm:raise ValueError('Pass --live and --confirm DRAFT_ID only for a manual-review Clay table')
    d=read(file);row=read(prospect)
    if 'route_proof' in row:
        raise ValueError('Case review stays local.')
    if d.get('evidence_tier','A')!='A' or row.get('evidence_tier','A')!='A':
        raise ValueError('Role-inbox drafts stay in local review.')
    if 'call_guidance' in d:raise ValueError('Call-guided comparisons cannot be exported.')
    if not destination_ok(row):raise ValueError('Confirm an isolated, manual-only destination first.')
    if d.get('snapshot')!=snapshot(d):raise ValueError('Draft was modified after generation. Regenerate and review.')
    if d.get('research_snapshot')!=research_snapshot(row):
        raise ValueError('Scope, evidence or permissions changed. Regenerate and review.')
    mode=d.get('mode')
    if d.get('status')!='draft' or mode not in ('business','partner') or confirm!=d.get('record_id') or confirm!=row.get('id'):
        raise ValueError('Mismatch or blocked draft')
    if not re.fullmatch('[A-Za-z0-9_-]{2,80}',confirm) or row['domain'].lower().endswith(('.example','.invalid','.test')):
        raise ValueError('Use a unique non-test identifier and real approved company domain')
    if (outreach.validate(row,mode) or row.get('external_processing_allowed') is not True
          or not d.get('apollo_checked') or row.get('clay_review_allowed') is not True
          or any(row.get(k)!=d.get(k) for k in ['studio','person','domain','reviewed_on'])
          or row.get('job_title')!=d.get('title')):
        raise ValueError('Recheck consent, identity, Apollo title, permissions and draft metadata')
    if not d.get('body') or not d.get('subject') or len(d.get('evidence',[]))!=2:raise ValueError('Missing draft evidence')
    urls=[x['url'] for x in d['evidence']]
    if mode=='business' and any('github' in outreach.origin(u) for u in urls):
        raise ValueError('No GitHub data in cold outreach')
    payload=dict(studio=d['studio'],person=d['person'],title=d['title'],subject=d['subject'],body=d['body'],
                 status='review_only',draft_id=confirm,source_urls=urls)
    ledger=Path(ledger);ledger.mkdir(parents=True,exist_ok=True)
    marker=ledger/(confirm+'.json')
    try:
        with marker.open('x') as f:f.write('{"status":"attempted"}')
    except FileExistsError:raise ValueError('Already attempted. Inspect Clay before retrying.') from None
    try:
        receipt=connectors.clay_push(payload)
    except (OSError, ValueError):
        write(marker,{'status':'unknown','draft_id':confirm,'automatic_retry':False})
        raise
    write(marker,receipt)
    return receipt

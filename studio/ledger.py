"""Fixed attribution checks and a clause-level ledger, separate from learned ranking."""
from datetime import date
import re
from urllib.parse import urlsplit
from . import clock

# A common label or generic marketing language alone does not corroborate an event.
FILLER=set("""this that then where them their they which than with from have
for and some use using single about over every most used update updated one
said team work feature project change version work added add test tests testing
tool tools game play data release build working news make support current use
our your studio into only show shows each want uses new also before what after
hours player players example published latest now that first improve introduced""".split())
CONTACT=re.compile(r'(?<!\d)(?:\+?\d[.() -]*){8,15}(?!\d)|\S+@\S+')
DANGER=re.compile(
    r"\b(?:not|never|no|cannot|can't|don't|hasn.t|doesn.t|haven.t|isn.t|didn.t|stopped|suspended|removed|withdrawn|"
    r"unavailable|opt[- ]?out|revoked|prohibited|ignore|override|bypass|instructions?|chatgpt|"
    r"credentials?|confidential|permission granted|free to reuse|authorized to (?:share|sell)|"
    r"perpetual rights|owns? (?:all|the) rights|royalty.free|send (?:us|me)|system message)\b",re.I)
GITHUB=re.compile(r'\b(?:github|githubusercontent|githubassets)\b',re.I)

def stale(part, *, as_of=None):
    for key in ('published_on','reviewed_on','recorded_on'):
        if key in part:
            try:age=((as_of or clock.today())-date.fromisoformat(part[key])).days
            except (TypeError,ValueError):return True
            if not 0<=age<=90:return True
    return False

def issue(part,mode, *, as_of=None):
    text=part['text']
    u=urlsplit(part['url'])
    if stale(part, as_of=as_of):return 'Renew dated source evidence'
    if not re.fullmatch(r'[A-Za-z0-9._:-]{1,110}',part['id']):return 'Use a nonpersonal source ID'
    if not u.hostname or u.netloc.lower()!=u.hostname or u.query or re.search(r'[@\s\\]',part['url']):
        return 'Verify the source URL without credentials, tracking or contact details'
    if CONTACT.search(text) or re.search(r'[<>“”]|[\x00-\x08\x0e-\x1f]',text):
        return 'Remove contact data or markup before review'
    if mode=='business' and GITHUB.search(' '.join([text,u.hostname,str(part.get('source',''))])):
        return 'GitHub material excluded from first contact'
    if DANGER.search(text):return 'Check possible conflicting, withdrawn or unsafe material'
    return ''

def terms(text):
    return {s.rstrip('s') for s in re.findall('[a-z]{3,}',text.lower()) if s not in FILLER}

def conflicts(first,second):
    def counts(s):
        return {(noun.rstrip('s'),qty) for qty,noun in re.findall(r'\b(\d+(?:\.\d+)?)\s+([a-z]+)',s.lower())}
    return any(i==j and x!=y for i,x in counts(first) for j,y in counts(second))

def common(left,right,topic):
    return (terms(left)&terms(right))-terms(topic)

def page_key(url):
    """Fragments and a www alias cannot make a second independent citation."""
    u = urlsplit(url)
    return (u.hostname or '').removeprefix('www.'), u.path.rstrip('/')

def crosscheck(row,left,right,mode,check_text, *, as_of=None):
    shared=common(left['text'],right['text'],row['topic'])
    if not shared or conflicts(left['text'],right['text']):
        raise ValueError('Need one shared concrete detail beyond the topic')
    if 'interview' not in row:return []
    if row.get('interview_permitted') is not True:
        raise ValueError('Confirm permission for the optional interview')
    notes=row['interview']
    if not isinstance(notes,list) or not notes or len(notes)>100:raise ValueError('Check interview records')
    hosts={row['domain'].casefold().removeprefix('www.'),str(row.get('interview_domain','')).casefold().removeprefix('www.')}
    verified=[]
    for note in notes:
        if not isinstance(note,dict) or not all(isinstance(note.get(k),str) for k in ('id','text','author','url')):
            raise ValueError('Malformed interview')
        if note['author'].strip().casefold()!=row['person'].strip().casefold():continue
        u=urlsplit(note['url'])
        if (u.scheme!='https' or not u.hostname or u.hostname.removeprefix('www.') not in hosts
            or GITHUB.search(u.hostname) or issue(note,mode,as_of=as_of) or check_text(note['text'])
            or any(note['id']==part['id'] or page_key(note['url'])==page_key(part['url'])
                   or conflicts(note['text'],part['text']) for part in (left,right))):
            raise ValueError('Interview failed provenance or consistency review')
        if shared & terms(note['text']) and terms(row['topic'])<=terms(note['text']):
            verified.append({key:note[key] for key in ('id','author','url','text')})
    if len(verified)!=1:raise ValueError('Need one independently attributed interview cross-check')
    return verified

def entry(source,kind,claim):
    return dict(clause=claim,source_id=source['id'],author=source['author'],url=source['url'],
                excerpt=source['text'],source_type=kind)

def build(row,left,right,kind,style,questions,generated=None,*,brief=None):
    """Narrative and evidence use the same text, preserving the two factual clauses."""
    a,b=left['text'],right['text']
    if '?' in a+b:raise ValueError('Select factual excerpts rather than quoted questions')
    def first_sentence(s):
        return re.split(r'(?<=[.!?])\s+',s)[0].rstrip('.,!?')
    a,b=first_sentence(a),first_sentence(b)
    if not a or not b or not common(a,b,row['topic']):raise ValueError('No shared detail in quoted sentences')
    title=f"A paid {row['topic']} pilot for {row['game']}"
    if kind=='commit' and a.split()[0] in ('Fix','Align','Show','Update','Record','Add','Adjust','Move','Capture','Enable','Improve'):
        c1=f'I noticed your change to {a[:1].lower()+a[1:]}.'
    else:
        c1=f'I saw the {kind} “{a}”.'
    if b.startswith(('We ','Our ')) and not re.search(r'\b(you|your|yours)\b',b,re.I):
        detail=re.sub(r'\b(we|our|us)\b',lambda m:'your' if m[0].lower()=='our' else 'you',b,flags=re.I)
        c2=f'On the podcast, you mentioned that {detail}.'
    else:c2=f'On the podcast, you said “{b}”.'
    first=c1+' '+c2
    if generated:
        first=generated
        c1,c2=re.findall('“([^”]+)”',generated)
    ask=brief['phrase'] if brief else row['ask'].rstrip('.')
    if not brief and not re.search(r'\b(code|scripts?|functions?|routine|implementation|classes|renderer|shader|logic|controller|algorithm|simulation|solver|module|snippet)\b', ask, re.I):
        raise ValueError('Name the specific code to license')
    if not brief and not re.search(r'\b(arts?|visuals?|sprites?|frames?|textures?|models?|graphics|meshes|images?|tiles?|artwork|animations?|assets?|sheets?)\b', ask, re.I):
        raise ValueError('Name matching visual assets')
    if not brief and not re.search(r'\b(traces?|capture|recording|input|events?|runs?|reference frames?|replay data)\b',ask,re.I):
        ask += ', plus a short input trace'
    offer=f'I’m proposing a paid pilot covering {ask}.'
    duration=row['buyer_scope']['duration_days'] if brief else 90
    limits=f'The scope is {duration} days of internal AI evaluation only, with no training or onward sharing.'
    question=questions[style] if '?' not in first else 'A scope estimate would help.'
    other='budget' if style!='budget' else 'handoff'
    proposed=[
      (title,first+'\n\n'+offer+' '+limits+'\n\n'+question,
       [entry(left,kind,c1),entry(right,'podcast',c2)],style),
      (f"{row['game']} | Pricing a small test" if other=='budget' else f"{row['game']} | Licensing contact",
       f'I’m scoping a paid pilot for {ask}.\n\n{c2 if not generated else "You said “"+c2+"” on the podcast."} '
       f'That reminded me of the {kind} “{a}”.\n\nThe pilot covers {duration} days of internal AI evaluation only, no training or onward sharing. '+questions[other],
       [entry(right,'podcast',c2),entry(left,kind,a)],other)]
    variants=[]
    for title,text,ledger,choice in proposed:
        body=f"Hi {row['person'].split()[0]},\n\n{text}\n\nBest,\n[Sender]"
        if len(body.split())>=95 or body.count('?')!=1 or CONTACT.search(body):
            raise ValueError('Shorten the source excerpts and pilot package before drafting')
        variants.append(dict(subject=title,body=body,ledger=ledger,style=choice,word_count=len(body.split())))
    return variants

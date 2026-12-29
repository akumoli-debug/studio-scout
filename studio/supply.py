"""Offline intake of previously reviewed public metadata, with a traceable company roll-up."""
from __future__ import annotations

import argparse
import csv
import json
import re
import unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path

from . import clock, deals, discovery, offers
from .eligibility import suppressed

ROOT = Path(__file__).resolve().parents[1]
SLOTS = ('code', 'art', 'trace')
POINTS = {'offered': 25, 'documented': 12, 'unknown': 0, 'contractor': 0, 'excluded': 0}
CHANNELS = ('Steam', 'Epic', 'Direct catalog', 'Licensing page')
REQUIRED = ('channel', 'title', 'developer', 'publisher', 'domain', 'listing_url',
            'terms_url', 'contact_page', 'evidence_date')
OPTIONAL = ('legal_entity', 'aliases', 'parent', 'contact', 'contact_name',
            'licensing_desk', 'code', 'art', 'trace', 'request', 'risk')
# Conservative annotations on the bundled snapshot only. No new lookup.
# These describe supply clues. No seed has a confirmed matching trace or commercial AI grant.
# No repository metadata contributes to ranking or outreach.
SEED_NOTES = {
    'Catafractum': ('offered', 'offered', True),
    'Polar Games': ('offered', 'offered', True),
    'Ravalmatic': ('offered', 'unknown', True),
    'Bohemia Interactive': ('unknown', 'documented', True),
    'Frictional Games': ('documented', 'documented', False),
    'Blendo Games': ('unknown', 'documented', False),
    'Wolfire Games': ('unknown', 'documented', False),
    'Croteam': ('unknown', 'unknown', True),
}
COLUMNS = ('Rank', 'Batch', 'Studio', 'Title', 'Source', 'Priority score', 'Contact lead',
           'Published route', 'Contact status', 'Next action', 'Code', 'Art', 'Trace',
           'Evidence behind score', 'Pilot to discuss', 'Open question', 'Contact page',
           'Supply evidence', 'Terms or offer page', 'Additional evidence', 'Company domain',
           'Publisher labels', 'Contracting entity', 'Related company review',
           'All titles', 'All studio labels', 'Signatory', 'Rights', 'Evidence date', 'Provenance')
AUDIT = ('Input', 'Studio label', 'Title', 'Publishers', 'Entity supplied', 'Group', 'Action',
         'Reason', 'Source', 'Contact page', 'Evidence date', 'Provenance')
REVIEW = ('Studio', 'All titles', 'Publisher labels', 'Contracting entity', 'Related company review', 'Supply evidence')


def website(value):
    host = deals._host(value)
    if not host or 'github' in host or not discovery.valid(value):
        raise ValueError('Supply a public HTTPS company, catalog or store URL.')
    return host


def seed(path=ROOT/'data'/'studios.json'):
    """Preserve unknown fields as unknown. Nothing in this intake is a signatory check."""
    for index, old in enumerate(json.loads(Path(path).read_text(encoding='utf8')), 1):
        row = dict(old)
        name = old['studio']
        sources = [s for s in old['sources'] if 'github' not in deals._host(s['url'])]
        page = old['source_contact']
        code, art, desk = SEED_NOTES.get(name, ('unknown', 'unknown', False))
        offer = next((s['url'] for s in sources if any(word in s['label'].lower()
                      for word in ('terms', 'license and email', 'licensing offer', 'source pricing',
                                   'ownership', 'licensed data'))), '')
        if name == 'Catafractum':
            offer = next(s['url'] for s in sources if s['label'] == 'Player terms')
        # Don't carry repository observations into the business prospect output.
        if len(sources) != len(old['sources']):
            row['risk'] = 'Confirm code and art availability directly. Ask who controls each file.'
        if name == 'Blendo Games':
            row['risk'] = 'Check the co-publisher and the separate art book agreement.'
        yield dict(row, sources=sources, input_id=f'prior-{index}', domain=website(page),
                   code=code, art=art, trace='unknown', desk=desk, evidence_date='',
                   origin='Prior research, exact date unavailable. Recheck before use.',
                   publisher='Klei Publishing' if name == 'Blendo Games' else '',
                   offer=offer, listing=sources[0]['url'],
                   route='Licensing page' if old['route']=='Source release' else old['route'])


def parse_row(d, line, *, as_of=None):
    if not d['developer'] or not deals._company(d['developer']) or not d['title']:
        raise ValueError('Name one developer and title per row.')
    domain=d['domain'].lower().removeprefix('www.')
    if not domain or website('https://'+domain)!=domain:
        raise ValueError('Expected a bare company domain.')
    channel=d['channel']
    host=website(d['listing_url'])
    if channel not in CHANNELS or (channel in ('Steam','Epic') and deals._STORES.get(host)!=channel):
        raise ValueError('Check channel and store domain.')
    if channel not in ('Steam','Epic') and host in deals._STORES:
        raise ValueError('Use the matching storefront channel.')
    if d['evidence_date']:
        checked=date.fromisoformat(d['evidence_date'])
        if checked.isoformat()!=d['evidence_date'] or checked>(as_of or clock.today()):
            raise ValueError('Expected a past or current ISO date.')
    links=[{'label':channel,'url':d['listing_url']}]
    for k in ('terms_url','contact_page'):
        if d[k]:
            website(d[k])
            links.append({'label':k,'url':d[k]})
    if d.get('contact') and not d['contact_page']:
        raise ValueError('A contact must have a published business page.')
    if d.get('contact_name') and not d['contact_page']:
        raise ValueError('A contact lead must have a published business page.')
    if d.get('contact') and not deals._EMAIL.fullmatch(d['contact']) and d['contact']!=d['contact_page']:
        raise ValueError('Use the published contact page or a role address listed on it.')
    slots={k:d.get(k,'').lower() or 'unknown' for k in SLOTS}
    if any(v not in POINTS for v in slots.values()):
        raise ValueError('Supply an allowed evidence label per asset.')
    if d.get('licensing_desk','').lower() not in ('yes','no',''):
        raise ValueError('Expected yes or no for licensing_desk.')
    return dict(studio=d['developer'], game=d['title'], publisher=d['publisher'], domain=domain,
                official_url='https://'+domain, route=channel, listing=d['listing_url'],
                offer=d['terms_url'], sources=links, evidence_date=d['evidence_date'],
                source_contact=d['contact_page'], contact=d.get('contact') or d['contact_page'],
                person=d.get('contact_name',''), legal_entity=d.get('legal_entity',''),
                aliases=d.get('aliases',''), parent=d.get('parent',''), ask=d.get('request',''),
                risk=d.get('risk',''), desk=d.get('licensing_desk','').lower()=='yes',
                origin='Operator-supplied public export. No fresh checks.',
                input_id=f'csv-{line}', **slots)


def intake(path, *, as_of=None):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        rows=csv.DictReader(f)
        fields=rows.fieldnames or []
        if len(set(fields))!=len(fields) or not set(REQUIRED)<=set(fields) or set(fields)-set(REQUIRED+OPTIONAL):
            raise ValueError('Invalid intake header. See SUPPLY.md for exact columns.')
        for d in rows:
            if None in d or any(v is None for v in d.values()):
                raise ValueError(f'CSV line {rows.line_num} has the wrong number of fields.')
            try:
                yield parse_row({k:v.strip() for k,v in d.items()}, rows.line_num, as_of=as_of)
            except ValueError as exc:
                raise ValueError(f'CSV line {rows.line_num}. {exc}') from None


def labels(row):
    return set(filter(None,map(deals._company,[row['studio'],*row.get('aliases','').split('|')])))


def legal_key(row):
    # Preserve company-type suffixes. Studio LLC and Studio Inc may be unrelated.
    value=unicodedata.normalize("NFKC",row.get('legal_entity','')).casefold()
    return re.sub(r"[^\w]+", "", value.replace('&', 'and'))


def group_rows(rows):
    """Combine explicit entities. Ambiguous matches across records go to a human."""
    mappings=defaultdict(set)
    domains=defaultdict(set)
    for r in rows:
        entity=legal_key(r)
        for label in labels(r):
            domains[label].add(r['domain'])
            if entity:
                mappings[label].add(entity)
    groups=defaultdict(list)
    issues=defaultdict(set)
    for r in rows:
        names=labels(r)
        explicit=legal_key(r)
        entities=set().union(*(mappings[n] for n in names))
        conflict=any(len(domains[n])>1 for n in names)
        if explicit:
            key='entity/'+explicit
            reason='Supplied contracting entity'
        elif len(entities)==1 and not conflict:
            key='entity/'+next(iter(entities))
            reason='One matching label and domain for supplied entity'
        else:
            key='label/'+deals._company(r['studio'])+'/'+r['domain']
            reason='Provisional studio and domain match'
        if len(entities)>1 or conflict:
            issues[key].add('Similar labels point to different entities or domains')
        if r.get('aliases') and not explicit:
            issues[key].add('Confirm aliases with a legal entity')
        if r.get('parent'):
            issues[key].add('Confirm parent relationship with '+r['parent'])
        groups[key].append((r,reason))
    overlap=defaultdict(set)
    display={}
    for key,items in groups.items():
        for r,_ in items:
            labels_to_check=[('domain',r['domain'])]
            labels_to_check += [('publisher',p.strip()) for p in r.get('publisher','').split('|') if p.strip()]
            for kind,value in labels_to_check:
                token=(kind,value if kind=='domain' else deals._company(value))
                overlap[token].add(key)
                display[token]=value
            for p in r.get('publisher','').split('|'):
                if p.strip() and deals._company(p) not in labels(r):
                    issues[key].add('Confirm publisher permissions for '+p.strip())
    for token,keys in overlap.items():
        if len(keys)>1:
            for key in keys:
                issues[key].add('Shared '+token[0]+' '+display[token]+'. Check separate counterparties')
    return groups,issues


def score(r, *, profile=None):
    brief=offers.load(profile)
    excluded=offers.exclusion(r, profile)
    if excluded:
        return 0,0,excluded
    route=deals.route(r)
    slots=tuple(k for k in SLOTS if k in brief["required_kinds"])
    values={k:POINTS[r[k]] for k in slots}
    if brief["id"] in offers.STUDIO_PROFILES:
        values['reviewed studio fit']=offers.fit_points(r,profile)
    if route['status']=='unverified':
        values['cited route']=10
        if r['desk']:values['licensing desk']=5
    if r['route']=='Direct catalog' and brief["id"]==offers.LEGACY:values['catalog']=10
    details=' + '.join(f'{value} {key}' for key,value in values.items())
    blocked=any(r[k] in ('contractor','excluded') for k in slots)
    return int(not blocked and route['status']=='unverified'),sum(values.values()),details


def join(values):
    return ' | '.join(sorted({v for v in values if v}))


def summarize(items,problems, *, profile=None):
    brief=offers.load(profile)
    chosen=max((r for r,_ in items),key=lambda r:(not offers.exclusion(r,profile),
                *score(r, profile=profile)[:2],r['evidence_date']))
    rows=[entry[0] for entry in items]
    active,points,details=score(chosen, profile=profile)
    if any('Similar labels' in issue for issue in problems):active=0
    contact=deals.route(chosen)
    unresolved=[k for k in SLOTS if k in brief["required_kinds"] and chosen[k] in ('excluded','contractor')]
    if any(suppressed(r) for r in rows):
        active=0
        action='Hold. Resolve the group suppression record.'
        contact=dict(contact='',status='hold')
    elif offers.exclusion(chosen,profile):
        action=details
        contact=dict(contact='',status='excluded')
    elif any('Similar labels' in issue for issue in problems):
        action='Hold. Resolve the competing developer labels before outreach.'
    elif unresolved:
        action='Hold. Identify the separate rights holder for '+', '.join(unresolved)+' before requesting the package.'
    elif contact['status']=='hold':
        action='Hold. '+contact['reason']
    elif brief["id"]!=offers.LEGACY:
        action='Review the title and the authority to discuss '+brief["phrase"]+'.'
    else:
        action='Verify the published '+('licensing' if chosen['desk'] else 'business')+' route. Ask who can quote code, original visuals and matching replay traces.'
    links=[s['url'] for s in chosen['sources'] if s['url'] not in {chosen['listing'],chosen['source_contact'],chosen['offer']}]
    data={
        'Studio':chosen['studio'],'Title':chosen['game'],'Source':chosen['route'],
        'Priority score':points, 'Contact lead':chosen.get('person') or 'Request licensing lead',
        'Published route':contact['contact'], 'Contact status':contact['status'].capitalize(),
        'Next action':action, 'Evidence behind score':details,
        'Pilot to discuss':chosen.get('ask','') if brief['id']==offers.LEGACY else brief['phrase'],
        'Open question':chosen.get('risk',''),
        'Contact page':chosen['source_contact'],'Supply evidence':chosen['listing'],
        'Terms or offer page':chosen['offer'],'Additional evidence':join(links),
        'Company domain':chosen['domain'],
        'Publisher labels':join(p.strip() for r in rows for p in r.get('publisher','').split('|')),
        'Contracting entity':join(r.get('legal_entity') for r in rows) or 'Unverified',
        'Related company review':join(problems),'All titles':join(r['game'] for r in rows),
        'All studio labels':join(r['studio'] for r in rows),
        'Signatory':'Unverified','Rights':'Hold pending file-level review',
        'Evidence date':chosen['evidence_date'],'Provenance':chosen['origin'],
        **{k.title():chosen[k] for k in SLOTS}}
    return active, data, chosen


def rank(rows, *, profile=None):
    groups,issues=group_rows(list(rows))
    scored=[];audit=[]
    for key,items in groups.items():
        active,data,chosen=summarize(items,issues[key],profile=profile)
        scored.append((active,data))
        for r,reason in items:
            audit.append(dict(zip(AUDIT,[r['input_id'],r['studio'],r['game'],r.get('publisher',''),
              r.get('legal_entity',''),key,'Representative' if r is chosen else 'Merged',reason,
              r['listing'],r['source_contact'],r['evidence_date'],r['origin']])))
    scored.sort(key=lambda x:(-x[0],-x[1]['Priority score'],x[1]['Studio'].casefold()))
    ranked=[]
    for i,(active,row) in enumerate(scored,1):
        batch='Priority' if active and i<=10 else 'Reserve' if active else 'Hold'
        if row['Contact status']=='Excluded':
            batch='Excluded'
        ranked.append({'Rank':i,'Batch':batch,**row})
    return ranked,audit


def emit(path,columns,rows):
    def safe(value):
        s=str(value)
        return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(columns)
        for row in rows:writer.writerow([safe(row[c]) for c in columns])


def export(rows,out, *, profile=None):
    ranked,audit=rank(rows,profile=profile)
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    emit(out/'ranked.csv',COLUMNS,ranked)
    emit(out/'top_ten.csv',COLUMNS,[r for r in ranked if r['Batch']=='Priority'])
    emit(out/'reserves.csv',COLUMNS,[r for r in ranked if r['Batch']!='Priority'])
    emit(out/'parent_review.csv',REVIEW,[r for r in ranked if r['Related company review']])
    emit(out/'merge_audit.csv',AUDIT,audit)
    return ranked


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv',type=Path,help='Local, approved CSV with the documented header')
    parser.add_argument('--csv-only',action='store_true',help='Exclude the earlier 13 records')
    parser.add_argument('--out',type=Path,default=Path('demo/supply'))
    parser.add_argument('--profile', choices=offers.IDS, default=offers.LEGACY)
    args=parser.parse_args()
    if args.csv_only and not args.csv:parser.error('--csv-only requires --csv')
    if args.profile!=offers.LEGACY and args.out.resolve().is_relative_to(ROOT/'demo'):
        parser.error('Choose a fresh --out outside demo/ for another profile.')
    rows=[] if args.csv_only else list(seed())
    try:
        if args.csv:rows.extend(intake(args.csv))
        ranked=export(rows,args.out,profile=args.profile)
    except (OSError,ValueError,csv.Error) as exc:parser.error(str(exc))
    print(f"{len(rows)} input records, {len(ranked)} candidate groups, "
          f"{sum(r['Batch']=='Priority' for r in ranked)} priority leads, "
          f"{sum(bool(r['Related company review']) for r in ranked)} in relationship review, "
          f"zero confirmed rights. Output {args.out}")


if __name__=='__main__':
    main()

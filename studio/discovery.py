"""Optional query planner with a manual research handoff."""
import json,os,re,urllib.request,urllib.parse,time
def valid(link):
    u=urllib.parse.urlsplit(link)
    return u.scheme=="https" and bool(u.hostname) and not (u.username or u.password)
def queries(channel,term):
    source={'steam':'site:store.steampowered.com/app/ "Developer" "Publisher"',
        'epic':'site:store.epicgames.com/en-US/p/ "Developer" "Publisher"',
        'code':'"source code" "assets" game "license" -tutorial',
        'direct':'"HTML5 games" "source code" licensing contact studio',
        'upgrade':'"source code" ("source upgrade" OR "supporter pack") game developer',
        'project':'game studio "project files" ("teaching pack" OR "full project")',
        'store':'"source code" game studio ("Steam edition" OR "second storefront")',
        'updates':'game studio ("source updates" OR "updated source") "project files"',
        'archive':'game "source collection" OR "paid archive" studio assets licensing'}
    if channel not in source: raise ValueError('Choose an available discovery channel.')
    return f"{source[channel]} {term}".strip()
def evidence(title,body):
    words=(title+' '+body).casefold()
    rules=[('license lead',r'licensing inquiries|business .{0,5}licensing|corporate/licensing|custom licen[cs]|case.by.case|license enquiries'),
           ('code signal',r'source code|source release|open.source|scripts'),
           ('art signal',r'artwork|graphics|sprites|assets|textures|models'),
           ('rights review',r'permission|proprietary|separate|non.commercial|excluded|third.party|reserved|restrictions'),
           ('contact route',r'contact|business inquiries|licensing@|business@|partnerships@|sales@')]
    return [tag for tag,pat in rules if re.search(pat,words)]
def clean(s):
    return re.sub(r'\s+',' ',re.sub(r'<[^>]*>|[\x00-\x1f\x7f-\x9f]',' ',s)).strip()
def inspect_results(payload,seen):
    found=[]
    for x in payload.get('web',{}).get('results',[]):
        url=x.get('url','').split('#')[0]
        if not valid(url) or url in seen: continue
        seen.add(url)
        title,body=clean(x.get('title','')),clean(x.get('description',''))
        tags=evidence(title,body)
        found.append(dict(url=url,title=title,tags=tags))
    return sorted(found,key=lambda d:('license lead' not in d['tags'],-len(d['tags'])))
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*_): return None
def live(query):
    token=os.environ.get('BRAVE_SEARCH_API_KEY','').strip()
    if not token: raise ValueError('Set BRAVE_SEARCH_API_KEY or omit --live for an offline query plan.')
    args=urllib.parse.urlencode(dict(q=query,count=6,result_filter='web',text_decorations='false'))
    request=urllib.request.Request('https://api.search.brave.com/res/v1/web/search?'+args,
                   headers={'X-Subscription-Token':token,'Accept':'application/json'})
    with urllib.request.build_opener(NoRedirect).open(request,timeout=15) as res:
        return json.load(res)
def plan(channel,term,studio='',official=''):
    tasks=[('Find candidates',queries(channel,term))]
    if studio:
        scope=f'site:{official} ' if official else ''
        tasks.extend([('Identify a route',f'{scope}"{studio}" licensing business contact partnerships'),
          ('Find rights caveats',f'{scope}"{studio}" "{term}" "source code" assets license art')])
    return tasks
def discover(a):
    if a.domain and (not a.studio or not re.fullmatch(r'[a-zA-Z0-9.-]+\.[A-Za-z]{2,}',a.domain)):
        raise ValueError('Supply --studio and a bare official domain, e.g. innersloth.com')
    if max(len(a.term),len(a.studio),len(a.domain))>110: raise ValueError('Use short public search terms')
    seen=set()
    tasks=[]
    for i,(label,q) in enumerate(plan(a.channel,a.term,a.studio,a.domain)):
        print(label, ' / ',q)
        hits=[]
        if a.live:
            if i:time.sleep(1.1)
            hits=inspect_results(live(q),seen)
            for item in hits:
                print('  ',item['title'],' / ', ', '.join(item['tags']) or 'unclassified','\n    ',clean(item['url']))
            if not hits: print('   No new pages. Check the query.')
        tasks.append(dict(label=label,query=q,hits=hits))
    print('Review the primary pages and publisher relationships by hand. Matches do not establish authority or permission.')
    return tasks

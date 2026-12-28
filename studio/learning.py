"""Small online logistic models with no dependencies. Each learner has a separate target."""
import copy
import math
import random

STYLES=('scope','handoff','budget')
def predict(w,x):
    z=sum(w.get(k,0.0)*v for k,v in x.items())
    return 1/(1+math.exp(-max(-35,min(z,35))))

def update(w,x,y,step=.15):
    err=float(y)-predict(w,x)
    for key,val in x.items():
        w[key]=max(-6,min(6,w.get(key,0)*.999+step*err*val))

def style_x(role,style):
    if role not in ('creative','technical','commercial') or style not in STYLES:
        raise ValueError('Bad role or style')
    return {'base':1,style:1,role+'-'+style:1}

def persona(title):
    t=title.lower()
    if any(x in t for x in ('engineer','developer','programmer','technical','technology','cto')):return 'technical'
    if any(x in t for x in ('business','sales','commercial','licens','partner')):return 'commercial'
    return 'creative'

def pick_style(weights,role):
    return max(STYLES,key=lambda s:predict(weights,style_x(role,s)))

def policy():
    return {'pair':{},'style':{},'lead':{}}

def fit(old,pairs,leads,styles,seed):
    w=copy.deepcopy(old)
    rng=random.Random(seed)
    for name,samples,step in [('pair',pairs,.17),('lead',leads,.13),('style',styles,.19)]:
        samples=list(samples)
        rng.shuffle(samples)
        for x,y in samples: update(w[name],x,y,step)
    return w

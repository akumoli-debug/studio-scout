"""Local resolution for ambiguous Clay attempts. No HTTP functionality."""
from . import clock
from pathlib import Path
import re
from .review import read,write

def destination_ok(row):
    desk=row.get('review_destination')
    return (isinstance(desk,dict) and desk.get('mode')=='manual_review'
            and desk.get('sequences_enabled') is False and desk.get('downstream_automation') is False)

def resolve(folder, draft_id, decision, reference):
    """Document what an operator saw. Never retry, reopen a marker or perform I/O outside folder."""
    if not re.fullmatch('[A-Za-z0-9_-]{2,80}',draft_id) or not re.fullmatch('[A-Za-z0-9_-]{2,80}',reference):
        raise ValueError('Use short nonpersonal IDs.')
    if decision not in ('confirmed_present','confirmed_absent','abandon'):raise ValueError('Unknown resolution')
    file=Path(folder)/(draft_id+'.json')
    data=read(file)
    if data.get('status') not in ('attempted','unknown','failed'):raise ValueError('Attempt is already resolved.')
    receipt=Path(folder)/(draft_id+'.resolution.json')
    with receipt.open('x',encoding='utf-8') as stream:
        import json
        json.dump({'draft_id':draft_id,'decision':decision,'review_ref':reference,
                   'prior':data['status'],'at':clock.now().isoformat(),'automatic_retry':False},stream)
    return read(receipt)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder');p.add_argument('draft_id');p.add_argument('decision');p.add_argument('reference')
    print(resolve(**vars(p.parse_args())))

#!/usr/bin/env python3
"""V4.4 generic causal journal. Hash chain is tamper-evident only with external anchors."""
from __future__ import annotations
import argparse, hashlib, json, math, os, re, sys, time
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x): return hashlib.sha256(canonical(x)).hexdigest()
def key(x):
    if not isinstance(x,str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,95}',x): raise ValueError('use stable lowercase ID')
    return x
def text(x):
    if not isinstance(x,str) or not x.strip(): raise ValueError('nonempty text required')
    return x.strip()
def positive(x):
    if type(x) is not int or x<1: raise ValueError('positive integer required')
    return x
def file_stamp(root, path):
    p=(Path(root)/path).resolve(); root=Path(root).resolve()
    if not p.is_relative_to(root) or not p.is_file() or p.stat().st_size==0: raise ValueError('missing/invalid evidence file')
    with p.open('rb') as f: h=hashlib.file_digest(f,'sha256').hexdigest()
    return {'path':p.relative_to(root).as_posix(),'sha256':h}
@contextmanager
def lock(path):
    p=Path(str(path)+'.lock'); fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
    try: yield
    finally: p.unlink(missing_ok=True)
def state(events):
    s={'limits':{},'issues':{},'attempts':{},'extensions':[],'knowledge':[],'head':'0'*64}
    for n,e in enumerate(events,1):
        if e['seq']!=n or e['prev']!=s['head'] or e['hash']!=digest({k:v for k,v in e.items() if k!='hash'}): raise ValueError('journal hash-chain invalid')
        s['head']=e['hash']; d=e['data']; t=e['type']
        if t=='init':
            if n!=1: raise ValueError('duplicate init')
            s['limits']=d['limits']
        elif t=='issue': s['issues'][d['id']]={**d,'status':'open','hypotheses':{},'aliases':[]}
        elif t=='alias': s['issues'][d['id']]['aliases'].append(d['alias'])
        elif t=='hypothesis': s['issues'][d['id']]['hypotheses'][d['hypothesis']]={**d,'status':'untested'}
        elif t=='reserve': s['attempts'][str(n)]={**d,'id':n,'outcome':None}
        elif t=='finish':
            a=s['attempts'][str(d['attempt'])]; a.update({k:v for k,v in d.items() if k!='evidence'}); a['result_evidence']=d['evidence']
            if d.get('causal_status'): s['issues'][a['id_issue']]['hypotheses'][a['hypothesis']]['status']=d['causal_status']
        elif t=='extend': s['extensions'].append(d)
        elif t=='resolve':
            i=s['issues'][d['id']]; i['status']=d['status']; i['resolution']=d
            if d['status']=='resolved':
                s['knowledge'].append({'id':d['id'],'status':'candidate','symptom':i['symptom'],'hypotheses':i['hypotheses'],'protected':i['protected'],'acceptance':i['acceptance'],'resolution':d,'attempts':[a for a in s['attempts'].values() if a['id_issue']==d['id']], 'notice':'Local candidate only; independent and cross-model verification required'})
        else: raise ValueError('unknown event type')
    return s

def read(path):
    p=Path(path)
    if not p.exists(): return []
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def append(path,t,d):
    events=read(path); s=state(events); e={'seq':len(events)+1,'prev':s['head'],'time':datetime.now(timezone.utc).isoformat(),'type':t,'data':d}; e['hash']=digest(e)
    with Path(path).open('a',encoding='utf-8') as f: f.write(json.dumps(e,sort_keys=True,allow_nan=False)+'\n'); f.flush(); os.fsync(f.fileno())
    return e

def init(path,run,stage,issue):
    if Path(path).exists(): raise ValueError('existing journal; never reset')
    return append(path,'init',{'limits':{'run':positive(run),'stage':positive(stage),'issue':positive(issue)}})
def issue(s,d):
    i=key(d['id']); aliases={a for x in s['issues'].values() for a in x['aliases']}
    if i in s['issues'] or i in aliases: raise ValueError('issue already exists')
    for name in ('stage','symptom','acceptance','baseline'): text(d[name])
    if not isinstance(d['protected'],list) or not d['protected'] or not all(isinstance(x,str) and x.strip() for x in d['protected']): raise ValueError('protected functionality required')
    norm=lambda v:' '.join(re.findall(r'\w+',v.casefold()))
    if any(norm(x['symptom'])==norm(d['symptom']) for x in s['issues'].values()): raise ValueError('duplicate symptom; use original issue')
    return d

def hypothesis(s,d):
    i=s['issues'][d['id']]; h=key(d['hypothesis']); key(d['family']); text(d['claim']); text(d['falsifier'])
    if i['status']!='open' or h in i['hypotheses']: raise ValueError('closed issue or duplicate hypothesis')
    if any(x['claim'].casefold().strip()==d['claim'].casefold().strip() for x in i['hypotheses'].values()): raise ValueError('duplicate causal claim')
    return d

def limits(s,i):
    base=s['limits']; st=i['stage']; ident=i['id']; a=list(s['attempts'].values())
    return {k:base[k]+sum(x['amount'] for x in s['extensions'] if x['scope']==k and (k=='run' or x['target']==(st if k=='stage' else ident)))-sum(k=='run' or (x['stage']==st if k=='stage' else x['id_issue']==ident) for x in a) for k in ('run','stage','issue')}

def reserve(s,d):
    i=s['issues'][d['id_issue']]; h=i['hypotheses'][d['hypothesis']]; key(d['method']); text(d['expected']); text(d['rollback'])
    if i['status']!='open' or h['status']=='ruled_out': raise ValueError('closed issue or ruled-out hypothesis')
    if d['stage']!=i['stage'] and not d.get('owner_change'): raise ValueError('stage change needs explanation')
    # Charge to original issue stage; owner change cannot reset counts.
    d['stage']=i['stage']
    if not isinstance(d.get('evidence'),dict) or not re.fullmatch(r'[0-9a-f]{64}',d['evidence'].get('sha256','')): raise ValueError('hashed distinguishing evidence required')
    if d['kind'] not in ('diagnosis','implementation'): raise ValueError('invalid kind')
    if any(a['outcome'] is None for a in s['attempts'].values()): raise ValueError('pending reservation')
    if min(limits(s,i).values())<=0: raise ValueError('budget exhausted; extend existing journal with authorization')
    prior=[a for a in s['attempts'].values() if a['id_issue']==i['id']]
    if any(d['evidence']['sha256'] in (a['evidence']['sha256'], a.get('result_evidence',{}).get('sha256')) for a in prior): raise ValueError('identical distinguishing evidence bytes')
    if d['kind']=='diagnosis' and any(a['kind']=='diagnosis' and a['method']==d['method'] and a['hypothesis']==d['hypothesis'] for a in prior): raise ValueError('repeat diagnosis requires a different method')
    since=[]
    for a in prior:
        if a.get('outcome')=='retained': since=[]
        else: since.append(a)
    failed=[a for a in since if a['kind']=='implementation']
    if len(failed)>=2:
        last=failed[-1]; diagnoses=[a for a in since if a['id']>last['id'] and a['kind']=='diagnosis' and a.get('outcome')=='diagnosis' and a.get('causal_status')=='confirmed' and a['method']!=last['method']]
        if d['kind']=='implementation' and not diagnoses: raise ValueError('rollback and confirm root cause with different diagnosis first')
        if d['kind']=='diagnosis' and any(a['id']>last['id'] and a['kind']=='diagnosis' and a['method']==d['method'] for a in since): raise ValueError('repeat renewed diagnosis')
    if len(failed)>=3 and d['kind']=='implementation': raise ValueError('three failed implementations; escalate or close issue')
    if d['kind']=='implementation' and h['status']!='confirmed': raise ValueError('confirm causal hypothesis before implementing')
    return d

def finish(s,d):
    a=s['attempts'][str(d['attempt'])]
    if a['outcome'] is not None: raise ValueError('already finished')
    if d['evidence']['sha256']==a['evidence']['sha256']: raise ValueError('result must be distinct evidence')
    if d['outcome'] not in ('retained','partial','rejected','inconclusive','harness-failure','environment-failure','diagnosis'): raise ValueError('unknown outcome')
    if a['kind']=='diagnosis' and d['outcome'] not in ('diagnosis','inconclusive','harness-failure','environment-failure'): raise ValueError('diagnosis outcome incompatible')
    if a['kind']=='implementation' and d['outcome']=='diagnosis': raise ValueError('implementation outcome incompatible')
    if d['outcome']=='diagnosis' and d.get('causal_status') not in ('confirmed','ruled_out','uncertain'): raise ValueError('diagnosis needs causal disposition')
    if d.get('causal_status') and d['outcome']!='diagnosis': raise ValueError('causal status requires diagnosis')
    if d['outcome']=='retained':
        if d.get('acceptance_met') is not True or d.get('protected_pass') is not True or not d.get('verification'): raise ValueError('retained requires verification and protected checks, not proxy improvement')
    if d.get('seconds') is not None and (type(d['seconds']) not in (int,float) or not math.isfinite(d['seconds']) or d['seconds']<0): raise ValueError('invalid duration telemetry')
    if d.get('tokens') is not None and (type(d['tokens']) is not int or d['tokens']<0 or d.get('usage_source') not in ('measured','estimated')): raise ValueError('invalid token telemetry')
    text(d['conclusion']); return d

def extend(s,d):
    positive(d['amount']); text(d['actor']); text(d['statement']); key(d['authorization'])
    if any(x['authorization']==d['authorization'] for x in s['extensions']): raise ValueError('authorization already used')
    if d['scope'] not in ('run','stage','issue'): raise ValueError('invalid scope')
    if d['scope']=='issue' and d['target'] not in s['issues']: raise ValueError('unknown issue')
    if d['scope']=='stage': text(d['target'])
    return d

def verify_evidence(root, events):
    errors=[]
    for event in events:
        for field in ('evidence','verification'):
            ref=event['data'].get(field)
            if isinstance(ref,dict):
                try:
                    if file_stamp(root,ref['path'])!=ref: errors.append(f"stale {field} at event {event['seq']}")
                except (ValueError,OSError,KeyError): errors.append(f"missing {field} at event {event['seq']}")
    return errors

def resolve(s,d):
    i=s['issues'][d['id']]
    if i['status']!='open' or any(a['outcome'] is None and a['id_issue']==i['id'] for a in s['attempts'].values()): raise ValueError('closed issue or pending attempt')
    if d['status']=='resolved':
        if not any(a['id_issue']==i['id'] and a['outcome']=='retained' for a in s['attempts'].values()): raise ValueError('no retained verified improvement')
        text(d['applicability']); text(d['limitations'])
    elif d['status'] in ('accepted-deviation','deferred','blocked'):
        text(d['actor']); text(d['statement']); text(d.get('owner','')); text(d.get('downstream_acceptance',''))
    else: raise ValueError('invalid disposition')
    return d

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('journal',type=Path); sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('init'); q.add_argument('--run',type=int,required=True); q.add_argument('--stage',type=int,required=True); q.add_argument('--issue',type=int,required=True)
    for c in ('issue','alias','hypothesis','reserve','finish','extend','resolve'):
        q=sub.add_parser(c); q.add_argument('payload',type=Path); q.add_argument('--root',type=Path,required=True)
    sub.add_parser('status'); sub.add_parser('knowledge'); q=sub.add_parser('resume'); q.add_argument('output',type=Path); q.add_argument('--max-bytes',type=int,default=12000)
    a=p.parse_args(argv)
    try:
        with lock(a.journal):
            if a.cmd=='init': result=init(a.journal,a.run,a.stage,a.issue)
            else:
                ev=read(a.journal)
                if not ev: raise ValueError('initialize journal first')
                s=state(ev)
                if a.cmd=='status': result=s
                elif a.cmd=='knowledge': result=s['knowledge']
                elif a.cmd=='resume':
                    active=[{**i,'remaining':limits(s,i)} for i in s['issues'].values() if i['status']=='open']; pending=[a for a in s['attempts'].values() if a['outcome'] is None]
                    latest={i['id']:[x for x in s['attempts'].values() if x['id_issue']==i['id']][-3:] for i in active}
                    result={'head':s['head'],'active':active,'pending':pending,'recent_attempts':latest,'history':str(a.journal),'next_action':'Resolve pending reservation or select an unruled hypothesis. No pending/open issue means no investigation action.'}
                    content=json.dumps(result,indent=2,ensure_ascii=False)
                    if len(content.encode())>a.max_bytes: raise ValueError('active state exceeds bound; narrow active scope; full history remains intact')
                    tmp=a.output.with_suffix(a.output.suffix+'.tmp'); tmp.write_text(content); os.replace(tmp,a.output)
                else:
                    d=json.loads(a.payload.read_text());
                    for field in ('evidence','verification'):
                        if field in d: d[field]=file_stamp(a.root,d[field])
                    if a.cmd=='alias':
                        key(d['alias']); i=s['issues'][d['id']]
                        if d['alias'] in s['issues'] or any(d['alias'] in x['aliases'] for x in s['issues'].values()): raise ValueError('duplicate alias')
                    else: d=globals()[a.cmd](s,d)
                    result=append(a.journal,a.cmd,d)
            print(json.dumps(result,indent=2,ensure_ascii=False)); return 0
    except (ValueError,KeyError,OSError,TypeError) as e: print(str(e),file=sys.stderr); return 2
if __name__=='__main__': raise SystemExit(main())

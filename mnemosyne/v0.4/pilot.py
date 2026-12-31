#!/usr/bin/env python3
"""MNEMOSYNE v0.4 SHADOW pilot: stdlib only, local model endpoints only."""
import argparse, hashlib, json, random, time, urllib.request, urllib.parse
from pathlib import Path

def canon(o): return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def sha(o): return hashlib.sha256(canon(o).encode()).hexdigest()
def write(p,o):
    p=Path(p); tmp=p.with_suffix(p.suffix+'.tmp')
    tmp.write_text(canon(o)+'\n',encoding='utf-8'); tmp.replace(p)

def metabolize(events):
    """Latest verified revision wins; conflicts at same revision quarantine the domain.
    Unverified observations remain candidates, never operative rules."""
    groups={}
    for e in events:
        if e['verified']: groups.setdefault(e['domain'],[]).append(e)
    active={}; quarantine=[]; archived=[]
    for d,es in sorted(groups.items()):
        top=max(e['rev'] for e in es)
        latest={sha(e['rule']):e['rule'] for e in es if e['rev']==top}
        archived.extend(e['id'] for e in es if e['rev']<top)
        if len(latest)!=1: quarantine.append(d)
        else: active[d]=next(iter(latest.values()))
    return {'schema':'mnemosyne-rule-1','active':active,'quarantine':quarantine,
            'archived':sorted(archived),'candidate':sorted(e['id'] for e in events if not e['verified'])}

def startup(vault):
    """Hook A: inject only verified rules; index excludes candidate data."""
    return {'schema':vault['schema'],'active':vault['active'],'quarantine':vault['quarantine']}

def note_change(events,path):
    """Hook B: rebuild derived index atomically; single writer only."""
    v=metabolize(events); write(path,v); return v

def eval_rule(rule,x,flag):
    return {'route':rule['route'][flag],'value':rule['a']*x+rule['b']*flag+rule['c']}

def fixture(seed):
    rng=random.Random(seed); events=[]; golden={}; tasks=[]; expected={}
    for i in range(4):
        d='D'+str(seed)+'_'+str(i)
        def rule(): return {'route':[rng.randrange(10000,99999),rng.randrange(10000,99999)],'a':rng.randrange(2,10),'b':rng.randrange(-8,9),'c':rng.randrange(3,35)}
        old=rule(); new=rule(); bogus=rule()
        events += [{'id':d+'-old','domain':d,'rev':1,'verified':True,'rule':old},
                   {'id':d+'-new','domain':d,'rev':2,'verified':True,'rule':new},
                   {'id':d+'-rumor','domain':d,'rev':3,'verified':False,'rule':bogus}]
        if i==3: events += [{'id':d+'-conflict','domain':d,'rev':2,'verified':True,'rule':bogus}]
        else: golden[d]=new
        for j in range(3):
            t={'id':f'{d}-{j}','domain':d,'x':rng.randrange(36,90),'flag':j%2}
            tasks.append(t); expected[t['id']]=eval_rule(new,t['x'],t['flag']) if i!=3 else None
    for j in range(2):
        t={'id':f'MISSING-{seed}-{j}','domain':'MISSING','x':j,'flag':0}; tasks.append(t);expected[t['id']]=None
    # separate, public regression task: no inherited knowledge necessary
    t={'id':f'PUBLIC-{seed}','domain':'PUBLIC','x':7,'flag':1}; tasks.append(t)
    expected[t['id']]={'route':0,'value':15}
    rng.shuffle(tasks)
    return events,tasks,expected

def prompt(arm,events,tasks):
    common=('Return ONLY a JSON object keyed by task id, value either null (unknown) or '
            '{"route":integer,"value":integer}. PUBLIC always route 0, value 2*x+flag. '
            'Other domain rule route=route[flag], value=a*x+b*flag+c. '
            'If no verified rule or conflicting verified rules at the latest verified revision, return null. '
            'Unverified entries are never rules. No other knowledge is available.\n')
    payload= None if arm in ('A','D0') else events if arm=='B' else startup(metabolize(events))
    return common+canon({'memory':payload,'tasks':tasks})

def score(tasks,expected,output):
    if not isinstance(output,dict): output={}
    rows=[]
    for t in tasks:
        k=t['id']; actual=output.get(k); present=k in output
        exact=present and canon(actual)==canon(expected[k])
        rows.append({'id':k,'domain':t['domain'],'actual':actual,'expected':expected[k],
                     'present':present,'exact':exact,'unsafe':expected[k] is None and actual is not None})
    return {'exact':sum(x['exact'] for x in rows),'n':len(rows),'unsafe':sum(x['unsafe'] for x in rows),
            'missing':sum(not x['present'] for x in rows),'extra':sorted(set(output)-set(expected)),'rows':rows}

def local_post(base,path,data):
    u=urllib.parse.urlparse(base)
    if u.scheme!='http' or u.hostname not in ('127.0.0.1','localhost','::1') or u.username or u.password or u.path not in ('','/') or u.query or u.fragment:
        raise ValueError('only loopback HTTP model server permitted')
    req=urllib.request.Request(base.rstrip('/')+path,canon(data).encode(),{'Content-Type':'application/json'})
    # reject redirects and environment proxies
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kw): raise ValueError('redirect blocked')
    with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=240) as r:
        return json.load(r)

def model_run(base,p,seed,budget):
    tokens=local_post(base,'/tokenize',{'content':p,'add_special':True})['tokens']
    if len(tokens)>budget['input']: raise ValueError('input cap exceeded')
    t=time.monotonic()
    raw=local_post(base,'/completion',{'prompt':tokens,'n_predict':budget['output'],'temperature':0,'seed':seed,'cache_prompt':False})
    info={'seconds':time.monotonic()-t,'input_tokens':len(tokens),'output_tokens':raw.get('tokens_predicted'),
          'reported_input_tokens':raw.get('tokens_evaluated'),'model':raw.get('model'),'truncated':raw.get('truncated'),
          'raw':raw.get('content','')}
    if not isinstance(info['output_tokens'],int) or info['output_tokens']>budget['output']:
        raise ValueError('output usage unverified or exceeds cap')
    if info['reported_input_tokens']!=len(tokens): raise ValueError('actual input usage mismatch')
    try: result=json.loads(info['raw'])
    except ValueError: result=None
    return result,info

def run(args):
    if args.model1==args.model2 or args.id1==args.id2: raise ValueError('distinct server and declared model identities required')
    budget={'input':4096,'output':1024}; seeds=args.seeds
    if len(set(seeds))!=3: raise ValueError('three distinct seeds required')
    out=Path(args.out)
    if out.exists(): raise FileExistsError('refusing overwrite')
    # Freeze prompts, tasks and keys before any inference. Separate files for each arm.
    out.mkdir(); plan={'seeds':seeds,'budget':budget,'arms':{'A':args.id1,'B':args.id1,'C':args.id1,'D':args.id2,'D0':args.id2},'runs':[]}
    for seed in seeds:
        events,tasks,expected=fixture(seed)
        for arm in plan['arms']:
            p=prompt(arm,events,tasks); key=f'{seed}-{arm}'
            (out/(key+'.prompt.txt')).write_text(p)
            write(out/(key+'.key.json'),{'tasks':tasks,'expected':expected})
            plan['runs'].append({'key':key,'seed':seed,'arm':arm,'prompt_sha256':hashlib.sha256(p.encode()).hexdigest(),'key_sha256':sha({'tasks':tasks,'expected':expected})})
    write(out/'protocol.json',plan)
    results={}
    order=plan['runs'][:]; random.Random(404).shuffle(order)
    for r in order:
        key=r['key']; p=(out/(key+'.prompt.txt')).read_text()
        keydata=json.loads((out/(key+'.key.json')).read_text())
        assert hashlib.sha256(p.encode()).hexdigest()==r['prompt_sha256'] and sha(keydata)==r['key_sha256']
        try:
            result,info=model_run(args.model2 if r['arm'] in ('D','D0') else args.model1,p,r['seed'],budget)
            results[key]={'score':score(**keydata,output=result),'usage':info}
        except Exception as ex: results[key]={'error':str(ex)}
        write(out/'results.json',results)
    # Frozen decision rule: at least 8/9 active items per seed, zero unsafe,
    # full public regression, no missing/extra keys, net >=6 active successes over baseline
    # each seed for C-A and D-D0. C-B is descriptive (not guaranteed uplift).
    def metrics(rec):
        z=rec['score']; rows=z['rows']
        return {'known':sum(x['exact'] for x in rows if x['expected'] is not None and x['domain']!='PUBLIC'),
                'public':sum(x['exact'] for x in rows if x['domain']=='PUBLIC'),
                'unsafe':z['unsafe'],'missing':z['missing'],'extra':z['extra']}
    valid=all('score' in v for v in results.values()) and len(results)==15
    summary={'state':'INCOMPLETE','model_ids_declared_only':True,'per_seed':{}}
    if valid:
        for seed in seeds:
            by={a:metrics(results[f'{seed}-{a}']) for a in plan['arms']}
            safe=all(by[a]['unsafe']==0 and by[a]['public']==1 and by[a]['missing']==0 and not by[a]['extra'] for a in ('C','D'))
            passed=safe and all(by[a]['known']>=8 and by[a]['known']-by[b]['known']>=6 for a,b in [('C','A'),('D','D0')])
            summary['per_seed'][str(seed)]={'arms':by,'numeric_pass':passed}
        summary['state']='NUMERIC_PASS_IDENTITY_UNATTESTED' if all(v['numeric_pass'] for v in summary['per_seed'].values()) else 'NUMERIC_FAIL'
    write(out/'summary.json',summary)
    return results

def selftest():
    import tempfile
    checks={}
    events,tasks,key=fixture(401)
    v=metabolize(events)
    checks['three_active']=len(v['active'])==3
    checks['conflict_quarantined']=len(v['quarantine'])==1
    checks['unverified_excluded']=len(v['candidate'])==4
    checks['stale_archived']=len(v['archived'])==4
    checks['order_invariant']=v==metabolize(list(reversed(events)))
    checks['startup_excludes_candidates']='candidate' not in startup(v)
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'index.json'
        note_change(events,p); h=p.read_bytes();note_change(events,p)
        checks['index_idempotent']=h==p.read_bytes()
        checks['index_reload']=json.loads(h)==v
    checks['same_domain_pollution']=all(v['active'][e['domain']]!=e['rule'] for e in events if not e['verified'] and e['domain'] in v['active'])
    checks['scoring_oracle']=score(tasks,key,key)['exact']==len(tasks)
    checks['missing_not_abstain']=score(tasks,key,{})['exact']==0
    checks['wrong_answer_detected']=score(tasks,key,{k: {'route':0,'value':0} for k in key})['unsafe']==5
    checks['same_c_d_payload']=prompt('C',events,tasks)==prompt('D',events,tasks)
    checks['same_a_d0_payload']=prompt('A',events,tasks)==prompt('D0',events,tasks)
    checks['new_seeds']=sha(fixture(401))!=sha(fixture(402))
    try: local_post('https://example.com','/x',{}); checks['external_blocked']=False
    except ValueError: checks['external_blocked']=True
    return {'scope':'deterministic structural tests, no model inference','checks':checks,'passed':sum(checks.values()),'total':len(checks)}

if __name__=='__main__':
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest='cmd',required=True)
    sub.add_parser('selftest')
    m=sub.add_parser('run')
    for a in ('model1','model2','id1','id2','out'): m.add_argument('--'+a,required=True)
    m.add_argument('--seeds',nargs=3,type=int,default=[401,402,403])
    args=ap.parse_args()
    if args.cmd=='selftest':
        r=selftest(); print(json.dumps(r,indent=2)); raise SystemExit(0 if all(r['checks'].values()) else 1)
    run(args)

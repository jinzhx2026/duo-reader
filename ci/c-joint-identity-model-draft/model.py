#!/usr/bin/env python3
"""Pure synthetic contract review for an eventual formal joint audio checker.
No trace files, device access, workflow activation or actual experiment admission.
"""
import copy
FIELDS = set('ns speaker generation span quality stage edge'.split())
STAGES = set('created mandarin otherLanguage rejected warm prepare ready synth discovery enumeration catalog tap entry request read work identifier saved automatic language manual ranked fallback regional detector unavailable selected submitted didStart range finished cancel timeout firstText lastText mismatch completedPage openSettings disappeared clearedPage studio narrated close pcm stopAccepted stopRejected didCancel retryTap stuck reset'.split())
SPANS = set('synth discovery enumeration identifier language work'.split())
ORDER = 'tap submitted didStart range stopAccepted didCancel reset cancel retryTap submitted didStart range finished submitted didStart range finished completedPage openSettings retryTap submitted didStart range openSettings cancel didCancel close'.split()

def metadata_shape(events):
    # Mirrors basic shape only. Original report() does separate span pairing.
    if type(events) is not list or not 0 < len(events) <= 10000:
        return False
    last = -1
    for e in events:
        if type(e) is not dict or set(e) != FIELDS:
            return False
        if not all(type(e[k]) is int for k in ('ns','speaker','generation','span','quality')):
            return False
        if not last <= e['ns'] <= 3600 * 10**9 or e['ns'] < 0:
            return False
        last = e['ns']
        if not all(0 <= e[k] <= 100000 for k in ('speaker','generation','span')):
            return False
        stage, edge = e['stage'], e['edge']
        if type(stage) is not str or stage not in STAGES or type(edge) is not str:
            return False
        if stage in SPANS:
            if e['span'] <= 0 or edge not in ('begin','end','empty'):
                return False
        elif e['span'] != 0 or edge != 'mark':
            return False
        if e['quality'] not in ((0,1,2) if stage in ('selected','submitted') else (-1,)):
            return False
    return True

def original_joint_model(events):
    # Exact marker/count relationships of public trigger 507561ba, L250-266.
    if not metadata_shape(events):
        return False
    kinds = [e['stage'] for e in events]
    def gens(stage):
        return [e['generation'] for e in events if e['stage']==stage]
    gs = gens('submitted')
    if len(gs)!=4 or len(set(gs))!=4 or gens('request')!=gs:
        return False
    a,b,c,d = gs
    return (
        kinds.count('tap')==1 and {'entry','request','close'} <= set(kinds)
        and gens('firstText')==[a,b,d] and gens('lastText')==[c]
        and gens('finished')==[b,c] and gens('range')==gs and gens('didStart')==gs
        and gens('stopAccepted')==[a] and gens('reset')==[a]
        and gens('cancel')==[a,d] and gens('didCancel')==[a,d]
        and not any(gens(x) for x in ('timeout','stopRejected','mismatch','stuck'))
        and [k for k in kinds if k in ORDER]==ORDER
    )

def joint_identity_model(events):
    if not original_joint_model(events):
        return False
    kinds=[e['stage'] for e in events]
    def at(stage):
        return [(i,e) for i,e in enumerate(events) if e['stage']==stage]
    def gens(stage):
        return [e['generation'] for _,e in at(stage)]
    gs=gens('submitted')
    if min(gs)<=0 or gens('selected')!=gs:
        return False
    a,b,c,d=gs
    entries=at('entry')
    if len(entries)!=1:
        return False
    en,entry=entries[0]
    req,sel,sub=map(at,('request','selected','submitted'))
    retries,finishes=map(at,('retryTap','finished'))
    if not kinds.index('tap')<en<req[0][0] or entry['speaker']<=0 or entry['speaker']!=req[0][1]['speaker']:
        return False
    # Test opens and closes settings without changing the voice profile.
    if len({e['quality'] for _,e in sel+sub})!=1:
        return False
    for i,g in enumerate(gs):
        ri,r=req[i]; si,s=sel[i]; ui,u=sub[i]
        if not en<ri<si<ui or r['speaker']<=0:
            return False
        if any(e['speaker']!=r['speaker'] for e in events if e['generation']==g):
            return False
        text=at('lastText' if g==c else 'firstText')
        ti=next(j for j,e in text if e['generation']==g)
        if not ri<ti<ui:
            return False
    if not retries[0][0]<req[1][0] or not finishes[0][0]<req[2][0] or not retries[1][0]<req[3][0]:
        return False
    # Benign unbound cleanup is not forbidden; exact attributed stage counts remain.
    return True

def fixtures():
    sequence=[('tap',0),('entry',0),('request',9),('selected',9),('firstText',9),('submitted',9),('didStart',9),('range',9),('stopAccepted',9),('didCancel',9),('reset',9),('cancel',9),('retryTap',0),('request',11),('selected',11),('firstText',11),('submitted',11),('didStart',11),('range',11),('finished',11),('request',12),('selected',12),('lastText',12),('submitted',12),('didStart',12),('range',12),('finished',12),('completedPage',0),('openSettings',0),('retryTap',0),('request',14),('selected',14),('firstText',14),('submitted',14),('didStart',14),('range',14),('openSettings',0),('cancel',14),('didCancel',14),('close',0)]
    base=[dict(stage=s,generation=g,ns=i*1000000,speaker=1 if g or s=='entry' else 0,span=0,quality=0 if s in ('selected','submitted') else -1,edge='mark') for i,(s,g) in enumerate(sequence)]
    def find(t,s,g=None):
        return next(i for i,e in enumerate(t) if e['stage']==s and (g is None or e['generation']==g))
    cases=[('accepted',base,True)]
    def add(name,mut):
        t=copy.deepcopy(base); mut(t)
        for i,e in enumerate(t): e['ns']=i*1000000
        cases.append((name,t,False))
    add('wrong didCancel speaker',lambda t:t[find(t,'didCancel')].update(speaker=2))
    add('zero generation',lambda t:[e.update(generation=0) for e in t if e['generation']==9])
    add('zero request speaker',lambda t:t[find(t,'request')].update(speaker=0))
    add('missing selected',lambda t:t.pop(find(t,'selected')))
    add('selected quality mismatch',lambda t:t[find(t,'selected')].update(quality=1))
    def early_request(t):
        old=t.pop(find(t,'request',11)); t.insert(find(t,'retryTap'),old)
    add('request before retry',early_request)
    def late_entry(t):
        old=t.pop(find(t,'entry')); t.insert(find(t,'submitted')+1,old)
    add('entry after submit',late_entry)
    add('duplicate entry',lambda t:t.insert(2,dict(t[1])))
    add('selected after close',lambda t:t.append(dict(t[find(t,'selected')])))
    return cases

if __name__=='__main__':
    for name,events,expected in fixtures():
        assert original_joint_model(events), name
        assert joint_identity_model(events) is expected, name
        print('PASS',name,'existing model accepts; supplement', 'accepts' if expected else 'rejects')

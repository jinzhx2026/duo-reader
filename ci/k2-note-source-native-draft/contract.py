"""State-only replay of independently obtained raw checkpoints. No native or writes."""
import hashlib,json,math,plistlib,uuid
TXT="落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
ALT=TXT.decode().replace("驶向灯塔","驶向灯台").encode()
DIGEST=hashlib.sha256(TXT).hexdigest();KEY='owned.'+DIGEST;REV='import-1:'+DIGEST;FILE=DIGEST+'.txt'
NOTE='K2 source guard personal note';QUOTE=TXT.decode().splitlines()[1]
STAGES=('export-confirmed','import-returned','verified-mounted','replace-background','changed-mounted','remove-background','removed-mounted','restore-background','restored-mounted')
MUTATIONS={'replace-background':(TXT,ALT),'remove-background':(ALT,None),'restore-background':(None,TXT)}
EXPECTED={'verified-mounted':TXT,'changed-mounted':ALT,'removed-mounted':None,'restored-mounted':TXT}
CALLBACKS=(('com.jin.k2note.txtcourier','export','OrbitHarbor.txt',DIGEST),('com.jin.k2note.txtcourier','reopen','OrbitHarbor.txt',DIGEST),('com.jin.duoreader','import','OrbitHarbor.txt','-'))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def unique(pairs):
 r={}
 for k,v in pairs:need(k not in r,'duplicate JSON key');r[k]=v
 return r
def obj(raw):return json.loads(raw,object_pairs_hook=unique)
def uid(x):need(type(x) is str and str(uuid.UUID(x)).upper()==x,'canonical unique UUID');return x
def num(x):need(type(x) in (int,float) and math.isfinite(x),'bounded native clock');return x
def snapshot(state,original,baseline=None,import_only=False):
 need(type(state) is dict and set(state)=={'catalog','prefs','originals'},'exact raw state fields')
 raw,pr,files=state['catalog'],state['prefs'],state['originals']
 need(type(raw) is bytes and 0<len(raw)<=2<<20 and type(pr) is bytes and len(pr)<=4<<20,'bounded raw state')
 v=obj(raw);rows=v['volumes'];need(type(rows) is list and len(rows)==1 and v.get('removed') in (None,[]),'one actual fresh owned original')
 need(all(rows[0].get(k)==x for k,x in dict(id=DIGEST,title='OrbitHarbor',file=FILE,source=None).items()),'exact actual source identity')
 need(files==({FILE:original} if original is not None else {}),'exact independently read original bytes/absence')
 prefs=plistlib.loads(pr) if pr else {};owned={k:v for k,v in prefs.items() if k.startswith('owned.')}
 if import_only:
  need(not owned,'no injected record before actual reader');return None
 need(set(owned)=={KEY,KEY+'.paragraph'} and type(owned[KEY]) is bytes and type(owned[KEY+'.paragraph']) is int and owned[KEY+'.paragraph']==1,'exact owned keys and actual anchor')
 record=obj(owned[KEY]);need(record.get('paragraphCount')==2 and record.get('page')==1 and type(record.get('visited')) is list and 1 in record['visited'],'actual verified reading position')
 notes=record.get('annotations');need(type(notes) is dict and set(notes)=={'1'},'only one actual annotation')
 note=notes['1'];need(note.get('text')==NOTE and note.get('quote')==QUOTE and note.get('capturedRevision')==REV and type(note.get('important')) is bool,'actual saved personal note and verified original')
 fact=(raw,owned)
 if baseline is not None:need(fact==baseline,'raw catalog/reading record and anchor must remain byte-identical')
 return fact
def check(rows,container,app,runner):
 """Future native adapter must bind these raw rows to exact lease/container/app/runner
 and real XCTest/actual callbacks and owned process observations. This helper
 validates state/chronology only, never creates those facts or claims native."""
 for x in (container,app,runner):uid(x)
 need(len({container,app,runner})==3 and type(rows) is list and [r['stage'] for r in rows]==list(STAGES),'exact unique nine stages')
 baseline=None;nonces=set();last=0;pid=None;prev=[]
 for r,stage in zip(rows,STAGES):
  need(set(r)=={'stage','request','ack','requestMtime','ackTime','container','app','runner','pid','callbacks','before','after'},'exact row keys')
  need((r['container'],r['app'],r['runner'])==(container,app,runner),'exact same owned container/app/runner identity')
  req=obj(r['request']);need(set(req)=={'name','nonce','time'} and req['name']==stage and type(req['time']) is str,'exact actual request')
  nonce=uid(req['nonce']);t=num(float(req['time']));mt=num(r['requestMtime']);ack=num(r['ackTime'])
  need(nonce not in nonces and r['ack']==nonce.encode() and last<t<=ack<=t+90 and abs(mt-t)<=5,'actual nonce/chronology');nonces.add(nonce);last=ack
  cb=r['callbacks'];n=2 if stage=='export-confirmed' else 3
  need(type(cb) is list and len(cb)==n and cb[:len(prev)]==prev,'cumulative callback prefix')
  prior=0
  for e,want in zip(cb,CALLBACKS):
   need(set(e)=={'bundle','event','file','digest','time'} and (e['bundle'],e['event'],e['file'],e['digest'])==want and prior<=num(e['time'])<=t+2,'actual callback identity/clock');prior=e['time']
  prev=cb
  p=r['pid'];before,after=r['before'],r['after']
  if stage=='export-confirmed':
   need(p is None and before is None and after is None,'no product before actual import');continue
  need(type(p) is int and p>0 and (pid is None or p==pid),'same actual live process across foreground/background');pid=p
  if stage=='import-returned':
   need(before==after,'stable actual import state');snapshot(before,TXT,import_only=True)
  elif stage in MUTATIONS:
   need(baseline is not None,'baseline verified note before fault');old,new=MUTATIONS[stage]
   snapshot(before,old,baseline);snapshot(after,new,baseline)
  elif stage in EXPECTED:
   need(before==after,'mounted checkpoint stable raw data')
   f=snapshot(before,EXPECTED[stage],baseline)
   if baseline is None:baseline=f
  else:raise ValueError('unknown stage')
 return dict(scope='state-only-no-native-proof',stages=len(rows),samePID=pid,recordSHA256=hashlib.sha256(baseline[1][KEY]).hexdigest(),personalNoteUnchanged=True,sourceRestored=True)

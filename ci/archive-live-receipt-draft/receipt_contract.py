"""Separate dormant D10 archive receipt schema. No encryption/decryption or pass emission."""
import re
KIND='archive-live';VERSION='D10-ARCHIVE-1'
CASE='DuoReaderUITests/ArchiveLiveRestoreTests/testArchiveRecoverRealTXT'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
ALLOWED={'archive-state.json':56<<20,'01-archive.mp4':1<<30,'pts.txt':64<<20,'decoder.json':4096,'lifecycle.json':64<<10,'cleanup.json':4096,'native-summary.json':64<<10,'visual-review.json':64<<10}
# Future exact lifecycle/visual producers are not present. Never advertise pass here.
def need(ok,msg):
    if not ok:raise ValueError(msg)
def manifest(run,commit,result,files,*,reason):
    need(type(run) is str and re.fullmatch(r'[0-9]{1,20}',run) and type(commit) is str and re.fullmatch(r'[0-9a-f]{40}',commit),'bad run identity')
    need(result in ('fail','pass') and type(files) is dict and files and set(files)<=set(ALLOWED),'receipt inventory')
    for n,d in files.items():
        need(type(d) is dict and set(d)=={'bytes','sha256'} and type(d['bytes']) is int and 0<d['bytes']<=ALLOWED[n] and type(d['sha256']) is str and re.fullmatch(r'[0-9a-f]{64}',d['sha256']),'receipt descriptor')
    need(result=='fail','positive receipt disabled pending native lifecycle and optical gate')
    need(reason in ('native-test-failed','host-state-failed','original-sample-failed','cleanup-unconfirmed','lifecycle-unavailable','visual-not-evaluated'),'bad failure reason')
    return dict(version=VERSION,kind=KIND,case=CASE,result=result,run=run,commit=commit,files=files,missing=sorted(set(ALLOWED)-set(files)),reason=reason)

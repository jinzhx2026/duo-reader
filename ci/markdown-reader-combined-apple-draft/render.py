"""Offline only: render exact reviewed prior standalone job with this frozen fixture pair."""
import hashlib,re,sys
from pathlib import Path

PRIOR='6b23cbef891a66ec46d5169877b20c592b64618439e6c879e0f088f0591ae391'
HERE=Path(__file__).resolve().parent
DRAFT='ci/markdown-reader-combined-apple-draft'
WORKFLOW='.github/workflows/duo-markdown-reader-uuid-mode-apple-v1.yml'
SUBJECT='Verify combined Markdown request UUID and mode decisions on Apple [duo-markdown-reader-uuid-mode-apple-v1]'
PINS={
'CombinedMarkdownReaderModeDecision.swift':'fce7aa46645234284e47910a35277162811fe8f3813a40a04386342485bda41b',
'main.swift':'4c83775e215ef38951382119e726d487b5d99453020bad1180c74da6d9707592',
}

def need(flag):
    if not flag: raise ValueError('exact renderer input mismatch')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def one(s,a,b):
    need(s.count(a)==1)
    return s.replace(a,b)
def emit(prior,parent,tree):
    need(digest(prior)==PRIOR)
    for n,h in PINS.items(): need(digest((HERE/n).read_bytes())==h)
    for ref in (parent,tree):need(re.fullmatch('[0-9a-f]{40}',ref))
    s=prior.decode('utf8')
    s=s.replace('.github/workflows/duo-markdown-reader-mode-apple-v1.yml',WORKFLOW)
    s=s.replace('20bddffb0c16ac467b024e99afc4627a7adc2e8c',parent).replace('ca31497b5485b4cac84dfb77761bc07fe132be60',tree)
    s=s.replace('Verify isolated Markdown reader mode decisions on Apple [duo-markdown-reader-mode-apple-v1]',SUBJECT)
    s=one(s,'Standalone Markdown reader mode decisions on Apple','Standalone Markdown request UUID and reader mode on Apple')
    s=one(s,'Exact pure reader mode decisions and public Markdown parser only','Exact pure UUID request and mode fixture only')
    s=one(s,'timeout-minutes: 12','timeout-minutes: 5')
    s=one(s,'time.monotonic()+720','time.monotonic()+300')
    s=one(s,'708<=remaining<=720','288<=remaining<=300')
    s=one(s,'/docx-renamed-searchpath.XXXXXXXX','/markdown-uuid-mode.XXXXXXXX')
    start=s.index('          cd "$work"\n          cat >')
    end=s.index('          verify_swift() {',start)
    s=s[:start]+''.join(f'          git show HEAD:{DRAFT}/{n} > "$work/{n}"\n' for n in PINS)+'          cd "$work"\n'+s[end:]
    s=one(s,'778a14d3a94e80bea286edd5fec45cf66c1144d9347f0ec9a5d7a08aeef04eb2  MarkdownReaderModeDecision.swift',
          PINS['CombinedMarkdownReaderModeDecision.swift']+'  CombinedMarkdownReaderModeDecision.swift')
    s=one(s,'057f894bb9afae8fe380c7edbe39d92ee410a039734da3dde8500ca19bdb7d73  main.swift',PINS['main.swift']+'  main.swift')
    s=one(s,'          end=float(sys.argv[1])','          end=min(float(sys.argv[1]),time.monotonic()+180)')
    s=one(s,'cap+8<=left<=720','cap+8<=left<=180')
    count=s.count('],30)')
    need(count==6)
    s=s.replace('],30)','],8)')
    s=one(s,"'MarkdownReaderModeDecision.swift','main.swift','-o','md-reader-mode'],120",
          "'CombinedMarkdownReaderModeDecision.swift','main.swift','-o','md-reader-mode'],105")
    s=one(s,"positive=command([str(binary.resolve())],8)","positive=command([str(binary.resolve())],20)")
    s=one(s,"need(positive.stdout==b'MARKDOWN READER MODE DECISIONS ONLY\\n' and positive.stderr==b'')",
      "need(positive.stdout==b'MARKDOWN READER MODE DECISIONS ONLY\\nMARKDOWN UUID REQUEST ISOLATION PURE FIXTURE ONLY\\nMARKDOWN UUID EFFECT FIXTURE ONLY\\n' and positive.stderr==b'')")
    lines=s.splitlines(keepends=True)
    # Do not alter the expected fixed fixture stdout inside Python.
    for i,line in enumerate(lines):
        if 'positive.stdout==' not in line:lines[i]=line.replace('MARKDOWN READER MODE','MARKDOWN UUID MODE')
    return ''.join(lines)

if __name__=='__main__':
    need(len(sys.argv)==4)
    sys.stdout.write(emit(Path(sys.argv[1]).read_bytes(),sys.argv[2],sys.argv[3]))

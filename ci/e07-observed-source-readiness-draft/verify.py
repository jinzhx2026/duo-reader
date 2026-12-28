"""Exact standalone E07 observed-source source-only delta, no model or App."""
from pathlib import Path
import hashlib, subprocess as sp, tempfile,sys
HERE=Path(__file__).resolve().parent
REF='4723c5f0ddc4926ee19943c4a4f91606c5acd72d'
CARD='DuoReader/AtlasCard.swift'
HELPER='DuoReader/LocalInsightRequest.swift'
PINS=[
 ('ci/local-model-consent-draft/local-model-consent.patch','c234caa6e90abae91de88b19ab87b6601e315dd009c938d48b97bd788da1a537'),
 ('ci/e07-citation-character-boundary-draft/citation-character-boundary.patch','c9b08e280cc00fd6afe8e768a0a87280e6eb46e8305690867b8b03657b73e166'),
 ('ci/e07-prompt-admission-draft/prompt-admission.patch','3df8d2676b3878c1343bfa7ab32a55680ca2990b79426d4d097a1584971a43e4'),
 ('ci/e07-observed-readiness-draft/observed-readiness.patch','bd0606880c595b49e4b2691587fc2c7242ae85a03d6188b5b54b56f95c98e581')]
PRE='3aa218accfa78bfcb2a70d1c404a81aaa8d07a9a79e92c8122259d5d92892abf'
POST='84e8a71651335f01a1ea6c77353b161a9b7ec76f6bea45866b3e9b745035d617'
HELPER_SHA='b5b331349f400e66ff9d966106618024416874e4cfcc5f31b0f00e4d13171ba0'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok):
    if not ok:raise ValueError('exact observed source-readiness mismatch')
def source(repo,path,digest):
    b=sp.check_output(['git','--no-replace-objects','-C',str(repo),'show',REF+':'+path],timeout=60)
    need(sha(b)==digest);return b
def main(repo):
    initial=source(repo,CARD,'9f3e6d75a69e1599aa9f6b649fe9d6239973ae05ce648bbcf0bde10155b61c84')
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);card=root/CARD;helper=root/HELPER
        card.parent.mkdir();card.write_bytes(initial)
        for i,(path,h) in enumerate(PINS):
            patch=root/f'prior-{i}.diff';patch.write_bytes(source(repo,path,h))
            sp.run(['git','apply','--include='+CARD,'--include='+HELPER,str(patch)],cwd=root,check=True,capture_output=True,timeout=15)
        prior=card.read_bytes();oldhelper=helper.read_bytes()
        need(sha(prior)==PRE and sha(oldhelper)==HELPER_SHA)
        p=HERE/'SOURCE_READINESS.review.diff'
        for reverse in (False,True):
            sp.run(['git','apply',*(['-R'] if reverse else []),str(p)],cwd=root,check=True,capture_output=True,timeout=15)
            need(sha(card.read_bytes())==(PRE if reverse else POST) and helper.read_bytes()==oldhelper)
        need(card.read_bytes()==prior)
    print('E07 SOURCE READINESS EXACT APPLY/REVERSE; NO SWIFT OR MODEL')
if __name__=='__main__':main(Path(sys.argv[1]).resolve(strict=True))

import argparse,re, pathlib,subprocess
P=pathlib.Path(__file__).resolve().parent
f='1cede001a6f0767e31b81f4980e47b206ff31c60'
a=argparse.ArgumentParser()
a.add_argument('--repo',required=True)
a.add_argument('--parent',required=True,type=str)
a.add_argument('--out',required=True,type=pathlib.Path)
v=a.parse_args()
def git(*args):return subprocess.check_output(['git','--no-replace-objects','-C',v.repo,*args],text=True).strip()
assert re.fullmatch(r'[0-9a-f]{40}',v.parent)
assert git('rev-parse','HEAD')==v.parent
n=int(git('rev-list','--count',f'{f}..{v.parent}'))
assert 512<=n<1023 and git('rev-parse',f'{v.parent}~{n}')==f
raw=(P/'workflow.template').read_text().replace('__BASE__',v.parent).replace('__DISTANCE__',str(n+1))
assert '__BASE__' not in raw and '__DISTANCE__' not in raw
with v.out.open('x') as o:o.write(raw)

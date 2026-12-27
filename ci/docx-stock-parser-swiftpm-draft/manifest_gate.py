"""Fail closed on SwiftPM graph outside the exact local-only pair."""
import json, pathlib, sys
def need(ok):
    if not ok: raise ValueError("unexpected active Swift package graph")
def read(path):
    p=pathlib.Path(path)
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<65536)
    return json.loads(p.read_bytes())
def payload(value,kind):
    need(type(value) is dict and set(value)=={kind} and type(value[kind]) is list)
    return value[kind]
def onlytargets(man, expected):
    ts=man['targets']
    need(len(ts)==len(expected) and {x['name']:x['type'] for x in ts}==expected)
    need(all(not (t.get('pluginUsages') or t.get('pluginCapability') or t.get('url')
                 or t.get('checksum') or t.get('resources')) for t in ts))
    return {x['name']:x for x in ts}
def validate(zipman,oracle,zippath,oraclepath):
    for m in (zipman,oracle):
        need(m['toolsVersion']['_version']=='5.9.0')
        need(not m.get('traits') and not m.get('pkgConfig'))
    need(zipman['name']=='ZIPFoundation' and zipman['dependencies']==[])
    z=onlytargets(zipman,{'ZIPFoundation':'regular','CZLib':'system','ZIPFoundationTests':'test'})
    need(z['CZLib']['pkgConfig']=='zlib' and z['CZLib']['dependencies']==[] and not z['CZLib'].get('settings'))
    need(z['ZIPFoundation']['dependencies']==[{'byName':['CZLib',None]}])
    need(z['ZIPFoundationTests']['dependencies']==[{'byName':['ZIPFoundation',None]}])
    need(len(z['ZIPFoundation']['settings'])==1)
    setting=z['ZIPFoundation']['settings'][0]
    need(setting['tool']=='c' and setting['kind']=={'define':{'_0':'_GNU_SOURCE=1'}} and not setting.get('condition'))
    zp,=zipman['products']
    need(zp['name']=='ZIPFoundation' and zp['targets']==['ZIPFoundation'] and zp['type']=={'library':['automatic']})
    need(oracle['name']=='FormalParserWitnessHost')
    one,=oracle['dependencies']
    resolved,=payload(one,'fileSystem')
    path=pathlib.Path(resolved['path'])
    if not path.is_absolute(): path=oraclepath/path
    need(path.resolve(strict=True)==zippath.resolve(strict=True))
    deps=onlytargets(oracle,{'FormalParserWitness':'executable'})
    deps=deps['FormalParserWitness']; need(not deps.get('settings') and len(deps['dependencies'])==1)
    product=payload(deps['dependencies'][0], 'product')
    need(product[:2]==['ZIPFoundation','PinnedZIPFoundation'] and all(x is None for x in product[2:]))
    op,=oracle['products']
    need(op['name']=='FormalParserWitness' and op['targets']==['FormalParserWitness'] and op['type']=={'executable':None})
if __name__=='__main__':
    validate(read(sys.argv[1]),read(sys.argv[2]),pathlib.Path(sys.argv[3]),pathlib.Path(sys.argv[4]))

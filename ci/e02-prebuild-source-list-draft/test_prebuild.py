"""Pure PBX graph membership tests; no actual generated project or build."""
import copy,unittest
from unittest.mock import patch
import prebuild as p

def fixture():
 paths={'DuoReader':('DuoReader/SpreadReader.swift','Config/Inbox.swift'),'BookShare':('Share/ShareViewController.swift','Config/Inbox.swift'),'DuoReaderUITests':('DuoReaderUITests/Test.swift',)}
 target={n:(len(a),p.digest(a),p.TARGETS[n][2]) for n,a in paths.items()}
 o={'project':{'isa':'PBXProject','mainGroup':'root','targets':list(paths)},'root':{'isa':'PBXGroup','sourceTree':'<group>','children':['gApp','gConfig','gShare','testFile']},
    'gApp':{'isa':'PBXGroup','sourceTree':'<group>','path':'DuoReader','children':['appFile']},
    'gConfig':{'isa':'PBXGroup','sourceTree':'<group>','path':'Config','children':['inboxFile']},
    'gShare':{'isa':'PBXGroup','sourceTree':'<group>','path':'Share','children':['shareFile']},
    'appFile':{'isa':'PBXFileReference','sourceTree':'<group>','path':'SpreadReader.swift'},
    'inboxFile':{'isa':'PBXFileReference','sourceTree':'<group>','path':'Inbox.swift'},
    'shareFile':{'isa':'PBXFileReference','sourceTree':'<group>','path':'ShareViewController.swift'},
    'testFile':{'isa':'PBXFileReference','sourceTree':'SOURCE_ROOT','path':'DuoReaderUITests/Test.swift'}}
 for n,fileids in zip(paths,(('appFile','inboxFile'),('shareFile','inboxFile'),('testFile',))):
  files=[]
  for i,f in enumerate(fileids):
   k=n+str(i);files.append(k);o[k]={'isa':'PBXBuildFile','fileRef':f}
  o[n]={'isa':'PBXNativeTarget','name':n,'productType':target[n][2],'buildPhases':[n+'Sources']}
  o[n+'Sources']={'isa':'PBXSourcesBuildPhase','files':files}
 return {'rootObject':'project','objects':o},target,{n:set(a) for n,a in paths.items()}
class Tests(unittest.TestCase):
 def test_valid_explicit_shared_source_and_group_paths(self):
  doc,targets,wanted=fixture()
  with patch.object(p,'TARGETS',targets):
   self.assertEqual(p.graph(doc),wanted)
   self.assertEqual(p.expected(set().union(*wanted.values())),wanted)
 def test_fail_closed_graph(self):
  doc,targets,_=fixture()
  mutations=[
   lambda o:o['appFile'].update(path='/DuoReader/SpreadReader.swift'),
   lambda o:o['appFile'].update(path='../SpreadReader.swift'),
   lambda o:o['appFile'].update(sourceTree='BUILT_PRODUCTS_DIR'),
   lambda o:o['gShare']['children'].append('appFile'),
   lambda o:o['DuoReaderSources']['files'].append('DuoReader0'),
   lambda o:o['BookShare0'].update(fileRef='appFile'),
   lambda o:o['DuoReaderUITests'].update(productType='com.apple.product-type.application'),
   lambda o:o['DuoReader'].update(buildPhases=['DuoReaderSources','BookShareSources']),
   lambda o:o['project']['targets'].append('DuoReader'),
   lambda o:o['root']['children'].remove('testFile'),
  ]
  with patch.object(p,'TARGETS',targets):
   for change in mutations:
    bad=copy.deepcopy(doc);change(bad['objects'])
    with self.assertRaises(ValueError):p.graph(bad)
if __name__=='__main__':unittest.main()

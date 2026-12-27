import json,unittest
import provision as p
r=p.o.r
def raw(**x):return json.dumps(x).encode()
def rt(**x):
 row=dict(identifier=r.RT,version='27.3',buildversion='24C64',isAvailable=True);row.update(x);return raw(runtimes=[row])
class Tests(unittest.TestCase):
 def case(self,rows,installed=None,types=None,host=True):
  seq=[]
  def read(k):
   seq.append(k)
   if k=='runtimes':
    value=rows.pop(0)
    if isinstance(value,Exception):raise value
    return value
   return {'version':b'Xcode 27.3\nBuild version 27C47\n','sdk':b'27.3\n','types':types if types is not None else raw(devicetypes=[dict(identifier=r.DT,name='iPhone Duo')])}[k]
  def install():
   seq.append('install')
   if isinstance(installed,Exception):raise installed
  data=p.decide(read,install,host);self.assertEqual(rows,[]);return data,seq
 def test_absent_install_one_and_fresh_exact_post(self):
  x,seq=self.case([raw(runtimes=[]),rt(supportedDeviceTypes=[dict(identifier=r.DT)])])
  self.assertEqual((x['provision'],x['post'],x['compatibility']),('success','installed','duo-listed'))
  self.assertEqual(seq,['version','sdk','runtimes','types','install','runtimes'])
 def test_already_ready_and_unavailable_never_install(self):
  for row,result in [(rt(),'not-needed'),(rt(isAvailable=False),'not-run'),(rt(buildversion='wrong'),'not-run')]:
   x,seq=self.case([row]);self.assertNotIn('install',seq);self.assertEqual(x['provision'],result)
 def test_bad_type_never_install_and_unsupported_no_calls(self):
  x,seq=self.case([raw(runtimes=[])],types=raw(devicetypes=[]));self.assertNotIn('install',seq);self.assertEqual(x['type'],'absent')
  x,seq=self.case([],host=False);self.assertEqual(seq,[])
 def test_timeout_and_missing_post_shape(self):
  x,seq=self.case([raw(runtimes=[])],installed=r.TimedOut());self.assertEqual(x['provision'],'timeout');self.assertEqual(seq[-1],'install')
  for post,want,support in [(raw(runtimes=[]),'absent','not-applicable'),(rt(),'installed','field-absent'),(rt(supportedDeviceTypes=[r.DT]),'installed','unexpected-shape'),(rt(buildversion='wrong'),'blocked','not-run')]:
   x,seq=self.case([raw(runtimes=[]),post]);self.assertEqual((x['post'],x['compatibility']),(want,support));self.assertEqual(seq.count('install'),1)
 def test_exact_one_official_install_argv(self):
  self.assertEqual(p.INSTALL,('/usr/bin/xcodebuild','-downloadPlatform','iOS','-buildVersion','27.3'))

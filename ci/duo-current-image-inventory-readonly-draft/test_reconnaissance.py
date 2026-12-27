import json,unittest
import reconnaissance as x
r=x.r
def raw(**kw):return json.dumps(kw).encode()
def row(**kw):
 base=dict(identifier=r.RT,version='27.3',buildversion='24C64',isAvailable=True)
 base.update(kw);return base
class Tests(unittest.TestCase):
 def go(self,runtimes,types=None,eligible=True):
  got=[]
  def read(k):
   got.append(k)
   v={'version':b'Xcode 27.3\nBuild version 27C47\n','sdk':b'27.3\n','runtimes':runtimes,'types':types if types is not None else raw(devicetypes=[dict(identifier=r.DT,name='iPhone Duo')])}[k]
   if isinstance(v,Exception):raise v
   return v
  return x.probe(read,eligible),got
 def test_shapes_do_not_fake_support(self):
  for source,wanted in [(row(),'field-absent'),(row(supportedDeviceTypes=[r.DT]),'unexpected-shape'),(row(supportedDeviceTypes=[]),'duo-not-listed'),(row(supportedDeviceTypes=[dict(identifier=r.DT)]),'duo-listed')]:
   z,seq=self.go(raw(runtimes=[source]))
   self.assertEqual((z['runtime'],z['compatibility'],z['type']),('installed',wanted,'listed'))
   self.assertEqual(seq,['version','sdk','runtimes','types'])
 def test_absent_vs_unavailable_vs_inconsistent(self):
  for rows,state in [([], 'absent'),([row(isAvailable=False)],'unavailable'),([row(buildversion='wrong')],'blocked'),([row(),row()],'blocked')]:
   z,_=self.go(raw(runtimes=rows));self.assertEqual(z['runtime'],state)
 def test_timeout_and_unsupported_no_followon(self):
  z,seq=self.go(r.TimedOut());self.assertEqual(z['runtime'],'timeout');self.assertEqual(seq[-1],'runtimes')
  z,seq=self.go(b'ignored',eligible=False);self.assertEqual(z['host'],'unsupported');self.assertEqual(seq,[])
 def test_inventory_command_set_readonly(self):
  self.assertEqual(set(x.ARGV),{'version','sdk','runtimes','types'})
  self.assertEqual(x.ARGV['runtimes'][2:],('list','runtimes','-j'))
  self.assertEqual(x.ARGV['types'][2:],('list','devicetypes','-j'))

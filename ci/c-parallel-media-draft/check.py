"""Exact actual combined36 source reconstruction + distinct C recorded admission."""
import argparse,hashlib,importlib.util,json,os,re,subprocess as sp,tempfile
from pathlib import Path
DIR='ci/c-parallel-media-draft';HERE=Path(__file__).resolve().parent
PRIOR='ci/combined36-purge-filelist-draft/run.py'
MANIFEST_SHA='ee27cd173ee20e0a91c41aafd1639a41770b087ea56ca5fc0479f0dedd48aab3'
PATCH='parallel-media-after36.patch';TEMPLATE='ParallelMediaCheck.swift.in'
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(o):return sha(json.dumps(o,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120)
def bytes_exact(path,d):
 need(path.is_file() and path.resolve()==path and path.stat().st_nlink==1,'exact regular input')
 raw=path.read_bytes();need(sha(raw)==d,'exact reviewed bytes '+path.name);return raw
def region(s,a,b):
 need(s.count(a)==s.count(b)==1,'exact method boundary '+a)
 i=s.index(a);return s[i:s.index(b,i)]
def ordered(s,*markers):
 positions=[s.index(a) for a in markers];need(positions==sorted(set(positions)),'actual source operation order')
def wiring(old,new,m):
 a,b=old.decode(),new.decode()
 # Concrete current source counterexample: direct recorded toggle bypasses
 # AVAudioSession/outputVolume unlike the separate LampVoice comparison.
 oldclass=region(a,'private final class PassagePlayer','struct ParallelReading: View')
 oldtoggle=oldclass[oldclass.index('    func toggle() {'):]
 need('try audio.start(track.audio' in oldtoggle and 'playing = true' in oldtoggle and 'AVAudioSession' not in oldclass and 'outputVolume' not in oldclass,'actual old direct recorded path defect')
 cls=region(b,'private final class PassagePlayer','struct ParallelReading: View')
 toggle=region(cls,'    func toggle() {','    private func readyForMedia')
 ready=region(cls,'    private func readyForMedia','    private func startAudio')
 start=cls[cls.index('    private func startAudio'):]
 need('audio.start(' not in toggle and 'readyForMedia(track)' in toggle and cls.count('audio.start(')==1 and 'try audio.start(track.audio, speed: 1' in start and ready.count('startAudio(track)')==1,'actual sole recorded start gate')
 ordered(ready,'guard playing, current?.id == track.id','setCategory(.playback, mode: .spokenAudio)','setActive(true)','mediaActive = true','mediaIntent.begin(track: track.id, volume: session.outputVolume)','volumeObservation?.invalidate()','switch admission','case .start:','startAudio(track)','case let .wait(ticket):','session.observe(\\.outputVolume')
 ordered(ready,'guard let self, self.mediaActive, self.volumeObservation != nil','selected.id == trackID','self.mediaIntent.consume(ticket, track: trackID','AVAudioSession.sharedInstance().outputVolume','playing: self.playing','self.readyForMedia(selected)')
 need('guard playing, mediaActive, current?.id == track.id, mediaIntent.track == track.id' in start and start.count('releaseMedia()')==2,'actual completion/error releases')
 need('setOutputVolume' not in cls and 'outputVolume =' not in cls and 'MPVolumeView' not in cls,'no device media volume setter')
 release=region(cls,'    private func releaseMedia','    func pause()')
 ordered(release,'mediaIntent.cancel()','volumeObservation?.invalidate()','volumeObservation = nil','guard mediaActive','mediaActive = false','setActive(false, options: .notifyOthersOnDeactivation)')
 pause=region(cls,'    func pause()','    func jump')
 ordered(pause,'playing = false','audio.stop(reset: false)','releaseMedia()')
 select=region(cls,'    func select(','    private func releaseMedia')
 ordered(select,'pause()','audio.stop(reset: true)','current = track','fraction = 0','second = false')
 oldjump=region(a,'    func jump','    func toggle()');newjump=region(b,'    func jump','    func toggle()')
 need(oldjump==newjump,'actual explicit seek/resume semantics unchanged')
 view=b[b.index('struct ParallelReading: View'):]
 need(view==a[a.index('struct ParallelReading: View'):] and sha(view.encode())==m['viewSHA'],'actual comparison/transport/layout/lifecycle unchanged')
 need('player.pause()\n        player.jump(false)' in view and 'Button { endComparison(); player.toggle() }' in view and 'Button("完成") { endComparison(); player.pause(); dismiss() }' in view and '.onDisappear { endComparison(); player.pause() }' in view and 'if phase == .background { endComparison(); player.pause() }' in view and 'AVAudioSession.InterruptionType.began.rawValue else { return }\n            endComparison()\n            player.pause()' in view and 'AVAudioSession.RouteChangeReason.oldDeviceUnavailable.rawValue else { return }\n            endComparison()\n            player.pause()' in view,'actual route and handoff cancellation paths preserved')
def load(root,ref):
 root=Path(root).resolve();need(re.fullmatch('[0-9a-f]{40}',ref) is not None,'exact ref')
 raw=bytes_exact(HERE/'manifest.json',MANIFEST_SHA);m=json.loads(raw);need(m['version']=='C-PARALLEL-MEDIA-36-1' and len(m['previousMap'])==len(m['newMap'])==36 and set(m['previousMap'])==set(m['newMap']) and mapsha(m['previousMap'])==m['previousMapSHA'] and mapsha(m['newMap'])==m['newMapSHA'] and {n for n in m['previousMap'] if m['previousMap'][n]!=m['newMap'][n]}=={m['product']},'exact one-path map')
 git(root,'merge-base','--is-ancestor',m['anchor'],ref);need(git(root,'rev-parse',m['anchor']+'^{tree}').decode().strip()==m['tree'],'actual historical compile tree')
 path=root/PRIOR;prior=bytes_exact(path,m['priorRunnerSHA']);need(prior==git(root,'show',ref+':'+PRIOR),'exact historical runner')
 oldcwd=Path.cwd()
 try:
  os.chdir(root);spec=importlib.util.spec_from_file_location('parallel_media_actual36',path);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
  _,_,_,_,_,follow,_,oldmap,_,_,_=p.load(root,ref);initial,final=follow.reconstruct(root,ref,fixture_bytes=False)
 finally:os.chdir(oldcwd)
 need(len(initial)==len(final)==36 and oldmap==m['previousMap'] and {n:sha(b) for n,b in final.items()}==oldmap,'actual compiled prior36 exact')
 name=m['product'];before=final[name];patch=bytes_exact(HERE/PATCH,m['patchSHA'])
 with tempfile.TemporaryDirectory(prefix='parallel-media-source-') as tmp:
  folder=Path(tmp);target=folder/name;target.parent.mkdir();target.write_bytes(before);target.chmod(0o644);q=folder/'patch';q.write_bytes(patch)
  names={x.split(b'\t',2)[2].decode() for x in git(folder,'apply','--numstat','-z',str(q)).split(b'\0') if x}
  need(names=={name},'only actual ParallelReading path');git(folder,'apply','--check','--whitespace=error',str(q));git(folder,'apply','--whitespace=error',str(q))
  after=target.read_bytes();need(sha(after)==m['newMap'][name],'exact actual postimage');git(folder,'apply','--reverse','--check',str(q));git(folder,'apply','--reverse',str(q));need(target.read_bytes()==before,'exact old reverse')
 final[name]=after;need({n:sha(b) for n,b in final.items()}==m['newMap'],'exact same36 final')
 need(sha(final['DuoReader/ListeningIntent.swift'])==m['listeningIntentSHA'] and sha(final['DuoReader/StudioPlayer.swift'])==m['studioSHA'],'exact old compiled listening and studio policies')
 wiring(before,after,m)
 start=b'// PARALLEL_MEDIA_POLICY_BEGIN\n';end=b'// PARALLEL_MEDIA_POLICY_END'
 need(after.count(start)==after.count(end)==1,'exact pure extraction delimiters')
 policy=after.split(start,1)[1].split(end,1)[0];need(sha(policy)==m['policySHA'],'exact actual pure policy extraction')
 template=bytes_exact(HERE/TEMPLATE,m['templateSHA']);need(template.count(b'@@PARALLEL_POLICY@@')==1,'exact new fixture placeholder')
 fixture=template.replace(b'@@PARALLEL_POLICY@@',policy.rstrip(b'\n'))
 return m,initial,final,before,fixture
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);a=p.parse_args()
 m,i,f,b,fixture=load(a.repo,a.ref)
 if a.out:
  out=a.out.resolve();repo=a.repo.resolve();need(not out.is_relative_to(repo),'fixture outside repo')
  with out.open('xb') as q:q.write(fixture)
 print('C_PARALLEL_MEDIA_SOURCE_ONLY_OK',m['newMapSHA'],sha(fixture),flush=True)

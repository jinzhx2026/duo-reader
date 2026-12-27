"""Single test-only joint restored viewport wait on actual long DOCX source."""
import argparse,hashlib,stat,subprocess as sp
from pathlib import Path
TEST='DuoReaderUITests/DOCXRootTests.swift'
PRE='919e18716556ab394b2c44877c71bdec8c6d5d6b589d39d892c00b23f999fb19'
POST='e39982fb4b8e7dee3f06fc69df601c95a07c9b9cd1e2d6082c2c06b63d22e96f'
ACT='4aa692301e70d4169c569963324a4852dd2e34fd';TREE='95c464d567cd9917415ed23f172c9fe2fd125be4'
WORKFLOW='.github/workflows/duo-docx-anchor-toolchain-v2-d09.yml';WORKFLOW_SHA='4f0a9d6b1e9445854d2483d514e62684682e475341f41917590b215d5576ca6b'
OLD=r'''        let restoreDeadline = ProcessInfo.processInfo.systemUptime + 60
        while !seen(anchor) && ProcessInfo.processInfo.systemUptime < restoreDeadline {
            RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        }
        XCTAssertTrue(seen(anchor))
        XCTAssertFalse(seen(0))'''
NEW=r'''        let restoreDeadline = ProcessInfo.processInfo.systemUptime + 60
        // The actual failed long run stopped waiting as soon as the target AX
        // frame appeared, even though the first row still intersected the
        // viewport. Observe both using the same original visibility geometry.
        func restoreSeen(_ index: Int) -> Bool {
            let ink = reader.staticTexts["owned-ink-\(index)"]
            guard ink.exists else {
                print("D09 DOCX_RESTORE_AX row=\(index) exists=false visible=false")
                return false
            }
            let bounds = ink.frame
            guard !bounds.isEmpty else {
                print("D09 DOCX_RESTORE_AX row=\(index) exists=true frame=\(bounds) visible=false")
                return false
            }
            let viewport = scroll.frame
            let visible = viewport.intersection(bounds).height >= min(20, bounds.height)
            print("D09 DOCX_RESTORE_AX row=\(index) exists=true frame=\(bounds) viewport=\(viewport) visible=\(visible)")
            return visible
        }
        var restoredTogether = false
        var restoreSamples = 0
        while ProcessInfo.processInfo.systemUptime < restoreDeadline {
            let targetVisible = restoreSeen(anchor)
            let firstVisible = restoreSeen(0)
            restoreSamples += 1
            let now = ProcessInfo.processInfo.systemUptime
            print("D09 DOCX_RESTORE_AX sample=\(restoreSamples) target=\(targetVisible) first=\(firstVisible) remaining=\(max(0, restoreDeadline-now))")
            if targetVisible && !firstVisible && now <= restoreDeadline {
                restoredTogether = true
                break
            }
            let remaining = restoreDeadline - now
            guard remaining > 0 else { break }
            RunLoop.current.run(until: Date().addingTimeInterval(min(0.25, remaining)))
        }
        print("D09 DOCX_RESTORE_AX wait-end samples=\(restoreSamples) joint=\(restoredTogether)")
        XCTAssertTrue(seen(anchor))
        XCTAssertFalse(seen(0))
        XCTAssertTrue(restoredTogether, "Original restore visibility conditions did not jointly hold within the existing 60s deadline")'''
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120)
def activation(root):
 need(git(root,'rev-parse',ACT+'^{tree}').decode().strip()==TREE and git(root,'diff-tree','--no-commit-id','--name-status','-r',ACT).decode().strip()=='A\t'+WORKFLOW,'exact actual long diagnostic activation')
 git(root,'merge-base','--is-ancestor',ACT,'HEAD')
 raw=git(root,'show',ACT+':'+WORKFLOW);need(sha(raw)==WORKFLOW_SHA and raw==git(root,'show','HEAD:'+WORKFLOW) and (root/WORKFLOW).read_bytes()==raw,'exact actual workflow bytes')
def transform(raw):
 need(sha(raw)==PRE,'exact actual generated long DOCX test')
 s=raw.decode();need(s.count(OLD)==1,'exact restoration wait anchor')
 # The actual old failure, line 330, is specifically this final assertion.
 need(s.splitlines()[329].strip()=='XCTAssertFalse(seen(0))','exact actual failing predicate/line')
 return s.replace(OLD,NEW).encode()
def prepare(root):
 root=Path(root).resolve();activation(root)
 need(sp.run(['git','--no-replace-objects','-C',str(root),'symbolic-ref','-q','HEAD'],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==1,'detached disposable checkout only')
 need(not git(root,'ls-files','--',TEST),'never modify a tracked formal test')
 p=root/TEST;st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=128<<10,'exact generated test leaf')
 raw=transform(p.read_bytes());need(sha(raw)==POST,'exact private joint postimage')
 p.write_bytes(raw);need(sha(p.read_bytes())==POST,'exact private test write')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--disposable',required=True,action='store_true');p.parse_args();prepare(Path.cwd())

"""No test execution. Never print subprocess output, exceptions, paths or hashes."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys

BASE = "6c05c5e24675d5152a2fd716dc01b8614218c753"
PARENT = "a6cd5877097fe38e206e0ae6acb4dbf498f54981"
PATCH_SHA = "e4b0be4925ff9d545e4281fc6a7175bfc7bd3a0cfc69f65e4fedca7bf8dc1e3d"
CANDIDATE = "c0ef4115c40a71ce2f8ccacbd205006a850738b31f44927e0defdba6e2119259"
CHANGES = [".github/workflows/duo-inner-compile-only.yml", "ci/compile_inner_ticks.py"]
BEFORE = {
    "DuoReader/DemoTimeline.swift": "6c9cf48db38cd7fb2ba6b93638db35eb888a4f01484b757a27bd0742744b93c7",
    "DuoReader/LibraryView.swift": "e2a18ce1f249f099127ba82efdb69267b38b2c8c92c36d5b3a559bc144fde4ec",
    "DuoReaderUITests/ShelfAtlasTests.swift": "39e5ac02b06f3513da448332e23dc23e0664e34834023a986efb5a3799acf6d6",
    "project.yml": "2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82",
}
TARGETS = sorted(k for k in BEFORE if k.startswith("DuoReader/"))
STAGES = ("BASE", "INPUTS", "PATCH", "CANDIDATE", "XCODE", "METAL", "GEN_FETCH", "GEN_INSTALL", "GEN_RUN", "GEN_VERIFY", "BUILD", "OUTPUTS")

# Verbatim reviewed diff. It is applied only to an isolated checkout of BASE.
PATCH = (
    b'diff --git a/DuoReader/LibraryView.swift b/DuoReader/LibraryView.swift\n'
    b'--- a/DuoReader/LibraryView.swift\n'
    b'+++ b/DuoReader/LibraryView.swift\n'
    b'@@ -1,6 +1,7 @@\n'
    b' import SwiftUI\n'
    b' #if targetEnvironment(simulator)\n'
    b' import Darwin\n'
    b'+import QuartzCore\n'
    b' #endif\n'
    b' \n'
    b' /// Low-frequency milestones survive an app termination. A scene update\n'
    b'@@ -67,6 +68,73 @@\n'
    b'     static let openingTimelineEnabled = enabled &&\n'
    b'         ProcessInfo.processInfo.arguments.contains("-openingTimelineAudit")\n'
    b' \n'
    b'+    // Main-run-loop delivery only. Neither source proves presentation on LCD-1.\n'
    b'+    @MainActor\n'
    b'+    private final class OpeningFrames: NSObject {\n'
    b'+        private struct Sample {\n'
    b'+            let slot: Int\n'
    b'+            let tick: Bool\n'
    b'+            let ca, uptime, epoch, first, second: Double\n'
    b'+        }\n'
    b'+        private var samples = [Sample]()\n'
    b'+        private var link: CADisplayLink?\n'
    b'+        private let start = CACurrentMediaTime()\n'
    b'+        private var truncated = false\n'
    b'+\n'
    b'+        func begin() {\n'
    b'+            samples.reserveCapacity(2048)\n'
    b'+            let observer = CADisplayLink(target: self, selector: #selector(refresh(_:)))\n'
    b'+            link = observer\n'
    b'+            observer.add(to: .main, forMode: .common)\n'
    b'+        }\n'
    b'+\n'
    b'+        @objc private func refresh(_ sender: CADisplayLink) {\n'
    b'+            capture(false, sender.timestamp, sender.targetTimestamp)\n'
    b'+        }\n'
    b'+\n'
    b'+        func capture(_ tick: Bool, _ first: Double, _ second: Double) {\n'
    b'+            let now = CACurrentMediaTime()\n'
    b'+            guard !truncated else { return }\n'
    b'+            guard samples.count < 8192, now - start < 90 else {\n'
    b'+                truncated = true\n'
    b'+                link?.invalidate()\n'
    b'+                link = nil\n'
    b'+                return\n'
    b'+            }\n'
    b'+            samples.append(Sample(slot: ArchiveAudit.events.count, tick: tick, ca: now,\n'
    b'+                                  uptime: ProcessInfo.processInfo.systemUptime,\n'
    b'+                                  epoch: Date().timeIntervalSince1970, first: first, second: second))\n'
    b'+        }\n'
    b'+\n'
    b'+        // Merge once in callback order, before the ordinary milestone write.\n'
    b'+        func finish(_ stage: String) {\n'
    b'+            link?.invalidate()\n'
    b'+            link = nil\n'
    b'+            let process = ProcessInfo.processInfo\n'
    b'+            let prior = ArchiveAudit.events\n'
    b'+            var merged = [String]()\n'
    b'+            merged.reserveCapacity(prior.count + samples.count + 1)\n'
    b'+            var cursor = 0\n'
    b'+            for s in samples {\n'
    b'+                merged.append(contentsOf: prior[cursor..<s.slot])\n'
    b'+                cursor = s.slot\n'
    b'+                let fields = s.tick\n'
    b'+                    ? "kind=tick tickEpoch=\\(s.first) elapsed=\\(s.second)"\n'
    b'+                    : "kind=display timestamp=\\(s.first) target=\\(s.second)"\n'
    b'+                merged.append("\\(process.processIdentifier)\\t\\(s.uptime)\\t\\(s.epoch)\\topening-frame ca=\\(s.ca) \\(fields)")\n'
    b'+            }\n'
    b'+            merged.append(contentsOf: prior[cursor...])\n'
    b'+            merged.append("\\(process.processIdentifier)\\t\\(process.systemUptime)\\t\\(Date().timeIntervalSince1970)\\topening-frames end=\\(stage) count=\\(samples.count) truncated=\\(truncated)")\n'
    b'+            ArchiveAudit.events = merged\n'
    b'+        }\n'
    b'+    }\n'
    b'+\n'
    b'+    private static var openingFrames: OpeningFrames?\n'
    b'+\n'
    b'+    static func openingTick(_ date: Date, elapsed: TimeInterval) {\n'
    b'+        openingFrames?.capture(true, date.timeIntervalSince1970, elapsed)\n'
    b'+    }\n'
    b'+\n'
    b'     static func bufferOpening(_ stage: String) {\n'
    b'         guard openingTimelineEnabled else { return }\n'
    b'         let p = ProcessInfo.processInfo\n'
    b'@@ -93,6 +161,16 @@\n'
    b'         sampleCPU(stage)\n'
    b'         let process = ProcessInfo.processInfo\n'
    b'         events.append("\\(process.processIdentifier)\\t\\(process.systemUptime)\\t\\(Date().timeIntervalSince1970)\\t\\(stage)")\n'
    b'+        if openingTimelineEnabled && process.arguments.contains("-hingeFeedback") {\n'
    b'+            if stage == "reading" || stage == "picked" || stage == "returning" || stage == "closing" {\n'
    b'+                openingFrames?.finish(stage)\n'
    b'+                openingFrames = nil\n'
    b'+            }\n'
    b'+            if stage == "picked" {\n'
    b'+                openingFrames = OpeningFrames()\n'
    b'+                openingFrames?.begin()\n'
    b'+            }\n'
    b'+        }\n'
    b'         if probing && (stage == "threshold-tap" || stage == "threshold-ready") {\n'
    b'             sampleQueue(stage)\n'
    b'         }\n'
    b'diff --git a/DuoReader/DemoTimeline.swift b/DuoReader/DemoTimeline.swift\n'
    b'--- a/DuoReader/DemoTimeline.swift\n'
    b'+++ b/DuoReader/DemoTimeline.swift\n'
    b'@@ -32,6 +32,9 @@\n'
    b'                 content(next.elapsed)\n'
    b'                     .onChange(of: tick.date, initial: true) { _, date in\n'
    b'                         openingClock = openingClock.at(date)\n'
    b'+                        #if targetEnvironment(simulator)\n'
    b'+                        ArchiveAudit.openingTick(date, elapsed: next.elapsed)\n'
    b'+                        #endif\n'
    b'                     }\n'
    b'             } else {\n'
    b'                 content(max(0, tick.date.timeIntervalSince(start)))\n'
)

def need(condition):
    if not condition:
        raise ValueError()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def run(*cmd, read=False, data=None, optional=False):
    result = subprocess.run(cmd, input=data, stdout=subprocess.PIPE if read else subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, check=not optional, close_fds=True)
    return result.stdout.decode().strip() if read else result.returncode == 0

def git(*args):
    return run("git", *args, read=True)

def baseline(head):
    need(re.fullmatch("[0-9a-f]{40}", head) and git("rev-parse", "FETCH_HEAD")==head)
    need(git("rev-list","--parents","-n","1",head)==head+" "+PARENT)
    need(git("diff","--name-status","--no-renames",PARENT,head,"--").splitlines()==["M\t"+k for k in CHANGES])
    need(git("rev-list","--parents","-n","1",PARENT)==PARENT+" "+BASE)
    run("git","checkout","--quiet","--detach",BASE)
    need(git("rev-parse","HEAD")==BASE and git("status","--porcelain")=="")
    for name,expected in BEFORE.items():
        f=Path(name)
        need(f.is_file() and not f.is_symlink() and sha(f.read_bytes())==expected)

def inputs():
    need(sha(PATCH)==PATCH_SHA and len(PATCH)==4933)
    need(re.findall(rb"^\+\+\+ b/(.+)$",PATCH,re.M)==[b"DuoReader/LibraryView.swift",b"DuoReader/DemoTimeline.swift"])
    # Privacy relies on the fixed reviewed bytes; this is only a secondary check.
    need(not re.search(rb"PRIVATE KEY|AGE-SECRET|gh[pousr]_|github[_]pat_|https?://|/(?:Users|home|workspace)/|@[^ ]+\.[a-z]{2,}|\.mp4|\.xcresult",PATCH,re.I))
    need(not any(os.getenv(k) for k in ("GH_TOKEN","GITHUB_TOKEN","ACTIONS_RUNTIME_TOKEN","GITHUB_ENV","GITHUB_OUTPUT","GITHUB_STEP_SUMMARY")))
    need(not Path("citation-proof").exists())

def apply():
    run("git","apply","--check","--whitespace=error","-",data=PATCH)
    run("git","apply","--whitespace=error","-",data=PATCH)
    need(git("diff","--name-only","--").splitlines()==TARGETS)
    run("git","diff","--check")
    run("git","apply","--reverse","--check","-",data=PATCH)

def candidate():
    lines="".join(sha(Path(k).read_bytes())+"  "+k+"\n" for k in TARGETS)
    need(sha(lines.encode())==CANDIDATE)
    need(sha(Path("DuoReaderUITests/ShelfAtlasTests.swift").read_bytes())==BEFORE["DuoReaderUITests/ShelfAtlasTests.swift"])

def xcode():
    need(run("uname","-m",read=True)=="arm64")
    need(run("xcodebuild","-version",read=True).splitlines()==["Xcode 27.3","Build version 27C47"])
    need(run("xcrun","--sdk","iphonesimulator","--show-sdk-version",read=True)=="27.3")

def metal():
    sdk=["--sdk","iphonesimulator"]
    if not run("xcrun",*sdk,"metal","--version",optional=True):
        run("xcodebuild","-downloadComponent","metalToolchain")
    run("xcrun","--no-cache",*sdk,"metal","--version")
    run("xcrun",*sdk,"metal","--version")
    Path("../probe.metal").write_text("#include <metal_stdlib>\nusing namespace metal;\nkernel void probe(device uint *v [[buffer(0)]]) { v[0]=1u; }\n")
    run("xcrun",*sdk,"metal","-c","-target","air64-apple-ios27.3-simulator","../probe.metal","-o","../probe.air")
    run("xcrun",*sdk,"metallib","../probe.air","-o","../probe.metallib")
    need(Path("../probe.metallib").stat().st_size>0)

def generator_fetch():
    run("/usr/bin/curl","--fail","--silent","--location","--proto","=https",
        "--proto-redir","=https","--max-time","90","--max-filesize","60000000",
        "https://github.com/yonaskolb/XcodeGen/releases/download/2.46.0/xcodegen.zip",
        "-o","../xcodegen.zip")
    need(sha(Path("../xcodegen.zip").read_bytes())==
         "4d9e34b62172d645eed6457cac13fc222569974098ef4ee9c3368bedf0196806")

def generator_install():
    run("/usr/bin/ditto","-x","-k","../xcodegen.zip","../xcodegen-dist")
    need(Path("../xcodegen-dist/xcodegen/share/xcodegen/SettingPresets/Platforms/iOS.yml").is_file())
    need("2.46.0" in run("../xcodegen-dist/xcodegen/bin/xcodegen","--version",read=True))

def generate():
    run("../xcodegen-dist/xcodegen/bin/xcodegen","generate","--spec","project.yml")

def generated_project():
    spec=Path("DuoReader.xcodeproj/project.pbxproj").read_text()
    need(all(Path(k).name in spec for k in TARGETS+["ShelfAtlasTests.swift"]))
    candidate()

def build():
    need(not Path("../derived").exists())
    run("xcodebuild","build-for-testing","-quiet","-project","DuoReader.xcodeproj","-scheme","DuoReader",
        "-configuration","Debug","-sdk","iphonesimulator","-destination","generic/platform=iOS Simulator",
        "-derivedDataPath",str(Path("../derived").resolve()),"ARCHS=arm64","ONLY_ACTIVE_ARCH=NO",
        "IPHONEOS_DEPLOYMENT_TARGET=27.3","CODE_SIGNING_ALLOWED=NO","DUO_HINGE_FLAG=HAS_XCUI_HINGE SHELF76")

def outputs():
    candidate()
    root=Path("../derived/Build")
    products=root/"Products"
    plans=list(products.glob("*.xctestrun"))
    need(len(plans)==1 and plans[0].stat().st_size>0)
    app=products/"Debug-iphonesimulator/DuoReader.app"
    need((app/"DuoReader").stat().st_size>0 and (app/"PlugIns/BookShare.appex/BookShare").stat().st_size>0)
    need(any(f.stat().st_size>0 for f in products.rglob("DuoReaderUITests.xctest/DuoReaderUITests")))
    inputs_dir=root/"Intermediates.noindex"
    for target,files in [("DuoReader",TARGETS),("DuoReaderUITests",["DuoReaderUITests/ShelfAtlasTests.swift"])]:
        lists=list(inputs_dir.rglob(target+".build/Objects-normal/arm64/*.SwiftFileList"))
        need(any(all(str(Path(k).resolve()) in f.read_text() for k in files) for f in lists))

def main(head):
    for tag,fn in zip(STAGES,(lambda:baseline(head),inputs,apply,candidate,xcode,metal,generator_fetch,generator_install,generate,generated_project,build,outputs)):
        try:
            fn()
        except BaseException:
            print(tag+" FAIL",flush=True)
            return 1
        print(tag+" OK",flush=True)
    return 0

if __name__=="__main__":
    os.chdir("repo")
    sys.exit(main(sys.argv[1]))

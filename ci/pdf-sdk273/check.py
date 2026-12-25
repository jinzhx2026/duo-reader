"""Pinned, disposable compile + PDFKit probe. No simulator or app launches."""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

ROOT = Path("ci/pdf-sdk273")
OUT = Path("..").resolve()
BASE = "fbc0e775c05521dbcf2e34fbdea294fbe5fb4008"
FILES = {
    "Config/Inbox.swift": "4891b7ece67e9aa9d17c432b6d1d3470fcbd34a5068ab9e86f09f2956f68fea2",
    "DuoReader/CollectionStore.swift": "9201640b7a86cecbe5f055d6b41d9635f3b681751ad8a26ed195e8377573676b",
    "DuoReader/PDFVolume.swift": "0c27b3bd9d767eece3c3d919b68e10d46c36ea4ee269105378a6fb6b623c0a0f",
    "DuoReader/PersonalShelf.swift": "cd8a26696a95fc1f72ee37a8e3ede6a4e0969215b45186974547dc5df7345ee7",
    "DuoReader/ShelfView.swift": "1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8",
}
FIX = {"Harbor-text.pdf": "44d1d3e2d157d94b5040d0cee88837297365003f3de7ba65496946f0eff314b2",
       "Harbor-image.pdf": "dcecc5d59705c32a3e84977ed75a716a196e79b97823b71c874b6d867e92aee7"}
SWIFT = r'''
let fixtures = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let samples = [
    ("Harbor-text.pdf", "44d1d3e2d157d94b5040d0cee88837297365003f3de7ba65496946f0eff314b2"),
    ("Harbor-image.pdf", "dcecc5d59705c32a3e84977ed75a716a196e79b97823b71c874b6d867e92aee7")
]
for (i, test) in samples.enumerated() {
    let file = fixtures.appendingPathComponent(test.0)
    let bytes = try VolumePDF.read(file, id: test.1)
    let pdf = try VolumePDF.checked(bytes)
    precondition(pdf.pageCount == 2)
    for index in 0..<pdf.pageCount {
        let rows = VolumePDF.blocks(pdf, page: index)
        if i == 0 {
            let compact = rows.joined().filter { !$0.isWhitespace }
            precondition(compact.contains(index == 0 ? "白鹭停在石桥尽头" : "潮线D09-273"))
        } else { precondition(rows.isEmpty) }
    }
    let reread = try VolumePDF.read(file, id: test.1)
    precondition(bytes == reread)
    precondition((try? VolumePDF.read(file, id: String(repeating: "0", count: 64))) == nil)
}
precondition((try? VolumePDF.checked(Data("not PDF".utf8))) == nil)
print("PDF_CONTENT_OK")
'''


def need(flag):
    if not flag:
        raise ValueError("postcondition")


def digest(b):
    return hashlib.sha256(b).hexdigest()


def verify():
    for f, sha in FILES.items():
        need(not Path(f).is_symlink() and digest(Path(f).read_bytes()) == sha)


def prepare():
    verify()
    folder = OUT / "samples"
    folder.mkdir(mode=0o700)
    for name, expected in FIX.items():
        text = (ROOT / (name + ".b64")).read_bytes()
        payload = base64.b64decode(b"".join(text.splitlines()), validate=True)
        need(digest(payload) == expected)
        with (folder / name).open("xb") as f:
            f.write(payload)
    source = Path("DuoReader/PDFVolume.swift").read_text()
    cut = "private struct PDFOriginal:"
    need(source.count(cut) == 1)
    (OUT / "main.swift").write_text(source.split(cut)[0] + SWIFT)


class ToolFailure(Exception):
    pass


def command(*args, timeout=100):
    with tempfile.TemporaryFile() as log:
        p = sp.run(args, stdout=log, stderr=sp.STDOUT, close_fds=True, timeout=timeout)
        log.seek(0)
        if p.returncode:
            # No entire log or workspace archive. Only bounded lines inside ciphertext.
            error = [line[:600] for line in log if b"error:" in line.lower()][:14]
            raise ToolFailure(b"".join(error).decode("utf8", "replace")[:8192])
        return log.read(32768).decode("utf8", "replace").strip()


def swift(sdk, *options):
    path = command("xcrun", "--sdk", sdk, "--show-sdk-path")
    command("xcrun", "--sdk", sdk, "swiftc", "-sdk", path, *options, str(OUT/"main.swift"), timeout=145)


def smoke():
    text = command(str(OUT/"probe"), str(OUT/"samples"), timeout=60)
    need("PDF_CONTENT_OK" in text.splitlines())
    for name, expected in FIX.items():
        need(digest((OUT/"samples"/name).read_bytes()) == expected)


def generate():
    command(str(OUT/"xcodegen-dist/xcodegen/bin/xcodegen"), "generate", "--spec", "project.yml")
    spec = Path("DuoReader.xcodeproj/project.pbxproj").read_text()
    need(all(Path(k).name in spec for k in FILES))


def build():
    command("xcodebuild", "build-for-testing", "-quiet", "-project", "DuoReader.xcodeproj",
            "-scheme", "DuoReader", "-configuration", "Debug", "-sdk", "iphonesimulator",
            "-destination", "generic/platform=iOS Simulator", "-derivedDataPath", str(OUT/"derived"),
            "ARCHS=arm64", "ONLY_ACTIVE_ARCH=NO", "IPHONEOS_DEPLOYMENT_TARGET=27.3",
            "CODE_SIGNING_ALLOWED=NO", "DUO_HINGE_FLAG=HAS_XCUI_HINGE SHELF76", timeout=800)


def outputs():
    verify()
    derived = OUT/"derived/Build"
    products = derived/"Products"
    app = products/"Debug-iphonesimulator/DuoReader.app"
    need((app/"DuoReader").stat().st_size > 0)
    need((app/"PlugIns/BookShare.appex/BookShare").stat().st_size > 0)
    need(any(p.stat().st_size > 0 for p in products.rglob("DuoReaderUITests.xctest/DuoReaderUITests")))
    plans = list(products.glob("*.xctestrun"))
    need(len(plans) == 1 and plans[0].stat().st_size > 0)
    inputs = (derived/"Intermediates.noindex").rglob("DuoReader.build/Objects-normal/arm64/*.SwiftFileList")
    need(any(all(str(Path(n).resolve()) in f.read_text() for n in FILES) for f in inputs))


def main(run_id, head):
    sys.path.insert(0, str(Path("ci").resolve()))
    import compile_inner_ticks as c
    results = {}
    def stage(label, fn, enabled=True):
        result = {"status": "SKIP"}
        if enabled:
            try:
                fn()
                result["status"] = "OK"
            except Exception as exc:
                result = {"status": "FAIL", "kind": type(exc).__name__}
                if isinstance(exc, ToolFailure):
                    result["errors"] = str(exc)
        results[label] = result
        os.write(3, (label + " " + result["status"] + "\n").encode("ascii"))
        return result["status"] == "OK"
    inputs = stage("CANDIDATE", prepare)
    ok = stage("XCODE_SDK", c.xcode, inputs)
    stage("IOS_PDF_TYPES", lambda: swift("iphonesimulator", "-target",
          "arm64-apple-ios27.3-simulator", "-typecheck"), ok)
    host = stage("HOST_PDF_BUILD", lambda: swift("macosx", "-o", str(OUT/"probe")), ok)
    stage("HOST_PDF_PARSE", smoke, host)
    metal = stage("METAL", c.metal, ok)
    fetched = stage("GEN_FETCH", c.generator_fetch, ok)
    installed = stage("GEN_INSTALL", c.generator_install, fetched)
    project = stage("GEN_PROJECT", generate, installed)
    built = stage("IOS_BUILD", build, project and metal)
    stage("IOS_OUTPUTS", outputs, built)
    success = all(row["status"] == "OK" for row in results.values())
    report = dict(kind="pdf-sdk-1", run=run_id, head=head, base=BASE, success=success,
                  files=FILES, samples=FIX, stages=results)
    with (OUT/"result.json").open("x") as f:
        json.dump(report, f, ensure_ascii=False)
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))

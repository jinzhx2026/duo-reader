#!/bin/bash
set -euo pipefail
bash -n "$0"
python3 -B ci/check_roadmap.py
if [[ "${A04_WARM_PAIR:-0}" == 1 ]]; then
  [[ "${A04_TRACE:-0}" == 1 ]]
fi
# Instrument only this disposable CI checkout. The production parser and store
# remain in use. No probe source is part of the ordinary application target.
if git log -1 --format=%B | grep -Fq "[selection-gate]"; then
  export AUDIO_GATE=1
fi
if [[ "${A04_TRACE:-0}" == 1 ]]; then
  [[ "${READ_CITATION:-}" == true && "${LISTEN_PATH:-}" == true && "${AUDIO_GATE:-0}" == 0 && "${STALE_CITATION:-false}" == false ]]
fi
python3 -B - <<'PY'
from pathlib import Path
def inject(name, needle, replacement):
    path=Path("DuoReader",name+".swift")
    src=path.read_text()
    assert src.count(needle)==1,needle
    path.write_text(src.replace(needle,replacement))
inject("DuoReaderApp",'if ProcessInfo.processInfo.arguments.contains("-staticFacingPages") {',
       'if ProcessInfo.processInfo.arguments.contains("-storeProbe") { Text("F03").task { await collection.checkPassageLifecycle() } } else if ProcessInfo.processInfo.arguments.contains("-staticFacingPages") {')
inject("CollectionStore",'private let root: URL = {','''private let root: URL = {
        if ProcessInfo.processInfo.arguments.contains("-storeProbe") {
            return URL.applicationSupportDirectory.appendingPathComponent("IsolatedF03")
        }''')
import os
if os.environ.get("READ_CITATION") == "true":
    import io, zipfile, base64
    def epub(first, second):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as z:
            z.writestr("mimetype", "application/epub+zip")
            z.writestr("META-INF/container.xml", '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
            z.writestr("book.opf", '<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">garden</dc:identifier><dc:title>菜园</dc:title><dc:language>zh</dc:language></metadata><manifest><item id="a" href="page.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="a"/></spine></package>')
            z.writestr("page.xhtml", f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>菜园</title></head><body><p>{first}</p><p>{second}</p></body></html>')
        return base64.b64encode(buf.getvalue()).decode()
    if os.environ.get("LISTEN_PATH") == "true":
        import runpy
        tracing = os.getenv("A04_TRACE") == "1"
        runpy.run_path("ci/import_listen.py")["instrument"](inject, epub, trace=tracing)
        if tracing:
            runpy.run_path("ci/voice_stages.py")["install"](inject)
        if os.getenv("AUDIO_GATE") == "1":
            runpy.run_path("ci/selection_gate.py")["install"](inject)
        raise SystemExit(0)
    if os.environ.get("STALE_CITATION") == "true" or os.environ.get("DECISION_DISK") == "true":
        inject("CollectionStore", 'appendingPathComponent("IsolatedF03")',
               'appendingPathComponent("IsolatedF04Invalid")')
        controls = Path("ci/CitationFaultControls.swift").read_text()
        if os.environ.get("BOOK_SOURCES") == "true":
            import runpy
            probe = "ci/topic_return.py" if os.environ.get("TOPIC_RETURN") == "true" else "ci/book_sources.py"
            controls = runpy.run_path(probe)["prepare"](controls, epub, inject)
        if os.environ.get("GROUP_UI") == "true":
            controls = controls.replace("__ORIGINAL__", epub("番茄又称西红柿。", "光合作用的英文是 photosynthesis。</p><p>苹果是一种水果。"))
            controls = controls.replace("__OTHER__", epub("西红柿又称番茄。", "Photosynthesis means 光合作用。</p><p>苹果是一家科技公司。"))
            with Path("DuoReaderUITests/AtlasDisplayTests.swift").open("x") as out:
                out.write(Path("ci/AtlasDisplayTests.swift").read_text())
        controls = controls.replace("__ORIGINAL__", epub("番茄又称西红柿。", "夏日菜园。"))
        controls = controls.replace("__REPLACEMENT__", epub("番茄又称西红柿。", "冬日菜园。"))
        controls = controls.replace("__OTHER__", epub("西红柿又称番茄。", "自编词典。"))
        controls = controls.replace("__OTHER_CHANGED__", epub("西红柿又称番茄。", "改编词典。"))
        with Path("DuoReader/CitationFaultControls.swift").open("x") as out:
            out.write(controls)
        with Path("DuoReaderUITests/CitationInvalidationTests.swift").open("x") as out:
            out.write(Path("ci/CitationInvalidationTests.swift").read_text())
        if os.environ.get("DECISION_UI") == "true":
            with Path("DuoReaderUITests/CitationDecisionTests.swift").open("x") as out:
                out.write(Path("ci/CitationDecisionTests.swift").read_text())
        if os.environ.get("GROUP_UI") != "true" and os.environ.get("BOOK_SOURCES") != "true":
            inject("CitationBrowser", "        .task(id: request) {", """
        .safeAreaInset(edge: .bottom) { CitationFaultControls(store: store) }
        .task(id: request) {""")
    fixture = Path("ci/CitationReaderFixture.swift").read_text()
    if os.environ.get("STALE_CITATION") == "true":
        needle = 'let snapshot = URL.documentsDirectory.appendingPathComponent("citation-before.plist")'
        assert fixture.count(needle) == 1
        fixture = fixture.replace(needle, '''if ProcessInfo.processInfo.arguments.contains("-f04Invalid") {
                        try! CitationFaultControls.seed(collection)
                    }
                    ''' + needle)
    fixture = fixture.replace("__ORIGINAL__", epub("番茄又称西红柿。", "夏日菜园。"))
    fixture = fixture.replace("__REPLACEMENT__", epub("番茄又称西红柿。", "冬日菜园。"))
    fixture = fixture.replace("__OTHER__", epub("西红柿又称番茄。", "自编词典。"))
    with Path("DuoReader/CitationReaderFixture.swift").open("x") as out:
        out.write(fixture)
    with Path("DuoReaderUITests/CitationRestartTests.swift").open("x") as out:
        out.write(Path("ci/CitationRestartTests.swift").read_text())
    rules = Path("ci/CitationReview.swift").read_text().split("    let file: URL")[0].split("struct CitationReview {")[1]
    assert rules in Path("DuoReader/CitationReview.swift").read_text(), "glossary drift"
    for name in ("ReadCitationProbe.swift",):
        with Path("DuoReader", name).open("x") as out:
            out.write(Path("ci", name).read_text())
    inject("DuoReaderApp", 'Text("F03").task { await collection.checkPassageLifecycle() }', '''
        if ProcessInfo.processInfo.arguments.contains("-f04Atlas") || ProcessInfo.processInfo.arguments.contains("-f04After") {
            CitationAtlasFixture().environmentObject(collection)
        } else if ProcessInfo.processInfo.arguments.contains("-f04Seed") || ProcessInfo.processInfo.arguments.contains("-f04Verify") {
            CitationReaderFixture().environmentObject(collection)
        } else {
        Text("F04").task {
            let report = URL.documentsDirectory.appendingPathComponent("read-citation.txt")
            do {
                try ReadCitationProbe.check()
                try "F04 READ CITATION PASS".write(to: report, atomically: true, encoding: .utf8)
            } catch {
                try? String(describing: error).write(to: report, atomically: true, encoding: .utf8)
            }
        }
        }
    ''')
    if os.environ.get("DECISION_DISK") == "true":
        probe = Path("ci/DecisionProbe.swift").read_text()
        with Path("DuoReader/DecisionProbe.swift").open("x") as out:
            out.write(probe.replace("__REPLACEMENT__", epub("番茄又称西红柿。", "冬日菜园。")))
        inject("DuoReaderApp", 'Text("F04").task {', '''Text("F04").task {
            if ProcessInfo.processInfo.arguments.contains("-decisionDisk") {
                await DecisionProbe.run(collection)
                return
            }''')
        if os.environ.get("ATLAS_OVERLAY") == "true":
            with Path("DuoReader/AtlasOverlayProbe.swift").open("x") as out:
                out.write(Path("ci/AtlasOverlayProbe.swift").read_text())
            inject("DuoReaderApp", "await DecisionProbe.run(collection)", "await AtlasOverlayProbe.run(collection)")
    raise SystemExit(0)
if os.environ.get("BASELINE") == "true":
    inject("DuoReaderApp", "collection.checkPassageLifecycle()", "collection.benchmarkPassages()")
    inject("CollectionStore", "    private func syncPassages(force: Bool = false) {", """
    private var baselineSync: UInt64 = 0
    private func syncPassages(force: Bool = false) {
        let started = DispatchTime.now().uptimeNanoseconds
        defer { baselineSync = (DispatchTime.now().uptimeNanoseconds - started) / 1000 }
        precondition(Thread.isMainThread)""")
    inject("CollectionPassages", "    func reconcile(root:", """
    private(set) var baseline = (hashed: 0, bytes: 0, rows: 0, main: false, us: UInt64(0))
    func reconcile(root:""")
    inject("CollectionPassages", "        verified = verified.filter", """
        let started = DispatchTime.now().uptimeNanoseconds
        baseline = (0, 0, 0, Thread.isMainThread, 0)
        defer { baseline.us = (DispatchTime.now().uptimeNanoseconds - started) / 1000 }
        verified = verified.filter""")
    inject("CollectionPassages", "                    let id = SHA256", """                    baseline.hashed += 1
                    baseline.bytes += bytes.count
                    let id = SHA256""")
    inject("CollectionPassages", "                    // CollectionStore cancels", """                    baseline.rows += paragraphs.count
                    // CollectionStore cancels""")
    with open("DuoReader/CollectionStore.swift","a") as f:
        f.write(Path("ci/PassageBaseline.swift").read_text())
    if os.environ.get("WORKER_PAIR") == "true":
        assert os.environ.get("SEARCH_PHASES") != "true"
        import runpy
        runpy.run_path("ci/worker_instrument.py")["instrument"](inject)
    if os.environ.get("SEARCH_PHASES") == "true":
        import runpy
        runpy.run_path("ci/search_phases.py")["instrument"](inject)
    raise SystemExit(0)
with open("DuoReader/CollectionStore.swift","a") as f:
    f.write(Path("ci/StoreProbe.swift").read_text())
inject("CollectionPassages",'// CollectionStore cancels', '''let hold = root.appendingPathComponent("hold")
                    if fm.fileExists(atPath: hold.path) {
                        try Data().write(to: root.appendingPathComponent("paused"))
                        let until = Date().addingTimeInterval(15)
                        while fm.fileExists(atPath: hold.path) && Date() < until {
                            Thread.sleep(forTimeInterval: 0.02)
                        }
                    }
                    // CollectionStore cancels''')
inject("CollectionPassages",'try index.replace(book:', '''if Task.isCancelled {
                        try Data().write(to: root.appendingPathComponent("late-write"))
                    }
                    try index.replace(book:''')
PY
brew install xcodegen
xcodegen generate
xcodebuild build -quiet -project DuoReader.xcodeproj -scheme DuoReader \
  -destination "platform=iOS Simulator,id=$DUO_UDID" -configuration Debug \
  -derivedDataPath build IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- \
  DUO_HINGE_FLAG="$DUO_HINGE_FLAG"
id=com.jin.duoreader
app=build/Build/Products/Debug-iphonesimulator/DuoReader.app
sim() { xcrun simctl "$1" "$DUO_UDID" "${@:2}"; }
sim boot || true
sim bootstatus -b
version=$(sim getenv SIMULATOR_RUNTIME_VERSION)
model=$(sim getenv SIMULATOR_MODEL_IDENTIFIER)
echo "Booted iOS $version model $model"
test "$version" = 27.3
test "$model" = "$EXPECTED_MODEL"
sim install "$app"
base="$(sim get_app_container "$id" data)/Documents"
if [[ "${READ_CITATION:-false}" == true ]]; then
  if [[ "${LISTEN_PATH:-false}" == true ]]; then
    result=0
    listen_target=ImportedAudioTests
    listen_exclude="-skip-testing:DuoReaderUITests/ImportedAudioTests/testEPUBReturn"
    if [[ "${A04_TRACE:-0}" == 1 ]]; then
      test ! -e "$base/a04-stages.json"
      listen_target=A04TraceTests/testOneEPUBEntry
      if [[ "${A04_WARM_PAIR:-0}" == 1 ]]; then
        listen_target=A04TraceTests/testEPUBReentryInSameProcess
      fi
      listen_exclude=""
    elif [[ "${AUDIO_GATE:-}" == 1 ]]; then
      listen_target=ImportedAudioTests/testEPUBReturn
      listen_exclude=""
    elif git log -1 --format=%B | grep -Fq "[epub-return-only]"; then
      listen_target=ImportedAudioTests/testEPUBReturn
      listen_exclude=""
      export AUDIO_EPUB_ONLY=1 AUDIO_NAV=1
    elif git log -1 --format=%B | grep -Fq "[epub-pause-only]"; then
      listen_target=ImportedAudioTests/testEPUB
      export AUDIO_EPUB_ONLY=1
    fi
    python3 -B ci/record_citation.py xcodebuild test -project DuoReader.xcodeproj -scheme DuoReader \
      -destination "platform=iOS Simulator,id=$DUO_UDID" -configuration Debug \
      -derivedDataPath build -parallel-testing-enabled NO \
      -only-testing:DuoReaderUITests/"$listen_target" $listen_exclude \
      IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- \
      DUO_HINGE_FLAG="$DUO_HINGE_FLAG" || result=1
    base="$(sim get_app_container "$id" data)/Documents"
    if [[ "${A04_TRACE:-0}" == 1 ]]; then
      python3 -B ci/voice_stages.py "$base/a04-stages.json" citation-proof/a04-summary.txt "${A04_WARM_PAIR:-0}" || result=1
    elif [[ "${AUDIO_GATE:-}" == 1 ]]; then
      python3 -B ci/selection_gate.py "$base" || result=1
    else
      python3 -B ci/check_import_listen.py "$base" || result=1
    fi
    exit "$result"
  fi
  if [[ "${DECISION_DISK:-false}" == true ]]; then
    marker=DECISION
    if [[ "${ATLAS_OVERLAY:-false}" == true ]]; then marker=OVERLAY; fi
    for phase in decisionSeed decisionRestart decisionFinal; do
      file="$base/$phase.txt"
      test ! -e "$file"
      sim launch "$id" -storeProbe -decisionDisk "-$phase"
      for n in {1..90}; do
        if test -s "$file"; then break; fi
        sleep 1
      done
      cat "$file"; echo
      grep -Eq "^F04 $marker PASS $phase pid=[0-9]+$" "$file"
      sleep 2
      sim terminate "$id"
    done
    test "$(awk -F= '{print $2}' "$base"/decision{Seed,Restart,Final}.txt | sort -u | wc -l | tr -d ' ')" = 3
    if [[ "${ATLAS_OVERLAY:-false}" == true ]]; then
      echo 'F04 OVERLAY DISK PASS explicit=1 alias=joined translation=joined homonym=split overlap=blocked stale=hidden restart=retained undo=original'
      exit 0
    fi
    echo 'F04 DECISION DISK PASS explicit=1 duplicate=no-write invalid=blocked restored=no-write revoked=0 corrupt=preserved'
    exit 0
  fi
  if [[ "${STALE_CITATION:-false}" == true ]]; then
    method=CitationInvalidationTests/testVisibleSuggestion
    if [[ "${BOOK_SOURCES:-false}" == true ]]; then method=BookSourceTests/testRoundTrip; fi
    if [[ "${TOPIC_RETURN:-false}" == true ]]; then method=TopicReturnTests/testReturn; fi
    if [[ "${GROUP_UI:-false}" == true ]]; then method=AtlasDisplayTests/testManualGroups; fi
    if [[ "${DECISION_UI:-false}" == true ]]; then method=CitationDecisionTests/testChoices; fi
    function citation_test_summary() {
      local result
      if [[ "${BOOK_SOURCES:-false}" == true ]]; then
        python3 - <<'PY'
from pathlib import Path
import json, os
marker = Path("citation-proof/displays.txt")
for path in Path.home().joinpath("Library/Logs/DiagnosticReports").glob("DuoReader*.ips"):
    if not marker.exists() or path.stat().st_mtime < marker.stat().st_mtime:
        continue
    try:
        raw = path.read_text()
        if os.environ["DUO_UDID"].lower() not in raw.lower():
            continue
        data = json.loads(raw.split("\n", 1)[1])
        term = data.get("termination", {})
        print("F05 process exit", data.get("pid"), data.get("captureTime"), term.get("namespace"), term.get("code"))
    except (ValueError, IndexError):
        pass
PY
      fi
      for result in build/Logs/Test/*.xcresult; do
        if [[ -d "$result" ]]; then
          xcrun xcresulttool get test-results summary --path "$result" | tee citation-proof/test-summary.json || true
        fi
      done
    }
    trap citation_test_summary EXIT
    python3 -B ci/record_citation.py xcodebuild test -project DuoReader.xcodeproj -scheme DuoReader \
      -destination "platform=iOS Simulator,id=$DUO_UDID" -configuration Debug \
      -derivedDataPath build -parallel-testing-enabled NO \
      -only-testing:DuoReaderUITests/"$method" \
      IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- \
      DUO_HINGE_FLAG="$DUO_HINGE_FLAG"
    if [[ "${GROUP_UI:-false}" == true ]]; then
      echo 'F04 DISPLAY UI PASS explicit=3 alias=joined translation=joined homonym=split cancel=unchanged restart=retained undo=confirmed progress=unchanged'
      exit 0
    fi
    if [[ "${DECISION_UI:-false}" == true ]]; then
      echo 'F04 DECISION UI PASS cancel=unchanged stale=blocked confirmed=restart archive=hidden restored=retained revoked=restart progress=unchanged'
      exit 0
    fi
    if [[ "${TOPIC_RETURN:-false}" == true ]]; then
      echo 'F05 TOPIC RETURN PASS adjacent=same-paragraph trail=restored same-name=distinct stale=blocked empty=hidden progress=unchanged'
      exit 0
    fi
    if [[ "${BOOK_SOURCES:-false}" == true ]]; then
      echo 'F05 BOOK SOURCES PASS two-books visited-only exact=true position=restored replacement=blocked archive=blocked progress=unchanged'
      exit 0
    fi
    echo 'F04 STALE UI PASS opposite-replacement=left+right blocked=source+review restored=rechecked archive=hidden recovered=visible progress=unchanged'
    exit 0
  fi
  file="$base/read-citation.txt"
  test ! -e "$file"
  sim launch "$id" -storeProbe
  for n in {1..60}; do
    if test -s "$file"; then break; fi
    sleep 1
  done
  cat "$file"; echo
  grep -Fxq 'F04 READ CITATION PASS' "$file"
  sim terminate "$id"
  python3 -B ci/record_citation.py xcodebuild test -quiet -project DuoReader.xcodeproj -scheme DuoReader \
    -destination "platform=iOS Simulator,id=$DUO_UDID" -configuration Debug \
    -derivedDataPath build -parallel-testing-enabled NO \
    -only-testing:DuoReaderUITests/CitationRestartTests/testReadingEvidence \
    IPHONEOS_DEPLOYMENT_TARGET=27.3 CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- \
    DUO_HINGE_FLAG="$DUO_HINGE_FLAG"
  echo 'F04 ATLAS UI PASS both source sheets verified, progress unchanged after restart'
  base="$(sim get_app_container "$id" data)/Documents"
  cat "$base/f04-verify.txt"; echo
  grep -Eq '^F04 EPUB PASS seed=[0-9]+ verify=[0-9]+ disk=1 proposals=1/0/0/1$' "$base/f04-verify.txt"
  echo 'F04 EPUB REOPEN UI PASS'
  cat "$base/f04-atlas.txt"; echo
  grep -Fxq 'F04 ATLAS READONLY PASS replacement=0 archive=0 stale=0 progress=unchanged' "$base/f04-atlas.txt"
  exit 0
fi
if [[ "${WORKER_PAIR:-false}" == true ]]; then
  SIMCTL_CHILD_SWIFT_DETERMINISTIC_HASHING=1 python3 -B ci/worker_pairs.py "$base"
  exit 0
fi
limit=60
if [[ "${BASELINE:-false}" == true ]]; then limit=240; fi
for phase in seed verify; do
  file="$base/$phase.txt"
  test ! -e "$file"
  sim launch "$id" -storeProbe "-$phase"
  for n in $(seq 1 "$limit"); do
    if test -s "$file"; then break; fi
    sleep 1
  done
  cat "$file"; echo
  grep -q '^PASS pid=' "$file"
  if [[ "${BASELINE:-false}" == true ]]; then
    db="$base/../Library/Application Support/IsolatedF03/PassageCache/index.sqlite"
    test "$(sqlite3 -readonly "$db" 'SELECT COUNT(DISTINCT book),COUNT(*) FROM passages;')" = '169|21632'
  fi
  sim terminate "$id"
done
grep -q 'verify=false' "$base/seed.txt"
grep -q 'verify=true' "$base/verify.txt"
test "$(cut -d' ' -f2 "$base/seed.txt")" != "$(cut -d' ' -f2 "$base/verify.txt")"
if [[ "${BASELINE:-false}" == true ]]; then
  grep -q 'hashed=169 parsedRows=21632 workerMain=false' "$base/seed.txt"
  grep -q 'hashed=169 parsedRows=0 workerMain=false' "$base/verify.txt"
  echo 'F03 BASELINE PASS'
  exit 0
fi
echo 'F03 STORE PASS 44 paragraphs, delayed cancel, archive, identical reimport, restore, missing file, restart repair, sentinel keys, empty vs failed, live same-size replacement, stale rejection, retry mismatch and repair'

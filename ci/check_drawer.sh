#!/bin/bash
set -euo pipefail
mkdir -p drawer
cp shots/displays.txt drawer/
testcase=testPhoneDirectory
display=()
extra=()
if [[ "$SUITE" == drawer-duo ]]; then
  testcase=testDuoDrawer
  outer=$(sed -nE 's/.*\(([0-9]+)\) LCD:.*/\1/p' shots/displays.txt)
  test -n "$outer"
  display=(--display="$outer")
fi
if [[ "${LENS:-false}" == true ]]; then
  testcase=testPhoneLens
  if [[ "$SUITE" == drawer-duo ]]; then testcase=testDuoLens; fi
  if [[ "${QUIET:-false}" == true ]]; then testcase=${testcase%Lens}QuietLens; fi
  RECENT=true
elif [[ "${FIVE_RACKS:-false}" == true ]]; then
  testcase=testPhoneFloors
  if [[ "$SUITE" == drawer-duo ]]; then testcase=testDuoFloors; fi
  if [[ "${RECENT:-false}" == true ]]; then testcase=${testcase%Floors}Recent; fi
  if [[ "${ORDER:-false}" == true ]]; then testcase=${testcase%Recent}Order; fi
  if [[ "${NINTH:-false}" == true ]]; then testcase=${testcase%Floors}Ninth; fi
  if [[ "${CYCLE:-false}" == true ]]; then testcase=${testcase%Floors}Cycle; fi
fi
if [[ "${CHANGES:-false}" == true ]]; then
  testcase=testPhoneChanges
  if [[ "$SUITE" == drawer-duo ]]; then testcase=testDuoChanges; fi
  if [[ "${ACCOUNT:-false}" == true ]]; then testcase=${testcase%Changes}Account; fi
  RECENT=true
fi
if [[ "${PASSAGE:-false}" == true ]]; then
  testcase=testPhonePassage
  if [[ "$SUITE" == drawer-duo ]]; then testcase=testDuoPassage; fi
  if [[ "${RECOVERY:-false}" == true ]]; then testcase=${testcase%Passage}Recovery; fi
  RECENT=true
fi
if [[ "${TRANSFER:-false}" == true ]]; then
  testcase=testPhoneTransfer
  if [[ "$SUITE" == drawer-duo ]]; then testcase=testDuoTransfer; fi
  RECENT=true
fi
if [[ "${REGION:-false}" == true ]]; then
  testcase=testPhoneRegion
  if [[ "$SUITE" == drawer-duo ]]; then testcase=testDuoRegion; fi
  RECENT=true
fi
if [[ "${TWINS:-false}" == true ]]; then
  testcase=testPhoneTwins
  RECENT=true
  if [[ "$SUITE" == drawer-duo ]]; then
    testcase=testDuoTwins
    inner=$(sed -nE 's/.*\(([0-9]+)\) LCD-1:.*/\1/p' shots/displays.txt)
    test -n "$inner"
    display=(--display="$inner")
  fi
fi
if [[ "${PLAQUE:-false}" == true ]]; then
  testcase=testPhonePlaque
  if [[ "$SUITE" == drawer-duo ]]; then testcase=testDuoPlaque; fi
  RECENT=true
fi
if [[ "${PICKER:-false}" == true ]]; then
  testcase=testPhonePicker
  if [[ "$SUITE" == drawer-duo ]]; then testcase=testDuoPicker; fi
  if [[ "${SERVICE_ONLY:-false}" == true ]]; then
    testcase=${testcase%Picker}Service
  else
    extra=("-only-testing:DuoReaderUITests/DrawerTests/${testcase%Picker}Service")
  fi
  container=$(xcrun simctl get_app_container "$DUO_UDID" com.jin.duoreader data)
  test -d "$container/Documents"
  ( set -C; printf '文学小说\n夜色降临，图书馆的小灯依次亮了起来。\n窗边的读者合上散文集，在纸上写下今天的故事。\n' > "$container/Documents/OrbitD10.txt" )
fi
xcrun simctl io "$DUO_UDID" recordVideo ${display[@]+"${display[@]}"} --codec=h264 drawer/session.mp4 >drawer/video.log 2>&1 &
pid=$!
finish_capture() {
  if [[ "${RECENT:-false}" == true ]]; then
    vm_stat > drawer/memory.txt || true
    ps -axo pid,rss,%cpu,comm | grep -E 'SimMetalHost|DuoReader' >> drawer/memory.txt || true
    /usr/bin/log show --last 10m --predicate 'process == "SimMetalHost"' --style compact > drawer/metal.log 2>&1 || true
    for report in "$HOME"/Library/Logs/DiagnosticReports/SimMetalHost*.ips; do
      if [[ -f "$report" ]]; then cp "$report" "drawer/$(basename "$report").txt" || true; fi
    done
  fi
  if [[ "${FIVE_RACKS:-false}" == true || "${LENS:-false}" == true ]]; then
    container=$(xcrun simctl get_app_container "$DUO_UDID" com.jin.duoreader data)
    if [[ "${RECENT:-false}" == true ]]; then cp "$container/tmp/shelf-events.tsv" drawer/events.txt || true; fi
    if [[ "${ORDER:-false}" == true ]]; then
      for report in "$container"/tmp/order-first-*.tsv; do
        if [[ -f "$report" ]]; then cp "$report" drawer/order-first.txt; fi
      done
    fi
    if [[ "${TWINS:-false}" == true ]]; then
      cp "$container"/tmp/twin-*.png drawer/ || true
    fi
    for report in "$container"/tmp/FiveRacks-*/cycles.txt; do
      if [[ -f "$report" ]]; then cp "$report" drawer/cycles.txt; fi
    done
  fi
  kill -INT "$pid" || true
  wait "$pid" || true
  if [[ -d Drawer.xcresult ]]; then
    xcrun xcresulttool export attachments --path Drawer.xcresult --output-path drawer/frames
  fi
}
trap finish_capture EXIT
xcodebuild test-without-building -project DuoReader.xcodeproj -scheme DuoReader \
  -destination "platform=iOS Simulator,id=$DUO_UDID" -derivedDataPath build \
  -parallel-testing-enabled NO ${extra[@]+"${extra[@]}"} "-only-testing:DuoReaderUITests/DrawerTests/$testcase" \
  -resultBundlePath Drawer.xcresult CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- | tee drawer/test.log
finish_capture
trap - EXIT
test -s drawer/session.mp4
if [[ "${PASSAGE:-false}" == true ]]; then
  if [[ "${RECOVERY:-false}" == true ]]; then
    grep -F 'F03-original-40-6-preserved' drawer/events.txt
    grep -F 'F03 retry wait empty failure restore original' drawer/test.log
    exit 0
  fi
  grep -F 'F03-epub-archive-recover-stale-context' drawer/events.txt
  grep -F 'F03-original-40-6-preserved' drawer/events.txt
  grep -F 'F03-reader-40-note-preserved' drawer/events.txt
  for i in 0 1 2; do grep -F "F03 original $i " drawer/test.log; done
  exit 0
fi
if [[ "${TRANSFER:-false}" == true ]]; then
  for event in http-1-books-2 retry-2-books-2 added-3-books-3 duplicate-4-books-3; do
    grep -F "D07-$event" drawer/events.txt
  done
  test "$(grep -c D07-id- drawer/events.txt)" = 2
  test "$(grep D07-id- drawer/events.txt | sed 's/.*D07-id-//' | sort -u | wc -l)" -eq 1
  grep -F "D07 UI restricted" drawer/test.log
  exit 0
fi
if [[ "${CHANGES:-false}" == true ]]; then
  for step in 0 1 2 3 4; do
    if [[ "${ACCOUNT:-false}" == true ]]; then
      grep -F "D06-account-$step-" drawer/events.txt
      grep -F "D06-account-closed" drawer/events.txt
      if [[ "$step" == 0 ]]; then
        for event in return-action-true presented-false store-disappeared sheet-dismissed; do
          grep -F "D06-$event" drawer/events.txt
        done
      fi
    fi
    grep -F "D06-transition-$step-stale-ignored" drawer/events.txt
    grep -F "D06 dynamic $step " drawer/test.log
  done
  grep -F "D06 inventory intact" drawer/test.log
  exit 0
fi
if [[ "${REGION:-false}" == true ]]; then
  grep -F 'D06-matrix-14x2-language-3' drawer/events.txt
  grep -F 'D06 locked cover' drawer/test.log
  if [[ "$SUITE" == drawer-duo ]]; then
    grep -F 'D06 locked open' drawer/test.log
    grep -F 'D06 locked return' drawer/test.log
  fi
  grep -F 'D06 locked reopen' drawer/test.log
  exit 0
fi
if [[ "${TWINS:-false}" == true ]]; then
  grep -F 'TWIN swapped 2-A01 2-B01' drawer/test.log
  for slot in 0 1; do
    grep -F "twin-orbit-d05-$slot-星港深空观测与航行档案甲" drawer/events.txt
    grep -F "twin-orbit-d14-$slot-星港深空观测与航行档案乙" drawer/events.txt
    for id in d05 d14; do test -s "drawer/twin-orbit-$id-$slot.png"; done
  done
  exit 0
fi
if [[ "${PLAQUE:-false}" == true ]]; then
  grep -F 'D05 model 8-7-8' drawer/cycles.txt
  grep -F 'D05-orbit-d05-hexagon-cyan-星港' drawer/events.txt
  grep -F 'D05-orbit-d05-hexagon-cyan-OrbitalArchiveDelta' drawer/events.txt
  grep -F 'D05 orbit-d05 renamed 2-A01' drawer/test.log
  exit 0
fi
if [[ "${LENS:-false}" == true ]]; then
  grep -F 'D03-model-ok' drawer/events.txt
  grep -F 'D03-end-1-' drawer/events.txt
  grep -F 'D03-end--1-' drawer/events.txt
  rounds=1
  if [[ "${QUIET:-false}" == true ]]; then
    if [[ "$SUITE" == drawer-duo ]]; then rounds=2; fi
    grep 'D03-style-' drawer/events.txt
    test "$(grep -c 'D03-style-1-quiet=true-.*vertical=false-scale=1.0-offset=0.0-spring=false' drawer/events.txt)" -ge "$rounds"
    if grep 'D03-style-' drawer/events.txt | grep -v 'quiet=true-.*scale=1.0-offset=0.0-spring=false'; then exit 1; fi
  fi
  test "$(grep -Fc 'D03-end-1-' drawer/events.txt)" = "$rounds"
  test "$(grep -Fc 'D03-end--1-' drawer/events.txt)" = "$((3*rounds))"
  grep -F 'DRAWER reset' drawer/test.log
  exit 0
fi
if [[ "${PICKER:-false}" == true ]]; then
  grep -F "SERVICE imported archived restored OrbitD10 1-A02" drawer/test.log
  if [[ "${SERVICE_ONLY:-false}" == true ]]; then
    ! grep -F "Picker]' started" drawer/test.log || exit 1
    grep -F "Service]' passed" drawer/test.log
  else
    grep -F "PICK system imported archived restored OrbitD10 1-A02" drawer/test.log
  fi
elif [[ "${CYCLE:-false}" == true ]]; then
  grep -F "seed=two-literature" drawer/cycles.txt
  grep -F "CYCLE moved archived recovered 2-A01" drawer/test.log
elif [[ "${FIVE_RACKS:-false}" == true ]]; then
  if [[ "${ORDER:-false}" == true ]]; then
    grep -F "D01 model 0-5 repeat 4532 archive 421 recover 4532" drawer/cycles.txt
    grep -F "D01-order-2-星河观测日志与远方灯塔的漫长冬夜-prior-5" drawer/order-first.txt
    grep -F "D01-reloaded-54321" drawer/events.txt
    grep -F "ORDER reopened 5432" drawer/test.log
    exit 0
  fi
  if [[ "${NINTH:-false}" == true ]]; then
    grep -F "books=169 racks=33 floors=9 target=9-A01" drawer/cycles.txt
    grep -F "book=九层定位校验册" drawer/test.log
  else
    grep -F "literature=6-7-6 tech=0-1-0 floor=0 directory=removed" drawer/cycles.txt
  fi
  if [[ "${RECENT:-false}" == true ]]; then
    grep -F "D01 tapped 雾港来信" drawer/test.log
    grep -F "D01-model-old-upper-unread-1-samples-4" drawer/events.txt
    grep -F "navigate-2-all" drawer/events.txt
    grep -F "D01-read-reader.sample.mist-floor-1-prior-0" drawer/events.txt
  else
    grep -F "FLOORS restored 长河落日" drawer/test.log
  fi
else
  grep -F "DRAWER reset" drawer/test.log
fi

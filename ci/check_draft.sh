#!/bin/bash
set -euo pipefail
mkdir -p draft
cp shots/displays.txt draft/
testcase=testPhoneDraft
display=()
if [[ "$SUITE" == draft-duo ]]; then
  testcase=testDuoDraft
  inner=$(sed -nE 's/.*\(([0-9]+)\) LCD-1:.*/\1/p' shots/displays.txt)
  test -n "$inner"
  display=(--display="$inner")
fi
last=cancelled
if [[ "${SELECTION:-false}" == true ]]; then
  testcase="${testcase%Draft}Selection"
  last=readback
fi
xcrun simctl io "$DUO_UDID" recordVideo ${display[@]+"${display[@]}"} --codec=h264 draft/session.mp4 >draft/video.log 2>&1 &
pid=$!
finish_capture() {
  kill -INT "$pid" || true
  wait "$pid" || true
  if [[ -d Draft.xcresult ]]; then
    xcrun xcresulttool export attachments --path Draft.xcresult --output-path draft/frames
  fi
}
trap finish_capture EXIT
xcodebuild test-without-building -project DuoReader.xcodeproj -scheme DuoReader \
  -destination "platform=iOS Simulator,id=$DUO_UDID" -derivedDataPath build \
  -parallel-testing-enabled NO "-only-testing:DuoReaderUITests/DraftTests/$testcase" \
  -resultBundlePath Draft.xcresult CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- | tee draft/test.log
finish_capture
trap - EXIT
test -s draft/session.mp4
grep -F "DRAFT $last" draft/test.log

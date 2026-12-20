#!/bin/bash
set -euo pipefail
mkdir -p drawer
cp shots/displays.txt drawer/
testcase=testPhoneDirectory
display=()
if [[ "$SUITE" == drawer-duo ]]; then
  testcase=testDuoDrawer
  outer=$(sed -nE 's/.*\(([0-9]+)\) LCD:.*/\1/p' shots/displays.txt)
  test -n "$outer"
  display=(--display="$outer")
fi
xcrun simctl io "$DUO_UDID" recordVideo ${display[@]+"${display[@]}"} --codec=h264 drawer/session.mp4 >drawer/video.log 2>&1 &
pid=$!
finish_capture() {
  kill -INT "$pid" || true
  wait "$pid" || true
  if [[ -d Drawer.xcresult ]]; then
    xcrun xcresulttool export attachments --path Drawer.xcresult --output-path drawer/frames
  fi
}
trap finish_capture EXIT
xcodebuild test-without-building -project DuoReader.xcodeproj -scheme DuoReader \
  -destination "platform=iOS Simulator,id=$DUO_UDID" -derivedDataPath build \
  -parallel-testing-enabled NO "-only-testing:DuoReaderUITests/DrawerTests/$testcase" \
  -resultBundlePath Drawer.xcresult CODE_SIGNING_ALLOWED=YES CODE_SIGN_IDENTITY=- | tee drawer/test.log
finish_capture
trap - EXIT
test -s drawer/session.mp4
grep -F "DRAWER reset" drawer/test.log

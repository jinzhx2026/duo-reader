set +x
set -euo pipefail
umask 077
exec 3>&1
exec >/dev/null 2>&1
phase=INPUTS
trap 'printf "DOCX HOSTED COMPILE %s FAIL\n" "$phase" >&3' ERR
test -z "${RUNNER_DEBUG:-}"
[[ "$GITHUB_SHA" =~ ^[a-f0-9]{40}$ ]]
runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
temp="$(mktemp -d "$runner_temp/docx-formal-compile.XXXXXXXX")"
trap 'cd /; rm -rf -- "$temp"' EXIT
cd "$temp"
export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1
git init -q src
cd src
git -c credential.helper= fetch -q --no-tags --depth=1024 https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"
git checkout -q --detach FETCH_HEAD
base=__EXACT_PARENT__
formal=1cede001a6f0767e31b81f4980e47b206ff31c60
path=.github/workflows/duo-docx-formal-hosted-compile-v1.yml
test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
test "$(git show -s --format=%P HEAD)" = "$base"
test "$(git show -s --format=%B HEAD)" = 'Compile exact formal DOCX hosted case only [duo-docx-formal-hosted-compile-v1]'
test "$(git diff --no-renames --name-status "$base" HEAD)" = "$(printf 'A\t%s' "$path")"
test "$(git ls-tree HEAD -- "$path" | cut -d' ' -f1)" = 100644
for ref in "$formal" 4aa692301e70d4169c569963324a4852dd2e34fd 8fe7590adc0fdedff1262916dce9e0383658c656; do
  git merge-base --is-ancestor "$ref" HEAD
done
test "$(git rev-parse HEAD~__FORMAL_DISTANCE__)" = "$formal"
helper="$PWD/ci/docx-formal-baseline-verification-draft/hosted_scope.py"
printf '5c3ab7f5f2bb8bec8bc41b70a9281c61541562c96f8a1e65b67b71c6e1e40c73  %s\n' "$helper" | shasum -a 256 -c -
mkdir -m 700 "$temp/process-tmp"
export TMPDIR="$temp/process-tmp"
git worktree add -q --detach "$temp/control" "$formal"
git worktree add -q --detach "$temp/candidate" "$formal"
python3 -B "$helper" "$temp/candidate"
swift="$temp/candidate/DuoReaderUITests/DOCXFormalBaselineRestoreTests.swift"
printf '419fe20bf1651dc3f2d8ff022109ba6f9f516a1b41c9c73a6534078376ac79d1  %s\n' "$swift" | shasum -a 256 -c -
printf 'DOCX HOSTED COMPILE INPUTS OK\n' >&3
phase=TOOLCHAIN
export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
test "$(uname -s):$(uname -m)" = Darwin:arm64
test "$(xcodebuild -version)" = "$(printf 'Xcode 27.3\nBuild version 27C47')"
export USER="$(id -un)"
export LOGNAME="$USER"
unset GH_TOKEN GITHUB_TOKEN ACTIONS_RUNTIME_TOKEN GITHUB_ENV GITHUB_OUTPUT GITHUB_STEP_SUMMARY
test "$(xcrun --sdk iphonesimulator --show-sdk-version)" = '27.3'
test "$(xcrun --sdk iphonesimulator --show-sdk-path)" = "$DEVELOPER_DIR/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk"
xcrun --sdk iphonesimulator metal --version
phase=GENERATOR
curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 --max-filesize 60000000 https://github.com/yonaskolb/XcodeGen/releases/download/2.46.0/xcodegen.zip -o "$temp/xcodegen.zip"
printf '4d9e34b62172d645eed6457cac13fc222569974098ef4ee9c3368bedf0196806  %s\n' "$temp/xcodegen.zip" | shasum -a 256 -c -
/usr/bin/ditto -x -k "$temp/xcodegen.zip" "$temp/gen"
generator="$temp/gen/xcodegen/bin/xcodegen"
test -f "$temp/gen/xcodegen/share/xcodegen/SettingPresets/Platforms/iOS.yml"
[[ "$("$generator" --version)" =~ ^(Version:\ )?2[.]46[.]0$ ]]
printf 'DOCX HOSTED COMPILE TOOLCHAIN OK\n' >&3
phase=PBX
for kind in control candidate; do
  (cd "$temp/$kind"; "$generator" generate --spec project.yml; plutil -convert json -o "$temp/$kind.json" DuoReader.xcodeproj/project.pbxproj)
  git -C "$temp/$kind" diff --quiet "$formal" -- DuoReader Config Share DuoReaderUITests project.yml
  git -C "$temp/$kind" diff --cached --quiet "$formal"
done
for gen in Config/Reader.plist Config/Share.plist; do
  test -f "$temp/control/$gen"
  test ! -L "$temp/control/$gen"
  test ! -L "$temp/candidate/$gen"
  cmp "$temp/control/$gen" "$temp/candidate/$gen"
done
python3 -I -B "$temp/pbxcheck.py" "$temp/control.json" "$temp/candidate.json" "$temp/candidate" -
printf 'DOCX HOSTED COMPILE PBX OK\n' >&3
phase=BUILD_FOR_TESTING
cd "$temp/candidate"
xcodebuild build-for-testing -project DuoReader.xcodeproj -scheme DuoReader -configuration Debug -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' -derivedDataPath "$temp/derived" -clonedSourcePackagesDirPath "$temp/packages" -disablePackageRepositoryCache CLANG_MODULE_CACHE_PATH="$temp/modules" ARCHS=arm64 ONLY_ACTIVE_ARCH=NO CODE_SIGNING_ALLOWED=NO
phase=FILELIST
test -x "$temp/derived/Build/Products/Debug-iphonesimulator/DuoReader.app/DuoReader"
test -x "$temp/derived/Build/Products/Debug-iphonesimulator/DuoReader.app/PlugIns/BookShare.appex/BookShare"
test -x "$temp/derived/Build/Products/Debug-iphonesimulator/DuoReaderUITests-Runner.app/PlugIns/DuoReaderUITests.xctest/DuoReaderUITests"
python3 -I -B "$temp/pbxcheck.py" "$temp/control.json" "$temp/candidate.json" "$temp/candidate" "$temp/derived"
git diff --quiet "$formal" -- DuoReader Config Share DuoReaderUITests project.yml
printf '419fe20bf1651dc3f2d8ff022109ba6f9f516a1b41c9c73a6534078376ac79d1  %s\n' "$swift" | shasum -a 256 -c -
printf 'DOCX HOSTED COMPILE COMPLETE\n' >&3

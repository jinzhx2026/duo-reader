#!/bin/bash
# Isolated build directory only. Retain the package and model licenses.
set -euo pipefail
cd ci/live
test ! -e supertonic.swift
git clone -q --no-checkout https://github.com/onethreeeseven/supertonic.swift.git
git -C supertonic.swift checkout -q --detach e26051d312031b0c1238f6114ab4ce899c31a148
if [[ "$(uname)" == Darwin ]]; then
  # The upstream pod CDN has a TLS issue. Use Microsoft's same-version NuGet package.
  (
    cd supertonic.swift
    curl -fsSL --retry 3 https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime/1.24.2/microsoft.ml.onnxruntime.1.24.2.nupkg -o ort.nupkg
    echo '782564d3d68e87269ea1812cc94710ad06fe014faf093f01a6f89d0bd58719d3  ort.nupkg' | shasum -a 256 -c -
    unzip -q ort.nupkg 'runtimes/ios/native/onnxruntime.xcframework.zip' LICENSE -d microsoft
    unzip -q microsoft/runtimes/ios/native/onnxruntime.xcframework.zip
    ls onnxruntime.xcframework
  )
fi
python3 - <<'PY'
from pathlib import Path
import os, platform
base = Path("supertonic.swift")
if platform.system() == "Darwin":
    manifest = base / "Package.swift"
    code = manifest.read_text()
    start = code.index('url: "https://download.onnxruntime.ai/')
    end = code.index(')', start)
    manifest.write_text(code[:start] + 'path: "onnxruntime.xcframework"' + code[end:])
    if os.getenv("VOICE_COREML_TRIAL") == "1":
        source = base / "Sources/CSupertonic/CSupertonic.c"
        before = source.read_text()
        hook = "    int succeeded = accept_status(runtime, runtime->api->SetIntraOpNumThreads"
        assert before.count(hook) == 1
        # Explicitly require registration. A successful registration alone does
        # not imply that all nodes (or any) used Apple hardware acceleration.
        block = """
    const char *keys[] = {"ModelFormat", "MLComputeUnits", "RequireStaticInputShapes", "ProfileComputePlan"};
    const char *values[] = {"MLProgram", "ALL", "0", "1"};
    if (!accept_status(runtime, runtime->api->SessionOptionsAppendExecutionProvider(
                options, "CoreML", keys, values, 4), error)) {
        runtime->api->ReleaseSessionOptions(options);
        free(session);
        return NULL;
    }
    fprintf(stderr, "VOICE CoreML EP registered: %s\\n", path);
"""
        source.write_text('#include <stdio.h>\n' + before.replace(hook, block + hook))
# The reference Python demo uses 10 steps. Expose the identical count in Swift.
lang = base / 'Sources/Supertonic/Language.swift'
source = lang.read_text()
assert source.count('case high = 16') == 1
lang.write_text(source.replace('case high = 16', 'case reference = 10\n        case high = 16'))
PY

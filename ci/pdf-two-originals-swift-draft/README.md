# Independent test-only PDF preference Swift fragments
`python3 -B prepare.py EXACT_FORMAL_REPO NEW_PRIVATE_OUTPUT_DIR` verifies
all three formal source hashes and byte-equivalence to branch HEAD,
copies actual pinned synthetic inputs, and emits six unchanged excerpts.
No product paths get written. Test prerequisites are no compiler for
prepare; existing Linux Swift/Foundation for the optional actual harness:

    (cd NEW_PRIVATE_OUTPUT_DIR && for pdf in *.pdf; do echo "${pdf%.pdf}  $pdf"; done | sha256sum -c)
    swiftc -swift-version 5 NEW_PRIVATE_OUTPUT_DIR/Harness.swift -o NEW_PRIVATE_OUTPUT_DIR/harness
    NEW_PRIVATE_OUTPUT_DIR/harness NEW_PRIVATE_OUTPUT_DIR
    (cd NEW_PRIVATE_OUTPUT_DIR && for pdf in *.pdf; do echo "${pdf%.pdf}  $pdf"; done | sha256sum -c)

Paste actual output; do not report execution unless compiler and
binary return success. Exact excerpts: owned storage key; Anchor Codable,
preference key/effective mode; save; decode/clamp; page change line reset;
existing bounds guard. The closures accessing SwiftUI view state,
PDFKit page discovery, app startup and ReadingRecord calls are not
extracted. Injected synthetic line arrays do not validate PDFKit text;
test shim redirects unmodified UserDefaults.standard to an isolated
Foundation suite. Same identity reuse is forced only as counterexample;
never claim normal shelf failure. SHA checking of original bytes is an
outside preflight, and no test ever rewrites or exports an original.
This companion is not a parser, renderer, native receipt, or UI evidence.

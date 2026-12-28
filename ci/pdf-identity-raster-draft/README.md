# Two PDFs with identical pixels but distinct owned identity

From a full checkout, with Python and PyMuPDF 1.26.6 (MuPDF 1.26.11):

    set -o pipefail
    git show e030f5c92c2f62caf2584926fa61b72f63510a0c:ci/pdf-sdk273/Harbor-text.pdf.b64 | python3 -B ci/pdf-identity-raster-draft/test_identity.py

Only reads the existing public synthetic fixture and renders in memory. No
real recordings, files from readers, network requests, native app or PDFKit
in the test. Both swapped selections are false positives with pixels alone.
See the [native acceptance case](../../docs/testing/PDF_MIXED_273_CASE.md)
for Files import, shelf identity, settings and recording requirements.

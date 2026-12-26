# Share / system Open URL candidate — draft only

Only after the exact local Files combined baseline is actually accepted, check the
four pinned route preimages with:

    python3 -I -B ci/share-route-draft/check_route.py --root .

The checker temporarily applies the exact patch to copies, verifies changed paths,
postimages and aligned Info.plist/activation declarations; does not modify the
working checkout. Do not apply to the old copy-only baseline or current product.
After acceptance of the previous native gates, create a separate disposable candidate
by `git apply --check --whitespace=error ci/share-route-draft/route.patch` and
`git apply --whitespace=error ci/share-route-draft/route.patch`. Run the pinned
macOS 27.3 host test before native compilation, then compile App, Share extension and
XCTest. Host test is currently unrun (Linux workspace).

The single typed format mapping includes EPUB/TXT/PDF/DOCX and existing 128/8/128/8 MiB
limits. Exact supported provider identifier or text-encoding alias selects its own
representation; generic and ambiguous formats fail rather than choosing a first
matching entry. Where a known extension exists it must agree with the typed Share
provider; extensionless file input requires exact declared type (Share) or known
resource content type (OS URL). Unknown extension or missing type fails closed.
The actual share extension still requires precisely one attachment. System open
continues through the existing onOpenURL/receive/stage route; no new bypass or
test-only entry point. App-local Files picker keeps asCopy:true, but no longer adds
generic data when the EPUB UTI is unavailable.

Native acceptance (not satisfied by the static/host matrix): use actual Files share
sheet for each format, select extension, assert extension UI receipt, launch/foreground
DuoReader, archive bytes SHA, one catalog item, and reading control. Test Share
cancel before extension invocation, unsupported type, multi-attachment rejection,
typed extensionless, deliberately mismatched extension/type and duplicate. Separately
use real system Open In / document association rather than direct receive injection;
check correct active or cold launch, actual imported exact bytes and no ingestion of
rejected requests. Provider errors must not report successful acceptance. Return
only authorized encrypted native evidence. Native Share is not a proven feature
until these actual paths pass. No citations/Atlas or archival recovery changes.

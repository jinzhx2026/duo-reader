# Dormant Word private preview request lease: Linux file/ownership fixture only

Uses actual synthetic original DOCX A 8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2
and exact earlier long original B 19298706a99364aadbf2e10d048d9b1e1f50d433162f6dd41b38b04c7b06d486.
The preparer pins stock CollectionStore, PersonalShelf, ImportedBook and existing
fixture builder, with no modifications. The contract is an isolated Linux
cooperating fixture, not a production service or Quick Look adapter. It uses
private directory descriptors, exclusive no-follow regular-file creation, bounded
actual source reads and trusted SHA256 over those same bytes. Only a distinct
private 0400 .docx copy is returned (never the original URL); a copied/changed
identity is denied at cleanup. Source and copy checked against exact digest.
It does not attest hostile same-UID concurrency, process crash cleanup, power
loss, secure deletion or atomic compare-and-swap. Temp root belongs only to
the dedicated fixture; it may be removed by the isolated harness at exit.

A/B requests use the stock owned.<SHA> convention, with independent current
requested modes and tickets. A stale ticket cannot provide a preview URL or
change the new current request; cleanup may unlink only its own still-identical
copy. A cancelled unconfirmed request restores adaptive rather than marking a
preview successful. No confirmed-layout state, app persisted mode or native
success callback exists in this fixture. Shelf-anchor keys and original bytes
are not touched. A future App contract must first bind actual catalogue and
revision, and store confirmed display selection separately from adaptive
paragraph/source position. Unconfirmed or unsupported preview must not
overwrite a previously saved valid selection. Future native delegate must
use QLPreviewController.canPreview for that admitted file item and disable
editing; this fixture never calls or simulates the result.

CI recipe: prepare.py SOURCE_REPO PRIVATE_INPUTS; copy the two verified DOCX
files to an exclusive /tmp/duo-word-preview.* root/originals mode 0700 with
files 0600; separate root/previews 0700. Compile these two Swift units in
pinned Swift6.4.3 Linux and invoke fixture ROOT in network-disabled read-only
container with isolated /tmp. The fixture hashes actual bytes through the
fixed /usr/bin/sha256sum tool in the pinned image; outer check repeats file
SHA and identity before/after, then verifies empty preview directory and
originals unchanged. 30 expected checks; not yet run.
Native requires separate real Apple original-format preview with actual
27.3 or admitted 27.2 capability, offline and visual verification of charts,
table, heading/footnote and user-mode selection; no assertion of Word-exact
layout, page/paragraph translation, old .doc support or network behavior.

Official references:
- https://developer.apple.com/documentation/QuickLook/QLPreviewController
- https://developer.apple.com/documentation/quicklook/qlpreviewcontroller/canpreview(_:)
- https://developer.apple.com/documentation/quicklook/qlpreviewitem/previewitemurl
- https://developer.apple.com/documentation/quicklook/qlpreviewcontrollerdelegate/previewcontroller(_:editingmodefor:)

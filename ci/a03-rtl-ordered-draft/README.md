# Dormant A03 physical-to-logical offset ordered overlays

The actual failed-phone-fixture minimum correction remains separate:
ci/a03-rtl-logical-offset-draft/a03-rtl-logical-offset.patch
SHA256 54541e0fc8543b8a031f0845a4670dfa4888b3d7607b4e8940703d688c92c5f2.
No old fixture, original XCTest, capture, ledger, workflow or receipt
modified. Native phone validation must use that three-path candidate
only, not the imported or broad ordered overlays in this directory.

Exact ordered preparation independently verified:
- Actual final30 activation f3452710e0748055f2738935a79a9ad3752800af,
  original check/prepare.
- Frozen final34 reconstructed from exact ba9cccd1dba766c38709e33d1b4df55d9e12206a,
  actual third check/prepare and four existing F04 source checks.
- Future35 = exact final34, then existing A07 ordered patch
  06765d19eeea39b638b7a0aadf250cd96d0cb93c17e3984ba9d8a2449ccef647,
  then existing D04 ordered patch
  243f067818c5cfab7e6127d7a679e92b81f4ec8cf5d7edad2391ae42e706085c.
  A07 adds the 35th file; D04 changes CollectionStore only.

Use exactly one phone variant for its context:
- final30: original bare phone patch byte-identical, no duplicate file.
- final34: phone-after-final34.patch (preserves E02 callback).
- future35: phone-after-future35.patch (preserves E02 and A07;
  D04 stays byte-identical).
Each changes only ReaderLayout, ReaderScreen and ContinuousReader,
already within the prior scope; no new product paths. Existing frozen
gates/pins must remain immutable; a future integrated compile gate
needs the exact ordered postimages from ordered_pins.json.

Separate untested-native imported toolbar correction:
VolumeText uses identical physical region contract and logical direction
in both collapsed and expanded controls; the two physical offset calls
have the same RTL reversal defect. After the phone patch only, optionally
layer imported-after-final30.patch for actual final30, or
imported-after-final34.patch for final34 OR future35, where the A06
PersonalShelf bytes are identical before this overlay. Only the two
offset calls are changed; all archive, import, appearance, reading,
notes, and actual UI routes remain. No native imported RTL proof.
No overlap with D04 (CollectionStore only). No broad behavior changes.

Full ordered_pins.json records exact pre/post hashes for all variants.
Actual independent source verification passed for all three contexts,
including original exact gates, all previous expected paths/hash maps,
each phone and imported ordered application, every other source byte
unchanged and full reversible restoration. No actual Swift/native.
Run from any complete repo:
    python3 -I -B ci/a03-rtl-ordered-draft/test_ordered.py /complete/repo --bare-patch /complete/repo/ci/a03-rtl-logical-offset-draft/a03-rtl-logical-offset.patch

Prior native actual A03 LTR fixture pass/RTL failure and all other prior
receipts are unchanged. These overlays do not authorize a new workflow.

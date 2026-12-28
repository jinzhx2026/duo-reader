# Dormant Markdown Files and reader review

This is two independent source proposals, not an App change, native test,
release, or activation. Do not apply to a live checkout or combine directly.

1. `FILES_CARRIER_FEFF.review.diff` starts from formal
   `1cede001a6f0767e31b81f4980e47b206ff31c60`. It binds only the real shelf
   picker completion, one-shot token, one no-follow descriptor snapshot and
   validated same bytes; leaves the old four-format background scanner and
   Share/OS Open unchanged. FEFF admission source
   `3423cf4bf8c2f6cbb3ead2355d62fec08d024ee02c7e870f7f20cf86831f5bc6`
   is byte-identical to the narrow Apple test. Conflicts keep the original
   record, format and source; no open, overwrite or new archive. Real Markdown
   publication stays closed: its temporary revision is not D10's catalogue
   generation. Preserve the exact D04/D07/D10 closure, verify genuine TXT
   first, then wire the owned no-clobber archive, one checked manifest
   commit and stage release. No durable stage journal is claimed.
2. `MARKDOWN_READER_MODE.review.diff` is against the detached, generated
   standalone `MarkdownVolume.swift` from exact
   `6e3ff871433cc47056933fefa23cf32dbf378a72`, starting SHA-256
   `48d681cae3e88c6ab533fb0d91ca7d27b312412b575143e89e9a3d217854e917`.
   It does not depend on the first patch or enable import. Default is
   original text, a successful explicit switch saves only this book's
   preference; load/failure does not write. No change to archive bytes,
   parser, network behavior or no-follow helper.

## Reproduce mechanically

Use a complete authorized checkout of the public verification branch with the
required commits and tracked candidate files present:
```sh
python3 -B -O verify.py /path/to/public-checkout
```
An optional second complete checkout can supply the reader mapping inputs:
`python3 -B -O verify.py /path/to/provenance-checkout /path/to/reader-checkout`.
The verifier checks exact public source pins, both patch applications and
exact reversals in temporary directories, plus source invariants. Nothing is
written to the supplied checkouts. This does not compile Swift or run an App.

## Existing Apple evidence and remaining native tests

- [52284391568](https://github.com/jinzhx2026/duo-reader/actions/runs/52284391568):
  21 standalone synthetic snapshot checks and a known SHA-256 vector passed.
- [52291361610](https://github.com/jinzhx2026/duo-reader/actions/runs/52291361610):
  4 exact standalone FEFF/parser boundaries passed; original byte equality
  and separate nonempty semantics. Neither run tested a real App or Files.

After D10 source composition and an exact App build, use approved ordinary
iPhone 17 on iOS 27.3 to verify real Files and original byte equality, cancel,
stale or replaced stage, same-format duplicate and TXT↔MD conflict without
relabel or auto-open; separately verify two-book default/opt-in isolation,
rapid book switching, failed adaptive render and original-byte retention.
Keep TXT/DOCX/EPUB/PDF, Share and OS Open regression scope intact. Original
recording and independent review are separate and not provided here.

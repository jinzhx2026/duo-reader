# E02 literal interaction / candidate composition reconciliation (inert)

Read-only stock source relationship and test inventory check, not a candidate
product patch or native runner. Exact public ref
0ce7a152aefb7c9ebbeb4419d5a830e1bfd5d7be, exact generation base
568b90b2d6da719e215a4ddd68103bb761a08443. Run:
```
python3 -B test_reconcile.py /path/to/complete/public/repo -v
```
Actual 3/3 offline tests pass (source bytes, exact patch/reverse, route contracts
and hypothetical source inventories). No Swift or App/test compilation.

## Do not conflate these gates

- Owner literal helper stock verifier uses four exact Git blobs, all byte-identical
  between these refs. It passes untouched stock; after applying the exact
  printed-page patch (2397cc56… -> de6471f4…) it correctly rejects SpreadReader,
  then passes on reversal. Run it only on stock control before patch; keep the
  existing exact variant source/paired PBX gate separately. Do not weaken
  stock verifier or claim stock source pass verified the variant/native behavior.
- Literal helper's `returnFromAtlas` requires identifier `atlas-topic-quote`.
  That exists in StarAtlas.topicEvidence (quote(for: topic.name)), not the
  separate 我的笔记 list (hit.original, Text without that identifier). It cannot
  replace the fixed-note case's unique exact-byte static text lookup in the
  notes panel. The topic helper is still unused by the existing blue test.
  If a new caller uses it, preserve exact distinct page-2 witness, atlas topic
  name, one exact source edition/page title, exact source button label and
  unique source, actual visible/enabled/hittable finite viewport geometry,
  actual tap, Atlas dismissal and independent page-1/source restoration.
  Duplicate page IDs across source cards need scope binding. The helper
  deliberately doesn't prove these caller-owned actions or outcome. Do not
  use its label comparison alone as optical evidence or note save proof.
  Note actual source quote is line3 offset190/51 bytes, blue positive distinct
  topic line0 offset14/72 bytes; both independent source and optical gates,
  never substitute stored note color or reuse line3 as unannotated topic.
- App+BookShare unsigned compile-only path: 73/2 App/Share, stock 16 XCTest
  members in generated graph; existing postbuild gate expressly rejects
  actual XCTest filelists. No production UI case in this path, no signature,
  simulator, or optical result. Adding a test-only file requires distinct
  target membership proof, actual test binary and architecture/filelist
  audit, and independently selected fresh actual case with receipt. Do not
  move the helper into the App target. Both native cases separately require
  fresh install/recording; not one sequential dirty install.

Hypothetical sorted LF relative source-path inventories, only if files are
copied with these exact basenames into DuoReaderUITests/; not actual compiler
input or an activation instruction:
- fixed alone 17: e36ca5e78871212d2183069945886c5e1d0f559f01affd3e9cad9590677f8bf0
- blue alone 17: 665a026f0ef22472e2bf0087ae344bf462c407ade2b91b88c9db45029bee71a9
- fixed + literal helper 18: 470d41a9a1e328473d8da3ec309d7ab2cdb7ed0440c89383df4677b6a0fa8403
- blue + literal helper 18: c15744b3878069538ce9e137f0f6bcec14db1b00e885ad40f14febedf1d680fa
- both tests, no helper 18: e460e10fb7d6141ad1dae247a4c6dfc8cd62126a5aa22d36ef396d6d669c9cdf
- both + helper 19: 62b1a2474c412ef2b8624a9f547e7ac2459d348c14d822491734a01c85cfbad3

The exact existing prebuild expected() correctly rejects all six expansions;
future test-build admission needs own exact graph/input/source/target proof,
not relaxation. Existing code, fixture bytes, test source and historical
Foundation/generation/Apple results remain intact. No signed build, activation,
product changes, native job, actual user data or evidence.

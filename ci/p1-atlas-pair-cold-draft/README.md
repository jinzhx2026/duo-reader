# P1 Lighthouse cross-book source / note / cold reopen (held native review)

Formal stock 1cede001a6f0767e31b81f4980e47b206ff31c60 remains unchanged. The genuine bundled two-book case does not require Files import or injected topics: stock `AtlasTests.testTwoBooksShareTheLighthouse` already visits real first pages of 《夜行手记》 and 《雾港来信》 and opens the library's actual cross-book atlas, but it uses -nosplash, only one source jump and a preexisting ambiguous source-1 selector; it does not demonstrate two paired routes, exact quote range or cold persistence.

The source identity is same topic 灯塔, same one-based page 1, **different** editions and titles, not two books with the same title. Stock StarAtlas.swift 80bc6bc0434229547419dde5eba4ec48cd277a3d lines458–529 assigns duplicate source-1/write-1 identifiers and identical source jump label for both same-page cards. No index/firstMatch fallback is allowed for a paired action. A genuine identical-title imported Files pair remains separate HOLD: two same-name source copies with different original bytes/IDs must actually enter the Files picker, catalogue and verified same-topic graph with independent archive/source ownership; neither seeded data nor these bundled books proves that case. Actual VoiceOver spoken disambiguation is also separate from visual/AX label checks.

Prerequisite only for a future isolated candidate compilation: exact held combined pair+star afterimage StarAtlas 80c3d8cfdb6c1ef0fad09cbe97969169c22a25a8, derived by the reviewed 62af2711fd8ebc956c678d19797600d9783dd969 pair+star composer (36/36 source/model, not compiled, not formal App). It introduces exact edition/page/role-derived paired action identifiers and keeps existing star-only quote/subject vs new topic quote semantics. It must be independently admitted in a disposable build, not applied to formal product by this test. F05 global-focus re-rank is a distinct StarAtlas afterimage 27152b848747ea6bfe57a70e668dd7a977b46949 plus KnowledgeMap; DO NOT stack with the pair+star candidate absent a separately frozen exact composition. No product sources are included in this recipe.

`P1_ATLAS_PAIR_COLD.review.json` is test-only. Two exact unique replacements: stock DuoReaderUITests/AtlasTests.swift 0cefb297e67c9137b779c06cbf777bf953cea415 → cc41d2fcf4718599c440e8f5cffda9d5f1146bb1, forward/inverse replay actually verified in V8; no Swift/Xcode/native execution. One new default-off selector `DuoReaderUITests/AtlasTests/testLighthousePairSourceNotesColdReopen()`, gated P1_ATLAS_PAIR_COLD and actual HAS_XCUI_HINGE on owned Duo simulator. Requires test-target rebuild with exact isolated candidate and one-case enumeration. Existing stock tests unchanged. Pure source reconstruction only, from exact pinned public recipe and stock source, into a fresh review output outside repository:

```python
import hashlib, json, pathlib, subprocess, sys
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
repo=pathlib.Path(sys.argv[1]).resolve(strict=True)
raw=pathlib.Path(sys.argv[2]).read_bytes()
out=pathlib.Path(sys.argv[3]).resolve()
assert blob(raw)=="692f18f9d49d07a9ea387a23987ed4ab79254b69"
spec=json.loads(raw)
assert spec["base"]=="1cede001a6f0767e31b81f4980e47b206ff31c60"
r=spec["test"]
assert r["path"]=="DuoReaderUITests/AtlasTests.swift" and len(r["replacements"])==2
assert spec["candidateApp"]["notApplied"] is True
assert not out.exists() and not out.is_relative_to(repo)
original=subprocess.check_output(["git","--no-replace-objects","-C",str(repo),"show",spec["base"]+":"+r["path"]],timeout=20)
assert blob(original)==r["baseBlob"]
work=original; inverse=[]
for before,after in r["replacements"]:
    a,b=before.encode(),after.encode()
    assert work.count(a)==1
    i=work.index(a);work=work[:i]+b+work[i+len(a):]
    inverse.append((i,a,b))
assert blob(work)==r["output"]
restore=work
for i,a,b in reversed(inverse):
    assert restore[i:i+len(b)]==b
    restore=restore[:i]+a+restore[i+len(b):]
assert restore==original
out.mkdir(mode=0o700)
(out/"AtlasTests.swift").write_bytes(work)
print("P1_ATLAS_PAIR_SOURCE_ONLY_OK anchors=2")
```

Actual stock corpus LibraryTexts.swift a23da62f5e8fdc6b1e89899b8347fa7d6cf6dcd4, exact book identities from DuoReaderApp.swift 016e75ab3f5888f3d121016eb8859f39d3468cd2:
- Mist reader.sample.mist 《雾港来信》 page index0, current lighthouse quote “雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。” unique exact page UTF8 range 14..<86 (including heading/blank separators in coordinate basis), UTF16 6..<30. Existing same-page separate note quote “信封上是她自己的字。” raw page UTF8 160..<190, UTF16 56..<66; note subject 信封 must persist, not switch to 灯塔. Token 9cc741b457340fa09d1f15baf93ca9c95a8cc62d65354dd85c593191f81d27c7.
- Night reader.sample.night 《夜行手记》 page index0, current quote “灯塔背后的山坡挡住了镇上的灯。” unique exact page UTF8 14..<59, UTF16 6..<21. Token d3d126c5f2da60987119f0aec2f753e08238200a1f5aa17edb7e64c6772abd90.

Normal actual case, no launch arguments at all and no data seeded: fresh native closed Duo angle asserted and actual splash→ordinary category→volume-2 夜行手记 first page→shelf→volume-0 雾港来信 first page. Real reader page-note editor chooses old distinct 信封 full sentence using its genuine original-line menu and saves star-only (no initial note text). Real library-atlas → topic-index → exact tree-entry-灯塔 → pair-sources; both genuine title/page/quote cards and stable unique action IDs, not injected graph/fake renderer. Both current-theme original jumps are individually clicked and page1 complete first paragraph, owner title, native outer viewport, no other page are checked. Pair scroll only within actual comparison view to reach visible exact role/edition action, not to repair a Reader destination. Actual star-only Mist action must say 编辑笔记 with prior 信封 quote and starred state (P1-MIST-edit); Night action must initially say 写笔记 and receive actual current 灯塔 quote (P1-NIGHT-new). The normal editor save and real cancellation check are user actions; no existing storage modified by fixture code. After shelf return, true XCUIApplication terminate and notRunning then empty-argument relaunch and fresh splash; reopen actual pair, check each separate note/quote/star in editor, cancel without changes, then click each exact paired source and verify first-page original without corrective turn/scroll. If real topic or second card is unavailable, duplicate identity exists, original owner/page/paragraph differs, or exact action cannot be seen/hit, HOLD rather than force an alternate source. The new test is intentionally not an imported-file or same-title-book test.

**Native acceptance HOLD:** stock LibraryView.swift 73ee907b5a7f391022f3b0da3a3c312057e6f882 lines538–553 uses actual PageAddress and ReadingRecord.load/save; source mapping and stale concurrent writer protection remain distinct. Test uses only serialized ordinary UI. Before and after cold relaunch, independently match prior/next distinct OS process PID/birth, same installation/binary/data-container identity, exact synthetic records reader.sample.mist and reader.sample.night, raw source/record keys page0 and respective stored note/text/subject/quote/star. No authorization or actual record reads are part of this review. The explicit independent PID/install/record pending marker is not evidence. No guessed PID or app reset or same-UID inference.

Target original clips for actual P1_PAIR_JUMPS, P1_PAIR_NOTES, P1_PAIR_COLD action windows, all in same admitted owned device/session with genuine recorder start/ready/stop/reap and exact run/case bind. Existing test logs mark the action phases; no supported dedicated multi-clip host handshake is yet added here. Prefer one uncut original fixed outer LCD from before normal test actions through end if feasible, or independently bound original segments with proven actual coverage; never splice into a claimed continuous clip. Need actual uncut optical playback showing full current topic original in correct book and actual citation-range ink separate from existing unrelated old note emphasis, correct edits save/retention and first visible original after cold without supplementary reader gesture; full decoder monotonic PTS and action cadence, not screenshots or AX labels alone. Verify real VoiceOver spoken content separately with actual audio capture permitted by provider/user; label comparison alone is not speech proof. Exact same-title Files and true imported sourceRange not satisfied. No native, storage, App, CI, cloud or private receiver action here.

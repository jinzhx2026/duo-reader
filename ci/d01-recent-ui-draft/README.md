# D01 actual visible fallback and live recent no-fill (dormant UI source)

Exact new D01 source freeze 50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33 / tree 9a074e6d3187614e04182fbf417898f619e39bc9.
Exact cue-cleared same36 D01 map0739c4d9… with 35 non-LibraryView
postimages preserved and one additional diagnostic XCTest only.
No compiler/native run, no source/main mutation or activation here.

Case DuoReaderUITests/D01RecentFallbackUITests/testPhoneFallbackFourAndActualTwoRecentNoFill.
Normal ordinary-phone launch with historical existing -fiveRackTest and
-emptyRecents fixture: one synthetic unread upper-floor book, independent
empty random history key. NO D01_RUN injected pre-populated history, no
direct UserDefaults mutation, no fake read or coordinates. Real actual UI:
1. All four fallback actual cards (both ground and actual upper floor) must
   be whole/hittable, nonoverlapping, at least44pt, existing compact 64pt
   floor entry and fallback 48–104pt width range, exact sample IDs/order.
2. Actual mist open from upper floor, real native ink+page1 and footer
   return; actual floor confirm ground, exactly one actual recent and no
   filler. Actual geography category selects second sample.
3. Actual river open/return verifies exactly two recents in newest-first
   order, no filler. Actual mist reopen/return promotes it without
   duplicate; no third/fourth card.
4. Actual personal shelf "最近打开" filter and row swipe "移出最近"
   removes mist, confirming one river remains; second actual swipe removes
   river, empty UI, returns to four fallback cards with same full actual
   geometry. User history not altered outside dedicated random test fixture.

Exact bounded actual XCTest card/frame markers and read/return/floor/unpin
sequence, independent replay checks actual card geometry, nonoverlap,
counts/order and explicit operations. Future native runner must bind real
XCTest case/identity, same fresh standard simulator app data container,
the exact actual random history preference key and bytes at each stage,
strict private original recording/sample gates. Screenshot attachments
adjunct only; optical review separately pending. Previous #367/#368 only
first card actual hit/inside, not all four; old #370 injected history
model isn't five genuine opens. This case proves only two distinct sample
opens + repeated mist, not five distinct books, owned read, cold reload,
permanent delete, physical/Duo/fold. No inference those separate tasks passed.

Offline tests: synthetic exact marker replay and malformed/short/wrong
order/missing event/false geometry negatives; actual exact 36+one-test
source prep and old36 untouched map, source drift rejected. Run:
    python3 -B ci/d01-recent-ui-draft/test_native.py . -v

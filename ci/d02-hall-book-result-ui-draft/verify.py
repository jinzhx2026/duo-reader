#!/usr/bin/env python3
"""Pinned D02 alternate test review; reads only public sources, never builds."""
import hashlib
import json
import sys
from pathlib import Path

BASE = "b0d388160952fb7709cb4bf60300d8ce75cc0b27"
PINS = {
    "DuoReader/LibraryView.swift": "73ee907b5a7f391022f3b0da3a3c312057e6f882",
    "DuoReader/CollectionStore.swift": "523db497f38d35e92b6376ee8553f51204928efb",
    "DuoReader/LibraryCatalog.swift": "3b810af6b28a4721ce1141bb4d038b622b616139",
    "DuoReader/Shelf3DView.swift": "178288b6be49855a201ef850d9a13a14a69c6cf2",
    "DuoReader/HingeBookWindow.swift": "45605446b3dd06aa2ad15d16b6ed0c57e4afc253",
    "DuoReaderUITests/DrawerTests.swift": "739066e8a3a7b407e0413a6109191bc7447b6737",
    "ci/e01-final-available-dependency-draft/manifest.json": "105db0468f8abc57fbdf2b27a6072df788eeec96",
    "ci/a05-system-restore-draft/restore.patch": "4332a11cd054ee4dc701e4d1fe27e4d8101c4676",
}
TEST = "4c7ba92e230bacb7cad06b96502983b2934c4713"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def read(path, expected):
    data = path.read_bytes()
    need(blob(data) == expected, "exact blob " + str(path))
    return data.decode("utf-8", "strict")


def main(root):
    data = {p: read(root / p, sha) for p, sha in PINS.items()}
    test = read(Path(__file__).resolve().parent / "D02HallBookResultUITests.swift", TEST)
    library = data["DuoReader/LibraryView.swift"]
    store = data["DuoReader/CollectionStore.swift"]
    drawer = data["DuoReaderUITests/DrawerTests.swift"]
    fixture = store.split('if ProcessInfo.processInfo.arguments.contains("-ninthFloorTest") {', 1)[1]
    fixture, later = fixture.split('checkCycle("literature", base: 6)', 1)
    manifest = json.loads(data["ci/e01-final-available-dependency-draft/manifest.json"])
    need(manifest["plans"]["DuoReader/LibraryView.swift"]["ops"][-1]["sha"] ==
         "cdac97356477b430d87218e47353ae580a37855a", "selected LibraryView final stage")
    need(manifest["plans"]["DuoReader/CollectionStore.swift"]["ops"][-1]["sha"] ==
         "4694569c8a5d4ed58a585cdeb0f836361a33449e", "selected Store final stage")

    checks = [
        (library, 'Button { locate(book) } label:'),
        (library, '.accessibilityIdentifier("level-book-" + code)'),
        (library, '.accessibilityLabel("定位 " + book.title + "，" + book.author + "，" + code)'),
        (library, 'let direction = LibrarySection.allCases[index % 4]'),
        (library, '.accessibilityIdentifier("level-rack-" + String(index))'),
        (library, '.accessibilityLabel(direction.code + " 架，" + rack.title + "，藏书 " + String(count) + " 册")'),
        (library, 'collection.locate(item)\n        visit(place.book.address.section)\n        plaqueCue = collection.cue'),
        (library, 'Label(plaqueCue, systemImage: "sparkles")'),
        (library, 'try await Task.sleep(for: .seconds(2.3))'),
        (library, 'Button { go(level.id, nil) } label:'),
        (library, 'Button("下楼", systemImage: "arrow.down") { go(store.floor - 1, nil) }'),
        (library, 'plaqueCue = "第 " + String(collection.floor + 1) + " 层 · " + title'),
        (library, 'Button("上楼", systemImage: "arrow.up") { go(store.floor + 1, nil) }'),
        (library, '.accessibilityIdentifier("floor-" + String(level.id))'),
        (library, r'.accessibilityIdentifier("zone-\(zone.rawValue)")'),
        (library, r'.accessibilityIdentifier("volume-\(index)")'),
        (library, '.accessibilityIdentifier("hall-levels")'),
        (library, '.accessibilityIdentifier("levels-close")'),
        (library, '.accessibilityIdentifier("levels-filter")'),
        (store, 'beaconKey = book.storageKey\n        focus = place.book.address.section'),
        (store, 'cue = place.code + " · " + racks[place.rack].title + " · " + book.title'),
        (store, 'var storageKey: String { "owned." + id }'),
        (store, 'let suffix = start == 0 ? "" : " · " + String(start / 6 + 1)'),
        (fixture, 'for n in 1...169'),
        (fixture, 'id: String(format: "%064x", n)'),
        (fixture, r'title: n == 169 ? "九层定位校验册" : "技术样本\(n)"'),
        (fixture, 'precondition(directory.lookup("9-A01")?.book.storageKey == index.volumes[168].storageKey)'),
        (fixture, 'precondition(racks.count == 33 && directory.byBook.count == 169)'),
        (fixture, 'return'),
        (drawer, 'try tap(rack)'),
        (data["DuoReader/Shelf3DView.swift"], 'ArchiveAudit.record("located-" + String(store.floor + 1) + "-" + books[index].address.number)'),
        (test, 'try tap(result)\n        cue(code + " · " + upperRack + " · " + title)'),
        (test, 'try tap(app.buttons["下楼"])'),
        (test, 'try tap(app.buttons["floor-8"])'),
        (test, 'try reopenAndClose(9)'),
        (test, 'ready && item.isEnabled'),
        (test, 'XCTAssertLessThan(min(cover.width, cover.height), 550)'),
        (test, 'XCTAssertEqual(min(app.frame.width, app.frame.height) > 550, angle != 0)'),
        (drawer, 'min(self.app.frame.width, self.app.frame.height) > 550'),
        (test, 'XCTFail("Native XCUIHinge required; no layout-lab substitute")'),
    ]
    for actual, anchor in checks:
        need(anchor in actual, "source control " + anchor)
    need(fixture.rstrip().endswith("}"), "fixture early return branch")
    need(all(x not in fixture for x in ("index.archive(", "index.recover(", "removeItem(")),
         "ninth-floor fixture path must not use destructive actions")
    need(all(x not in test for x in ('"-fiveRackTest"', '"-shelfCycleTest"', '"-folioLab"',
                                     '"batch-trash"', '"collection-trash"', '"restore-all"',
                                     "coordinate(withNormalizedOffset:", "try tap(rack)",
                                     "XCUIScreen", "screenshot()")),
         "no substitute tap, archive path or optical evidence claim")
    key = "owned." + format(169, "064x")
    need(key == "owned.00000000000000000000000000000000000000000000000000000000000000a9",
         "fixture identity only")
    print("D02: 8 public pins and unchanged stock test, alternate XCTest pin, 40 source controls.")
    print("Source only: live storage key, cue AX exposure, native action, original video and hardware unverified.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify.py <frozen-public-inputs>")
    main(Path(sys.argv[1]))

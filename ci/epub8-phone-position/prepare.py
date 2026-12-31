"""Generate a disposable, stock-phone-only XCTest from the pinned #8 source."""
import argparse
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = 'e5264ec14e28dc2dce446226bc5dd0d8175a37844255fae3ebccb1266a3779b2'
OLD = '''        paragraph(0, mayScroll: false)
        for _ in 0..<24 {
            if firstReadable8() { break }
            scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.75))
                .press(forDuration: 0.1, thenDragTo: scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.44)))
        }
'''
CLIP = 'guard valid(clipped), clipped.height >= min(20, inkFrame.height) else { return false }'
FULL = '''let topGap = inkFrame.minY - view.minY
            guard valid(clipped), view.contains(inkFrame), topGap >= 0, topGap <= 16,
                  abs(inkFrame.height - referenceHeight) <= 2 else { return false }'''
CALIBRATE = '''        paragraph(0, mayScroll: false)
        let firstRow = reader.staticTexts.matching(identifier: "owned-ink-0")
        guard firstRow.count == 1 else {
            XCTFail("Missing or duplicate calibration row")
            return
        }
        let referenceFrame = firstRow.firstMatch.frame
        let referenceHeight = referenceFrame.height
        guard referenceHeight.isFinite, referenceHeight > 0, referenceFrame.width > 0,
              reader.frame.intersection(scroll.frame).contains(referenceFrame) else {
            XCTFail("Calibration row is clipped or has invalid geometry")
            return
        }
'''
SIZE = '        func firstReadable8() -> Bool {'
TAIL = '''        mark("epub8-first-readable-reopened")
        RunLoop.current.run(until: Date().addingTimeInterval(3))
'''
HELD = '''        let reopenedFrame = reader.staticTexts["owned-ink-7"].frame
''' + TAIL + '''        XCTAssertTrue(firstReadable8(), "First-readable #8 at end of no-scroll hold")
        XCTAssertEqual(reader.staticTexts["owned-ink-7"].frame, reopenedFrame,
                       "Reopened #8 moved during the no-scroll hold")
'''


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def prepare(raw):
    if digest(raw) != BASE:
        raise ValueError('expected the pinned first-readable #8 Swift source')
    source = raw.decode()
    seek = (HERE / 'Seek8.swift.inc').read_text(encoding='utf-8')
    for old, new in [(SIZE, CALIBRATE + SIZE), (CLIP, FULL), (OLD, seek), (TAIL, HELD)]:
        if source.count(old) != 1:
            raise ValueError('unexpected transform anchor')
        source = source.replace(old, new)
    if digest(source.encode()) != CANDIDATE:
        raise ValueError('candidate drift')
    return source.encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(HERE.parents[1]):
        parser.error('choose a fresh destination outside the product checkout')
    result = prepare(args.base.read_bytes())
    with args.out.open('xb') as stream:
        stream.write(result)
    print('Test source only:', digest(result))


CANDIDATE = '5692b28efb957c003b8345a48e8b890a4f64b8d11d4db36ad87e8507ca5ef22d'
if __name__ == '__main__':
    main()

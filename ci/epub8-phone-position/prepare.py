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
FULL = '''guard valid(clipped), view.contains(inkFrame),
                  referenceHeight.isFinite, referenceHeight > 0,
                  abs(inkFrame.height - referenceHeight) <= 2 else { return false }'''
CALIBRATE = '''        let referenceHeight = reader.staticTexts["owned-ink-0"].frame.height
'''
SIZE = '        func firstReadable8() -> Bool {'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def prepare(raw):
    if digest(raw) != BASE:
        raise ValueError('expected the pinned first-readable #8 Swift source')
    source = raw.decode()
    seek = (HERE / 'Seek8.swift.inc').read_text(encoding='utf-8')
    for old, new in [(SIZE, CALIBRATE + SIZE), (CLIP, FULL), (OLD, seek)]:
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


CANDIDATE = '5af15f11e4da49f9486c97635aba86e70de0404f9627209437dc5b91d87b77a2'
if __name__ == '__main__':
    main()

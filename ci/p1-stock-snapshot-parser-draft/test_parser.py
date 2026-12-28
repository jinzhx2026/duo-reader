"""Synthetic byte-level controls; no actual preferences, files, native state."""
import hashlib
import json
import plistlib


def run_checks(parse_snapshot, compare_stable, Rejected, MAX_PLIST):
    if not __debug__:
        raise RuntimeError("test assertions must be enabled")
    book = "reader.sample.mist"
    font = "desk.points"
    record = {"page": 1, "bookmarks": [], "visited": [0, 1]}

    def sha(raw):
        return hashlib.sha256(raw).hexdigest()

    def encode_record(obj=record):
        return json.dumps(obj, separators=(",", ":")).encode("utf-8")

    def prefs(fmt, obj=None):
        return plistlib.dumps({book: encode_record(), font: 22}
                              if obj is None else obj, fmt=fmt, sort_keys=False)

    count = 0

    def check(fn, expect=True):
        nonlocal count
        try:
            result = fn()
        except Rejected as exc:
            if expect:
                raise AssertionError("positive synthetic case denied") from exc
            # Exceptions expose no bytes or values; only fixed diagnostic strings.
            assert type(exc.args[0]) is str and len(exc.args[0]) < 100
        else:
            if not expect:
                raise AssertionError("negative synthetic case admitted")
            assert type(result) is dict
        count += 1

    for fmt in (plistlib.FMT_XML, plistlib.FMT_BINARY):
        raw = prefs(fmt)
        old = bytes(bytearray(raw))
        digest = sha(old)
        answer = {"book": book, "page": 1, "points": 22,
                  "plistBytes": len(raw), "plistSHA256": digest}
        assert parse_snapshot(raw) == answer
        assert compare_stable(raw, old, digest, digest) == {**answer, "sameSuppliedBytes": True}
        assert raw == old and sha(raw) == digest
        count += 3
        with_other = prefs(fmt, {book: encode_record(), font: 22, "unrelated": {"token": "synthetic only"}})
        assert set(parse_snapshot(with_other)) == set(answer)
        count += 1
        # Valid same facts but different entire bytes/digests must not pass stable comparison.
        check(lambda: compare_stable(raw, with_other, digest, sha(with_other)), False)
        for page in (0, 2, True, 1.0, "1", None):
            check(lambda: parse_snapshot(prefs(fmt, {book: encode_record({**record, "page": page}), font: 22})), False)
        for font_value in (20, 24, True, 22.0, "22", None):
            if font_value is None and fmt is plistlib.FMT_XML:
                check(lambda: parse_snapshot(prefs(fmt, {book: encode_record()})), False)
            else:
                check(lambda: parse_snapshot(prefs(fmt, {book: encode_record(), font: font_value})), False)
        missing_bookmarks = {"page": 1, "visited": [0, 1]}
        check(lambda: parse_snapshot(prefs(fmt, {book: encode_record(missing_bookmarks), font: 22})), False)
        for marks in (None, True, "[]", {}, [False], [1.0], [None]):
            check(lambda: parse_snapshot(prefs(fmt, {book: encode_record({**record, "bookmarks": marks}), font: 22})), False)
        check(lambda: parse_snapshot(prefs(fmt, {book: encode_record({**record, "bookmarks": [1]}), font: 22})))
        for fields in ({"continuous": True}, {"continuous": 0}, {"continuous": "false"},
                       {"paragraphCount": 12}, {"flowPosition": "c2VlZA=="}):
            check(lambda: parse_snapshot(prefs(fmt, {book: encode_record({**record, **fields}), font: 22})), False)
        check(lambda: parse_snapshot(prefs(fmt, {"owned.synthetic": encode_record(), font: 22})), False)
        check(lambda: parse_snapshot(prefs(fmt, {book: "not-data", font: 22})), False)
        check(lambda: parse_snapshot(prefs(fmt, {book: b"[]", font: 22})), False)
        for bad_json in (
            b'{"page":1,"bookmarks":[],"page":1}',
            b'{"page":1,"bookmarks":[],"p\\u0061ge":1}',
            b'{"page":1,"bookmarks":[],"nested":{"a":0,"a":0}}',
            b'{"page":1,"bookmarks":[],"nested":{"a":NaN}}',
            b'{"page":1,"bookmarks":[],"nested":{"a":1e9999}}',
            b'{"page":1,',
            '{"page":1}'.encode("utf-16"),
        ):
            check(lambda: parse_snapshot(prefs(fmt, {book: bad_json, font: 22})), False)
        # Exact valid XML/binary object table construction then replace equal-length
        # different original key with another existing key to create duplicates.
        duplicate = prefs(fmt, {book: encode_record(), font: 22, "desk.pointx": 22})
        old_key, new_key = ((b"<key>desk.pointx</key>", b"<key>desk.points</key>")
                            if fmt is plistlib.FMT_XML else (b"desk.pointx", b"desk.points"))
        assert duplicate.count(old_key) == 1 and len(old_key) == len(new_key)
        check(lambda: parse_snapshot(duplicate.replace(old_key, new_key, 1)), False)
        duplicate_nested = prefs(fmt, {book: encode_record(), font: 22, "other": {"dupa": 1, "dupb": 2}})
        na, nb = ((b"<key>dupb</key>", b"<key>dupa</key>")
                  if fmt is plistlib.FMT_XML else (b"dupb", b"dupa"))
        assert duplicate_nested.count(na) == 1 and len(na) == len(nb)
        check(lambda: parse_snapshot(duplicate_nested.replace(na, nb, 1)), False)
        # Duplicate the exact BOOK key itself, equal duplicate value cannot hide mismatch.
        duplicate_book = prefs(fmt, {book: encode_record(), "reader.sample.misx": encode_record(), font: 22})
        ba, bb = ((b"<key>reader.sample.misx</key>", b"<key>reader.sample.mist</key>")
                  if fmt is plistlib.FMT_XML else (b"reader.sample.misx", b"reader.sample.mist"))
        assert duplicate_book.count(ba) == 1 and len(ba) == len(bb)
        check(lambda: parse_snapshot(duplicate_book.replace(ba, bb, 1)), False)
        for bad_digest in ("0" * 64, digest.upper(), "short", None):
            check(lambda: compare_stable(raw, raw, bad_digest, digest), False)
            check(lambda: compare_stable(raw, raw, digest, bad_digest), False)
        check(lambda: parse_snapshot(bytearray(raw)), False)
        check(lambda: compare_stable(raw, memoryview(raw), digest, digest), False)
        check(lambda: parse_snapshot(raw[:-10]), False)
        assert raw == old and sha(raw) == digest
        count += 1

    for bad in (b"", b"x" * (MAX_PLIST + 1), b"not a plist", b"bplist01x",
                b'<plist version="1.0"><dict/><dict/></plist>',
                b'<plist version="1.0"><array/></plist>',
                b'<!DOCTYPE plist [<!ENTITY x "synthetic">]><plist version="1.0"><dict/></plist>'):
        check(lambda: parse_snapshot(bad), False)
    xml = prefs(plistlib.FMT_XML)
    for other_encoding in (b"ISO-8859-1", b"UTF-16"):
        bad_encoding = xml.replace(b'encoding="UTF-8"', b'encoding="' + other_encoding + b'"', 1)
        assert bad_encoding != xml
        check(lambda: parse_snapshot(bad_encoding), False)
    check(lambda: parse_snapshot(xml[xml.index(b"<plist"):]))
    extra = xml.replace(b"</dict>\n", b"<unknown/></dict>\n", 1)
    assert extra != xml
    check(lambda: parse_snapshot(extra), False)
    # Binary container self-reference can be emitted by the standard writer.
    cycle = []
    cycle.append(cycle)
    recursive = prefs(plistlib.FMT_BINARY, {book: encode_record(), font: 22, "other": cycle})
    check(lambda: parse_snapshot(recursive), False)
    return count


if __name__ == "__main__":
    from p1_snapshot import parse_snapshot, compare_stable, Rejected, MAX_PLIST
    print("P1 SYNTHETIC PARSER CONTROLS PASSED", run_checks(parse_snapshot, compare_stable, Rejected, MAX_PLIST))

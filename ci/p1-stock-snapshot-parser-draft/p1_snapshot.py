"""Dormant P1 parser for caller-owned synthetic plist bytes only.

No file/device/process access, state change, transfer or provenance assertion.
"""
import hashlib
import json
import math
import plistlib
import re
import xml.etree.ElementTree as ET

BOOK = "reader.sample.mist"
FONT = "desk.points"
MAX_PLIST = 1 << 20
MAX_RECORD = 1 << 20
MAX_DEPTH = 48
MAX_CONTAINERS = 16384
_HEX = re.compile(r"[0-9a-f]{64}\Z")


class Rejected(ValueError):
    """Fixed diagnostic, never contains supplied content."""


def _need(ok, reason):
    if not ok:
        raise Rejected(reason)


class _UniquePlist(dict):
    def __setitem__(self, key, value):
        _need(type(key) is str and key not in self, "duplicate or invalid plist key")
        super().__setitem__(key, value)


def _json_pairs(pairs):
    out = {}
    for key, value in pairs:
        _need(key not in out, "duplicate record key")
        out[key] = value
    return out


def _constant(_):
    raise Rejected("nonfinite record number")


def _float(text):
    value = float(text)
    _need(math.isfinite(value), "nonfinite record number")
    return value


def _bounded(raw):
    _need(type(raw) is bytes and 0 < len(raw) <= MAX_PLIST, "bounded immutable plist bytes required")


def _walk_plist(root):
    # Reject cyclic or excessive decoded container graphs (including binary shared refs).
    # Do not retain any unrelated preference values or inspect contents outside structural validation.
    seen, active = set(), set()

    def visit(value, depth):
        _need(depth <= MAX_DEPTH, "plist nesting limit")
        if not isinstance(value, (dict, list)):
            return
        ident = id(value)
        _need(ident not in active, "cyclic plist container")
        if ident in seen:
            return
        _need(len(seen) < MAX_CONTAINERS, "plist container limit")
        seen.add(ident)
        active.add(ident)
        for child in value.values() if isinstance(value, dict) else value:
            visit(child, depth + 1)
        active.remove(ident)

    visit(root, 0)


def _xml_dictionary(root):
    # plistlib ignores unrecognized XML elements. Validate the XML tree
    # shape before decoding rather than silently accepting skipped elements.
    def value(node, depth):
        _need(depth <= MAX_DEPTH and not node.attrib, "invalid XML plist node")
        children = list(node)
        for child in children:
            _need(child.tail is None or child.tail.isspace(), "invalid XML plist text")
        tag = node.tag
        if tag == "dict":
            _need(node.text is None or node.text.isspace(), "invalid XML plist text")
            _need(len(children) % 2 == 0, "invalid XML dictionary entries")
            for key, child in zip(children[::2], children[1::2]):
                _need(key.tag == "key" and not key.attrib and not len(key), "invalid XML dictionary key")
                value(child, depth + 1)
        elif tag == "array":
            _need(node.text is None or node.text.isspace(), "invalid XML plist text")
            for child in children:
                value(child, depth + 1)
        else:
            _need(tag in ("string", "integer", "real", "true", "false", "data", "date")
                  and not children, "unsupported XML plist value")
            if tag in ("true", "false"):
                _need(node.text is None or node.text.isspace(), "invalid XML boolean")
    _need(root.text is None or root.text.isspace(), "invalid XML root text")
    _need(root[0].tail is None or root[0].tail.isspace(), "invalid XML root text")
    value(root[0], 0)


def _plist(raw):
    _bounded(raw)
    try:
        if raw.startswith(b"bplist00"):
            fmt = plistlib.FMT_BINARY
        else:
            # Restrict to UTF-8 XML plists, with exactly one top-level dictionary.
            prefix = raw.lstrip()
            _need(prefix.startswith((b"<?xml", b"<plist"))
                  and b"<!ENTITY" not in raw, "unsupported plist encoding")
            if prefix.startswith(b"<?xml"):
                declaration, close, _ = prefix.partition(b"?>")
                encodings = re.findall(rb"""\bencoding\s*=\s*(["'])([^"']+)\1""", declaration)
                _need(bool(close) and len(encodings) <= 1
                      and all(item[1].lower() == b"utf-8" for item in encodings),
                      "unsupported XML declaration encoding")
            xml = ET.fromstring(raw.decode("utf-8", "strict"))
            _need(xml.tag == "plist" and xml.attrib == {"version": "1.0"}
                  and len(xml) == 1 and xml[0].tag == "dict", "invalid XML plist root")
            _xml_dictionary(xml)
            fmt = plistlib.FMT_XML
        obj = plistlib.loads(raw, fmt=fmt, dict_type=_UniquePlist)
        _need(type(obj) is _UniquePlist, "plist root is not a dictionary")
        _walk_plist(obj)
        return obj
    except Rejected:
        raise
    except Exception:
        raise Rejected("malformed plist") from None


def _record(raw):
    _need(type(raw) is bytes and 0 < len(raw) <= MAX_RECORD, "missing bounded stock book record")
    try:
        record = json.loads(raw.decode("utf-8", "strict"),
                            object_pairs_hook=_json_pairs,
                            parse_constant=_constant, parse_float=_float)
    except Rejected:
        raise
    except Exception:
        raise Rejected("malformed stock record") from None
    _need(type(record) is dict, "stock record is not an object")
    _need(type(record.get("page")) is int and record["page"] == 1, "wrong typed stock page")
    marks = record.get("bookmarks")
    _need(type(marks) is list and all(type(item) is int for item in marks), "invalid required bookmarks")
    mode = record.get("continuous")
    _need(mode is None or mode is False, "non-fixed stock record")
    _need(record.get("paragraphCount") is None and record.get("flowPosition") is None,
          "non-fixed or imported position")
    return record["page"]


def parse_snapshot(raw):
    """Return the exact two admitted typed facts, input size and digest only.

    BOOK is the exact standard dictionary key. ReadingRecord itself has no
    separate embedded storageKey; this cannot attest installation/book origin.
    """
    obj = _plist(raw)
    _need(type(obj.get(FONT)) is int and obj[FONT] == 22, "wrong typed global font")
    page = _record(obj.get(BOOK))
    return {"book": BOOK, "page": page, "points": obj[FONT],
            "plistBytes": len(raw), "plistSHA256": hashlib.sha256(raw).hexdigest()}


def compare_stable(first, second, first_sha256, second_sha256):
    """Compare caller-supplied full bytes and both lower-case SHA-256 digests.

    Equality is not evidence of a device, install, stopped process, timing,
    no intermediate write, independent receiver, UI, or recording.
    """
    _bounded(first)
    _bounded(second)
    _need(type(first_sha256) is str and _HEX.fullmatch(first_sha256) is not None
          and type(second_sha256) is str and _HEX.fullmatch(second_sha256) is not None,
          "two exact SHA-256 strings required")
    _need(hashlib.sha256(first).hexdigest() == first_sha256
          and hashlib.sha256(second).hexdigest() == second_sha256,
          "caller digest mismatch")
    _need(first == second and first_sha256 == second_sha256, "whole snapshots differ")
    return {**parse_snapshot(first), "sameSuppliedBytes": True}

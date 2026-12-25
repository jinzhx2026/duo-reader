"""Build synthetic DOCX acceptance fixtures from the pinned, existing sample.

No Office or parser invocation: generated files define a reproducible test matrix.
Only bytes from the repo's synthetic Harbor.docx and fixed mutations are used.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import zipfile

SOURCE_SHA = "8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"
DOCUMENT = "word/document.xml"
NOTES = "word/footnotes.xml"
LINKS = "_rels/.rels"
TYPES = "[Content_Types].xml"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def replace_once(raw, old, new):
    if raw.count(old) != 1:
        raise ValueError("fixture drift")
    return raw.replace(old, new)

def stored(entries):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED, allowZip64=False) as z:
        for name, data in sorted(entries.items()):
            item = zipfile.ZipInfo(name, (2020,1,1,0,0,0))
            item.compress_type = zipfile.ZIP_STORED
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            z.writestr(item, data)
    return out.getvalue()

def bad_header(raw, field):
    b = bytearray(raw)
    end = len(b) - 22
    if b[end:end+4] != b"PK\x05\x06":
        raise ValueError("unexpected ZIP end")
    central = struct.unpack_from("<I", b, end+16)[0]
    if b[:4] != b"PK\x03\x04" or b[central:central+4] != b"PK\x01\x02":
        raise ValueError("unexpected ZIP header")
    local = struct.unpack_from("<I", b, central+42)[0]
    if local != 0:
        raise ValueError("unexpected ZIP order")
    if field == "encrypted":
        # Flag only. This is not a genuine password-protected Office document.
        for offset in (6, central+8):
            value = struct.unpack_from("<H", b, offset)[0]
            struct.pack_into("<H", b, offset, value | 1)
    elif field == "crc":
        value = struct.unpack_from("<I", b, 14)[0]
        if struct.unpack_from("<I", b, central+16)[0] != value:
            raise ValueError("fixture CRC drift")
        for offset in (14, central+16):
            struct.pack_into("<I", b, offset, value ^ 1)
    else:
        raise ValueError("unknown mutation")
    return bytes(b)

def build(source):
    if sha(source) != SOURCE_SHA:
        raise ValueError("pinned synthetic source digest mismatch")
    with zipfile.ZipFile(io.BytesIO(source)) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or z.testzip() is not None:
            raise ValueError("source package invalid")
        entries = {name:z.read(name) for name in names}
    good = stored(entries)
    result = {
        "Harbor-original.docx": ("accept", "pinned original", source),
        "Harbor-stored.docx": ("accept", "same parts, ZIP stored", good),
    }
    def mutant(name, reason, changed):
        result[name] = ("reject", reason, stored(changed))
    mutant("Reject-missing-footnote.docx", "referenced footnote missing",
           {k:v for k,v in entries.items() if k != NOTES})
    relationships = replace_once(entries[LINKS], b'Target="word/document.xml"',
                                 b'Target="https://example.invalid/document.xml" TargetMode="External"')
    mutant("Reject-external-main.docx", "external main relationship; no network",
           dict(entries, **{LINKS:relationships}))
    typ = replace_once(entries[TYPES],
                       b"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml",
                       b"application/vnd.ms-word.document.macroEnabled.main+xml")
    mutant("Reject-wrong-main-type.docx", "not supported DOCX content type",
           dict(entries, **{TYPES:typ}))
    mutant("Reject-malformed-xml.docx", "malformed document XML",
           dict(entries, **{DOCUMENT:b"<w:document"}))
    mutant("Reject-case-duplicate.docx", "duplicate part names ignoring case",
           dict(entries, **{"WORD/DOCUMENT.XML":entries[DOCUMENT]}))
    mutant("Reject-parent-path.docx", "relative parent ZIP entry",
           dict(entries, **{"word/../unexpected.txt":b"synthetic"}))
    result["Reject-CRC.docx"] = ("reject", "wrong checksum in both ZIP headers", bad_header(good,"crc"))
    result["Reject-encrypted-flag.docx"] = ("reject", "unsupported encrypted ZIP flag only", bad_header(good,"encrypted"))
    return result

def write_fixtures(source, target):
    fixtures = build(Path(source).read_bytes())
    directory = Path(target)
    # Refuse even an existing empty directory; never overwrite.
    directory.mkdir(mode=0o700)
    manifest = {}
    for name, (expected, reason, data) in sorted(fixtures.items()):
        with (directory/name).open("xb") as f:
            f.write(data)
        manifest[name] = dict(expected=expected, reason=reason, bytes=len(data), sha256=sha(data))
    with (directory/"manifest.json").open("x", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")
    return manifest

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source")
    p.add_argument("new_directory")
    a = p.parse_args()
    m = write_fixtures(a.source, a.new_directory)
    print("DOCX SYNTHETIC FIXTURES", len(m), "NOT PARSER OR UI RESULTS")

if __name__ == "__main__":
    main()

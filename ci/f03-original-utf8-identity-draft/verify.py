#!/usr/bin/env python3
"""Source-locked dormant F03 original-navigation check. No Swift/native run."""
import difflib
import hashlib
import re
import sqlite3
import subprocess
import sys
import unicodedata
from pathlib import Path

BASE = "0b78d32e23ecefcbf0e9c94340d72cfd6d10b39d"
SOURCE = "DuoReader/CollectionPassages.swift"
UI = "DuoReader/PassageSearchView.swift"
INDEX = "DuoReader/PassageIndex.swift"
PRIOR = "ci/f02-f03-minimal-integration-draft/minimal-integration.patch"
PINS = {
    SOURCE: "766d0d15a708c68fa046060d8f059cabae3c05aae7839dbe0f306158c6c6b8b9",
    UI: "1534f4ad8ca04081b9b68220f35908898a5b9aa2a86a4876189e737a977e6e2c",
    INDEX: "5db1ed90890aca47a31d685c53af933d2388a45a4fd6483c955602ac3ca3c653",
    PRIOR: "cee0d895891a5b1d4920d89cd01fbc69595c36ffd08981bf0ae0a6aa62594f45",
}
OLD = """        guard try Stamp(source.file) == stamp, lines.indices.contains(i), lines[i] == match.text,
              let range = Range(hit.selection, in: lines[i]), lines[i][range] == match.phrase
"""
NEW = """        guard try Stamp(source.file) == stamp, lines.indices.contains(i),
              lines[i].utf8.elementsEqual(match.text.utf8),
              let range = Range(hit.selection, in: lines[i]),
              lines[i][range].utf8.elementsEqual(match.phrase.utf8)
"""

def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)

def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def selected_worker(source, patch):
    # Exact prior patch, first file only, independent of current worktree.
    before_other_file = patch.split("diff --git a/DuoReader/PassageIndex.swift")
    require(len(before_other_file) == 2, "prior patch has changed shape")
    p = before_other_file[0]
    require(p.startswith("diff --git a/DuoReader/CollectionPassages.swift "), "prior path")
    chunks = re.split(r"(?m)^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@[^\n]*\n", p)
    require(len(chunks) % 3 == 1 and len(chunks) > 1, "prior patch hunks")
    lines = source.splitlines(keepends=True)
    result = []
    pos = 0
    for n in range(1, len(chunks), 3):
        start = int(chunks[n]) - 1
        require(pos <= start < len(lines), "hunk source location")
        result += lines[pos:start]
        pos = start
        consumed = 0
        for line in chunks[n+2].splitlines(keepends=True):
            require(line[0] in " +-", "unexpected hunk record")
            if line[0] in " -":
                require(pos < len(lines) and lines[pos] == line[1:], "hunk source mismatch")
                pos += 1
                consumed += 1
            if line[0] in " +":
                result.append(line[1:])
        require(consumed == int(chunks[n+1] or 1), "hunk length mismatch")
    return "".join(result + lines[pos:])

def source_checks(source, ui, prior, index):
    for path, value in [(SOURCE, source), (UI, ui), (PRIOR, prior), (INDEX, index)]:
        require(digest(value) == PINS[path], "source drift: " + path)
    selected = selected_worker(source, prior)
    require(digest(selected) == "b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174", "selected preimage")
    for label, value, expected in [
        ("formal", source, "74476653a91de8b77fc2dd5fd5389cbdf1b6b6104de7fcccb5edb8fc597ead2c"),
        ("selected", selected, "2ddb1ae7c70d9cd6ce10282406ddc6efd129ad496b2e087d976db9ca89ee7850"),
    ]:
        require(value.count(OLD) == 1 and value.count(NEW) == 0, label + " old guard")
        output = value.replace(OLD, NEW)
        require(digest(output) == expected, label + " postimage")
        require(output.count(NEW) == 1 and output.replace(NEW, OLD) == value, label + " inverse")
    require('Text(highlighted(match)).accessibilityIdentifier("passage-original-' in ui, "cached match is context display")
    require("let range = Range(item.hit.selection, in: item.text)" in ui, "cached selection")
    print("SOURCE PINS / FORMAL + SELECTED EXACT APPLY-INVERSE: 6 gates passed")

def literal_range(text, phrase):
    # The fixture's matches start/end at ordinary grapheme boundaries.
    # This model counts UTF-16 code units, not Python code-point offsets.
    offset = text.index(phrase)
    return len(text[:offset].encode("utf-16-le")) // 2, len(phrase.encode("utf-16-le")) // 2

def guards(source, cached, phrase, span):
    # Python NFC comparison is a model for Swift canonically equivalent
    # String equality; it is not execution of Swift or NSRange conversion.
    raw = source.encode("utf-16-le")
    start, size = span
    if start < 0 or size <= 0 or (start + size) * 2 > len(raw):
        return False, False
    try:
        selected = raw[start * 2:(start + size) * 2].decode("utf-16-le")
    except UnicodeDecodeError:
        return False, False
    same = lambda a, b: unicodedata.normalize("NFC", a) == unicodedata.normalize("NFC", b)
    old = same(source, cached) and same(selected, phrase)
    new = source.encode("utf-8") == cached.encode("utf-8") and selected.encode("utf-8") == phrase.encode("utf-8")
    return old, new

def model_checks():
    term = "木船绕过浅滩"
    composed = term + " caf\u00e9"
    decomposed = term + " cafe\u0301"
    cacheA = "\u212b潮汐 · 港口"
    originalA = "\u00c5潮汐 · 港口"
    phraseA = "\u212b潮汐"
    # Cases 3-5 model cache corruption or an inconsistent Match, not ordinary
    # search behavior; actual index matcher uses NSString .literal.
    cases = [
      ("valid composed", composed, composed, term, literal_range(composed, term), (True, True)),
      ("valid decomposed", decomposed, decomposed, term, literal_range(decomposed, term), (True, True)),
      ("canonical difference outside match", composed, decomposed, term, literal_range(decomposed, term), (True, False)),
      ("canonical difference inside match", originalA, cacheA, phraseA, literal_range(cacheA, phraseA), (True, False)),
      ("inconsistent phrase only", originalA, originalA, phraseA, (0, 3), (True, False)),
      ("valid non-BMP prefix", "🌊" + term, "🌊" + term, term, (2, len(term)), (True, True)),
      ("ordinary source mismatch", term + " A", term + " B", term, (0, len(term)), (False, False)),
      ("wrong valid range", "海港" + term, "海港" + term, term, (0, len(term)), (False, False)),
      ("split surrogate", "🌊" + term, "🌊" + term, term, (1, 1), (False, False)),
      ("out of bounds", term, term, term, (1, len(term)), (False, False)),
      ("valid exact canonical spelling in phrase", cacheA, cacheA, phraseA, literal_range(cacheA, phraseA), (True, True)),
    ]
    for label, source, cache, phrase, span, expected in cases:
        require(guards(source, cache, phrase, span) == expected, "model: " + label)
    print(f"SYNTHETIC NFC/UTF16 MODEL: {len(cases)}/{len(cases)} passed; NO SWIFT/UI/FILES")

def sqlite_check(index, prior):
    # Synthetic derived-cache text edit. Exact production initializer schema/
    # trigger and selected count table; no real user DB or parser accessed.
    commands = re.findall(r'try execute\("(CREATE [^"\n]+)"\)', index)
    require(len(commands) == 5, "formal SQL schema")
    count_table = re.findall(r'(?m)^\+\s*try execute\("(CREATE TABLE IF NOT EXISTS passage_counts[^"\n]+)"\)', prior)
    require(len(count_table) == 1, "prior count witness schema")
    term = "木船绕过浅滩"
    original = term + " caf\u00e9"
    altered = term + " cafe\u0301"
    with sqlite3.connect(":memory:") as con:
        for command in commands + count_table:
            con.execute(command)
        book, revision = "owned.synthetic", "import-1:synthetic"
        con.execute("INSERT INTO passages(book,rev,pos,body) VALUES(?,?,0,?)",(book,revision,original))
        con.execute("INSERT INTO passage_counts(book,rev,rows) VALUES(?,?,1)",(book,revision))
        metadata = "SELECT p.book,MIN(p.rev),MAX(p.rev),COUNT(*),MIN(p.pos),MAX(p.pos),c.rev,c.rows FROM passages p LEFT JOIN passage_counts c ON p.book=c.book GROUP BY p.book"
        before = con.execute(metadata).fetchall()
        require(before == [(book,revision,revision,1,0,0,revision,1)], "healthy metadata")
        con.execute("UPDATE passages SET body=? WHERE book=?", (altered,book))
        require(con.execute(metadata).fetchall() == before, "changed metadata")
        con.execute("INSERT INTO terms(terms,rank) VALUES('integrity-check',1)")
        rows = con.execute("SELECT body FROM passages WHERE rowid IN (SELECT rowid FROM terms WHERE terms MATCH ?)", ('"'+term+'"',)).fetchall()
        require(rows == [(altered,)], "FTS candidate")
        require(guards(original, rows[0][0], term, literal_range(rows[0][0], term)) == (True, False), "old/new model")
    print("SYNTHETIC SQLITE "+sqlite3.sqlite_version+": exact schema/trigger, unchanged count+revision, FTS rank1 passes, old/new model differs")

def run(source, ui, prior, index):
    source_checks(source, ui, prior, index)
    model_checks()
    sqlite_check(index, prior)

def patch_files(source, prior, folder):
    for name,value in (("formal.patch",source),("selected.patch",selected_worker(source,prior))):
        patch = "".join(difflib.unified_diff(value.splitlines(True),
            value.replace(OLD,NEW).splitlines(True),"a/"+SOURCE,"b/"+SOURCE))
        require((folder/name).read_bytes() == patch.encode("utf-8"), "candidate patch drift: "+name)
    print("CANDIDATE PATCH FILES: exact 2/2")

if __name__ == "__main__":
    repo = sys.argv[1]
    read = lambda ref,path: subprocess.check_output(["git","-C",repo,"show",ref+":"+path]).decode("utf-8")
    values = [read(BASE,path) for path in (SOURCE,UI,PRIOR,INDEX)]
    for path, value in zip((SOURCE,UI,PRIOR,INDEX),values):
        require(read("HEAD",path) == value, "HEAD has changed frozen path: " + path)
    patch_files(values[0], values[2], Path(__file__).resolve().parent)
    run(*values)

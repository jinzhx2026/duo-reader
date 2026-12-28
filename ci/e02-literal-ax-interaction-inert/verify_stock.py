"""Offline exact source-contract check; no XCTest or product execution."""
import pathlib
import hashlib
import sys

COMMIT="0b78d32e23ecefcbf0e9c94340d72cfd6d10b39d"
PINS={
"ReadingNote.swift":("fda1448452e203b3c16af12a23a6a03a5f157586",(
 'TextEditor(text: $text)', '.accessibilityIdentifier("note-text")',
 'onSave(text, starred, passage)', '.accessibilityIdentifier("note-save")',
 'foregroundStyle(AtlasInk.silver).lineLimit(4)')),
"StarAtlas.swift":("80bc6bc0434229547419dde5eba4ec48cd277a3d",(
 '.accessibilityIdentifier("atlas-topic-quote")', 'open(ReadingDestination(address: hit.address, quote: quote))',
 '.lineSpacing(3).foregroundStyle(palette.printed ? palette.text : palette.silver).lineLimit(3)')),
"KnowledgeMap.swift":("5b6ac368dc28c10bb3920a035b4a8bccd64c520d",(
 'if let annotation, lines.contains(annotation.quote) { return annotation.quote }', 'return lines.first ?? heading')),
"SpreadReader.swift":("744cebd38fe9bdef75637e9a1d498727c0052a25",()),
}

def verify(src):
    for filename,(wanted,needles) in PINS.items():
        raw=(src/filename).read_bytes()
        actual=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        if actual!=wanted or any(raw.count(s.encode())!=1 for s in needles):
            raise ValueError(filename+": exact source mismatch")
    print("E02_LITERAL_INTERACTION_STOCK_SOURCE_CONTRACT_OK")

if __name__=="__main__": verify(pathlib.Path(sys.argv[1]))

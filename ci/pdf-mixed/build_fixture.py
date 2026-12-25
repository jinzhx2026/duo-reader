"""Produce and independently verify an all-synthetic text/scan/text PDF.

Requires pypdf 6.21.4 and Poppler's pdftotext/pdftoppm. This validates a fixture,
not PDFKit, the product, or UI. Only use the two pinned project inputs.
"""
from hashlib import sha256
from pathlib import Path
import argparse, subprocess as sp, tempfile
from pypdf import PdfReader, PdfWriter, __version__

INPUTS = (
    "44d1d3e2d157d94b5040d0cee88837297365003f3de7ba65496946f0eff314b2",
    "dcecc5d59705c32a3e84977ed75a716a196e79b97823b71c874b6d867e92aee7",
)

def run(tool, *args):
    return sp.check_output([tool, *map(str, args)], timeout=30)

def text(pdf, page):
    raw = run("pdftotext", "-f", page, "-l", page, "-enc", "UTF-8", pdf, "-")
    return " ".join(raw.decode().split())

def pixels(pdf, page):
    return run("pdftoppm", "-f", page, "-l", page, "-r", 96, "-singlefile", pdf)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", type=Path)
    parser.add_argument("scan", type=Path)
    parser.add_argument("destination", type=Path)
    a = parser.parse_args()
    if __version__ != "6.21.4":
        raise ValueError("Use pypdf 6.21.4 for reproducible fixture bytes")
    for file, expected in zip((a.text, a.scan), INPUTS):
        if file.stat().st_size > 1_000_000 or sha256(file.read_bytes()).hexdigest() != expected:
            raise ValueError("Not a pinned fixture")
    texts, scans = PdfReader(a.text), PdfReader(a.scan)
    order = [(texts, a.text, 1), (scans, a.scan, 1), (texts, a.text, 2)]
    writer = PdfWriter()
    for doc, _, page in order:
        writer.add_page(doc.pages[page - 1])
    writer.add_metadata({"/Title": "DuoReader synthetic mixed PDF", "/Producer": "DuoReader synthetic fixtures"})
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder) / "mixed.pdf"
        writer.write(tmp)
        result = [text(tmp, i) for i in (1, 2, 3)]
        if len(PdfReader(tmp).pages) != 3 or not result[0] or result[0] == result[2] or not result[2] or result[1]:
            raise ValueError("Expected distinct text pages flanking an image-only page")
        for i, (_, src, page) in enumerate(order, 1):
            rendered, original = pixels(tmp, i), pixels(src, page)
            if not rendered or rendered != original or result[i - 1] != text(src, page):
                raise ValueError(f"Page {i} lost original rendering or text")
        with a.destination.open("xb") as out:
            data = tmp.read_bytes()
            out.write(data)
    print("Pages: text / image-only / distinct text")
    print("Original pixels and extracted text independently matched each source page.")
    print("SHA256", sha256(data).hexdigest())

if __name__ == "__main__":
    main()

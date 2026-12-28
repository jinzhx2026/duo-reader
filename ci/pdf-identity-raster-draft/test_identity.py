"""Synthetic only: requires no genuine evidence, native app, or Apple PDFKit."""
import base64
import hashlib
import sys
import fitz

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, why):
    if not ok:
        raise SystemExit(why)

def render(data):
    with fitz.open(stream=data, filetype='pdf') as doc:
        require(doc.page_count == 2 and not doc.is_repaired, 'unexpected PDF structure')
        return tuple((p.width,p.height,p.n,p.samples) for p in (
            page.get_pixmap(dpi=144, colorspace=fitz.csRGB, alpha=False) for page in doc))

a=base64.b64decode(b''.join(sys.stdin.buffer.read(100000).split()), validate=True)
require(sha(a)=='44d1d3e2d157d94b5040d0cee88837297365003f3de7ba65496946f0eff314b2'
        and a.endswith(b'\n%%EOF\n'), 'original pin mismatch')
b=a[:-1]+b'\r\n'
require(sha(b)=='cf809183c3cb9183cd73ff17673886065f6013277b15935427af2907869d716f', 'variant pin mismatch')
ra,rb=render(a),render(b)
require(ra==rb, 'pixels differ')
def identity(expected_id, expected_bytes, actual_id, actual_bytes, actual_raster):
    return (actual_raster==ra and actual_id==expected_id and sha(actual_bytes)==sha(expected_bytes))

for good_id,good,wrong_id,wrong,wrong_raster in (
    ('synthetic-A',a,'synthetic-B',b,rb), ('synthetic-B',b,'synthetic-A',a,ra)):
    require(identity(good_id,good,good_id,good,ra), 'correct selection rejected')
    require(wrong_raster==ra, 'expected pixels-only false positive missing')
    require(not identity(good_id,good,wrong_id,wrong,wrong_raster), 'full swap accepted')
    require(not identity(good_id,good,wrong_id,good,ra), 'wrong ID accepted')
    require(not identity(good_id,good,good_id,wrong,wrong_raster), 'wrong bytes accepted')
print(f'MuPDF {fitz.VersionFitz}; {len(ra)} RGB144 identical pages; both swaps falsely accepted by pixels-only and rejected by ID+digest')
print('page raster SHA256:', *(sha(x[3]) for x in ra))

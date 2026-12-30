"""Deterministic synthetic PDF bytes; Poppler verification entirely over pipes."""
import argparse, hashlib, shutil, subprocess

PLOT=b"0 G 1 w 20 55 m 20 140 l 210 140 l S 20 55 m 210 55 l S\n0.1 0.4 0.8 rg 38 55 30 49 re f 92 55 30 70 re f 146 55 30 24 re f\n"
LINES=(b"Harbor records contain varied letter forms.",
       b"Crossing measurements remain visible here.")
def text_stream(mode):
    return (b"BT /F1 8 Tf "+str(mode).encode()+b" Tr 18 35 Td ("+LINES[0]+b") Tj 0 -12 Td ("+LINES[1]+b") Tj ET\n")
FOLIO=b"BT /F1 8 Tf 0 Tr 220 10 Td (7) Tj ET\n"

def make(stream):
    objects=[b"<< /Type /Catalog /Pages 2 0 R >>",
             b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
             b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 240 160] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
             b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
             b"<< /Length "+str(len(stream)).encode()+b" >>\nstream\n"+stream+b"endstream"]
    data=bytearray(b"%PDF-1.4\n%synthetic\n");offsets=[0]
    for i,obj in enumerate(objects,1):
        offsets.append(len(data));data+=str(i).encode()+b" 0 obj\n"+obj+b"\nendobj\n"
    xref=len(data);data+=b"xref\n0 6\n0000000000 65535 f \n"
    for pos in offsets[1:]:data+=f"{pos:010d} 00000 n \n".encode()
    data+=b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n"+str(xref).encode()+b"\n%%EOF\n"
    return bytes(data)

def donors():
    streams={"plot":PLOT, "hidden":PLOT+text_stream(3), "folio":PLOT+FOLIO,
             "visible":PLOT+text_stream(0), "text":text_stream(0)}
    return {k:make(v) for k,v in streams.items()}

CACHE_WARNING = b""

def run(args,raw):
    result=subprocess.run(args,input=raw,capture_output=True,timeout=20,check=True)
    if result.stderr:
        if not CACHE_WARNING or result.stderr.replace(CACHE_WARNING,b""):
            raise ValueError("unexpected Poppler diagnostic")
        print("POPPLER FONT CACHE READ-ONLY WARNING (SYNTHETIC)")
    return result.stdout

def main():
    global CACHE_WARNING
    parser=argparse.ArgumentParser()
    parser.add_argument("--allow-readonly-font-cache-warning", metavar="EXACT_CACHE_PATH")
    options=parser.parse_args()
    if options.allow_readonly_font_cache_warning:
        value=options.allow_readonly_font_cache_warning
        if not value.startswith("/") or "\r" in value or "\n" in value:
            raise ValueError("cache warning path")
        CACHE_WARNING=b"\nFontconfig error: No writable cache directories\n\t"+value.encode("utf-8")+b"\n"
    for name in ("pdftoppm","pdftotext"):
        if not shutil.which(name):
            raise SystemExit("POPPLER_UNAVAILABLE")
    data=donors()
    if data!=donors() or len(set(data.values()))!=5:
        raise ValueError("deterministic source")
    if b"3 Tr" not in data["hidden"] or b"0 Tr" not in data["visible"] or b" Tj" in data["plot"]:
        raise ValueError("source rendering markers")
    rasters={k:run(["pdftoppm","-r","72","-singlefile","-"],v) for k,v in data.items()}
    header=b"P6\n240 160\n255\n"
    if not all(v.startswith(header) and len(v)==len(header)+240*160*3 for v in rasters.values()):
        raise ValueError("expected raster")
    if not (rasters["plot"]==rasters["hidden"] and rasters["plot"]!=rasters["folio"] and rasters["plot"]!=rasters["visible"]):
        raise ValueError("render parity")
    texts={k:run(["pdftotext","-layout","-","-"],v).decode("utf-8").strip() for k,v in data.items()}
    if texts["plot"] or texts["folio"]!="7" or not all(line.decode() in texts[k] for k in ("text","visible") for line in LINES):
        raise ValueError("text controls")
    if not all(line.decode() in texts["hidden"] for line in LINES):
        print("POPPLER HIDDEN TEXT NOT EXTRACTED; VISUAL PARITY VERIFIED")
    else:
        print("POPPLER HIDDEN TEXT EXTRACTED; VISUAL PARITY VERIFIED")
    for k,v in data.items():
        print(k,len(v),hashlib.sha256(v).hexdigest(),hashlib.sha256(rasters[k]).hexdigest())
    print("SYNTHETIC PDF POPPLER FIXTURE OK; NOT PDFKIT")
if __name__=="__main__":main()

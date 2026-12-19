"""Manual catalog QA only. No user files, cookies or location, no crawling."""
import tempfile
import subprocess
import zipfile
from pathlib import Path
from xml.etree import ElementTree as XML
from urllib.parse import urlparse
import sys


def check(url, output):
    subprocess.run(["curl", "--proto", "=https", "--proto-redir", "=https", "-fsSL",
                    "--connect-timeout", "12", "--max-time", "60", "--max-filesize", str(128<<20),
                    "--output", str(output), url], check=True)
    with zipfile.ZipFile(output) as z:
        entry = z.getinfo("META-INF/container.xml")
        if entry.file_size > 1 << 20:
            raise ValueError("Oversize container")
        opf = XML.fromstring(z.read(entry)).find(".//{*}rootfile").attrib["full-path"]
        if z.getinfo(opf).file_size > 8 << 20:
            raise ValueError("Oversize metadata")
        spine = XML.fromstring(z.read(opf)).findall(".//{*}itemref")
        if not spine:
            raise ValueError("No spine")
        print("EPUB", urlparse(url).hostname, output.stat().st_size, "bytes", len(spine), "spine items")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        tested = set()
        for url in sys.stdin.read().splitlines():
            host = urlparse(url).hostname
            if host in tested:
                continue
            if host not in {"ws-export.wmcloud.org", "eloquentjavascript.net", "do1.dr-chuck.com", "github.com"}:
                raise ValueError("Unexpected source")
            tested.add(host)
            try:
                check(url, Path(temp)/"probe.epub")
            except Exception as error:
                print(f"::warning::No confirmed EPUB from {host} ({type(error).__name__})")
        if len(tested) != 4:
            raise ValueError("Missing source")

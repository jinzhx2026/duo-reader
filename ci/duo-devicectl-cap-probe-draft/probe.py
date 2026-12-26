"""Dormant read-only discovery gate. Deliberately no recording or product/UI pass."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import stat
import tempfile
import subprocess
import uuid

TOOLCHAIN = ["Xcode 27.3", "Build version 27C47", "27.3"]
RUNTIME = "com.apple.CoreSimulator.SimRuntime.iOS-27-3"
BUILD = "24C64"
TYPE = "com.apple.CoreSimulator.SimDeviceType.iPhone-Duo"
NAME = "DuoDevicectlCapability"
MODEL = "iPhone19,4"
FLAGS = {"--device", "--display-unique-id", "--destination", "--codec", "--mask-policy",
         "--duration"}
MAX = 2 << 20

def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def parse(raw):
    def pairs(items):
        result = {}
        for key, val in items:
            require(key not in result, "duplicate JSON key")
            result[key] = val
        return result
    def reject(_):
        raise RuntimeError("nonfinite JSON")
    require(0 < len(raw.encode()) <= MAX, "JSON diagnostic size")
    obj = json.loads(raw, object_pairs_hook=pairs, parse_constant=reject)
    require(type(obj) is dict, "JSON diagnostic object expected")
    return obj

def fields(raw):
    # Tokenize installed help, not substring matches from another command.
    return set(re.findall(r"(?<![\w-])--[a-z][a-z0-9-]*(?![\w-])", raw))

def check_help(record, info_displays, info_details):
    require(FLAGS <= fields(record), "installed recorder help lacks required flags")
    require(re.search(r"(?i)\bh264\b", record) and re.search(r"(?i)\bignored\b", record),
            "installed recorder help lacks requested codec/mask vocabulary")
    for raw in (info_displays, info_details):
        require({"--device", "--json-output"} <= fields(raw), "installed info help lacks required flags")

def read_output_file(path):
    # Never follow a link and never read an unbounded or nonregular object.
    require(not path.is_symlink() and path.exists(),"CoreDevice JSON output missing or linked")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as handle:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1
                and 0<before.st_size<=MAX,"unsafe CoreDevice JSON output")
        data=handle.read(MAX+1)
        after=os.fstat(fd)
        named=path.lstat()
        def identity(info):
            return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_nlink)
        require(len(data)==before.st_size and identity(before)==identity(after)==identity(named),
                "CoreDevice JSON output changed")
    return data.decode("utf8",errors="strict")

def device_identity(devices, runtimes, udid, model, os_version):
    canonical = str(uuid.UUID(udid)).upper()
    require(udid == canonical, "canonical explicit UDID required")
    matches = [d for d in devices["devices"][RUNTIME] if d.get("udid") == udid]
    require(len(matches) == 1, "missing or ambiguous exact booted device")
    row = matches[0]
    require(row.get("state") == "Booted" and row.get("name") == NAME
            and row.get("isAvailable") is True and row.get("deviceTypeIdentifier") == TYPE
            and model == MODEL and os_version == "27.3", "not dedicated exact booted Duo")
    rows = [r for r in runtimes["runtimes"] if r.get("identifier") == RUNTIME]
    require(len(rows) == 1 and rows[0].get("isAvailable") is True
            and rows[0].get("version") == "27.3" and rows[0].get("buildversion") == BUILD,
            "runtime identity/build mismatch")

def mapping(raw):
    parts = re.split(r"(?m)^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$", raw)
    ports = {}
    for panel, shape in (("LCD", (1398,2034)), ("LCD-1", (2007,2853))):
        hits = [(n,b) for n,l,b in zip(parts[1::3],parts[2::3],parts[3::3]) if l.strip()==panel]
        if not hits and panel=="LCD-1":
            continue
        require(len(hits)==1,"missing/ambiguous simulator panel")
        n,b=hits[0]
        size=re.findall(r"Pixel Size:\s*\{(\d+),\s*(\d+)\}", b)
        require(len(size)==1 and tuple(map(int,size[0]))==shape
                and re.search(r"(?m)^\s*Screen ID:\s*"+re.escape(n)+r"\s*$",b),
                "simulator port ID/geometry mismatch")
        ports[panel]=n
    require(len(set(ports.values()))==len(ports),"ambiguous simulator port")
    return ports

def run_discovery(udid, output, execute, system, arch):
    """No capture: future reviewer must inspect exact native JSON schema."""
    require(system == "Darwin" and arch == "arm64", "exact native Apple Silicon host required")
    require(str(uuid.UUID(udid)).upper()==udid, "canonical explicit UDID required")
    require(output.name == "citation-proof", "dedicated D09 diagnostic path required")
    output.mkdir(mode=0o700, exist_ok=False)
    report={"kind":"duo-devicectl-capability-readonly","version":1,
            "recordingAttempted":False,"nativeHingeVerified":False,
            "sameCaseEvidence":False,"fullEvidencePass":False,"stage":"start"}
    with (output/"run.log").open("x") as log:
        def get(label, argv, timeout=20):
            report["stage"]=label
            rc,raw,err=execute(argv,timeout)
            # Exact stdout/stderr retained only inside private diagnostics.
            require(type(raw) is str and type(err) is str
                    and len(raw.encode())+len(err.encode())<=MAX,"diagnostic exceeds bound")
            print(json.dumps({"label":label,"argv":argv,"returncode":rc,"stdout":raw,"stderr":err},
                             ensure_ascii=True),file=log,flush=True)
            require(rc==0, label+" command failed")
            return raw
        def get_json_file(label, argv):
            # A distinct private empty directory per invocation, outside receipt
            # root. Use an explicit fresh JSON path (not stdout), no retry.
            with tempfile.TemporaryDirectory(prefix="duo-coredevice-json-",dir=output.parent.resolve()) as folder:
                directory=Path(folder)
                path=directory/"output.json"
                require(not path.exists() and not path.is_symlink() and not list(directory.iterdir()),
                        "nonfresh CoreDevice JSON destination")
                get(label,argv+["--json-output",str(path)],30)
                children=list(directory.iterdir())
                require(children==[path],"CoreDevice JSON output missing or wrong route")
                raw=read_output_file(path)
                print(json.dumps({"label":label+"-json-file","raw":raw},ensure_ascii=True),
                      file=log,flush=True)
                return parse(raw)
        try:
            v=get("xcode",["xcodebuild","-version"])
            sdk=get("sdk",["xcrun","--sdk","iphonesimulator","--show-sdk-version"])
            lines=v.strip().splitlines()+sdk.strip().splitlines()
            (output/"toolchain.txt").write_text("\n".join(lines)+"\n")
            require(lines==TOOLCHAIN,"exact 27.3 SDK/build required")
            prefix=["xcrun","devicectl","device"]
            rec=get("recorder-help",prefix+["capture","screen-record","--help"])
            ds=get("displays-help",prefix+["info","displays","--help"])
            dt=get("details-help",prefix+["info","details","--help"])
            check_help(rec,ds,dt)
            sim=["xcrun","simctl"]
            d=parse(get("native-devices",sim+["list","devices","-j"],45))
            r=parse(get("native-runtimes",sim+["list","runtimes","-j"],45))
            model=get("native-model",sim+["getenv",udid,"SIMULATOR_MODEL_IDENTIFIER"]).strip()
            os_version=get("native-runtime",sim+["getenv",udid,"SIMULATOR_RUNTIME_VERSION"]).strip()
            device_identity(d,r,udid,model,os_version)
            native=get("native-ports",sim+["io",udid,"enumerate"])
            ports=mapping(native)
            report["nativePortNames"]=sorted(ports)
            # Exact installed JSON, not an assumed field-path/schema.
            get_json_file("coredevice-details",prefix+["info","details","--device",udid])
            get_json_file("coredevice-displays",prefix+["info","displays","--device",udid])
            report["stage"]="schema-review-required"
            report["blocker"]="Unverified 27.3 JSON schema / LCD-to-port association / native hinge and recorder clock semantics"
        except (RuntimeError, ValueError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
            # Do not include arbitrary command stderr or data in public result.
            report["blocker"]=(str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__)
        finally:
            (output/"checks.json").write_text(json.dumps(report,sort_keys=True)+"\n")
    return report

def execute(argv, timeout):
    result=subprocess.run(argv, timeout=timeout, capture_output=True, text=True, check=False)
    return result.returncode,result.stdout,result.stderr

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--udid",required=True,help="Already booted disposable DuoDevicectlCapability, not a personal device")
    p.add_argument("--out",required=True,type=Path)
    opts=p.parse_args()
    os.umask(0o077)
    run_discovery(opts.udid,opts.out,execute,platform.system(),platform.machine())
    # Always blocked from D09 acceptance, including successful read-only inquiry.
    return 2

if __name__=="__main__":
    raise SystemExit(main())

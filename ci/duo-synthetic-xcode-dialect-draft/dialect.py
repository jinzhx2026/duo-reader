"""Synthetic-only bounded transcript grammar. No I/O or subprocess."""
import re

CAP = 1 << 20
SCOPE = " (in target 'Probe' from project 'Probe')"
APP = "Probe.app"
LAYOUT = "Build/Products/Debug-iphonesimulator"
INTERMEDIATES = "Build/Intermediates.noindex/Probe.build/Debug-iphonesimulator/Probe.build"
PATH = re.compile(r"/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\Z")
WORD = re.compile(r"[A-Za-z0-9_./=+,:@%-]+\Z")
UNKNOWN = "UNBOUND"

def plainpath(p):
    return (type(p) is str and len(p)<=1024 and PATH.fullmatch(p) is not None
            and not set(p.split("/")).intersection((".", "..")))

def paths(root, dev):
    if (not plainpath(root) or not plainpath(dev) or not dev.endswith("/Contents/Developer")
        or root == dev or root.startswith(dev+"/") or dev.startswith(root+"/")):
        raise ValueError("unbound path")
    return root+"/src",root+"/Derived",dev+"/usr/bin/xcodebuild",dev+"/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang"

def build_argv(root,dev):
    src,derived,tool,_=paths(root,dev)
    return (tool,"-project",src+"/Probe.xcodeproj","-scheme","Probe","-configuration","Debug",
            "-sdk","iphonesimulator","-destination","generic/platform=iOS Simulator",
            "-derivedDataPath",derived,"ARCHS=arm64","ONLY_ACTIVE_ARCH=NO","build")

def classify(stdout,stderr,*,root,developer,status,complete):
    if (type(status) is not int or status!=0 or complete is not True
        or type(stdout) is not bytes or type(stderr) is not bytes or stderr
        or not stdout.endswith(b"\n") or len(stdout)>CAP
        or any(b<32 and b not in (9,10) or b==127 for b in stdout)):
        return UNKNOWN
    try:
        src,d,_,clang=paths(root,developer)
        lines=stdout.decode("utf-8","strict").split("\n")
    except (ValueError,TypeError):
        return UNKNOWN
    if any(len(s)>8192 for s in lines):
        return UNKNOWN
    pkg=f"{d}/{INTERMEDIATES}/{APP}-Simulated.xcent"
    main=f"{d}/{LAYOUT}/{APP}/Probe"
    debug=main+".debug.dylib"
    ent=src+"/Probe.entitlements"
    pack="ProcessProductPackaging "+ent+" "+pkg+SCOPE
    tool="builtin-productPackagingUtility "+ent+" -entitlements -format xml -o "+pkg
    cd="    cd "+src
    pack_rows=[];pack_argv=0;links=[];link_rows=set()
    done="** BUILD SUCCEEDED **"
    for i,s in enumerate(lines):
        if s.startswith("ProcessProductPackaging ") and "-Simulated.xcent" in s:
            if s!=pack or lines[i+1:i+3]!=[cd,"    "+tool]:
                return UNKNOWN
            pack_rows.append(i)
        if s.lstrip().startswith("builtin-productPackagingUtility ") and "-Simulated.xcent" in s:
            pack_argv+=1
        if not s.startswith("Ld "):
            continue
        if not s.endswith(SCOPE):
            return UNKNOWN
        h=s[:-len(SCOPE)].split(" ")
        if (len(h)!=3 or h[1] not in (main,debug) or h[2]!="normal" or i+2>=len(lines)
            or lines[i+1]!=cd or not lines[i+2].startswith("    ")):
            return UNKNOWN
        args=lines[i+2][4:].split(" ")
        if args[0]!=clang:
            return UNKNOWN
        if not any(a in ("-sectcreate","__entitlements") or "-Simulated.xcent" in a for a in args):
            continue
        link_rows.add(i+2)
        if not all(WORD.fullmatch(a) and not a.startswith("@") for a in args):
            return UNKNOWN
        def exact(flag,want):
            return args.count(flag)==1 and args.index(flag)+1<len(args) and args[args.index(flag)+1]==want
        if not exact("-o",h[1]) or not exact("-target","arm64-apple-ios26.0-simulator"):
            return UNKNOWN
        base=["-Xlinker","-sectcreate","-Xlinker","__TEXT","-Xlinker"]
        xml=base+["__entitlements","-Xlinker",pkg]
        extra=base+["__ents_der","-Xlinker",pkg+".der"]
        def count(seq):return sum(args[j:j+len(seq)]==seq for j in range(len(args)))
        companion=count(extra) # Spelling only. No corresponding data is read.
        if (count(xml)!=1 or companion>1 or args.count("-sectcreate")!=1+companion
            or args.count("__entitlements")!=1 or args.count("__ents_der")!=companion
            or sum("-Simulated.xcent" in a for a in args)!=1+companion):
            return UNKNOWN
        links.append((i,h[1]))
    for i,s in enumerate(lines):
        if s.lstrip().startswith(clang+" ") and ("-sectcreate" in s or "-Simulated.xcent" in s) and i not in link_rows:
            return UNKNOWN
    if (len(pack_rows)!=1 or pack_argv!=1 or len(links)!=1 or pack_rows[0]>=links[0][0]
        or lines.count(done)!=1 or lines.index(done)<=links[0][0]+2 or any(lines[lines.index(done)+1:])):
        return UNKNOWN
    return "SYNTHETIC-MAIN" if links[0][1]==main else "SYNTHETIC-DEBUG-DYLIB"

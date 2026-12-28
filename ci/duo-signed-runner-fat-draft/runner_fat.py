"""Role-limited FAT32 compatibility for the Xcode-owned UITest runner only."""
import inspect

STAGES=("runner-fat-table","runner-fat-slice","runner-fat-overlap","runner-fat-padding",
        "runner-x86-display","runner-x86-entitlements","runner-x86-identity","runner-x86-claims")

def _replace(s,pairs):
    for old,new in pairs:
        if s.count(old)!=1: raise ValueError("exact runner architecture anchor")
        s=s.replace(old,new,1)
    return s

def _runner_fat32_exact(raw, diagnose=True):
    import struct
    def report(code):
        if diagnose: _postmark(code)
    report("runner-fat-table")
    need(type(raw) is bytes and 48<=len(raw)<=256<<20 and raw[:4]==b"\xca\xfe\xba\xbe",
         "exact owned runner FAT32")
    need(struct.unpack_from(">I",raw,4)[0]==2,"exact two expected runner slices")
    exact={0x0100000c:0,0x01000007:3}
    spans=[];seen=set()
    for i in range(2):
        cpu,sub,off,size,align=struct.unpack_from(">IIIII",raw,8+20*i)
        need(cpu in exact and cpu not in seen and sub==exact[cpu],"exact generic runner slices")
        seen.add(cpu)
        need(0<=align<=28 and off>=48 and 32<=size<=len(raw)-off
             and off%(1<<align)==0,"bounded aligned runner slice")
        spans.append((off,off+size,cpu,sub))
    ordered=sorted(spans)
    report("runner-fat-overlap")
    need(ordered[0][1]<=ordered[1][0],"disjoint runner slices")
    report("runner-fat-slice")
    for start,end,cpu,sub in ordered:
        magic,actual_cpu,actual_sub,kind,ncmd,szcmd,_,_=struct.unpack_from("<8I",raw,start)
        need((magic,actual_cpu,actual_sub,kind)==(0xfeedfacf,cpu,sub,2)
             and 0<ncmd<=szcmd//8 and szcmd<=end-start-32,"exact executable runner slice header")
    report("runner-fat-padding")
    view=memoryview(raw)
    for start,end in ((48,ordered[0][0]),(ordered[0][1],ordered[1][0]),(ordered[1][1],len(raw))):
        need(not any(view[start:end]),"no unexplained bytes outside runner slices")
    return ("arm64","x86_64")

def render_scope(raw):
    # The caller already pinned and instrumented the untouched official signed scope.
    source=_replace(raw.decode(),(
        ('        if diagnose: _postmark("thin-header-"+k)\n        need(len(raw)>=32,"truncated Mach-O")',
         '        if k=="runner" and raw[:4]==b"\\xca\\xfe\\xba\\xbe":\n'
         '            result["runnerArchs"]=_runner_fat32_exact(raw,diagnose)\n'
         '            continue\n'
         '        if k=="runner": result["runnerArchs"]=("arm64",)\n'
         '        if diagnose: _postmark("thin-header-"+k)\n        need(len(raw)>=32,"truncated Mach-O")'),
        ("def signature(kind,bid,display,entitlements):","def signature(kind,bid,display,entitlements,*,x86_runner=False):"),
        ('    _postmark("sig-identity-"+kind)\n',
         '    need(not x86_runner or kind=="runner","explicit x86 policy is runner only")\n'
         '    _postmark("runner-x86-identity" if x86_runner else "sig-identity-"+kind)\n'),
        ('    _postmark("sig-claims-"+kind)\n',
         '    _postmark("runner-x86-claims" if x86_runner else "sig-claims-"+kind)\n'),
    ))
    return (source+"\n"+inspect.getsource(_runner_fat32_exact)).encode()

def _expected_lipo(kind,archs,output):
    # Compare strict token forms, allow either lipo ordering only for verified FAT runner.
    expected=archs if kind=="runner" else ("arm64",)
    if expected==("arm64",):return output.strip()==b"arm64"
    return expected==("arm64","x86_64") and output.strip() in (b"arm64 x86_64",b"x86_64 arm64")

def render_builder(raw):
    source=_replace(raw.decode(),(
       ('["/usr/bin/codesign","--verify","--strict",str(p)]',
        '["/usr/bin/codesign","--verify","--strict",*(["--all-architectures"] if kind=="runner" else []),str(p)]'),
       ('["/usr/bin/codesign","-d","--verbose=4",str(p)]',
        '["/usr/bin/codesign","-d","--verbose=4",*(["--architecture","arm64"] if kind=="runner" else []),str(p)]'),
       ('["/usr/bin/codesign","-d","--entitlements",":-",str(p)]',
        '["/usr/bin/codesign","-d","--entitlements",":-",*(["--architecture","arm64"] if kind=="runner" else []),str(p)]'),
       ('    return out\nclass Clock:',
        '    runner=derived/prior.BUNDLES["runner"][0]\n'
        '    out.extend([("runner-x86-display",signature_seconds,["/usr/bin/codesign","-d","--verbose=4","--architecture","x86_64",str(runner)],derived),\n'
        '                ("runner-x86-entitlements",signature_seconds,["/usr/bin/codesign","-d","--entitlements",":-","--architecture","x86_64",str(runner)],derived)])\n'
        '    return out\nclass Clock:'),
       ('        s.need(call("arch-"+kind)[0].strip()==b"arm64","actual arm64 architecture")',
        '        s.need(_expected_lipo(kind,art["runnerArchs"],call("arch-"+kind)[0]),"actual reviewed bundle architectures")'),
       ('    _mark("post-final")',
        '    if art["runnerArchs"]==("arm64","x86_64"):\n'
        '        a,b=call("runner-x86-display");s.need(not a,"unexpected x86 runner codesign display stdout")\n'
        '        ent,err=call("runner-x86-entitlements")\n'
        '        signed["runner"]["x86_64"]=s.signature("runner",prior.BUNDLES["runner"][1],b,ent,x86_runner=True)\n'
        '    else:\n'
        '        s.need(art["runnerArchs"]==("arm64",),"exact runner layout for optional signature slots")\n'
        '        for label in ("runner-x86-display","runner-x86-entitlements"):\n'
        '            clock.next(label,time.monotonic())\n'
        '    _mark("post-final")'),
    ))
    return (source+"\n"+inspect.getsource(_expected_lipo)).encode()

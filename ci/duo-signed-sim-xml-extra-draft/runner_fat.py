"""Role-limited FAT32 compatibility for the Xcode-owned UITest runner only."""
import inspect

TABLE_SUFFIXES=('shape', 'count-zero', 'count-one', 'count-other', 'cpu-duplicate', 'cpu-other', 'subtype-arm64e', 'subtype-arm64v8', 'subtype-x86haswell', 'subtype-flags', 'subtype-other', 'offset', 'size', 'align-exponent', 'align-offset')
SINGLE_SUFFIXES=('shape', 'bounds', 'align', 'cpu-other', 'subtype-other', 'subtype-flags', 'header', 'arm64-platform-shape', 'arm64-platform-none', 'arm64-platform-other', 'arm64-iossim', 'arm64v8', 'arm64e', 'x86-all', 'x86haswell')
APP_CLAIM_SUFFIXES=('bounds', 'plist', 'duplicate', 'root', 'keys', 'values', 'debug-both', 'empty', 'group-missing', 'group-shape', 'group-value')
SIM_APP_CLAIM_SUFFIXES=('debug-empty', 'debug-other', 'header', 'command-shape', 'platform', 'section-shape', 'xml-missing', 'xml-malformed', 'xml-mismatch', 'xml-match-der-missing', 'xml-match-der-present', 'source-unproven')
SIM_EMPTY_CLAIM_SUFFIXES=('header', 'command-shape', 'platform', 'section-shape', 'xml-missing', 'xml-malformed', 'xml-mismatch', 'xml-match-der-missing', 'xml-match-der-present', 'source-unproven', 'xml-root', 'xml-group-missing', 'xml-group-shape', 'xml-group-empty', 'xml-group-many', 'xml-group-value', 'xml-group-extra', 'xml-extra-debug-true','xml-extra-debug-false','xml-extra-debug-type','xml-extra-other')
STAGES=tuple("sim-app-empty-claims-"+v for v in SIM_EMPTY_CLAIM_SUFFIXES)+tuple("sim-app-claims-"+v for v in SIM_APP_CLAIM_SUFFIXES)+tuple("sig-app-claims-"+v for v in APP_CLAIM_SUFFIXES)+tuple("runner-fat-single-"+v for v in SINGLE_SUFFIXES)+tuple("runner-fat-table-"+v for v in TABLE_SUFFIXES)+("runner-fat-table","runner-fat-slice","runner-fat-overlap","runner-fat-padding",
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
    def check(ok,stage,message):
        if not ok: report(stage)
        need(ok,message)
    check(type(raw) is bytes and 8<=len(raw)<=256<<20 and raw[:4]==b"\xca\xfe\xba\xbe",
          "runner-fat-table-shape","exact owned runner FAT32 header")
    count=struct.unpack_from(">I",raw,4)[0]
    if count==1:
        # Role-only admission after exact owned arm64 iOS Simulator header checks.
        # Both initial and final passes use the same proof, even without diagnostics.
        def arm_platform(off,ncmd,szcmd):
            malformed="runner-fat-single-arm64-platform-shape"
            if ncmd>256 or szcmd>65536: return malformed
            pos=off+32; end=pos+szcmd; platform=None
            for _ in range(ncmd):
                if end-pos<8: return malformed
                cmd,cmdsize=struct.unpack_from("<2I",raw,pos)
                if cmdsize<8 or cmdsize%8 or cmdsize>end-pos: return malformed
                if cmd in (0x24,0x25,0x2f,0x30): return malformed # no competing legacy platform command
                if cmd==0x32: # LC_BUILD_VERSION, build_version_command + ntools entries
                    if platform is not None or cmdsize<24: return malformed
                    platform,_,_,ntools=struct.unpack_from("<4I",raw,pos+8)
                    if cmdsize!=24+8*ntools: return malformed
                pos+=cmdsize
            if pos!=end: return malformed
            if platform is None: return "runner-fat-single-arm64-platform-none"
            if platform==7: return "runner-fat-single-arm64-iossim"
            return "runner-fat-single-arm64-platform-other"
        def observe():
            if len(raw)<28: return "runner-fat-single-shape"
            cpu,sub,off,size,align=struct.unpack_from(">IIIII",raw,8)
            if not (28<=off<=len(raw)-32 and 32<=size<=len(raw)-off): return "runner-fat-single-bounds"
            if not (0<=align<=28 and off%(1<<align)==0): return "runner-fat-single-align"
            magic,acpu,asub,kind,ncmd,szcmd,_,_=struct.unpack_from("<8I",raw,off)
            if not ((magic,acpu,asub,kind)==(0xfeedfacf,cpu,sub,2)
                    and 0<ncmd<=szcmd//8 and szcmd<=size-32): return "runner-fat-single-header"
            if cpu not in (0x0100000c,0x01000007): return "runner-fat-single-cpu-other"
            if sub & 0xff000000: return "runner-fat-single-subtype-flags"
            if cpu==0x0100000c:
                if sub==0: return arm_platform(off,ncmd,szcmd)
                return {1:"runner-fat-single-arm64v8",2:"runner-fat-single-arm64e"}.get(
                    sub,"runner-fat-single-subtype-other")
            return {3:"runner-fat-single-x86-all",8:"runner-fat-single-x86haswell"}.get(
                sub,"runner-fat-single-subtype-other")
        verdict=observe()
        report(verdict)
        need(verdict=="runner-fat-single-arm64-iossim","exact arm64-all iOS Simulator runner slice")
        _,_,off,size,_=struct.unpack_from(">IIIII",raw,8)
        report("runner-fat-padding")
        view=memoryview(raw)
        need(not any(view[28:off]) and not any(view[off+size:]),"no bytes outside sole runner slice")
        return ("arm64",)
    check(count==2, "runner-fat-table-count-zero" if count==0 else
          "runner-fat-table-count-one" if count==1 else "runner-fat-table-count-other",
          "exact two expected runner slices")
    check(len(raw)>=48,"runner-fat-table-shape","entire runner FAT32 table")
    exact={0x0100000c:0,0x01000007:3}
    spans=[];seen=set()
    for i in range(2):
        cpu,sub,off,size,align=struct.unpack_from(">IIIII",raw,8+20*i)
        check(cpu in exact,"runner-fat-table-cpu-other","exact generic runner slice CPU")
        check(cpu not in seen,"runner-fat-table-cpu-duplicate","unique runner slice CPU")
        # Apple machine.h reserves the top byte as subtype capabilities,
        # and defines arm64 V8=1, arm64e=2, and x86_64 Haswell=8.
        if sub!=exact[cpu]:
            label=("runner-fat-table-subtype-flags" if sub & 0xff000000 else
                   "runner-fat-table-subtype-arm64e" if cpu==0x0100000c and sub==2 else
                   "runner-fat-table-subtype-arm64v8" if cpu==0x0100000c and sub==1 else
                   "runner-fat-table-subtype-x86haswell" if cpu==0x01000007 and sub==8 else
                   "runner-fat-table-subtype-other")
            check(False,label,"exact generic runner slice subtype")
        seen.add(cpu)
        check(0<=align<=28,"runner-fat-table-align-exponent","bounded FAT32 alignment exponent")
        check(48<=off<=len(raw)-32,"runner-fat-table-offset","bounded FAT32 image offset")
        check(32<=size<=len(raw)-off,"runner-fat-table-size","bounded FAT32 image size")
        check(off%(1<<align)==0,"runner-fat-table-align-offset","aligned FAT32 image offset")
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
        ("def signature(kind,bid,display,entitlements):","def signature(kind,bid,display,entitlements,*,x86_runner=False,inspect_sim_app=None):"),
        ('    _postmark("sig-identity-"+kind)\n',
         '    need(not x86_runner or kind=="runner","explicit x86 policy is runner only")\n'
         '    _postmark("runner-x86-identity" if x86_runner else "sig-identity-"+kind)\n'),
        ('    _postmark("sig-claims-"+kind)\n',
         '    _postmark("runner-x86-claims" if x86_runner else "sig-claims-"+kind)\n'),
    ))
    source=_split_app_claims(source)
    return (source+"\n"+inspect.getsource(_runner_fat32_exact)+"\n"
            +inspect.getsource(_sim_app_claim_observation)+"\n"+inspect.getsource(_sim_app_sections)
            +"\n"+inspect.getsource(observe_sim_app)).encode()

def _split_app_claims(source):
    old='''    need(type(entitlements) is bytes and len(entitlements)<=32768,"bounded entitlement bytes")
    claims=plistlib.loads(entitlements,dict_type=UniqueDict) if entitlements else {}
    need(type(claims) in (dict,UniqueDict),"entitlement dictionary")
    allowed={GROUP,"get-task-allow","com.apple.security.get-task-allow"}
    need(set(claims)<=allowed and all(claims[k] is True for k in claims if k!=GROUP),"unknown or invalid signed entitlement")
    need(not {"get-task-allow","com.apple.security.get-task-allow"}<=set(claims),"ambiguous debug entitlement")
    if kind in ("app","share"):
        need(claims.get(GROUP)==["group.com.jin.duoreader"],"exact application group entitlement")'''
    new='''    def app_stage(label):
        if kind=="app": _postmark(label)
    app_stage("sig-app-claims-bounds")
    need(type(entitlements) is bytes and len(entitlements)<=32768,"bounded entitlement bytes")
    app_stage("sig-app-claims-plist")
    try:
        claims=plistlib.loads(entitlements,dict_type=UniqueDict) if entitlements else {}
    except ValueError as error:
        if type(error) is ValueError and error.args==("duplicate plist key",):
            app_stage("sig-app-claims-duplicate")
        raise
    app_stage("sig-app-claims-root")
    need(type(claims) in (dict,UniqueDict),"entitlement dictionary")
    allowed={GROUP,"get-task-allow","com.apple.security.get-task-allow"}
    app_stage("sig-app-claims-keys")
    if kind=="app":
        # Split the original short-circuit conjunction only for App.
        need(set(claims)<=allowed,"unknown or invalid signed entitlement")
        app_stage("sig-app-claims-values")
        need(all(claims[k] is True for k in claims if k!=GROUP),"unknown or invalid signed entitlement")
    else:
        need(set(claims)<=allowed and all(claims[k] is True for k in claims if k!=GROUP),"unknown or invalid signed entitlement")
    app_stage("sig-app-claims-debug-both")
    need(not {"get-task-allow","com.apple.security.get-task-allow"}<=set(claims),"ambiguous debug entitlement")
    if kind in ("app","share"):
        if kind=="app":
            groups=claims.get(GROUP)
            if not entitlements: app_stage("sig-app-claims-empty")
            elif GROUP not in claims:
                app_stage("sig-app-claims-group-missing")
                if inspect_sim_app is not None: inspect_sim_app(claims)
            elif type(groups) is not list or len(groups)!=1 or type(groups[0]) is not str:
                app_stage("sig-app-claims-group-shape")
            else: app_stage("sig-app-claims-group-value")
        need(claims.get(GROUP)==["group.com.jin.duoreader"],"exact application group entitlement")'''
    return _replace(source,((old,new),))

def _sim_app_claim_observation(raw,claims):
    """Independently observe an explicit empty dictionary, never an empty stream."""
    if not claims:
        # Empty signed dictionary is a separate fixed namespace; observed
        # section metadata never replaces signed entitlements in admission.
        label=_sim_app_sections(raw,diagnose_empty_xml=True)
        return "sim-app-empty-claims-"+label
    if set(claims)!={"get-task-allow"} or claims["get-task-allow"] is not True:
        return "sim-app-claims-debug-other"
    return "sim-app-claims-"+_sim_app_sections(raw)

def _sim_app_sections(raw,*,diagnose_empty_xml=False):
    """Bounded structural section observation; no DER or Xcode-setting proof."""
    import struct
    if type(raw) is not bytes or not 32<=len(raw)<=256<<20:
        return "header"
    magic,cpu,sub,kind,ncmd,szcmd,_,_=struct.unpack_from("<8I",raw)
    if ((magic,cpu,sub,kind)!=(0xfeedfacf,0x0100000c,0,2) or
            not 0<ncmd<=256 or not 8*ncmd<=szcmd<=min(len(raw)-32,65536)):
        return "header"
    text=b"__TEXT".ljust(16,b"\0")
    xml=b"__entitlements".ljust(16,b"\0")
    der=b"__ents_der".ljust(16,b"\0")
    pos=32; end=32+szcmd; platform=None; text_seen=0; found={}; sigoff=None
    for _ in range(ncmd):
        if end-pos<8:return "command-shape"
        cmd,size=struct.unpack_from("<II",raw,pos)
        if size<8 or size%8 or size>end-pos:return "command-shape"
        if cmd in (0x24,0x25,0x2f,0x30):return "platform"
        if cmd==0x32:
            if platform is not None or size<24:return "platform"
            platform,_,_,ntools=struct.unpack_from("<4I",raw,pos+8)
            if size!=24+8*ntools:return "platform"
        if cmd==0x1d: # LC_CODE_SIGNATURE, bounds only; codesign is independently strict.
            if sigoff is not None or size!=16:return "section-shape"
            sigoff,sigsize=struct.unpack_from("<2I",raw,pos+8)
            if not (end<=sigoff<len(raw) and 0<sigsize<=len(raw)-sigoff):
                return "section-shape"
        if cmd==0x19: # LC_SEGMENT_64
            if size<72:return "command-shape"
            seg,_,_,fileoff,filesize,_,_,nsect,_=struct.unpack_from("<16s4Q4I",raw,pos+8)
            if size!=72+80*nsect or nsect>256:return "command-shape"
            if seg==text:
                text_seen+=1
                if text_seen!=1 or not (0<=fileoff<=len(raw) and 0<filesize<=len(raw)-fileoff):
                    return "section-shape"
            for j in range(nsect):
                q=pos+72+80*j
                sect,declseg,_,count,off,_,_,_,flags,_,_,_=struct.unpack_from("<16s16s2Q8I",raw,q)
                if sect not in (xml,der):continue
                if (seg!=text or declseg!=text or sect in found or flags&0xff
                        or not (end<=off and fileoff<=off<=fileoff+filesize
                                and 0<count<=min(32768,fileoff+filesize-off))):
                    return "section-shape"
                found[sect]=(off,off+count)
        pos+=size
    if pos!=end:return "command-shape"
    if platform!=7:return "platform"
    if sigoff is None or any(b>sigoff for _,b in found.values()):
        return "section-shape"
    if xml not in found:return "xml-missing"
    a,b=found[xml]
    if der in found:
        c,d=found[der]
        if max(a,c)<min(b,d):return "section-shape"
    try:
        value=plistlib.loads(raw[a:b],fmt=plistlib.FMT_XML,dict_type=UniqueDict)
    except Exception:
        return "xml-malformed"
    if type(value) not in (dict,UniqueDict) or value!={GROUP:["group.com.jin.duoreader"]}:
        # Only classify the already-failed predicate, and only for the parsed-empty
        # signed channel. Neither actual keys nor values leave the isolated scope.
        if diagnose_empty_xml:
            if type(value) not in (dict,UniqueDict): return "xml-root"
            if GROUP not in value: return "xml-group-missing"
            groups=value[GROUP]
            if type(groups) is not list or any(type(x) is not str for x in groups):
                return "xml-group-shape"
            if not groups: return "xml-group-empty"
            if len(groups)!=1: return "xml-group-many"
            if groups[0]!="group.com.jin.duoreader": return "xml-group-value"
            # Published iOS Boolean discriminator only; do not treat it as
            # anticipated effective simulator XML or approve any extra field.
            if set(value)!={GROUP,"get-task-allow"}: return "xml-extra-other"
            debug=value["get-task-allow"]
            if debug is True: return "xml-extra-debug-true"
            if debug is False: return "xml-extra-debug-false"
            return "xml-extra-debug-type"
        return "xml-mismatch"
    if der not in found:return "xml-match-der-missing"
    # A DER section present is not semantic comparison, and no Xcode setting is inferred.
    return "xml-match-der-present"

def observe_sim_app(repo,derived,art,claims):
    """Observe only the same verified owned main executable at original rejection."""
    try:
        prior=load(repo,list(PINS)[1])
        owned=load(repo,list(PINS)[4])
        bundle,_,exe=prior.BUNDLES["app"]
        q=art["binaries"]["app"]
        need(q["executable"]==bundle+"/"+exe,"exact app observation path")
        raw=owned.regular(derived/q["executable"],owned.MAX_BINARY,execute=True)
        need(len(raw)==q["binaryBytes"] and sha(raw)==q["binarySHA256"],"app observation is same signed bytes")
        _postmark(_sim_app_claim_observation(raw,claims))
    except Exception:
        _postmark("sim-app-empty-claims-source-unproven" if not claims else "sim-app-claims-source-unproven")


def _expected_lipo(kind,archs,output):
    # Compare strict token forms, allow either lipo ordering only for verified FAT runner.
    expected=archs if kind=="runner" else ("arm64",)
    if expected==("arm64",):return output.strip()==b"arm64"
    return expected==("arm64","x86_64") and output.strip() in (b"arm64 x86_64",b"x86_64 arm64")

def render_builder(raw):
    source=_replace(raw.decode(),(
       ('        signed[kind]=s.signature(kind,bid,b,ent)',
        '        signed[kind]=s.signature(kind,bid,b,ent,inspect_sim_app=(lambda claims:s.observe_sim_app(repo,derived,art,claims)) if kind=="app" else None)'),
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

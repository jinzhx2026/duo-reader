import hashlib,re
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)
def parse(raw):
    lines=raw.splitlines(keepends=True)
    need(len(lines)>2 and lines[0].startswith(b"--- a/") and lines[1].startswith(b"+++ b/") and lines[0][6:]==lines[1][6:],"one same path")
    out=[];i=2
    while i<len(lines):
        h=re.fullmatch(rb"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n",lines[i])
        need(h is not None,"hunk header")
        i+=1;old=[];new=[]
        while i<len(lines) and not lines[i].startswith(b"@@ "):
            ln=lines[i];need(ln[:1] in (b" ",b"+",b"-"),"hunk body")
            if ln[:1] in (b" ",b"-"):old.append(ln[1:])
            if ln[:1] in (b" ",b"+"):new.append(ln[1:])
            i+=1
        need(len(old)==int(h.group(2) or b"1") and len(new)==int(h.group(4) or b"1") and old and new,"hunk counts")
        out.append((int(h.group(1)),int(h.group(3)),old,new))
    return out
def apply(src,patch,reverse=False):
    # Exact unique-context source model, no fuzzy patching or path writes.
    # Exact header offset first, otherwise unique full context; no fuzz or dropped context.
    lines=src.splitlines(keepends=True)
    offset=-1;delta=0
    for old_start,new_start,a,b in parse(patch):
        if reverse:a,b=b,a
        expected=(new_start if reverse else old_start)-1+delta
        if expected>offset and lines[expected:expected+len(a)]==a:k=expected
        else:
            positions=[i for i in range(offset+1,len(lines)-len(a)+1) if lines[i:i+len(a)]==a]
            need(len(positions)==1,"missing or ambiguous exact hunk context")
            k=positions[0]
        need(k>offset,"out-of-order or overlapping exact hunk")
        lines[k:k+len(a)]=b
        offset=k+len(b)-1
        delta+=len(b)-len(a)
    return b"".join(lines)
def cannot(src,patch):
    try:apply(src,patch)
    except ValueError:return True
    return False

REF="0ce7a152aefb7c9ebbeb4419d5a830e1bfd5d7be"
PINS={"shelf":["DuoReader/PersonalShelf.swift","baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89"],"test":["ci/d09-nonempty-cancel-draft/FilesNonemptyCancelTests.swift","53a4faf56a968a9bfb67fc6a908825b75b26c7ffc30ee0d32322f24d8d98efdf"],"owner_picker":["ci/d09-actual-picker-wiring-review/D09_PICKER_WIRING.review.diff","a7e478ab13f0a13040d628a177f97925ca2b8968798fdc25640b5c896f891d4e"],"journal":["ci/d09-nonempty-callback-draft/DELEGATE_OBSERVER.review.diff","5e4b6e95d4c4fd3572b3c1e27e2c082461d2fbdf4c86ebe9459d379cab721b22"],"owner_noraw":["ci/d09-cancel-ack-safety-draft/NO_RAW_ACK.review.diff","010c6ee6a48042bf30bc5a563b5094f629f41ab75c4f730b8204d244716299d9"],"owner_bounded":["ci/d09-cancel-ack-safety-draft/BOUNDED_ACK.review.diff","c43495e894a5e2d833553b8c5e739ad1cf9dc84de03f8cbdb326583aa3c8d7c8"],"owner_session":["ci/d09-cancel-session-ack-draft/SESSION_ONLY.review.diff","cf79410c9bad459b6e722fa69c2632b9b6864a442110633867f872cc0d4c1726"],"root_session":["ci/d09-nonempty-callback-draft/SESSION_WIRING.review.diff","4bb25278b5499052f13d72a7cee1c267243e1f50f6e89d6244ce2727d6290127"],"binding":["ci/d09-controller-binding-review/ControllerBinding.swift","0696bc696f06d9815ed02f561896b5afff08260f4418da5e00f8a90facff31c9"],"library":["DuoReader/LibraryView.swift","34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1"],"ack":["ci/d09-cancel-session-ack-draft/passive_ack.py","15613827ef421c33f4fa1362ee878eadc0d9ac152b2cc677d9d230791ab0bc9a"],"checker":["ci/d09-nonempty-callback-draft/callbacks.py","bfd9f3fd8d579b3fd4b7baf14d8c8640a643627fa25194092164a857e7dbdd8c"],"alias":["ci/d09-txt-same-bytes-alias-draft/FilesSameBytesAliasTests.swift","7f630d5766d4182c12094b71b58aaef3bd4dbadab88b1aceb3b3ece18cc7efe1"],"rejection":["ci/d09-txt-rejection-draft/FilesRejectedTXTTests.swift","c2427693c14eafb053e5d25ce38122b72a9890411a95dabea070643ab9bafb38"],"project":["project.yml","2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82"],"legacy":["ci/d09/d09.py","af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22"]}

def validate(inputs,keys):
    need(set(inputs)==set(keys),"exact audit group paths")
    for k in keys:need(sha(inputs[k])==PINS[k][1],"source pin "+k)
def audit_cancel(inputs):
    keys=("test","owner_noraw","owner_bounded","owner_session","root_session")
    validate(inputs,keys)
    base=inputs["test"]
    raw=apply(base,inputs["owner_noraw"])
    bounded=apply(raw,inputs["owner_bounded"])
    owner=apply(bounded,inputs["owner_session"])
    root=apply(base,inputs["root_session"])
    expect={"NO_RAW":"11ce44a908d599c40330d2142efdb804673480850709e3c910704edbc8fead6c",
      "BOUNDED":"e42aa460da2eec48507ffbf58256816890469de1465f9c615179fc0b4f1bc7e0",
      "OWNER_SESSION":"1e7ce84b296d34b486792e3bdc49d2aaa080d605ccd6420579a6377f5b977cf4",
      "ROOT_SESSION":"33539583f3801e1a9f65d9877cc1df1ad1de97fb66a83200f75963e924647e68"}
    need({k:sha(v) for k,v in zip(expect,(raw,bounded,owner,root))}==expect,"exact candidate postimages")
    need(apply(apply(apply(owner,inputs["owner_session"],True),inputs["owner_bounded"],True),inputs["owner_noraw"],True)==base,"owner reverse")
    need(apply(root,inputs["root_session"],True)==base,"root reverse")
    for before,patch in ((owner,"root_session"),(root,"owner_noraw"),(base,"owner_session"),(bounded,"root_session")):
        need(cannot(before,inputs[patch]),"unexpected overlapping context")
    need(b"checkedACK(ack, nonce: nonce)" in owner and b"try Data(contentsOf: ack)" in root,"reader policy difference")
    need(b"host.debugDescription" not in owner and b"host.debugDescription" in root,"logging policy difference")
    return {"postimages":expect,"inverseRoutes":2,"overlapRefusals":4,"cancellationRunnerPreference":"owner-chain-only-source"}
def audit_picker(inputs):
    keys=("shelf","owner_picker","journal")
    validate(inputs,keys)
    base=inputs["shelf"]
    owner=apply(base,inputs["owner_picker"])
    journal=apply(base,inputs["journal"])
    expect={"OWNER_PICKER":"0f9c0760c49954bd903a12783a60c6a80c1ecc097cf23e9566c02fcb4f938137",
      "JOURNAL":"259d0acc9268716bebb09958e1be783ba25eb6cf7fb5c64f012cedfd2a92c58c"}
    need({"OWNER_PICKER":sha(owner),"JOURNAL":sha(journal)}==expect,"exact separate picker postimages")
    need(apply(owner,inputs["owner_picker"],True)==base and apply(journal,inputs["journal"],True)==base,"separate inverse routes")
    need(cannot(owner,inputs["journal"]) and cannot(journal,inputs["owner_picker"]),"overlapping delegate contexts")
    need(b"D09_TEST_DELEGATE_OBSERVATION" in owner and b"D09_NONEMPTY_SESSION" not in owner,"explicit test-only admission")
    need(b"D09_NONEMPTY_SESSION" in journal and b"D09_TEST_DELEGATE_OBSERVATION" not in journal,"environment-only alternative")
    need(b"_ = d09Binding.observe" in owner and b'"presentation"' not in journal,"missing binding-to-journal data bridge")
    return {"postimages":expect,"inverseRoutes":2,"overlapRefusals":2,"ownerJournalBridge":"UNIMPLEMENTED"}
def audit_picker_controls(inputs):
    validate(inputs,("binding","library","project"))
    need(b"let expected: [Kind] = [.selected, .cancelled, .cancelled]" in inputs["binding"],"exact cancellation-only controller guard")
    need(inputs["library"].count(b"ShelfDocumentPicker { urls in")==1 and b"d09ExplicitBinding" not in inputs["library"],"default LibraryView call does not inject")
    need(b"D09_TEST_DELEGATE_OBSERVATION" not in inputs["project"] and b"D09ControllerBinding" not in inputs["project"],"no selected diagnostic build injection")
    return {"nativeInjection":"UNIMPLEMENTED","guardKinds":"selected-cancelled-cancelled-only"}
def audit_protocol(inputs):
    keys=("alias","rejection","ack","checker","legacy","owner_noraw","owner_bounded","owner_session")
    validate(inputs,keys)
    for case,last,session in (("alias",b"duplicate",b"D09_ALIAS_SESSION"),("rejection",b"rejected",b"D09_REJECT_SESSION")):
        src=inputs[case]
        need(session in src and b'D09_NONEMPTY_SESSION' not in src,"separate session")
        need(b'stage + ".request"' in src and b'stage + ".ack"' in src,"different request/ack shape")
        need(all(b'try checkpoint("' + stage + b'"' in src for stage in (b"first-import",b"baseline",last,b"settled")),"distinct route")
        need(b"Data(contentsOf: ack)" in src and b"host.debugDescription" in src,"unported bounded reader/no-raw prerequisite")
        need(all(cannot(src,inputs[p]) for p in ("owner_noraw","owner_bounded","owner_session")),"no direct safety patch reuse")
    ack=inputs["ack"];checker=inputs["checker"];old=inputs["legacy"]
    need(b'ORDER=("baseline","cancel-1","cancel-2","settled")' in ack and b'EVENTS=("picked","cancelled","cancelled","none")' in ack,"ACK exact cancellation protocol")
    need(b'KIND=("selected","cancelled","cancelled")' in checker and b"len(rows)==4" in checker and b"terminal_log==prior_log" in checker,"journal replay is final full contract, not prefix")
    need(b'd09-selected' in old and b'd09-cancel-count' in old,"legacy collapsed markers")
    return {"overlapRefusals":6,"nonemptyACK":"separate synthetic publication model","aliasesAndRejections":"separate case reader/observer/host adapters missing","preAckPrefix":"UNIMPLEMENTED"}
def main(repo):
    import subprocess,json
    guts={}
    for key,(path,digest) in PINS.items():
        raw=subprocess.check_output(["git","--no-replace-objects","-C",str(repo),"show",REF+":"+path],timeout=30)
        need(sha(raw)==digest,"source pin "+key);guts[key]=raw
    def group(f,keys):return f({k:guts[k] for k in keys})
    result={
      "cancellation":group(audit_cancel,("test","owner_noraw","owner_bounded","owner_session","root_session")),
      "picker":group(audit_picker,("shelf","owner_picker","journal")),
      "pickerControls":group(audit_picker_controls,("binding","library","project")),
      "protocol":group(audit_protocol,("alias","rejection","ack","checker","legacy","owner_noraw","owner_bounded","owner_session")),
      "scope":"source-map-only","hostIdentityProven":False,"nativeAccepted":False}
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__":
    import sys
    main(sys.argv[1])

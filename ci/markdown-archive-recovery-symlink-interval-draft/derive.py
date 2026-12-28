"""Test-only precise final symlink interval refinement; no product change."""
import hashlib,types
OWNER_SHA='dbbaa02c2feefc14167493aead3daf8661d17f7e8bf88ac57a3214438e043029'
OWNER_FIXTURE='c4bf7008a0a8fbe3cfb36482d1a313b4f09a6c2a4dbaf04e0b4cf27882ec856e'
ORIGINAL='012cb73121e47b3ec7dab0beb1f252c9dd8c8dd4bbe8a6a637abef26820b857b'
POST='8df45adb8e9a9c040262074fc6fea28756c67015b6fdd922f51ac56574ba8565'
OWNER="\"\"\"Fixed synthetic Markdown fixture milestones only, no native launch.\"\"\"\nfrom hashlib import sha256\n\nPIN=\"012cb73121e47b3ec7dab0beb1f252c9dd8c8dd4bbe8a6a637abef26820b857b\"\nSUCCESS=b\"MARKDOWN_ARCHIVE_RECOVERY_ADMISSION_ONLY_OK\\n\"\nNAMES=(\"entry\",\"root-ready\",\"initial-admission\",\"matching-input\",\n       \"changed-rejected\",\"restored\",\"bad-bytes-rejected\",\"names-rejected\",\"symlink-rejected\")\n# Inject statements, never replace or delete original assertion/action bytes.\nANCHORS=(\n (\"    static func main() throws {\\n\", \"\\n\", \"entry\"),\n (\"        defer { try? fm.removeItem(at: root) }\\n\", \"\\n\", \"root-ready\"),\n (\"        // Same archived winner for manual restore and a known exact TXT input.\\n\", \"\\n\", \"initial-admission\"),\n (\"        try changed.write(to: md)\\n\", \"\\n\", \"matching-input\"),\n (\"        precondition(archiveAfterFailure == changed && incomingAfterFailure == original)\\n\", \"\\n\", \"changed-rejected\"),\n (\"        for invalid in [Data([0xc0, 0xaf]), Data([0x41, 0, 0x42])] {\\n\", \"\\n\", \"restored\"),\n (\"        var readCount = 0\\n\", \"\\n\", \"bad-bytes-rejected\"),\n (\"        try fm.removeItem(at: md)\\n\", \"\\n\", \"names-rejected\"),\n ('        print(\"MARKDOWN_ARCHIVE_RECOVERY_ADMISSION_ONLY_OK\")\\n', \"\\n\", \"symlink-rejected\"),\n)\ndef marker(name):\n    if name not in NAMES: raise ValueError(\"fixed synthetic milestone\")\n    return (\"MD_FIXTURE \"+name+\"\\n\").encode()\ndef derive(raw):\n    if sha256(raw).hexdigest()!=PIN: raise ValueError(\"exact fixture pin\")\n    old=raw.decode();new=old;changes=[]\n    for i,(anchor,_,name) in enumerate(ANCHORS):\n        if new.count(anchor)!=1: raise ValueError(\"exact fixture source anchor\")\n        line='        FileHandle.standardOutput.write(Data(\"MD_FIXTURE '+name+'\\\\n\".utf8))\\n'\n        replacement=anchor+line if i<=1 or name==\"changed-rejected\" else line+anchor\n        new=new.replace(anchor,replacement,1);changes.append((anchor,replacement))\n    reverted=new\n    for a,b in reversed(changes): reverted=reverted.replace(b,a,1)\n    if reverted!=old: raise ValueError(\"fixture original bytes changed\")\n    return new.encode()\ndef classify(returncode,on_time,stdout,stderr):\n    \"\"\"Private inputs; only canonical fixed stage/enum values leave this layer.\"\"\"\n    if (type(returncode) is not int or type(on_time) is not bool\n            or type(stdout) is not bytes or type(stderr) is not bytes):\n        return \"invalid-observation\",\"none\"\n    if len(stdout)>1024: return \"fixture-output-unrecognized\",\"none\"\n    exact=[marker(n) for n in NAMES]\n    rows=stdout.splitlines(keepends=True)\n    if len(rows)>len(exact)+1: return \"fixture-output-unrecognized\",\"none\"\n    if rows==exact+[SUCCESS]:\n        prefix=exact\n    elif rows==exact[:len(rows)]:\n        prefix=rows\n    else:\n        return \"fixture-output-unrecognized\",\"none\"\n    last=NAMES[len(prefix)-1] if prefix else \"none\"\n    if not on_time: return \"window-late\",last\n    if returncode<0: return \"signal\",last\n    if returncode>0: return \"exit-nonzero\",last\n    if rows!=exact+[SUCCESS] or stderr: return \"fixture-check-blocked\",last\n    return \"success\",last\n"
SUCCESS=b'MARKDOWN_ARCHIVE_RECOVERY_ADMISSION_ONLY_OK\n'
NAMES=('entry','root-ready','initial-admission','matching-input','changed-rejected',
       'restored','bad-bytes-rejected','names-rejected','symlink-removed',
       'symlink-created','symlink-rejected')
UNEXPECTED=b'MD_FIXTURE unexpected-admission\n'
REJECT_CONTEXTS={'matching-input','restored','bad-bytes-rejected','symlink-created'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def marker(name):
    need(name in NAMES,'fixed milestone')
    return ('MD_FIXTURE '+name+'\n').encode()
def owner_fixture(raw):
    need(sha(raw)==ORIGINAL and sha(OWNER.encode())==OWNER_SHA,'exact source inputs')
    m=types.ModuleType('prior_milestone');exec(compile(OWNER,'prior_milestone.py','exec'),m.__dict__)
    out=m.derive(raw);need(sha(out)==OWNER_FIXTURE,'exact prior fixture')
    return out
def derive(raw):
    old=owner_fixture(raw).decode()
    edits=(
        ('        do { try action(); preconditionFailure("unexpected archive admission") }\n',
         '        do { try action(); FileHandle.standardOutput.write(Data("MD_FIXTURE unexpected-admission\\n".utf8)); preconditionFailure("unexpected archive admission") }\n'),
        ('        try fm.removeItem(at: md)\n',
         '        try fm.removeItem(at: md)\n        FileHandle.standardOutput.write(Data("MD_FIXTURE symlink-removed\\n".utf8))\n'),
        ('        try fm.createSymbolicLink(at: md, withDestinationURL: incoming)\n',
         '        try fm.createSymbolicLink(at: md, withDestinationURL: incoming)\n        FileHandle.standardOutput.write(Data("MD_FIXTURE symlink-created\\n".utf8))\n'))
    new=old
    for a,b in edits:
        need(new.count(a)==1,'unique exact source anchor');new=new.replace(a,b,1)
    reverse=new
    for a,b in reversed(edits):
        need(reverse.count(b)==1,'unique exact inverse source anchor');reverse=reverse.replace(b,a,1)
    need(reverse==old,'only failure-only and two completion writes added')
    out=new.encode();need(sha(out)==POST,'exact refined fixture postimage');return out
def classify(returncode,on_time,stdout,stderr):
    # Fixed-only observation. Never expose raw exit status, output, or error.
    if (type(returncode) is not int or type(on_time) is not bool
            or type(stdout) is not bytes or type(stderr) is not bytes):
        return 'invalid-observation','none'
    if len(stdout)>1024:return 'fixture-output-unrecognized','none'
    exact=[marker(n) for n in NAMES];rows=stdout.splitlines(keepends=True)
    unexpected=bool(rows and rows[-1]==UNEXPECTED)
    if unexpected:
        prefix=rows[:-1]
        if not prefix or prefix!=exact[:len(prefix)] or len(prefix)>len(exact):
            return 'fixture-output-unrecognized','none'
        last=NAMES[len(prefix)-1]
        if last not in REJECT_CONTEXTS:return 'fixture-output-unrecognized','none'
        # The action returned normally, not an inferred crash reason. A marker
        # with zero status must never be accepted as a successful fixture.
        if not on_time:return 'window-late',last
        if returncode!=0:return 'unexpected-admission',last
        return 'fixture-check-blocked',last
    if rows==exact+[SUCCESS]:prefix=exact
    elif len(rows)<=len(exact) and rows==exact[:len(rows)]:prefix=rows
    else:return 'fixture-output-unrecognized','none'
    last=NAMES[len(prefix)-1] if prefix else 'none'
    if not on_time:return 'window-late',last
    if returncode<0:return 'signal',last
    if returncode>0:return 'exit-nonzero',last
    if rows!=exact+[SUCCESS] or stderr:return 'fixture-check-blocked',last
    return 'success',last

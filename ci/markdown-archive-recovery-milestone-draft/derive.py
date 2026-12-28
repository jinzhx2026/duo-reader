"""Fixed synthetic Markdown fixture milestones only, no native launch."""
from hashlib import sha256

PIN="012cb73121e47b3ec7dab0beb1f252c9dd8c8dd4bbe8a6a637abef26820b857b"
SUCCESS=b"MARKDOWN_ARCHIVE_RECOVERY_ADMISSION_ONLY_OK\n"
NAMES=("entry","root-ready","initial-admission","matching-input",
       "changed-rejected","restored","bad-bytes-rejected","names-rejected","symlink-rejected")
# Inject statements, never replace or delete original assertion/action bytes.
ANCHORS=(
 ("    static func main() throws {\n", "\n", "entry"),
 ("        defer { try? fm.removeItem(at: root) }\n", "\n", "root-ready"),
 ("        // Same archived winner for manual restore and a known exact TXT input.\n", "\n", "initial-admission"),
 ("        try changed.write(to: md)\n", "\n", "matching-input"),
 ("        precondition(archiveAfterFailure == changed && incomingAfterFailure == original)\n", "\n", "changed-rejected"),
 ("        for invalid in [Data([0xc0, 0xaf]), Data([0x41, 0, 0x42])] {\n", "\n", "restored"),
 ("        var readCount = 0\n", "\n", "bad-bytes-rejected"),
 ("        try fm.removeItem(at: md)\n", "\n", "names-rejected"),
 ('        print("MARKDOWN_ARCHIVE_RECOVERY_ADMISSION_ONLY_OK")\n', "\n", "symlink-rejected"),
)
def marker(name):
    if name not in NAMES: raise ValueError("fixed synthetic milestone")
    return ("MD_FIXTURE "+name+"\n").encode()
def derive(raw):
    if sha256(raw).hexdigest()!=PIN: raise ValueError("exact fixture pin")
    old=raw.decode();new=old;changes=[]
    for i,(anchor,_,name) in enumerate(ANCHORS):
        if new.count(anchor)!=1: raise ValueError("exact fixture source anchor")
        line='        FileHandle.standardOutput.write(Data("MD_FIXTURE '+name+'\\n".utf8))\n'
        replacement=anchor+line if i<=1 or name=="changed-rejected" else line+anchor
        new=new.replace(anchor,replacement,1);changes.append((anchor,replacement))
    reverted=new
    for a,b in reversed(changes): reverted=reverted.replace(b,a,1)
    if reverted!=old: raise ValueError("fixture original bytes changed")
    return new.encode()
def classify(returncode,on_time,stdout,stderr):
    """Private inputs; only canonical fixed stage/enum values leave this layer."""
    if (type(returncode) is not int or type(on_time) is not bool
            or type(stdout) is not bytes or type(stderr) is not bytes):
        return "invalid-observation","none"
    if len(stdout)>1024: return "fixture-output-unrecognized","none"
    exact=[marker(n) for n in NAMES]
    rows=stdout.splitlines(keepends=True)
    if len(rows)>len(exact)+1: return "fixture-output-unrecognized","none"
    if rows==exact+[SUCCESS]:
        prefix=exact
    elif rows==exact[:len(rows)]:
        prefix=rows
    else:
        return "fixture-output-unrecognized","none"
    last=NAMES[len(prefix)-1] if prefix else "none"
    if not on_time: return "window-late",last
    if returncode<0: return "signal",last
    if returncode>0: return "exit-nonzero",last
    if rows!=exact+[SUCCESS] or stderr: return "fixture-check-blocked",last
    return "success",last

from hashlib import sha256
from pathlib import Path

PIN='d33c4229117016847bf179125a92c023a6b6237e08c689a15880693b3cdba7a9'
GUARD='    s.need(str(dev) in (str(DEV),"/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer") and sdk==str(dev/"Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk"),"exact simulator SDK")'
NEW='''    s.need(str(dev) in (str(DEV),"/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer") and _status_sdk_alias(DEV,dev,sdk),"exact simulator SDK")'''
def _status_sdk_alias(lexical, physical, observed):
    rel=Path("Platforms/iPhoneSimulator.platform/Developer/SDKs")
    names=("iPhoneSimulator.sdk","iPhoneSimulator27.3.sdk")
    heads=(lexical/rel,physical/rel)
    if type(observed) is not str or observed not in {str(h/n) for h in heads for n in names}:
        return False
    try:
        sdk_root=physical/rel
        if sdk_root.resolve(strict=True)!=sdk_root:
            return False
        official=sdk_root/names[0]
        chosen=Path(observed)
        resolved=official.resolve(strict=True)
        if resolved.parent!=sdk_root or resolved.name not in names or not resolved.is_dir():
            return False
        for entry in (official,chosen):
            if entry.is_symlink():
                target=entry.readlink()
                approved={Path(resolved.name),resolved,lexical/rel/resolved.name}
                if target not in approved:
                    return False
                if (entry.parent/target if not target.is_absolute() else target).is_symlink():
                    return False
        return chosen.resolve(strict=True)==resolved
    except (OSError,RuntimeError,ValueError):
        return False

def render(raw):
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("builder pin mismatch")
    text=raw.decode("utf8")
    if text.count(GUARD)!=1:
        raise ValueError("unique exact SDK guard required")
    import inspect
    text=text.replace(GUARD,NEW)
    for a,b in (("    def call(label):\n","    def call(label):\n        _mark(_family(label))\n"),
             ('    call("build")\n','    call("build")\n    _mark("post-sign")\n')):
        if text.count(a)!=1: raise ValueError("nested source anchor")
        text=text.replace(a,b,1)
    return (text+"\n"+inspect.getsource(_status_sdk_alias)).encode()

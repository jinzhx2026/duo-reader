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
        chosen=Path(observed)
        expected=sdk_root/names[1]
        if not chosen.resolve(strict=True).is_dir() or sdk_root.resolve(strict=True)!=sdk_root:
            return False
        if chosen.is_symlink() and Path(chosen.readlink()) not in (Path(names[1]),expected):
            return False
        return expected.resolve(strict=True)==expected and chosen.resolve(strict=True)==expected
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

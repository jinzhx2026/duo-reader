"""Inert launcher primitive; no Apple entry point is enabled."""
import hashlib, os, re, selectors, stat, subprocess, sys, time
from pathlib import Path

BLOCK=b"DUO_P0_SIGNED_LOCAL_ONLY blocked unmeasured\n"
STAGE=rb"(?:signed-build-complete (?:[0-9]|[1-5][0-9]|60)m|blocked (?:(?:[0-9]|[1-5][0-9]|60)m|unmeasured))"
LINE=re.compile(rb"DUO_P0_SIGNED_LOCAL_ONLY "+STAGE+rb"\n")
NESTED=re.compile(rb"DUO_P0_SIGNED_LOCAL_ONLY blocked (?:(?:[0-9]|[1-5][0-9]|60)m|unmeasured)\nDUO_P0_SIGNED_WORKER (?:python-bootstrap|support|owned-source|workspace|builder-admission|xcode-version|sdk-path|sdk-version|swift-version|metal|metal-probe|metal-unknown|metal-reserve|metal-install|metal-reprobe|metal-compile|metal-link|generator|generator-extract|generator-archive|generator-layout|generator-binary|generator-version|generator-command|generator-drift|generator-audit|build|post-sign|builder-unclassified|post-generated|post-filelists|post-inventory|post-bundles|post-plan|post-thin|post-final|sig-(?:arch|verify|display|entitlements)-(?:app|share|runner|xctest)(?:-(?:deadline|timeout|stream|status|reap|exec|unknown))?|sig-(?:identity|claims)-(?:app|share|runner|xctest)|thin-(?:info|identity|read|read-unsafe|read-mode|read-changed|read-io|integrity|header|fat32|fat64|magic|cpu-x86|cpu-other|kind-exec|kind-bundle|kind-dylib|kind-other)-(?:app|share|runner|xctest)|runner-fat-(?:table(?:-(?:shape|count-zero|count-one|count-other|cpu-duplicate|cpu-other|subtype-arm64e|subtype-arm64v8|subtype-x86haswell|subtype-flags|subtype-other|offset|size|align-exponent|align-offset))?|slice|overlap|padding)|runner-fat-single-(?:shape|bounds|align|cpu-other|subtype-other|subtype-flags|header|arm64-platform-shape|arm64-platform-none|arm64-platform-other|arm64-iossim|arm64v8|arm64e|x86-all|x86haswell)|sig-app-claims-(?:bounds|plist|duplicate|root|keys|values|debug-both|empty|group-missing|group-shape|group-value)|sim-app-claims-(?:debug-empty|debug-other|header|command-shape|platform|section-shape|xml-missing|xml-malformed|xml-mismatch|xml-match-der-missing|xml-match-der-present|source-unproven)|sim-app-empty-claims-(?:header|command-shape|platform|section-shape|xml-missing|xml-malformed|xml-mismatch|xml-match-der-missing|xml-match-der-present|source-unproven|xml-root|xml-group-missing|xml-group-shape|xml-group-empty|xml-group-many|xml-group-value|xml-group-extra|xml-extra-debug-true|xml-extra-debug-false|xml-extra-debug-type|xml-extra-other)|runner-x86-(?:display|entitlements|identity|claims))=blocked\n")

def launch(root, source, digest, end, *, reap_seconds=2):
    """Trusted caller supplies pinned self-contained bytes and private root.
    Returned line and owned direct-child reaped flag; no descendant assertion.
    """
    child=None; reaped=False; out=bytearray(); ok=False
    try:
        if type(source) is not bytes or len(source)>65536 or hashlib.sha256(source).hexdigest()!=digest:
            return BLOCK,False
        root=Path(root)
        st=root.lstat()
        if root.resolve(strict=True)!=root or not stat.S_ISDIR(st.st_mode) or stat.S_IMODE(st.st_mode)!=0o700 or st.st_uid!=os.getuid():
            return BLOCK,False
        if end-time.monotonic()<=reap_seconds: return BLOCK,False
        env=dict(PATH="/usr/bin:/bin",HOME=str(root),TMPDIR=str(root),LANG="C")
        child=subprocess.Popen((sys.executable,"-I","-B","-c",source.decode("utf-8","strict")),
             cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True)
        with selectors.DefaultSelector() as watch:
            for channel in (child.stdout,child.stderr):
                os.set_blocking(channel.fileno(),False)
                watch.register(channel,selectors.EVENT_READ)
            while watch.get_map():
                left=end-reap_seconds-time.monotonic()
                if left<=0: raise TimeoutError
                for key,_ in watch.select(left):
                    try: data=os.read(key.fd,129)
                    except BlockingIOError: continue
                    if not data: watch.unregister(key.fileobj);continue
                    if key.fileobj is child.stderr or len(out)+len(data)>128:
                        raise ValueError("fixed local output limit")
                    out.extend(data)
        left=end-reap_seconds-time.monotonic()
        if left<=0: raise TimeoutError
        ok=(child.wait(timeout=left)==0 and (LINE.fullmatch(out) is not None or NESTED.fullmatch(out) is not None)
            and time.monotonic()<end-reap_seconds)
    except (OSError, ValueError, TimeoutError, subprocess.SubprocessError):
        pass
    finally:
        if child is not None:
            try:
                if child.poll() is None: child.kill()
                left=min(reap_seconds,end-time.monotonic())
                if left>0:
                    child.wait(timeout=left);reaped=True
                elif child.poll() is not None:
                    reaped=True
            except (OSError,subprocess.SubprocessError):
                reaped=False
            finally:
                child.stdout.close();child.stderr.close()
    return (bytes(out) if ok and reaped else BLOCK),reaped

"""Dormant A03 outer envelope eligibility only, no decryption or key handling.
Concatenate after exact a03_plaintext.py for review fixture; no real receiver CLI.
"""
import stat, zipfile

OUTER_MEMBER = "object.age"
AGE_PREFIX = b"age-encryption.org/v1\n-> X25519"

def hash_bounded(stream, bound, target=None):
    digest=hashlib.sha256(); count=0
    while True:
        chunk=stream.read(1024**2)
        need(type(chunk) is bytes)
        if not chunk: break
        count+=len(chunk); need(count<=bound)
        digest.update(chunk)
        if target is not None:
            need(target.write(chunk)==len(chunk))
    return count,digest.hexdigest()

def validate_outer(expected):
    need(type(expected) is dict and set(expected)=={"identity","zipBytes","zipSHA256",
        "cipherBytes","cipherSHA256","member"})
    validate_expected(expected["identity"])
    need(expected["member"]==OUTER_MEMBER)
    need(type(expected["zipBytes"]) is int and 0<expected["zipBytes"]<=MAX+1024**2)
    need(type(expected["cipherBytes"]) is int and len(AGE_PREFIX)<expected["cipherBytes"]<=MAX)
    need(sha(expected["zipSHA256"],64) and sha(expected["cipherSHA256"],64))

def check_outer(source, cipher, expected):
    # Caller owns distinct anonymous seekable streams, not filenames. No public bytes.
    validate_outer(expected)
    need(source is not cipher)
    cipher.seek(0); cipher.truncate(0)
    try:
        source.seek(0)
        need(hash_bounded(source, MAX+1024**2)==(expected["zipBytes"],expected["zipSHA256"]))
        source.seek(0)
        with zipfile.ZipFile(source) as archive:
            entries=archive.infolist()
            need(len(entries)==1)
            info=entries[0]; mode=info.external_attr>>16
            need(info.filename==OUTER_MEMBER and info.orig_filename==OUTER_MEMBER
                 and not info.is_dir() and stat.S_IFMT(mode) in (0,stat.S_IFREG)
                 and not (info.flag_bits&1) and info.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
                 and info.file_size==expected["cipherBytes"])
            with archive.open(info) as member:
                need(hash_bounded(member, MAX, cipher)==(expected["cipherBytes"],expected["cipherSHA256"]))
        cipher.seek(0)
        need(cipher.read(len(AGE_PREFIX))==AGE_PREFIX)
        cipher.seek(0)
    except (Rejected,zipfile.BadZipFile,NotImplementedError,OverflowError,EOFError,RuntimeError,OSError,ValueError):
        # On reject, erase partial anonymous ciphertext; caller still closes both streams.
        cipher.seek(0); cipher.truncate(0)
        raise Rejected("A03 outer rejected") from None
    # Prefix merely identifies candidate format; no authentication claimed.
    return "outer-bytes-eligible-unauthed"

#!/usr/bin/env python3
"""Linux-only, synthetic POSIX regression for frozen D07 inner fetch candidate.
No Swift/Foundation, network, app or user paths. lstat-to-unlink/rename remains
TOCTOU; no proof against simultaneous foreign modification or parent races.
"""
import argparse
import ctypes
import errno
import fcntl
import hashlib
import os
import stat
import sys
import tempfile
from pathlib import Path

COMBINED_PRE = "44f935ea42dae7f4076f14d0bed0731ee40c9a457a7d1ef4e33a71ec1603f63d"
COMBINED_POST = "b6d69d32cd285a5495214d2c8a9b91e447305f2a2194e2d85d07853e4a94f1a6"
PINS = {
    "verify.py": "7ac1d0c38c6f9723de1ec998a8d5a401c2e4698b93ec1ba1cde2d3e8c4db6d2a",
    "old1.swift.txt": "992274e3b00ddb4a91876132dab032022a7ed961528c9f9aad8f7ef11ae583af",
    "new1.swift.txt": "c5a5fb5b2433399688cdcac07240991658be7845f83d05c759b00eb33691e538",
    "old2.swift.txt": "ec06d50be021ca67396f1f04ffa5b8f5bb28003faee8484db6ecbf03320f8958",
    "new2.swift.txt": "2369fced3e0cde9ce616b60048231303fd8f4f128c552cf0228156850de9eb49",
}
FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
SENTINEL = b"synthetic sibling sentinel"
PAYLOAD = b"PK\x03\x04" + (b"synthetic-transfer-" * 8192)
def need(value, why):
    if not value:
        raise AssertionError(why)
def read_pins(root):
    for name, digest in PINS.items():
        raw = (root / name).read_bytes()
        need(hashlib.sha256(raw).hexdigest() == digest, "candidate source pin " + name)
    verify = (root / "verify.py").read_text()
    need(COMBINED_PRE in verify and COMBINED_POST in verify, "candidate composition pins")
def key(st):
    return st.st_dev, st.st_ino
def owned(path, owner):
    st = os.fstat(owner)
    try: leaf = path.lstat()
    except FileNotFoundError: return False
    return stat.S_ISREG(st.st_mode) and stat.S_ISREG(leaf.st_mode) and key(st) == key(leaf)
def close_exact(fd):
    os.close(fd)
    try: os.fstat(fd)
    except OSError as e:
        need(e.errno == errno.EBADF, "descriptor closure")
    else: raise AssertionError("descriptor still open")
def open_exact(path):
    owner = os.open(path, FLAGS, 0o600)
    try:
        st = os.fstat(owner)
        need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o600, "owner regular mode")
        need(owned(path, owner) and not os.get_inheritable(owner), "owner identity/CLOEXEC")
    except BaseException:
        close_exact(owner)
        raise
    return owner
def snapshot(path):
    st = path.lstat()
    if stat.S_ISLNK(st.st_mode): body = os.readlink(path)
    elif stat.S_ISDIR(st.st_mode): body = sorted((x.name, x.read_bytes()) for x in path.iterdir())
    else: body = path.read_bytes()
    return key(st), stat.S_IFMT(st.st_mode), body
def make_leaf(path, kind, sentinel):
    if kind == "file": path.write_bytes(b"unowned regular")
    elif kind == "directory":
        path.mkdir(); (path / "child").write_bytes(b"unowned child")
    elif kind == "symlink": path.symlink_to(sentinel)
    else: raise AssertionError(kind)
def cleanup(path, owner):
    if owned(path, owner):
        os.unlink(path); return True
    return False
def collision(root, kind, sentinel):
    p = root / ("collision-" + kind)
    make_leaf(p, kind, sentinel)
    before = snapshot(p)
    try:
        fd = os.open(p, FLAGS, 0o600)
    except OSError as e:
        need(e.errno == errno.EEXIST, "exclusive collision errno")
    else:
        close_exact(fd); raise AssertionError("exclusive collision opened")
    need(snapshot(p) == before and sentinel.read_bytes() == SENTINEL, "collision untouched")
def write_and_close_writer(owner, path):
    writer = fcntl.fcntl(owner, fcntl.F_DUPFD_CLOEXEC, 0)
    try:
        need(writer != owner and not os.get_inheritable(writer), "writer CLOEXEC/dup distinct")
        need(key(os.fstat(writer)) == key(os.fstat(owner)), "writer/owner same inode")
        for i in range(0,len(PAYLOAD),65536):
            chunk = PAYLOAD[i:i+65536]
            need(os.write(writer, chunk) == len(chunk), "actual chunk write")
        # Duplicated descriptors share one open-file offset.
        need(os.lseek(owner,0,os.SEEK_CUR) == len(PAYLOAD), "shared open description")
    finally: close_exact(writer)
    need(owned(path, owner) and path.read_bytes() == PAYLOAD, "owner survives writer close/bytes")
def replace_case(root, kind, sentinel):
    p, displaced = root / ("replace-" + kind), root / ("displaced-" + kind)
    owner = open_exact(p)
    try:
        write_and_close_writer(owner, p)
        os.rename(p, displaced) # controlled replacement only in owned synthetic directory
        make_leaf(p, kind, sentinel)
        before = snapshot(p)
        need(not owned(p, owner) and owned(displaced, owner), "actual identity mismatch")
        need(not cleanup(p, owner) and snapshot(p) == before, "replacement untouched")
        if kind == "directory":
            try: os.unlink(p)
            except OSError as e: need(e.errno in (errno.EISDIR, errno.EPERM), "leaf unlink rejected directory")
            else: raise AssertionError("unlink removed directory")
            need(snapshot(p) == before, "directory child survived leaf unlink")
        need(sentinel.read_bytes() == SENTINEL and displaced.read_bytes() == PAYLOAD, "unrelated/original bytes")
    finally: close_exact(owner)
def no_replace_api():
    # This is specifically Linux libc renameat2, NOT FileManager.moveItem.
    libc = ctypes.CDLL(None, use_errno=True)
    if not hasattr(libc, "renameat2"):
        raise RuntimeError("Linux renameat2 unavailable; do not substitute or count as pass")
    fn = libc.renameat2
    fn.argtypes = [ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
    fn.restype = ctypes.c_int
    def move(src,dst):
        rc = fn(-100,os.fsencode(src),-100,os.fsencode(dst),1)
        if rc: raise OSError(ctypes.get_errno(),"Linux renameat2 RENAME_NOREPLACE")
    return move
def destination_case(root, kind, sentinel, move):
    src,dst=root/("src-"+kind),root/("dst-"+kind)
    owner=open_exact(src)
    try:
        write_and_close_writer(owner,src)
        make_leaf(dst,kind,sentinel);before=snapshot(dst)
        try: move(src,dst)
        except OSError as e: need(e.errno == errno.EEXIST, "Linux no-replace collision errno")
        else: raise AssertionError("Linux no-replace overwrote destination")
        need(owned(src,owner) and snapshot(dst)==before and src.read_bytes()==PAYLOAD,"source and destination untouched")
        need(cleanup(src,owner) and not src.exists() and snapshot(dst)==before,"owned leaf cleanup")
    finally: close_exact(owner)
def move_success(root, move, sentinel):
    src,dst=root/"src-success",root/"dst-success"
    owner=open_exact(src)
    try:
        write_and_close_writer(owner,src)
        move(src,dst)
        need(not os.path.lexists(src) and owned(dst,owner) and dst.read_bytes()==PAYLOAD,"Linux actual move success")
        # Successful move means cleanup is disabled; a new leaf is not ours.
        src.write_bytes(b"newly created independent leaf")
        before=snapshot(src)
        need(not owned(src,owner) and not cleanup(src,owner) and snapshot(src)==before,"success/recreated source preserved")
        need(sentinel.read_bytes()==SENTINEL,"sibling preserved")
    finally: close_exact(owner)
def main(pins):
    need(sys.platform.startswith("linux"), "Linux only; no portability claim")
    read_pins(pins)
    before_fds=len(os.listdir("/proc/self/fd"))
    old_umask=os.umask(0o077)
    try:
        with tempfile.TemporaryDirectory(prefix="d07-posix-",dir="/tmp") as d:
            root=Path(d)
            need(stat.S_IMODE(root.stat().st_mode)==0o700,"owned private scratch")
            sentinel=root/"sentinel";sentinel.write_bytes(SENTINEL)
            for kind in ("file","directory","symlink"):
                collision(root,kind,sentinel); print("PASS exclusive collision",kind)
            for kind in ("file","directory","symlink"):
                replace_case(root,kind,sentinel); print("PASS replacement mismatch",kind)
            leaf=root/"owned-failure"
            owner=open_exact(leaf)
            try:
                write_and_close_writer(owner,leaf)
                need(cleanup(leaf,owner) and not os.path.lexists(leaf),"owned regular leaf unlink")
                need(os.fstat(owner).st_nlink==0,"owner stays attached after unlink")
            finally: close_exact(owner)
            print("PASS owned regular cleanup and owner descriptor")
            move=no_replace_api()
            for kind in ("file","directory","symlink"):
                destination_case(root,kind,sentinel,move); print("PASS Linux no-replace collision",kind)
            move_success(root,move,sentinel); print("PASS Linux move success/recreated leaf")
            need(sentinel.read_bytes()==SENTINEL,"global sibling sentinel")
        need(not os.path.lexists(d),"only synthetic test root cleaned")
    finally: os.umask(old_umask)
    need(len(os.listdir("/proc/self/fd"))==before_fds,"no descriptor count drift")
    print("PASS all descriptors closed and temporary root removed")
    print("D07_LINUX_POSIX_SYNTHETIC_12_CHECKS_OK; NO SWIFT FOUNDATION APP NETWORK OR RACE GUARANTEE")
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pins",type=Path,required=True)
    main(parser.parse_args().pins)

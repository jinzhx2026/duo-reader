"""Synthetic-only process ownership admission fixture, version 2."""
import math, os, re, select, signal, socket, subprocess, sys, time
from pathlib import Path

HERE = str(Path(__file__).resolve())
MODES = frozenset(("term-hold", "leader-exit", "bad-token", "silent", "natural"))

def supported():
    return sys.platform in ("linux", "darwin") and all(hasattr(os, name) for name in
        ("waitid", "P_PID", "WEXITED", "WNOHANG", "WNOWAIT", "killpg", "getpgid", "getsid"))

def live_owned(child, expected):
    if not supported() or expected <= 1 or child.pid != expected:
        return False
    try:
        ended = os.waitid(os.P_PID, expected, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        return ended is None and os.getpgid(expected) == expected and os.getsid(expected) == expected
    except (OSError, NotImplementedError):
        return False

def send_owned(child, expected, sig):
    if not live_owned(child, expected):
        return False
    try:
        os.killpg(expected, sig)
        return True
    except OSError:
        return False

def line(sock, until, cap=96):
    out = bytearray()
    while len(out) < cap:
        remain = until - time.monotonic()
        if remain <= 0 or not select.select([sock], [], [], remain)[0]:
            return None
        byte = sock.recv(1)
        if not byte:
            return None
        out += byte
        if byte == b"\n":
            return bytes(out)
    return None

def exited(child, until):
    try:
        return child.wait(timeout=max(0, until-time.monotonic()))
    except subprocess.TimeoutExpired:
        return None

def eof(fd, until):
    return bool(select.select([fd], [], [], max(0, until-time.monotonic()))[0]) and os.read(fd,1) == b""

def run(mode, budget=3.0):
    if mode not in MODES or not math.isfinite(budget) or not 1.0 <= budget <= 5.0:
        raise ValueError("fixed fixture mode and bounded host-only budget required")
    if not supported():
        return ("unsupported", None, False)
    begin = time.monotonic()
    end = begin + budget
    parent, control = socket.socketpair()
    pipe_r, pipe_w = os.pipe()
    nonce = os.urandom(16).hex().encode()
    child = None
    status = "unknown"
    rc = None
    closed = False
    try:
        child = subprocess.Popen([sys.executable, "-I", HERE, "--fixture", mode,
            str(control.fileno()), str(pipe_w)], stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
            pass_fds=(control.fileno(), pipe_w))
        control.close()
        os.close(pipe_w)
        pipe_w = None
        parent.sendall(nonce+b"\n")
        deadline = begin + budget*0.5
        if line(parent, deadline) != b"READY "+nonce+b"\n":
            status = "unconfirmed"
        elif mode == "natural":
            rc = exited(child, end)
            status = "natural" if rc == 17 else "unknown"
        elif time.monotonic() < deadline and send_owned(child, child.pid, signal.SIGTERM):
            term_end = min(begin + budget*0.8, time.monotonic()+0.2)
            if line(parent, term_end) == b"TERM "+nonce+b"\n":
                # Even on prompt acknowledgement, allow the full TERM grace slice.
                time.sleep(max(0,term_end-time.monotonic()))
                if time.monotonic() < begin + budget*0.8 and send_owned(child, child.pid, signal.SIGKILL):
                    rc = exited(child, end)
                    status = "killed" if rc == -signal.SIGKILL else "unknown"
            else:
                status = "term-unconfirmed"
    except (OSError, NotImplementedError, ValueError):
        status = "unknown"
    finally:
        parent.close()
        control.close()
        if pipe_w is not None:
            os.close(pipe_w)
        if child is not None and rc is None:
            # Fixed fixture and leaf independently exit on control EOF; no fallback signal.
            rc = exited(child, end)
        closed = eof(pipe_r, end)
        os.close(pipe_r)
    if not closed or rc is None:
        status = "unknown"
    return status, rc, closed

def fixture(mode, control_fd, write_fd):
    assert mode in MODES
    control = socket.socket(fileno=control_fd)
    end = time.monotonic()+6  # synthetic watchdog independent of the supervising test
    incoming = line(control, end)
    if not incoming or not re.fullmatch(rb"[0-9a-f]{32}\n", incoming):
        return 19
    if mode == "silent":
        line(control, end)
        return 21
    if mode == "bad-token":
        control.sendall(b"READY "+bytes(48 if v != 48 else 49 for v in incoming[:-1])+b"\n")
        line(control, end)
        return 22
    if mode == "natural":
        control.sendall(b"READY "+incoming)
        return 17
    changed = [False]
    signal.signal(signal.SIGTERM, lambda *_: changed.__setitem__(0, True))
    peer, leaf_control = socket.socketpair()
    leaf = subprocess.Popen([sys.executable,"-I",HERE,"--leaf",str(leaf_control.fileno())],
        pass_fds=(leaf_control.fileno(),write_fd), stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    leaf_control.close()
    if line(peer,end) != b"LEAF\n":
        peer.close()
        return 23
    control.sendall(b"READY "+incoming)
    while not changed[0] and time.monotonic() < end:
        if select.select([control],[],[],0.02)[0] and not control.recv(1):
            peer.close()
            return 18 if exited(leaf,end) == 0 else 24
    if mode == "leader-exit":
        peer.close()
        return 20
    control.sendall(b"TERM "+incoming)
    line(control, end)
    peer.close()
    return 18 if exited(leaf,end) == 0 else 24

def leaf(fd):
    peer = socket.socket(fileno=fd)
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    peer.sendall(b"LEAF\n")
    line(peer,time.monotonic()+6)
    return 0

if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--fixture":
        sys.exit(fixture(sys.argv[2], int(sys.argv[3]), int(sys.argv[4])))
    if len(sys.argv) == 3 and sys.argv[1] == "--leaf":
        sys.exit(leaf(int(sys.argv[2])))
    sys.exit(64)

"""Attach to an already approved Duo XCTest. No test launch, uploads or image editing."""
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import time
from uuid import UUID

PANEL = ('LCD', 'LCD-1')
PLAN = {'font': PANEL[:1], 'unfold': PANEL, 'fold': PANEL, 'shelf': PANEL[:1], 'cold': PANEL[:1]}
RECORD = 'ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c'
SELECTOR = '-only-testing:DuoReaderUITests/DuoFoldReviewTests/testFontFoldBackColdPage2'


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def recorder(source=None):
    source = source or Path(__file__).resolve().parents[1] / 'record_shelf76.py'
    raw = source.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == RECORD, 'recorder source changed')
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader('shelf76', None))
    exec(compile(raw, str(source), 'exec'), module.__dict__)
    return module


def validate(rec, udid, test):
    args = test.args
    require(isinstance(args, (list, tuple)) and 'test-without-building' in args
            and [arg for arg in args if str(arg).startswith('-only-testing')] == [SELECTOR]
            and args.count('-destination') == 1 and args[-1] != '-destination'
            and not any(str(arg).startswith('-destination=') for arg in args),
            'one approved test required')
    destination = args[args.index('-destination') + 1]
    fields = [v.strip() for v in destination.split(',')]
    require(fields.count('id=' + udid) == 1 and len(fields) == len(set(fields))
            and set(fields) <= {'id=' + udid, 'platform=iOS Simulator', 'OS=27.3'},
            'device mismatch')
    require(rec.shell('xcodebuild', '-version').splitlines()[0] == 'Xcode 27.3'
            and rec.shell('xcrun', '--sdk', 'iphonesimulator', '--show-sdk-version') == '27.3',
            'Xcode and SDK 27.3 required')
    sim = ['xcrun', 'simctl']
    devices = json.loads(rec.shell(*sim, 'list', 'devices', '-j'))['devices'][rec.RUNTIME]
    selected = [d for d in devices if d['udid'] == udid and d['state'] == 'Booted']
    require(len(selected) == 1 and selected[0]['deviceTypeIdentifier']
            == 'com.apple.CoreSimulator.SimDeviceType.iPhone-Duo'
            and rec.shell(*sim, 'getenv', udid, 'SIMULATOR_RUNTIME_VERSION') == '27.3'
            and rec.shell(*sim, 'getenv', udid, 'SIMULATOR_MODEL_IDENTIFIER') == 'iPhone19,4',
            'booted native Duo 27.3 required')
    root = Path(selected[0]['dataPath']) / 'Containers/Data/Application'
    require(root.is_dir(), 'missing device root')
    return root


def mapping(rec, io, name):
    raw = rec.shell(*io, 'enumerate')
    ids = {label: rec.display(raw, label) for label in PLAN[name]}
    declared = [int(x) for x in re.findall(r'(?m)^[ \t]*\((\d+)\) +[^\n:]+:[ \t]*$', raw)]
    require(all(declared.count(int(n)) == 1 for n in ids.values()), 'duplicate display ID')
    return raw, ids


def marker(path, earliest):
    def identity(st):
        return st.st_dev, st.st_ino, st.st_mtime_ns, st.st_ctime_ns

    before = path.lstat()
    require(path.is_file() and not path.is_symlink() and before.st_nlink == 1
            and before.st_mtime >= earliest, 'stale or unsafe marker')
    value = float(path.read_text())
    require(math.isfinite(value) and earliest < value <= time.time(),
            'invalid marker time')
    require(not os.path.lexists(path.with_name(path.name + '.ack')), 'already acknowledged')
    require(identity(before) == identity(path.lstat()), 'marker changed during read')
    return value, identity(before)


def alive(test, processes):
    require(test.poll() is None and processes and all(p.poll() is None for p in processes),
            'XCTest or panel recorder exited')


def stop(processes):
    # Stop both before waiting for either. Use one shared deadline for the end ACK.
    deadline = time.monotonic() + 35
    ok = bool(processes)
    for p in processes:
        if p.poll() is not None:
            ok = False
            continue
        try:
            p.send_signal(signal.SIGINT)
        except ProcessLookupError:
            ok = False
    for p in processes:
        try:
            code = p.wait(timeout=max(0, deadline - time.monotonic()))
            ok = ok and code == 0
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            ok = False
    return ok


def take(rec, io, test, start, name, out, earliest):
    require(start.name == name + '.start', 'wrong marker name')
    request = marker(start, earliest)
    began = request[0]
    end = start.with_suffix('.end')

    def reject_overlap():
        later = list(PLAN)[list(PLAN).index(name) + 1:]
        require(not any(os.path.lexists(start.parent / (other + '.' + suffix))
                        for other in later for suffix in ('start', 'end', 'start.ack', 'end.ack')),
                'overlapping recording windows')

    def pending_end():
        reject_overlap()
        require(not os.path.lexists(end) and not os.path.lexists(start.with_suffix('.end.ack')),
                'premature end or acknowledgement')

    pending_end()
    raw, ids = mapping(rec, io, name)
    (out / (name + '.displays')).write_text(raw)
    pending = {}
    processes = []
    rec.event(name, 'request', runner=began, displays=ids)
    try:
        for panel, screen in ids.items():
            base = out / (name + '-' + panel)
            movie = base.with_suffix('.mp4')
            log = base.with_suffix('.log')
            require(not os.path.lexists(movie), 'refuse stale movie')
            with log.open('x') as output:
                proc = subprocess.Popen([*io, 'recordVideo', '--display=' + screen, '--codec=h264',
                                         str(movie)], stdout=output, stderr=subprocess.STDOUT,
                                        env=dict(os.environ, NSUnbufferedIO='YES'))
            processes.append(proc)
            pending[panel] = log
        deadline = time.monotonic() + 32
        while pending:
            alive(test, processes)
            require(time.monotonic() < deadline, 'not all panels ready')
            for panel, log in list(pending.items()):
                if re.search(r'(?m)^Recording started[ \t]*$', log.read_text(errors='replace')):
                    rec.event(name, 'ready', panel=panel)
                    del pending[panel]
            if pending:
                time.sleep(.1)
        time.sleep(.8)
        pending_end()
        require(marker(start, earliest) == request, 'start marker replaced')
        alive(test, processes)
        released = time.time()
        require(0 <= released - began < 52, 'late start')
        rec.ack(start)
        rec.event(name, 'released', issued=released)
        deadline = time.monotonic() + 650
        while not end.exists():
            alive(test, processes)
            require(time.monotonic() < deadline, 'missing end')
            time.sleep(.1)
        result = marker(end, released)
        finished = result[0]
        rec.event(name, 'result', runner=finished)
        time.sleep(.8)
        alive(test, processes)
    finally:
        closed = stop(processes)
        rec.event(name, 'stop', clean=closed)
    require(closed, 'recording failed')
    for panel in ids:
        movie = out / (name + '-' + panel + '.mp4')
        require(movie.is_file() and not movie.is_symlink() and movie.stat().st_nlink == 1
                and movie.stat().st_size > 0,
                'missing or empty movie')
    reject_overlap()
    require(marker(end, released) == result, 'end marker replaced')
    confirmed = time.time()
    require(test.poll() is None and 0 <= confirmed - finished < 52, 'late end')
    rec.ack(end)
    rec.event(name, 'confirmed', issued=confirmed)
    return confirmed


def attach(test, udid, since, out):
    """Supervisor owns the approved host, launch time, XCTest lifetime and final verdict."""
    rec = recorder()
    root = validate(rec, udid, test)
    out.mkdir(mode=0o700, exist_ok=False)
    rec.OUT = out
    first = rec.wait_for(test, root, '*/Documents/duo-fold-review-*/font.start', since)
    folder = first.parent
    run_id = UUID(folder.name.removeprefix('duo-fold-review-'))
    require(run_id.version == 4 and folder.name == 'duo-fold-review-' + str(run_id).upper()
            and folder.resolve().is_relative_to(root.resolve()) and not folder.is_symlink(),
            'invalid run directory')
    rec.event('session', 'bound', run=str(run_id).upper(), udid=udid)
    previous = since
    try:
        for name in PLAN:
            # The runner timestamp must be strictly newer than our previous ACK.
            start = rec.wait_for(test, folder, name + '.start', previous)
            previous = take(rec, ['xcrun', 'simctl', 'io', udid], test, start, name, out, previous)
    finally:
        for movie in sorted(out.glob('*.mp4')):
            digest = hashlib.sha256()
            with movie.open('rb') as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(block)
            rec.event(movie.stem, 'original', sha256=digest.hexdigest())

"""Cross-check private fold capture receipts, without inferring native acceptance."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from uuid import UUID

from capture import PLAN, recorder
from check import check, require


def unique(fields):
    result = {}
    for key, value in fields:
        require(key not in result, 'duplicate event field')
        result[key] = value
    return result


def moment(value):
    require(type(value) in (float, int) and math.isfinite(value) and value > 0, 'invalid clock')
    return value


def audit(directory, lines, udid, rec):
    lines = list(lines)
    check(lines)
    run = next(line.split()[1] for line in lines if 'DUO-FOLD' in line)
    stream = iter((directory / 'clips.jsonl').read_text(encoding='utf-8').splitlines())
    previous = 0.

    def read(clip, phase):
        nonlocal previous
        row = json.loads(next(stream, 'null'), object_pairs_hook=unique)
        require(isinstance(row, dict) and (row.get('clip'), row.get('phase')) == (clip, phase),
                f'expected {clip} {phase}')
        stamp = moment(row.get('epoch'))
        require(stamp >= previous, 'event time reversed')
        previous = stamp
        return row

    session = read('session', 'bound')
    require(session.get('run') == run and UUID(session['udid']) == UUID(udid),
            'wrong device or test session')
    names = set()
    prior_ack = 0.
    for name, panels in PLAN.items():
        request = read(name, 'request')
        began = moment(request['runner'])
        require(prior_ack < began <= request['epoch'], 'overlapping or future request')
        mapping = (directory / (name + '.displays')).read_text(encoding='utf-8')
        expected = {panel: rec.display(mapping, panel) for panel in panels}
        require(expected == request['displays'] and len(set(map(int, expected.values()))) == len(panels),
                'display mapping mismatch')
        ready = [read(name, 'ready') for _ in panels]
        require(set(r['panel'] for r in ready) == set(panels), 'missing recorder')
        release = read(name, 'released')
        start = moment(release['issued'])
        require(ready[-1]['epoch'] <= start <= release['epoch'] and 0 <= start - began < 52,
                'release outside ready interval')
        result = read(name, 'result')
        end = moment(result['runner'])
        require(start < end <= result['epoch'], 'unexpected operation interval')
        stop = read(name, 'stop')
        require(stop['clean'] is True, 'unclean stop')
        confirmed = read(name, 'confirmed')
        prior_ack = moment(confirmed['issued'])
        require(stop['epoch'] <= prior_ack <= confirmed['epoch'] and 0 <= prior_ack - end < 52,
                'end ACK outside stopped interval')
        names.update(name + '-' + panel + '.mp4' for panel in panels)

    movies = sorted(directory.glob('*.mp4'))
    require({p.name for p in movies} == names, 'unexpected capture set')
    digests = set()
    for movie in movies:
        receipt = read(movie.stem, 'original')
        require(movie.is_file() and not movie.is_symlink() and movie.stat().st_nlink == 1
                and movie.stat().st_size > 0, 'invalid original')
        digest = hashlib.sha256()
        with movie.open('rb') as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b''):
                digest.update(chunk)
        value = digest.hexdigest()
        require(value == receipt['sha256'] and value not in digests, 'digest mismatch or reused clip')
        digests.add(value)
    require(next(stream, None) is None, 'unexpected trailing events')
    return '7 clip receipts matched; decode, time alignment, identity and visual review pending'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private_directory', type=Path)
    parser.add_argument('marker_log', type=Path)
    parser.add_argument('expected_udid')
    args = parser.parse_args()
    with args.marker_log.open(encoding='utf-8') as stream:
        print(audit(args.private_directory, stream, args.expected_udid, recorder()))

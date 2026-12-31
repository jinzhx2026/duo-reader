"""Read-only checks against original K and L recordings. Never export frames."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np


K = '02e78ca9a6f6c29af7308239032da069a5585a7cad4a719527b7470d605a8a76'
L = 'a46ce17ee967303a61149343655da94ba428df22a7bccd4de92621254db90a6c'
WINDOWS = [(38, 41), (53, 59), (87, 93), (133, 139)]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def frames(path, expected, count, windows, y, height):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
    require(digest.hexdigest() == expected, f'{path}: wrong source')
    probe = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=width,height:frame=best_effort_timestamp_time', '-of', 'json', path])
    info = json.loads(probe)
    video = info['streams'][0]
    require((video['width'], video['height']) == (1206, 2622), 'unexpected geometry')
    times = [float(f['best_effort_timestamp_time']) for f in info['frames']]
    require((count is None or len(times) == count) and all(a < b for a, b in zip(times, times[1:])),
            'invalid frame count or timestamps')
    selects, selected = [], []
    for index, (a, b) in enumerate(windows):
        ids = [i for i, t in enumerate(times) if a <= t <= b]
        require(ids and times[ids[0]] - a < .5 and b - times[ids[-1]] < .5,
                f'incomplete window {a}-{b}')
        selects.append(f'between(n,{ids[0]},{ids[-1]})')
        selected.extend((index, times[i]) for i in ids)
    filters = f"select='{'+'.join(selects)}',crop=1100:{height}:52:{y},format=gray"
    with subprocess.Popen([
        'ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-threads', '2',
        '-i', path, '-map', '0:v:0', '-vf', filters, '-vsync', '0', '-enc_time_base', '1:1000000',
        '-f', 'rawvideo', 'pipe:1'], stdout=subprocess.PIPE) as process:
        try:
            for index, time in selected:
                data = process.stdout.read(1100 * height)
                require(len(data) == 1100 * height, 'short decode')
                yield index, time, np.frombuffer(data, dtype=np.uint8).reshape(height, 1100) < 135
            require(not process.stdout.read(1) and process.wait() == 0, 'decode mismatch')
        finally:
            if process.poll() is None:
                process.kill()


def bands(mask):
    rows = np.flatnonzero(mask.sum(axis=1) >= 5)
    return [(int(b[0]), int(b[-1]) + 1)
            for b in np.split(rows, np.flatnonzero(np.diff(rows) > 6) + 1)
            if len(b) and b[-1] - b[0] >= 14]


def iou(a, b):
    return float(np.count_nonzero(a & b)) / max(1, np.count_nonzero(a | b))


def local_ink_matches(candidate, reference):
    """Compare overlapping 24px squares so a missing glyph cannot hide in a page IoU."""
    def windows(mask):
        # Sum 12px blocks, then combine the four touching each grid intersection.
        h, w = mask.shape
        blocks = np.add.reduceat(mask, np.arange(0, h, 12), axis=0, dtype=np.int32)
        blocks = np.add.reduceat(blocks, np.arange(0, w, 12), axis=1, dtype=np.int32)
        blocks = blocks[:-1] + blocks[1:]
        return blocks[:, :-1] + blocks[:, 1:]

    union = windows(candidate | reference)
    overlap = windows(candidate & reference)
    return not np.any((union >= 32) & (5 * overlap < 4 * union))


def check_reflow(samples):
    references = {}
    counts = [0] * 4
    scores = [1.] * 4
    for index, time, mask in samples:
        size = 20 if index == 0 else 22
        require(len(bands(mask)) == (5 if size == 20 else 6), f'line count at {time}')
        reference = references.setdefault(size, mask)
        scores[index] = min(scores[index], iou(reference, mask))
        require(scores[index] >= .95, f'page mismatch at {time}')
        require(local_ink_matches(mask, reference), f'local ink mismatch at {time}')
        counts[index] += 1
    require(all(counts), 'missing K window')
    change = iou(references[20], references[22])
    require(change < .8, 'no visible reflow')
    return {'frames': counts, 'min_iou': scores, 'cross_size_iou': change,
            'body_lines': [4, 5, 5, 5]}


def match_paragraph(mask, reference, top):
    # Match the number separately. Repeated prose would otherwise dominate IoU.
    height = len(reference)
    if top < 160 or top + height > len(mask):
        return False
    candidate = mask[top:top + height]
    return (iou(candidate[:53, :170], reference[:53, :170]) >= .96
            and iou(candidate[:53], reference[:53]) >= .90
            and iou(candidate, reference) >= .86
            and local_ink_matches(candidate, reference))


def top_position(mask, reference):
    # Ignore status bar. Reject even a visible tail of the preceding line.
    rows = np.flatnonzero(mask[152:].sum(axis=1) >= 5)
    if not len(rows):
        return None
    top = int(rows[0]) + 152
    if not 160 <= top <= 240:
        return None
    for y in (top, top - 1, top + 1):
        if 160 <= y <= 240 and match_paragraph(mask, reference, y):
            return y
    return None


def at_top(mask, reference):
    return top_position(mask, reference) is not None


def check_scroll(samples):
    reference = None
    count = hits = 0
    first_hit = None
    start = last = None
    longest = 0.
    for _, time, mask in samples:
        if reference is None:
            require(abs(time - 78.104144) < .001, 'wrong L reference time')
            reference = mask[566:887].copy()
            require(len(bands(reference)) == 4, 'missing reference lines')
            require(match_paragraph(mask, reference, 566), 'missing row 8')
            positive = np.zeros_like(mask)
            positive[180:501] = reference
            require(at_top(positive, reference), 'cannot detect full row 8')
            for other in (177, 954):
                require(not any(match_paragraph(mask, reference, y)
                                for y in range(other - 1, other + 2)),
                        'row 7/9 indistinguishable from 8')
        count += 1
        if at_top(mask, reference):
            hits += 1
            if first_hit is None:
                first_hit = time
            if start is None or time - last > .5:
                start = time
            last = time
            longest = max(longest, time - start)
        else:
            start = None
    require(count > 1, 'missing L passage')
    return reference, {'frames': count, 'top_matches': hits, 'first_hit': first_hit,
                       'longest_seconds': longest, 'stable_three_seconds': longest >= 3.}


def check_hold(samples, reference):
    first = previous = None
    low, high = 240, 160
    count = 0
    for _, time, mask in samples:
        if first is None:
            first = time
        else:
            require(0 < time - previous <= .5, f'unobserved interval before {time}')
        top = top_position(mask, reference)
        require(top is not None, f'row 8 not fully matched at {time}')
        low, high = min(low, top), max(high, top)
        require(high - low <= 2, f'row 8 moved during hold at {time}')
        previous = time
        count += 1
    require(count and previous - first >= 3., 'need three observed seconds')
    return {'frames': count, 'first': first, 'last': previous, 'top_range_px': [low, high]}


def review_pair(before, after, reference):
    # Original clips may be separate. For one source demand disjoint ordered windows.
    if before[1] == after[1]:
        require(float(before[3]) < float(after[2]), 'overlapping or reversed evidence')
    results = {}
    for name, (path, sha, start, end) in [('before', before), ('after', after)]:
        a, b = float(start), float(end)
        require(0 <= a < b and np.isfinite(b), f'invalid {name} window')
        results[name] = check_hold(frames(Path(path), sha, None, [(a, b)], 0, 1400),
                                   reference)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('page2', type=Path)
    parser.add_argument('epub8', type=Path)
    for option in ('--before', '--after'):
        parser.add_argument(option, nargs=4, metavar=('FILE', 'SHA256', 'START', 'END'))
    args = parser.parse_args()
    if bool(args.before) != bool(args.after):
        parser.error('supply both --before and --after')
    k = check_reflow(frames(args.page2, K, 2247, WINDOWS, 350, 750))
    reference, negative = check_scroll(frames(args.epub8, L, 2634, [(78.08, 83.5)], 0, 1400))
    require(negative['top_matches'] == 1 and not negative['stable_three_seconds'],
            'L passage differs from calibration, review manually')
    result = {'K': k, 'L_negative_control': negative}
    if args.before:
        result['candidate_windows_only'] = review_pair(args.before, args.after, reference)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()

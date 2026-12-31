"""Check a throwaway candidate copy and model the touched row without a GPU."""
import argparse
from hashlib import sha256
from math import cos, isclose, pi, sin
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MESH = 'DuoReader/CurlMesh.swift'
PIN = {
    MESH: 'd62b1c67427183b51fe4bc1083c6e673f3a52bf428d02960904a53e194e001f1',
    'DuoReader/ReaderLayout.swift': 'bbbb19ece7feccdeda32f6e30ef46f73dc7691626114ea06693daf724d857e54',
    'DuoReader/ReadingWindow.swift': '283af67148adc1935d3647b3dd2e8d05cf2cd2c711884a03e42c03f7d421a462',
    'ci/CurlMeshTests.swift': 'a1a25746ec8ac4c23abb9361437e537c4b68443d14a29de1aba7c10d16024a7e',
}
POST = 'd4d4b783af6d767ce9bb0966d96ca3ba08f474893a0874d2869951d5d8076b09'


def check(test, context):
    if not test:
        raise ValueError(context)


def phase(t, axis):
    if axis == .5 or not 0 < axis < 1:
        return t
    right = 1 - axis
    return .5 * t / right if t <= right else 1 - .5 * (1 - t) / axis


def tip(p, axis, grip, refine=True):
    # Held row only: distance, delay and parallax shift are all zero.
    wave = max(0., sin(pi * p))
    corner = abs(2 * grip - 1)
    length = pi * (.225 - .023 * corner) * wave ** .74
    center = 1 - p
    arc = max(.0001, min(length * (1 - .12 * corner * wave), 2 * min(center, 1 - center)))
    start = center - arc / 2
    ds = 1 / 96
    weight = min(1., max(0., (8 - arc / ds) / 4)) if refine and 0 < p < 1 else 0.

    def projection(s):
        q = min(1., max(0., (s - start) / arc))
        return cos(pi * (.58 * q + .42 * q * q * (3 - 2 * q)))

    x = 0.
    for col in range(96):
        a, b = col / 96, (col + 1) / 96
        dx = projection((a + b) / 2) * ds
        if weight and b > start and a < start + arc:
            lo, hi = max(a, start), min(b, start + arc)
            h = (hi - lo) / 4
            integral = (lo - a) - (b - hi) + h / 3 * sum(
                coeff * projection(lo + k * h) for k, coeff in enumerate((1, 4, 2, 4, 1)))
            dx += weight * (integral - dx)
        x += dx
    return axis + x * (axis if x < 0 else 1 - axis)


def model():
    span = 951
    count = 0
    peak = 0.
    for spine in (380, 470, 475.5, 481, 571):
        axis = spine / span
        for grip in (0, .25, .5, .75, 1):
            previous = float('inf')
            for step in range(41):
                travel = step / 40
                p = phase(travel, axis)
                if spine == 475.5:
                    check(p == travel, 'centered motion changed')
                actual = tip(p, axis, grip)
                check(actual < previous, 'tip reversed')
                previous = actual
                error = span * abs(actual - (1 - travel))
                check(error < .25, (spine, grip, step, error))
                peak = max(peak, error)
                count += 1
            check(isclose(tip(phase(1 - axis, axis), axis, grip), axis,
                          abs_tol=.00001), 'crossing missed spine')
    original = abs(tip(.5, 470 / span, 0) - .5) * span
    check(isclose(original, 5.5, abs_tol=.00001), 'baseline not reproduced')
    print(f'Held-row model: original midpoint error {original:.3f} pt, '
          f'candidate maximum {peak:.5f} pt over {count} samples')


def edges():
    span = 951
    peak = 0.
    count = 0
    old = abs(span * (1 - tip(phase(2.8 / span, 470 / span), 470 / span, .5, False)) - 2.8)
    check(2.66 < old < 2.67, 'old narrow-bend miss not reproduced')
    for spine in (230, 380, 470, 475.5, 571, 720):
        axis = spine / span
        for grip in (0, .5, 1):
            for direction in (-1, 1):
                prior = -1.
                for step in range(641):
                    distance = step / 10
                    travel = distance / span
                    if direction == -1:
                        travel = 1 - travel
                    position = tip(phase(travel, axis), axis, grip)
                    actual = span * (1 - position if direction == 1 else position)
                    check(actual > prior, 'endpoint stalled or reversed')
                    prior = actual
                    peak = max(peak, abs(actual - distance))
                    count += 1
    check(peak < .25, 'endpoint error')
    print(f'Endpoint model: old miss {old:.5f} pt, maximum {peak:.5f} pt over {count} samples')


def cover():
    # Visible forward travel is half a normalized curl. Pulls start at
    # the visible edge and use a different mesh, tested directly in Swift.
    peak = old_peak = 0.
    count = 0
    for width in (375, 402, 466, 475.5):
        for grip in (0, .5, 1):
            prior = -1.
            for i in range(801):
                distance = i / 100
                progress = distance / (2 * width)
                old = width * (1 - tip(progress, 0, grip, False))
                position = width * (1 - tip(progress, 0, grip))
                check(position > prior, 'forward tip stalled or reversed')
                prior = position
                old_peak = max(old_peak, abs(old - distance))
                peak = max(peak, abs(position - distance))
                count += 1
    miss = abs(466 * (1 - tip(2.73 / (2 * 466), 0, .5, False)) - 2.73)
    check(2.58 < miss < 2.59, 'original cover miss not reproduced')
    check(peak < .25, 'cover tip error')
    print(f'Cover forward model: 466pt prior miss {miss:.5f} pt, '
          f'old peak {old_peak:.5f} pt, candidate peak {peak:.5f} pt over {count} samples')


def verify(root, swift):
    patch = HERE / 'off-center-tip.patch'
    with tempfile.TemporaryDirectory() as name:
        work = Path(name)
        for rel, pin in PIN.items():
            data = (root / rel).read_bytes()
            check(sha256(data).hexdigest() == pin, 'input drift: ' + rel)
            (work / rel).parent.mkdir(exist_ok=True)
            (work / rel).write_bytes(data)
        command = ['git', 'apply', '--no-index', '--whitespace=error']
        subprocess.run(command + [str(patch)], cwd=work, check=True)
        check(sha256((work / MESH).read_bytes()).hexdigest() == POST, 'candidate drift')
        model()
        edges()
        cover()
        if swift:
            subprocess.run(['swiftc', *PIN, str(HERE / 'main.swift'), '-o', 'check'],
                           cwd=work, check=True)
            subprocess.run([str(work / 'check')], cwd=work, check=True)
        subprocess.run(command + ['--reverse', str(patch)], cwd=work, check=True)
        for rel, pin in PIN.items():
            check(sha256((work / rel).read_bytes()).hexdigest() == pin, 'reverse failed')
        print('Pinned copies and reverse patch OK. Swift suite: ' +
              ('passed' if swift else 'not run'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='path to matching checkout')
    parser.add_argument('--swift', action='store_true', help='also require native swiftc tests')
    args = parser.parse_args()
    verify(args.root, args.swift)

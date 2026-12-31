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
POST = '20c9239c6c9780658f9d86fe3a6318b62241782fb659fc88cbab77e68d828e67'


def check(test, context):
    if not test:
        raise ValueError(context)


def phase(t, axis):
    if axis == .5 or not 0 < axis < 1:
        return t
    right = 1 - axis
    return .5 * t / right if t <= right else 1 - .5 * (1 - t) / axis


def tip(p, axis, grip):
    # Held row only: distance, delay and parallax shift are all zero.
    wave = max(0., sin(pi * p))
    corner = abs(2 * grip - 1)
    length = pi * (.225 - .023 * corner) * wave ** .74
    center = 1 - p
    arc = max(.0001, min(length * (1 - .12 * corner * wave), 2 * min(center, 1 - center)))
    start = center - arc / 2
    x = 0.
    for col in range(96):
        s = (col + .5) / 96
        if p == 0 or s <= start:
            x += 1 / 96
        elif p == 1 or s >= start + arc:
            x -= 1 / 96
        else:
            q = (s - start) / arc
            x += cos(pi * (.58 * q + .42 * q * q * (3 - 2 * q))) / 96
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

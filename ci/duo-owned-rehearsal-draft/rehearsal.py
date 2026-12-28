"""Synthetic ownership and deadline checks only; no OS/device adapters."""
from unittest import TestCase, main

ACTIVE, OWNERSHIP, CLEANUP = 1320, 1380, 1680
# Example synthetic requirement, not a measured native minimum.
MIN_CAPTURE = 480

def run(fake):
    if not fake.preflight(ACTIVE) or ACTIVE-fake.now < MIN_CAPTURE:
        return 'not-started'
    owned = fake.create(ACTIVE)
    try:
        bound = fake.boot(owned, ACTIVE)
        if bound is None:
            return 'not-ready'
        if bound != owned:
            return 'boot-uuid-mismatch'
        if ACTIVE-fake.now < MIN_CAPTURE:
            return 'short-time'
        try:
            observed = fake.capture(owned, ACTIVE)
        except TimeoutError:
            return 'capture-timeout'
        if fake.now >= ACTIVE:
            return 'capture-timeout'
        return 'synthetic-ok' if observed == owned else 'capture-uuid-mismatch'
    finally:
        fake.cleanup(owned, OWNERSHIP, CLEANUP)

class Fake:
    def __init__(self, mode):
        self.mode, self.now, self.owned, self.events = mode, 0, None, []
    def preflight(self, hard_stop):
        self.events.append('preflight')
        assert hard_stop == ACTIVE
        return self.mode != 'preflight-fail'
    def create(self, hard_stop):
        self.events.append('create')
        assert self.owned is None and hard_stop == ACTIVE
        self.owned = 'owned'
        return self.owned
    def boot(self, key, hard_stop):
        self.events.append('boot')
        assert key == self.owned and hard_stop == ACTIVE
        self.now = ACTIVE-MIN_CAPTURE+1 if self.mode == 'short' else 100
        return {'not-ready': None, 'wrong-boot': 'foreign'}.get(self.mode,key)
    def capture(self, key, hard_stop):
        self.events.append('capture')
        assert key == self.owned and hard_stop-self.now >= MIN_CAPTURE
        if self.mode in ('timeout','late'):
            self.now = hard_stop
        if self.mode == 'timeout':
            raise TimeoutError
        return 'foreign' if self.mode == 'wrong-capture' else key
    def cleanup(self, key, ownership, hard_stop):
        assert key == self.owned == 'owned'
        assert (ownership,hard_stop) == (1380,1680) and self.now < hard_stop
        self.events.append('cleanup')
        self.owned = None

class Tests(TestCase):
    def test_matrix(self):
        base = ['preflight','create','boot']
        for mode, expected, events in (
            ('ok','synthetic-ok',base+['capture','cleanup']),
            ('preflight-fail','not-started',['preflight']),
            ('not-ready','not-ready',base+['cleanup']),
            ('wrong-boot','boot-uuid-mismatch',base+['cleanup']),
            ('short','short-time',base+['cleanup']),
            ('timeout','capture-timeout',base+['capture','cleanup']),
            ('late','capture-timeout',base+['capture','cleanup']),
            ('wrong-capture','capture-uuid-mismatch',base+['capture','cleanup']),
        ):
            with self.subTest(mode=mode):
                f = Fake(mode)
                self.assertEqual(run(f),expected)
                self.assertEqual(f.events,events)
                self.assertIsNone(f.owned)
                print(mode, 'OK')

if __name__ == '__main__':
    main()

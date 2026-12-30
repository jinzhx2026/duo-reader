import unittest
import optical_gate as g

def case():
    rows = []
    for clip in g.CLIPS:
        ts = [i/10 for i in range(101)]
        rows.extend(f"{clip} {i} {t}" for i,t in enumerate(ts))
        rows.append(f"DECODED {clip} {len(ts)} maxGap {max(b-a for a,b in zip(ts,ts[1:]))}")
    windows = []
    next_start = {}
    digests = {c: f'{i+1:064x}' for i,c in enumerate(g.CLIPS)}
    for name,clip,settled in g.WINDOWS:
        start = next_start.get(clip,0)
        end = start + (1.2 if settled else 0.6)
        windows.append(dict(name=name,clip=clip,start=start,end=end,sha256=digests[clip]))
        next_start[clip] = end + 0.2
    return "\n".join(rows),windows,digests

class Gate(unittest.TestCase):
    def test_positive(self):
        self.assertEqual(g.admit(*case()), "PDF_OPTICAL_PTS_WINDOW_GATE_ONLY_OK")
    def test_missing(self):
        raw,w,d=case()
        with self.assertRaises(g.Hold): g.admit(raw,w[:-1],d)
    def test_wrong_digest(self):
        raw,w,d=case()
        w[1]["sha256"]="b"*64
        with self.assertRaises(g.Hold): g.admit(raw,w,d)
    def test_overlap(self):
        raw,w,d=case()
        w[2]["start"]=0
        with self.assertRaises(g.Hold): g.admit(raw,w,d)
    def test_wrong_clip(self):
        raw,w,d=case()
        w[1]["clip"]="04-a-ownership"
        with self.assertRaises(g.Hold): g.admit(raw,w,d)
    def test_nonmonotonic(self):
        raw,w,d=case()
        raw=raw.replace("01-export 2 0.2","01-export 2 0.1",1)
        with self.assertRaises(g.Hold): g.admit(raw,w,d)
    def test_gap_inside(self):
        raw,w,d=case()
        clip="03-b-before-close"
        lines=[r for r in raw.splitlines() if not r.startswith(clip+" ") and not r.startswith("DECODED "+clip+" ")]
        ts=[i/10 for i in range(101) if i not in (4,5,6,7)]
        lines.extend(f"{clip} {i} {t}" for i,t in enumerate(ts))
        lines.append(f"DECODED {clip} {len(ts)} maxGap {max(b-a for a,b in zip(ts,ts[1:]))}")
        with self.assertRaises(g.Hold): g.admit("\n".join(lines),w,d)
    def test_idle_gap_outside(self):
        raw,w,d=case()
        clip="01-export"
        lines=[r for r in raw.splitlines() if not r.startswith(clip+" ") and not r.startswith("DECODED "+clip+" ")]
        ts=[i/10 for i in range(101) if i not in (4,5,6,7)]
        lines.extend(f"{clip} {i} {t}" for i,t in enumerate(ts))
        lines.append(f"DECODED {clip} {len(ts)} maxGap {max(b-a for a,b in zip(ts,ts[1:]))}")
        self.assertEqual(g.admit("\n".join(lines),w,d), "PDF_OPTICAL_PTS_WINDOW_GATE_ONLY_OK")
    def test_incomplete(self):
        raw,w,d=case()
        raw="\n".join(r for r in raw.splitlines() if not r.startswith("DECODED 05-b-cold-original "))
        with self.assertRaises(g.Hold): g.admit(raw,w,d)

if __name__=="__main__":
    unittest.main()

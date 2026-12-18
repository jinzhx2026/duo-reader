import math
from pathlib import Path
import shutil
import tempfile
import unittest
import wave
from array import array
import sys

from voice_listen import RATE, measure, mix


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg and ffprobe")
class ListenTests(unittest.TestCase):
    def test_matching_preserves_source_length_and_order_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            paths = [folder/"quiet.wav", folder/"loud.wav"]
            for path, amplitude in zip(paths, [1500, 9000]):
                samples = array("h", (round(amplitude*math.sin(i*2*math.pi*440/RATE))
                                      for i in range(RATE)))
                if sys.byteorder != "little":
                    samples.byteswap()
                with wave.open(str(path), "wb") as audio:
                    audio.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                    audio.writeframes(samples.tobytes())
            output = folder/"mix.wav"
            result = mix([paths, paths], output, 5)
            self.assertEqual(result["target_lufs"], -23)
            clips = result["clips"]
            self.assertEqual([c["start"] for c in clips], [0, 1.5, 3.5, 5])
            with wave.open(str(output)) as audio:
                self.assertEqual(audio.getnframes(), 6*RATE)
                for item in clips:
                    path = folder/item["source"]
                    self.assertAlmostEqual(measure(path)[0]+item["gain_db"], -23)
                    audio.setpos(round(item["start"]*RATE))
                    data = audio.readframes(item["samples"])
                    part = folder/"part.wav"
                    with wave.open(str(part), "wb") as file:
                        file.setparams(audio.getparams())
                        file.writeframes(data)
                    self.assertAlmostEqual(measure(part)[0], -23, delta=.1)

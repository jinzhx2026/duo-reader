"""Inspect simulator speech buffers; assemble listening copies without retiming."""
import array
import json
import math
import subprocess
import wave


def audit(folder, ffmpeg):
    report = {"issues": [], "samples": {}}
    try:
        profiles = json.loads((folder / "profiles.json").read_text())
        if [p["id"] for p in profiles] != ["calm", "natural", "brisk"]:
            raise ValueError("Expected three tempo profiles")
        if len({p["voice"] for p in profiles}) != 1 or any(
                p["lines"] != profiles[0]["lines"] or len(p["lines"]) != 2 for p in profiles):
            raise ValueError("Voice or passage changed")
        rate = 24000
        for item in profiles:
            key = item["id"]
            gap = float(item["pause"])
            if not 0 <= gap <= 0.8:
                raise ValueError("Invalid sentence gap")
            parts = []
            metrics = []
            for i in range(2):
                raw = subprocess.check_output([ffmpeg, "-nostdin", "-v", "error", "-xerror",
                    "-i", str(folder / f"{key}-{i}.caf"), "-ar", str(rate),
                    "-ac", "1", "-f", "s16le", "-"])
                data = array.array("h", raw)
                if not rate / 4 < len(data) < 30 * rate:
                    raise ValueError(f"{key}-{i}: empty or implausible duration")
                rms = math.sqrt(sum(v * v for v in data) / len(data))
                if rms < 20:
                    report["issues"].append(f"{key}-{i}: nearly silent")
                metrics.append(dict(seconds=len(data) / rate, rms=round(rms, 1),
                                    full_scale=sum(abs(v) >= 32767 for v in data)))
                parts.append(raw)
            with wave.open(str(folder / (key + ".wav")), "wb") as out:
                out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
                out.writeframes((b"\x00\x00" * round(rate * gap)).join(parts))
            report["samples"][key] = dict(parts=metrics, gap=gap)
        durations = [sum(p["seconds"] for p in item["parts"]) for item in report["samples"].values()]
        if not durations[0] > durations[1] > durations[2]:
            report["issues"].append("Speech durations did not follow selected rates")
    except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        report["issues"].append(str(error))
    return report

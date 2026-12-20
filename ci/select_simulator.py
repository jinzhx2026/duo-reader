"""Require a matching simulator model and exact iOS release before boot."""
import json
import os
import subprocess


def simctl(*args):
    return subprocess.check_output(["xcrun", "simctl", *args], text=True)


def choose(model, runtimes, devices):
    for runtime in runtimes:
        rid = runtime["identifier"]
        if not (runtime.get("isAvailable") and runtime.get("version") == "27.3"
                and rid.startswith("com.apple.CoreSimulator.SimRuntime.iOS-27-3")):
            continue
        for device in devices.get(rid, []):
            if device["name"] == model and device.get("isAvailable", True):
                return rid, device["udid"]
        try:
            udid = simctl("create", model, model, rid).strip()
        except subprocess.CalledProcessError:
            continue
        if udid:
            return rid, udid
    raise SystemExit("No iOS 27.3 runtime for " + model)


if __name__ == "__main__":
    model = os.environ["SIM_MODEL"]
    rid, udid = choose(model, json.loads(simctl("list", "runtimes", "-j"))["runtimes"],
                       json.loads(simctl("list", "devices", "available", "-j"))["devices"])
    print("Selected", model, rid, udid)
    with open(os.environ["GITHUB_ENV"], "a") as out:
        print("DUO_UDID=" + udid, file=out)
        print("DUO_RUNTIME=" + rid, file=out)

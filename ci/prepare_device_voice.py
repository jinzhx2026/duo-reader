"""Build an isolated Xcode test workspace. No signing, launch, or distribution.
Runs on the development Mac with Git, curl, Python 3, xcodegen and Xcode.
"""
from pathlib import Path
import shutil
import argparse
import subprocess
import os
import sys

SOURCE = Path(__file__).resolve().parent.parent


def stage(dest):
    # Keep generated weights, logs and projects outside the source tree.
    if dest == SOURCE or SOURCE in dest.parents:
        raise ValueError("Choose a new directory outside this checkout")
    dest.mkdir(parents=True, exist_ok=False)
    for sub in ["ci/live/Sources/LiveCheck", "ci/live/Tests/VoiceTests", "DuoReader"]:
        (dest/sub).mkdir(parents=True)
    for name in ["ci/prepare_voice.sh", "ci/voice_assets.py", "ci/import_fixture.py",
                 "ci/live/VoiceBench.yml", "ci/live/Tests/VoiceTests/VoiceTests.swift",
                 "ci/live/Sources/LiveCheck/Check.swift", "ci/live/Sources/LiveCheck/VoiceTrial.swift"]:
        shutil.copy2(SOURCE/name, dest/name)
    for name in ["ImportedBook.swift", "LocalNarrator.swift"]:
        shutil.copy2(SOURCE/"DuoReader"/name, dest/"ci/live/Sources/LiveCheck")
    (dest/"audition").mkdir()


def prepare(dest, cpu_trial=False, replay=None, memory=False):
    if memory and cpu_trial:
        raise ValueError('Choose either memory playback or CPU trials')
    if replay is not None and not 1101 <= replay <= 9988:
        raise ValueError("Replay number must be 1101 through 9988")
    stage(dest)
    env = os.environ.copy()
    env.pop("VOICE_COREML_TRIAL", None)
    subprocess.run(["bash","ci/prepare_voice.sh"], cwd=dest, check=True, env=env)
    subprocess.run([sys.executable,"ci/voice_assets.py"], cwd=dest, check=True)
    command = [sys.executable,"ci/import_fixture.py"]
    if replay is not None:
        command.extend(["--replay-number", str(replay)])
    subprocess.run(command, cwd=dest, check=True)
    project = dest/"ci/live"
    inputs = project/"VoiceInputs"
    inputs.mkdir()
    if cpu_trial:
        (inputs/"trial-mode").touch()
        (dest/"trial-mode").touch()
    # Folder references preserve model subdirectories and license.
    for name in ["models","DuoReader"]:
        (dest/name).rename(inputs/name)
        (dest/name).symlink_to(inputs/name, target_is_directory=True)
    yml = project/"VoiceBench.yml"
    config = yml.read_text()
    if config.count("CODE_SIGNING_ALLOWED: NO") != 1:
        raise ValueError("Unexpected test project configuration")
    config = config.replace("      - Tests/VoiceTests", """      - Tests/VoiceTests
      - path: VoiceInputs
        type: folder
        buildPhase: resources""")
    if memory:
        config = config.replace('SWIFT_VERSION: "6.0"', 'SWIFT_VERSION: "6.0"\n        SWIFT_ACTIVE_COMPILATION_CONDITIONS: "$(inherited) MEMORY_PLAYBACK"')
        if "MEMORY_PLAYBACK" not in config:
            raise ValueError("Unable to enable memory playback")
    # Only the local test copy uses Xcode's signing settings.
    yml.write_text(config.replace("CODE_SIGNING_ALLOWED: NO","CODE_SIGN_STYLE: Automatic"))
    subprocess.run(["xcodegen","generate","--spec",yml.name], cwd=project, check=True)
    print(project/"VoiceBench.xcodeproj")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--memory-playback", action="store_true", help="Run three playback scenarios directly from PCM buffers")
    mode.add_argument("--cpu-trial", action="store_true", help="Use paired CPU trials instead of playback")
    parser.add_argument("--replay-number", type=int, help="Recreate a previous synthetic book's text")
    args = parser.parse_args()
    prepare(args.destination.expanduser().resolve(), args.cpu_trial, args.replay_number, args.memory_playback)

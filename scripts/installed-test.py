#!/usr/bin/env python3
"""Load, interact with and reopen a synthetic board in an isolated X11 display."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from PIL import ImageChops, ImageGrab, ImageStat
from keyboard import quit_chord


def xdo(*args, check=True):
    return subprocess.run(["xdotool", *args], check=check, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.strip()


def capture(window, destination):
    geometry = dict(re.findall(r"(X|Y|WIDTH|HEIGHT)=(-?\d+)",
                              xdo("getwindowgeometry", "--shell", window)))
    x, y, w, h = (int(geometry[k]) for k in ("X", "Y", "WIDTH", "HEIGHT"))
    assert w >= 640 and h >= 400, geometry
    shot = ImageGrab.grab(bbox=(x, y, x + w, y + h), xdisplay=os.environ["DISPLAY"])
    shot.save(destination)
    # Exclude menus and edges: require rendered content in the board area.
    board = shot.crop((80, 100, w - 80, h - 60)).convert("RGB")
    assert max(ImageStat.Stat(board).stddev) > 5, "blank board area"
    return board


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    assert command, "provide -- snap run openboardview"
    evidence = Path("test-results").resolve()
    evidence.mkdir(exist_ok=True)
    result = {"command": command, "passed": False, "checks": []}
    try:
        # Non-hidden home paths are readable through the strict home interface.
        with tempfile.TemporaryDirectory(prefix="obv-test-", dir=Path.home()) as tmp:
            root = Path(tmp)
            fixture = root / "fixture.bvr"
            shutil.copyfile(Path(__file__).resolve().parents[1] / "tests/fixture.bvr", fixture)
            result["fixture_sha256"] = hashlib.sha256(fixture.read_bytes()).hexdigest()
            env = dict(os.environ, XDG_CONFIG_HOME=str(root / "config"),
                       XDG_DATA_HOME=str(root / "data"))
            expected_title = "OpenBoardView - " + str(fixture)
            for attempt in (1, 2):
                with (evidence / f"launch-{attempt}.log").open("w") as log:
                    process = subprocess.Popen(command + ["-i", str(fixture), "-c",
                                               str(root / "obv.conf"), "-x", "1000", "-y", "700"],
                                               env=env, stdout=log, stderr=subprocess.STDOUT)
                    try:
                        deadline = time.monotonic() + 60
                        window = None
                        while time.monotonic() < deadline:
                            assert process.poll() is None, f"application exited: {process.returncode}"
                            candidates = xdo("search", "--onlyvisible", "--name",
                                             "^" + re.escape(expected_title) + "$", check=False)
                            if candidates:
                                window = candidates.splitlines()[-1]
                                break
                            time.sleep(0.25)
                        assert window, "board never loaded (successful-load title missing)"
                        xdo("windowactivate", "--sync", window)
                        # Survive after the parser has succeeded, then verify rendered content.
                        time.sleep(10)
                        assert process.poll() is None, "exited during survival check"
                        assert xdo("getwindowname", window) == expected_title
                        board = capture(window, evidence / f"loaded-{attempt}.png")
                        result["checks"].append(f"launch {attempt}: load fixture, render, survive 10s")
                        if attempt == 1:
                            xdo("key", "--clearmodifiers", "space")
                            time.sleep(1)
                            flipped = capture(window, evidence / "flipped.png")
                            difference = ImageChops.difference(board, flipped).convert("L")
                            changed = sum(count for value, count in enumerate(difference.histogram()) if value > 20)
                            assert changed > 500, f"board flip did not change rendered geometry: {changed}"
                            result["checks"].append("flip board changes rendered geometry")
                        quit_chord(window, xdo)
                        assert process.wait(timeout=15) == 0, "unclean quit"
                        result["checks"].append(f"launch {attempt}: clean keyboard quit")
                    finally:
                        if process.poll() is None:
                            process.terminate()
                            try:
                                process.wait(timeout=5)
                            except subprocess.TimeoutExpired:
                                process.kill()
                                process.wait()
            result["passed"] = True
    finally:
        (evidence / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

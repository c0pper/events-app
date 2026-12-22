#!/usr/bin/env python3
"""Drive a running Android device/emulator with adb for visual checks.

Commands:
  texts
  tap "text" [--exact]
  tapxy X Y
  type "text"
  key CODE
  swipe X1 Y1 X2 Y2 [MS]
  shot PATH
  wait "text" [TIMEOUT_S]
  reverse DEVICE_PORT HOST_PORT

Target selection: ANDROID_SERIAL if set, otherwise the single attached
"device" (offline entries are ignored). adb is resolved from ADB, PATH,
~/Android/Sdk/platform-tools, ~/Applications/platform-tools.
"""

from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path


def adb_path() -> str:
    candidates = [
        os.environ.get("ADB"),
        shutil.which("adb"),
        str(Path.home() / "Android/Sdk/platform-tools/adb"),
        str(Path.home() / "Applications/platform-tools/adb"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    sys.exit("adb not found: install Android platform-tools or set ADB")


def serial() -> str:
    env_serial = os.environ.get("ANDROID_SERIAL")
    if env_serial:
        return env_serial
    output = subprocess.run([adb_path(), "devices"], capture_output=True, text=True).stdout
    devices = []
    for line in output.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])
    if len(devices) == 1:
        return devices[0]
    if not devices:
        sys.exit("no online Android device; boot an emulator or set ANDROID_SERIAL")
    sys.exit(f"multiple devices ({', '.join(devices)}): export ANDROID_SERIAL")


def adb(*args: str) -> str:
    result = subprocess.run(
        [adb_path(), "-s", serial(), *args], capture_output=True, text=True
    )
    if result.returncode != 0:
        sys.exit(f"adb {' '.join(args)} failed: {result.stderr or result.stdout}")
    return result.stdout


def shell(*args: str) -> str:
    return adb("shell", *args)


def dump() -> list[dict]:
    """Visible accessibility nodes (text and/or content-desc) with centre points."""
    shell("uiautomator", "dump", "/sdcard/ui.xml")
    xml = shell("cat", "/sdcard/ui.xml")
    nodes = []
    for tag in re.findall(r"<node\b[^>]*>", xml):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        text = html.unescape(attrs.get("text", ""))
        desc = html.unescape(attrs.get("content-desc", ""))
        if not text and not desc:
            continue
        bounds = [int(value) for value in re.findall(r"\d+", attrs.get("bounds", ""))]
        if len(bounds) != 4:
            continue
        x1, y1, x2, y2 = bounds
        nodes.append(
            {
                "text": text,
                "desc": desc,
                "center": ((x1 + x2) // 2, (y1 + y2) // 2),
            }
        )
    return nodes


def find(nodes: list[dict], needle: str, exact: bool) -> dict | None:
    for node in nodes:
        for value in (node["text"], node["desc"]):
            if value and ((value == needle) if exact else (needle in value)):
                return node
    return None


def tap(x: int, y: int) -> None:
    shell("input", "tap", str(x), str(y))
    time.sleep(0.8)


def cmd_texts() -> None:
    for node in dump():
        label = node["text"] or ""
        if node["desc"]:
            label = f"{label} [desc: {node['desc']}]".strip()
        print(f"{label!r}: {node['center']}")


def cmd_tap(args: list[str]) -> None:
    exact = "--exact" in args
    remaining = [arg for arg in args if arg != "--exact"]
    if len(remaining) != 1:
        sys.exit("usage: tap [--exact] \"text\"")
    node = find(dump(), remaining[0], exact)
    if node is None:
        sys.exit(f"text not found: {remaining[0]!r}")
    x, y = node["center"]
    tap(x, y)
    print(f"tapped {remaining[0]!r} at ({x}, {y})")


def cmd_wait(args: list[str]) -> None:
    if not args or len(args) > 2:
        sys.exit("usage: wait \"text\" [timeout_s]")
    needle = args[0]
    timeout = float(args[1]) if len(args) > 1 else 15.0
    deadline = time.time() + timeout
    while time.time() < deadline:
        node = find(dump(), needle, exact=False)
        if node is not None:
            print(f"found {needle!r} at {node['center']}")
            return
        time.sleep(0.7)
    sys.exit(f"timed out waiting for {needle!r}")


def cmd_shot(path: str) -> None:
    result = subprocess.run(
        [adb_path(), "-s", serial(), "exec-out", "screencap", "-p"],
        capture_output=True,
    )
    if result.returncode != 0 or not result.stdout:
        sys.exit(f"screencap failed: {result.stderr.decode(errors='replace')}")
    Path(path).write_bytes(result.stdout)
    print(f"saved {path} ({len(result.stdout)} bytes)")


def cmd_type(text: str) -> None:
    shell("input", "text", text.replace(" ", "%s"))


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 1
    command, args = argv[0], argv[1:]
    if command == "texts":
        cmd_texts()
    elif command == "tap":
        cmd_tap(args)
    elif command == "tapxy":
        tap(int(args[0]), int(args[1]))
    elif command == "type":
        cmd_type(args[0])
    elif command == "key":
        shell("input", "keyevent", args[0])
    elif command == "swipe":
        ms = args[4] if len(args) > 4 else "500"
        shell("input", "swipe", args[0], args[1], args[2], args[3], ms)
        time.sleep(0.8)
    elif command == "shot":
        cmd_shot(args[0])
    elif command == "wait":
        cmd_wait(args)
    elif command == "reverse":
        print(adb("reverse", f"tcp:{args[0]}", f"tcp:{args[1]}"))
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

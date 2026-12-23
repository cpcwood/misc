#!/usr/bin/env python3
"""Set the Bing image of the day as the GNOME or macOS wallpaper."""

import datetime
import json
import os
import plistlib
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

MARKET = "en-GB"
KEEP = 30
MAX_BYTES = 30_000_000
DIR = Path.home() / "Pictures" / "Bing"
API = f"https://www.bing.com/HPImageArchive.aspx?format=js&idx=0&n=1&mkt={MARKET}"
MAC_STORE = Path.home() / "Library/Application Support/com.apple.wallpaper/Store/Index.plist"

# NSWorkspace via JXA rather than "tell System Events", which needs an Automation (TCC) grant
MAC_SET_DESKTOP = """
ObjC.import("AppKit");
function run(argv) {
  const url = $.NSURL.fileURLWithPath(argv[0]);
  const screens = $.NSScreen.screens;
  for (let i = 0; i < screens.count; i++) {
    $.NSWorkspace.sharedWorkspace.setDesktopImageURLForScreenOptionsError(url, screens.objectAtIndex(i), $({}), null);
  }
}
"""


def fail(message):
    sys.exit(f"daily-wallpaper: {message}")


def fetch(url, attempts=5, delay=30):
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                data = response.read(MAX_BYTES + 1)
        except OSError as error:
            if attempt == attempts:
                fail(f"{url}: {error}")
            time.sleep(delay)
            continue
        if len(data) > MAX_BYTES:
            fail(f"{url}: response larger than {MAX_BYTES} bytes")
        return data


def download(meta):
    date, urlbase = meta["startdate"], meta["urlbase"]
    if not re.fullmatch(r"[0-9]{8}", date):
        fail(f"unexpected startdate: {date}")
    if not re.fullmatch(r"/th\?id=OHR\.[A-Za-z0-9_.-]+", urlbase):
        fail(f"unexpected urlbase: {urlbase}")

    image = DIR / f"{date}.jpg"
    if image.is_file() and image.stat().st_size > 0:
        return image

    data = fetch(f"https://www.bing.com{urlbase}_UHD.jpg")
    if not data.startswith(b"\xff\xd8\xff"):
        fail("downloaded file is not a JPEG")
    part = image.with_suffix(".jpg.part")
    part.write_bytes(data)
    part.replace(image)
    image.with_suffix(".txt").write_text(f"{meta.get('title', '')}\n{meta.get('copyright', '')}\n")
    return image


def mac_desktops(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "Desktop" and isinstance(value, dict) and "Content" in value:
                yield value
            else:
                yield from mac_desktops(value)
    elif isinstance(node, list):
        for value in node:
            yield from mac_desktops(value)


def mac_desktop_url(desktop):
    try:
        return plistlib.loads(desktop["Content"]["Choices"][0]["Configuration"])["url"]["relative"]
    except Exception:
        return None


def sync_mac_spaces(image):
    target = image.as_uri()
    with MAC_STORE.open("rb") as f:
        index = plistlib.load(f)

    found = list(mac_desktops(index))
    if not found:
        raise RuntimeError(f"no Desktop entries in {MAC_STORE}")
    stale = [d for d in found if mac_desktop_url(d) != target]
    if not stale:
        return

    config = plistlib.dumps({"type": "imageFile", "url": {"relative": target}}, fmt=plistlib.FMT_BINARY)
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    for d in stale:
        d["Content"]["Choices"] = [
            {"Provider": "com.apple.wallpaper.choice.image", "Files": [], "Configuration": config}
        ]
        d["Content"]["Shuffle"] = "$null"
        d["LastSet"] = now

    tmp = MAC_STORE.with_name(MAC_STORE.name + ".tmp")
    with tmp.open("wb") as f:
        plistlib.dump(index, f, fmt=plistlib.FMT_BINARY)
    os.replace(tmp, MAC_STORE)
    subprocess.run(["/usr/bin/killall", "WallpaperAgent"], check=False)
    print(f"daily-wallpaper: updated {len(stale)} of {len(found)} wallpaper entries")


def set_mac_wallpaper(image):
    subprocess.run(
        ["/usr/bin/osascript", "-l", "JavaScript", "-e", MAC_SET_DESKTOP, str(image)],
        check=True,
    )
    # NSWorkspace only reaches the active Space, so per-Space entries in WallpaperAgent's store keep old images
    try:
        sync_mac_spaces(image)
    except Exception as error:
        print(f"daily-wallpaper: could not sync per-Space wallpapers: {error}", file=sys.stderr)


def set_wallpaper(image):
    if sys.platform == "darwin":
        set_mac_wallpaper(image)
        return
    for key in ("picture-uri", "picture-uri-dark"):
        subprocess.run(
            ["gsettings", "set", "org.gnome.desktop.background", key, image.as_uri()],
            check=True,
        )


def prune():
    for old in sorted(DIR.glob("*.jpg"), reverse=True)[KEEP:]:
        old.unlink()
        old.with_suffix(".txt").unlink(missing_ok=True)


def main():
    DIR.mkdir(parents=True, exist_ok=True)
    meta = json.loads(fetch(API))["images"][0]
    set_wallpaper(download(meta))
    prune()


if __name__ == "__main__":
    main()

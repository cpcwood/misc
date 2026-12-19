#!/usr/bin/env python3
"""Set the Bing image of the day as the GNOME wallpaper."""

import json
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


def set_wallpaper(image):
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

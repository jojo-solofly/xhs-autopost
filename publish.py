#!/usr/bin/env python3
"""Publish today's Xiaohongshu post (images + caption) into this repo.

The daily task runs this after it has made the PNG pages. The iPhone
shortcut then reads latest.json, saves the images to Photos, copies the
caption and opens Xiaohongshu.

Usage:
    python3 publish.py IMAGES_DIR FILE_PREFIX CAPTION_FILE [--date YYYY-MM-DD] [--no-push]

    IMAGES_DIR    folder holding FILE_PREFIX-1.png, FILE_PREFIX-2.png, ...
    FILE_PREFIX   the "file" value from content.json, e.g. 2026-12-25-ai
    CAPTION_FILE  text file with the whole caption to paste; line 1 is the title
"""
import argparse
import datetime
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parent
RAW = "https://raw.githubusercontent.com/jojo-solofly/xhs-autopost/main"
MAX_IMAGES = 18  # Xiaohongshu's limit for one note


def git(*args):
    subprocess.run(["git", "-C", str(REPO), *args], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("images_dir")
    ap.add_argument("file_prefix")
    ap.add_argument("caption_file")
    ap.add_argument("--date")
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args()

    date = a.date or datetime.datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        sys.exit(f"bad date: {date}")

    pat = re.compile(re.escape(a.file_prefix) + r"-(\d+)\.png$")
    found = []
    for p in Path(a.images_dir).iterdir():
        m = pat.fullmatch(p.name)
        if m:
            found.append((int(m.group(1)), p))
    found.sort()
    if not found:
        sys.exit(f"no images named {a.file_prefix}-N.png in {a.images_dir}")
    if len(found) > MAX_IMAGES:
        sys.exit(f"{len(found)} images, but a note holds at most {MAX_IMAGES}")

    caption = Path(a.caption_file).read_text(encoding="utf-8").strip()
    if not caption:
        sys.exit("caption is empty")
    title = caption.splitlines()[0].strip()

    dest = REPO / "posts" / date
    if dest.exists():
        shutil.rmtree(dest)  # a rerun on the same day replaces that day's post
    dest.mkdir(parents=True)
    names = []
    for i, (_, src) in enumerate(found, 1):
        name = f"{i:02d}.png"
        shutil.copyfile(src, dest / name)
        names.append(name)
    (dest / "caption.txt").write_text(caption + "\n", encoding="utf-8")

    latest = {
        "date": date,
        "title": title,
        "caption": caption,
        "count": len(names),
        "images": [f"{RAW}/posts/{date}/{n}" for n in names],
    }
    (REPO / "latest.json").write_text(
        json.dumps(latest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    git("add", "-A", "posts", "latest.json")
    git("-c", "user.name=Daily English Read", "-c", "user.email=daily-english-read@users.noreply.github.com",
        "commit", "-m", f"Post {date}: {title}")
    if not a.no_push:
        git("push", "origin", "HEAD:main")
    print(f"published {len(names)} images for {date}: {title}")


if __name__ == "__main__":
    main()

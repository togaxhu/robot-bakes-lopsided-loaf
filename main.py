#!/usr/bin/env python3
"""robot-bakes-lopsided-loaf — one image entry for make.fun.

A tiny earnest kitchen robot, dusted in flour with a flour mustache and
flour handprints on its belly, proudly presents its hilariously lopsided
sourdough: one side ballooned golden, the other slumped pale and flat.
Maximum pride, minimum loaf.

The picture (loaf.jpg, 1024x1024 JPEG) ships beside this program; running
it writes the image to /output/entry.png (or $MAKEFUN_OUTPUT_DIR).
Standard library only.
"""

import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(HERE, "loaf.jpg")


def output_path():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = os.path.join(os.getcwd(), "output")
        os.makedirs(out_dir, exist_ok=True)
    return os.path.join(out_dir, "entry.png")


def check_asset():
    """Refuse to emit anything the gate would reject: a whole JPEG
    (SOI..EOI markers present) of at most 1 MiB."""
    with open(ASSET, "rb") as fh:
        data = fh.read()
    if not (data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9")):
        raise SystemExit("loaf.jpg is not a whole JPEG")
    if len(data) > 1_048_576:
        raise SystemExit(f"loaf.jpg is {len(data)} bytes, over the 1 MiB gate")
    return len(data)


def main():
    check_asset()
    dest = output_path()
    shutil.copyfile(ASSET, dest)
    print(f"wrote {dest} ({os.path.getsize(dest)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

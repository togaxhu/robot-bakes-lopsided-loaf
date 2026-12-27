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

import hashlib
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(HERE, "loaf.jpg")


def output_candidates():
    """Directories to try, best first: the explicit override, the
    grader's /output, then ./output as a last resort. Duplicates are
    dropped so a repeated path is not retried pointlessly."""
    seen = []
    for cand in (
        os.environ.get("MAKEFUN_OUTPUT_DIR"),
        "/output",
        os.path.join(os.getcwd(), "output"),
    ):
        if cand and cand not in seen:
            seen.append(cand)
    return seen


# Start-of-frame markers carry the pixel dimensions. 0xC4 (DHT), 0xC8
# (reserved JPG) and 0xCC (DAC) sit in the same range but are not frames.
SOF_MARKERS = frozenset(
    (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
     0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF)
)


def jpeg_dimensions(data):
    """Walk the JPEG marker segments and return (width, height) from the
    first start-of-frame segment, or None if the segment structure is
    broken or no frame header appears before the scan data."""
    if not data.startswith(b"\xff\xd8"):
        return None
    pos = 2
    while pos + 1 < len(data):
        if data[pos] != 0xFF:
            return None
        # Skip 0xFF fill bytes padding the marker.
        while pos + 1 < len(data) and data[pos + 1] == 0xFF:
            pos += 1
        if pos + 1 >= len(data):
            return None
        marker = data[pos + 1]
        if marker == 0x00:  # stuffed byte, only valid inside scan data
            return None
        if marker == 0x01 or 0xD0 <= marker <= 0xD9:
            # Standalone markers (TEM, RSTn, SOI, EOI) have no payload.
            if marker == 0xD9:  # EOI before any frame: no image
                return None
            pos += 2
            continue
        if pos + 4 > len(data):
            return None
        seg_len = int.from_bytes(data[pos + 2:pos + 4], "big")
        if seg_len < 2 or pos + 2 + seg_len > len(data):
            return None
        if marker in SOF_MARKERS:
            # Payload: precision(1), height(2), width(2), components(1)...
            if seg_len < 8:
                return None
            height = int.from_bytes(data[pos + 5:pos + 7], "big")
            width = int.from_bytes(data[pos + 7:pos + 9], "big")
            return width, height
        if marker == 0xDA:  # start of scan before any frame header
            return None
        pos += 2 + seg_len
    return None


def check_asset():
    """Refuse to emit anything the gate would reject: a whole JPEG
    (SOI..EOI markers present), at most 1 MiB, exactly 1024x1024 as
    declared by its start-of-frame header. Returns the image bytes so
    the caller writes exactly what was validated."""
    with open(ASSET, "rb") as fh:
        data = fh.read()
    if not (data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9")):
        raise SystemExit("loaf.jpg is not a whole JPEG")
    if len(data) > 1_048_576:
        raise SystemExit(f"loaf.jpg is {len(data)} bytes, over the 1 MiB gate")
    dims = jpeg_dimensions(data)
    if dims is None:
        raise SystemExit("loaf.jpg has no readable JPEG frame header")
    if dims != (1024, 1024):
        raise SystemExit(
            f"loaf.jpg is {dims[0]}x{dims[1]}, gate requires 1024x1024"
        )
    return data


def write_atomically(data, out_dir):
    """Write data to <out_dir>/entry.png via a temp file in the same
    directory, fsynced then renamed over the destination, so an
    interrupted run never leaves a truncated entry.png behind.
    Returns the destination path; raises OSError on any failure and
    removes the temp file in that case."""
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")
    fd, tmp = tempfile.mkstemp(dir=out_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        # mkstemp creates the file 0600; the grader may read the
        # output as a different user, so widen before publishing.
        os.chmod(tmp, 0o644)
        os.replace(tmp, dest)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    # Best effort: make the rename itself durable. Some filesystems
    # refuse directory fsync; the file is already complete either way.
    try:
        dir_fd = os.open(out_dir, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except OSError:
        pass
    return dest


def main():
    data = check_asset()
    digest = hashlib.sha256(data).hexdigest()
    errors = []
    for out_dir in output_candidates():
        try:
            dest = write_atomically(data, out_dir)
        except OSError as exc:
            errors.append(f"{out_dir}: {exc}")
            continue
        with open(dest, "rb") as fh:
            written = fh.read()
        if hashlib.sha256(written).hexdigest() != digest:
            raise SystemExit(f"{dest} does not match loaf.jpg after writing")
        print(f"wrote {dest} ({len(written)} bytes, 1024x1024 JPEG)")
        return 0
    raise SystemExit(
        "could not write entry.png anywhere: " + "; ".join(errors)
    )


if __name__ == "__main__":
    sys.exit(main())

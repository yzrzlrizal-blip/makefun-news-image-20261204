#!/usr/bin/env python3
"""Entry program for make.fun news-image-20261204.

Copies the pre-rendered front page (entry.png, 1024x1024, under 1 MiB)
to the output directory as entry.png, verifying the copy byte for byte.
Runs with no network and no dependencies beyond the standard library.
"""
import hashlib
import os
import struct
import sys
import zlib

MAX_BYTES = 1048576
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def fail(message):
    print("error: " + message, file=sys.stderr)
    raise SystemExit(1)


def read_source():
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "entry.png")
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError as exc:
        fail("cannot read entry.png: " + str(exc))


def check_png(data):
    if len(data) > MAX_BYTES:
        fail("entry.png is %d bytes, over the 1048576-byte limit" % len(data))
    if data[:8] != PNG_MAGIC:
        fail("entry.png does not start with the PNG magic bytes")
    if len(data) < 33 or data[12:16] != b"IHDR":
        fail("entry.png has no IHDR chunk where expected")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        fail("entry.png is %dx%d, expected 1024x1024" % (width, height))
    # Walk every chunk and verify its CRC, so a truncated or
    # corrupted image fails here instead of reaching the judge.
    pos, seen_iend = 8, False
    while pos < len(data):
        if pos + 8 > len(data):
            fail("entry.png ends in the middle of a chunk header")
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 12 + length
        if end > len(data):
            fail("entry.png ends in the middle of a %s chunk" % ctype.decode("latin-1"))
        stored = struct.unpack(">I", data[end - 4:end])[0]
        actual = zlib.crc32(data[pos + 4:end - 4]) & 0xFFFFFFFF
        if stored != actual:
            fail("%s chunk CRC mismatch" % ctype.decode("latin-1"))
        if ctype == b"IEND":
            seen_iend = True
            if end != len(data):
                fail("entry.png has trailing bytes after IEND")
            break
        pos = end
    if not seen_iend:
        fail("entry.png has no IEND chunk")


def main():
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    data = read_source()
    check_png(data)
    os.makedirs(output_dir, exist_ok=True)
    target = os.path.join(output_dir, "entry.png")
    with open(target, "wb") as handle:
        handle.write(data)
    with open(target, "rb") as handle:
        written = handle.read()
    if written != data:
        fail("written entry.png differs from the source image")
    digest = hashlib.sha256(data).hexdigest()
    print("wrote %s (%d bytes, sha256 %s)" % (target, len(data), digest))


if __name__ == "__main__":
    main()

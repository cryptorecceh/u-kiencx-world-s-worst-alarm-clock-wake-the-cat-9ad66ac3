#!/usr/bin/env python3
"""Pinned by One Paw.

The world's most useless alarm clock has given up on ringing. It has
brought heavy machinery: a miniature yellow forklift, forks slid under
the chin of an enormous orange cat, the little clock at the wheel
screaming with both bells rattling. The cat, sunk into its pillow with
a drool bubble swelling at its mouth, does not open an eye. One huge
paw rests on the clock's bells and pins the whole operation down.

The picture ships in this repository as cat.jpg (1024x1024 JPEG). This
program checks it against the competition gate -- a whole JPEG, exactly
1024 by 1024 pixels, at most 1 MiB -- and writes it byte for byte to
/output/entry.png, deterministically, with no network and nothing but
the Python standard library. Set $ENTRY_OUT to write somewhere else
for a local preview instead.
"""

import os
import struct
import sys

MAX_BYTES = 1024 * 1024
WANT_WIDTH = 1024
WANT_HEIGHT = 1024
ASSET = "cat.jpg"


def frame_size(data):
    """Pull (width, height) out of a JPEG start-of-frame segment."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        raise ValueError("asset is not a JPEG: missing start marker")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG: expected marker at %d" % pos)
        marker = data[pos + 1]
        # Standalone markers carry no length field.
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        seg_len = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if seg_len < 2 or pos + 2 + seg_len > len(data):
            raise ValueError("truncated JPEG segment at offset %d" % pos)
        # SOF0..SOF15 hold the frame size, except DHT, JPG and DAC.
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:  # scan data starts; no frame header seen
            break
        pos += 2 + seg_len
    raise ValueError("no JPEG frame header found")


def load_picture():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, ASSET), "rb") as handle:
        return handle.read()


def check_gate(data):
    """Refuse anything the sealed scorer would call invalid."""
    if not data:
        raise ValueError("picture is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(
            "picture is %d bytes, over the 1 MiB gate" % len(data))
    if not data.endswith(b"\xff\xd9"):
        raise ValueError("picture is not a whole JPEG: no end marker")
    width, height = frame_size(data)
    if (width, height) != (WANT_WIDTH, WANT_HEIGHT):
        raise ValueError(
            "picture is %dx%d, gate wants %dx%d"
            % (width, height, WANT_WIDTH, WANT_HEIGHT))
    return width, height


def write_entry(data):
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    folder = os.path.dirname(out)
    if folder:
        os.makedirs(folder, exist_ok=True)
    # Write atomically: a crash mid-write must never leave a truncated
    # entry behind for the scorer to pick up.
    tmp = out + ".tmp"
    with open(tmp, "wb") as handle:
        handle.write(data)
    os.replace(tmp, out)
    return out


def main():
    data = load_picture()
    width, height = check_gate(data)
    out = write_entry(data)
    print("wrote %s %dx%d %d bytes" % (out, width, height, len(data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

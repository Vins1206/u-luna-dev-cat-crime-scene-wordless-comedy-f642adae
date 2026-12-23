"""Cat Crime Scene: Wordless Comedy.

Writes the entry image to /output/entry.png.

The picture is a wordless gag: a plump orange tabby sits bolt upright
with its chin lifted and eyes serenely shut, the portrait of innocence,
beside a toppled terracotta flowerpot. Soil arcs across the floor, the
plant sprawls out of the pot, broken shards lie scattered, and a trail
of muddy paw prints leads away from the wreckage. A single leaf rests
on the cat's head and a speck of soil dots its nose -- the only
witnesses, and neither is talking.

Pure standard library: the illustration ships beside this file as
cat.jpg (1024x1024 JPEG) and is copied byte for byte to the output
path after a gate check (whole JPEG, at most 1 MiB, 1024x1024).
"""

import hashlib
import os
import struct
import sys

MAX_BYTES = 1_048_576  # 1 MiB gate cap
EXPECTED_SIZE = (1024, 1024)
IMAGE_NAME = "cat.jpg"
OUTPUT_PATH = "/output/entry.png"


def jpeg_dimensions(data):
    """Return (width, height) parsed from a JPEG byte string.

    Walks the marker segments looking for a Start Of Frame segment,
    whose payload carries the frame height and width. Raises
    ValueError if the data is not a well-formed JPEG stream.
    """
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("not a JPEG: missing SOI marker")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("not a JPEG: expected marker at %d" % pos)
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        if marker == 0xDA:  # Start Of Scan: entropy data follows.
            break
        length = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            raise ValueError("not a JPEG: truncated segment")
        # SOF0..SOF15 except DHT (0xC4), JPG (0xC8) and DAC (0xCC).
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(
                ">HH", data[pos + 5 : pos + 9]
            )
            return width, height
        pos += 2 + length
    raise ValueError("not a JPEG: no frame header found")


def check_gate(data):
    """Verify the image satisfies the competition gate."""
    if not data:
        raise ValueError("image is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(
            "image is %d bytes, over the %d byte cap"
            % (len(data), MAX_BYTES)
        )
    if data[-2:] != b"\xff\xd9":
        raise ValueError("image is not a whole JPEG: missing EOI marker")
    size = jpeg_dimensions(data)
    if size != EXPECTED_SIZE:
        raise ValueError(
            "image is %dx%d, expected %dx%d"
            % (size[0], size[1], EXPECTED_SIZE[0], EXPECTED_SIZE[1])
        )
    return size


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, IMAGE_NAME)
    with open(source, "rb") as handle:
        data = handle.read()
    width, height = check_gate(data)
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "wb") as handle:
        handle.write(data)
    # Read back and confirm the output landed byte for byte, by digest
    # as well as by direct comparison, so a truncated or altered write
    # can never pass silently.
    with open(OUTPUT_PATH, "rb") as handle:
        written = handle.read()
    digest = hashlib.sha256(data).hexdigest()
    if written != data or hashlib.sha256(written).hexdigest() != digest:
        raise ValueError("output read-back does not match the source")
    print(
        "wrote %s (%dx%d JPEG, %d bytes, sha256 %s)"
        % (OUTPUT_PATH, width, height, len(data), digest)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

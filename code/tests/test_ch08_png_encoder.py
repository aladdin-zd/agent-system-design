import struct
import zlib

import pytest

from conftest import load_listing


@pytest.fixture(scope="module")
def write_png():
    return load_listing("ch08/png_encoder.py").write_png


def parse_chunks(png: bytes):
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    pos, chunks = 8, []
    while pos < len(png):
        (length,) = struct.unpack(">I", png[pos:pos + 4])
        tag = png[pos + 4:pos + 8]
        data = png[pos + 8:pos + 8 + length]
        (crc,) = struct.unpack(">I", png[pos + 8 + length:pos + 12 + length])
        assert crc == zlib.crc32(tag + data) & 0xFFFFFFFF
        chunks.append((tag, data))
        pos += 12 + length
    return chunks


def test_structure_and_header(write_png):
    chunks = parse_chunks(write_png(2, 1, bytes(range(8))))
    assert [t for t, _ in chunks] == [b"IHDR", b"IDAT", b"IEND"]
    assert struct.unpack(">IIBBBBB", chunks[0][1]) == (2, 1, 8, 6, 0, 0, 0)
    assert chunks[2][1] == b""


def test_pixels_round_trip(write_png):
    w, h = 3, 2
    raw = bytes((i * 7) % 256 for i in range(w * h * 4))
    chunks = dict(parse_chunks(write_png(w, h, raw)))
    scan = zlib.decompress(chunks[b"IDAT"])
    stride = w * 4
    assert len(scan) == h * (stride + 1)
    rows = [scan[y * (stride + 1):(y + 1) * (stride + 1)] for y in range(h)]
    assert all(r[0] == 0 for r in rows)  # filter type None
    assert b"".join(r[1:] for r in rows) == raw


def test_iend_chunk_is_canonical(write_png):
    assert write_png(1, 1, b"\0\0\0\0").endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82")

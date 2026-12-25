import struct
import zlib

def write_png(width: int, height: int, raw_rgba: bytes) -> bytes:
    """PNG encoder using only the standard library, for sandboxed workers."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    # PNG Signature: 89 50 4E 47 0D 0A 1A 0A
    header = b"\x89PNG\r\n\x1a\n"
    # IHDR: Width, Height, Bit depth (8), Color type (6 = RGBA), Compression (0), Filter (0), Interlace (0)
    ihdr = chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))

    # Prepend filter byte (0 = None) to each scanline
    stride = width * 4
    scanlines = bytearray()
    for y in range(height):
        scanlines.append(0)  # Filter type 0
        scanlines.extend(raw_rgba[y * stride : (y + 1) * stride])

    idat = chunk(b"IDAT", zlib.compress(scanlines, level=6))
    iend = chunk(b"IEND", b"")
    return header + ihdr + idat + iend

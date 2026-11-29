#!/usr/bin/env python3
"""make shot が保存した 32bit BMP を PNG にする（外部ライブラリ不要）。

使い方: python3 tools/bmp2png.py build/screenshot.bmp out.png [倍率] [x0,y0,x1,y1]
"""
import struct
import sys
import zlib


def main() -> None:
    src, dst = sys.argv[1], sys.argv[2]
    scale = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    crop = [int(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 else None

    b = open(src, "rb").read()
    off = struct.unpack_from("<I", b, 10)[0]
    w, h = struct.unpack_from("<ii", b, 18)
    bpp = struct.unpack_from("<H", b, 28)[0]
    assert bpp == 32, f"32bit BMP only (got {bpp})"
    flip = h > 0
    h = abs(h)

    rows = []
    for y in range(h):
        sy = h - 1 - y if flip else y
        base = off + sy * w * 4
        rows.append([tuple(b[base + x * 4 + 2 - c] for c in range(3)) for x in range(w)])
    if crop:
        x0, y0, x1, y1 = crop
        rows = [r[x0:x1] for r in rows[y0:y1]]

    raw = b"".join(
        b"\0" + bytes(v for p in r for _ in range(scale) for v in p)
        for r in rows
        for _ in range(scale)
    )
    width, height = len(rows[0]) * scale, len(rows) * scale

    def chunk(t: bytes, d: bytes) -> bytes:
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )
    open(dst, "wb").write(png)


if __name__ == "__main__":
    main()

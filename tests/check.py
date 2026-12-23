"""Integration tests for the compiled CLI. Only the Python standard library is needed."""

import random
import subprocess
import sys
import tempfile
from itertools import zip_longest
from pathlib import Path

EXE = (Path(sys.argv[1]) if len(sys.argv) > 1 else
       Path(__file__).resolve().parents[1] / "ByteGap.exe").resolve()
checks = 0


def check(args, code, output=None):
    global checks
    result = subprocess.run([EXE, *args], capture_output=True, timeout=15)
    actual = result.stdout.decode("ascii").splitlines()
    if (result.returncode != code or bool(result.stderr) != (code == 2)
            or (output is not None and actual != output)):
        raise AssertionError(f"{args!r} returned {result.returncode}, expected {code}\n"
                             f"stderr {result.stderr!r}\nactual {actual[:20]}\n"
                             f"expected {output and output[:20]}")
    checks += 1


def expected(a, b, mode):
    # A deliberately simple reference independent of ByteGap's block size.
    ranges = []
    for i, (x, y) in enumerate(zip_longest(a, b)):
        if x != y:
            if not ranges or ranges[-1][1] != i:
                ranges.append([i, i])
            ranges[-1][1] += 1
    if not ranges:
        return 0, [f"Identical | {len(a)} bytes"]

    def preview(data, start, stop):
        cells = [f"{data[i]:02X}" if i < len(data) else "--"
                 for i in range(start, min(start + 8, stop))]
        return " ".join(cells) + (" ..." if stop - start > 8 else "")

    limit = {"--summary": 0, "--all": len(ranges), "": 16}[mode]
    lines = [f"0x{i:08X}  +{j-i}  {preview(a, i, j)}  ->  {preview(b, i, j)}"
             for i, j in ranges[:limit]]
    if mode == "" and len(ranges) > 16:
        lines.append(f"... {len(ranges)-16} more ranges (use --all)")
    count = sum(j - i for i, j in ranges)
    lines.append(f"Different | bytes: {count} | ranges: {len(ranges)}"
                 f" | sizes: {len(a)} -> {len(b)}")
    return 1, lines


def comparisons():
    yield b"", b""
    yield b"", bytes(range(256))
    yield b"abc", b"a"
    yield b"\0\x01\x02\x03\x04\x05", b"\0\x21\x32\x03\xab\x05\xf1"
    yield b"abcXYZ", b"abc0123456789"
    yield b"012345678", bytes(9)
    yield bytes(65536), bytes(65536)
    yield bytes(65539), bytes(65534) + b"ABCD\0"
    yield bytes(65536), bytes(65535) + b"ab"
    yield bytes(131073), b"\xff" * 131073
    yield bytes(4096), b"\0\x80" * 2048
    rng = random.Random(2026)
    for _ in range(40):
        size = rng.randrange(1, 5000)
        a = rng.randbytes(size)
        b = bytearray(a)
        for _ in range(rng.randrange(1, 90)):
            i = rng.randrange(size)
            b[i:i+3] = rng.randbytes(rng.randrange(1, 7))
        yield a, b


with tempfile.TemporaryDirectory() as directory:
    left = Path(directory) / "önce 1.bin"
    right = Path(directory) / "sonra 2.bin"
    check(["--help"], 0)
    check([], 2, [])
    check(["--invalid", left, right], 2, [])
    check([left, right], 2, [])
    left.touch()
    check([left, right], 2, [])
    check(["--", left, left], 0, ["Identical | 0 bytes"])
    for a, b in comparisons():
        left.write_bytes(a)
        right.write_bytes(b)
        for mode in ("", "--summary", "--all"):
            check(([mode] if mode else []) + [left, right], *expected(a, b, mode))
print(f"{checks} checks passed")

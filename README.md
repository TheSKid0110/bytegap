# ByteGap

A small binary diff tool for Windows x64, written in [Order](https://github.com/TheSKid0110/order-lang). Compare two builds, inspect a save file before and after one change, or verify a file copy from a script.

## What changed between two builds?

Take a one-line Order program, `int main() { return 41; }`. Change 41 to 42 and rebuild. Here is what ByteGap found in a pair of builds with fixed timestamps.

```console
> ByteGap.exe example41.exe example42.exe
0x000000D9  +1  B6  ->  B7
0x00000549  +1  29  ->  2A
Different | bytes: 2 | ranges: 2 | sizes: 3584 -> 3584
```

The first byte changed in the PE checksum. The second changed in the instruction that loads the return value. Hexadecimal `29` is 41 and `2A` is 42. Offsets and header changes depend on the linker.

Each row gives the **zero-based hexadecimal offset**, **decimal length** and the first eight bytes of the changed range on each side. A missing byte appears as `--` and a longer range ends in `...`. Sizes and totals are decimal bytes.

## Usage

```powershell
.\ByteGap.exe "before save.dat" "after save.dat"
.\ByteGap.exe --all first.bin second.bin > changes.txt
.\ByteGap.exe --summary original.iso copy.iso
```

| Option | Output |
| --- | --- |
| Default | First 16 changed ranges, then totals |
| `--all` | Every changed range, then totals |
| `--summary` | Totals only |
| `--help` | Brief usage guide |

Use `--` before the two paths if the first filename matches an option. Reports go to standard output and errors go to standard error. Check `$LASTEXITCODE` in PowerShell.

| Exit code | Meaning |
| --- | --- |
| 0 | Identical files or help displayed |
| 1 | Files differ |
| 2 | Usage, file or output error |

## How it works

ByteGap opens both files read-only using the Windows Unicode APIs. It compares matching offsets in 64 KiB blocks and joins adjacent differences across block boundaries. A longer file's extra bytes count toward the total, even if they are all zero. Only the preview bytes of that extra tail need to be read.

The two input buffers and output buffer use a fixed 136 KiB combined. Offsets and lengths use 64-bit integers. The program calls Windows directly and requires no separate runtime.

Use regular files that are stable during comparison. ByteGap does not realign the data after an insertion or deletion. Adding a single byte near the beginning can make most later offsets differ.

## Build

Install [Order 0.10.1 Alpha](https://github.com/TheSKid0110/order-lang/releases/tag/v0.10.1-alpha) and the Visual Studio x64 build tools. Open an x64 Native Tools Command Prompt in this folder with `orderc` on your PATH.

```bat
orderc -O2 bytegap.ord -o ByteGap.exe
ByteGap.exe --help
```

The application is a single Order source file. It also uses syntax supported by Order 0.10.0 Alpha.

## Test

With Python 3.9 or newer, run the integration tests against the built executable.

```bat
python tests\check.py
```

The tests generate temporary files and compare the program's output and exit status with an independent byte-by-byte implementation. They cover empty files, unequal lengths, Unicode paths, differences crossing a block boundary, output limits and command-line errors.

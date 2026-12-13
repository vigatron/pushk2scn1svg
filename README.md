# pushk2scn1svg

[![C++](https://img.shields.io/badge/C%2B%2B-17-blue.svg)](https://isocpp.org/)
[![CMake](https://img.shields.io/badge/CMake-3.16+-green.svg)](https://cmake.org/)
[![CI](https://github.com/vigatron/pushk2scn1svg/actions/workflows/ci.yml/badge.svg)](https://github.com/vigatron/pushk2scn1svg/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Version](https://img.shields.io/badge/Version-0.2.0-orange.svg)](https://github.com/vigatron/pushk2scn1svg/releases)
[![Author](https://img.shields.io/badge/Author-V01G04A81-blueviolet.svg)](https://github.com/vigatron)
[![Date](https://img.shields.io/badge/Date-2026--11--13-lightgrey.svg)](https://github.com/vigatron/pushk2scn1svg/releases)

**Tool name** `pushk2scn1svg`

Author : V01G04A81 Viktor Glebov  
Source code : https://github.com/vigatron/pushk2scn1svg  
License : MIT

## Description

**Binary structure scanner that renders SVG "DNA" fingerprints and windowed byte-statistics reports.**

`pushk2scn1svg` reads a raw binary file (sprite sheets, tile cells, ROM dumps,
packed blobs — anything) and produces three self-contained SVG documents that
make the internal structure of the bytes visible to the human eye.

- Version: `0.2.0`
- Standard: C++17, CMake >= 3.16, no runtime dependencies
- Third-party code: four read-only git submodules under `src/extmods/`
  (see [External Dependencies](#external-dependencies))
- Tested on Linux x86-64; Windows code paths exist in `vhlibfsys` but are not
  verified



*window sheet* is produced: the data is split into blocks of
64, 128, 256 and 512 bytes, and every block is reduced to a few statistics
(min, max, range, number of distinct values, histogram).

![DNA spectrum example](docs/example7dnaspc.png)


For every byte value `0..255` the tool records where that value appears in the
source buffer, in two coordinate spaces:

- **ABS** — absolute offsets from the start of the file;
- **REL** — offsets counted from the first occurrence of the same value.

Positions are stored as one bit set per value (65 536 positions max) and
rendered as one horizontal "chromosome" row per byte value.

| ![DNA ABS](docs/example7dnaabs.png) | ![DNA REL](docs/example7dnarel.png) |
|---|---|
| ABS — absolute positions | REL — offsets from the first occurrence |




Typical uses: inspecting tile/sprite data (`data/*.cells`) before writing a
decoder; comparing two versions of the same asset (SHA-256 is printed on the
DNA sheets); finding padding, alignment and repetition in packed formats.

## Command Line

```text
pushk2scn1svg -fname <source-file> [-wndsz <2..256>] [-outfolder <folder>]
```

| Option | Default | Meaning |
|---|---|---|
| `-fname` | — (required) | Path to the binary file to analyse. |
| `-wndsz` | `128` | Window size in bytes, range `2..256`. |
| `-outfolder` | current directory | Folder for the three output SVG files. Created automatically (including nested paths) if missing. |
| `--version` | — | Prints the application version and exits. |

`-fname` must point to an existing regular file no larger than 65 536 bytes
(64 KiB); larger files are rejected before the output folder is created.
`-wndsz` must be a plain decimal integer: `abc`, `2x` and `int` overflow are
rejected by the argument parser, and values outside `2..256` are rejected by
the parser's range check. `-outfolder` is created automatically, including
missing parent directories; if creation fails, the tool exits with code `1`.
Full CLI rules are in [`docs/cli.md`](docs/cli.md).

```sh
./build/pushk2scn1svg -fname data/backobjs_recombo.cells -wndsz 128
./build/pushk2scn1svg -fname data/backobjs_recombo.cells -outfolder out
```

Output (written to the current working directory by default, or to
`-outfolder`):

```text
Data successfully saved to backobjs_recombo.cells_wnd.svg
Data successfully saved to backobjs_recombo.cells_dna_abs.svg
Data successfully saved to backobjs_recombo.cells_dna_rel.svg
```

Exit code `0` means all three documents were produced. Phase failures return
distinct non-zero codes: `1` command line, `3` source load, `4` ABS scan,
`5` REL scan, `6` WND render, `7` DNA ABS render, `8` DNA REL render.

`-wndsz` doubles as a minimum accepted source size and has no effect on the
window sheets: block sizes are hard-coded to `64, 128, 256, 512`.

## External Dependencies

All third-party code is vendored as read-only git submodules under
`src/extmods/` and linked as static libraries. None of them may be edited.

| Library | Version | Pinned commit | Source |
|---|---|---|---|
| `vhlibplatform` | 0.5.0 | `9f5ed6b` | https://github.com/vigatron/vhlibplatform |
| `vhlibargs` | 0.2.1 | `6c1a9e8` | https://github.com/vigatron/vhlibargs |
| `vhlibfsys` | 0.1.4 | `a3ec222` | https://github.com/vigatron/vhlibfsys |
| `vhlibsvg` | 0.1.0 | `5c6882f` | https://github.com/vigatron/vhlibsvg |

What each submodule provides:

- `vhlibplatform` — `verr` / `vok` error codes, `VHBits`, assertions.
- `vhlibargs` — the command-line parser (`VHCmdLineParser`, `VHCLIArgStr`,
  `VHCLIArgInt`, `VHCLIArgOpt`).
- `vhlibfsys` — `VHFile` and the `VHFSYS` static helpers (file/dir existence,
  recursive directory creation, filename extraction).
- `vhlibsvg` — `VHSVG`, `VHSVGRect` and string tools.

`.gitmodules` pins `branch = main` for every submodule, so
`git submodule update --remote` is safe to use. Updating a pin is a normal
code change: rebuild and rerun the CLI checks afterwards.

## Build

Build instructions (requirements, clone with submodules, configure, build
notes and a smoke test) are in **[docs/build.md](docs/build.md)**.

## Output documents

All three files are plain SVG with absolute coordinates, no external assets
and no embedded fonts. User-visible strings on the DNA sheets (source file
name and captions) are XML-escaped before insertion, so names containing `&`,
`<`, `>` or quotes produce valid XML.

- `<base>_wnd.svg` — window sheet: canvas 3200 x 2400 px, 100 px border, 2 x 4
  grid of block-size rows (left column: Section view, right column: Density
  view), data-type legend in the footer (7 columns x 4 rows, 28 type names).
- `<base>_dna_abs.svg` — absolute DNA map: canvas 2800 x 2600 px, 256 rows (one
  per byte value), each recorded position drawn as a 1 px vertical line at
  `pos * innerWidth / fileSize`.
- `<base>_dna_rel.svg` — relative DNA map: same layout, positions are offsets
  from the first occurrence of the same value (first occurrence at offset 0).

DNA sheet footers carry the source file name, size in bytes, SHA-256 (lower-case
hex, 64 characters) and local date/time in `%d-%b-%Y %H:%M` format.

## How it works

The pipeline is short and single-threaded:

1. **Parse CLI.** `VHAppCoreCfg::ParseArgs()` registers the keys with
   `vhlibargs`, which validates `-wndsz` (plain decimal integer, range
   `2..256`), checks that `-fname` is a regular file of at most 65 536 bytes,
   validates `-outfolder`, creates the output folder if needed, and derives
   the three output names.
2. **Load.** `VHAppCore::LoadSource()` delegates to
   `VHSrcDataArray::LoadSource()`, which reads the whole file in binary mode
   into `std::vector<uint8_t>`, records the size and computes SHA-256. The
   same `[wndsz, 65 536]` size window is enforced here again.
3. **Validate.** `VHAppCore::LoadSource()` checks that the buffer is at least
   `-wndsz` bytes; the upper bound of 65 536 bytes (64 KiB) was enforced during
   loading.
4. **Scan ABS.** `VHAppCore::ScanAbs()` runs the absolute scan: for each index
   `i`, `wscanabs[src[i]].putabs(i)`.
5. **Scan REL.** `VHAppCore::ScanRel()` runs the relative scan:
   `wscanrel[src[i]].putrel(i)` marks `i - firstPositionOf(src[i])`, including
   offset 0 for the first occurrence. `ScanAll()` is a convenience wrapper for
   both scans.
6. **Render window sheet.** For each block size the buffer is cut into blocks,
   each block is reduced to `VHBlockStat`, and both columns are drawn.
7. **Render DNA ABS / DNA REL.** One row per byte value; every set bit becomes
   a vertical line.
8. **Save.** Each document is accumulated in memory and written in one pass
   through `VHSvgTools::Save()`, which checks that the output file exists and
   ends with `</svg>`. Failed writes produce exit codes `6`/`7`/`8` instead
   of a silent success.

**Fingerprint storage.** `VHKeyFingerPrint` owns an 8192-byte bit set
(`65 536 / 8`) plus first and last position (`size_t`). One `VHWideRangeScan`
holds 256 of them, about 2 MB of heap per scan; the application keeps two scans
alive, so roughly 4 MB of scan state in total.

**Block statistics.** `VHBlockStat::scan()` walks a block once and computes
`_min`, `_max`, a histogram `spc[256]` saturated at 255 and `wght` — the number
of distinct values (capped at 255). Cost is linear in block size, so scanning
the file at four block sizes costs about four linear passes.

## Architecture

The project is split into small modules, one folder per component, under
`src/mods/`. The entry point `src/main.cpp` only wires `VHAppCore` calls.

```text
main.cpp
 └─ VHAppCore                       src/mods/vhappcore
     ├─ VHAppCoreCfg                src/mods/vhappcorecfg
     │   ├─ VHArgsParser            extmods/vhlibargs
     │   ├─ VHFSYS                  extmods/vhlibfsys
     │   └─ MAX_SOURCE_SIZE         src/mods/datasource
     ├─ VHSrcDataArray              src/mods/datasource
     │   ├─ std::filesystem, std::ifstream
     │   └─ VHSHA256                src/mods/vhsha256
     ├─ VHWideRangeScan x2          src/mods/widerange
     │   └─ VHKeyFingerPrint x256
     ├─ VHDocWnd                    src/mods/generatewnd
     │   ├─ VHBlockStat              src/mods/vhblockstat
     │   ├─ VHSVGDraw               src/mods/vhsvgdraw
     │   ├─ Colors                  src/mods/colors
     │   └─ VHSvgTools              src/mods/svgtools
     └─ VHDocDNA x2                 src/mods/generatedna
         ├─ VHWideRangeScan, VHKeyFingerPrint
         ├─ Colors                  src/mods/colors
         └─ VHSvgTools              src/mods/svgtools
```

`VHSVG` and `VHSVGRect` come from `extmods/vhlibsvg` and are used by both
generators. `VHLogger` (`dbg`) is a global diagnostic sink declared in
`src/mods/global`.

Layering rules: `datasource` and `widerange` know nothing about SVG;
`generatewnd` knows `VHSVGDraw` and `Colors`, `generatedna` knows `Colors`,
and the two generators do not know each other. Both use `VHSvgTools` for
XML-safe text and verified saving; `vhappcore` knows all of them.

## Documentation

- [Build](docs/build.md) — requirements, configure, build, smoke test.
- [Class reference](docs/class_reference.md) — per-class responsibilities and
  API.
- [Performance](docs/performance.md) — measured wall time, memory and output
  sizes.
- [Data limits and invariants](docs/data_limits.md) — processing limits and
  invariants.
- [Known limitations](docs/known_limitations.md) — current known issues.
- [Troubleshooting](docs/troubleshooting.md) — message / symptom table.
- [CLI contract](docs/cli.md) — syntax, options, parsing rules, validation and
  exit codes (`rules/CMDLine.md` is a local pointer to it).
- [CLI smoke test](tests/test_cli_smoke.py) — automated check of the CLI contract
  (`cmake --build build --target cli_smoke`); GitHub Actions runs it for
  gcc/clang in Debug and Release (`.github/workflows/ci.yml`).

## Repository layout

```text
CMakeLists.txt              build definition
README.md                   this file
.github/workflows/ci.yml    GitHub Actions CI (gcc/clang, Debug/Release)
data/                       sample binary assets
docs/                       deep-dive documentation (docs/cli.md — CLI contract)
rules/                      per-class requirement documents (local only, not tracked)
tests/                      CLI smoke test (tests/test_cli_smoke.py)
src/main.cpp                entry point
src/mods/                   first-party modules
  vhappcore/                application state
  vhappcorecfg/             CLI configuration
  datasource/               source buffer, SHA-256, size
  widerange/                fingerprints and scans
  vhblockstat/              VHBlockStat
  generatewnd/              window sheet generator
  generatedna/              DNA sheet generator
  vhsvgdraw/                drawing helpers for window sheet
  colors/                   SVG color palette
  vhlogger/                 logger
  vhsha256/                 SHA-256 implementation
  global/                   global `dbg` and debug helpers
src/extmods/                read-only git submodules
  vhlibplatform/            verr/vok, VHBits, assertions
  vhlibargs/                command-line parser
  vhlibfsys/                VHFile, VHFSYS
  vhlibsvg/                 VHSVG, VHSVGRect, string tools
```

## Performance

See [Performance](docs/performance.md) for details.

## Conventions

- C++17, `#pragma once`, no exceptions thrown explicitly in project code;
  errors use `verr` / `vok` / `verror()` / `verrmsg()` from `vhlibplatform`.
- Class `.hpp` and `.cpp` files live in `src/mods/<classname>/` where
  `<classname>` is the lower-case class name; the local `rules/` folder
  documents deviations (local-only, not tracked in git).
- Every class method should carry a Doxygen comment (`@brief`, `@param`,
  `@return`).
- `src/extmods/` is read-only: it contains git submodules and must never be
  edited, only read for API reference. The local `rules/` folder is the
  requirement source of truth for maintainers; code changes must keep the
  corresponding document in sync.

## License

This project is distributed under the [MIT License](https://opensource.org/licenses/MIT).

Copyright 2026 V01G04A81

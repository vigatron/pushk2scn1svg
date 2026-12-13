# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-13

### Added

- GitHub Actions CI (`.github/workflows/ci.yml`): builds with gcc and clang
  in Debug and Release on every push, pull request, tag `v*` and manual
  dispatch; runs the CLI smoke test and uploads its report as an artifact.
- Python CLI smoke test `tests/test_cli_smoke.py` (CMake target `cli_smoke`,
  also registered with `ctest`), replacing the former shell script. It checks
  exit codes for valid and rejected cases, produced SVG artifacts, XML
  well-formedness, the SHA-256 in DNA footers, `-wndsz` independence of the
  window sheet, nested `-outfolder` creation, the exact 65 536-byte size
  boundary, and `--version` consistency with `CMakeLists.txt`.
- `LICENSE` file (MIT) in the repository root.
- Build guide `docs/build.md` and the published CLI contract `docs/cli.md`
  (moved from the local `rules/CMDLine.md`).
- Example output screenshots `docs/example7dnaabs.png`,
  `docs/example7dnarel.png` and `docs/example7dnaspc.png`.
- `branch = main` pins for all four submodules in `.gitmodules`.

### Changed

- Maximum accepted source size raised from 32 KiB to 64 KiB (65 536 bytes).
  Fingerprint positions are now `size_t` instead of `uint16_t`
  (`VHKeyFingerPrint::MAX_RANGE` = `VHSrcDataArray::MAX_SOURCE_SIZE` = 64 KiB,
  kept in sync by `static_assert`); a source of exactly 65 536 bytes is
  accepted.
- Submodule updates: `vhlibargs` to 0.2.1 (`6c1a9e8`) — strict `-wndsz`
  integer parsing (`std::from_chars`, no trailing characters, no `int`
  overflow, range check) now lives in the library, so the local pre-validation
  workaround in `VHAppCoreCfg::ParseArgs()` was removed; `vhlibfsys` to 0.1.4
  (`a3ec222`).
- Per-class requirement documents (`rules/`) and `AGENTS.md` are no longer
  tracked in git; they are local-only files (see `.gitignore`).
- `--version` is generated from `PROJECT_VERSION` in `CMakeLists.txt`
  (`app_version.hpp`), and the smoke test verifies they match.

### Fixed

- `docs/cli.md`: running without arguments prints usage and exits with code
  `0` (help output, like `--version`); the document previously claimed an
  error code `1`.

### Removed

- `tests/cli_smoke.sh`, replaced by `tests/test_cli_smoke.py`.

### Known limitations

Carried over from 0.1.1 and documented in
[`docs/known_limitations.md`](docs/known_limitations.md): window-sheet scale
labels, the density view and the types legend have known rendering
inaccuracies; `-wndsz` acts as a minimum source size and does not change the
fixed 64/128/256/512-byte window blocks; diagnostics go to stdout.

## [0.1.1] - 2026-11-13

Previous release (`feb6d37`). See the git history and the previous GitHub
release for details.

[Unreleased]: https://github.com/vigatron/pushk2scn1svg/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/vigatron/pushk2scn1svg/compare/feb6d37...v0.2.0

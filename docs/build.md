# Build — pushk2scn1svg

How to configure, build and verify the project from source.

## 1. Requirements

| Component | Version / notes |
|---|---|
| Compiler | any C++17 compiler; verified with `g++-14` |
| CMake | `>= 3.16` |
| `git` | needed once, to fetch submodules |
| Runtime | no runtime dependencies (all four submodules are static libraries) |

Tested on Linux x86-64. `vhlibfsys` ships both a POSIX (`vhfile_unix.cpp`)
and a Win32 (`vhfile_win.cpp`) backend, but the Windows build is not verified.

## 2. Clone

```sh
git clone --recurse-submodules <repo-url> pushk2scn1svg
cd pushk2scn1svg
```

If the repository was cloned without submodules:

```sh
git submodule update --init --recursive
```

All four submodules live under `src/extmods/` and are read-only: they are
never modified by this project. Their pinned versions are listed in the
[External Dependencies](../README.md#external-dependencies) section of the
main README.

## 3. Configure and build

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
```

The executable is `build/pushk2scn1svg`.

## 4. Notes

- `CMAKE_BUILD_TYPE` is **not** forced by `CMakeLists.txt`. Without an
  explicit `Release` the build is unoptimised. A typical development setup
  uses `-DCMAKE_BUILD_TYPE=Debug`.
- `CMAKE_EXPORT_COMPILE_COMMANDS` is `ON`, so `build/compile_commands.json`
  is produced for clangd and IDE integration.
- The four submodules are added with `add_subdirectory()` and linked as
  static libraries: `vhlib_platform`, `vhlib_args`, `vhlib_fsys`,
  `vhlib_svg`.
- `vhlibfsys` exposes an optional `MYLIB_BUILD_TESTS` CMake option (default
  `OFF`), so its own unit tests are not built here.

## 5. Smoke test

```sh
./build/pushk2scn1svg --version
./build/pushk2scn1svg -fname data/backobjs_recombo.cells -wndsz 128
```

A successful run prints `Data successfully saved to ...` three times and
returns exit code `0`. CLI rules and exit codes are documented in
[cli.md](cli.md); troubleshooting is in [troubleshooting.md](troubleshooting.md).

## 6. Automated CLI smoke test

`tests/test_cli_smoke.py` checks the CLI contract from `docs/cli.md` against the
built binary. It runs every sample from `data/`, all rejected cases, verifies
the produced SVG (non-empty, well-formed, terminated by `</svg>`), the SHA-256
in the DNA footers, `-wndsz` independence of the window sheet, output
repeatability, and that `--version` matches `PROJECT_VERSION` in
`CMakeLists.txt`. Only the Python 3 standard library is required.

```sh
# via the CMake target
cmake --build build --target cli_smoke

# via ctest
ctest --test-dir build -R cli_smoke --output-on-failure

# standalone (no CMake needed)
./tests/test_cli_smoke.py --binary build/pushk2scn1svg
```

Results are written to `tmp/test-run/` (`SUMMARY.md`, `checks.log` and one
folder per scenario); the script exits with `0` only if every check passed,
`1` if a check failed and `2` on a setup error. Options: `--binary PATH`,
`--source-dir DIR`, `--out DIR`.

## 7. Continuous integration

`.github/workflows/ci.yml` builds the project on every push, pull request and
manual dispatch, in a matrix of `gcc`/`clang` and `Release`/`Debug`. Each job
checks out the submodules, runs the same `cli_smoke` test and publishes
`SUMMARY.md`, `checks.log` and `07-integrity.txt` as workflow artifacts.

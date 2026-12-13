#!/usr/bin/env python3
"""CLI smoke test for pushk2scn1svg.

Runs the command-line contract described in docs/cli.md against a built
binary: exit codes, produced artifacts, SVG well-formedness, footer SHA-256,
window-sheet independence from -wndsz and version consistency with CMakeLists.

All results are written to <out>/ (default: tmp/test-run) and a human readable
report is generated at <out>/SUMMARY.md. Exit code is 0 only if every check
passed, 1 if any check failed and 2 on a setup error.

Usage:
  tests/test_cli_smoke.py [--binary PATH] [--source-dir DIR] [--out DIR]
"""

from __future__ import annotations

import argparse
import datetime as _dt
import filecmp
import hashlib
import os
import re
import shutil
import subprocess
import sys
import xml.dom.minidom
from pathlib import Path

MAX_SIZE = 65536
TIMESTAMP_RE = re.compile(r"[0-9]{2}-[A-Za-z]{3}-[0-9]{4} [0-9]{2}:[0-9]{2}")
VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+")
CMAKE_VERSION_RE = re.compile(r"^project\(\S+ VERSION ([0-9][0-9.]*)")
FOOTER_SHA_RE = re.compile(r"[0-9a-f]{64}")


class SmokeTest:
    def __init__(self, binary: Path, source_dir: Path, out_dir: Path) -> None:
        self.binary = binary
        self.source_dir = source_dir
        self.out_dir = out_dir
        self.data_dir = source_dir / "data"
        self.log_path = out_dir / "checks.log"
        self.summary_path = out_dir / "SUMMARY.md"
        self.passed = 0
        self.failed = 0
        self.failures: list[str] = []
        self.app_version = ""
        self.valid_count = 0

    # ------------------------------------------------------------------ helpers
    def ok(self, name: str) -> None:
        self.passed += 1
        with self.log_path.open("a", encoding="utf-8") as log:
            log.write(f"PASS  {name}\n")

    def bad(self, name: str, message: str) -> None:
        self.failed += 1
        self.failures.append(f"- **{name}**: {message}")
        with self.log_path.open("a", encoding="utf-8") as log:
            log.write(f"FAIL  {name}: {message}\n")

    def check_exit(self, name: str, expected: int, actual: int) -> None:
        if actual == expected:
            self.ok(f"{name} (exit {actual})")
        else:
            self.bad(name, f"exit {actual}, expected {expected}")

    def check_true(self, name: str, condition: bool, message: str) -> None:
        if condition:
            self.ok(name)
        else:
            self.bad(name, message)

    def run(self, args: list[str], cwd: Path) -> tuple[int, bytes]:
        """Run the binary with cwd, capturing stdout and stderr together."""
        proc = subprocess.run(
            [str(self.binary), *args],
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        return proc.returncode, proc.stdout or b""

    @staticmethod
    def svg_ok(path: Path) -> bool:
        try:
            if path.stat().st_size == 0:
                return False
            with path.open("rb") as handle:
                handle.seek(-16, os.SEEK_END)
                return b"</svg>" in handle.read(16)
        except OSError:
            return False

    @staticmethod
    def read_text(path: Path) -> str:
        return path.read_text(encoding="utf-8", errors="replace")

    @staticmethod
    def strip_ts(path: Path) -> str:
        return TIMESTAMP_RE.sub("<TIMESTAMP>", SmokeTest.read_text(path))

    # ------------------------------------------------------------------ setup
    def prepare(self) -> None:
        if self.out_dir.exists():
            shutil.rmtree(self.out_dir)
        for sub in ("03-valid", "04-negative", "05-nested"):
            (self.out_dir / sub).mkdir(parents=True, exist_ok=True)
        self.log_path.write_text("", encoding="utf-8")

        binary_info = self.out_dir / "00-binary.txt"
        built = _dt.datetime.fromtimestamp(self.binary.stat().st_mtime)
        binary_info.write_text(
            f"binary     : {self.binary}\n"
            f"size       : {self.binary.stat().st_size} bytes\n"
            f"built      : {built.strftime('%d-%b-%Y %H:%M')}\n",
            encoding="utf-8",
        )

    # ------------------------------------------------------------------ checks
    def check_version(self) -> None:
        out_file = self.out_dir / "01-version.txt"
        rc, output = self.run(["--version"], cwd=self.out_dir)
        out_file.write_bytes(output)
        self.check_exit("version exit", 0, rc)

        lines = self.read_text(out_file).splitlines()
        self.app_version = lines[0] if lines else ""
        if VERSION_RE.match(self.app_version):
            self.ok(f"version format ({self.app_version})")
        else:
            self.bad("version format", f"'{self.app_version}'")

        cmake_version = ""
        cmake_path = self.source_dir / "CMakeLists.txt"
        if cmake_path.is_file():
            for line in self.read_text(cmake_path).splitlines():
                match = CMAKE_VERSION_RE.match(line)
                if match:
                    cmake_version = match.group(1)
                    break
        if cmake_version:
            self.check_true(
                f"version matches CMakeLists ({cmake_version})",
                self.app_version == cmake_version,
                f"{self.app_version} != {cmake_version}",
            )
        else:
            self.bad("CMakeLists version", "not found")

    def check_noargs(self) -> None:
        out_file = self.out_dir / "02-noargs.txt"
        rc, output = self.run([], cwd=self.out_dir)
        out_file.write_bytes(output)
        self.check_exit("no args exit", 0, rc)
        self.check_true(
            "usage printed",
            "pushk2scn1svg" in self.read_text(out_file),
            "usage text missing",
        )

    def check_valid_sources(self) -> None:
        valid_dir = self.out_dir / "03-valid"
        exitcodes = valid_dir / "exitcodes.txt"
        exitcodes.write_text("", encoding="utf-8")
        self.valid_count = 0

        for src in sorted(self.data_dir.iterdir()):
            if not src.is_file():
                continue
            size = src.stat().st_size
            if size > MAX_SIZE:
                continue
            name = src.name
            self.valid_count += 1

            rc, output = self.run(["-fname", str(src)], cwd=valid_dir)
            (valid_dir / f"{name}.out").write_bytes(output)
            with exitcodes.open("a", encoding="utf-8") as handle:
                handle.write(f"{rc} {name}\n")
            self.check_exit(f"run {name}", 0, rc)

            for kind in ("wnd", "dna_abs", "dna_rel"):
                artifact = valid_dir / f"{name}_{kind}.svg"
                self.check_true(
                    f"artifact {artifact.name}",
                    self.svg_ok(artifact),
                    "missing or not terminated by </svg>",
                )

        self.check_true(
            "found source files in data/",
            self.valid_count > 0,
            f"no files <= {MAX_SIZE} bytes",
        )

    def select_source(self) -> Path:
        exitcodes = self.out_dir / "03-valid" / "exitcodes.txt"
        name = ""
        if exitcodes.is_file():
            for line in self.read_text(exitcodes).splitlines():
                parts = line.split()
                if len(parts) >= 2 and parts[0] == "0":
                    name = parts[1]
                    break
        return self.data_dir / (name or "backobjs_recombo.cells")

    def negative(self, name: str, expected: int, args: list[str]) -> None:
        case_dir = self.out_dir / "04-negative" / name
        case_dir.mkdir(parents=True, exist_ok=True)
        rc, output = self.run(args, cwd=case_dir)
        (case_dir / "out.txt").write_bytes(output)
        (case_dir / "exit.txt").write_text(f"{rc}\n", encoding="utf-8")
        self.check_exit(f"negative {name}", expected, rc)

    def check_negative(self, src: Path) -> None:
        self.negative("wndsz_abc", 1, ["-fname", str(src), "-wndsz", "abc"])
        self.negative("wndsz_2x", 1, ["-fname", str(src), "-wndsz", "2x"])
        self.negative("wndsz_0", 1, ["-fname", str(src), "-wndsz", "0"])
        self.negative("wndsz_1", 1, ["-fname", str(src), "-wndsz", "1"])
        self.negative("wndsz_257", 1, ["-fname", str(src), "-wndsz", "257"])
        self.negative("wndsz_novalue", 1, ["-fname", str(src), "-wndsz"])
        self.negative("no_fname", 1, ["-wndsz", "64"])
        self.negative("missing_file", 1, ["-fname", "no_such_file.bin"])
        self.negative("dir_as_file", 1, ["-fname", str(self.data_dir)])
        self.negative("unknown_key", 1, ["-fname", str(src), "-bogus", "1"])

        # Oversized source: the file must live in the case folder, because the
        # tool resolves -fname relative to its own working directory. The
        # fixture is one byte above the limit, so the boundary itself stays
        # testable (06-max).
        too_big_dir = self.out_dir / "04-negative" / "too_big"
        too_big_dir.mkdir(parents=True, exist_ok=True)
        (too_big_dir / "too_big.bin").write_bytes(os.urandom(MAX_SIZE + 1))
        self.negative("too_big", 1, ["-fname", "too_big.bin"])

        # -outfolder occupied by a regular file must be rejected, not replaced.
        outfolder_dir = self.out_dir / "04-negative" / "outfolder_file"
        outfolder_dir.mkdir(parents=True, exist_ok=True)
        (outfolder_dir / "blockfile").write_bytes(b"")
        self.negative(
            "outfolder_file",
            1,
            ["-fname", str(src), "-outfolder", "blockfile"],
        )

        if os.name != "posix":
            self.ok("readonly_out (skipped: not POSIX)")
        elif hasattr(os, "geteuid") and os.geteuid() == 0:
            self.ok("readonly_out (skipped: running as root)")
        else:
            readonly_dir = self.out_dir / "04-negative" / "readonly_out" / "out"
            readonly_dir.mkdir(parents=True, exist_ok=True)
            try:
                readonly_dir.chmod(0o555)
                self.negative(
                    "readonly_out",
                    6,
                    ["-fname", str(src), "-outfolder", "out"],
                )
            finally:
                readonly_dir.chmod(0o755)

    def check_nested(self, src: Path) -> None:
        nested_dir = self.out_dir / "05-nested"
        target = nested_dir / "a" / "b" / "c"
        rc, output = self.run(
            ["-fname", str(src), "-outfolder", str(target)], cwd=nested_dir
        )
        (nested_dir / "run.out").write_bytes(output)
        self.check_exit("nested -outfolder exit", 0, rc)
        count = sum(
            1
            for path in target.glob("*.svg")
            if path.stat().st_size > 0
        )
        self.check_true(
            "nested -outfolder artifacts",
            count == 3,
            f"expected 3 SVG, got {count}",
        )

    def check_wndsz_independence(self, src: Path) -> None:
        base = src.name
        w32 = self.out_dir / "06-w32"
        w200 = self.out_dir / "06-w200"
        self.run(["-fname", str(src), "-wndsz", "32", "-outfolder", str(w32)],
                 cwd=self.out_dir)
        self.run(["-fname", str(src), "-wndsz", "200", "-outfolder", str(w200)],
                 cwd=self.out_dir)
        left = w32 / f"{base}_wnd.svg"
        right = w200 / f"{base}_wnd.svg"
        same = (
            left.is_file()
            and right.is_file()
            and filecmp.cmp(str(left), str(right), shallow=False)
        )
        self.check_true(
            "WND independent of -wndsz",
            same,
            "window sheets differ between -wndsz 32 and 200",
        )

    def check_max_size(self) -> None:
        # Exactly MAX_SIZE bytes must be accepted: positions cover 0..MAX_SIZE-1
        # and the 64 KiB bit set of a fingerprint is still addressable.
        max_dir = self.out_dir / "06-max"
        max_dir.mkdir(parents=True, exist_ok=True)
        (max_dir / "max.bin").write_bytes(b"\0" * MAX_SIZE)
        rc, output = self.run(["-fname", "max.bin"], cwd=max_dir)
        (max_dir / "run.out").write_bytes(output)
        self.check_exit(f"max size {MAX_SIZE} accepted", 0, rc)
        count = sum(
            1
            for path in max_dir.glob("*.svg")
            if path.stat().st_size > 0
        )
        self.check_true(
            "max size artifacts",
            count == 3,
            f"expected 3 SVG, got {count}",
        )

    def check_integrity(self, src: Path) -> None:
        valid_dir = self.out_dir / "03-valid"
        base = src.name
        lines = ["== XML well-formed (python3 xml.dom.minidom)"]

        for svg in sorted(valid_dir.glob("*.svg")):
            try:
                xml.dom.minidom.parse(str(svg))
            except Exception:  # noqa: BLE001 - any parse error is a FAIL line
                lines.append(f"FAIL {svg.name}")
            else:
                lines.append(f"OK   {svg.name}")

        source_sha = hashlib.sha256(src.read_bytes()).hexdigest()
        lines.extend(["", "== SHA-256 in DNA footers vs source file",
                      f"source            : {source_sha}"])
        for kind in ("dna_abs", "dna_rel"):
            footer = valid_dir / f"{base}_{kind}.svg"
            if not footer.is_file():
                continue
            match = FOOTER_SHA_RE.search(self.read_text(footer))
            if match:
                lines.append(f"{kind}      : {match.group(0)}")

        repeat_dir = self.out_dir / "07-repeat"
        self.run(["-fname", str(src), "-outfolder", str(repeat_dir)],
                 cwd=self.out_dir)
        original = valid_dir / f"{base}_dna_abs.svg"
        repeated = repeat_dir / f"{base}_dna_abs.svg"
        identical = (
            original.is_file()
            and repeated.is_file()
            and self.strip_ts(original) == self.strip_ts(repeated)
        )
        lines.extend(["", "== repeatability (timestamps normalised)",
                      "identical" if identical else "DIFFER"])

        integrity = "\n".join(lines) + "\n"
        (self.out_dir / "07-integrity.txt").write_text(integrity, encoding="utf-8")

        self.check_true(
            "all SVG are well-formed",
            "FAIL " not in integrity,
            "see 07-integrity.txt",
        )
        self.check_true(
            "footer SHA-256 matches source",
            source_sha in integrity,
            "see 07-integrity.txt",
        )
        self.check_true(
            "repeatable output",
            "identical" in lines,
            "repeated runs differ beyond timestamp",
        )

    # ------------------------------------------------------------------ report
    def write_summary(self) -> int:
        total = self.passed + self.failed
        success_rate = self.passed * 100 // total if total else 100
        run_at = _dt.datetime.now().strftime("%d-%b-%Y %H:%M")

        if self.failed == 0:
            result = f"**PASS** — all {self.passed} checks succeeded."
        else:
            failures = "\n".join(self.failures)
            result = f"**FAIL** — {self.failed} of {total} checks failed:\n{failures}"

        summary = f"""# CLI smoke test report

| Item | Value |
|---|---|
| Binary | `{self.binary}` |
| Version | `{self.app_version}` |
| Sources | `{self.data_dir}` ({self.valid_count} files) |
| Run at | {run_at} |
| Checks | {self.passed} passed, {self.failed} failed ({success_rate}%) |

## Result

{result}

## Layout

```text
00-binary.txt        binary path, size, build date
01-version.txt       --version output
02-noargs.txt        usage without arguments
03-valid/            SVG for every source in data/ + exitcodes.txt
04-negative/         one folder per rejected case (out.txt, exit.txt)
05-nested/           nested -outfolder creation
06-w32/, 06-w200/    -wndsz independence
06-max/              source of exactly {MAX_SIZE} bytes (upper limit)
07-integrity.txt     XML/SHA-256/repeatability
checks.log           one line per check (PASS/FAIL)
```
"""
        self.summary_path.write_text(summary, encoding="utf-8")

        print(f"CLI smoke test: {self.passed} passed, {self.failed} failed "
              f"({success_rate}%)")
        if self.failed:
            print("Failures:")
            for failure in self.failures:
                print(failure)
        print(f"Report: {self.summary_path}")
        return 0 if self.failed == 0 else 1

    # ------------------------------------------------------------------ driver
    def run_all(self) -> int:
        self.prepare()
        self.check_version()
        self.check_noargs()
        self.check_valid_sources()
        src = self.select_source()
        self.check_negative(src)
        self.check_nested(src)
        self.check_wndsz_independence(src)
        self.check_max_size()
        self.check_integrity(src)
        return self.write_summary()


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="CLI smoke test for pushk2scn1svg",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exit codes: 0 all checks passed, 1 checks failed, "
            "2 setup error."
        ),
    )
    parser.add_argument("--binary", help="path to the pushk2scn1svg binary")
    parser.add_argument("--source-dir", default=str(Path(__file__).resolve().parent.parent),
                        help="repository root (default: parent of tests/)")
    parser.add_argument("--out", help="output folder (default: <source-dir>/tmp/test-run)")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)

    source_dir = Path(args.source_dir).absolute()
    binary = Path(args.binary).absolute() if args.binary else source_dir / "build" / "pushk2scn1svg"
    out_dir = Path(args.out).absolute() if args.out else source_dir / "tmp" / "test-run"
    data_dir = source_dir / "data"

    if not binary.is_file() or not os.access(str(binary), os.X_OK):
        print(f"Binary not found or not executable: {binary}", file=sys.stderr)
        return 2
    if not data_dir.is_dir():
        print(f"Data directory not found: {data_dir}", file=sys.stderr)
        return 2

    return SmokeTest(binary, source_dir, out_dir).run_all()


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(2)

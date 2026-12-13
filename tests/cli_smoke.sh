#!/usr/bin/env bash
# ======================================================================================
# CLI smoke test for pushk2scn1svg
#
# Runs the command-line contract described in rules/CMDLine.md against a built
# binary: exit codes, produced artifacts, SVG well-formedness, footer SHA-256,
# window-sheet independence from -wndsz and version consistency with CMakeLists.
#
# All results are written to <out>/ (default: tmp/test-run) and a human readable
# report is generated at <out>/SUMMARY.md. Exit code is 0 only if every check
# passed, 2 on a setup error.
#
# Usage:
#   tests/cli_smoke.sh [--binary PATH] [--source-dir DIR] [--out DIR]
# ======================================================================================
set -u

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
SOURCE_DIR=$(cd -- "$SCRIPT_DIR/.." && pwd)
BINARY=""
OUT_DIR=""

while [ $# -gt 0 ]; do
    case "$1" in
        --binary)     BINARY=${2:-};                shift 2 ;;
        --source-dir) SOURCE_DIR=$(cd -- "${2:-.}" && pwd); shift 2 ;;
        --out)        OUT_DIR=${2:-};               shift 2 ;;
        -h|--help)    sed -n '2,16p' "${BASH_SOURCE[0]}"; exit 0 ;;
        *)            echo "Unknown option: $1" >&2; exit 2 ;;
    esac
done

[ -n "$BINARY" ]   || BINARY="$SOURCE_DIR/build/pushk2scn1svg"
[ -n "$OUT_DIR" ]  || OUT_DIR="$SOURCE_DIR/tmp/test-run"

DATA_DIR="$SOURCE_DIR/data"
LOG="$OUT_DIR/checks.log"
SUMMARY="$OUT_DIR/SUMMARY.md"
MAX_SIZE=32768

PASS=0
FAIL=0
FAILURES=""

# ---------------------------------------------------------------------------- helpers
ok()  { PASS=$((PASS + 1)); printf 'PASS  %s\n' "$1" >> "$LOG"; }
bad() { FAIL=$((FAIL + 1)); FAILURES="$FAILURES"$'\n'"- **$1**: $2"
        printf 'FAIL  %s: %s\n' "$1" "$2" >> "$LOG"; }

check_exit() { # name expected actual
    if [ "$3" = "$2" ]; then ok "$1 (exit $3)"
    else bad "$1" "exit $3, expected $2"; fi
}

check_true() { # name condition-ok message
    if [ "$2" = "0" ]; then ok "$1"; else bad "$1" "$3"; fi
}

svg_ok() { # path
    [ -s "$1" ] && tail -c 16 "$1" | grep -q '</svg>'
}

# Timestamp footer ("13-Dec-2026 03:11") makes repeated runs differ; normalise it.
strip_ts() { sed -E 's/[0-9]{2}-[A-Za-z]{3}-[0-9]{4} [0-9]{2}:[0-9]{2}/<TIMESTAMP>/g' "$1"; }

# ---------------------------------------------------------------------------- setup
[ -x "$BINARY" ] || { echo "Binary not found or not executable: $BINARY" >&2; exit 2; }
[ -d "$DATA_DIR" ] || { echo "Data directory not found: $DATA_DIR" >&2; exit 2; }

rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR/03-valid" "$OUT_DIR/04-negative" "$OUT_DIR/05-nested"
: > "$LOG"

printf 'binary     : %s\n' "$BINARY"   > "$OUT_DIR/00-binary.txt"
printf 'size       : %s bytes\n' "$(stat -c%s "$BINARY")" >> "$OUT_DIR/00-binary.txt"
printf 'built      : %s\n' "$(date -r "$BINARY" '+%d-%b-%Y %H:%M')" >> "$OUT_DIR/00-binary.txt"

# ---------------------------------------------------------------------------- 1. version
"$BINARY" --version > "$OUT_DIR/01-version.txt" 2>&1
check_exit "version exit" 0 "$?"

app_version=$(head -1 "$OUT_DIR/01-version.txt")
case "$app_version" in
    [0-9]*.[0-9]*.[0-9]*) ok "version format ($app_version)" ;;
    *)                     bad "version format" "'$app_version'" ;;
esac

cmake_version=$(sed -n 's/^project([^ ]* VERSION \([0-9][0-9.]*\).*/\1/p' \
                "$SOURCE_DIR/CMakeLists.txt" | head -1)
if [ -n "$cmake_version" ]; then
    if [ "$app_version" = "$cmake_version" ]; then
        ok "version matches CMakeLists ($cmake_version)"
    else
        bad "version vs CMakeLists" "$app_version != $cmake_version"
    fi
else
    bad "CMakeLists version" "not found"
fi

# ---------------------------------------------------------------------------- 2. no args
"$BINARY" > "$OUT_DIR/02-noargs.txt" 2>&1
check_exit "no args exit" 0 "$?"
grep -q 'pushk2scn1svg' "$OUT_DIR/02-noargs.txt"
check_true "usage printed" "$?" "usage text missing"

# ---------------------------------------------------------------------------- 3. valid inputs
: > "$OUT_DIR/03-valid/exitcodes.txt"
valid_count=0
for src in "$DATA_DIR"/*; do
    [ -f "$src" ] || continue
    size=$(stat -c%s "$src")
    [ "$size" -le "$MAX_SIZE" ] || continue
    name=$(basename "$src")
    valid_count=$((valid_count + 1))

    ( cd "$OUT_DIR/03-valid" && "$BINARY" -fname "$src" > "$name.out" 2>&1 )
    rc=$?
    echo "$rc $name" >> "$OUT_DIR/03-valid/exitcodes.txt"
    check_exit "run $name" 0 "$rc"

    for kind in wnd dna_abs dna_rel; do
        svg_ok "$OUT_DIR/03-valid/${name}_${kind}.svg"
        check_true "artifact ${name}_${kind}.svg" "$?" "missing or not terminated by </svg>"
    done
done
[ "$valid_count" -gt 0 ]
check_true "found source files in data/" "$?" "no files <= $MAX_SIZE bytes"

# ---------------------------------------------------------------------------- 4. negative
neg() { # name expected-exit -- args...
    local name=$1 expected=$2; shift 2
    local dir="$OUT_DIR/04-negative/$name"
    mkdir -p "$dir"
    ( cd "$dir" && "$BINARY" "$@" > out.txt 2>&1 )
    local rc=$?
    echo "$rc" > "$dir/exit.txt"
    check_exit "negative $name" "$expected" "$rc"
}

src=$(awk '$1 == 0 { print $2; exit }' "$OUT_DIR/03-valid/exitcodes.txt")
src="$DATA_DIR/${src:-backobjs_recombo.cells}"

neg wndsz_abc      1 -fname "$src" -wndsz abc
neg wndsz_2x       1 -fname "$src" -wndsz 2x
neg wndsz_0        1 -fname "$src" -wndsz 0
neg wndsz_1        1 -fname "$src" -wndsz 1
neg wndsz_257      1 -fname "$src" -wndsz 257
neg wndsz_novalue  1 -fname "$src" -wndsz
neg no_fname       1 -wndsz 64
neg missing_file   1 -fname no_such_file.bin
neg dir_as_file    1 -fname "$DATA_DIR"
neg unknown_key    1 -fname "$src" -bogus 1

# Oversized source: the file must live in the case folder, because the tool
# resolves -fname relative to its own working directory.
mkdir -p "$OUT_DIR/04-negative/too_big"
head -c $((MAX_SIZE + 7328)) /dev/urandom > "$OUT_DIR/04-negative/too_big/too_big.bin"
neg too_big        1 -fname too_big.bin

# -outfolder occupied by a regular file must be rejected, not replaced.
mkdir -p "$OUT_DIR/04-negative/outfolder_file"
: > "$OUT_DIR/04-negative/outfolder_file/blockfile"
neg outfolder_file 1 -fname "$src" -outfolder blockfile

if [ "$(id -u)" != "0" ]; then
    mkdir -p "$OUT_DIR/04-negative/readonly_out/out"
    chmod 555 "$OUT_DIR/04-negative/readonly_out/out"
    neg readonly_out 6 -fname "$src" -outfolder out
    chmod 755 "$OUT_DIR/04-negative/readonly_out/out"
else
    ok "readonly_out (skipped: running as root)"
fi

# ---------------------------------------------------------------------------- 5. nested folder
"$BINARY" -fname "$src" -outfolder "$OUT_DIR/05-nested/a/b/c" > "$OUT_DIR/05-nested/run.out" 2>&1
check_exit "nested -outfolder exit" 0 "$?"
nested=0
for f in "$OUT_DIR"/05-nested/a/b/c/*.svg; do [ -s "$f" ] && nested=$((nested + 1)); done
[ "$nested" -eq 3 ]
check_true "nested -outfolder artifacts" "$?" "expected 3 SVG, got $nested"

# ---------------------------------------------------------------------------- 6. -wndsz independence
"$BINARY" -fname "$src" -wndsz 32  -outfolder "$OUT_DIR/06-w32"  >/dev/null 2>&1
"$BINARY" -fname "$src" -wndsz 200 -outfolder "$OUT_DIR/06-w200" >/dev/null 2>&1
base=$(basename "$src")
w32="$OUT_DIR/06-w32/${base}_wnd.svg"
w200="$OUT_DIR/06-w200/${base}_wnd.svg"
[ -f "$w32" ] && [ -f "$w200" ] && cmp -s "$w32" "$w200"
check_true "WND independent of -wndsz" "$?" "window sheets differ between -wndsz 32 and 200"

# ---------------------------------------------------------------------------- 7. integrity
{
    echo "== XML well-formed (python3 xml.dom.minidom)"
    if command -v python3 >/dev/null 2>&1; then
        for f in "$OUT_DIR"/03-valid/*.svg; do
            if python3 -c "import xml.dom.minidom,sys;xml.dom.minidom.parse(sys.argv[1])" "$f" 2>/dev/null; then
                echo "OK   $(basename "$f")"
            else
                echo "FAIL $(basename "$f")"
            fi
        done
    else
        echo "skipped: python3 not found"
    fi
    echo
    echo "== SHA-256 in DNA footers vs source file"
    if command -v sha256sum >/dev/null 2>&1; then
        echo "source            : $(sha256sum "$src" | cut -d' ' -f1)"
        for kind in dna_abs dna_rel; do
            f="$OUT_DIR/03-valid/${base}_${kind}.svg"
            [ -f "$f" ] || continue
            echo "${kind}      : $(grep -o '[0-9a-f]\{64\}' "$f" | head -1)"
        done
    else
        echo "skipped: sha256sum not found"
    fi
    echo
    echo "== repeatability (timestamps normalised)"
    "$BINARY" -fname "$src" -outfolder "$OUT_DIR/07-repeat" >/dev/null 2>&1
    if cmp -s <(strip_ts "$OUT_DIR/03-valid/${base}_dna_abs.svg") \
              <(strip_ts "$OUT_DIR/07-repeat/${base}_dna_abs.svg"); then
        echo "identical"
    else
        echo "DIFFER"
    fi
} > "$OUT_DIR/07-integrity.txt"

if command -v python3 >/dev/null 2>&1; then
    grep -q '^FAIL ' "$OUT_DIR/07-integrity.txt"
    check_true "all SVG are well-formed" "$((! $?))" "see 07-integrity.txt"
else
    ok "SVG well-formedness (skipped: python3 not found)"
fi

if command -v sha256sum >/dev/null 2>&1; then
    src_sha=$(sha256sum "$src" | cut -d' ' -f1)
    grep -q "$src_sha" "$OUT_DIR/07-integrity.txt"
    check_true "footer SHA-256 matches source" "$?" "see 07-integrity.txt"
else
    ok "footer SHA-256 (skipped: sha256sum not found)"
fi

grep -q '^identical$' "$OUT_DIR/07-integrity.txt"
check_true "repeatable output" "$?" "repeated runs differ beyond timestamp"

# ---------------------------------------------------------------------------- report
success_rate=100
total=$((PASS + FAIL))
[ "$total" -gt 0 ] && success_rate=$((PASS * 100 / total))

{
    echo "# CLI smoke test report"
    echo
    echo "| Item | Value |"
    echo "|---|---|"
    echo "| Binary | \`$BINARY\` |"
    echo "| Version | \`$app_version\` |"
    echo "| Sources | \`$DATA_DIR\` ($valid_count files) |"
    echo "| Run at | $(date '+%d-%b-%Y %H:%M') |"
    echo "| Checks | $PASS passed, $FAIL failed ($success_rate%) |"
    echo
    echo "## Result"
    echo
    if [ "$FAIL" -eq 0 ]; then
        echo "**PASS** — all $PASS checks succeeded."
    else
        echo "**FAIL** — $FAIL of $total checks failed:$FAILURES"
    fi
    echo
    echo "## Layout"
    echo
    echo '```text'
    echo "00-binary.txt        binary path, size, build date"
    echo "01-version.txt       --version output"
    echo "02-noargs.txt        usage without arguments"
    echo "03-valid/            SVG for every source in data/ + exitcodes.txt"
    echo "04-negative/         one folder per rejected case (out.txt, exit.txt)"
    echo "05-nested/           nested -outfolder creation"
    echo "06-w32/, 06-w200/    -wndsz independence"
    echo "07-integrity.txt     XML/SHA-256/repeatability"
    echo "checks.log           one line per check (PASS/FAIL)"
    echo '```'
} > "$SUMMARY"

printf 'CLI smoke test: %d passed, %d failed (%d%%)\n' "$PASS" "$FAIL" "$success_rate"
[ "$FAIL" -eq 0 ] || printf 'Failures:%s\n' "$FAILURES"
printf 'Report: %s\n' "$SUMMARY"

[ "$FAIL" -eq 0 ]

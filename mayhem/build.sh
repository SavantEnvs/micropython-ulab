#!/usr/bin/env bash
#
# mayhem/build.sh — build this repo's fuzz harness(es). EDIT per repo.
#
# Runs inside the commit image (mayhem/Dockerfile) as `mayhem` in /mayhem. The base image
# (ghcr.io/savantenvs/base) already exports the build contract — use these, don't redefine:
#   CC, CXX             stock clang / clang++
#   LIB_FUZZING_ENGINE  -fsanitize=fuzzer   (link into each harness that has a LLVMFuzzer entry)
#   SANITIZER_FLAGS     -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer
#                       (ASan + UBSan, both set to HALT — so Mayhem catches memory AND UB defects)
#   DEBUG_FLAGS         -g -gdwarf-3   (DWARF debug info — always on for fuzz/standalone builds,
#                       independent of the sanitizer off-switch; DWARF version must be < 4)
#   RUST_DEBUG_FLAGS    -C debuginfo=2 -C force-frame-pointers=yes -C llvm-args=-gdwarf-3
#                       (thread through RUSTFLAGS on every cargo-fuzz build)
#   GO_DEBUG_FLAGS      -gcflags=all=-N -l
#                       (thread through go build / go-fuzz-build so the linked ELF keeps symbols)
#   SRC                 /mayhem (the repo source)
#
# Contract: build EVERYTHING here — one runnable binary per fuzz harness, AND the project's test
# suite (so mayhem/test.sh only has to RUN it, never compile). Keep it ADDITIVE (build upstream as
# upstream documents; don't edit upstream files). IMPORTANT: build the PROJECT ITSELF with
# $SANITIZER_FLAGS and $DEBUG_FLAGS (not just the harness) so the fuzzed code is instrumented
# AND carries DWARF < 4 symbols — otherwise ASan/UBSan only see the harness, not the library
# you're trying to find bugs in, and backtraces won't resolve project source lines. Build the TEST
# suite with the project's NORMAL flags (a clean, independent build) so test.sh stays an honest
# functional oracle and won't false-fail on benign UB. Leave the test binary/runner where test.sh
# expects it.
set -euo pipefail

# clang rejects SOURCE_DATE_EPOCH='' (empty) — it must be unset or a valid integer.
[ -n "${SOURCE_DATE_EPOCH:-}" ] || unset SOURCE_DATE_EPOCH

# Build knobs come from the ENVIRONMENT (overridable), with sane defaults — no if-statements,
# just parameter-expansion fallbacks. Default sanitizers are the base's ASan+UBSan (halting); override
# per build via the Dockerfile's `--build-arg SANITIZER_FLAGS="..."`.
# NB: SANITIZER_FLAGS uses `=` (no colon) on purpose — `=` only fills when the var is UNSET, so an
# explicit EMPTY value (`--build-arg SANITIZER_FLAGS=`) is honored and builds with NO sanitizers
# (useful when you want the program's natural crash / full backtrace, not an ASan report). The other
# knobs use `:=` (default on empty too). MAYHEM_JOBS sets build parallelism (falls back to nproc).
: "${SANITIZER_FLAGS=-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer}"
# DEBUG_FLAGS carries DWARF debug info INDEPENDENTLY of the sanitizer off-switch (so an empty
# SANITIZER_FLAGS still yields DWARF symbols). DWARF MUST be < 4 (Mayhem triage can't read >=4); clang-19's
# plain `-g` emits DWARF-5, so `-gdwarf-3` is explicit. Apply $DEBUG_FLAGS to the fuzz/harness/standalone
# builds (NOT the test/oracle build). Rust/Go carry the same intent via their language flags below.
: "${DEBUG_FLAGS:=-g -gdwarf-3}"
: "${RUST_DEBUG_FLAGS:=-C debuginfo=2 -C force-frame-pointers=yes -C llvm-args=-gdwarf-3}"
: "${GO_DEBUG_FLAGS:=-gcflags=all=-N -l}"
: "${CC:=clang}" ; : "${CXX:=clang++}" ; : "${LIB_FUZZING_ENGINE:=-fsanitize=fuzzer}"
: "${MAYHEM_JOBS:=$(nproc)}"
# COVERAGE_FLAGS: empty by default → no effect on the normal oracle build. Set it via the Dockerfile's
# `--build-arg COVERAGE_FLAGS="-fprofile-instr-generate -fcoverage-mapping"` to instrument the TEST
# build for source-coverage measurement (how much of the project the test suite actually exercises —
# a quality signal for the oracle; complements the anti-reward-hack sabotage check). APPEND it to the
# test build's compile+link flags in step 3 (NOT the fuzz build); after `test.sh` runs, merge with
# `llvm-profdata` and report with `llvm-cov`. Empty value is honored (`=`, not `:=`).
: "${COVERAGE_FLAGS=}"
export SANITIZER_FLAGS DEBUG_FLAGS RUST_DEBUG_FLAGS GO_DEBUG_FLAGS CC CXX LIB_FUZZING_ENGINE MAYHEM_JOBS COVERAGE_FLAGS

cd "$SRC"

# ulab is a MicroPython USER_C_MODULE (code/micropython.mk): it has no library or CLI of its own, its
# only interface is the Python API of an interpreter built with it. Upstream's build.sh clones
# MicroPython and builds the unix port with USER_C_MODULES=<this repo>; we do the same from the pinned
# in-image copy ($MICROPYTHON_SRC, see mayhem/Dockerfile), out of tree under mayhem/out/ (gitignored).
: "${MICROPYTHON_SRC:=/opt/toolchains/deps/micropython-1.29.0/src}"
OUT="$SRC/mayhem/out"
mkdir -p "$OUT/bin"

TARGETS="load loadtxt ops create index numerical fft linalg signal script"

mpmake() {
  # No SSL/btree/ffi/threads (no submodules needed), no frozen modules (no mpy-cross needed).
  # CWARN drops upstream's -Werror: clang warns where MicroPython's gcc-tuned code does not.
  make -C "$MICROPYTHON_SRC/ports/unix" -f Makefile -f "$SRC/mayhem/fuzz.mk" -j"$MAYHEM_JOBS" \
    USER_C_MODULES="$SRC" FROZEN_MANIFEST= MICROPY_PY_FFI=0 MICROPY_PY_BTREE=0 \
    MICROPY_PY_SSL=0 MICROPY_SSL_MBEDTLS=0 STRIP=: CWARN="-Wall" \
    COPT="-O1" "$@"
}

# 1) Fuzz build: one in-process libFuzzer binary per target. MicroPython + ulab (ULAB_MAX_DIMS=4,
#    upstream CI's widest) is compiled with SanCov (-fsanitize=fuzzer-no-link), ASan + UBSan (halting)
#    and DWARF 3, with the unix port's main() renamed to mp_unix_main() (mayhem/fuzz.mk). The harness
#    mayhem/fuzz_ulab.c calls it once per input with that target's driver (mayhem/drivers/fuzz_<t>.py,
#    compiled in through the generated ulab_drivers.h). MicroPython's nlr/GC need stack-use-after-return
#    off (the fake stack breaks its setjmp-based non-local returns: "FATAL: uncaught NLR"); this is a
#    compile flag, so no runtime ASAN_OPTIONS are needed. Threads are off: the port's mp_thread_init()
#    creates a pthread key on every call and would run out of keys after ~1000 inputs.
ASAN_EXTRA=""
# UBSan relaxation (only these checks; ASan and the rest of UBSan stay halting): MicroPython's own core
# does `NULL + 0` pointer arithmetic on empty maps/arrays (py/map.c:193 on every script start), so
# pointer-overflow would abort every input before ulab runs; and it calls callbacks through generic
# `void (*)(void *)` pointers (py/runtime.c:223 mp_lexer_free on every exception), which -fsanitize=function
# flags.
UBSAN_RELAX=""
case "$SANITIZER_FLAGS" in *undefined*) UBSAN_RELAX="-fno-sanitize=pointer-overflow,function" ;; esac
case "$SANITIZER_FLAGS" in *address*) ASAN_EXTRA="-fsanitize-address-use-after-return=never" ;; esac
FUZZ_CFLAGS="$SANITIZER_FLAGS $UBSAN_RELAX $ASAN_EXTRA $DEBUG_FLAGS -fsanitize=fuzzer-no-link"

# Driver sources as C strings (generated, under the gitignored mayhem/out/).
mkdir -p "$OUT/gen"
python3 - "$SRC/mayhem/drivers" "$OUT/gen/ulab_drivers.h.tmp" $TARGETS <<'PY'
# Each entry is one complete program for `micropython -c`: it installs fz.py as module `fz`, then runs
# the driver as __main__. (Sources can't go in sys.argv: MicroPython interns argv items as qstrs,
# which are capped at 255 bytes.)
import sys
src, out, names = sys.argv[1], sys.argv[2], sys.argv[3:]
def read(path):
    return open(path, encoding='utf-8').read()
def clit(text):
    return '"' + ''.join('\\%03o' % b if b < 32 or b > 126 or b in (34, 63, 92) else chr(b)
                         for b in text.encode('utf-8')) + '"'
boot = (
    "import sys\n"
    "_g = {'__name__': 'fz'}\n"
    "exec(%r, _g)\n"
    "class _Mod:\n"
    "    pass\n"
    "_m = _Mod()\n"
    "for _k in _g:\n"
    "    setattr(_m, _k, _g[_k])\n"
    "sys.modules['fz'] = _m\n"
    "del _g, _m, _k, _Mod\n"
    "exec(%r, {'__name__': '__main__'})\n"
)
fz = read(src + '/fz.py')
with open(out, 'w') as f:
    f.write('// generated by mayhem/build.sh from mayhem/drivers/*.py\n')
    f.write('static const char *const ulab_drivers[] = {\n')
    for n in names:
        f.write('  %s, /* fuzz_%s.py */\n' % (clit(boot % (fz, read('%s/fuzz_%s.py' % (src, n)))), n))
    f.write('};\n')
PY
cmp -s "$OUT/gen/ulab_drivers.h.tmp" "$OUT/gen/ulab_drivers.h" 2>/dev/null \
  || mv -f "$OUT/gen/ulab_drivers.h.tmp" "$OUT/gen/ulab_drivers.h"
rm -f "$OUT/gen/ulab_drivers.h.tmp"

$CC $SANITIZER_FLAGS $DEBUG_FLAGS -c "$SRC/mayhem/lsan_off.c" -o "$OUT/lsan_off.o"
$CC $SANITIZER_FLAGS $DEBUG_FLAGS -x c -c "$STANDALONE_FUZZ_MAIN" -o "$OUT/standalone_main.o"
i=0
for t in $TARGETS; do
  $CC $FUZZ_CFLAGS -DULAB_DRIVER=$i -I"$OUT/gen" -c "$SRC/mayhem/fuzz_ulab.c" -o "$OUT/harness_$t.o"
  # libFuzzer binary (PROG is relative to BUILD; make only relinks, the objects are shared). The
  # harness object is not a make prerequisite, so drop the old links to always relink.
  rm -f "$OUT/fuzz/ulab-$t" "$OUT/fuzz/ulab-$t-standalone"
  mpmake CC="$CC" BUILD="$OUT/fuzz" PROG="ulab-$t" ULAB_FUZZ=1 MICROPY_PY_THREAD=0 \
    CFLAGS_EXTRA="-DULAB_MAX_DIMS=4 $FUZZ_CFLAGS" \
    LDFLAGS_EXTRA="$SANITIZER_FLAGS $DEBUG_FLAGS $LIB_FUZZING_ENGINE $OUT/harness_$t.o $OUT/lsan_off.o"
  # Standalone reproducer: same objects, LLVM's run-once driver instead of libFuzzer.
  mpmake CC="$CC" BUILD="$OUT/fuzz" PROG="ulab-$t-standalone" ULAB_FUZZ=1 MICROPY_PY_THREAD=0 \
    CFLAGS_EXTRA="-DULAB_MAX_DIMS=4 $FUZZ_CFLAGS" \
    LDFLAGS_EXTRA="$SANITIZER_FLAGS $DEBUG_FLAGS -fsanitize=fuzzer-no-link $OUT/standalone_main.o $OUT/harness_$t.o $OUT/lsan_off.o"
  cp -f "$OUT/fuzz/ulab-$t" "$OUT/fuzz/ulab-$t-standalone" "$OUT/bin/"
  i=$((i + 1))
done

# 2) Test build with normal flags (the functional oracle run by mayhem/test.sh: upstream's
#    tests/{1,2,3,4}d/**/*.py against their .exp golden outputs).
mpmake CC="$CC" BUILD="$OUT/test" PROG=micropython-test \
  CFLAGS_EXTRA="-DULAB_MAX_DIMS=4 $COVERAGE_FLAGS" LDFLAGS_EXTRA="$COVERAGE_FLAGS"

# PROG is relative to BUILD; install both under mayhem/out/bin.
cp -f "$OUT/test/micropython-test" "$OUT/bin/"
rm -f "$OUT/bin/micropython-ulab"
ls -l "$OUT/bin/"

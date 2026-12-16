# Read after MicroPython's ports/unix/Makefile (make -f Makefile -f this).
#
# MicroPython's GC scans the C stack conservatively; py/gc.c marks that read no_sanitize_address only
# when __GNUC__ >= 4.8, which clang (reports 4.2) fails, so ASan flags every gc.collect(). Build just
# py/gc.c (MicroPython core, not ulab) without ASan; UBSan stays on for it.
$(BUILD)/py/gc.o: CFLAGS += -fno-sanitize=address

# Fuzz build only (ULAB_FUZZ=1): rename the unix port's main() so libFuzzer's main can call it once per
# input from mayhem/fuzz_ulab.c. Only ports/unix/main.c gets the define.
ifeq ($(ULAB_FUZZ),1)
$(BUILD)/main.o: CFLAGS += -Dmain=mp_unix_main
endif

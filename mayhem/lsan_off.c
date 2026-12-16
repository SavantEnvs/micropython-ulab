/* Leak detection off at build time (SPEC §6.2 item 15): MicroPython's GC heap is never freed. */
int __lsan_is_turned_off(void) { return 1; }

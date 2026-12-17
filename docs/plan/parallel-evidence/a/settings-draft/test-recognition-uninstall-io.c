/* Original rename fault hook, with uninstall's existing fsync hook retained. */
#define __wrap_fsync ru_unused_original_fsync
#include "test-settings-write-outcome.c"
#undef __wrap_fsync

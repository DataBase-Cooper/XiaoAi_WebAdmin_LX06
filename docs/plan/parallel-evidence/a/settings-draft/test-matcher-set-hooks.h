#ifndef LX06_TEST_MATCHER_SET_HOOKS_H
#define LX06_TEST_MATCHER_SET_HOOKS_H
#include <stdlib.h>
extern unsigned long test_compile_calls;
void *test_calloc(size_t, size_t);
void test_free(void *);
size_t test_live(void);
size_t test_peak(void);
void test_reset_peak(void);
size_t test_allocations(void);
unsigned long test_compiles(void);
void test_fail_after(size_t);
void test_expect_clear(void *);
void test_expect_all_clear(int);
#define calloc test_calloc
#define free test_free
#endif

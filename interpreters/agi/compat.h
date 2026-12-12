#pragma once
#ifdef __Q9_ARM64__
#pragma GCC visibility push(hidden)
#endif
#include <stdlib.h>
#include <string.h>
#ifdef __Q9_ARM64__
int rand(void);
static inline int abs(int x) { return x < 0 ? -x : x; }
#endif

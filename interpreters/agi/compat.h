#pragma once
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
#pragma GCC visibility push(hidden)
#endif
#include <stdlib.h>
#include <string.h>
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
int rand(void);
static inline int abs(int x) { return x < 0 ? -x : x; }
#endif

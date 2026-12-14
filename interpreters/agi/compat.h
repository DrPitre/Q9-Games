#pragma once
#include "../target.h"
#if Q9_GAME_TARGET
#pragma GCC visibility push(hidden)
#endif
#include <stdlib.h>
#include <string.h>
#if Q9_GAME_TARGET
int rand(void);
static inline int abs(int x) { return x < 0 ? -x : x; }
#endif

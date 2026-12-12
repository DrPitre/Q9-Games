/* Feed fixed moves only to the two bundled stories. */
#ifdef __Q9_ARM64__
#define call demo_call
#include "programs/user.h"
#undef call
#define PAUSE(n) demo_call(Q9A_SLEEP, n, 0)
#else
#define PAUSE(n) ((void)0)
#endif

static unsigned demo_story, move_index;
static int demo_read(char *input)
{
    static const char beacon[][12] = {"down", "take fuse", "up", "fix lamp", ""};
    static const char temple[][12] = {"north", "west", "west",      "north",
                                      "west",  "east", "take coin", ""};
    const char *s = demo_story == 1 ? beacon[move_index++] : temple[move_index++];
    if (!*s)
        return 0;
    PAUSE(demo_story == 1 ? 135 : 82);
    while (*s) {
        *input++ = *s;
        text_out(s++, 1);
        flush_line(used, 0);
        PAUSE(7);
    }
    *input = 0;
    text_out("\n", 1);
    return 1;
}
#undef PAUSE

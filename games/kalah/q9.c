/* Console adapter for the original Kalah and Dead-Pan game engine. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef KALAH_Q9
#include <modes.h>
#endif

static void read_line(char line[64])
{
#ifdef KALAH_Q9
    u_int32 size=63;
    if (_os_readln(0,line,&size) || !size) exit(0);
    line[size]=0;
#else
    fflush(stdout);
    if (!fgets(line,64,stdin)) exit(0);
#endif
}

static int read_choice(void)
{
    char line[64];
    read_line(line);
    int c=line[0];
    if (c=='\r') return '\n';
    return c>='A' && c<='Z' ? c+'a'-'A' : c;
}

static void scanword(int *word)
{
    for (;;) {
        char line[64], *end;
        read_line(line);
        long value=strtol(line,&end,10);
        if (end!=line && value>=-127 && value<=127 &&
            (!*end || *end=='\r' || *end=='\n')) {
            *word=(int)value;
            return;
        }
        printf("Enter a number: ");
    }
}

void humove(void);
void comove(void);
void swap(char *,char *);
#include "engine.inc"

/* Q9 environment for James Delaney's Walk 1.2. See upstream.py for selection. */
#include <cgfx/extended.h>
#include <programs/user.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

enum { wpath = 1 };
static int manx, many, lopx, lopy, ofset;
static uint32_t pid, seed; /* The original uses pid as its GP group number. */
static char says[41];
static int Move(int);
static void CalOfset(int);
static int pending;

static unsigned pick(unsigned limit)
{
    seed = 1664525u * seed + 1013904223u;
    return (seed >> 8) % limit;
}

static void wait_ticks(unsigned ticks)
{
    while (ticks && !pending) {
        if (call(Q9A_I_GETSTT, 0, Q9A_SS_READY).value > 0) {
            unsigned char key;
            u_int32 len = 1;
            if (_os_read(0, &key, &len) || !len) pending = -1;
            else pending = key ? key : -1;
            return;
        }
        unsigned step = ticks > 5 ? 5 : ticks;
        if (call(Q9A_SLEEP, step+1, 0).value < 0) pending = -1;
        ticks -= step;
    }
}

static void tsleep(unsigned ticks) { wait_ticks((ticks*100+30)/60); }
static void pause_seconds(unsigned seconds) { wait_ticks(seconds*100); }

static void Thetime(void)
{
    time_t now = time(NULL);
    struct tm *t = localtime(&now);
    if (t) snprintf(says, sizeof says, "It is %02d:%02d:%02d", t->tm_hour, t->tm_min, t->tm_sec);
    else strcpy(says, "What time is it?");
}

static void caption(int x, int y, const char *s)
{
    if (s) {
        for (; *s; ++s, ++x) CGfxGlyph(wpath,x*8,y*8,*s,15);
    } else CGfxBar(wpath,0,y*8,319,y*8+7,0);
    CGfxPresent(wpath);
}

#include "walk.inc"

static int load_icons(void)
{
    FILE *file = fopen("/dd/SYS/walk.ike", "rb");
    if (!file) return 216;
    unsigned char record[514];
    int error = 0;
    for (int i = 1; i <= 32; ++i) {
        if (fread(record,1,sizeof record,file) != sizeof record) { error = 211; break; }
        /* Skip each two-byte icon tag. Keep the original packed pixels. */
        error = GPLoad(wpath,pid,i,8,32,32,512);
        if (!error) error = CGfxWrite(wpath,record+2,512);
        if (error) break;
    }
    fclose(file);
    if (error) return error;

    /* Display commands drain invalid uploads. Check for allocation failure. */
    struct q9a_gp_list list = {0};
    unsigned loaded = 0;
    do {
        int rc = call4(Q9A_I_GETSTT,wpath,Q9A_SS_GPLIST,(uintptr_t)&list,sizeof list).value;
        if (rc < 0) return -rc;
        for (unsigned i=0; i<list.count; ++i) {
            struct q9a_gp_info *b = &list.slots[i];
            if ((b->key >> 8) == pid && b->format == 8 && !b->loading) ++loaded;
        }
    } while (list.cursor);
    return loaded == 32 ? 0 : 207;
}

static int animate(int demo)
{
    int error = CGfxMode(wpath,CGFX_G1);
    if (error) return error;
    /* Change only the graphics palette. Keep the shell's text palette intact. */
    for (int i=0; i<16; ++i) {
        unsigned c = palet[i];
        unsigned r = ((c>>4)&2) | ((c>>2)&1);
        unsigned g = ((c>>3)&2) | ((c>>1)&1);
        unsigned b = ((c>>2)&2) | (c&1);
        if ((error = PaletteRGB(wpath,i,r*85,g*85,b*85))) return error;
    }
    ScaleSw(wpath,1);
    FColor(wpath,0);
    manx = 320;
    many = pick(75)+50;
    const char *sequence = "wmtblr";
    for (;;) {
        PutBlk(wpath,pid,REST,manx,many);
        if (demo) wait_ticks(20);
        else pause_seconds(pick(3)+1);
        int action;
        if (pending) {
            action = KeyHit((char)pending);
            pending = 0;
            if (!action) break;
        } else if (demo) {
            if (!*sequence) break;
            action = KeyHit(*sequence++);
        } else {
            action = pick(16)+1;
            if (action > 12) action = 5;
        }
        perform(action);
    }
    return 0;
}

int main(int argc, char **argv)
{
    int demo = argc == 2 && !strcmp(argv[1],"demo");
    if (argc != 1 && !demo) {
        fputs("Usage: walk [demo]\r\n",stderr);
        return 1;
    }
    seed = demo ? 10 : (uint32_t)call(Q9A_TICKS,0,0).value;
    int error = CGfxGroup(wpath,&pid);
    if (error) return error;
    error = load_icons();
    if (!error) {
        error = animate(demo);
        CGfxMode(wpath,CGFX_TEXT);
    }
    KilBuf(wpath,pid,0);
    return error;
}

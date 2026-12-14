/* Q9 adapter for Zack C. Sessions' Pyramid Solitaire 1.4.
 * Original source, suit data, credits and distribution terms come from the
 * pinned OS-9 tree. See upstream.py and run solitaire -? for the notice. */
#include <cgfx/extended.h>
#include <programs/user.h>
#include <stdio.h>
#include <string.h>

enum { GRP_FONT, FNT_S6X8, FNT_S8X8, GRP_PAT4, PAT_XHTC };
static unsigned seed, last_press;
static int demo, quit_requested, failed, fg, bg, tx, ty, step;
static void de_sel(void);
static void refresh(int, int);
static void cwait(int *, int *);
static int cards_ready(void);
static void game_PSet(int, int, int);
static int next_card(void)
{
    seed = seed*1664525u + 1013904223u;
    return (int)((seed >> 8) % 52);
}

static void tsleep(int ticks)
{
    CGfxPresent(1);
    call(Q9A_SLEEP,1+(ticks*100+30)/60,0);
}

/* Keep graphics text independent of the text screen underneath the game. */
static void game_FColor(int fd, int n) { fg = n; FColor(fd,n); }
static void game_BColor(int fd, int n) { (void)fd; bg = n; }
static void game_Font(int fd, int group, int font)
{
    (void)fd; (void)group;
    step = font == FNT_S6X8 ? 6 : 8;
}
static void game_CurXY(int fd, int column, int line)
{
    (void)fd;
    tx = column*step;
    ty = line*8;
}
static void game_Clear(int fd) { CGfxClear(fd,bg); }
static void game_ErEOLine(int fd) { CGfxBar(fd,tx,ty,319,ty+7,bg); }
static void game_ErLine(int fd) { tx = 0; game_ErEOLine(fd); }
#include "fonts.inc"
static void game_write(int fd, const char *s, int n)
{
    uint8_t pixels[320*8];
    const uint8_t *font = step == 6 ? small : regular;
    if (tx >= 320 || ty > 192 || n <= 0) return;
    int width = n*step < 320-tx ? n*step : 320-tx;
    for (int y=0; y<8; ++y)
        for (int x=0; x<width; ++x) {
            unsigned ch = s[x/step] & 127;
            pixels[y*width+x] = font[ch*8+y] & (128u >> (x%step)) ? fg : bg;
        }
    CGfxBlit(fd,tx,ty,width,8,-1,pixels,width*8);
    tx += width;
}
static void game_puts(const char *s) { game_write(1,s,(int)strlen(s)); }

#include "solitaire.inc"

static void game_PSet(int fd, int group, int pattern)
{
    if (group == GRP_PAT4 && pattern == PAT_XHTC) PSet(fd,grpnum,104);
    else PSet(fd,0,0);
}

static int cards_ready(void)
{
    struct q9a_gp_list list = {0};
    unsigned n = 0;
    do {
        if (call4(Q9A_I_GETSTT,path,Q9A_SS_GPLIST,(uintptr_t)&list,sizeof list).value < 0)
            return 0;
        for (unsigned i=0; i<list.count; ++i) {
            struct q9a_gp_info *b = &list.slots[i];
            if ((b->key>>8) == grpnum && b->format == 0x88 && !b->loading) ++n;
        }
    } while (list.cursor);
    return n == 57; /* 52 card corners, four suits and one back pattern */
}

/* Pass all clicks through the original hit testing in 640-unit coordinates. */
static void cwait(int *px, int *py)
{
    static const uint16_t script[][2] = {
        {320,100}, {112,153}, {450,153}, {34,42}, {180,153}, {542,92}, {34,42}, {548,75}, {540,60}
    };
    static unsigned turn;
    CGfxPresent(path);
    for (;;) {
        cgfx_canvas_mouse m;
        if (CGfxCanvasMouse(path,&m)) {
            failed = 208;
            quit_requested = 1;
            return;
        }
        if (m.sequence != last_press) {
            last_press = m.sequence;
            *px = 2*m.press_x;
            *py = m.press_y;
            return;
        }
        if (demo && turn < sizeof script / sizeof script[0]) {
            tsleep(turn == 1 ? 150 : 75);
            *px = script[turn][0];
            *py = script[turn++][1];
            return;
        }
        if (call(Q9A_I_GETSTT,0,Q9A_SS_READY).value > 0) {
            unsigned char key;
            u_int32 n = 1;
            if (_os_read(0,&key,&n) || !n || key==27 || key=='q' || key=='Q') {
                quit_requested = 1;
                return;
            }
            if (key==' ' || key=='\r') { *px=34; *py=42; return; }
            if (key=='r') { *px=548; *py=75; return; }
            if (key=='c') { *px=542; *py=92; return; }
        }
        call(Q9A_SLEEP,2,0);
    }
}

int main(int argc, char **argv)
{
    demo = argc == 2 && !strcmp(argv[1],"demo");
    if (argc != 1 && !demo) {
        fputs("Usage: solitaire [demo]\r\n",stdout);
        fputs(notice,stdout);
        return 0;
    }
    path = 1;
    seed = demo ? 1989 : (unsigned)call(Q9A_TICKS,0,0).value;
    uint32_t group;
    cgfx_canvas_mouse mouse;
    if (CGfxCanvasMouse(path,&mouse) || CGfxGroup(path,&group)) return 208;
    last_press = mouse.sequence;
    grpnum = (int)group;
    if (CGfxMode(path,CGFX_G1)) return 208;
    ScaleSw(path,1);
    PaletteRGB(path,WHITE,255,255,255);
    PaletteRGB(path,BLUE,0,30,125);
    PaletteRGB(path,BLACK,0,0,0);
    PaletteRGB(path,RED,255,55,55);
    /* The stock CoCo crosshatch pattern is not resident on Q9. */
    uint8_t tile[64];
    for (unsigned i=0; i<64; ++i) {
        unsigned a = i%8, b = i/8;
        tile[i] = a == b || a+b == 7 ? WHITE : RED;
    }
    CGfxBlit(path,0,0,8,8,-1,tile,sizeof tile);
    GetBlk(path,grpnum,104,0,0,16,8);
    play();
    KilBuf(path,grpnum,0);
    CGfxMode(path,CGFX_TEXT);
    return failed;
}

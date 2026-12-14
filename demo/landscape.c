/* Dusk on the lake. The palette animates water without repainting the scene. */
#include <cgfx/extended.h>
#include <programs/user.h>

#define TRY(expr) do { error_code err = (expr); if (err) return err; } while (0)

static unsigned noise(unsigned x)
{
    x = (x ^ (x >> 16)) * 0x7feb352dU;
    return x ^ (x >> 15);
}

static int ridge(int x, int layer)
{
    int width = 19 + layer * 9;
    int i = x / width, offset = x % width;
    int a = noise(i + layer * 37) % 31, b = noise(i + 1 + layer * 37) % 31;
    int height = (a * (width - offset) + b * offset) / width;
    int distance = x > 190 ? x - 190 : 190 - x;
    return 113 - (height + 3) * distance / 130 + layer * 5 + (int)(noise(x) % 3);
}

static error_code scene(path_id p)
{
    TRY(CGfxMode(p, CGFX_G2));
    for (int i = 0; i < 64; ++i) {
        TRY(PaletteRGB(p, 16+i, 16+3*i, 15+i, 62+2*i));
        TRY(PaletteRGB(p, 80+i, 205+50*i/63, 78+115*i/63, 188-84*i/63));
        TRY(PaletteRGB(p, 144+i, 94-i, 70-i/2, 159-i));
    }
    TRY(PaletteRGB(p, 208, 255, 231, 157));
    TRY(PaletteRGB(p, 209, 121, 60, 136));
    TRY(PaletteRGB(p, 210, 66, 43, 104));
    TRY(PaletteRGB(p, 211, 25, 21, 56));
    TRY(PaletteRGB(p, 212, 255, 249, 227));

    /* Upload bands so even the first frame uses only 2560 bytes of scratch. */
    uint8_t band[8][320];
    for (int y = 0; y < 200; ++y) {
        for (int x = 0; x < 320; ++x) {
            unsigned n = noise(y*320+x);
            int dx = x-190, dy = y-96;
            int color = 16+y;
            if (y < 60 && n % 203 == 0) color = 212;
            if (dx*dx+dy*dy < 29*29) color = 208;
            for (int i = 0; i < 3; ++i)
                if (y >= ridge(x,i)) color = 209+i;
            if (y >= 125) {
                int depth = y-125;
                color = 144 + depth*4/5 + (n & 3);
                int ripple = noise(y*17+x/(4+depth/12)) % 53;
                if (dx*dx < (depth+4)*45 && ripple < 34)
                    color = 216 + ripple % 16;
                if (x < 46-depth/2 || x > 258+depth/2)
                    color = 211;
            }
            band[y%8][x] = color;
        }
        if (y%8 == 7)
            TRY(CGfxBlit(p, 0, y-7, 320, 8, -1, (const uint8_t *)band, sizeof band));
    }
    for (int i = 0; i < 5; ++i) {
        int x = 106 + i*11, y = 78 - i*3 + (int)(noise(i)%9);
        TRY(CGfxLine(p,x-3,y-2,x,y,211));
        TRY(CGfxLine(p,x,y,x+3,y-2,211));
    }
    const char *label = "Q9  /  CGFX";
    for (int i = 0; label[i]; ++i) TRY(CGfxGlyph(p,14+8*i,15,label[i],212));
    for (int frame = 0; frame < 150; ++frame) {
        for (int i = 0; i < 16; ++i) {
            int phase = (frame + i) % 16;
            int light = phase < 8 ? phase : 15-phase;
            TRY(PaletteRGB(p,216+i,136+17*light,64+22*light,150+light));
        }
        TRY(CGfxPresent(p));
        if (call(Q9A_SLEEP, 9, 0).value < 0) break;
    }
    return 0;
}

int main(void)
{
    int w, h;
    if (_gs_scsz(1,&w,&h)) return 208;
    error_code err = scene(1);
    error_code restore = CGfxMode(1, CGFX_TEXT);
    return err ? err : restore;
}

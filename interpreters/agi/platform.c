/* Tiny AGI platform adapter. All Q9 display and input use window paths. */
#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <string.h>
#include "state.h"
#include "heap.h"
#include "synth.h"
#include "input_queue.h"
#include "platform_support.h"
#include "font8x8_basic.h"
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
#define call q9call
#include "programs/user.h"
#undef call
#endif

void agi_initialize(void);
void open_game(const char *);
uint8_t font_data[256 * 8];
static uint8_t image[200][320], priority[168][160];
static unsigned left = 320, top = 200, right, bottom;
static int test_mode, demo_mode;
static unsigned frames;
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
static int input, output = 1, graphics;
static unsigned seed = 1;
int rand(void)
{
    seed = 1664525U * seed + 1013904223U;
    return seed >> 1;
}
static void leave(void)
{
    if (graphics) {
        const uint8_t text[] = {27, 0x71, 0};
        call3(Q9A_I_WRITE, output, (uintptr_t)text, sizeof text);
        graphics = 0;
    }
}
static void send(const void *p, unsigned n)
{
    if (call3(Q9A_I_WRITE, output, (uintptr_t)p, n).value != n)
        panic("Window write failed");
}
static uint32_t millis(void) { return (uint32_t)q9call(Q9A_TICKS, 0, 0).value * 10; }
static void delay(void) { q9call(Q9A_SLEEP, 2, 0); }
#else
static void leave(void) {}
static void delay(void) {}
static uint32_t millis(void) { return 0; }
#endif
void panic(const char *fmt, ...)
{
    leave();
    if (!strcmp(fmt, "Logic called quit"))
        exit(0);
    va_list ap;
    va_start(ap, fmt);
    fputs("agi: ", stderr);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
    fputs("\r", stderr);
    exit(1);
}
static void begin(void)
{
    for (unsigned i = 0; i < 128 * 8; i++) {
        unsigned row = (uint8_t)font8x8_basic[i / 8][i % 8];
        for (int b = 0; b < 8; b++)
            font_data[i] |= ((row >> b) & 1) << (7 - b);
    }
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
    if (test_mode && !demo_mode) {
        input = output = q9call(Q9A_I_OPEN, (uintptr_t)"/w1", 3).value;
    }
    if (q9call(Q9A_I_GETSTT, output, Q9A_SS_WSIZE).value <= 0)
        panic("Run from a graphics window");
    int64_t ready = q9call(Q9A_I_GETSTT, input, Q9A_SS_READY).value;
    if (ready < 0 && ready != -246)
        panic("Window needs SS.Ready support");
    graphics = 1;
    send("\033\161\001", 3);
    for (unsigned i = 0; i < 16; i++) {
        unsigned base = (i & 8) ? 85 : 0;
        uint8_t palette[] = {27,
                             0x72,
                             i,
                             base + ((i & 4) ? 170 : 0),
                             base + ((i & 2) ? 170 : 0),
                             base + ((i & 1) ? 170 : 0)};
        if (i == 6)
            palette[4] = 85;
        send(palette, sizeof palette);
    }
    seed = millis();
#endif
    /* AGI dialog frames use the CP437 single-line box characters. */
    for (int j = 0; j < 8; j++) {
        font_data[179 * 8 + j] = 0x18;
        font_data[196 * 8 + j] = (j == 3 || j == 4) ? 255 : 0;
        font_data[218 * 8 + j] = j < 3 ? 0 : j < 5 ? 31 : 24;
        font_data[191 * 8 + j] = j < 3 ? 0 : j < 5 ? 248 : 24;
        font_data[192 * 8 + j] = j > 4 ? 0 : j > 2 ? 31 : 24;
        font_data[217 * 8 + j] = j > 4 ? 0 : j > 2 ? 248 : 24;
    }
    left = top = 0;
    right = 320;
    bottom = 200;
}
void screen_set_320(int x, int y, int color)
{
    if ((unsigned)x >= 320 || (unsigned)y >= 200 || image[y][x] == (color & 15))
        return;
    image[y][x] = color & 15;
    if ((unsigned)x < left)
        left = x;
    if ((unsigned)y < top)
        top = y;
    if ((unsigned)x >= right)
        right = x + 1;
    if ((unsigned)y >= bottom)
        bottom = y + 1;
}
void screen_set_160(int x, int y, int color)
{
    y += 8 * state.play_top;
    screen_set_320(x * 2, y, color);
    screen_set_320(x * 2 + 1, y, color);
}
int priority_get(int x, int y) { return (unsigned)x < 160 && (unsigned)y < 168 ? priority[y][x] : 0; }
void priority_set(int x, int y, int p)
{
    if ((unsigned)x < 160 && (unsigned)y < 168)
        priority[y][x] = p;
}
static void present(void)
{
    if (!right)
        return;
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
    unsigned w = right - left;
    uint8_t block[4096] = {27, 0x79, left >> 8, left, 0, w >> 8, w, 0};
    for (unsigned y = top; y < bottom;) {
        unsigned h = (sizeof block - 8) / w;
        if (h > bottom - y)
            h = bottom - y;
        block[4] = y;
        block[7] = h;
        for (unsigned j = 0; j < h; j++)
            memcpy(block + 8 + j * w, &image[y + j][left], w);
        send(block, 8 + w * h);
        y += h;
    }
    send("\033\172", 2);
#endif
    frames++;
    left = 320;
    top = 200;
    right = bottom = 0;
}
static void push(char c, int scan)
{
    if (queue_pos < QUEUE_LEN)
        agi_input_queue_push_keypress(c, scan);
}
static void key(int c)
{
    static int esc, code;
    static uint32_t deadline;
    if (esc && (int32_t)(millis() - deadline) >= 0) {
        push(27, 0);
        esc = 0;
    }
    if (c < 0)
        return;
    if (c == 17) {
        leave();
        exit(0);
    }
    if (esc == 1) {
        if (c == '[') {
            esc = 2;
            code = 0;
            return;
        }
        push(27, 0);
        esc = 0;
    } else if (esc == 2) {
        if (c >= '0' && c <= '9' && code < 100) {
            code = 10 * code + c - '0';
            return;
        }
        esc = 0;
        const int dirs[] = {AGI_KEY_UP, AGI_KEY_DOWN, AGI_KEY_RIGHT, AGI_KEY_LEFT};
        if (c >= 'A' && c <= 'D')
            push(0, dirs[c - 'A']);
        if (c == '~') {
            const int keys[] = {11, 12, 13, 14, 15, 17, 18, 19, 20, 21};
            for (int i = 0; i < 10; i++)
                if (code == keys[i])
                    push(0, AGI_KEY_F1 + i);
        }
        return;
    }
    if (c == 27) {
        esc = 1;
        deadline = millis() + 60;
    } else if (c == 13 || c == 10)
        state.enter_pressed = true;
    else if (c == 127 || c == 8)
        push(8, 0);
    else if (c >= 32 && c < 127)
        push(c, 0);
}
static void poll_keys(void)
{
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
    key(-1);
    while (queue_pos < QUEUE_LEN - 1 && !state.enter_pressed) {
        int n = q9call(Q9A_I_GETSTT, input, Q9A_SS_READY).value;
        if (n == -246 || n == 0)
            break;
        uint8_t c;
        if (n < 0 || call3(Q9A_I_READ, input, (uintptr_t)&c, 1).value != 1)
            panic("Keyboard unavailable");
        key(c);
    }
#endif
}
void audio_poll(void);
void check_key(void)
{
    audio_poll();
    present();
    delay();
    poll_keys();
}
void wait_for_enter(void)
{
    present();
    state.enter_pressed = false;
    while (!test_mode && !state.enter_pressed) {
        queue_pos = 0;
        check_key();
    }
    state.enter_pressed = false;
    queue_pos = 0;
}
void agi_shake_screen(uint8_t times)
{
    (void)times;
    present();
}
static struct agi_synth synth;
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
static int audio_path = -1;
static int draining;
#endif

static void sound_finished(void)
{
    if (state.sound_flag >= 0)
        state.flags[state.sound_flag] = true;
    state.sound_flag = -1;
    synth.data = NULL;
}
void agi_stop_sound(void)
{
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
    if (audio_path >= 0)
        q9call(Q9A_I_SETSTT, audio_path, Q9A_SS_SND_CLEAR);
    draining = 0;
#endif
    synth.data = NULL;
}

void audio_poll(void)
{
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
    if (audio_path < 0 || (!synth.data && !draining)) return;
    if (!state.flags[FLAG_9_SOUND_ENABLED]) {
        agi_stop_sound();
        sound_finished();
        return;
    }
    int pending = q9call(Q9A_I_GETSTT, audio_path, Q9A_SS_SND_PENDING).value;
    if (pending < 0) { draining = 0; sound_finished(); return; }
    if (draining) {
        if (!pending) { draining = 0; sound_finished(); }
        return;
    }
    int16_t block[AGI_TICK_SAMPLES];
    while (pending < (int)(3 * sizeof block)) {
        if (!agi_synth_tick(&synth,block,state.variables[VAR_23_SOUND_VOLUME])) {
            draining = 1;
            break;
        }
        if (call3(Q9A_I_WRITE,audio_path,(uintptr_t)block,sizeof block).value != sizeof block) {
            sound_finished();
            break;
        }
        pending += sizeof block;
    }
#endif
}

void agi_play_sound(uint8_t *p)
{
    agi_stop_sound();
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
    if ((!test_mode || demo_mode) && p && state.flags[FLAG_9_SOUND_ENABLED]) {
        unsigned i = 0;
        while (i < 256 && heap_data.loaded_sounds[i].buffer != p) ++i;
        if (i < 256 && agi_synth_start(&synth,p,heap_data.loaded_sounds[i].size)) {
            if (audio_path < 0) {
                audio_path = q9call(Q9A_I_OPEN,(uintptr_t)"/snd",2).value;
                if (audio_path >= 0 &&
                    call3(Q9A_I_SETSTT,audio_path,Q9A_SS_SND_FORMAT,
                          Q9A_SND_FORMAT(AGI_SAMPLE_RATE,1)).value < 0) {
                    q9call(Q9A_I_CLOSE,audio_path,0);
                    audio_path = -1;
                }
            }
            if (audio_path >= 0) { audio_poll(); return; }
        }
    }
#else
    (void)p;
#endif
    sound_finished();
}
void *agi_save_data_open(const char *mode)
{
    (void)mode;
    panic("Save/restore unavailable");
    return NULL;
}
void agi_save_data_write(void *p, void *d, size_t n)
{
    (void)p;
    (void)d;
    (void)n;
}
void agi_save_data_read(void *p, void *d, size_t n)
{
    (void)p;
    (void)d;
    (void)n;
}
void agi_save_data_close(void *p) { (void)p; }
#include "../../demo/agi.h"
int main(int argc, char **argv)
{
    demo_mode = argc == 3 && !strcmp(argv[1], "--demo");
    int gallery = demo_mode && !strcmp(argv[2], "dept");
    if (demo_mode && !gallery && strcmp(argv[2], "bayou"))
        panic("Unknown AGI demo");
    int smoke = argc == 3 && !strcmp(argv[1], "--smoke");
    test_mode = smoke || demo_mode || (argc > 1 && !strcmp(argv[1], "--test"));
    const char *game = argc > 1 + test_mode ? argv[1 + test_mode] : "bayou";
    char path[256];
    if (argc > 2 + test_mode || !game[0])
        panic("Usage: agi [name or path]");
    if (!strchr(game, '/')) {
        if (strlen(game) > 24)
            panic("Game name too long");
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
        snprintf(path, sizeof path, "/dd/GAMES/%s.agi", game);
#else
        snprintf(path, sizeof path, "GAMES/%s.agi", game);
#endif
        game = path;
    }
#if !defined(__Q9_ARM64__) && !defined(__Q9_X86__)
    if (!test_mode)
        panic("Use --test with a game path on the host");
#endif
    open_game(game);
    agi_initialize();
    heap_data.script_size = 256;
    heap_reset();
    begin();
    uint32_t start = millis();
    unsigned cycle = 0;
    for (;;) {
        audio_poll();
        unsigned pause = 0;
        if (demo_mode) {
            if (cycle >= 6) pause = demo_key(cycle - 6, gallery);
        } else if (test_mode && !smoke) {
            if (cycle == 1) {
                key('l');
                key('o');
                key('o');
                key('k');
                key(13);
            }
            if (cycle == 2) {
                key(27);
                key('[');
                key('C');
            }
        } else if (!smoke)
            poll_keys();
        if (agi_logic_run_cycle(test_mode ? cycle * 50 : millis() - start)) {
            if (test_mode && !demo_mode && !smoke && cycle == 1 && !state.flags[FLAG_4_SAID_ACCEPTED_INPUT])
                panic("Game did not recognize LOOK");
            agi_draw_all_active();
            present();
        }
        if (demo_mode) {
            if (++cycle == (gallery ? 165 : 130)) {
                /* WINMAN retains this frame until the director changes modes. */
                return state.variables[3] == (gallery ? 10 : 1) ? 0 : 1;
            }
#if defined(__Q9_ARM64__) || defined(__Q9_X86__)
            q9call(Q9A_SLEEP, pause ? pause : 5, 0);
#else
            (void)pause;
#endif
            continue;
        }
        if (test_mode && ++cycle == 130) {
            leave();
            unsigned sum = 0;
            for (unsigned i = 0; i < sizeof image; i++)
                sum = sum * 33 + ((uint8_t *)image)[i];
            printf("AGI frames=%u x=%d score=%u checksum=%u\r", frames, state.objects[0].x,
                   state.variables[3], sum);
#if !defined(__Q9_ARM64__) && !defined(__Q9_X86__)
            FILE *raw = fopen("build/agi.raw", "wb");
            if (raw) {
                fwrite(image, 1, sizeof image, raw);
                fclose(raw);
            }
#endif
            return frames > 0 ? 0 : 1;
        }
        delay();
    }
}

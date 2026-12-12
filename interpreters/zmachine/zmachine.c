/* Q9 line-mode front end for MojoZork. See vendor/LICENSE.txt. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdarg.h>
#ifdef __Q9_ARM64__
#include <modes.h>
#include "abi.h"
static char *copy_name(const char *name)
{
    size_t len = strlen(name) + 1;
    char *copy = malloc(len);
    if (!copy) exit(1);
    return memcpy(copy, name, len);
}
#define strdup copy_name
#endif

#define MOJOZORK_CUSTOM
#include "vendor/mojozork.c"

static ZMachineState vm;
static char save_name[32];
static uint32 story_id;
static unsigned columns = 80, used;
static char line[256];

static unsigned width(void)
{
#ifdef __Q9_ARM64__
    register uint64_t path __asm__("x0") = 1;
    register uint64_t code __asm__("x1") = Q9A_SS_WSIZE;
    register uint64_t arg __asm__("x2") = 0;
    register uint64_t size __asm__("x3") = 0;
    register uint64_t op __asm__("x8") = Q9A_I_GETSTT;
    __asm__ volatile("svc #0" : "+r"(path), "+r"(code), "+r"(arg), "+r"(size) : "r"(op) : "memory","cc");
    unsigned w = path & 65535;
    if ((int64_t)path > 0 && w >= 12 && w <= sizeof line) return w;
#endif
    return 80;
}

static void flush_line(unsigned count, int newline)
{
#ifdef __Q9_ARM64__
    /* The first byte of the next word can follow a soft wrap. */
    char next = line[count];
    if (newline) line[count] = 13;
    u_int32 n = count + newline;
    if (n && (_os_writln(1, line, &n) || n != count + newline)) exit(1);
    line[count] = next;
#else
    fwrite(line, 1, count, stdout);
    if (newline) putchar('\n');
    fflush(stdout);
#endif
    memmove(line, line + count, used - count);
    used -= count;
}

static void text_out(const char *s, size_t length)
{
    for (size_t i = 0; i < length; ++i) {
        char c = s[i];
        if (c == '\n' || c == '\r') {
            flush_line(used, 1);
            continue;
        }
        if (used >= columns - 1) {
            unsigned cut = used;
            if (c != ' ') {
                while (cut && line[cut-1] != ' ') --cut;
            }
            flush_line(cut ? cut : used, 1);
            if (c == ' ') continue;
        }
        line[used++] = c;
    }
}

static void fail(const char *fmt, ...) __attribute__((noreturn));
static void fail(const char *fmt, ...)
{
    va_list ap;
    flush_line(used, used != 0);
    fputs("zmachine: ", stderr);
    va_start(ap, fmt);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
#ifdef __Q9_ARM64__
    fputs("\r", stderr);
#else
    fputs("\n", stderr);
#endif
    exit(1);
}

static uint32 fingerprint(const void *bytes, size_t size)
{
    const uint8 *p = bytes;
    uint32 h = 2166136261u;
    while (size--) h = (h ^ *p++) * 16777619u;
    return h;
}

static unsigned word(const uint8 *p)
{
    return (unsigned)p[0] * 256 + p[1];
}

static void loadStory(const char *path)
{
    FILE *f = fopen(path, "rb");
    if (!f) fail("cannot open %s", path);
    long size;
    if (fseek(f, 0, SEEK_END) || (size = ftell(f)) < 64 || size > 131072 || fseek(f, 0, SEEK_SET))
        fail("invalid story size (expected 64 to 131072 bytes)");
    uint8 *data = malloc(size);
    if (!data) fail("out of memory");
    if (fread(data, 1, size, f) != (size_t)size) fail("incomplete story");
    fclose(f);
    if (data[0] != 3) fail("expected a version 3 story (.z3), got version %u", (unsigned)data[0]);
    unsigned dyn = word(data+14), hi = word(data+4), dict = word(data+8);
    if (dyn < 64 || dyn > hi || hi >= size || word(data+6) < hi || word(data+6) >= size ||
        word(data+10) + 62 > dyn || word(data+12) + 480 > dyn ||
        word(data+24) + 192 > size || word(data+26) * 2 > size || dict + 4 > size)
        fail("invalid or truncated story header");
    unsigned entries = dict + 1 + data[dict];
    if (entries + 3 > size || data[entries] < 4 ||
        entries + 3 + data[entries] * word(data+entries+1) > size)
        fail("invalid dictionary");
    story_id = fingerprint(data, size);
    snprintf(save_name, sizeof save_name, "z%08x.sav", story_id);
    data[1] &= ~32u;
    initStory(path, data, size);
}

#include "../../demo/zmachine.h"

static void opcode_read(void)
{
    unsigned a = vm.operands[0], b = vm.operands[1], end = vm.header.staticmem_addr;
    if (a >= end || b >= end || vm.story[a] < 3 || !vm.story[b] ||
        a + 1 + vm.story[a] > end || b + 2 + 4*vm.story[b] > end) fail("invalid input buffers");
    char input[257];
    for (;;) {
        flush_line(used, 0);
        if (demo_story) {
            if (!demo_read(input)) { vm.quit = 1; return; }
        } else {
#ifdef __Q9_ARM64__
            u_int32 n = sizeof input - 1;
            error_code e = _os_readln(0, input, &n);
            if (e && e != 211) fail("input error %u", e);
            if (!n || e) { vm.quit = 1; return; }
            input[n] = 0;
#else
            if (!fgets(input, sizeof input, stdin)) { vm.quit = 1; return; }
#endif
        }
        columns = width();
        unsigned len = 0;
        while (input[len] && input[len] != 13 && input[len] != 10) {
            if (input[len] >= 'A' && input[len] <= 'Z') input[len] += 'a' - 'A';
            ++len;
        }
        input[len] = 0;
        if (!strcmp(input, "#quit")) { vm.quit = 1; return; }
        if (!strcmp(input, "#status")) {
            char status[128];
            if (word(vm.story + vm.header.globals_addr)) {
                calculateStatusBar(status, NULL, columns < sizeof status ? columns : sizeof status);
                text_out(status, strlen(status));
            }
            text_out("\n> ", 3);
            continue;
        }
        if (len >= vm.story[a]) {
            const char *msg = "Please shorten the command.\n> ";
            text_out(msg, strlen(msg));
            continue;
        }
        memcpy(vm.story + a + 1, input, len + 1);
        tokenizeUserInput();
        return;
    }
}

/* A private little-endian checkpoint. Validate before replacing live state. */
struct checkpoint {
    uint32 checksum, magic, id, pc, sp, bp, seed;
    uint16 stack[2048];
    uint8 memory[];
};

static int checkpoint(int saving)
{
    const unsigned size = sizeof(struct checkpoint) + vm.header.staticmem_addr;
    struct checkpoint *s = malloc(size);
    if (!s) return 0;
    FILE *f = fopen(save_name, saving ? "wb" : "rb");
    int ok = 0;
    if (!f) { free(s); return 0; }
    if (saving) {
        s->magic = 0x31533951;
        s->id = story_id;
        s->pc = vm.pc - vm.story;
        s->sp = vm.sp - vm.stack;
        s->bp = vm.bp;
        s->seed = random_seed;
        memcpy(s->stack, vm.stack, sizeof vm.stack);
        memcpy(s->memory, vm.story, vm.header.staticmem_addr);
        s->checksum = fingerprint(&s->magic, size - 4);
        /* Q9 file jobs carry at most 4096 bytes each. */
        unsigned pos = 0;
        while (pos < size) {
            unsigned n = size - pos > 4096 ? 4096 : size - pos;
            if (fwrite((uint8 *)s + pos, 1, n, f) != n) break;
            pos += n;
        }
        ok = pos == size;
    } else if (fread(s, 1, size, f) == size && s->magic == 0x31533951 && s->id == story_id &&
               s->checksum == fingerprint(&s->magic, size - 4) && s->pc < vm.story_len &&
               s->sp <= sizeof vm.stack / sizeof vm.stack[0] && s->bp <= s->sp) {
        memcpy(vm.story, s->memory, vm.header.staticmem_addr);
        memcpy(vm.stack, s->stack, sizeof vm.stack);
        vm.pc = vm.story + s->pc;
        vm.sp = vm.stack + s->sp;
        vm.bp = s->bp;
        random_seed = s->seed;
        ok = 1;
    }
    if (fclose(f) && saving) ok = 0;
    free(s);
    return ok;
}
static void opcode_save(void) { doBranch(checkpoint(1)); }
static void opcode_restore(void) { doBranch(checkpoint(0)); }

int main(int argc, char **argv)
{
    if (argc == 3 && !strcmp(argv[1], "--demo")) {
        if (!strcmp(argv[2], "beacon")) demo_story = 1;
        else if (!strcmp(argv[2], "raakatu")) demo_story = 2;
        else return 2;
        ++argv;
        --argc;
    }
    if (argc > 2 || (argc == 2 && argv[1][0] == '-')) {
        puts("Usage: zmachine [name | path/to/story.z3]");
        puts("No file starts Beacon. Use #status or #quit at a prompt.");
        return argc > 2 ? 2 : 0;
    }
    columns = width();
    GState = &vm;
    vm.writestr = text_out;
    vm.die = fail;
    random_seed = (uint32)time(NULL);
    const char *path = argc == 2 ? argv[1] : "beacon";
    char game[64];
    if (!strchr(path, '/') && !strchr(path, '.') && strlen(path) <= 24) {
#ifdef __Q9_ARM64__
        snprintf(game, sizeof game, "/dd/GAMES/%s.z3", path);
#else
        snprintf(game, sizeof game, "GAMES/%s.z3", path);
#endif
        path = game;
    }
    loadStory(path);
    while (!vm.quit) {
        if (vm.pc < vm.story || vm.pc >= vm.story + vm.story_len) fail("invalid program counter");
        runInstruction();
    }
    flush_line(used, used != 0);
    free(vm.story);
    free(vm.story_filename);
    return 0;
}

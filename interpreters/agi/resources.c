/* Read AGI v2 resources directly from a directory or a Q9AGI bundle.
 * Resource offsets stay relative to each original volume. */
#include "platform_support.h"
#include "vol.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SLOTS 22
static const char *names[] = {"logdir", "picdir", "viewdir", "snddir", "object", "words.tok"};
static uint32_t starts[SLOTS], lengths[SLOTS];
static FILE *bundle;
static const char *directory;
size_t agi_words_size;

static uint32_t le16(const uint8_t *b) { return b[0] | (b[1] << 8); }

static void read_at(FILE *f, uint32_t pos, void *buf, size_t size)
{
    if (fseek(f, pos, SEEK_SET))
        panic("Cannot seek in game");
    for (size_t done = 0; done < size;) {
        size_t n = size - done;
        if (n > 4096)
            n = 4096;
        if (fread((uint8_t *)buf + done, 1, n, f) != n)
            panic("Short game read");
        done += n;
    }
}

void open_game(const char *path)
{
    size_t n = strlen(path);
    if (n < 4 || (strcmp(path + n - 4, ".agi") && strcmp(path + n - 4, ".AGI"))) {
        directory = path;
        return;
    }
    bundle = fopen(path, "rb");
    if (!bundle)
        panic("Cannot open %s", path);
    uint8_t header[8 + 4 * SLOTS];
    read_at(bundle, 0, header, sizeof header);
    if (memcmp(header, "Q9AGI2\r\n", 8))
        panic("Not a Q9 AGI v2 bundle");
    uint32_t off = sizeof header;
    for (unsigned i = 0; i < SLOTS; i++) {
        uint8_t *p = header + 8 + i * 4;
        lengths[i] = le16(p) | (le16(p + 2) << 16);
        if (lengths[i] > 0x110000)
            panic("Resource file too large");
        starts[i] = off;
        off += lengths[i];
    }
    if (fseek(bundle, 0, SEEK_END) || ftell(bundle) != off)
        panic("Invalid game length");
}

static FILE *resource(unsigned slot, uint32_t *size)
{
    if (bundle) {
        *size = lengths[slot];
        return bundle;
    }
    char path[256];
    int n = slot < 6 ? snprintf(path, sizeof path, "%s/%s", directory, names[slot])
                     : snprintf(path, sizeof path, "%s/vol.%u", directory, slot - 6);
    if (n < 0 || n >= (int)sizeof path)
        panic("Game path too long");
    FILE *f = fopen(path, "rb");
    if (!f || fseek(f, 0, SEEK_END))
        panic("Cannot open %s", path);
    long len = ftell(f);
    if (len < 0 || len > 0x110000)
        panic("Invalid game file size");
    *size = len;
    return f;
}
static void release(FILE *f)
{
    if (f != bundle)
        fclose(f);
}

agi_file_t get_file(const char *name)
{
    unsigned slot = !strcmp(name, "object") ? 4 : 5;
    uint32_t n;
    FILE *f = resource(slot, &n);
    if (n < (slot == 4 ? 3 : 52) || n > 65535)
        panic("Invalid %s", name);
    uint8_t *p = malloc(n);
    if (!p)
        panic("Out of memory");
    read_at(f, starts[slot], p, n);
    release(f);
    if (slot == 5)
        agi_words_size = n;
    return (agi_file_t){p, n};
}
void free_file(agi_file_t file) { free(file.data); }

vol_data_t load_vol_data(const char *name, uint8_t id, bool logic)
{
    unsigned slot = 0;
    while (slot < 4 && strcmp(name, names[slot]))
        ++slot;
    if (slot == 4)
        panic("Bad resource type");
    uint32_t size;
    FILE *f = resource(slot, &size);
    uint8_t dir[3], hdr[5];
    if (size % 3 || size > 768 || id * 3u + 3 > size)
        panic("Missing %s %d", name, id);
    read_at(f, starts[slot] + id * 3, dir, 3);
    release(f);
    unsigned vol = dir[0] >> 4;
    unsigned off = ((dir[0] & 15) << 16) | (dir[1] << 8) | dir[2];
    if (vol == 15 && off == 0xfffff)
        panic("Missing %s %d", name, id);
    f = resource(6 + vol, &size);
    if (off + 5 > size)
        panic("Invalid volume offset");
    read_at(f, starts[6 + vol] + off, hdr, 5);
    unsigned len = le16(hdr + 3);
    if (hdr[0] != 0x12 || hdr[1] != 0x34 || hdr[2] != vol || !len || off + 5 + len > size)
        panic("Bad AGI v2 resource %s %d", name, id);
    uint8_t *p = malloc(len + 1);
    if (!p)
        panic("Out of memory");
    read_at(f, starts[6 + vol] + off + 5, p, len);
    release(f);
    p[len] = 0;
    if (logic) {
        if (len < 5)
            panic("Truncated logic");
        unsigned m = 2 + le16(p);
        if (m + 3 > len || m + 3 + 2 * p[m] > len || m + le16(p + m + 1) > len)
            panic("Bad logic header");
        for (unsigned i = 0; i < p[m]; i++)
            if (m + 1 + le16(p + m + 3 + 2 * i) > len)
                panic("Bad message offset");
    }
    return (vol_data_t){p, len};
}

bool discard_vol_data(vol_data_t *r)
{
    if (!r->buffer)
        return false;
    free(r->buffer);
    *r = (vol_data_t){0};
    return true;
}

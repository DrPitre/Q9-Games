/* AGI v2 four-voice resources. Note durations are in sixtieths of a second. */
#include "synth.h"

static unsigned word(const uint8_t *p) { return p[0] | (unsigned)p[1] << 8; }

int agi_synth_start(struct agi_synth *s, const uint8_t *p, unsigned size)
{
    s->data = 0;
    if (!p || size < 8)
        return 0;
    for (unsigned c = 0; c < 4; c++) {
        unsigned off = word(p + 2 * c), end = c == 3 ? size : word(p + 2 * c + 2);
        if (off < 8 || end > size || off > end || end - off < 2)
            return 0;
        s->voice[c] = (struct agi_voice){.next = off, .end = end, .attenuation = 15};
    }
    s->shift = 0x4000;
    s->data = p;
    return 1;
}

static void note(struct agi_synth *s, unsigned channel)
{
    struct agi_voice *v = &s->voice[channel];
    v->attenuation = 15;
    while (v->next + 2 <= v->end) {
        const uint8_t *p = s->data + v->next;
        unsigned duration = word(p);
        if (duration == 65535 || v->next + 5 > v->end) {
            v->next = v->end;
            break;
        }
        v->next += 5;
        if (!duration)
            continue;
        v->ticks = duration;
        v->attenuation = p[4] & 15;
        v->divisor = ((p[2] & 63) << 4) | (p[3] & 15);
        if (channel == 3) {
            v->noise = p[3] & 7;
            s->shift = 0x4000;
            v->phase = 0;
        }
        return;
    }
}

int agi_synth_tick(struct agi_synth *s, int16_t *out, unsigned volume)
{
    /* Two dB steps with headroom for four voices. */
    static const int level[] = {4096, 3254, 2585, 2053, 1631, 1295, 1029, 817,
                                649,  516,  410,  325,  258,  205,  163,  0};
    if (!s->data)
        return 0;
    unsigned active = 0;
    for (unsigned c = 0; c < 4; c++) {
        struct agi_voice *v = &s->voice[c];
        if (!v->ticks)
            note(s, c);
        if (v->ticks) {
            v->ticks--;
            active++;
        }
    }
    if (!active) {
        s->data = 0;
        return 0;
    }
    for (unsigned i = 0; i < AGI_TICK_SAMPLES; i++) {
        int sample = 0;
        for (unsigned c = 0; c < 4; c++) {
            struct agi_voice *v = &s->voice[c];
            unsigned div = v->divisor;
            if (c == 3)
                div = (v->noise & 3) == 3 ? s->voice[2].divisor : 16u << (v->noise & 3);
            if (!div)
                continue;
            unsigned period = div * AGI_SAMPLE_RATE;
            v->phase += 111861; /* NTSC master clock / 32 */
            if (v->phase >= period) {
                v->phase %= period;
                if (c == 3) {
                    unsigned bit = s->shift;
                    if (v->noise & 4)
                        bit ^= s->shift >> 1;
                    s->shift = (s->shift >> 1) | ((bit & 1) << 14);
                }
            }
            unsigned att = v->attenuation + volume;
            if (att >= 15)
                continue;
            int high = c == 3 ? (s->shift & 1) : (v->phase < period / 2);
            sample += high ? level[att] : -level[att];
        }
        out[i] = (int16_t)sample;
    }
    return 1;
}

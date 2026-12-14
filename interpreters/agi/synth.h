#ifndef Q9_AGI_SYNTH_H
#define Q9_AGI_SYNTH_H
#include <stdint.h>
#define AGI_SAMPLE_RATE 24000u
#define AGI_TICK_SAMPLES (AGI_SAMPLE_RATE / 60)
struct agi_voice {
    unsigned next, end, ticks, divisor, attenuation, phase, noise;
};
struct agi_synth {
    const uint8_t *data;
    struct agi_voice voice[4];
    unsigned shift;
};
int agi_synth_start(struct agi_synth *, const uint8_t *, unsigned);
int agi_synth_tick(struct agi_synth *, int16_t *, unsigned);
#endif

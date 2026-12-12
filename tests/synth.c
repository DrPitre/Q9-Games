#include "../interpreters/agi/synth.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void)
{
    /* Two ticks of a 440 Hz tone and a shorter noise track. */
    uint8_t data[] = {8,   0,   15,  0,   17,  0,   19, 0, 2, 0,    15,   0x8e, 0x90,
                      255, 255, 255, 255, 255, 255, 1,  0, 0, 0xe4, 0xf3, 255,  255};
    struct agi_synth s;
    int16_t pcm[AGI_TICK_SAMPLES];
    assert(!agi_synth_start(&s, data, 7));
    assert(!agi_synth_start(&s, data, 18));
    assert(agi_synth_start(&s, data, sizeof data));
    assert(agi_synth_tick(&s, pcm, 0));
    assert(pcm[0] != 4096 && pcm[0] != -4096);
    assert(agi_synth_tick(&s, pcm, 0));
    int edges = 0;
    for (unsigned i = 1; i < AGI_TICK_SAMPLES; i++) {
        assert(pcm[i] == 4096 || pcm[i] == -4096);
        edges += pcm[i] != pcm[i - 1];
    }
    assert(edges >= 14 && edges <= 15);
    assert(!agi_synth_tick(&s, pcm, 0));
    assert(agi_synth_start(&s, data, sizeof data));
    assert(agi_synth_tick(&s, pcm, 15));
    for (unsigned i = 0; i < AGI_TICK_SAMPLES; i++)
        assert(!pcm[i]);
    for (unsigned n = 0; n < sizeof data; n++) {
        if (agi_synth_start(&s, data, n))
            for (int i = 0; i < 4; i++)
                agi_synth_tick(&s, pcm, 0);
    }
    puts("PASS AGI pitch, duration, noise, mute and short sound resources");
}

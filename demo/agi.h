/* One step per AGI cycle. Use the normal keyboard decoder and game logic. */
static unsigned demo_key(unsigned step, int gallery)
{
    static const char look[] = "look\r", paint[] = "paint mural\r", east[] = "east\r";
    const char *word = NULL;
    if (!gallery) {
        if (step < 5)
            word = look + step;
        if (step == 12) {
            key(27);
            key('[');
            key('C');
        }
    } else {
        if (step == 0 || step == 56 || step == 92) {
            key(27);
            key('[');
            key(step == 0 ? 'C' : 'A');
        }
        if (step >= 98 && step < 110)
            word = paint + (step - 98);
        if (step >= 135 && step < 140)
            word = east + (step - 135);
    }
    if (word)
        key(*word);
    return word ? 10 : 5;
}

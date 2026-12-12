/* Q9 WINMAN demonstration. Only the children's standard paths are redirected. */
#include "programs/user.h"

static int pane[4], child[4], error;
static void write_bytes(int i, const void *data, unsigned n)
{
    if (call3(Q9A_I_WRITE, pane[i], (uintptr_t)data, n).value != n)
        error = 1;
}
static void text(int i, const char *s) { write_bytes(i, s, length(s)); }
static void sleep_ticks(unsigned n) { call(Q9A_SLEEP, n, 0); }
static void focus(int i) { text(i, "\033!"); }
static void grid(void) { write_bytes(0, "\033p\0", 3); }
static void full(int i) { text(i, "\033p\005"); }
static void clear(int i, unsigned bg, unsigned fg)
{
    const unsigned char seq[] = {27, 113, 0, 27, 48, 27, 49, 6, bg, 27, 50, fg, 27, 51, 6, 12};
    write_bytes(i, seq, sizeof seq);
}
static void arrange(int mixed)
{
    static const unsigned char boxes[2][4][4] = {
        {{0, 0, 82, 27}, {42, 5, 86, 25}, {4, 16, 82, 28}, {44, 23, 84, 25}},
        {{0, 0, 76, 29}, {48, 1, 80, 26}, {0, 20, 76, 28}, {52, 18, 76, 30}}};
    static const unsigned char bg[] = {0, 1, 0, 5}, fg[] = {11, 15, 10, 15};
    grid();
    for (int i = 0; i < 4; i++) {
        const unsigned char *b = boxes[mixed][i];
        const unsigned char seq[] = {27, 32, 0, b[0], b[1], b[2], b[3], 15, 0};
        write_bytes(i, seq, sizeof seq);
        clear(i, bg[i], fg[i]);
    }
}
static int trace;
static void message(const char *s) { call3(Q9A_I_WRITE, 2, (uintptr_t)s, length(s)); }
static void report(const char *name, int code)
{
    char buf[20];
    int pos = sizeof buf;
    unsigned n = code < 0 ? -code : code;
    buf[--pos] = 0;
    do {
        buf[--pos] = '0' + n % 10;
        n /= 10;
    } while (n);
    message("q9demo: ");
    message(name);
    message(" error ");
    message(buf + pos);
    message("\r\n");
    error = 1;
}
static void start(int i, const char *name, const char *args)
{
    if (error || child[i])
        return;
    text(i, "\0332\016q9$ ");
    text(i, name);
    text(i, " ");
    text(i, args);
    text(i, "\r\n");
    const unsigned char color[] = {27, 50, i == 2 ? 10 : i == 0 ? 11 : 15};
    write_bytes(i, color, sizeof color);
    /* Paths 0..2 belong to this process. Keep the controller's stderr. */
    for (int path = 0; path < 2; path++) {
        if (call(Q9A_I_CLOSE, path, 0).value < 0 || call(Q9A_I_DUP, pane[i], 0).value != path) {
            report("redirect", path);
            return;
        }
    }
    int pid = fork_program_paths(name, args, 3).value;
    if (pid == -221) {
        int64_t head = call(Q9A_LOAD, (uintptr_t)name, 5).value;
        if (head < 0) {
            report(name, head);
            return;
        }
        pid = fork_program_paths(name, args, 3).value;
        call(Q9A_UNLINK, head, 0);
    }
    if (pid <= 0)
        report(name, pid);
    else
        child[i] = pid;
}
static void join(int i)
{
    if (child[i]) {
        struct wait_result r = wait_for(child[i], 0);
        if (r.pid != child[i] || r.status)
            report("child", r.pid < 0 ? r.pid : r.status);
        child[i] = 0;
    }
}
static void join_all(void)
{
    for (int i = 0; i < 4; i++)
        join(i);
}
static void game(int i)
{
    switch (i) {
    case 0:
        start(i, "agi", "--demo bayou");
        break;
    case 1:
        start(i, "zmachine", "--demo beacon");
        break;
    case 2:
        start(i, "zmachine", "--demo raakatu");
        break;
    case 3:
        start(i, "agi", "--demo dept");
        break;
    }
}
static void command(int i, unsigned round)
{
    switch (i) {
    case 0:
        start(i, "list", round % 2 ? "/dd/CMDS/wdev" : "/dd/CMDS/wstack");
        break;
    case 1:
        if (round % 2)
            start(i, "mdir", "");
        else
            start(i, "dir", "/dd/CMDS");
        break;
    case 2:
        if (round % 3 == 0)
            start(i, "ident", "/dd/CMDS/agi");
        else if (round % 3 == 1)
            start(i, "procs", "");
        else
            start(i, "mfree", "");
        break;
    case 3:
        start(i, "list", round % 2 ? "/dd/CMDS/wgrid" : "/dd/CMDS/wcolors");
        break;
    }
}
static void run(void)
{
    grid();
    for (int i = 0; i < 4; i++) {
        clear(i, i == 1, 15);
        game(i);
    }
    for (int i = 0; i < 4 && !error; i++) {
        focus(i);
        sleep_ticks(65);
    }
    join_all();
    if (error)
        return;
    if (trace)
        message("Mixed windows\r\n");
    arrange(1);
    game(0);
    game(3);
    for (int r = 0; r < 16 && !error; r++) {
        if (!(r % 4))
            focus((1 + r / 4) % 4);
        command(1, r);
        command(2, r);
        join(1);
        join(2);
        sleep_ticks(42);
    }
    join_all();
    if (error)
        return;
    grid();
    static const unsigned order[] = {0, 1, 3, 2};
    for (int j = 0; j < 4 && !error; j++) {
        if (trace)
            message("Game close-up\r\n");
        int i = order[j];
        clear(i, i == 1, 15);
        full(i);
        game(i);
        join(i);
        sleep_ticks(135);
        grid();
        sleep_ticks(45);
    }
    if (error)
        return;
    if (trace)
        message("Shells\r\n");
    arrange(0);
    for (int r = 0; r < 20 && !error; r++) {
        if (!(r % 5))
            focus(r / 5);
        for (int i = 0; i < 4; i++)
            command(i, r);
        join_all();
        sleep_ticks(34);
    }
    sleep_ticks(90);
}
int main(int argc, char **argv)
{
    trace = argc == 2 && equal(argv[1], "--trace");
    for (int i = 0; i < 4; i++) {
        char name[] = "/w1";
        name[2] += i;
        pane[i] = call(Q9A_I_OPEN, (uintptr_t)name, 3).value;
        if (pane[i] < 3) {
            report(name, pane[i]);
            return 1;
        }
    }
    run();
    join_all();
    grid();
    for (int i = 0; i < 4; i++) {
        const unsigned char reset[] = {27, 113, 0, 27, 48, 27, 50, 15, 27, 51, 0, 27, 52, 11, 12};
        write_bytes(i, reset, sizeof reset);
    }
    full(0);
    return error;
}

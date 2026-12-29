#include "port.h"
#include "step.h"

enum { FRAME_WIDTH = 640, FRAME_HEIGHT = 480 };
#include "window32.h"

static void replay(void) {
    static int at;
    static char op;
    for (;;) {
        if (!op && fscanf(script, "%d %c", &at, &op) != 2)
            fail("Missing replay end");
        if (at > tick)
            break;
        int x, y, b;
        unsigned side = MEM32(0x4adf7c);
        fprintf(trace, "%d %c pc=%x mode=%x level=%d funds=%d\n",
                tick, op, g_cur_func, dos32_video_mode(), (int)MEM32(0x4a9bb4),
                side < 7 ? (int)MEM32(0x4be290 + 4 * side) : 0);
        fflush(trace);
        if (op == 'q') {
            dos32_quit = 1;
            break;
        }
        if (op == 'f')
            present(true);
        else if (op == 'k' && fscanf(script, "%d%d", &x, &b) == 2)
            dos32_key(x, b);
        else if (op == 'm' && fscanf(script, "%d%d%d", &x, &y, &b) == 3)
            dos32_mouse(x, y, b);
        else
            fail("Invalid replay event");
        op = 0;
    }
}

static int parse_scale(const char *s) {
    char *end;
    long n = strtol(s, &end, 10);
    if (*end || n < 1 || n > INT_MAX / 640)
        fail("Invalid scale");
    return (int)n;
}

// NETZ tests the interrupt enable register to detect a serial adapter.
static int serial_in(uint32_t port, uint8_t *value) {
    if (port != 0x2f9 && port != 0x3f9 && port != 0x2e9 && port != 0x3e9)
        return 0;
    *value = 0xff;
    return 1;
}

static int serial_out(uint32_t port, uint8_t value) {
    return serial_in(port, &value);
}

int main(int argc, char **argv) {
    int scale = 0;
    bool replay_mode = false, stats = false;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--licenses")) {
            puts(notices);
            return 0;
        } else if (!strcmp(argv[i], "--replay"))
            replay_mode = true;
        else if (!strcmp(argv[i], "-stats") && i + 1 < argc &&
                 !SDL_strcasecmp(argv[i + 1], "UNITS.CFG")) {
            stats = true;
            ++i;
        } else if (!strcmp(argv[i], "--scale") && i + 1 < argc)
            scale = parse_scale(argv[++i]);
        else if (!strncmp(argv[i], "--scale=", 8))
            scale = parse_scale(argv[i] + 8);
        else
            fail("Unknown option %s", argv[i]);
    }
    if (!SDL_Init(replay_mode ? 0 : SDL_INIT_VIDEO))
        fail("%s", SDL_GetError());
    if (replay_mode) {
#ifdef _WIN32
        _putenv_s("DOS32_EPOCH", "946684800");
#else
        setenv("DOS32_EPOCH", "946684800", 1);
#endif
        char path[1024];
        snprintf(path, sizeof path, "%sreplay.txt", dos_game_root());
        script = fopen(path, "r");
        snprintf(path, sizeof path, "%strace.txt", dos_game_root());
        trace = fopen(path, "w");
        if (!script || !trace)
            fail("Replay files unavailable");
        // The optional 's' header selects the normal -stats command line.
        int first = fgetc(script);
        if (first == 's')
            stats = true;
        else if (first != EOF)
            ungetc(first, script);
        dos32_virtual_clock = 1;
    } else {
        window = dos_open_window("K.K.N.D.", 640, 480, scale);
        if (!window)
            fail("Window creation failed: %s", SDL_GetError());
    }
    start_audio(replay_mode);
    dos32_port_in = serial_in;
    dos32_port_out = serial_out;
    dos32_on_retrace = frame;
    dos32_on_poll = timer_poll;
    dos32_config cfg = {.root = dos_game_root(),
                        .cwd = "\\",
                        .args = stats ? "-stats UNITS.CFG" : "",
                        .cd_label = "KKND",
                        .env = "BLASTER=A220 I5 D1 H5 T6",
                        .progname = "C:\\KKND.EXE",
                        .image = program,
                        .image_base = 0x400000,
                        .image_size = program_size,
                        .entry = ENTRY,
                        .stack = STACK,
                        .log = getenv("KKND_TRACE") != NULL,
                        .interrupt = window_service};
    int rc = dos32_run(&cfg);

    close_files();
    end_audio(trace);
    if (script) {
        fprintf(trace, "exit %d tick %d\n", rc, tick);
        fclose(script);
        fclose(trace);
#ifdef DOS_COVERAGE
        SDL_IOStream *out = game_file("blocks.bin", "wb");
        if (!out || SDL_WriteIO(out, hits, sizeof hits) != sizeof hits || !SDL_CloseIO(out))
            fail("coverage");
#endif
    }
    dos_close_window();
    SDL_Quit();
    return rc;
}

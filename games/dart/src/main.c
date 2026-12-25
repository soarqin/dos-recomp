#include "port.h"
#include "step.h"

enum { FRAME_WIDTH = 640, FRAME_HEIGHT = 480 };

#include "window32.h"
#include "publisher.h"
#include "logo.h"

// The palette loop at 412FC9h samples a retrace lasting less than a
// millisecond. Let guest time stop during presentation so a slow host
// frame cannot consume that pulse. Pace the desktop at the 70 Hz callback.
static void desktop_frame(void) {
    static Uint64 next;
    Uint64 now = SDL_GetTicksNS();
    if (now < next)
        SDL_DelayNS(next - now);
    else if (now - next > 1000000000 / 70)
        next = now;
    next += 1000000000 / 70;
    frame();
}

static void replay(void) {
    static int at;
    static char op;
    for (;;) {
        if (!op && fscanf(script, "%d %c", &at, &op) != 2)
            fail("Missing replay end");
        if (at > tick)
            break;
        int x, y, b;
        fprintf(trace, "%d %c pc=%x mode=%x\n", tick, op, g_cur_func, dos32_video_mode());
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
    if (*end || n < 1 || n > INT_MAX / FRAME_WIDTH)
        fail("Invalid scale");
    return (int)n;
}

int main(int argc, char **argv) {
    int scale = 0;
    bool replay_mode = false;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--licenses")) {
            puts(notices);
            return 0;
        } else if (!strcmp(argv[i], "--replay"))
            replay_mode = true;
        else if (!strcmp(argv[i], "--scale") && i + 1 < argc)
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
        snprintf(path, sizeof path, "%sreplay.txt", SDL_GetBasePath());
        script = fopen(path, "r");
        snprintf(path, sizeof path, "%strace.txt", SDL_GetBasePath());
        trace = fopen(path, "w");
        if (!script || !trace)
            fail("Replay files unavailable");
    } else {
        window = dos_open_window("运镖天下", FRAME_WIDTH, FRAME_HEIGHT, scale);
        if (!window)
            fail("Window creation failed: %s", SDL_GetError());
    }
    if (!publisher_logo()) {
        dos_close_window();
        SDL_Quit();
        return 0;
    }
    start_audio(replay_mode);
    dos32_virtual_clock = 1;
    dos32_on_retrace = replay_mode ? frame : desktop_frame;
    dos32_config cfg = {.root = SDL_GetBasePath(),
                        .cwd = "\\",
                        .args = "",
                        .progname = "C:\\DART0.EXE",
                        .image = program,
                        .image_base = 0x400000,
                        .image_size = program_size,
                        .entry = ENTRY,
                        .stack = STACK,
                        .log = getenv("DART_TRACE") != NULL,
                        .interrupt = window_service};
    int rc = dos32_run(&cfg);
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

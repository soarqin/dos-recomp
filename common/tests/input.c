// Exercise the SDL event pump against a recording DOS/4GW driver. No game,
// video hardware, system cursor or wall-clock delays are needed.
#include "display.h"
#include "dos32.h"
#include <stdio.h>
#include <stdlib.h>

#define CHECK(expr)                                                                                \
    do {                                                                                           \
        if (!(expr)) {                                                                             \
            fprintf(stderr, "Input test failed at line %d: %s\n", __LINE__, #expr);                \
            exit(1);                                                                               \
        }                                                                                          \
    } while (0)

enum { FRAME_WIDTH = 320, FRAME_HEIGHT = 200 };
static int scans[32], scan_count, samples, x, y, state;
static bool enabled;
volatile int dos32_quit;
static uint32_t recomp_get_if(void) { return enabled ? 512 : 0; }
static int service(int n, dos32_regs *r) { return 0; }
static void fail(const char *fmt, ...) { abort(); }
static void mix_frame(void) {}
static void replay(void) { abort(); }
static SDL_IOStream *game_file(const char *path, const char *mode) { abort(); }
int dos32_frame(uint32_t *out, int mw, int mh, int *w, int *h) { return 0; }
int dos32_video_mode(void) { return 0x13; }
void dos32_key(int sc, int down) {
    CHECK(scan_count < SDL_arraysize(scans));
    scans[scan_count++] = sc | (down ? 0 : 128);
}
void dos32_mouse(int px, int py, int buttons) {
    x = px;
    y = py;
    state = buttons;
    ++samples;
}
void dos32_mouse_move(double dx, double dy, int buttons) {
    dos32_mouse(x + (int)dx, y + (int)dy, buttons);
}

#include "window32.h"

static void key(SDL_Scancode sc, bool down) {
    SDL_Event e = {.key = {.type = down ? SDL_EVENT_KEY_DOWN : SDL_EVENT_KEY_UP,
                           .scancode = sc, .down = down}};
    CHECK(SDL_PushEvent(&e));
}

static void button(int px, int py, int button, bool down) {
    SDL_Event e = {.button = {.type = down ? SDL_EVENT_MOUSE_BUTTON_DOWN : SDL_EVENT_MOUSE_BUTTON_UP,
                              .x = px, .y = py, .button = button, .down = down}};
    CHECK(SDL_PushEvent(&e));
}

static void motion(int px, int py) {
    SDL_Event e = {.motion = {.type = SDL_EVENT_MOUSE_MOTION, .x = px, .y = py}};
    CHECK(SDL_PushEvent(&e));
}

static void burst(void) {
    dos32_regs handler = {.eax = 0x0c, .ecx = 0x1f, .edx = 0x10000};
    CHECK(!window_service(0x33, &handler));
    key(SDL_SCANCODE_ESCAPE, true);
    key(SDL_SCANCODE_ESCAPE, false);
    key(SDL_SCANCODE_ESCAPE, true);
    key(SDL_SCANCODE_ESCAPE, false);
    button(20, 30, SDL_BUTTON_LEFT, true);
    button(24, 32, SDL_BUTTON_LEFT, false);
    button(40, 50, SDL_BUTTON_RIGHT, true);
    button(46, 54, SDL_BUTTON_RIGHT, false);
    motion(90, 120);
    frame();
    CHECK(!samples && !scan_count); // IRQs masked
    enabled = true;
    frame();
    CHECK(samples == 1 && state == 1 && x == 20 && y == 30);
    CHECK(scan_count == 1 && scans[0] == 1);
    frame();
    CHECK(samples == 1 && scan_count == 1);
    frame();
    CHECK(samples == 2 && !state && x == 24 && y == 32);
    CHECK(scan_count == 2 && scans[1] == 129);
    frame();
    CHECK(samples == 3 && state == 2 && x == 40 && y == 50);
    CHECK(scan_count == 3 && scans[2] == 1);
    frame();
    frame();
    CHECK(samples == 4 && !state && x == 46 && y == 54);
    CHECK(scan_count == 4 && scans[3] == 129);
    frame();
    CHECK(samples == 5 && !state && x == 90 && y == 120);
}

static void drag(void) {
    button(1, 2, SDL_BUTTON_LEFT, true);
    key(SDL_SCANCODE_LCTRL, true);
    key(SDL_SCANCODE_RCTRL, true);
    key(SDL_SCANCODE_LCTRL, false);
    frame();
    int before = samples;
    for (int i = 0; i < 4096; ++i)
        motion(i % 320, i % 200);
    frame();
    CHECK(samples == before + 1 && state == 1 && x == 4095 % 320 && y == 4095 % 200);
    frame();
    CHECK(samples == before + 1 && scan_count == 5 && scans[4] == 29);
    // Lose focus with a key held and a complete click still queued.
    button(100, 100, SDL_BUTTON_LEFT, false);
    button(120, 100, SDL_BUTTON_LEFT, true);
    key(SDL_SCANCODE_A, true);
    SDL_Event lost = {.type = SDL_EVENT_WINDOW_FOCUS_LOST};
    CHECK(SDL_PushEvent(&lost));
    frame();
    frame();
    CHECK(!state && !pointer_pending() && scan_count == 6 && scans[5] == 157);
}

static void keyboard(void) {
    SDL_KeyboardEvent e = {.scancode = SDL_SCANCODE_A, .down = true};
    window_key(window, &e, true);
    e.repeat = true;
    window_key(window, &e, true);
    window_key(window, &e, false);
    unsigned char code;
    CHECK(take_key((InputTime){0}, &code) && code == 30);
    CHECK(take_key((InputTime){0}, &code) && code == 30);
    CHECK(first == last);
    for (int i = 0; i < 256; ++i)
        window_key(window, &e, true);
    e.repeat = e.down = false;
    window_key(window, &e, true);
    CHECK(take_key((InputTime){0}, &code) && code == 158 && first == last);
}

static void warp(void) {
    presented_mode = dos32_video_mode();
    dos32_regs r = {.eax = 4, .ecx = 160, .edx = 60};
    CHECK(!window_service(0x33, &r));
    CHECK(mouse_warped && mouse_anchor.x == 80 && mouse_anchor.y == 60);
    x = 80;
    y = 60;
    SDL_FlushEvents(SDL_EVENT_FIRST, SDL_EVENT_LAST);
    pointer_motion(120, 80, warp_time - 1);
    frame();
    CHECK(x == 80 && y == 60);
    button(80, 60, SDL_BUTTON_LEFT, true);
    frame();
    CHECK(x == 80 && y == 60 && state == 1);
    enabled = false;
    motion(86, 57);
    frame();
    CHECK(x == 86 && y == 57 && state == 1);
    // A long stall fills the queue. The next release must still end the drag.
    for (int i = 0; i < 65; ++i)
        button(86, 57, SDL_BUTTON_LEFT, i % 2);
    frame();
    enabled = true;
    frame();
    CHECK(!state && !pointer_pending());
}

static void polling(void) {
    dos32_regs clear = {.eax = 0x0c};
    CHECK(!window_service(0x33, &clear));
    enabled = false;
    button(86, 57, SDL_BUTTON_LEFT, true);
    button(86, 57, SDL_BUTTON_LEFT, false);
    frame();
    CHECK(state == 1);
    frame();
    frame();
    CHECK(!state && !pointer_pending());
}

int main(void) {
    SDL_SetHintWithPriority(SDL_HINT_VIDEO_DRIVER, "dummy", SDL_HINT_OVERRIDE);
    CHECK(SDL_Init(SDL_INIT_VIDEO));
    window = dos_open_window("Input test", FRAME_WIDTH, FRAME_HEIGHT, 1);
    CHECK(window);
    SDL_FlushEvents(SDL_EVENT_FIRST, SDL_EVENT_LAST);
    burst();
    drag();
    keyboard();
    warp();
    polling();
    dos_close_window();
    SDL_Quit();
    puts("Verified short taps, button coordinates, drag motion, key aliases and focus loss");
    return 0;
}

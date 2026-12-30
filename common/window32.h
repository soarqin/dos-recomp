#pragma once
#include "display.h"
#include "dos_paths.h"
#if defined(SDL_PLATFORM_IOS) || defined(SDL_PLATFORM_ANDROID)
#include <SDL3/SDL_main.h>
#elif defined(__EMSCRIPTEN__)
#include <emscripten.h>
#endif
#include "input.h"
#include <limits.h>

static SDL_Window *window;
static int tick;
static FILE *script, *trace;
extern const char notices[];

static void replay(void);

static int presented_mode = -1;
static int mouse_buttons;
static SDL_Point mouse_anchor, mouse_target;
static SDL_Rect mouse_range;
static bool warp_pending, mouse_warped, button_callback, sample_position = true;
static Uint64 warp_time;

static void position_mouse(void) {
    // When switching video modes the old viewport may still be on screen.
    warp_pending = presented_mode != dos32_video_mode();
    if (warp_pending)
        return;
    SDL_Point size = dos_frame_size();
    // Mode 13h has 640 horizontal driver units for 320 pixels.
    int w = mouse_range.w ? mouse_range.w : (presented_mode == 0x13 ? 640 : size.x);
    int h = mouse_range.h ? mouse_range.h : size.y;
    int px = (mouse_target.x - mouse_range.x) * size.x / w;
    int py = (mouse_target.y - mouse_range.y) * size.y / h;
    warp_time = SDL_GetTicksNS();
    mouse_warped = dos_warp_mouse(px, py, &mouse_anchor);
}

// Observe INT 33h after the port's own services, leaving the DOS/4GW driver
// in charge of the guest position, button state, mickeys and callbacks.
static int window_service(int n, dos32_regs *r) {
    if (service(n, r))
        return 1;
    if (n != 0x33 || script || !window)
        return 0;
    int x = (Sint16)r->ecx, y = (Sint16)r->edx;
    switch ((Uint16)r->eax) {
    case 0:
    case 0x21:
        mouse_range = (SDL_Rect){0};
        warp_pending = mouse_warped = button_callback = false;
        sample_position = true;
        break;
    case 4:
        // A retrace can submit an absolute sample before the driver polls it.
        // Keep the buttons but cancel that position before AX=04h takes effect.
        dos32_mouse_move(0, 0, mouse_buttons);
        mouse_target = (SDL_Point){x, y};
        position_mouse();
        break;
    case 7:
        mouse_range.x = SDL_min(x, y);
        mouse_range.w = SDL_abs(y - x) + 1;
        sample_position = true;
        break;
    case 8:
        mouse_range.y = SDL_min(x, y);
        mouse_range.h = SDL_abs(y - x) + 1;
        sample_position = true;
        break;
    case 0x0c:
    case 0x14:
        button_callback = r->edx && (r->ecx & 0x1e);
        break;
    }
    return 0;
}

static void present(bool dump) {
    static uint32_t pixels[FRAME_WIDTH * FRAME_HEIGHT];
    int w, h;
    if (!dos32_frame(pixels, FRAME_WIDTH, FRAME_HEIGHT, &w, &h))
        return;
    if (dump) {
        char name[32];
        snprintf(name, sizeof name, "frame%d.bmp", tick);
        SDL_Surface *s = SDL_CreateSurfaceFrom(w, h, SDL_PIXELFORMAT_XRGB8888, pixels, w * 4);
        if (!s || !SDL_SaveBMP_IO(s, game_file(name, "wb"), true))
            fail("%s", SDL_GetError());
        SDL_DestroySurface(s);
        return;
    }
    if (!dos_present(pixels, w, h))
        fail("Presentation failed: %s", SDL_GetError());
    if (presented_mode != dos32_video_mode()) {
        presented_mode = dos32_video_mode();
        mouse_warped = false;
        sample_position = true;
        if (warp_pending)
            position_mouse();
    }
}

static void window_input(void) {
    SDL_Event e;
    while (SDL_PollEvent(&e)) {
        switch (e.type) {
        case SDL_EVENT_WINDOW_MOUSE_LEAVE:
        case SDL_EVENT_WINDOW_RESIZED:
            mouse_warped = false;
            sample_position = true;
            break;
        case SDL_EVENT_WINDOW_FOCUS_GAINED:
        case SDL_EVENT_WINDOW_MOUSE_ENTER:
            sample_position = true;
            break;
        case SDL_EVENT_QUIT:
        case SDL_EVENT_WINDOW_CLOSE_REQUESTED:
            dos32_quit = 1;
            break;
        case SDL_EVENT_WINDOW_FOCUS_LOST:
            warp_pending = mouse_warped = false;
            release_pointer();
            release_keys();
            mouse_buttons = 0;
            dos32_mouse_move(0, 0, 0);
            break;
        case SDL_EVENT_KEY_DOWN:
        case SDL_EVENT_KEY_UP:
            window_key(window, &e.key, false);
            break;
        case SDL_EVENT_MOUSE_BUTTON_DOWN:
        case SDL_EVENT_MOUSE_BUTTON_UP:
            window_button(&e.button);
            break;
        case SDL_EVENT_MOUSE_MOTION:
            pointer_motion(e.motion.x, e.motion.y, e.motion.timestamp);
            break;
        }
    }
    // dos32 drains the scan queue in one poll. With IF clear it would
    // send a scan intended for the game's IRQ1 handler to the BIOS.
    bool interrupts = recomp_get_if() != 0;
    InputTime time = {tick, 1};
    unsigned char code;
    while (interrupts && take_key(time, &code))
        dos32_key(code & 127, code < 128);
    if (warp_pending)
        return;
    if (sample_position && SDL_GetMouseFocus() == window && SDL_GetKeyboardFocus() == window) {
        if (!pointer_pending() && !mouse_warped) {
            float x, y;
            SDL_GetMouseState(&x, &y);
            pointer_motion(x, y, SDL_GetTicksNS());
        }
        sample_position = false;
    }
    PointerSample sample;
    // A polling loop can read INT 33h/03h with IRQs off. Only defer button
    // transitions when the driver has a callback that must observe them.
    bool wait = button_callback && !interrupts;
    if (wait ? !take_motion(&sample) : !take_pointer(time, &sample))
        return;
    mouse_buttons = sample.buttons;
    SDL_Point p;
    if (!dos_window_point(sample.x, sample.y, &p) ||
        (mouse_warped && sample.timestamp < warp_time)) {
        dos32_mouse_move(0, 0, mouse_buttons);
    } else if (mouse_warped) {
        // Absolute polling would undo AX=04h even on a stationary click.
        dos32_mouse_move(p.x - mouse_anchor.x, p.y - mouse_anchor.y, mouse_buttons);
        mouse_anchor = p;
    } else {
        dos32_mouse(p.x, p.y, mouse_buttons);
    }
}

static void frame(void) {
    ++tick;
    mix_frame();
    if (script) {
        replay();
        return;
    }
    present(false);
#ifdef __EMSCRIPTEN__
    // The lifted guest loop is synchronous. Let the browser present and feed SDL.
    emscripten_sleep(0);
#endif
    window_input();
}

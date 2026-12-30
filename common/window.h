#include "display.h"

static void mouse_buttons(int state) {
    for (int i = 0; i < 2; ++i) {
        if ((buttons ^ state) & (1 << i)) {
            unsigned edge = !(state & (1 << i));
            mouse_changes[edge][i].count++;
            mouse_changes[edge][i].x = mx;
            mouse_changes[edge][i].y = my;
        }
    }
    if ((buttons ^ state) & 1)
        events |= (state & 1) ? 2 : 4;
    if ((buttons ^ state) & 2)
        events |= (state & 2) ? 8 : 16;
    buttons = state;
}

static void mouse_input(int x, int y, int state) {
#ifdef DOS_MOUSE_CURSOR
    x = SDL_clamp(x, mouse_left / MOUSE_SCALE, mouse_right / MOUSE_SCALE);
    y = SDL_clamp(y, mouse_top / MOUSE_SCALE_Y, mouse_bottom / MOUSE_SCALE_Y);
#endif
    if (mx != x * MOUSE_SCALE || my != y * MOUSE_SCALE_Y)
        events |= 1;
    mouse_dx += x * MOUSE_SCALE - mx;
    mouse_dy += y * MOUSE_SCALE_Y - my;
    mx = x * MOUSE_SCALE;
    my = y * MOUSE_SCALE_Y;
    mouse_buttons(state);
}

static bool paused, touching;
static Uint64 touch_release, escape_release;
static SDL_FingerID finger;
static Uint64 previous, next_frame, touch_start;

// Last physical pointer position in frame pixels, independent of DOS units.
static SDL_Point mouse_anchor;
static bool have_anchor;
static Uint64 warp_time;

static void reset_mouse_anchor(void) {
    have_anchor = false;
    warp_time = 0;
}

static void position_mouse(int x, int y) {
    if (have_anchor && mx == x && my == y)
        return;
    mx = x;
    my = y;
#ifndef DOS_MOUSE_POINT
    // Ports with DOS_MOUSE_POINT own their map and menu coordinate transforms.
    if (!headless && !touching && !touch_release) {
        warp_time = SDL_GetTicksNS();
        if (dos_warp_mouse(mx / MOUSE_SCALE, my / MOUSE_SCALE_Y, &mouse_anchor))
            have_anchor = true;
    }
#endif
}

static void deliver(int state) {
    mouse_buttons(state);
    // Don't merge make/break when both arrive within a single frame.
    if ((events & mouse_mask & 30) && (cpu.flags & FLAG_IF))
        callback(0);
}

static void point(float x, float y, Uint64 timestamp) {
    SDL_Point p;
    if (timestamp && timestamp < warp_time)
        return;
    if (!dos_window_point(x, y, &p))
        return;
#ifdef DOS_MOUSE_POINT
    game_mouse_point(p.x, p.y, buttons);
#else
    int px = p.x, py = p.y;
    if (warp_time && have_anchor) {
        // Ignore warp feedback. If the platform cannot warp the pointer,
        // continue from the guest position using real movement only.
        if (p.x == mouse_anchor.x && p.y == mouse_anchor.y)
            return;
        SDL_Point size = dos_frame_size();
        px = SDL_clamp(mx / MOUSE_SCALE + p.x - mouse_anchor.x, 0, size.x - 1);
        py = SDL_clamp(my / MOUSE_SCALE_Y + p.y - mouse_anchor.y, 0, size.y - 1);
    }
    if (px == p.x && py == p.y)
        warp_time = 0;
    mouse_anchor = p;
    have_anchor = true;
    mouse_input(px, py, buttons);
#endif
}

// Convert once per guest update, even with a high polling rate mouse. Never
// move across an undelivered release (that would extend the drag).
static void flush_motion(void) {
    PointerSample sample;
    if (take_motion(&sample))
        point(sample.x, sample.y, sample.timestamp);
}

static void update_pointer(void) {
    // A callback with IF clear cannot consume the press yet. Keep its
    // coordinates and the following release together until it can run.
    if (mouse_mask && !(cpu.flags & FLAG_IF))
        return;
    PointerSample sample;
    if (!take_pointer(input_time(), &sample))
        return;
    // A click at the warp anchor must retain the exact DOS coordinates.
    if (!warp_time || sample.timestamp)
        point(sample.x, sample.y, sample.timestamp);
    deliver(sample.buttons);
}

SDL_AppResult SDL_AppEvent(void *state, SDL_Event *e) {
    switch (e->type) {
    case SDL_EVENT_WINDOW_MOUSE_LEAVE:
    case SDL_EVENT_WINDOW_RESIZED:
        reset_mouse_anchor();
        break;
    case SDL_EVENT_QUIT:
    case SDL_EVENT_WINDOW_CLOSE_REQUESTED:
        return SDL_APP_SUCCESS;
    case SDL_EVENT_WINDOW_MINIMIZED:
        paused = true;
        break;
    case SDL_EVENT_WINDOW_RESTORED:
        previous = SDL_GetTicks();
        paused = false;
        break;
    case SDL_EVENT_WINDOW_FOCUS_LOST:
        reset_mouse_anchor();
        release_keys();
        release_pointer();
        escape_release = 0;
        touching = false;
        touch_release = 0;
        deliver(0);
        break;
    case SDL_EVENT_KEY_DOWN:
    case SDL_EVENT_KEY_UP:
#ifdef BIOS_KEYBOARD
        window_key(window, &e->key, true);
#else
        window_key(window, &e->key, false);
#endif
        break;
    case SDL_EVENT_MOUSE_MOTION:
        pointer_motion(e->motion.x, e->motion.y, e->motion.timestamp);
        break;
    case SDL_EVENT_MOUSE_BUTTON_DOWN:
    case SDL_EVENT_MOUSE_BUTTON_UP:
        window_button(&e->button);
        update_pointer();
        break;
    case SDL_EVENT_FINGER_DOWN:
    case SDL_EVENT_FINGER_MOTION:
    case SDL_EVENT_FINGER_UP:
    case SDL_EVENT_FINGER_CANCELED: {
        if (e->type == SDL_EVENT_FINGER_DOWN) {
            if (touch_release) {
                deliver(0);
                touch_release = 0;
            }
            if (touching) {
                touching = false;
                // Let the DOS polling loop observe Escape before its break code.
                if (!escape_release)
                    queue_key(1);
                escape_release = SDL_GetTicks() + 100;
                break;
            }
            touching = true;
            finger = e->tfinger.fingerID;
            touch_start = SDL_GetTicks();
        }
        if (!touching || finger != e->tfinger.fingerID)
            break;
        int w, h;
        SDL_GetWindowSize(window, &w, &h);
        reset_mouse_anchor();
        point(e->tfinger.x * w, e->tfinger.y * h, 0);
        if (e->type == SDL_EVENT_FINGER_UP) {
            deliver(SDL_GetTicks() - touch_start >= 500 ? 2 : 1);
            touch_release = SDL_GetTicks() + 100;
            touching = false;
        } else if (e->type == SDL_EVENT_FINGER_CANCELED)
            touching = false;
        break;
    }
    }
    return SDL_APP_CONTINUE;
}

void dos_advance(unsigned ms) {
    flush_motion();
    for (unsigned i = 0; i < ms && !quit; ++i)
        run_ms();
}

static void open_window(int scale) {
    window = dos_open_window(GAME_TITLE, SCREEN_WIDTH, SCREEN_HEIGHT, scale);
    if (!window)
        fail("Window creation failed: %s", SDL_GetError());
#ifdef SETUP_WINDOW
    extern void SETUP_WINDOW(SDL_Window *window);
    SETUP_WINDOW(window);
#endif
    previous = SDL_GetTicks();
}

SDL_AppResult SDL_AppIterate(void *state) {
    Uint64 now = SDL_GetTicks();
    if (paused || now == previous) {
#ifndef __EMSCRIPTEN__
        SDL_Delay(paused ? 16 : 1);
#endif
        return SDL_APP_CONTINUE;
    }
    if (escape_release && now >= escape_release) {
        queue_key(129);
        escape_release = 0;
    }
    if (touch_release && now >= touch_release) {
        deliver(0);
        touch_release = 0;
    }
    // Drop the backlog after sleep, resize or a breakpoint.
    Uint64 ms = now - previous;
    if (ms > 250)
        ms = 1;
    else if (ms > 50)
        ms = 50;
    previous = now;
    dos_advance((unsigned)ms);
    if (now >= next_frame) {
        int width, height;
        const void *frame = dos_render(&width, &height);
        if (!dos_present(frame, width, height))
            fail("Presentation failed: %s", SDL_GetError());
        next_frame = now + 16;
    }
    return quit ? SDL_APP_SUCCESS : SDL_APP_CONTINUE;
}

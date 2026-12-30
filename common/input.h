#pragma once
#include "scancode.h"

// Live input uses guest time, in microseconds or retraces. Leave two display
// intervals for a press, one for a release, and at least one timer sample.
typedef struct {
    Uint64 now;
    unsigned frame, until_timer;
} InputTime;

static Uint64 input_deadline(InputTime time, bool down) {
    return time.now + SDL_max(time.frame * (down ? 2 : 1), time.until_timer);
}

static unsigned char keys[256];
static unsigned first, last;
static bool physical_keys[SDL_SCANCODE_COUNT], sent_keys[128];
static unsigned char held_keys[128];
static Uint64 key_due[128];

static void sync_keys(void) {
    first = last = 0;
    SDL_memset(key_due, 0, sizeof key_due);
    for (int sc = 1; sc < 128; ++sc)
        if (sent_keys[sc] != (held_keys[sc] != 0))
            keys[last++] = sc | (held_keys[sc] ? 0 : 128);
}

static void release_keys(void) {
    SDL_memset(physical_keys, 0, sizeof physical_keys);
    SDL_memset(held_keys, 0, sizeof held_keys);
    sync_keys();
}

static void queue_key(int code) {
    if (last - first < SDL_arraysize(keys))
        keys[last++ & 255] = code;
}

static void window_key(SDL_Window *window, const SDL_KeyboardEvent *e, bool repeat) {
    int sc = scan_code(e->scancode);
    if (!sc)
        return;
    if (sc == 87 || (sc == 28 && e->down && (e->mod & SDL_KMOD_ALT))) {
        if (e->down && !e->repeat)
            SDL_SetWindowFullscreen(window, !(SDL_GetWindowFlags(window) & SDL_WINDOW_FULLSCREEN));
        return;
    }
    if (e->repeat) {
        if (repeat && e->down && physical_keys[e->scancode])
            queue_key(sc);
        return;
    }
    // Ctrl, Alt and several keypad keys share a DOS make code with another key.
    if (physical_keys[e->scancode] == e->down)
        return;
    physical_keys[e->scancode] = e->down;
    bool was_down = held_keys[sc] != 0;
    held_keys[sc] += e->down ? 1 : -1;
    if (was_down == (held_keys[sc] != 0))
        return;
    if (last - first == SDL_arraysize(keys))
        sync_keys(); // A stalled guest must never lose a break on overflow.
    else
        queue_key(sc | (e->down ? 0 : 128));
}

static bool take_key(InputTime time, unsigned char *scan) {
    if (first == last)
        return false;
    int code = keys[first & 255], sc = code & 127;
    if (time.now < key_due[sc])
        return false;
    ++first;
    *scan = code;
    sent_keys[sc] = code < 128;
    key_due[sc] = input_deadline(time, sent_keys[sc]);
    return true;
}

// Retain coordinates at button transitions. Only motion after the last
// transition may be replaced by a newer sample (including during a drag).
typedef struct {
    float x, y;
    Uint64 timestamp;
    int buttons;
} PointerSample;

static struct {
    PointerSample edges[64], motion;
    unsigned read, write;
    int physical, sent;
    bool moved;
    Uint64 due;
} pointer_input;

static void pointer_motion(float x, float y, Uint64 timestamp) {
    pointer_input.motion = (PointerSample){x, y, timestamp, pointer_input.physical};
    pointer_input.moved = true;
}

static void pointer_buttons(float x, float y, Uint64 timestamp, int state) {
    if (state == pointer_input.physical)
        return;
    pointer_input.physical = state;
    pointer_input.moved = false;
    if (pointer_input.write - pointer_input.read == SDL_arraysize(pointer_input.edges)) {
        // Collapse an unbounded backlog to the actual state, never a stuck drag.
        pointer_input.read = pointer_input.write;
        if (state == pointer_input.sent) {
            pointer_motion(x, y, timestamp);
            return;
        }
    }
    pointer_input.edges[pointer_input.write++ % SDL_arraysize(pointer_input.edges)] =
        (PointerSample){x, y, timestamp, state};
}

static void window_button(const SDL_MouseButtonEvent *e) {
    int bit = e->button == SDL_BUTTON_LEFT ? 1 : e->button == SDL_BUTTON_RIGHT ? 2 : 0;
    int state = pointer_input.physical;
    pointer_buttons(e->x, e->y, e->timestamp, e->down ? state | bit : state & ~bit);
}

static void release_pointer(void) {
    SDL_memset(&pointer_input, 0, sizeof pointer_input);
}

static bool pointer_pending(void) {
    return pointer_input.read != pointer_input.write || pointer_input.moved;
}

static bool take_motion(PointerSample *sample) {
    if (!pointer_input.moved || pointer_input.read != pointer_input.write)
        return false;
    *sample = pointer_input.motion;
    pointer_input.moved = false;
    return true;
}

static bool take_pointer(InputTime time, PointerSample *sample) {
    if (pointer_input.read == pointer_input.write)
        return take_motion(sample);
    if (time.now < pointer_input.due)
        return false;
    *sample = pointer_input.edges[pointer_input.read++ % SDL_arraysize(pointer_input.edges)];
    bool down = sample->buttons & ~pointer_input.sent;
    pointer_input.sent = sample->buttons;
    pointer_input.due = input_deadline(time, down);
    return true;
}

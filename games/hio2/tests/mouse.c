#include "tests/live.h"

int main(void) {
    live_start();
    live_move(14460, 300, 166);
    live_click(14500, 300, 166, SDL_BUTTON_LEFT);
    // VIS checks Escape on the timer IRQ, 43.9 ms after this tap.
    live_until(15500);
    SDL_Event key = {.key = {.type = SDL_EVENT_KEY_DOWN, .scancode = SDL_SCANCODE_ESCAPE,
                             .down = true}};
    SDL_AppEvent(NULL, &key);
    key.key.type = SDL_EVENT_KEY_UP;
    key.key.down = false;
    SDL_AppEvent(NULL, &key);
    live_until(17000);
    int w, h;
    const void *pixels = dos_render(&w, &h);
    bool saved = SDL_SaveFile("tap.raw", pixels, w * h * sizeof(Uint32));
    live_stop();
    return saved ? 0 : 1;
}

// Feed the real-mode SDL handlers at exact guest times on a private game copy.
#pragma once
#include "host.h"
#include <SDL3/SDL.h>
#include <stdlib.h>

SDL_AppResult SDL_AppInit(void **state, int argc, char **argv);
SDL_AppResult SDL_AppEvent(void *state, SDL_Event *event);
void SDL_AppQuit(void *state, SDL_AppResult result);

static void live_start(void) {
    SDL_SetHintWithPriority(SDL_HINT_VIDEO_DRIVER, "dummy", SDL_HINT_OVERRIDE);
    SDL_SetHintWithPriority(SDL_HINT_AUDIO_DRIVER, "dummy", SDL_HINT_OVERRIDE);
    char *args[] = {GAME_ID, "--scale", "1", "--no-midi"};
    if (SDL_AppInit(NULL, SDL_arraysize(args), args) != SDL_APP_CONTINUE)
        exit(1);
}

static void live_until(unsigned ms) {
    static unsigned now;
    if (ms < now)
        abort();
    dos_advance(ms - now);
    now = ms;
}

static void live_move(unsigned ms, int x, int y) {
    live_until(ms);
    SDL_Event move = {.motion = {.type = SDL_EVENT_MOUSE_MOTION, .timestamp = SDL_GetTicksNS(),
                                 .x = x, .y = y}};
    SDL_AppEvent(NULL, &move);
}

static void live_click(unsigned ms, int x, int y, int button) {
    live_until(ms);
    SDL_Event click = {.button = {.type = SDL_EVENT_MOUSE_BUTTON_DOWN, .timestamp = SDL_GetTicksNS(),
                                  .button = button, .down = true, .x = x, .y = y}};
    SDL_AppEvent(NULL, &click);
    click.button.type = SDL_EVENT_MOUSE_BUTTON_UP;
    click.button.down = false;
    SDL_AppEvent(NULL, &click);
}

static void live_stop(void) {
    SDL_AppQuit(NULL, SDL_APP_SUCCESS);
    SDL_Quit();
}

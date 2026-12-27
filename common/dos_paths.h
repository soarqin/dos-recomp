#pragma once
#include <SDL3/SDL.h>

// The returned directory ends in a separator and remains valid for the game.
const char *dos_game_root(void);
bool dos_local_path(char *path, size_t size, const char *name);
SDL_IOStream *dos_open_file(const char *name, const char *mode);

#include "dos_paths.h"
#include <string.h>

#if defined(DOS_MOBILE)
#include "mobile_files.h"
#endif

const char *dos_game_root(void) {
#if defined(DOS_MOBILE)
    static char *root;
    if (!root)
        root = prepare_mobile_files();
    return root;
#elif defined(__EMSCRIPTEN__)
    return "/game/";
#else
    return SDL_GetBasePath();
#endif
}

#ifndef _WIN32
static SDL_EnumerationResult SDLCALL match(void *data, const char *dir, const char *entry) {
    char *part = data;
    if (strlen(part) != strlen(entry) || SDL_strcasecmp(part, entry))
        return SDL_ENUM_CONTINUE;
    memcpy(part, entry, strlen(entry));
    return SDL_ENUM_SUCCESS;
}
#endif

bool dos_local_path(char *path, size_t size, const char *name) {
    const char *root = dos_game_root();
    if (!root || !*root || !*name || strchr(name, ':'))
        return false;
    size_t used = SDL_strlcpy(path, root, size);
    if (used >= size || SDL_strlcpy(path + used, name, size - used) >= size - used)
        return false;

    // Resolve parents as well as the leaf. Keep the requested spelling for
    // new files, but reopen an existing save even if the DOS case changes.
    char *part = path + used;
    for (;;) {
        char *end = strpbrk(part, "/\\");
        if (end)
            *end = 0;
        if (!*part || !strcmp(part, ".") || !strcmp(part, ".."))
            return false;
#ifndef _WIN32
        if (!SDL_GetPathInfo(path, NULL)) {
            part[-1] = 0;
            SDL_EnumerateDirectory(*path ? path : "/", match, part);
            part[-1] = '/';
        }
#endif
        if (!end)
            return true;
        // Some DOS programs append a separator to a directory that already
        // ends in one (for example DTK's map directory).
        do {
            *end++ = '/';
        } while (*end == '/' || *end == '\\');
        part = end;
    }
}

SDL_IOStream *dos_open_file(const char *name, const char *mode) {
    char path[1024];
    return dos_local_path(path, sizeof path, name) ? SDL_IOFromFile(path, mode) : NULL;
}

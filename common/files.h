#include "dos_paths.h"
#ifdef _WIN32
#include <direct.h>
#else
#include <unistd.h>
#endif

// Desktop saves live beside the executable. Mobile bundles are read-only.
static void open_directory(void) {
#if defined(DOS_PACKAGED)
    const char *base = dos_game_root();
    if (!base || chdir(base))
        fail("Cannot open game directory");
#elif defined(_WIN32)
    const char *base = SDL_GetBasePath();
    wchar_t *path =
        base ? (wchar_t *)SDL_iconv_string("UTF-16LE", "UTF-8", base, strlen(base) + 1) : NULL;
    if (!path || _wchdir(path))
        fail("Cannot open game directory");
    SDL_free(path);
#else
    const char *base = SDL_GetBasePath();
    if (!base || chdir(base))
        fail("Cannot open game directory");
#endif
}

static SDL_EnumerationResult SDLCALL match_name(void *data, const char *dir, const char *name) {
    if (SDL_strcasecmp(data, name))
        return SDL_ENUM_CONTINUE;
    SDL_strlcpy(data, name, 64);
    return SDL_ENUM_SUCCESS;
}

static void resolve_name(char *name) {
#if defined(DOS_PACKAGED)
    char full[1024];
    if (dos_local_path(full, sizeof full, name))
        SDL_strlcpy(name, full + strlen(dos_game_root()), 64);
#elif !defined(_WIN32)
    // DOS lookup ignores case, including when replacing an existing save.
    if (!SDL_GetPathInfo(name, NULL)) {
        char *slash = strchr(name, '/');
        if (slash) {
            char dir[64], file[64];
            *slash = 0;
            SDL_strlcpy(dir, name, sizeof dir);
            SDL_strlcpy(file, slash + 1, sizeof file);
            SDL_EnumerateDirectory(".", match_name, dir);
            SDL_EnumerateDirectory(dir, match_name, file);
            SDL_snprintf(name, 64, "%s/%s", dir, file);
        } else
            SDL_EnumerateDirectory(".", match_name, name);
    }
#endif
}

static SDL_IOStream *game_file(const char *path, const char *mode) {
#ifdef DOS_PACKAGED
    return dos_open_file(path, mode);
#else
    char name[64];
    SDL_strlcpy(name, path, sizeof name);
    resolve_name(name);
    return SDL_IOFromFile(name, mode);
#endif
}

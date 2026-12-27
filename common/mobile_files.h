// SDL can open APK resources, but the DOS/4GW runtime also uses stdio,
// opendir and stat. Seed a real private tree without replacing saves.
#pragma once
#include <stdlib.h>
#include <stdio.h>

static SDL_IOStream *resource(const char *name) {
#ifdef SDL_PLATFORM_ANDROID
    return SDL_IOFromFile(name, "rb");
#else
    char path[1024];
    const char *base = SDL_GetBasePath();
    if (!base || SDL_snprintf(path, sizeof path, "%sassets/%s", base, name) >= sizeof path)
        return NULL;
    return SDL_IOFromFile(path, "rb");
#endif
}

static bool seed_file(const char *name, const char *path) {
    if (SDL_GetPathInfo(path, NULL))
        return true;
    char tmp[1056];
    SDL_snprintf(tmp, sizeof tmp, "%s.dosports-tmp", path);
    SDL_IOStream *in = resource(name);
    if (!in)
        return false;
    SDL_IOStream *out = SDL_IOFromFile(tmp, "wb");
    Sint64 remaining = SDL_GetIOSize(in);
    char buffer[32768];
    while (out && remaining > 0) {
        size_t n = SDL_ReadIO(in, buffer, (size_t)SDL_min(remaining, sizeof buffer));
        if (!n || SDL_WriteIO(out, buffer, n) != n)
            break;
        remaining -= n;
    }
    SDL_CloseIO(in);
    if (out && SDL_CloseIO(out) && !remaining && SDL_RenamePath(tmp, path))
        return true;
    SDL_RemovePath(tmp);
    return false;
}

static char *prepare_mobile_files(void) {
    char *root = SDL_GetPrefPath("DOSPorts", DOS_PORT_ID);
    SDL_IOStream *index = resource("dosports.lst");
    char *list = index ? SDL_LoadFile_IO(index, NULL, true) : NULL;
    if (!list || !root)
        goto error;
    for (char *line = list; *line;) {
        char *end = strchr(line, '\n');
        if (!end || end == line)
            goto error;
        *end = 0;
        char path[1024];
        int n = SDL_snprintf(path, sizeof path, "%s%s", root, line);
        if (n < 0 || (size_t)n >= sizeof path)
            goto error;
        if (end[-1] == '/') {
            if (!SDL_CreateDirectory(path))
                goto error;
        } else if (!seed_file(line, path)) {
            SDL_Log("Cannot stage %s", line);
            goto error;
        }
        line = end + 1;
    }
    SDL_free(list);
    return root;
error:
    SDL_Log("Cannot prepare game files: %s", SDL_GetError());
    SDL_free(list);
    SDL_free(root);
    return NULL;
}

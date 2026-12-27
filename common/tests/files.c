#include "dos_paths.h"
#include <stdio.h>
#include <string.h>

#define CHECK(expr) do {                                                          \
    if (!(expr)) {                                                                \
        fprintf(stderr, "File test failed at line %d: %s\n", __LINE__, #expr);     \
        return 1;                                                                 \
    }                                                                             \
} while (0)

int main(void) {
    char dir[1024], file[1024], path[1024], name[128];
    CHECK(dos_game_root());
    CHECK(!dos_local_path(path, sizeof path, "..\\outside"));
    CHECK(!dos_local_path(path, sizeof path, "folder/../outside"));
    CHECK(!dos_local_path(path, sizeof path, "C:\\absolute"));
    CHECK(!dos_local_path(path, sizeof path, "/absolute"));
    CHECK(!dos_local_path(path, 2, "file"));

    // Never overwrite a pre-existing fixture in a reused build directory.
    SDL_snprintf(name, sizeof name, "Test-%" SDL_PRIu64, SDL_GetPerformanceCounter());
    CHECK(dos_local_path(dir, sizeof dir, name));
    CHECK(!SDL_GetPathInfo(dir, NULL) && SDL_CreateDirectory(dir));
    SDL_strlcat(name, "/Save", sizeof name);
    CHECK(dos_local_path(file, sizeof file, name) && SDL_CreateDirectory(file));
    SDL_strlcat(name, "/Slot.Dat", sizeof name);
    SDL_IOStream *io = dos_open_file(name, "wb");
    CHECK(io && SDL_WriteIO(io, "old", 3) == 3 && SDL_CloseIO(io));
    SDL_strlwr(name);
    char *sep = strchr(name, '/');
    CHECK(sep);
    SDL_strlcpy(sep, "\\\\SAVE\\slot.dat", sizeof name - (size_t)(sep - name));
    io = dos_open_file(name, "rb+");
    char contents[3];
    CHECK(io && SDL_ReadIO(io, contents, 3) == 3 && !memcmp(contents, "old", 3));
    CHECK(SDL_SeekIO(io, 0, SDL_IO_SEEK_SET) == 0);
    CHECK(SDL_WriteIO(io, "new", 3) == 3 && SDL_CloseIO(io));
    CHECK(dos_local_path(path, sizeof path, name) && SDL_RemovePath(path));
    CHECK(SDL_RemovePath(file) && SDL_RemovePath(dir));
    puts("Verified DOS directory, separator and save-name resolution");
    return 0;
}

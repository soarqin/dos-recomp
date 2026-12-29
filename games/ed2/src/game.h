#define GAME_TITLE "英雄傳說 II"
#define GAME_ID "ED2"
#define GAME_ARCHIVE "CD/ED2.CUE"
#define IMAGE_COUNT 464
#define FIRST_IMAGE 8
#define DOS_DOUBLE_MODE13 1
#define SCREEN_WIDTH 640
#define SCREEN_HEIGHT 400
#define MOUSE_SCALE 1
#define BLOCKS_PER_MS 1600
#define DOS_TICKS_PER_MS 4
// ED2 installs its Sound Blaster handler below the active overlay.
#define DOS_DSP_IRQ (8 + (mem_read16(&cpu, images[2].base, 0x2fd) & 7))
#define DOS_READONLY_ASSETS 1
#define DOS_CDROM 1
#define DOS_CD_AUDIO 1

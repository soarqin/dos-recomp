#include "step.h"
#include <string.h>

struct Span {
    uint16_t offset;
    uint8_t row, x, size;
};

struct Sprite {
    uint32_t address, first;
    uint16_t count, rows;
};

struct Group {
    uint32_t tag, start, count;
};

#include "sprites.h"

// The indirect call at 450BBC passes EDI = destination and EBX = stride.
// Each generated span copies only the immediate pixel bytes from the asset.
uint32_t draw_sprite(uint32_t pc) {
    uint32_t tag = pc < 0x5063a8 ? 0 : MEM32(0x5063a8 + 183 * 4);
    if (!tag && pc >= 0x5063a8)
        return missing_pc(pc);
    for (unsigned i = 0; i < sizeof groups / sizeof *groups; ++i) {
        const struct Group *g = groups + i;
        if (tag != g->tag)
            continue;
        unsigned lo = g->start, hi = lo + g->count;
        while (lo < hi) {
            unsigned mid = (lo + hi) / 2;
            const struct Sprite *s = sprites + mid;
            if (s->address < pc)
                lo = mid + 1;
            else if (s->address > pc)
                hi = mid;
            else {
#ifdef DOS_COVERAGE
                hits[BLOCK_COUNT + mid] = 1;
                last_hit = BLOCK_COUNT + mid;
#endif
                for (unsigned j = 0; j < s->count; ++j) {
                    const struct Span *p = spans + s->first + j;
                    uint32_t dest = g_edi + p->row * g_ebx + p->x;
                    memcpy((void *)ADDR(dest), (const void *)ADDR(pc + p->offset), p->size);
                }
                g_flag_a = g_edi + (s->rows - 1) * g_ebx;
                g_flag_b = g_ebx;
                g_edi = g_flag_a + g_ebx;
                g_flag_cf = g_edi < g_flag_a;
                g_flag_k = FK_ADD;
                uint32_t ret = MEM32(g_esp);
                g_esp += 4;
                return ret;
            }
        }
        break;
    }
    return missing_pc(pc);
}

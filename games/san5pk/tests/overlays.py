"""Check every statically linked target against the resident DOS resolver."""

import struct

from analyze import load_mz, load_mz_overlays
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import UC_X86_REG_BX, UC_X86_REG_CS, UC_X86_REG_CX, UC_X86_REG_DX, UC_X86_REG_ES

from common.dos import checked_file

from ..generate import BASE, HASHES, OVERLAY, prepare


def check(game):
    raw = checked_file(game, "MAIN.EXE", HASHES)
    base = BASE[7]
    resident, _, _, manager, _ = load_mz(raw, base)
    _, linked, _ = prepare(7, raw)
    segments = []
    cs = OVERLAY
    for part, _ in load_mz_overlays(raw, base):
        segments.append((cs, len(part)))
        cs += (len(part) + 15) // 16
    assert len(segments) == 47

    dos = Uc(UC_ARCH_X86, UC_MODE_16)
    dos.mem_map(0, 0x100000)
    dos.mem_write(base * 16, resident)
    dos.reg_write(UC_X86_REG_CS, manager)
    # BX points at the word after CD 3F. The original routine returns
    # the overlay number in CX and the biased entry offset in DX.
    for i in range(1021):
        at = 0x12776 + i * 6
        dos.reg_write(UC_X86_REG_ES, base + 0x1277)
        dos.reg_write(UC_X86_REG_BX, 8 + i * 6)
        dos.emu_start(manager * 16 + 0x7CA, manager * 16 + 0x7E8, count=16)
        number = dos.reg_read(UC_X86_REG_CX)
        offset = dos.reg_read(UC_X86_REG_DX)
        assert 1 <= number <= len(segments)
        target, size = segments[number - 1]
        assert offset < size
        assert struct.unpack_from("<BHH", linked, at) == (0xEA, offset, target), i
    print("Matched 1021 MAIN jumps into 47 overlays against the DOS resolver")

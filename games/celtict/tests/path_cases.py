"""DOS comparison input for all eight programs."""

from common.tests.paths import AX, BP, CX, DI, DS, DX, ES, SI, SP, SS, put

COUNTS = {0: 632, 1: 364, 2: 1451, 3: 1091, 4: 4611, 5: 13114, 6: 56816, 7: 3516}


def images(port, game):
    for (m, base, *_), data, roots in port.programs(game):
        yield m, base, data, *port.analyze(m, base, data, roots)


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    if m == 2:
        # Last row or plane of a GRPDRV blit.
        if ip == 0x27DA:
            state[AX] = 1
        if ip in (0x3F0A, 0x4256, 0x440C):
            state[CX] = 0x102
    elif key == (0, 0x200, 0xE7A):
        # Sound service 70h uses the first entry of the resident table.
        state[DS] = cs
        state[AX] = 0
    elif key == (1, 0x390, 0x9D8):
        # BGMDRV switches from its private stack to the saved far caller.
        put(ram, cs, 0xFC, state[SP] + 2, state[SS])
        put(ram, state[SS], state[SP] + 2, 0x181, cs)
    elif key == (3, 0xB0F, 0x7ED):
        put(ram, state[SS], state[BP] - 4, 256, 0)
        put(ram, state[SS], state[BP] + 10, 8)
        state[DX] = 0
    elif m >= 4:
        op = block.ops[-1]
        if variant == "pattern" and op.mnemonic == "call far" and op.op1.seg == "es":
            # Pattern words in data and stack point to 0101:0101 and
            # 0202:0202. Give each object a far vtable and a RETF entry.
            ret = {4: 0x14, 5: 0x5A, 6: 0x208, 7: 0x14}[m]
            ram[0x1010:0x3010] = b"\x01" * 0x2000
            if any(str(i) == "mov es, di" for i in block.ops):
                state[DI] = 0x202
            if op.op1.base == "si":
                put(ram, state[DI], state[SI] + op.op1.disp, ret, 0xB00)
            segments = [0x101]
            if not any(i.mnemonic == "les" and i.op2.seg == "es" for i in block.ops):
                segments.append(0x202)
            for seg in segments:
                put(ram, seg, seg + op.op1.disp, ret, 0xB00)
        # STARTUP and CT share the same graphics, division and
        # coordinate routines at different resident/overlay addresses.
        if (m, cs, ip) in ((5, 0xFF8, 0x16A6), (5, 0xFF8, 0x18EE),
                           (6, 0x52BD, 0x16A4), (6, 0x52BD, 0x18EC)):
            state[DX] = state[ES]
            put(ram, state[ES], state[AX], 128)
        if key in ((5, 0x1922, 0x61C), (6, 0xA628, 0x610)):
            state[DI] = 0xA0C if m == 5 else 0xF60  # Last pair.
        if ((m == 5 and cs == 0x1ADD and ip in (0x6A1, 0x6AD, 0x6CD, 0x6D4, 0x6E1)) or
                (m == 6 and cs == 0xB0DD and ip in (0x699, 0x6A5, 0x6C5, 0x6CC, 0x6D9))):
            put(ram, state[SS], state[BP] + 6, 0, state[ES])
            put(ram, state[ES], 6, 8)
        if key in ((5, 0x2BAF, 0x43D3), (5, 0x2BAF, 0x4419),
                   (6, 0x1DCA, 0xA391), (6, 0x1DCA, 0xA3D7)):
            offset = 6 if ip in (0x43D3, 0xA391) else -8
            put(ram, state[SS], state[BP] + offset, 0, state[ES])
            put(ram, state[ES], 0, 16)
        if key in ((5, 0x2BAF, 0xC5C4), (6, 0x2DC6, 0xBFA0)):
            state[SI] = 1
        if m == 6 and cs == 0x1DCA and ip in (0x2896, 0x2A07):
            state[AX] = state[SI] = 0
        if m == 6 and cs == 0x5207 and ip in (0xE9, 0xF9):
            put(ram, state[SS], state[BP] + 8, state[ES])
            put(ram, state[ES], state[DI] + 0x22, 8)
        if m == 6 and cs == 0x6DE3 and ip in (0x233, 0x24E, 0x9EC, 0xABA, 0xAC8, 0xAD0):
            put(ram, state[SS], state[BP] + 8, state[ES])
            put(ram, state[ES], state[SI] + 0xBE, 8)

"""Translate the GIN3 launcher, opening, campaign and ending."""

import re

from analyze import load_com, load_mz
from blocks16 import bx_switch_targets, discover, near_table
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_INTR, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_AH, UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_ES,
    UC_X86_REG_IP, UC_X86_REG_SP, UC_X86_REG_SS,
)

from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "Gin3spNative"
VERIFY_TARGETS = ()
HASHES = {
    "GIN3.COM": "770ed52607bf02584c125043830f22b19cc4b9a21f4909ad2f5f02d8fc8fd918",
    "OPEN.EXE": "dde640cd7e10ff1b756e9fc4f38564a389ecc69a343041c874817afbf375ab69",
    "GIN3PS.EXE": "1efa4bd95e73415efba440af63c6a480665d60a67d8876b5f230f5c391aa2381",
    "ENDING.EXE": "afdafb06b5942a9bca833a3c1f1cb634be886bb6e4d8b5930ab42ac6fa592d8a",
}
ENTRY = ((0x200, 0x100), (0x7F5, 0x18), (0x600, 0x79), (0x8E0, 0x16))
# The original failure path executes invalid MOV CS,AX at 3741:01D3.
# The following RETF has no other caller.
DEAD_BLOCKS = {"2 3741:01D0", "2 3741:01D7"}
DGROUP = 0x516A0
# Interrupt handlers and the INT 33h mouse callback.
HANDLERS = {
    1: [(0x6D6, 0xF8), (0x7F5, 0xE3)],
    2: [(0x3964, 0x21D), (0x3C7F, 0x8A), (0x3741, 2), (0x3741, 0x6C),
        (0x3741, 0xF6), (0x262D, 0x1351), (0x262D, 0x13FB), (0x262D, 0x1418),
        (0x622, 0x8D), (0x622, 0x8E), (0x36C8, 0x63),
        (0x3D81, 4),  # sprintf character writer passed as PUSH CS / MOV BX,4
        (0x1D62, 0xB71),  # Same-segment comparison callback
        (0x3F40, 0x54),  # Shared INT86 and INT86X return address
    ],
    3: [(0x7E0, 0x11E), (0x8C2, 0x83), (0x8E0, 0xE1)],
}


def unpack(raw, base):
    """Run the original nested loaders up to the relocated Datalight startup."""
    data, ss, sp, cs, ip = load_mz(raw, base)
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(base * 16, bytes(data))
    uc.mem_write(base * 16 - 254, b"\x00\xa0")
    for reg, value in ((UC_X86_REG_CS, cs), (UC_X86_REG_SS, ss), (UC_X86_REG_SP, sp),
                       (UC_X86_REG_DS, base - 16), (UC_X86_REG_ES, base - 16)):
        uc.reg_write(reg, value)

    def interrupt(cpu, n, _):
        if n != 0x21 or cpu.reg_read(UC_X86_REG_AH) != 0x0D:
            raise ValueError(f"Unexpected loader interrupt {n:02x}")

    def entry(cpu, address, size, _):
        # Earlier layers also pass this address before the final relocation.
        if cpu.mem_read(address, 4) == b"\xfa\xb8\x6a\x57":
            cpu.emu_stop()

    at = 16 * base + ENTRY[2][1]
    uc.hook_add(UC_HOOK_INTR, interrupt)
    uc.hook_add(UC_HOOK_CODE, entry, begin=at, end=at)
    uc.emu_start(cs * 16 + ip, 0, count=20_000_000)
    regs = (UC_X86_REG_CS, UC_X86_REG_IP, UC_X86_REG_SS, UC_X86_REG_SP)
    if tuple(map(uc.reg_read, regs)) != (*ENTRY[2], 0x66A2, 0x80):
        raise ValueError("GIN3PS did not reach the expected startup")
    # The CRT zeros DS:94F0 through DS:F37F.
    return bytes(uc.mem_read(base * 16, DGROUP + 0x94F0)), 0x66A2, 0x80, *ENTRY[2]


def images(game):
    for module, name in enumerate(HASHES):
        base = 0x600 if module else 0x200
        loader = (load_com, load_mz, unpack, load_mz)[module]
        data, ss, sp, cs, ip = loader(checked_file(game, name, HASHES), base)
        if (cs, ip) != ENTRY[module]:
            raise ValueError(f"Unexpected entry for {name}")
        yield module, base, data, ss, sp


def campaign_targets(data, cs, inst):
    # Datalight C stores both dense switches and SCASW search tables in DS.
    at = inst.offset - 0x6000
    before = data[at - 18:at]
    if inst.raw.startswith(b"\xff\xa7"):
        guard = re.search(rb"\x83\xfb(.)(?:\x77.|\x76\x03\xe9..)\xd1\xe3\Z", before, re.S)
        if guard:
            return near_table(data, cs, DGROUP + word(inst.raw, 2), guard[1][0] + 1)
    if inst.raw.startswith(b"\xff\x65"):
        search = re.search(rb"\xbf(..)\xb9(..)\x1e\x07\xfc\xf2\xaf", before, re.S)
        if search:
            table = DGROUP + word(search[1], 0) + 2 + inst.raw[2]
            return near_table(data, cs, table, word(search[2], 0))
    raise ValueError(f"GIN3PS switch at {cs:04x}:{inst.address:04x}")


def analyze(module, base, data):
    cs, ip = ENTRY[module]
    roots = [(cs, ip), *HANDLERS.get(module, ())]
    if module:
        # Both MDS decoders push the continuation before branching on the
        # event byte. Their handlers use RET to advance to the next record.
        driver = (0, 0x73C, 0x3E6D, 0x7E0)[module]
        for match in re.finditer(rb"\x68(..)\x8a\x05\x3c\x80", data, re.S):
            roots.append((driver, word(match[1], 0)))
    stop = set()
    if module in (1, 3):
        # Microsoft C startup, termination table and both heap callbacks.
        at = (cs - base) * 16 + ip
        ds = (word(data, at + 14) - base) * 16
        init = ds + word(data, at + 0x93)
        heap = data.index(bytes.fromhex("1e5657ffd7")) + 3
        roots.extend((cs, word(data, k)) for k in (init + 4, init + 30, heap - 13, heap + 45))
        stop.add((cs, ip + 0xF9))
    elif module == 2:
        # Relocated callback arguments are MOV AX,seg / MOV BX,off or
        # MOV CX,seg / MOV SI,off. The first data segment is 3FD9.
        for match in re.finditer(rb"(?=\xb8..\xbb..|\xb9..\xbe..)", data[:0x39D90], re.S):
            seg, off = (word(data, match.start() + k) for k in (1, 4))
            if base <= seg < 0x3FD9:
                roots.append((seg, off))

    def indirect(segment, inst, add):
        if inst.mnemonic != "jmp":
            return
        if module == 2:
            targets = campaign_targets(data, segment, inst)
        else:
            targets = bx_switch_targets(data, base, segment, inst, default_count=8)
        for target in targets:
            add(*target)

    return discover(module, base, data, roots, indirect=indirect, noreturn_calls=stop)


def generate(game, out):
    generate_images(out, images(game), analyze)
    with (out / "images.c").open("a", encoding="ascii", newline="\n") as f:
        f.write("const uint16_t gin3sp_entry[][2]={\n")
        for cs, ip in ENTRY:
            f.write(f"{{{cs},{ip}}},\n")
        f.write("};\n")

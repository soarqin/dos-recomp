"""Static translation of the XM programs selected by KOEI.BAT."""

import struct

from analyze import (
    Analyzer, link_mz_overlays, load_dos, mz_pushed_far_pointers, relocated_far_immediates, relocated_far_pointers,
    relocated_far_tables,
)
from blocks16 import bx_switch_targets, discover, near_table, stack_interrupt
from step16 import static_bx_jump

from common.assets import copy_assets
from common.dos import checked_file, dos_file
from common.translate import generate_images

TARGET = "CelticTales"
VERIFY_TARGETS = ()
HASHES = {
    "SBDRV.COM": "ae33306ed7373b1771fe6dd1d1d87079aadbff76429417172fbf25dbce225821",
    "BGMDRV.COM": "3ce14c372ed0a63943d7b6c0c28ffa8aa0a872bce716fc432eb7e466d86f6f37",
    "GRPDRV.EXE": "bf9d3c82dcf347aaa1bac6dbb62143002f55b74a04fed46cc01a0fb6ed59064c",
    "CHECKSYS.EXE": "b9cecdcc091a9c1bdcfa55cc567ce9cd4e0b466f0d725206a2e830bc132e9c8c",
    "OPENING.EXE": "f1ad99db737d475b4a3ff10b66baa44c67defd96982ceffbd1789162c5b29561",
    "STARTUP.EXE": "ac70e8d571b08e4beeaaa43d64d39aa69dd908f7e446f9c82ccd291a732603c0",
    "CT.EXE": "21b75be30a6ff65d53ed764675bc9e81ff99894ce5598d360254dd55b8cd7032",
    "ENDING.EXE": "c4870868a951f2fe41bb3be4e49fca599392132e9f8a13eaf0604fcb1f082659",
}
BASE = (0x200, 0x390, 0x480, 0xB00, 0xB00, 0xB00, 0xB00, 0xB00)
OVERLAY = 0x5000
# CRT segment:offset, DGROUP file-image offset, constructor range and
# first segment containing both code and literal data.
CHILD = {
    3: (0xB0F, 0x14, 0x76E0, 0x7B9C, 0x7BAC, 0xEDC),
    4: (0x11CA, 0x1E, 0x14570, 0x1585A, 0x15882, 0x1559),
    5: (0x29E0, 0x1C, 0x34FD0, 0x37900, 0x37980, 0x2BAF),
    6: (0x191E, 0x12, 0x37630, 0x3A70E, 0x3A862, 0x1CAF),
    7: (0xF84, 0x1A, 0x11FD0, 0x132F2, 0x1331A, 0x1313),
}
# INT 3Fh stubs, bias and overlay number tables used at manager IP 07CA.
LINK = {
    4: (0x8976, 15, 0x1444, 0x150E),
    6: (0xFED6, 1037, 0x3364, 0x34BC),
    7: (0x6516, 13, 0x1484, 0x154E),
}


def prepare(m, raw):
    base = BASE[m]
    if m < 3:
        ip = 0x100 if m < 2 else 0
        data, ss, sp = load_dos(raw, base, entry=(base, ip), com=m < 2)
        # INT 66h service entries and IRQ0, then GRPDRV blitters.
        extra = (
            (0x108, 0x10A, 0x10C, 0x10E, 0xD8D, 0x11D8, 0x1300),
            (0x108, 0x10A, 0x10C, 0x10E, 0x982, 0xA54),
            (0x18, 0x2163, 0x2186, 0x3F7F, 0x3FE7, 0x3E9B, 0x3BCF, 0x3C0D,
             0x4528, 0x46AF, 0x4266, 0x424C, 0x49EC, 0x26B0, 0x4061, 0x4072),
        )
        tables = (
            ((0x169, 18), (0xA5A, 5), (0xE62, 8)),
            ((0x1DE, 13), (0x906, 21)),
            ((0x3D, 38), (0x4047, 12)),
        )
        roots = [(base, off) for off in (ip, *extra[m])]
        for pos, count in tables[m]:
            roots.extend(near_table(data, base, pos, count))
        return (m, base, data, ss, sp), data, roots

    crt, ip, ds, start, end, limit = CHILD[m]
    entry = (crt, ip) if m == 5 else (limit, 0xBE5)
    data, ss, sp = load_dos(raw, base, entry=entry)
    sites = tuple(Analyzer(raw).relocation_sites())
    roots = [(crt, ip), (crt, ip + 0xD5)]
    if m == 3:
        roots.append((crt, 0x8FE))  # CHECKSYS stream cleanup.
    # malloc selects one of two heap walkers through DI.
    walk = 0xFC4 if m == 3 else ip + 0x79A
    roots.extend(((crt, walk), (crt, walk + 0x7C)))
    # INT 33h and INT 1Ch handlers, then pointers passed to the timer
    # installer, signal and atexit. These lack ordinary direct callers.
    timer_cs, timer_ip, signal, atexit = {
        3: (0xCE0, 0x2FB, 0x11D0, 0x1640),
        4: (0x135C, 0x30B, 0x9C4, 0x1258),
        5: (0x2B72, 0x32B, 0x9C2, 0x1256),
        6: (0x1AB0, 0x32B, 0x9B8, 0x1252),
        7: (0x1116, 0x30B, 0x9C0, 0x1254),
    }[m]
    roots.extend(((timer_cs, 0xF9), (timer_cs, timer_ip)))
    callees = {(timer_cs, timer_ip + 0x48), (crt, signal), (crt, atexit)}
    roots.extend(mz_pushed_far_pointers(raw, data, callees))
    for _, targets in relocated_far_tables(data, sites, 0, ds, min_count=6):
        roots.extend(targets)
    roots.extend(t for _, t in relocated_far_pointers(data, sites, start, end))

    # Short vtables and callback arguments can point inside segments
    # shared with strings. Check for the child's own C stack probe.
    probe = struct.pack("<BHH", 0x9A, ip + 0x2B6, crt)

    def procedure(target):
        cs, off = target
        at = (cs - base) * 16 + off
        if not base <= cs or at + 11 > len(data):
            return False
        if data[at:at + 3] == b"\x55\x8b\xec":
            at += 3
        if data[at:at + 2] == b"\x33\xc0":
            at += 2
        elif data[at] == 0xB8:
            at += 3
        else:
            return False
        return data[at:at + 5] == probe

    roots.extend(t for _, t in relocated_far_pointers(data, sites, 0, ds) if procedure(t))

    def callbacks(part, relocs):
        roots.extend(t for _, _, t in relocated_far_immediates(part, relocs)
                     if t[0] < limit or procedure(t))

    callbacks(data, sites)
    resident = bytearray(data)
    if m != 5:
        # Enter the CRT directly and omit the overlay manager's cleanup.
        cleanup = {3: 0x4EC, 4: 0x1436, 6: 0x3356, 7: 0x146E}
        struct.pack_into("<I", resident, ds + cleanup[m], 0)
    if m in LINK:
        first, count, bias, numbers = LINK[m]
        data, stubs = link_mz_overlays(
            raw, base, data, OVERLAY, first, count, bias_table=ds + bias,
            number_table=ds + numbers, on_overlay=callbacks, header_numbers=True,
        )
        roots.extend(stubs)
    return (m, base, resident, ss, sp), data, roots


def analyze(m, base, data, roots):
    # One switch divides by 20 after a range check. Four others
    # reject unaligned values before shifting to an even byte offset.
    counts = {
        (4, 0xB00, 0x124A): 8,
        (5, 0xFF8, 0xB45): 14,
        (5, 0x14EE, 0x3AC): 8,
        (6, 0xE2A, 0x3AA): 8,
        (6, 0x52BD, 0xB43): 14,
    }

    def indirect(cs, inst, add):
        count = counts.get((m, cs, inst.address))
        targets = bx_switch_targets(data, base, cs, inst, default_count=count)
        for target in targets:
            add(*target)
        if targets and cs >= OVERLAY:
            static_bx_jump(inst, targets, invalid="missing")

    crt, ip = CHILD[m][:2] if m in CHILD else (None, 0)

    def replace(cs, inst):
        if m >= 4 and cs == crt and inst.address in (ip + 0xB75, ip + 0xC07):
            stack_interrupt(inst, 6)

    exits = {(crt, ip + 0x10C)} if crt else ()
    return discover(m, base, data, roots, indirect=indirect, replace=replace, noreturn_calls=exits)


def programs(game):
    xm = dos_file(game, "XM")
    return [prepare(m, checked_file(xm, name, HASHES)) for m, name in enumerate(HASHES)]


def generate(game, out):
    prepared = programs(game)

    def translate(m, base, data):
        return analyze(m, base, *prepared[m][1:])

    generate_images(out, (p[0] for p in prepared), translate)


def package_assets(game, out):
    copy_assets(game, out, "", folders="XM", exclude="*.EXE *.COM")
    keep = out / "XM/KEEP.DAT"
    data = bytearray(keep.read_bytes())
    if len(data) != 176 or data[:4] != b"KEEP":
        raise ValueError("Unexpected KEEP.DAT")
    data[6:24] = bytes(18)
    keep.write_bytes(data)

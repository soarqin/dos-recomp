"""Translate the ED1 CD launcher, resident drivers and children."""

import hashlib

from analyze import load_dos
from blocks16 import discover, near_table

from common.assets import copy_assets
from common.dos import checked_file, dos_file, word
from common.translate import generate_images

TARGET = "Ed1Native"
VERIFY_TARGETS = ()
HASHES = {
    "TITLE.EXE": "c8b5d9f0578c4adcdde00bd73cf644aaac879972cefa80bcd2c228eca9a2f087",
    "NONE.COM": "2a330ac2677044a2fe1f8e752267565ef0ad406b260cf2ac82dd80b0c9648d8e",
    "CDDRV.COM": "2badbd5b06d7c1498803c4c447468ea66405cc705bf5d0b9a30521ebb4822195",
    "STARTUP.COM": "de6e3ee68f13073e00a191f939d2690e8e18420acf7e47f157c5128d2e3ac76e",
    "START.EXE": "a3ffe8ecd441cc25cea57b850c4b8f532002e5dc466f3235dfef0beca551c473",
    "PROG.EXE": "13254aa161743bfd17357bab96c80263a0402d1821c3eed09d8ff23e9bdf0ca7",
    "ENDING.EXE": "21d71d9edc17533afdd5c06ba161236f8b823bbe5708d6516ae0b2652cde72db",
    "END.EXE": "2b3fcb3f919a614f73e6778bace4809df723ee388b99f88d085671a8f74801c2",
    "TRACK01.ISO": "f15ef3d276bd2ec8d8c1dfafe21f326cc70bc5d6f046599e279797a2bb087e49",
}

PROGRAMS = (
    ("TITLE.EXE", 0x200), ("NONE.COM", 0x200), ("CDDRV.COM", 0x240), ("STARTUP.COM", 0x400),
    ("START.EXE", 0x800), ("PROG.EXE", 0x800), ("ENDING.EXE", 0x800), ("END.EXE", 0x800),
)
# Entries, INT 60h/61h/62h, IRQ0, keyboard and DSP vectors. TITLE uses
# the same Borland startup and formatter callbacks as ED3. PROG:7A20
# pushes 7A65h as the return address of its battle effect dispatcher.
ROOTS = {
    0: [0, 0x265A, 0x261D, 0x657, 0x2FF, 0x2041],
    1: [0x100, 0x117, 0x15A, 0x17A],
    2: [0x100, 0x10B],
    3: [0x100],
    4: [0, 0x1359, 0x1700, 0xBCD],
    5: [0, 0x3589, 0x365C, 0xEB8, 0x7A65],
    6: [0, 0x1356, 0x16FD, 0xBCD],
    7: [0, 0x100F, 0x10AA, 0x6AD],
}
TABLES = {
    0: [(0xBD4, 24)],
    4: [(0x2BD2, 32)],
    5: [(0x5BAD, 33), (0x6E06, 5), (0x7AAC, 30), (0x8775, 7),
        (0x87F0, 10), (0x89B0, 5), (0x9547, 8)],
    6: [(0x2BCF, 32)],
    7: [(0x1C9C, 53)],
}


def images(game):
    for module, (name, base) in enumerate(PROGRAMS):
        raw = checked_file(game, name, HASHES)
        com = 1 <= module <= 3
        yield module, base, *load_dos(raw, base, entry=(base, 0x100 if com else 0), com=com)


def analyze(module, base, data, targets):
    roots = [(base, ip) for ip in ROOTS[module]]
    for table in TABLES.get(module, ()):
        roots.extend(near_table(data, base, *table))
    exits = [(base, ip) for ip in (0x154, 0x28E, 0x34E)] if module == 0 else ()
    if module == 5:
        entries = targets.union(ip for _, ip in roots)
        code, heads, external = window(module, base, data, entries, 0, 0xDC00)
        if external != {0xDD0C, 0xDD0F, 0xDD12, 0xDD15, 0xE000, 0xE003, 0xE008}:
            raise ValueError(f"Unexpected ED1 overlay transfers: {sorted(external)}")
        return code, heads
    return discover(module, base, data, roots, noreturn_calls=exits)


# PROG reads 1 KiB records. The event window starts at E000h, battle
# callbacks at DD00h. The lower part of DATA.002 holds player saves.
SCRIPT_HASH = "56a956717453e4e4bf7a56b44e0169b3c289029e4fd3dac7b5c982a68c8c3026"
# Dialogue command 15h consumes a near callback from the text stream
# (PROG:5C9E). Keep verified pointers separate from the actor tables.
DIALOGUE = {
    301: [0xE3DE, 0xE3EB], 316: [0xE5AC], 330: [0xE34B],
    336: [0xEA01, 0xEA0B, 0xEA27], 346: [0xEC92, 0xEC9A], 356: [0xE056, 0xE311],
    394: [0xEEE7, 0xF043, 0xF074], 404: [0xE74E], 411: [0xED82], 420: [0xEC69],
    424: [0xE6A5, 0xE6B2], 445: [0xEA99], 449: [0xEBEA],
    463: [0xE398], 465: [0xE2E6], 498: [0xE601], 504: [0xEB20, 0xEE23],
    508: [0xEAEF, 0xEB01, 0xEB0B, 0xEB13, 0xEC80], 516: [0xE303, 0xE315, 0xE3FF],
    518: [0xE4C2], 540: [0xEB60], 557: [0xE541],
    569: [0xEB48, 0xEB58, 0xEB6F, 0xEB7F], 573: [0xE9D3, 0xE9E3, 0xE9FA, 0xEA0A],
    582: [0xE604, 0xE609], 599: [0xE57D, 0xE592], 601: [0xE751], 622: [0xE749],
    643: [0xE731], 648: [0xE8C0], 662: [0xEA24], 666: [0xE51D],
    683: [0xEC99, 0xECA9, 0xECCB, 0xECE6], 687: [0xE9F2], 691: [0xE413],
    700: [0xE5BC], 709: [0xEACE], 713: [0xEA40], 721: [0xE82F], 725: [0xE47F, 0xE881],
    728: [0xE8FB], 731: [0xE852], 734: [0xEB1C], 738: [0xED83], 742: [0xE42A],
    744: [0xE878, 0xE898], 752: [0xE386, 0xEC09], 756: [0xE982, 0xE9A0],
    762: [0xE6F5], 786: [0xE3D0, 0xE474, 0xE68E], 807: [0xE6EC],
}

EVENT_TABLES = {
    256: (0x312, 47, 12),
    264: (0x29, 63, 4),
    276: (0x1CA, 1),
    277: (0xB7, 9, 10),
    279: (0x36, 4, 6),
    312: (0x117, 7),
    466: (0xA4, 6),
}


def interactions(raw):
    # PROG:41DF and 42A8 put a callback on the stack and return into it.
    # Each call site loads SI (location list) or DX (NPC list) directly.
    for at in range(3, len(raw) - 2):
        if raw[at] != 0xE8:
            continue
        target = (0xE000 + at + 3 + word(raw, at + 1)) & 0xFFFF
        table = word(raw, at - 2) - 0xE000
        if target == 0x4293 and raw[at - 3] == 0xBA:
            for index in range(1, raw[table]):
                yield word(raw, table + index * 2)
        if target in (0x4169, 0x416F) and raw[at - 3] == 0xBE:
            while raw[table] != 0xFF:
                table += 7 if raw[table] & 0x40 else 5
                yield word(raw, table - 2)


def overlays(game):
    data = dos_file(game, "DATA.002").read_bytes()
    if hashlib.sha256(data[256 * 1024:]).hexdigest() != SCRIPT_HASH:
        raise ValueError("Unsupported ED1 event or battle records in DATA.002")
    # Jump vectors at +0 and +3. The gap before the first short jump's
    # target holds per-actor callbacks indexed by PROG:6DFE.
    for record in range(256, 809):
        start = record * 1024
        if data[start] not in (0xE9, 0xEB) or data[start + 3] not in (0xE9, 0xEB):
            continue
        raw = data[start:start + 1024 * (1 + data[start + 6])]
        roots = [0xE000, 0xE003]
        if record in (256, 264, 276, 277, 279):
            roots.append(0xE008)
        elif raw[0] == 0xEB:
            roots.extend(ip for _, ip in near_table(raw, 0, 8, (raw[1] - 6) // 2))
        if record in EVENT_TABLES:
            roots.extend(ip for _, ip in near_table(raw, 0, *EVENT_TABLES[record]))
        roots.extend(interactions(raw))
        roots.extend(DIALOGUE.get(record, ()))
        if record == 256:
            # F4BF consumes five inline words and jumps to the trailing POP.
            roots.append(0xF078)
        yield record, 0xE000, raw, roots

    # Two event scripts replace themselves with a four-record sequence
    # through PROG:319B, then read the caller back into the same window.
    for record in (512, 618):
        yield record, 0xE000, data[record * 1024:(record + 4) * 1024], [0xE000]

    # PROG:30E5 loads one record at DC00h for each enemy group.
    for record in range(896, 1006):
        raw = data[record * 1024:(record + 1) * 1024]
        roots = [0xDD0C, 0xDD0F, 0xDD12, 0xDD15]
        count = 12 if record == 938 else 16
        roots.extend(ip for _, ip in near_table(raw, 0, 0x120, count))
        yield record, 0xDC00, raw, roots


def window(module, base, data, roots, lo, hi):
    # Stop discovery at cross-window transfers. Only emit instructions
    # from this window and pass external destinations to the resident scan.
    pad = b"\xc3" * 65536
    scan = pad[:lo] + data[lo:hi] + pad[hi:]
    # These event helpers pop their inline parameter pointer. The word
    # following CALL belongs to the record, not to a fall-through block.
    inline = {
        256: [0xF4BF], 290: [0xE060], 295: [0xE060], 297: [0xE060], 299: [0xE060],
        330: [0xE078], 401: [0xE094, 0xE0F1], 445: [0xE311],
        449: [0xE306], 453: [0xE35E], 457: [0xE2C4],
    }
    code, heads = discover(module, base, scan, [(base, ip) for ip in roots],
                           noreturn_targets=[(base, ip) for ip in inline.get(module, ())])
    external = {ip for _, ip in heads if not lo <= ip < hi}
    for ip in external:
        heads.remove((base, ip))
        del code[base, ip]
    return code, heads, external


def analysis(game):
    targets = set()
    base = PROGRAMS[5][1]
    for module, lo, raw, roots in overlays(game):
        data = bytes(lo) + raw
        code, heads, external = window(module, base, data, roots, lo, len(data))
        if any(ip >= 0xDC00 for ip in external):
            raise ValueError(f"Out-of-window ED1 transfer in record {module}")
        targets.update(external)
        yield module, base, data, 0, 0, code, heads
    for module, base, data, ss, sp in images(game):
        code, heads = analyze(module, base, data, targets)
        yield module, base, data, ss, sp, code, heads


def generate(game, out):
    cd = dos_file(game, "CD")
    checked_file(cd, "TRACK01.ISO", HASHES)
    for name in ("ED1.CUE", *(f"TRACK{i:02}.OGG" for i in range(2, 21))):
        if not dos_file(cd, name).is_file():
            raise FileNotFoundError(cd / name)
    modules = []
    decoded = {}

    def programs():
        for module, base, data, ss, sp, code, heads in analysis(game):
            modules.append(str(module))
            decoded[module] = code, heads
            # PROG supplies the actual overlay bytes through DOS file reads.
            yield module, base, data if module < 8 else b"\0", ss, sp

    generate_images(out, programs(), lambda m, *_: decoded.pop(m))
    (out / "modules.txt").write_text(" ".join(modules), encoding="ascii")


def package_assets(game, out):
    # STARTUP opens each child to check existence before issuing EXEC.
    copy_assets(game, out, "CHFONT.BIN JAN8.16 DATA.001 DATA.002 DATA.003 FUNCTION.DAT "
                "START.EXE PROG.EXE ENDING.EXE END.EXE ED1.INI GAME.INI TANDON.TTN TTN.SCR",
                folders="CD EFFECT")

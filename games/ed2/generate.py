"""Translate the ED2 DOS programs."""

import hashlib

from analyze import load_dos
from blocks16 import discover, near_tables, writable_far

from common.assets import copy_assets
from common.dos import checked_file, dos_file, word
from common.translate import generate_images

TARGET = "Ed2Native"
VERIFY_TARGETS = ()
HASHES = {
    "TITLE.EXE": "c8b5d9f0578c4adcdde00bd73cf644aaac879972cefa80bcd2c228eca9a2f087",
    "NONE.COM": "28ef05c0ff6383a3627b5c526532ba834fe86468860695bcd2e873d1f8bd580d",
    "CDDRV.COM": "2badbd5b06d7c1498803c4c447468ea66405cc705bf5d0b9a30521ebb4822195",
    "ED2.EXE": "ee3e933f21cc193c4e4488c2e7c948fcec67f9d3fe481c87e480eaebdc7771c0",
    "UTY.JUN": "5ab73ca5f3fe78adf5ad243443f83d607beada2b8437bf052830b3b808f6d2c5",
    "OPENING.JUN": "d72310f5ccf1fa1976543248cac639f4c5de39753ac40468613171ae7aea28db",
    "PROG.JUN": "906eedbf7cbcde2671a1a7bae267c1b7a34f306107b010c49a3086697434af0c",
    "ENDING.JUN": "677dc6d23e092c6efa9e15e818c1867d10be62df5ab02f6b8734e88c5f211534",
    "OMAKE1.JUN": "ddf3e3f0370590f76dcb55628aaaec03026b3c8aed57d3599e36a99f91afe997",
    "TRACK01.ISO": "f15ef3d276bd2ec8d8c1dfafe21f326cc70bc5d6f046599e279797a2bb087e49",
}

BASE = 0x400
SHELL = BASE + 0xF73
OVERLAYS = ("UTY.JUN", "OPENING.JUN", "PROG.JUN", "ENDING.JUN", "OMAKE1.JUN")
ROOTS = {
    0: [0x100, 0x116, 0x159, 0x177],
    1: [0x100, 0x10B],
    2: [0x1060, 0, 0x3D, 0x4A3],
    3: [0, 0x7DE, 0x832, 0x1307, 0x8E2],
    4: [0, 0x31DA, 0x323A, 0x323C, 0x36E2, 0x3A65, 0x25CE, 0x3373, 0x331F],
    5: [
        0, 0x18E, 0x750, 0x29CE, 0x3A70,  # Entry, empty handler and interrupt vectors
        0xF9A, 0xFAD, 0x8216, 0x8220, 0x815A, 0x7C48, 0x6BE6, 0x6C76, 0x6C96,
        *range(0x5F5F, 0x5F88, 2),  # BX selects the length of a MOVSB sequence
    ],
    6: [
        0, 0x54CD, 0x53E6, 0x5570, 0x54E7, 0x5453, 0x54E6, 0x5D98, 0x5DC2,
        0x5DEC, 0x5C18, 0x1203, 0x51F8, 0x52DC, 0x6752, 0x6799,
    ],
    7: [0, 0x832, 0x69D, 0x198, 0x24C, 0x2D1, 0x392, 0x436, 0x476, 0x5B1, 0x61F, 0x639],
    8: [0, 0x265A, 0x261D, 0x657, 0x2FF, 0x2041],
}
TABLES = {
    2: [(0xF36, 25)],
    3: [(0x189A, 4)],
    5: [
        (0x8AA0, 6), (0xA6F0, 32), (0xE2E, 5), (0x8A58, 10),
        (0xA3A6, 7), (0x9916, 5), (0xA234, 8), (0x9D46, 40),
    ],
    8: [(0xBD4, 24)],
}


def programs(game):
    for m, (name, base) in enumerate((("NONE.COM", 0x200), ("CDDRV.COM", 0x240), ("ED2.EXE", BASE))):
        raw = checked_file(game, name, HASHES)
        yield m, base, *load_dos(raw, base, entry=(base, ROOTS[m][0]), com=m < 2)
    for m, name in enumerate(OVERLAYS, 3):
        yield m, SHELL + (0x7000 if m == 7 else 0), checked_file(game, name, HASHES), 0, 0
    yield 8, BASE, *load_dos(checked_file(game, "TITLE.EXE", HASHES), BASE, entry=(BASE, 0))


def analyze(module, base, data, extra=()):
    def replace(cs, inst):
        # The relocated far jump enters UTY, which DOS reads separately.
        if module == 2 and inst.address == 0x10E0:
            writable_far(inst)
        if module == 5 and inst.mnemonic == "div" and inst.length == 2:
            # PROG installs its own INT 0 at 29CEh. It sets AX to FFFFh
            # and advances the saved IP by two on a 286 or later CPU.
            divisor = str(inst.op1)
            if divisor not in ("bl", "cl", "dl", "bx", "cx"):
                raise ValueError(f"Unknown ED2 divisor at {inst.address:04x}")
            byte = divisor.endswith("l")
            high, quotient, remainder = ("ah", "al", "ah") if byte else ("dx", "ax", "dx")
            dividend = "cpu->ax" if byte else "((uint32_t)cpu->dx << 16) | cpu->ax"
            return 2, (
                f"uint32_t d = cpu->{divisor}, n = {dividend};\n"
                f"if (cpu->{high} >= d) cpu_interrupt16(cpu, 0, {inst.address});\n"
                f"else {{ cpu->{quotient} = n / d; cpu->{remainder} = n % d; "
                f"cpu->ip = {inst.address + 2}; }}"
            )

    roots = [(base, ip) for ip in ROOTS.get(module, (0,))]
    roots.extend(near_tables(data, base, ((base, base, *t) for t in TABLES.get(module, ()))))
    roots.extend(extra)
    exits = [(base, ip) for ip in (0x154, 0x28E, 0x34E)] if module == 8 else ()
    return discover(module, base, data, roots, noreturn_calls=exits, replace=replace)


def package_assets(game, out):
    copy_assets(game, out, "ED2.EXE *.JUN GAME.INI ED2-98.CFG ASCII16.FON CHFONT.BIN "
                "JAN8.16 TTN.SCR TANDON.TTN", folders="CD CHR EFFECT GRP MAP MON SCENA")
    (out / "SAVE").mkdir(exist_ok=True)


def generate(game, out):
    disc = dos_file(game, "CD")
    checked_file(disc, "TRACK01.ISO", HASHES)
    for name in ("ED2.CUE", *(f"TRACK{i:02}.OGG" for i in range(2, 34))):
        if not dos_file(disc, name).is_file():
            raise FileNotFoundError(disc / name)
    translate(game, out)


# INT 65h loads these two independent windows into the PROG code segment.
SCENE = 0xDCA4
MONSTER = 0xF4B0
GROUPS = (
    ("SCENA", SCENE, "3da6c19da0edba6720c33dc39ab1159506ff1cc7097dabd914d59ce90e35d5f1"),
    ("MON", MONSTER, "69272deb0fb0ade9c04525256077c454cb58ece6f0c5f31f4cc68797d122a295"),
)

# Additional action pointers in F scenes, indexed by position or event number.
ACTIONS = {
    "F_000": (0xE3C6, 32, 12), "F_200": (0xE2C8, 33, 12),
    "F_400": (0xDDFC, 28, 12), "F_500": (0xDDFC, 28, 12),
    "F_001": (0xDDE8, 8, 6), "F_201": (0xDD82, 8, 6),
    "F_401": (0xDD82, 8, 6), "F_501": (0xDE52, 9, 6),
    "F_002": (0xDF26, 30, 4), "F_202": (0xDDDA, 45, 4),
    "F_402": (0xDD78, 49, 4), "F_502": (0xDD38, 49, 4),
}


def members(game):
    for folder, start, digest in GROUPS:
        files = {p.name.upper(): p.read_bytes() for p in dos_file(game, folder).iterdir()
                 if p.suffix.upper() == ".JUN"}
        check = hashlib.sha256()
        for name, data in sorted(files.items()):
            check.update(name.encode("ascii"))
            check.update(data)
        if check.hexdigest() != digest:
            raise ValueError(f"Unsupported ED2 {folder} program set")
        for name, data in sorted(files.items()):
            yield name, start, data


def callbacks(name, start, data):
    if start == MONSTER:
        # The first word at F5B8 is a message. Seven event handlers and
        # four sets of four actor actions follow. 018Eh is PROG's empty RET.
        offsets = [*range(0x10A, 0x118, 2), *range(0x120, 0x140, 2)]
    else:
        # Most headers end at the first routine. F files have three slots
        # even when the third routine precedes the first.
        end = 6 if name.startswith("F_") else word(data, 0) - start
        offsets = list(range(0, end, 2))
        if name.startswith("F_"):
            at, count, stride = ACTIONS[name[:-4]]
            offsets.extend(at - start + i * stride for i in range(count))
    return {word(data, off) for off in offsets} - {0}


def event_targets(image, code):
    # The coordinate and actor matchers discard their own return address
    # and push a near handler from the matching row. MOV SI selects the table.
    for cs, ip in code:
        # Chapter transitions install a text callback in PROG's formatter.
        if ip >= SCENE and image[ip:ip + 4] == b"\xc7\x06\x8e\xa6":
            yield cs, word(image, ip + 4)
        # Battle scripts can replace two of the spell handlers at runtime.
        if ip >= MONSTER and image[ip:ip + 2] == b"\xc7\x06":
            if word(image, ip + 2) in (0xA6F2, 0xA70E):
                yield cs, word(image, ip + 4)
        if ip < SCENE or image[ip] not in (0xBA, 0xBE) or image[ip + 3] not in (0xE8, 0xE9):
            continue
        target = (ip + 6 + word(image, ip + 4)) & 0xFFFF
        if image[ip] == 0xBA:
            # DX holds the actor count followed by one handler per NPC.
            if target == 0xBF8:
                at = word(image, ip + 1)
                for i in range(1, word(image, at)):
                    yield cs, word(image, at + 2 * i)
            continue
        if target not in (0xC69, 0xC6F, 0xD00):
            continue
        at = word(image, ip + 1)
        while image[at] != 0xFF:
            if target == 0xD00:
                at += 6
            else:
                at += 7 if image[at] & 0x40 else 5
            yield cs, word(image, at - 2)


def dialogue_targets(image, code):
    # PROG:48E8 reads the near callback for 15h. The extended FF F6
    # command at 4986h calls the same routine and tests its carry flag.
    # Scene handlers precede their strings. Ignore instruction bytes.
    used = {ip + n for (_, ip), op in code.items() for n in range(op.length)}
    for command in (b"\x15", b"\xff\xf6"):
        at = image.find(command, SCENE)
        while 0 <= at <= len(image) - len(command) - 2:
            dest = word(image, at + len(command))
            if at not in used and SCENE <= dest < at:
                yield SHELL, dest
            at = image.find(command, at + len(command))


def translations(game):
    # Stop discovery on calls back into PROG. Only the original member
    # instructions are emitted. Rediscover each shared target in PROG below.
    shared = set()
    for module, (name, start, data) in enumerate(members(game), 9):
        image = b"\xc3" * start + data
        roots = {(SHELL, ip) for ip in callbacks(name, start, data)}
        while True:
            code, heads = discover(name, SHELL, image, roots)
            targets = set(event_targets(image, code)) - heads
            if start == SCENE and not targets:
                targets.update(set(dialogue_targets(image, code)) - heads)
            if not targets:
                break
            roots.update(targets)
        shared.update(k for k in heads if k[1] < start)
        code = {k: op for k, op in code.items() if k[1] >= start}
        heads = {k for k in heads if k[1] >= start}
        yield module, SHELL, image, 0, 0, code, heads, name
    for module, base, data, ss, sp in programs(game):
        extra = shared if module == 5 else ()
        code, heads = analyze(module, base, data, extra)
        yield module, base, data, ss, sp, code, heads, None


def translate(game, out):
    # The host loads only the EXE and COM files directly. Keep one byte
    # for each dispatch-only image, with the actual bytes read by INT 65h.
    table = []
    analysis = {}

    def images():
        for m, base, data, ss, sp, code, heads, name in translations(game):
            analysis[m] = code, heads
            if name:
                table.append(f'    "{name}",')
            yield m, base, data if m in (0, 1, 2, 8) else b"\0", ss, sp

    generate_images(out, images(), lambda m, base, data: analysis.pop(m))
    (out / "ed2_members.h").write_text("\n".join(table) + "\n", encoding="ascii")

"""Relocate the Watcom DOS/4GW image launched by APS.BAT."""

import shutil
from struct import unpack_from

from blocks32 import audit_switch_tables, discover, interrupt_stubs, watcom_stack_checks
from le_parse import LEImage, code_pointers, relocated_stores
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "ApsPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("aps_probe",)
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
# INT 33h mouse callback and the two sound timer wrappers.
HANDLERS = (0x42BAD9, 0x4419A8, 0x4440CC)
HASHES = {
    "APS0.EXE": "8533da8e65879d8c036ea9120d5399490195d4bd19f0291213aaef138df14a1f",
    "T_TIME.EXE": "dd3d4865f62bbf237facd5768d3d20544e45ef592ec5cc817639a32a95a56dac",
    "T_TIME.GSV": "11c3f91e5db4e2f0755f5165f455352ee045f30408957bb3a7bba49d9e66353c",
    "T_TIME.ISV": "1cfeb74ac1590e52a6cc10780546996685efafb472a195b7a5cdb34325cd1c7f",
}


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    extensions = {".BIN", ".COL", ".DAT", ".DRV", ".FNT", ".IND", ".PAK", ".PAL",
                  ".PCX", ".PPM", ".TAB"}
    for src in game.iterdir():
        if src.is_file() and (src.suffix.upper() in extensions or
                              src.name.upper() in {"GAME.SET", "LIST.SET", "LIST.BIN", "SETUP.INI"}):
            shutil.copyfile(src, out / src.name.upper())
    hup = out / "HUP"
    hup.mkdir(exist_ok=True)
    for src in dos_file(game, "HUP").iterdir():
        if src.suffix.upper() == ".HUP":
            shutil.copyfile(src, hup / src.name)


def analyze(game):
    le = LEImage(checked_file(game, "APS0.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    end = base + objects[0]["vsize"]
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((base, base + 3, entry, *HANDLERS))
    roots.update(watcom_stack_checks(image, base, end, 0x444ABE))
    roots.update(interrupt_stubs(image, base, 0x44741E))
    roots.update(t for _, t in relocated_stores(image, base, relocs, base, end) if base <= t < end)
    # Isolated procedure tails, screen copy, sound callbacks and Watcom formatters.
    roots.update((
        0x40027D, 0x406C41, 0x40FFD7, 0x417DB1, 0x41B372, 0x41EA0A, 0x41EA2A,
        0x41EA5C, 0x42330C, 0x4242E7, 0x426A05, 0x426B85, 0x42C6AE, 0x42C70C, 0x43FA0B,
        0x440601, 0x4427AB, 0x445EF2, 0x447034,
    ))
    limit = 0x440354
    blocks = discover(image, base, end, roots, loop_tails_until=limit)
    # Inline filenames, video data and integer tables in the application segment.
    audit_switch_tables(image, base, limit, blocks, unaligned=True, skip=(
        0x40067C, 0x41AEFE, 0x41D9CD, 0x422A65, 0x427026, 0x42CF59, 0x4346F2,
    ))
    # This installation spells the movie and planet resources with underscores.
    for name in ("pl-1.pcx", "pl-1.col", "end-a.pal", "end-a.ppm", "end-b.pal", "end-b.ppm"):
        alias = name.replace("-", "_")
        if not dos_file(game, name.upper()).is_file() and dos_file(game, alias.upper()).is_file():
            image = image.replace(name.encode(), alias.encode())
    return image, entry, le.stack(objects), blocks


def publisher(game, out):
    # T_TIME uses a blank 640x480 PCX and a directory of 32 sprites.
    # Each ISV record points past its scanline descriptors to 8-bit pixels.
    checked_file(game, "T_TIME.EXE", HASHES)
    background = checked_file(game, "T_TIME.GSV", HASHES)
    sprites = checked_file(game, "T_TIME.ISV", HASHES)
    with (out / "publisher.h").open("w", encoding="ascii") as f:
        def emit(name, data):
            print(f"static const uint8_t {name}[] = {{", file=f)
            for i in range(0, len(data), 32):
                print(",".join(map(str, data[i:i+32])) + ",", file=f)
            print("};", file=f)

        emit("publisher_palette", background[-768:])
        for i in range(32):
            start, skip, size, w, h = unpack_from("<I4H", sprites, i * 12)
            if (w, h) != ((78, 73) if i < 30 else (197, 29 if i == 30 else 16)):
                raise ValueError("Unexpected publisher sprite")
            if w * h != size or start + skip + size > len(sprites):
                raise ValueError("Invalid ISV sprite size")
            emit(f"sprite_{i}", sprites[start + skip:start + skip + size])
        print("static const uint8_t *const sprites[] = {", file=f)
        print(", ".join(f"sprite_{i}" for i in range(32)) + "};", file=f)


def generate(game, out):
    publisher(game, out)
    generate_flat(out, "aps", *analyze(game), HANDLERS,
                  Step32(idtr=IDTR, flat_far=True), executable="APS0.EXE")

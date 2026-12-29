"""Jagged Alliance 1.13, Chinese DOS/4GW edition."""

import shutil

from blocks32 import discover, interrupt_stubs, watcom_frames
from le_parse import LEImage, code_pointers, relocated_callbacks
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

from . import sprites

TARGET = "JaggedAlliance"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("ja_probe",)
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
HASHES = {"JA.EXE": "e4338ef68fb085ded94bd33c236ec4a2a2c74029d34fbfd1c7272a4bdb36ffb6"}
# Keyboard IRQ, mouse callback, critical error handler and three Miles timers.
HANDLERS = (0x477FC9, 0x468F28, 0x4697E8, 0x45B154, 0x45E198, 0x467768)


def analyze(game):
    le = LEImage(checked_file(game, "JA.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    end = base + objects[0]["vsize"]
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((base, entry, *HANDLERS))
    roots.update(watcom_frames(image, base, 0x4794AA))
    roots.update(interrupt_stubs(image, base, 0x48B10E))
    # The earlier game modules also take addresses of strings and data in CS.
    # Skip the inline constants, console name and 16-bit Miles driver template.
    for target in relocated_callbacks(image, base, relocs, base, end):
        if target >= 0x45A640 and target not in (
            0x45E760, 0x45E76C, 0x467B0C, 0x46E5C0, 0x4847DC, 0x48B66E, 0x48B670
        ):
            roots.add(target)
    # Alternate movie, sound, and mouse entries.
    roots.update((0x45ACD0, 0x45B2B4, 0x45C160, 0x45D9D0, 0x45DB60,
                  0x45DD78, 0x45DE8C, 0x45DFF0, 0x45E0B0, 0x469048))
    # The Watcom formatter uses CALL / POP EDI to address its powers of ten.
    blocks = discover(image, base, end, roots, noreturn_calls=(0x49015D,),
                      loop_tails_until=entry)
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    generate_flat(out, "ja", *analyze(game), HANDLERS, Step32(idtr=IDTR, flat_far=True))
    sprites.generate(game, out)


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for name in ("CD.ROM", "SOUND.CFG", "JA_BIG.FNT", "JA_M_ENG.FNT", "JA_SMALL.FNT",
                 "NLOGO.PCX", "MBLOGO.PCX", "TITLE.PCX"):
        shutil.copyfile(dos_file(game, name), out / name)
    for folder in ("DAT", "EDT", "FX", "MISC", "SNDS"):
        shutil.copytree(dos_file(game, folder), out / folder, dirs_exist_ok=True)

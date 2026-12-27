"""Anvil of Dawn, Chinese DOS/4G release."""

import shutil
import struct

from blocks32 import audit_switch_tables, discover, interrupt_stubs
from le_parse import LEImage, code_pointers
from step32 import Step32

from common.dos import checked_file, dos_file
from common.iso9660 import iso_file
from common.translate32 import generate_flat

TARGET = "AnvilCNPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("anvilcn_probe",)
HASHES = {
    "ANVIL.EXE": "f4beb74c3e673689485048114f7a58d3877596b1016054bdd8c9ea43a1511a86",
    "AOD.iso": "d9aaff25ef99ba78745ae528b2394724be9f63ad0385317ccf12f01606547767",
}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
# Mouse, keyboard, critical error, sample completion, timer and Watcom handlers.
HANDLERS = (0x402F6C, 0x416694, 0x416820, 0x42D0D0, 0x42D368, 0x43B6A2, 0x43EF34)
# Relocated callback arguments excluding string and rectangle constants.
CALLBACKS = (
    0x400060, 0x40555C, 0x414EEC, 0x415440, 0x419E88, 0x41CA14, 0x41D1E4, 0x41EE20,
    0x421768, 0x421E48, 0x422194, 0x422460, 0x422A00, 0x427008, 0x42902C, 0x42AD90,
    0x42B938, 0x42C100, 0x42DF7C, 0x43B159, 0x43B2BA, 0x43C4FE, 0x43D5A5, 0x43D5AA,
    0x43EA18, 0x43EB3D,
)
# Detached Watcom routines and assembly entries, including the unrolled blitter.
ROUTINES = (
    0x4006B0, 0x400718, 0x40096C, 0x400A08, 0x400D3C, 0x40184C, 0x401890, 0x401AF0,
    0x402FFC, 0x4077B4, 0x4078D4, 0x411B44, 0x411C40, 0x412428, 0x415758, 0x415AB0,
    0x415BA0, 0x415BBC, 0x415CB8, 0x416184, 0x416190, 0x4161A8, 0x4161DC, 0x416268,
    0x416718, 0x417648, 0x4176D8, 0x4176FC, 0x4182B8, 0x419724, 0x41A9F8, 0x41AA3C,
    0x41CED0, 0x41CFBC, 0x41D6F0, 0x41ED74, 0x41F710, 0x41F728, 0x421320, 0x4213A4,
    0x421728, 0x42175F, 0x421DE4, 0x421E41, 0x422F50, 0x423FD8, 0x425CF8, 0x4263EC,
    0x426454, 0x42651C, 0x426F64, 0x4278A0, 0x4278BC, 0x427BD0, 0x427BDC, 0x4281EC,
    0x42826C, 0x428594, 0x428618, 0x42878C, 0x42879C, 0x4287AC, 0x4287BC, 0x428D50, 0x428F38,
    0x428F50, 0x4299BC, 0x42B320, 0x42B790, 0x42BD90, 0x42CCA8, 0x42CD9C, 0x42D0A0,
    0x42DDF0, 0x42E0F0,
)


def analyze(game):
    le = LEImage.from_dos4g(checked_file(game, "ANVIL.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((base, base + 16, base + 32, entry, *HANDLERS, *CALLBACKS, *ROUTINES))
    # The indexed transfer at 403232 selects the suffix of an unrolled
    # horizontal span. Some of the last fixups resemble data to code_pointers.
    spans = struct.unpack_from("<320I", image, 0x453915 - base)
    if spans != tuple(0x402DB0 - width * 15 for width in range(320)):
        raise ValueError("Unexpected ANVIL.EXE horizontal span table")
    roots.update(spans)
    roots.update(interrupt_stubs(image, base, 0x43D708))
    # Watcom's decimal formatter pops the address of its inline powers of ten
    # into EDI at 442D2E and returns to the outer caller.
    blocks = discover(image, base, base + objects[0]["vsize"], roots,
                      noreturn_calls=(0x442C79,), loop_tails_until=0x42E5B4)
    # Inline text, coordinates and option constants. Verify the remaining
    # gaps in game code, including the switch after four zero bytes.
    skip = {0x400261, 0x4084C2, 0x4121CC, 0x418ACE, 0x41A17A, 0x41F476,
            0x4258CB, 0x42912E, 0x42B0AF, 0x42BC2F}
    for block in blocks.values():
        pc = block[-1].end_address
        for pad in (b"\x8b\xc0", b"\x8d\x40\0", b"\x87\xdb", b"\x87\xdb\x90",
                    b"\x90", b"\x90" * 13):
            if pc + len(pad) in blocks and image.startswith(pad, pc - base):
                skip.add(pc)
    audit_switch_tables(image, base, 0x42E5B4, blocks, skip=skip,
                        table_starts={0x40323C: 0x403240})
    # The linked SOS library loads external protected-mode drivers. The host
    # implements its timer, digital and MIDI APIs at the Watcom call boundary.
    blocks = {a: v for a, v in blocks.items() if not 0x42E5B4 <= a < 0x43AAE4}
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    disc = checked_file(dos_file(game, "CD"), "AOD.iso", HASHES)
    if iso_file(disc, "ANVIL/ANVIL.EXE") != checked_file(game, "ANVIL.EXE", HASHES):
        raise ValueError("ANVIL.EXE differs from CD/AOD.iso")
    generate_flat(out, "anvilcn", *analyze(game), HANDLERS,
                  Step32(idtr=IDTR, flat_far=True), executable="ANVIL.EXE")


def package_assets(game, out):
    for folder in ("CD", "DATA", "SAVES", "WORK/GSR"):
        (out / folder).mkdir(parents=True, exist_ok=True)
    for name in ("HMISET.CFG", "CHINESE.15", "DRUM.BNK", "MELODIC.BNK"):
        shutil.copyfile(dos_file(game, name), out / name)
    for n in (0, 1, 3, 5, 6, 8):
        name = f"RES.{n:03}"
        shutil.copyfile(dos_file(dos_file(game, "DATA"), name), out / "DATA" / name)
    shutil.copyfile(dos_file(dos_file(game, "CD"), "AOD.iso"), out / "CD/AOD.iso")

"""China 2.0 (1996-09-10), Watcom C / DOS/4GW."""

import shutil

from blocks32 import discover, interrupt_stubs, watcom_stack_checks
from le_parse import LEImage, code_pointers, relocated_callbacks
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "ChinaPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("china_probe",)
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
HASHES = {"CHINA.EXE": "1ae950abef8e8403942faff7a36ad8da7d737177a58d0eb4e0e02803df91d5c7"}
# Mouse event callback and protected-mode IRQ0.
HANDLERS = (0x4085F4, 0x431094)


def analyze(game):
    le = LEImage(checked_file(game, "CHINA.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    end = base + objects[0]["vsize"]
    roots = set(code_pointers(objects, relocs, image, base))
    # Two offsets in the embedded graphics tables point to data.
    roots.difference_update((0x41CF96, 0x41CF9E))
    roots.update((base, entry, *HANDLERS))
    roots.update(watcom_stack_checks(image, base, end, 0x4026E0))
    roots.update(interrupt_stubs(image, base, 0x45CBA2))
    # Library callbacks excluding the unpatched driver template, controller
    # table and software floating point emulator. Use the native x87 path.
    for target in relocated_callbacks(image, base, relocs, base, end):
        if (0x434E00 <= target < 0x469000 or target >= 0x470B22) and target not in (
            0x45584C, 0x45BD02
        ):
            roots.add(target)
    blocks = discover(image, base, end, roots)
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    generate_flat(out, "china", *analyze(game), HANDLERS, Step32(idtr=IDTR, flat_far=True))


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for name in ("ASCII.EMG", "BIG5.IMG", "BIG5.TAB", "PALETTE", "PALETTE1"):
        shutil.copyfile(dos_file(game, name), out / name)
    for name in ("GRAPH", "HELP", "HISTORY", "IMAGE", "MUSIC", "SCIENCE"):
        shutil.copytree(dos_file(game, name), out / name, dirs_exist_ok=True)
    (out / "SAVE").mkdir(exist_ok=True)
    shutil.copyfile(dos_file(dos_file(game, "SAVE"), "DYNA-00.DAT"), out / "SAVE/DYNA-00.DAT")

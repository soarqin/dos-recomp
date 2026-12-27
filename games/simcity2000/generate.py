"""SimCity 2000 Chinese DOS/4GW Professional edition."""

import re
import shutil

from blocks32 import discover, interrupt_stubs
from le_parse import LEImage, code_pointers, relocated_callbacks
from step32 import Step32

from common.dos import checked_file
from common.translate32 import generate_flat

TARGET = "SimCity2000Port"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("simcity2000_probe",)
HASHES = {"SC2000.EXE": "95db565410e06e485adfdc5a559cf3326d7f3075402bcecbbe367229e13a344b"}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
# AIL timer, Watcom exception handlers and MetaWINDOW input callbacks.
HANDLERS = (0x4410F3, 0x465B9F, 0x465CAB, 0x465CBF, 0x46C7EE, 0x46CAB2, 0x46CCAD)
# Constants, device tables and strings referenced by relocated immediates.
DATA = {
    0x461D1E, 0x46724A, 0x46724C, 0x46C6AC, 0x46DE66, 0x46EB60, 0x46ECBF,
    0x46F047, 0x46F067, 0x46F5D1, 0x46F665, 0x473B54, 0x474F8F, 0x476AC9,
    0x479245, 0x479D3E, 0x479DE4, 0x47B5F1, 0x47B6A6, 0x47D5F5, 0x47E0C3,
    0x48131C, 0x4826EE, 0x483479, 0x4842B0, 0x485225, 0x485532, 0x486058,
    0x489C98, 0x48C420, 0x4926F0,
}


def analyze(game):
    le = LEImage.from_dos4g(checked_file(game, "SC2000.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    end = base + objects[0]["vsize"]
    entry = le.entry(objects)
    slots = {r["at"]: r["target"] for r in relocs}
    roots = set(code_pointers(objects, relocs, image, base)) - slots.keys()
    # The eight 8-byte pattern rows referenced by the table at 4780F4
    # are graphics data in the code object.
    roots.difference_update(range(0x4780B3, 0x4780F3, 8))
    roots.update((base, base + 3, entry, *HANDLERS))
    roots.update(interrupt_stubs(image, base, 0x466704))
    # MetaWINDOW uses packed pairs of a 16-bit operation and a 32-bit procedure.
    for first, count in ((0x46C6AE, 5), (0x46DE68, 106)):
        roots.update(slots[first + 6 * i] for i in range(count))
    frame = re.compile(rb"[\x50-\x57]*(?:\xc8..\0|\x55\x89\xe5|\x81\xec|\x83\xec)", re.S)
    for t in relocated_callbacks(image, base, relocs, base, end):
        if t >= 0x461000:
            if t not in DATA:
                roots.add(t)
        elif frame.match(image, t - base):
            roots.add(t)
    roots.update((0x40B341, 0x40CC66, 0x4411D9, 0x44175F))
    # CALL pushes the address of inline powers of ten, consumed by POP.
    blocks = discover(image, base, end, roots, noreturn_calls=(0x46C3A9,),
                      loop_tails_until=0x461000)
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    generate_flat(out, "simcity2000", *analyze(game), HANDLERS,
                  Step32(idtr=IDTR, flat_far=True), executable="SC2000.EXE")


CITIES = ("HAPPYLND", "LAKELAND", "MAXISLND", "NEWCITY", "VOLCANO")


def package_assets(game, run):
    run.mkdir(parents=True, exist_ok=True)
    for name in ("SC2000.CFG", "SC2000.DAT", "CHINESE.15", "MAXIS.CIM", "POSTCARD.CIM"):
        shutil.copyfile(game / name, run / name)
    for city in CITIES:
        shutil.copyfile(game / f"{city}.SC2", run / f"{city}.SC2")
    shutil.copytree(game / "SCENARIO", run / "SCENARIO")

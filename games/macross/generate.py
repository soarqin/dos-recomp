"""Translate Macross 1.06, the opening sequence and the Creative MIDI driver."""

import blocks16
import step16
import unexepack
from analyze import load_dos

from common.assets import copy_assets
from common.dos import checked_file, dos_file
from common.translate import generate_images

TARGET = "MacrossNative"
VERIFY_TARGETS = ()
BASE = 0x300
HASHES = {
    "MAIN.EXE": "61b8759a87744c1a684c6a74f08dd035c0b3c5bde173acfffaf241e1bc13a197",
    "OP.EXE": "5cfa0a83d239b359c7789fa55a5e77dacefb08b90f2a0e847ce51a859ace00ab",
    "CTMIDI16.DRV": "7c2294279053e9f075d87ea93cd7d475b915cb7528de59e6fbd58b2457b8ad1e",
}
XMS_CALLS = (0x44, 0x6D, 0xA2)


def images(game):
    for module, name in enumerate(HASHES):
        raw = checked_file(game, name, HASHES)
        if module == 2:
            yield module, 0x6000, raw, 0, 0
        else:
            exe = unexepack.unpack(raw)
            yield module, BASE, *load_dos(exe, BASE, entry=(BASE, 0))


def analyze(module, base, data):
    roots = [(base, 0)]
    if module == 0:
        # IRQ0 and its IRET, INT 1Ch, Sound Blaster IRQ (installed at
        # 1703:09AF), the scenario VM and the nonzero OZM escape codes.
        roots.extend([(0x4A7, 0x54), (0x4A7, 0xAC), (0x17C5, 0x4D1), (0x1703, 0x848)])
        roots.extend(blocks16.near_tables(data, base, [
            (0x71D, 0x71D, 0x105, 55), (0x15E2, 0x15E2, 0x19F, 15),
        ]))
    elif module == 1:
        roots.extend([(0x321, 0x52), (0x321, 0x9F)])
        roots.extend(blocks16.near_tables(data, base, [(0x32E, 0x32E, 0x16B, 15)]))
    else:
        # Creative timer, driver API, channel messages and system messages.
        roots.append((base, 0x103))
        for offset, count in ((0x1E7C, 40), (0x21A6, 26), (0x4328, 3)):
            roots.extend(blocks16.near_table(data, base, offset, count))

    def replace(cs, inst):
        if module == 0 and cs == 0x663 and inst.address in XMS_CALLS:
            return step16.host_far_call(inst, "xms")

    return blocks16.discover(module, base, data, roots, replace=replace)


def generate(game, out):
    config = dos_file(game, "CONFIG.INI").read_bytes().upper().splitlines()
    if b"DRIVE=CTMIDI16.DRV" not in config:
        raise ValueError("Macross requires DRIVE=CTMIDI16.DRV in CONFIG.INI")
    # EXEC parameter blocks at MAC.COM:03B1 and 03F5. DOS copies
    # the length byte and up to 127 bytes of the original command tail.
    shell = checked_file(game, "MAC.COM", {
        "MAC.COM": "a348f0e83cf025bda16c843a9fa4811c405c51f3bb91310a38a2387150db0424",
    })
    tails = []
    for offset in (0x2F5, 0x2B1):
        tail = shell[offset:offset + shell[offset] + 1]
        tails.append("{" + ",".join(map(str, tail)) + "}")
    (out / "tails.h").write_text("static const uint8_t tails[2][128] = {" +
                                 ",".join(tails) + "};\n", encoding="ascii")
    generate_images(out, images(game), analyze, movable=(2,))


def package_assets(game, out):
    copy_assets(game, out, "*.1 *.BIN *.DAT *.DEF CTMIDI16.DRV *.EFC *.HMV *.MAP *.MVO "
                "*.OZM *.PCX *.RGB *.SBG CONFIG.INI DEFENSE WORD")

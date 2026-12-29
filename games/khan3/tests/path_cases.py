"""Compare the compiled modules with their relocated DOS images."""

from common.tests.paths import AX, BP, DS, SI, SP, SS, mz_images, put

images = mz_images
COUNTS = {0: 63, 1: 633, 2: 2099, 3: 18909, 4: 1588}
# Enter the last block of each error display with its caller's real
# continuation. The continuation itself is a single-instruction spin.
EXTRA = {
    "open": [(2, 0x900, 0x67F1)],
    "resource": [(3, 0x900, 0x60F1)],
    "country": [(3, 0x900, 0x60F1)],
    "end": [(4, 0x900, 0x5E5D)],
}
TABLES = {
    0x900: {0xD62B},
    0x185C: {
        0x0F46, 0x24BF, 0x24F6, 0x3417, 0x346C, 0x3D6C, 0x42AA, 0x4316,
        0x4D1C, 0x5C08, 0x760B, 0x7646, 0x898E, 0xA24A, 0xA2A0, 0xA6BC, 0xAACA, 0xAC60,
    },
    0x27DC: {
        0x1B2C, 0x2B26, 0x5DFE, 0x6E70, 0x90DC, 0xA0A6, 0xADB0, 0xB736, 0xDE48, 0xF782,
    },
}


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    if variant in EXTRA:
        resume = {"open": 0x67BC, "resource": 0x8E9A, "country": 0xDFD3, "end": 0x5DA4}[variant]
        slot = state[BP] + 2 if m == 3 else state[SP] + 6
        put(ram, state[SS], slot, resume, cs)
    elif key == (3, 0x900, 0xAC0):
        state[AX] = 0x3E80  # First byte of the second display page.
    elif m == 3 and ip in TABLES.get(cs, ()):
        # Read the first relocated callback from the original DGROUP.
        state[DS], state[SI], state[AX] = 0x433A, 0, 0
        for offset in (0x6909, 0xACEA, 0xB192):
            put(ram, state[DS], offset, 0)

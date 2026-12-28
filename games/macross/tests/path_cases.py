"""Expected inventory and XMS host calls for DOS path comparisons."""

from common.tests.paths import AX, BP, ES, SS, XMS, put
from ..generate import XMS_CALLS

COUNTS = {0: 8528, 1: 247, 2: 982}
SERVICES = {(0, 0x663, ip): XMS for ip in XMS_CALLS}


# Explicitly compare the missing-command-tail loop and the last plane.
EXTRA = {"edges": [(0, 0x4A7, 0xDF), (0, 0x671, 0x1E5)]}


def setup(key, block, variant, state, ram):
    # DGROUP's conventional transfer buffer for XMS-backed video planes.
    if key[0] == 0:
        put(ram, 0x1B55, 0x1354, state[ES])
    # Use the image's IRET for the previous IRQ0 handler.
    if key == (0, 0x4A7, 0x54):
        put(ram, 0x1B55, 0xDC, 0xAC, 0x4A7)
    elif key == (1, 0x321, 0x52):
        put(ram, 0x4FE, 0xE0, 0x9F, 0x321)
    elif key == (0, 0x15E2, 0x187):
        state[AX] = 6  # OZM byte-run command
    elif key == (0, 0x671, 0x1E5):
        put(ram, state[SS], state[BP] - 1, 4)

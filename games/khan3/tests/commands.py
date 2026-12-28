"""Exercise branches of the command menu starting with a fresh slot-three load."""

from .smoke import CENTER, clicks

# Menu row, submenu row, checkpoint and SHA-256 prefix. Empty or unavailable
# commands show the same message for different actions on the first turn.
COMMANDS = (
    # policy
    (0, 0, 27500, "30432524cbc5ff668df9"),
    (0, 1, 27500, "30432524cbc5ff668df9"),
    (0, 2, 27500, "30432524cbc5ff668df9"),
    (0, 3, 27500, "30432524cbc5ff668df9"),
    # instructions
    (1, 0, 27500, "30432524cbc5ff668df9"),
    # staff
    (2, 0, 27500, "1e91e7f96a74f63dc18d"),
    (2, 1, 27500, "30432524cbc5ff668df9"),
    (2, 2, 34000, "d16977a8b157e3613e97"),
    (2, 3, 27500, "3f93993aa6844b991a80"),
    (2, 4, 27500, "172d112a010a8fa9d10c"),
    (2, 5, 27500, "885b78d3a07c71f8e3ce"),
    # military
    (3, 1, 27500, "fd226ac4057a44d15616"),
    (3, 2, 27500, "fd226ac4057a44d15616"),
    (3, 3, 34000, "ab15d51e642f2ab0b835"),
    (3, 4, 27500, "60285a34146b4de34a1b"),
    (3, 5, 34000, "1c320e21cc035764ed49"),
    # domestic
    (4, 1, 34000, "d68e1a64912b0fc89f54"),
    (4, 2, 34000, "8f82d4b1c0b10137e3cb"),
    # diplomacy
    (5, 0, 27500, "30432524cbc5ff668df9"),
    (5, 1, 27500, "30432524cbc5ff668df9"),
    (5, 2, 34000, "5d33af6da1b26adfe524"),
    # merchant
    (6, 0, 27500, "30432524cbc5ff668df9"),
    # reports
    (7, 0, 27500, "3e3e98eeff510f0b815c"),
    (7, 1, 27500, "37a51230c0f994b72b79"),
    (7, 2, 27500, "1517a6b8e8cbf382460d"),
    (7, 3, 27500, "3e3e98eeff510f0b815c"),
    (7, 4, 27500, "0b43ccaadbf8fc35fb30"),
    (7, 5, 34000, "0d030ddb712ea8e8d6aa"),
    # system
    (8, 0, 27500, "bb589c192e2d8868ea02"),
    (8, 1, 27500, "bb589c192e2d8868ea02"),
    (8, 2, 27500, "bb589c192e2d8868ea02"),
    (8, 3, 27500, "bb589c192e2d8868ea02"),
    (8, 4, 27500, "bb589c192e2d8868ea02"),
    (8, 5, 27500, "bb589c192e2d8868ea02"),
    (8, 6, 27500, "bb589c192e2d8868ea02"),
    (8, 8, 27500, "48bc069204dbb7b843ef"),
)


def commands(load):
    yes = (590, 56)
    for row, item, time, digest in COMMANDS:
        select = [(590, 68 + 32 * row), (590, 68 + 32 * item)]
        actions = select + [CENTER] * 3 + [yes] * 3
        if time == 34000:
            # The keypad's maximum and confirm buttons, followed by the
            # advisor's prompts or destination selection.
            actions += [(610, 225), (610, 250), yes, CENTER, yes, yes, CENTER, CENTER, yes, yes]
        yield f"command-{row}-{item}", clicks(load + actions), {time: digest}


# Revisit the same menus with multiple territories and a longer officer list.
PROVINCES = (
    (0, 0, "a0a501a8de36077082bb"),
    (0, 3, "e9fac71ce08e5d236704"),
    (1, 0, "02f7cceb40af704f5a52"),
    (2, 0, "6462a90a03aa7ffab90f"),
    (2, 1, "074eb6cd168670524e6f"),
    (2, 2, "074eb6cd168670524e6f"),
    (2, 3, "074eb6cd168670524e6f"),
    (2, 4, "bd6220e9b825779f81be"),
    (2, 5, "f506f4ec026dd5f09add"),
    (3, 1, "02f7cceb40af704f5a52"),
    (6, 0, "d932a99d2de87a735f66"),
    (7, 0, "eea5920e8d8c4500dbe3"),
)


def provinces(load):
    yes = (590, 56)
    choose = [CENTER] * 2 + [(530, 191)] * 4 + [yes] * 3 + [(590, 70)] * 3
    amount = [(610, 225), (610, 250)]
    finish = [(492, 70)] * 3 + [yes] * 2 + amount + [CENTER] + [yes] * 2 + [CENTER] * 4
    for row, item, digest in PROVINCES:
        select = [(590, 68 + 32 * row), (590, 68 + 32 * item)]
        route = load + select + choose + amount + [yes] * 2 + [CENTER] * 5 + finish
        yield f"province-{row}-{item}", clicks(route), {49000: digest}

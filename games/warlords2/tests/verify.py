"""Exercise normal save, exit and cold reload on copies of the DOS installation."""

from . import survey
from .smoke import check as smoke, click, digest, keys, play, prepare


LOAD = click(6000, 133, 266)
FIRST = LOAD + click(6850, 250, 230)
MAP = FIRST + click(19000, 250, 220)
SAVE = (MAP + click(20000, 66, 9) + click(20600, 103, 82) + click(21400, 166, 193)
        + click(21900, 155, 164) + click(22400, 253, 226) + click(24400, 253, 226)
        + click(25800, 264, 206) + keys(27000, 17, 3, 28) + click(28400, 431, 270))
# Ctrl+Q, then confirm the original quit dialog.
EXIT = ("32700 k 0 0 29\n32800 k 0 0 16\n32900 k 0 0 144\n33000 k 0 0 157\n"
        + click(34200, 430, 270))
LAST = LOAD + click(7000, 166, 194) + click(7900, 155, 162) + click(8750, 252, 230)


def check(exe, game, work):
    smoke(exe, game, work)
    run = prepare(game, work)
    trace = play(exe, run, SAVE + EXIT, 19500, 31000, 33700, 46000)
    assert "wb+ save/save9.dat" in trace and trace.count("exit 4c00") == 2
    assert digest(run, 19500) == "a3cb5e1b8fa800a6553b3f3bd4840c81d6f48857009a7f4f32658adec5f3cbb6"
    assert b"103w2" in (run / "DATA/SAVEINFO.DAT").read_bytes()
    original = (run / "SAVE/SAVE0.DAT").read_bytes()
    saved = (run / "SAVE/SAVE9.DAT").read_bytes()
    assert len(saved) == len(original) and saved[:84] == original[:84]
    trace = play(exe, run, LAST + click(21500, 240, 210), 20500, 22500)
    assert "rb+ save/save9.dat" in trace
    assert digest(run, 22500) == "26c5bcc4d0a162984f430efb00e58c4038aa669a94364865fb9f2cf87d20da21"
    print("Erythea save, exit and cold reload passed", flush=True)
    survey.check(exe, game, work, MAP)

"""Normal boot and menu input on isolated DOS files."""

import hashlib
import re
import shutil

from common.replay import directory, replay


def prepare(game, work):
    run = directory(work)
    for path in game.iterdir():
        if path.is_file() and (path.name.upper() in ("GIN3PS.EXE", "ENDING.EXE") or path.suffix.upper() in {
            ".A98", ".AMG", ".BIT", ".BLK", ".BMG", ".CMP", ".DAT", ".DT8", ".DT9",
            ".DTA", ".DTX", ".IDX", ".IMG", ".MDS", ".RGB", ".RGN", ".SPR", ".VO5", ".VOC", ".350",
        }):
            shutil.copyfile(path, run / path.name.upper())
    (run / "MUSIC.INI").write_bytes(bytes.fromhex("000001ffffff"))
    # Keep the three original scenarios, clearing only the copy's user slots.
    index = run / "SAVEDATA.IDX"
    index.write_bytes(bytes(384) + index.read_bytes()[384:])
    return run


def click(t, x, y, button=1):
    return "".join(f"{t + dt} m {x} {y} {b}\n" for dt, b in ((0, 0), (60, button), (160, 0)))


def frame(t, n):
    return f"{t} f 0 0 {n}\n"


def check_frames(run, log, frames):
    for n, expected in frames.items():
        assert f"frame {n} module " in log, log[-500:]
        digest = hashlib.sha256((run / f"frame{n}.raw").read_bytes()).hexdigest()
        assert digest == expected, (n, digest)


TABLES = {"admiral": 2296, "stellar": 4032, "planet": 6642, "fleet": 3904, "ship": 27456, "work": 230}


def start(y):
    # Skip the opening, choose a side or Load, then confirm with Enter.
    return (click(100, 320, 175) + frame(1250, 1) + click(1300, 309, y)
            + "1750 k 0 0 28\n1815 k 0 0 156\n")


def check(exe, game, work):
    run = prepare(game, work)
    events = (
        start(168) + frame(2800, 2)
        + click(2900, 446, 330) + click(3950, 450, 330) + frame(4900, 3)
        + click(4900, 575, 90) + click(5350, 560, 130) + click(5800, 300, 110)
        + frame(6250, 4) + click(6250, 575, 90) + click(6700, 556, 170)
        + frame(7150, 5) + click(7150, 430, 230) + frame(7900, 6)
    )
    log = replay(exe, run, events)
    assert "exit 2 4c00\nexit 0 4c00" in log and "mouse 1f 3964:021d" in log
    assert "vector 0f=262d:1418" in log and "rb bgm_0f.mds" in log
    assert re.search(r"OPL [1-9]\d+ PCM [1-9]\d* peak [1-9]", log)
    check_frames(run, log, {
        1: "1bcb9717523b239405dff6d9b31466be99e17b2b8fb1cb7760ed5549760b773b",
        2: "8972687ef0129f336650b54f01a64d8326f0afa3c25f0744cc96674f76b8b518",
        3: "64b6994464c7757fedc4e979a5cd25e49ba5532ab2f05567ec6062999327dbf6",
        5: "d1cc1379ef0b0f0033277381d8131ba74d386709f9fd35c5df373a2a92d48a6a",
    })
    for name, size in TABLES.items():
        assert f"wb+ {name}.dt0" in log and (run / f"{name}.dt0").stat().st_size == size
    assert (run / "SAVEDATA.IDX").read_bytes()[:8] == bytes.fromhex("9510011200001c03")

    log = replay(exe, run, start(230) + click(2900, 300, 90) + frame(4200, 2)
                 + click(4200, 480, 90) + frame(4650, 3))
    assert all(f"rb {name}.dt0 " in log for name in TABLES)
    check_frames(run, log, {
        2: "ff64248a32a968ec4c3835294838c02b541aa1df4d82cf164f1400f86cae9776",
        3: "eef32615317fb25acc90a2f444cdd3741d0360283e2535b59fab3ad374441460",
    })
    print("Verified Empire reports, save, quit, cold reload and information menu")
    return run

"""Exercise room initialization, dialogue handlers and map exits via Continue."""

import hashlib
from pathlib import Path

from common.dos import word
from common.replay import replay
from ..generate import SCENE
from .smoke import key, frame
from .survey import record, travel


def position(save, x, y, facing):
    # The field camera stores its origin before the min/max bounds. Keep
    # the protagonist in view even on the edge of a scrolling map.
    save[0x201:0x204] = bytes((facing, x, y))
    save[0] = min(max(save[4], x - 10), save[5])
    save[1] = min(max(save[6], y - 9), save[7])


def chapter(name):
    # Chapter breaks update 8341h. The encounter number alone is not
    # sufficient to identify the MON program for these areas.
    if name in ("C_503", "C_513", "T_570"):
        return 2
    if name in ("D_512", "D_522"):
        return 4
    if name in ("D_514", "D_524") or name.startswith("C_6"):
        return 5
    return 0


def before_event(data, scenes, sources, name, action, spec):
    source, offset = sources[name]
    save = travel(data, scenes[source + ".JUN"], offset)
    blob = scenes[name + ".JUN"]
    if action == "npc":
        # Use the original actor table copied by MOV SI / MOV DI,8508h /
        # MOV CX / REP MOVSW. Keep inactive actors inactive and preserve
        # each actor's index, used by the dispatch table at PROG:0BF8.
        at, actor, target = spec
        at, actor = int(at, 16), int(actor)
        setup = b"\xbe" + (SCENE + at).to_bytes(2, "little") + b"\xbf\x08\x85\xb9"
        site = blob.index(setup)
        length = word(blob, site + len(setup)) * 2
        assert blob[site + 9:site + 11] == b"\xf3\xa5"
        assert length % 8 == 0 and actor * 8 <= length <= 248
        save[0x208:0x208 + length] = blob[at:at + length]
        save[0x11] = 1 + length // 8
        slot = 0x200 + 8 * actor
        assert not save[slot] & 0x84
        x, y = save[slot + 2:slot + 4]
        if y < 61:
            position(save, x, y + 2, 0)
        else:
            position(save, x, y - 2, 4)
        return record(save), target

    # Preserve a pending area entry: the DOS handler initializes the
    # actors and event state itself before the first movement check.
    save[0x41] = chapter(name)
    target = None
    if action == "exit":
        at, target = spec
        at = int(at, 16)
        direction, x, y = blob[at:at + 3]
        assert word(blob, at + (5 if direction & 0x40 else 3)) == int(target, 16)
        position(save, x, y, direction & 6)
    else:
        assert action == "init" and not spec
    return record(save, 0), target


def checks(exe, run, data, scenes, sources, index, workers):
    from common import replay as host

    def confirm(t, count):
        return "".join(key(t + k * 300, 0x1C) for k in range(count))

    actions = {
        "npc": (confirm(8600, 4), 10300),
        "init": (confirm(8800, 7) + key(11200, 0x50, 700), 13000),
        "exit": (confirm(8500, 3), 11000),
    }
    modules = {name[:5]: i for i, name in enumerate(scenes, 9)}
    if host.coverage_dir:
        blocks = (host.coverage_dir / "blocks.txt").read_text(encoding="ascii").splitlines()
        slots = {row.lower(): i for i, row in enumerate(blocks)}
    rows = Path(__file__).with_name("events.txt").read_text(encoding="ascii").splitlines()
    for line in rows[index::workers]:
        name, action, *spec, digest = line.split()
        save, target = before_event(data, scenes, sources, name, action, spec)
        (run / "SAVE/S_00@.DAT").write_bytes(save)
        events, last = actions[action]
        trace = replay(exe, run, key(2500, 0x1C) + events + frame(last))
        assert f"rb SCENA/{name}.JUN \n" in trace and f"frame {last} module 5 " in trace, line
        if host.coverage_dir and target:
            slot = slots[f"{modules[name]} 1373:{target}"]
            assert (run / "blocks.bin").read_bytes()[slot], line
        actual = hashlib.sha256((run / f"frame{last}.raw").read_bytes()).hexdigest()
        assert actual.startswith(digest), (line, actual)
    return len(rows[index::workers])

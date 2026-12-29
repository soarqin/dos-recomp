"""Exercise the publisher, resident drivers and CD opening."""

import hashlib
import re

from common.replay import directory, replay

from ..generate import package_assets


def key(t, scan, hold=90):
    return f"{t} k 0 0 {scan}\n{t + hold} k 0 0 {scan + 128}\n"


def frame(t):
    return f"{t} f 0 0 {t}\n"


def verify_frame(run, trace, t, module, expected):
    assert f"frame {t} module {module} " in trace, trace[-600:]
    digest = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
    assert digest == expected, (t, digest)


def prepare(game, work):
    run = directory(work, "ed1-")
    package_assets(game, run)
    return run


OPENING = frame(3000) + frame(16000) + key(16000, 0x1C) + frame(21000)


def opening(run, trace):
    assert "CD 20 tracks, 294026 sectors" in trace
    assert re.findall(r"^\d+ load (\d+)", trace, re.M)[:5] == list("01234")
    assert "CD play 17 at 222017 length 12014" in trace
    assert "CD play 14 at 175600 length 22141" in trace
    assert re.search(r"OPL 0 PCM [1-9]\d* peak [1-9]", trace)
    verify_frame(run, trace, 3000, 0, "386e01d49027f4538d611a6aef9fe2a7b7eca053449047f6ccda4a8f549ff8c0")
    verify_frame(run, trace, 16000, 4, "fb9162fb128d0cb5e30f4def9b856d6058ddce8c4f8ff3c2cc5f875869f81db1")


def check(exe, game, work):
    run = prepare(game, work)
    opening(run, replay(exe, run, OPENING))
    print("Verified ED1 publisher, main menu, CD music and sound effects")

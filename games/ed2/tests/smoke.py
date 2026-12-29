"""Check the publisher logo, CD and opening from a clean installation."""

import hashlib
import re

from common.replay import directory, replay

from ..generate import package_assets


def prepare(game, work):
    run = directory(work, "ed2-")
    package_assets(game, run)
    return run


def key(t, scan, duration=80):
    return f"{t} k 0 0 {scan}\n{t + duration} k 0 0 {scan + 128}\n"


def frame(t):
    return f"{t} f 0 0 {t}\n"


BOOT = frame(3000) + frame(16000) + key(16500, 0x1C) + frame(45000)


def check_frames(run, trace, expected):
    for t, digest in expected.items():
        assert f"frame {t} module " in trace
        actual = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert actual == digest, (t, actual)


def opening(run, trace):
    assert "CD 33 tracks, 267698 sectors" in trace
    assert re.findall(r"^\d+ load (\d+)", trace, re.M) == ["8", "0", "1", "2"]
    assert "CD play 33 at 261779 length 5919" in trace
    assert "CD play 31 at 197748 length 30602" in trace
    assert re.search(r"PCM [1-9]\d* peak [1-9]", trace)
    assert "overlay 4" in trace
    check_frames(run, trace, {
        3000: "386e01d49027f4538d611a6aef9fe2a7b7eca053449047f6ccda4a8f549ff8c0",
        16000: "98123cf2c709ca21f51d00f46a69293511e9f7cb836c789511dc74fbfbeeda93",
        45000: "a2b05fd7c6ce657b6b050bc8398cf973d73c9556fca941d0230b13bd1d7fa8cf",
    })


def check(exe, game, work):
    run = prepare(game, work)
    trace = replay(exe, run, BOOT)
    opening(run, trace)
    print("Verified ED2 publisher logo, title menu, CD playback and opening")

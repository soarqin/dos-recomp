"""Check DOS/4GW gameplay and compare the compiled blocks."""

from common import replay
from . import smoke
from .campaign import campaign
from .colonies import extended


def check(exe, game, work):
    run = smoke.check(exe, game, work)
    campaign(exe, run)
    extended(exe, run, work)
    if replay.coverage_dir:
        from . import paths

        return paths.check(exe, game, replay.coverage_dir)

"""Run independent campaign replays and compare the generated pages with x86."""

import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import replay
from common.dos import dos_file
from ..generate import package_assets
from . import campaign, paths, smoke


def check(exe, game, work):
    smoke.check(exe, game, work)
    frames = {}
    for line in Path(__file__).with_name("frames.txt").read_text(encoding="ascii").splitlines():
        name, tick, digest = line.split()
        frames.setdefault(name, {})[int(tick)] = digest
    cases = list(campaign.routes())

    def batch(group):
        run = replay.directory(work, "campaign-")
        package_assets(game, run)
        for name, actions, ticks in group:
            # Every launch gets the original profile, high scores and save slots.
            shutil.copytree(dos_file(game, "SAVE"), run / "SAVE", dirs_exist_ok=True)
            campaign.prepare(run, name)
            if sorted(frames[name]) != ticks:
                raise AssertionError(f"Incorrect frame inventory for {name}")
            smoke.play(exe, run, name, actions, frames[name])

    def career():
        run = replay.directory(work, "career-")
        package_assets(game, run, saves=True)
        for level in range(1, 13):
            if level == 12:
                # Use the original player preferences for the finale.
                shutil.copytree(dos_file(game, "SAVE"), run / "SAVE", dirs_exist_ok=True)
            name, actions = campaign.promotion(run, level)
            smoke.play(exe, run, name, actions, frames[name])

        for name, data, actions in campaign.later_hospitals(run):
            shutil.copytree(dos_file(game, "SAVE"), run / "SAVE", dirs_exist_ok=True)
            dos_file(run / "SAVE", "JIN.H99").write_bytes(data)
            smoke.play(exe, run, name, actions, frames[name])

    # Only the promotions share state. Each independent group runs in its own
    # directory with a private copy of the player's configuration and saves.
    with ThreadPoolExecutor(max_workers=4) as pool:
        progression = pool.submit(career)
        list(pool.map(batch, [cases[j::3] for j in range(3)]))
        progression.result()
    if replay.coverage_dir is not None:
        return paths.check(exe, game, replay.coverage_dir)

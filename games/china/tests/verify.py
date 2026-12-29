"""Create an original-format save, exit to DOS and reload in a new process."""

from concurrent.futures import ThreadPoolExecutor

from common import replay

from ..generate import package_assets
from . import campaign, smoke
from .smoke import click, frame, history


def check(exe, game, work):
    smoke.check(exe, game, work)
    run = replay.directory(work, "campaign-")
    package_assets(game, run)
    events = (history() + click(1700, 54, 12) + click(1920, 70, 38) + "2100 f\n"
              + click(2140, 311, 196) + click(2420, 450, 12) + click(2630, 125, 272)
              + click(3030, 320, 286) + "3600 q\n")
    trace = replay.replay(exe, run, events)
    if "exit 0 tick 3235" not in trace:
        raise AssertionError(trace)
    frame(run, 2100, "88a6f2a4d8b50d5e3133f4aa6a455bfcf114721a2df1e026c34b23ccb45c13ce")
    index = (run / "SAVE/SAVE.DAT").read_bytes()
    slot = run / "SAVE/SAVE-0.DAT"
    saved = slot.read_bytes()
    if len(index) != 250 or len(saved) != 333815 or index[22:25] != saved[1:4]:
        raise AssertionError("Slot zero date or length")
    if int.from_bytes(saved[1:3], "little", signed=True) != -2697:
        raise AssertionError("Unexpected starting year")
    trace = replay.replay(exe, run, campaign.settle() + "1990 f\n2010 q\n")
    if "exit 0 tick 2010" not in trace or slot.read_bytes() != saved:
        raise AssertionError(trace)
    frame(run, 1990, "67b87d648270e9c0c2de5ec3c96b79613ed0d303b6853a7a4c92d6235a3125a4")
    print("Verified save, exit to DOS, cold load and settlement at Youxiong")
    # Separate trees keep each prepared slot, index and replay independent.
    def scenario(test, *args):
        copy = replay.directory(work, test.__name__ + "-")
        package_assets(game, copy)
        (copy / "SAVE/SAVE.DAT").write_bytes(index)
        (copy / "SAVE/SAVE-0.DAT").write_bytes(saved)
        test(exe, copy, *args)
        print(f"Verified {test.__name__}", flush=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = [
            pool.submit(scenario, campaign.demonstration),
            pool.submit(scenario, campaign.diplomacy, saved),
            pool.submit(scenario, campaign.city),
            pool.submit(scenario, campaign.thresholds, saved),
            pool.submit(scenario, campaign.starts),
            pool.submit(scenario, campaign.emperor),
            pool.submit(scenario, campaign.frontier, saved),
            pool.submit(scenario, campaign.ending, saved, index),
            pool.submit(scenario, campaign.second_city_save),
            pool.submit(scenario, campaign.panels),
            pool.submit(scenario, campaign.commands),
        ]
        for result in results:
            result.result()
    if replay.coverage_dir:
        from . import paths

        return paths.check(exe, game, replay.coverage_dir)

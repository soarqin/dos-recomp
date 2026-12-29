"""Verify gameplay and compare every lifted block with its x86 source."""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import replay
from ..generate import package_assets
from . import calendar, campaign, menus, outcomes, smoke


def check(exe, game, work):
    office, _ = smoke.check(exe, game, work)
    slot = calendar.round_trip(exe, game, work, office)

    def prepare(label, data=None):
        run = replay.directory(work, label + "-")
        package_assets(game, run)
        if data is not None:
            (run / "game0.sav").write_bytes(data)
        return run

    def sector(n, expected):
        run = prepare(f"sector{n}", campaign.frontier(slot))
        replay.replay(exe, run, campaign.survey(n))
        digest = hashlib.sha256()
        for t in (4490, 5500, 5650, 5870):
            digest.update((run / f"frame{t}.bmp").read_bytes())
        if digest.hexdigest() != expected:
            raise AssertionError(f"Sector {n} deployment or scrolling differs")

    def objective():
        island = campaign.frontier(slot)
        island[0x2534] |= 1
        island[0x2535:0x2537] = bytes((0, 1))
        island[0x5144] = 59
        run = prepare("headquarters", island)
        campaign.headquarters(exe, run)
        evening("win", run)

    def evening(outcome, source):
        run = prepare(outcome, slot)
        (run / "quick.sav").write_bytes((source / "quick.sav").read_bytes())
        return outcomes.evening(exe, run, outcome)

    def tactical(test):
        run = prepare(test.__name__, slot)
        for name in ("quick.sav", "DAY.SAV", "OFFICE.SAV"):
            (run / name).write_bytes((quick / name).read_bytes())
        test(exe, run)

    quick = prepare("quick", slot)
    campaign.quick_save(exe, quick)
    records = Path(__file__).with_name("sectors.txt").read_text().splitlines()
    if len(records) != 58:
        raise AssertionError("Expected sectors 2 through 59")
    with ThreadPoolExecutor(max_workers=8) as pool:
        report = pool.submit(evening, "report", quick)
        jobs = [pool.submit(objective), pool.submit(evening, "loss", quick)]
        for test in (campaign.firefight, menus.inventory, menus.settings, menus.abandon, menus.overview):
            jobs.append(pool.submit(tactical, test))
        for test in (menus.candidates, menus.difficult, menus.panels, menus.unattended, menus.squad):
            jobs.append(pool.submit(test, exe, prepare(test.__name__)))
        for cash in (594, 595, 596):
            jobs.append(pool.submit(outcomes.payroll, exe, prepare(f"cash{cash}", slot), cash))
        for job in jobs:
            job.result()
        overnight = report.result()
        jobs = []
        for accept in (False, True):
            jobs.append(pool.submit(outcomes.guide, exe, prepare("guide", overnight), accept))
        print("Verified equipment, payroll, combat, debriefing and prepared endings", flush=True)
        jobs += [pool.submit(sector, n, digest) for n, digest in enumerate(records, 2)]
        for job in jobs:
            job.result()
    print("Verified deployment in all 60 sectors")
    if replay.coverage_dir is not None:
        from . import paths

        return paths.check(exe, game, replay.coverage_dir)

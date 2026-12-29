"""Exercise the Chinese menus, bundled cities, disasters and scenarios."""

from concurrent.futures import ThreadPoolExecutor

from common import replay

from . import campaign, smoke
from .smoke import click, key, load, menu, region, start
from ..generate import CITIES


BALANCES = ("301f8627a13cd6de5ae6ca0d", "3f00f779dd690a7e89c87c8d", "3bdaa50065e08fbc40fb3b1a",
            "2a14ac6f6e441f249a5a99cb", "8dddf2431ab75becf671ac9c")


def cases():
    # Leave the initial Maxis logo on screen without pressing Escape.
    yield "intro", "", 500, (184, 191, 264, 98, "f76c4f3e470e5a3e34f7f4ca")
    newspaper = "".join(key(1820 + i * 10, sc) for i, sc in enumerate((46, 23, 20, 21)))
    yield ("found", start(205) + newspaper + click(1880, 252, 254) + click(1920, 388, 271)
           + click(1960, 326, 293), 2305, (118, 119, 410, 42, "d0ff8632a2938aacfccba931"))
    yield "editor", start(238), 1900, (12, 47, 44, 267, "e2bcb03ab38b14bdc6ea6bcf")

    # Zoom, rotate and open the budget. MAXISLND crosses a year boundary
    # during this sequence and the game opens the budget automatically.
    for i, city in enumerate(CITIES):
        events = load(i) + "2080 f\n" + click(2150, 44, 231) + click(2320, 37, 209)
        yield city, events + click(2550, 46, 296), 2660, (162, 151, 64, 115, "28e52417439a526f095601a1")

    for i, (name, expected) in enumerate((
        ("Charleston", "9245e956dcc69ffbb189d286"),
        ("Dullsville", "6e6f5ae1a4d7b506e3fbdab2"),
        ("Flint", "6fb91b738cef89cb33b334bb"),
        ("Hollywood", "ab4b8a069664c2141fc07ff8"),
        ("Oakland", "dcf5e0480bb10956da73b8aa"),
    )):
        scroll = click(1700, 558, 388) if i == 4 else ""
        events = (start(272) + scroll + click(1800, 108, 149 + 69 * min(i, 3))
                  + click(1870, 210, 90) + key(2180, 28))
        yield name, events, 2900, (267, 113, 117, 14, expected)

    # The first incident opens a newspaper. The others have red alerts.
    for i, (name, expected) in enumerate((
        ("fire", "3fa4b03b4dbf6ca141ed6b66"), ("flood", "161b9e8594a5bc84d69d3b1a"),
        ("crash", "7ebb197b0e91d28611e0d07d"), ("tornado", "8c3accbfd4e9557bd8c90003"),
        ("earthquake", "fd08e02b8dd3f394f283d0d3"), ("monster", "03fca969185062ffa2847921"),
        ("storm", "ebd8e9bbe30bf0c154055065"), ("riot", "fa53b041d99b2c95c3a7d776"),
    )):
        area = (86, 63, 148, 15) if i else (106, 93, 388, 24)
        yield name, load(0) + menu(2130, 274, 24 + i * 16), 2480, (*area, expected)

    for name, x, y, expected in (
        ("residential", 22, 130, "cc2114ea3a05dd466c3928a1"),
        ("commercial", 46, 130, "7dfe5be57f87eb00194bb298"),
        ("industrial", 66, 130, "a299ac387cabb2028a984c63"),
        ("power", 24, 83, "79c47d86291fa608219e47ce"),
        ("pipes", 45, 84, "48b2c7f81dde05e9a84116c0"),
        ("clear", 23, 57, "89162f61ed661e68c983abc1"),
        ("trees", 45, 57, "7b999dd435f3f9cca774427a"),
    ):
        events = load(0) + click(2110, x, y) + click(2180, 304, 248)
        yield name, events, 2310, (87, 43, 148, 16, expected)

    for name, x, y, area in (
        ("map", 20, 258, (237, 210, 112, 8, "cd42f26b3bb0ea19725e0191")),
        ("graphs", 44, 258, (300, 340, 160, 48, "debad16b6dbc7c894a8ceb39")),
        ("population", 22, 279, (272, 330, 161, 30, "e1f90249ed3e582c02013977")),
        ("industry", 49, 279, (238, 220, 70, 83, "fc84b51156bd311d6ff833d3")),
    ):
        yield name, load(0) + click(2110, x, y) + click(2180, 304, 248), 2310, area

    yield from campaign.cases()


def check(exe, game, work):
    smoke.check(exe, game, work)

    def play(case):
        label, events, tick, area = case
        run = replay.directory(work, label + "-")
        smoke.prepare(game, run)
        special = campaign.prepare_fixture(run, label)
        log = replay.replay(exe, run, events + f"{tick} f\n{tick + 1} q\n", special=special)
        if f"exit 0 tick {tick + 1}" not in log:
            raise AssertionError(log)
        region(run, tick, *area)
        if label in CITIES:
            region(run, 2080, 256, 113, 186, 14, BALANCES[CITIES.index(label)])

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(play, cases()))
    print("Verified cities, budgets, scenarios, disasters, construction and information windows")
    if replay.coverage_dir:
        from . import paths

        return paths.check(exe, game, replay.coverage_dir)

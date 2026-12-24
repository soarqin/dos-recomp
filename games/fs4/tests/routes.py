"""Mouse routes starting at the sound prompt or at the load screen."""

from .smoke import TITLE, clicks, field


def advance(start, stop):
    return clicks(*[(t, 300, 190) for t in range(start, stop, 390)])


def menu_cases():
    yield "intro", clicks((800, 335, 190)), 148000
    yield "new", TITLE + clicks((10500, 310, 330), (12800, 378, 190)) + advance(16400, 155000), 156000
    yield "tracks", TITLE + clicks((10500, 300, 370), (11500, 300, 330),
                                   (14100, 130, 75), (16300, 130, 230), (19000, 140, 300),
                                   (21200, 340, 170), (23500, 300, 200, 2)), 23000
    yield "config", TITLE + clicks((10500, 300, 370), (11500, 300, 350),
                                   (13300, 300, 170), (14100, 333, 210),
                                   (17500, 320, 200, 2)), 16900
    yield "sound", clicks((800, 436, 190), (2400, 300, 170), (3000, 300, 210),
                          (3800, 300, 190, 2)), 5800


def actions(stage):
    panel = field() + clicks((21800, 350, 220, 2))
    unit = field() + clicks((21800, 321, 207))
    yield "turn", panel + clicks((23200, 395, 230), (24600, 400, 190)) + advance(26200, 69000), 69000
    for y in (250, 270, 290, 310):
        yield f"map{y}", panel + clicks((23200, 395, y), (25400, 300, 190)), 27000
    yield "options", panel + clicks((23200, 395, 330), (24100, 440, 330),
                                    (26600, 250, 130), (27400, 250, 170),
                                    (28200, 250, 210), (29000, 250, 250),
                                    (30100, 300, 200, 2)), 29600
    for y in (270 if stage == 1 else 250, 290, 310, 330, 350):
        name = "unit" if y < 290 else f"unit{y}"
        yield name, unit + clicks((22900, 480, y), (25100, 270, 190)), 26500

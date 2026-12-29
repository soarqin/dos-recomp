"""Mouse input for the Chinese edition and its three distinct saves."""

SAVES = {
    "SCHWA01.SAV": "af55916f2d2ba8fe2e840f40dc6b7935d4848f89a40e4bd3a744388320f66c91",
    "SCHWA04.SAV": "5a7dc6e7cfa1403910177b62c474b3ce796f23c692b3801becb72360b8114829",
    "SCHWA05.SAV": "c49fd58732dc92f34e00dd352f11aba6d797dd2a496f484a499eee154c92e868",
}


def click(t, x, y, button=1):
    return f"{t} m {x} {y} 0\n{t+80} m {x} {y} {button}\n{t+180} m {x} {y} 0\n"


START = click(8100, 320, 200, 2) + click(12000, 320, 200, 2)


def load(slot):
    return (START + click(23000, 412, 61) + click(24700, 425, 42 + slot * 20)
            + click(26400, 260, 193) + click(30500, 260, 190))


def system(t):
    return click(t, 411, 179, 2) + click(t + 1200, 414, 182)

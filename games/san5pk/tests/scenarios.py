"""Construct the last turn of a campaign from the freshly saved 196 scenario."""

import struct


def realm(record, held):
    """Keep Beihai independent for the 46-city control, or join all 47 cities."""
    assert held in (46, 47)
    data = bytearray(record)
    assert len(data) == 44334 and data[:5] == bytes((196, 0, 9, 1, 3))

    def city(n):
        return 0x3CF + n * 30

    def officer(n):
        # Relative to the officer's two-byte link to the next officer.
        return 0x1A95 + n * 31

    def ruler(n):
        return 0xEFE + n * 77

    def word(pos):
        return struct.unpack_from("<H", data, pos)[0]

    # Walk only serving officers. Leave the separate free and hidden lists intact.
    lists = {}
    seen = set()
    for i in range(1, 48):
        n = word(city(i))
        lists[i] = []
        while n != 0xFFFF:
            assert 0 < n < 246 and n not in seen
            seen.add(n)
            lists[i].append(n)
            assert data[officer(n) + 18] == i
            n = word(officer(n))

    # Every newly claimed city needs a governor. Keep the existing leaders
    # in Xiapi and Beihai, and station any surplus officers in Xuzhou.
    spare = [team.pop() for i, team in lists.items() if len(team) > 2 and i not in (16, 17, 18)]
    for team in lists.values():
        if not team:
            if not spare:
                donor = max(lists.values(), key=len)
                assert len(donor) > 1
                spare.append(donor.pop())
            team.append(spare.pop())
    lists[18].extend(spare)
    assert {n for team in lists.values() for n in team} == seen
    order = [17, 18] + [i for i in range(1, 48) if i not in (16, 17, 18)] + [16]
    leaders = {2: 203}
    if held == 46:
        leaders[4] = 167
    for n, i in enumerate(order):
        owner = 2 if n < held else 4
        prev = order[n - 1] if n and n != held else 0
        nxt = order[n + 1] if n < 46 and n + 1 != held else 255
        struct.pack_into("<BBB", data, city(i) + 18, prev, nxt, owner)
        struct.pack_into("<H", data, city(i), lists[i][0])
        for j, member in enumerate(lists[i]):
            pos = officer(member)
            data[pos + 18] = i
            data[pos + 19] = owner
            if data[pos + 20] & 63 == 59 and member not in leaders.values():
                data[pos + 20] = (data[pos + 20] & 192) | 1
            link = lists[i][j + 1] if j + 1 < len(lists[i]) else 0xFFFF
            struct.pack_into("<H", data, pos, link)

    # Use an unused scenario slot as the template for eliminated rulers.
    for i in range(1, 18):
        if i not in leaders:
            data[ruler(i):ruler(i + 1)] = data[ruler(18):ruler(19)]
    data[27:44] = bytes(leaders).ljust(17, b"\xff")
    data[26] = 0
    return data

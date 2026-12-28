"""Additional menu branches, prepared July saves and longer battles."""

from struct import pack_into


# Enter is /, Space is _, and Esc is x. Pauses allow for page changes.
OPTIONS = {
    "6/1/12/2/": "09699b26dad1a20b5a5707a8e35206c0f1617634f0312da40bd93b8f2fb4e336",
    "5/1/3/300/y1/300/": "e328d237b404bfc5175874eb4ea73d5b286e2b704bc2f39af35f733ba53a174a",
    "12/2/1/300/": "88d027c606f2d3c1a9a649b73486e58f70f663f75e70e826bc9de413f6f75b93",
    "5/2/4/1/0/": "90995cb6ea95900937d98e617dfe6284428c69b4ecb8c0fecb4902d9ea29bd02",
    "5/1/2/300/y1/300/": "e328d237b404bfc5175874eb4ea73d5b286e2b704bc2f39af35f733ba53a174a",
    "5/1/4/300/y1/300/": "e328d237b404bfc5175874eb4ea73d5b286e2b704bc2f39af35f733ba53a174a",
    "5/2/2/2/0/": "c7bc54ec8523aacc02ff41bf165b4f93e6681e6930cdae4e80420525d14a0680",
    "6/2/ +800 _ +500 /": "b7f26a131bc1ed06cfb25507953392d498cd6eb284dcd6a3a47c88f9dc64c942",
    "6/3/ +800 _ +500 /": "efdad90901ba6fd9f5fe7911d886ef02e9091f86e87e2bbdb3a17599440d2bb0",
    "9/1/5000/9/3/1200/": "3cafea256b27c07c34fb69547b7edf4f0663aebd53b8e4b2781343d28c44b0d4",
    "8/1/26/": "58680841082310c71755a09717ac3786d5359bf85b921b2310e1a7e646763bbf",
    "12/1/3/300/": "777725e0658541574fb88f88d269fdd53e6c825815d805f17b90f1ae4ff21ed4",
    "12/2/5/300/": "0c05109e1ee229506924198564667f0354274c45d3ba74902f5a9b605296b481",
    "12/1/2/300/": "777725e0658541574fb88f88d269fdd53e6c825815d805f17b90f1ae4ff21ed4",
    "12/2/2/300/": "0c05109e1ee229506924198564667f0354274c45d3ba74902f5a9b605296b481",
    "12/2/4/300/": "0c05109e1ee229506924198564667f0354274c45d3ba74902f5a9b605296b481",
    "2/16/1/2/0/100/100/100/100/100/100/": "1c8a417e0edc0bd81e38248910b9e9299eb80b7a207e260798c960c6e0f5e80e",
    "15/2/1/n": "59f1f8861d1d853fed49b941fe95f468ef845bcc1d5bc436f4a9144cea6f836b",
    "15/5/y5/y": "75e9a977e1fe180750139b5f18395a95bb89bb5b3ddf4701ced7b47f89e003e2",
    "6/1/35/2/": "faf5f7a518f27b3b828476c8975b26a3d522b2672b93ddaa8b0daf60445861f4",
    "5/2/1/1/0/": "53eface5b78106c92aeb3351af60b5a92acc18759092cf801b0f5e1f372a18f5",
    "6/4/___": "e21f51cb50d3f20915fdd6a3dce275e4ce5c63d2ee61adb4685f9dae71578171",
    "2/22/2/0/500/500/500/500/0/0/": "045f80b6ca27c336e85d97186a2ca235c523b949ddeb2021ca870f261c5cd57e",
    "6/1/18/1/": "24d838de8e6741fce937463b8ef77eff6193169705110b9c6bed33c75111c98a",
}

# Chapter, player count, leader choices, AI and difficulty choices.
STARTS = {
    "1/ 2/ 0/1/ 236/": "2a422e16d8071d116780ff3b81505fa8302e61d86263fbda308e16ed47f5f6e2",
    "1/ 1/ 7/ 146/": "4797879a60779d2b3850b68b4b626b77471b9e8ca5e3b919f78aa0b31b2a817c",
    "1/ 1/ 9/ 237/": "088e3ca4758a579b53029e71212d3b1bcd1a2adcf871c70e9a030cd5d5868c6b",
    "2/ 1/ 1/ 147/": "bf4cccb476da413b8e080e3caa4d8baca4acaec442ad2670fd99faa398b32362",
    "1/ 1/ 4/ 247/": "5e48a61b6727e6afc734d54fc9d529421bf7e0a67273fbc6561b74980ae17378",
    "1/ 1/ 5/ 146/": "3b7f704bcd577e4c92a4f278fdd8911df15c958ff3b819981bee1daabf1436ef",
}

# Select one field in the July DT1 at a time. Henan is the nineteenth
# 37-byte province record after the four-byte calendar.
FIELDS = {
    "month": (2, "B", "13/y"),
    "gold": (4 + 18 * 37, "H", "7/2/2/1/"),
    "food": (6 + 18 * 37, "H", "13/y"),
    "ai": (0x3910, "B", "13/y"),
    "credit": (0x3912, "B", "9/1/2000/"),
}
VARIANTS = {
    ("month", 1): "b417a47319617994f1aa5aedd3fb628197a0e0c40e7bfd5e49ab4ec3a2647c5c",
    ("month", 2): "79f9f4b8d4842635901fd0e649c83905f7f2785493ec0c8a43ba4e82f6e4fda7",
    ("month", 3): "6d94ab189a925f43ae68d39e575fae3e36b8f05f82edc000d2e67ea4480a1edc",
    ("month", 5): "6239a40fb8d0897471da4df93b5193506c52594a001a159f36a8bbd0247f9697",
    ("month", 6): "4dfbe2766b9637c58651f19943bfddce88b52423ae26e0cd6a94e78b873c2491",
    ("month", 12): "4a56bcf6b4dd317e9ea70015738598e942ad3ce9dd53003a27290e2a0293a40b",
    ("ai", 0): "b4c04396bc67a5c95f2f549ee831ba42d596d3a92e5ab10518ba0c598406116f",
    ("gold", 0): "3e6e61a9447bc9207aeff109f683081288be4a95f9d4dc637adc523370fb5cb5",
    ("food", 99): "f3fea504385747d91511d2584e5732177642c88afca8a4719fe6f5add6f3e5f1",
    ("food", 100): "f3fea504385747d91511d2584e5732177642c88afca8a4719fe6f5add6f3e5f1",
    ("food", 101): "66e9c227c3c32292ac1c7e85f7f6c943fd8cb38795fb4d7102b946d9705e954f",
    ("food", 0): "eecb4276e9124d7982c65880a9133cd57ba0b96058143cadc93ae19b8c0088a6",
    ("credit", 0): "3cafea256b27c07c34fb69547b7edf4f0663aebd53b8e4b2781343d28c44b0d4",
}


def prepare(run, field, value):
    path = run / "SAVE(1).DT1"
    data = bytearray(path.read_bytes())
    if len(data) != 14683 or data[:4] != bytes((15, 0, 7, 1)):
        raise ValueError("Expected the original July save in slot 1")
    offset, fmt, _ = FIELDS[field]
    pack_into("<" + fmt, data, offset, value)
    path.write_bytes(data)


def routes(first, type_at):
    for sequence, digest in OPTIONS.items():
        t = 28000
        keys = first.copy()
        for part in sequence.split():
            if part.startswith("+"):
                t += int(part)
            else:
                keys += type_at(t, part)
                t += 200 * len(part)
        yield "orders", keys, t + 2200, digest

    for sequence, digest in STARTS.items():
        keys = type_at(8500, "1/") + type_at(13400, "1/") + type_at(16000, "1/")
        for t, part in zip((9300, 10200, 11000, 11900), sequence.split(), strict=True):
            keys += type_at(t, part)
        yield "leader", keys, 50000, digest

    for (field, value), digest in VARIANTS.items():
        yield field, first + type_at(28000, FIELDS[field][2]), 35500, digest, value

    def repeat(start, order, count, pause):
        interval = len(order) * 200 + pause
        return [key for i in range(count) for key in type_at(start + i * interval, order)]

    for order, count, pause, end, digest in (
        ("14/y", 23, 3100, 180000, "d7009dbde9453e5b766bec6779ff8303044a057fdc4b55d5e603927206209186"),
        ("13/y4/y14/y", 23, 3100, 180000, "ef9fa6e3054fceb93d7d05309167eaa51c609b846332fb4480c3d1071d621833"),
        ("11/1/22/y", 23, 3100, 180000, "a378c6894351bab9f0bae4bf2ef7d158157e7c62b3760c99c30185177e952494"),
        ("11/2/18/", 23, 3100, 180000, "84d89593e2c2cfb941a942cb01ae80c5c9bc0e6e6e444543787dca451bf8ccf4"),
        ("13/y", 15, 2000, 120000, "5f5a8d675098d91dc194b53bb4a1ef4540f5f07806e258e7a837bb9e3ceee6b2"),
        ("9/1/1500/", 15, 2000, 120000, "cf4ef2ba3f57ffe1acbb073a0ba3087a89e85d42ad39270d4bda2312a3643304"),
        ("15/7/yx", 15, 2000, 120000, "b9e6eb24e4979de58c00beb136d4a1406d57c3d26f2b112a3e50977462b621d3"),
    ):
        yield "months", first + repeat(28000, order, count, pause), end, digest

    # Deploy in the same place with two different levels of supplies.
    deploy = "3" * 12 + "2" * 4 + "0y"
    advance = "1/4440y2/0y"
    low = first + type_at(28000, "2/18/2/0/100/100/100/100/100/100/")
    low += type_at(37500, deploy) + repeat(46000, advance, 8, 4200)
    low += type_at(125000, "19/19/19/")
    yield "withdraw", low, 141800, "fe96563e445f46255ce9c775bd4aa5668481c94aa931630e66eab699434c3271"
    high = first + type_at(28000, "2/18/2/0/500/5000/5000/3000/100/100/")
    high += type_at(40000, deploy) + repeat(48000, advance, 12, 4700)
    yield "battle", high, 155000, "60871ad86a3e37bb07ad395d88b90213d514a200d57cc156d1e0e58778c7aff6"

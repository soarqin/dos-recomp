"""Campaign and battle inputs for the supplied July saves."""

from concurrent.futures import ThreadPoolExecutor

from common import replay
from . import extended, smoke

# The slash represents Enter, underscore represents Space. The first number
# selects one of WAR's fifteen orders. Subsequent inputs answer the prompts.
SCANS = {c: i + 2 for i, c in enumerate("1234567890")}
SCANS.update({"x": 1, "/": 28, "_": 57, "y": 21, "n": 49})
ORDERS = {
    "march": ("1/1/26/2/0/200/300/200/0/0/0/", "6bda31662b9f8ff52719f05eb59545968a1e9756b7ec6e4df6c1618aeeba739c"),
    "transferAll": ("1/2/26/2/", "43e1450b5a20ae0e5e80c62314955e0c2c6ae65b103558bf24fbeddd649375a6"),
    "attack": ("2/18/2/0/100/100/100/100/100/100/", "22b61783db6ed59ce86d66754f910797ed8f93f2ec310e8df8f9dbfbf94fdda5"),
    "resupply": ("3/26/100/100/100/100/100/100/", "2cff2852af5011f537a9953e9504e82f211304de52e2dedee4140b379c7d364f"),
    "tax": ("4/y", "33291a3d559ff2fd55de784454ae59ee609a9a06392f934643e953ec8a675451"),
    "recruitFull": ("5/1/1/1500/y1/6500/", "b7db7e735540c1e9bbcb55a7bf2ab969f3bf54229f80e2fa9658ac8725ca2a65"),
    "reorganize": ("5/2/3/", "dd11b9703372fb6c390066ce2f957359ce19dcb68492893c181be6e587aa99b6"),
    "provinces": ("6/2/", "8fff08bf4a83571c9efadf27ec738339ef4ddfc57547828bdd1dabf729cff6ac"),
    "officers": ("6/3/", "f8750f0f5614b4a3f8b1c56ebf2786776c3bb5c79123da02dfea87618c73daaf"),
    "gazetteer": ("6/4/_", "e21f51cb50d3f20915fdd6a3dce275e4ce5c63d2ee61adb4685f9dae71578171"),
    "farmland": ("7/1/1/", "a1341fc885ba981802a4ed1a43310fb6a3d9ce9a835746a4821bcd6f21f82a1d"),
    "build": ("7/2/2/1/", "222128104a1cdec088499c85bfcf58d47998e325216820594d0d4578ac83a861"),
    "mine": ("7/3/1/", "0fc2a69d7475aa96aaba11eba7e855da224d6134ce07340f5162b6a242df3911"),
    "allocate": ("8/2/1/20/2/10/3/20/4/50/", "0d98db41c8391203df383f36051f0c9fc3bb9cd3d1f5e68593e459915e20e3b4"),
    "loan": ("9/1/5000/", "cd22c9ef8e1fe2709e654b7cd870d47c6ec163aade601424baefb37aec9e3480"),
    "loanLimit": ("9/1/5001/", "49058d0740b2c6af0de6054f0fa306431befacf53b8e054743940d0b62178c80"),
    "loanZero": ("9/1/0/", "3cafea256b27c07c34fb69547b7edf4f0663aebd53b8e4b2781343d28c44b0d4"),
    "aid": ("9/2/y", "cd22c9ef8e1fe2709e654b7cd870d47c6ec163aade601424baefb37aec9e3480"),
    "ceasefire": ("10/22/", "b9e6eb24e4979de58c00beb136d4a1406d57c3d26f2b112a3e50977462b621d3"),
    "guerrillas": ("11/1/22/y", "429ad780be946d7839b6201cd203525828076ac65dd508b4b201cdf5be6678d7"),
    "students": ("11/2/22/", "e3a499dc91f07f8271534d06a852d8dab2ed9606698eb6fa642dce115b5ff02d"),
    "buy": ("12/1/1/100/", "1d9708635c232c4263c6db7222e89ed8e35abab6a717d1f0e6144aa4aef70e19"),
    "sell": ("12/2/3/100/", "0c05109e1ee229506924198564667f0354274c45d3ba74902f5a9b605296b481"),
    "arms": ("12/3/1/5/y", "bd05603843a9adea6f375c8034ea67987bfaab5f38e3bd18974391dfb2e7772b"),
    "training": ("13/y", "cd22c9ef8e1fe2709e654b7cd870d47c6ec163aade601424baefb37aec9e3480"),
    "trainingNo": ("13/n", "b9e6eb24e4979de58c00beb136d4a1406d57c3d26f2b112a3e50977462b621d3"),
    "relief": ("14/y", "034c4de649077f69354be75899d74724bdfd170181d3c3cc2c7cc6ad8ff0015c"),
    "music": ("15/5/y", "4dd7599c527fbc8324d83bf6801c8ce65724830dec7735bcd5c9a4077d190844"),
    "news": ("15/6/1/", "75e9a977e1fe180750139b5f18395a95bb89bb5b3ddf4701ced7b47f89e003e2"),
    "observe": ("15/7/y", "7ee1461e575b38d5a227c36e0d392cd2bf387b1f46a682227391e19350ecd040"),
    "effects": ("15/3/y4/y", "eed303532c11c36910257252df20c83ca7f08df450e9ff0aae13f13de4fc8d8e"),
    "load": ("15/2/2/y", "5cb75782ea0c92f80161765d1ef6dfb8040bca4f33431c76465a03466c21faa2"),
    "cancel": ("15/8/n", "59f1f8861d1d853fed49b941fe95f468ef845bcc1d5bc436f4a9144cea6f836b"),
}
STARTS = {
    1: "2a422e16d8071d116780ff3b81505fa8302e61d86263fbda308e16ed47f5f6e2",
    2: "60bab16e0b7728590dc30bc42e19b9d52029494a2732d23e702bf73312e49219",
    3: "eb1f36e3a53a8941105170ac76dacb60a75b5f6565a9fc55eb717c527e7e3a96",
}
# The second save opens in the commander's home province. This enables
# negotiations and delegation that are unavailable to the first governor.
SECOND = {
    "8/1/2/": "498adf766e0028a848c9b6efbb06a174ab55e926927f58c12bf3a6deb55f820c",
    "10/18/": "7ec91d2faa7f805225c2f0654ec0efe98c6b4a4f172bda0cb138c58b2598ab8e",
    "9/2/y": "d9379a7e744b8258232e7024ea6010bf7d9b1661efbdea5f64ac571fbf628914",
    "2/3/1/0/100/100/100/100/100/100/": "03254c2dca14ccff20f8908b9a90c072c62342f7064e100e467c0ea3f8f0736b",
    "10/1/": "7ec91d2faa7f805225c2f0654ec0efe98c6b4a4f172bda0cb138c58b2598ab8e",
    "12/3/1/5/": "15942337ea1c2c7517c8e8858e6facb03e99478509984ccc23b4b4a65d14d8c2",
    "10/14/": "99e08c375dcbf1b28f0075c9a5f0f0df9b7e7f1e2f4ecec2db2df6d72fd53f56",
    "8/1/1/": "2be03af699e05bbb91da27eecf49cd325fa83a3bed2b731ca7ee95eb1f2f9ac2",
    "5/1/1/50/y": "315d56a684f15e05e8e175dc0e0f7d98753b82a5a4ac61a1dbb703d97e16fb65",
    "11/1/18/y": "9ee36171cc36305c6ab6d5c76c8803c642b655524c81e5aae57e8bc21be85cbe",
    "15/5/y": "1b4678206cc5755692f637f3f8088f40cd6fa97461c2cf9522efb83f3470e807",
    "9/2/n": "87695e6f3e9114214847720df5a5593e28735a07427fb581c861ac379115f3f6",
}
BATTLE = {
    "1/4440y2/0y": "c27b6dc831671aa3df8c7e4b1690da98c613b9913f7e236721296b5eec47c971",
    "3/1/y": "a8f07023979fb59ddfedc8228fec7f9562a8fb476712976e8ab8191cba883697",
    "5/1/": "f19d0b0cc93dc02635ca499fc9202de57800bc5bb24053c1ac4dce034cff3109",
    "2/0/": "a8f07023979fb59ddfedc8228fec7f9562a8fb476712976e8ab8191cba883697",
}
ENDINGS = {
    1: "d44a196b1faa4fb06ae69a874906b91ba4faae8d0928b9d51e978ffa9bf64732",
    2: "cc92c45b6459e64508140b1088a5aa10d038fa1f3e5e0e94cf5ba7b7e6ecc01b",
    32: "fd5ac57168409dd618304730607914ce034c85ac4f412c7b971e88a6164f164c",
    64: "da204f06310b749d5e1a5fb9abe0ed853456b2d9b61c6b65625de9999ea92408",
}


def type_at(t, sequence):
    return [(t + 200 * i, SCANS[key]) for i, key in enumerate(sequence)]


def routes():
    for chapter, digest in STARTS.items():
        start = (type_at(8500, "1/") + type_at(9300, f"{chapter}/") +
                 type_at(10200, "1/") + type_at(11000, "0/") +
                 type_at(11900, "135/") + type_at(13400, "1/") + type_at(16000, "1/"))
        yield f"chapter-{chapter}", start, 33000, digest
    choose = type_at(8500, "2/")
    answer = type_at(11600, "1/")
    second = choose + type_at(9700, "2/") + answer
    yield "slot-2", second, 28000, "9002490986d882d8d6647022e3884611b83910a90e666f44a48e19b98665e138"
    for order, digest in SECOND.items():
        yield "govern", second + type_at(28000, order), 29900 + 200 * len(order), digest
    first = choose + type_at(9700, "1/") + answer
    for name, (order, digest) in ORDERS.items():
        yield name, first + type_at(28000, order), 30000 + 200 * len(order), digest

    yield from extended.routes(first, type_at)

    # Send one officer from Henan to Shaanxi and deploy at column 12, row 10.
    attack = first + type_at(28000, ORDERS["attack"][0])
    deploy = type_at(37500, "3" * 12 + "2" * 4 + "0y")
    for order, digest in BATTLE.items():
        yield "battle", attack + deploy + type_at(46000, order), 47000 + 200 * len(order), digest


def check(exe, game, work):
    def run_case(case):
        name, keys, t, digest, *values = case
        run = smoke.fresh(game, work, name)
        if values:
            extended.prepare(run, name, values[0])
        smoke.play(exe, run, keys, {t: digest})

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(run_case, routes()))

    smoke.play(exe, smoke.fresh(game, work, "title"), [], {
        90000: "db8871770d18170b74b77c5302ead362b4ce0d20721a203830cb68923acff945",
    }, skip_title=False)

    if replay.coverage_dir is not None:
        # Use the post-campaign flags only for direct entries. A normal exit
        # still goes through SR and GRTE with the flags written by WAR.
        for flag, digest in ENDINGS.items():
            run = smoke.fresh(game, work, "ending")
            (run / "CONFIG.DAT").write_bytes(bytes((flag, 1)))
            sr = flag >= 32
            keys = [(t, 28) for t in range(3000, 8000 if sr else 90000, 2000)]
            trace = smoke.play(exe, run, keys, {3000 if sr else 9000: digest}, entry=3 if sr else 4)
            if "exit 4 " not in trace:
                raise AssertionError(f"Ending {flag} did not finish")

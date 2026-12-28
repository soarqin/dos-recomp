"""DOS loaders, opening dialogue, ship navigation and tactical saves."""

import re
import struct

from . import reference, smoke
from .smoke import CABIN, MENU, TACTICAL, digest, load, play, prepare


def opening(exe, game, work):
    run = prepare(game, work)
    advance = [(t, 316, 360) for t in range(31500, 209000, 630)]
    trace = play(exe, run, MENU + [(16000, 293, 294)] + advance, {
        32000: "fba8b801a3670aa2166fe1165fdbcd3ca189c681cc5a35345d9347eb534c7fde",
        55000: "e991eaafc9a9f350b1523eb1078c8cb39c7d3b40092fbd3c8ea38cbf8e61c1d2",
        210000: "3c4a9e08fdccfbfea69228794f17dd2da9de24c7ff501d8df115389d536777ea",
    })
    assert "rb macvoc.MVO" in trace and re.search(r"PCM [1-9]\d+ peak", trace)


def ship(exe, game, work):
    run = prepare(game, work, 0)
    path = run / "MACROSS0.SAV"
    if not path.exists() or digest(path) != CABIN:
        return
    walk = [(19500, 480, 170, 2), (20700, 480, 192), (22100, 490, 207)]
    hangar = [(25000, 480, 223), (28500, 480, 192), (31500, 480, 175), (34400, 480, 175)]
    play(exe, run, load(0) + walk + hangar, {
        21500: "1d263d068229212bf26809830ec4998a93ebb2a910a7ae2422f6045cc0469b74",
        24000: "08db44fd38f4d1d47328f71cf2574435881000008dd5c16ebc43a9a4e7ddc651",
        36000: "e0f4ceb99e38469dd03d7883422e7080529323093acf54dfeb00a520528c4448",
    })

    bridge = [(24300, 480, 207), (27000, 480, 175), (30500, 480, 175)]
    play(exe, run, load(0) + walk + bridge, {
        32500: "8066e5397a8f1f09c4f0ece318c180dea2908562c8b886a268e5628d7e09ad6e",
    })

    # The last S12_ARMY entry is the same save command as chapter one.
    # Load the matching cabin continuation, then visit the arcade on page two.
    save = bytearray(path.read_bytes())
    army = (run / "S12_ARMY.BIN").read_bytes()
    offset = struct.unpack_from("<H", army, 18)[0]
    assert army[offset:offset + 13] == (run / "S01_ARMY.BIN").read_bytes()[999:1012]
    struct.pack_into("<H", save, 2, 12)
    struct.pack_into("<HH", save, 0x210, 0x45, offset + 1)
    (run / "MACROSS7.SAV").write_bytes(save)
    arcade = [(19500, 480, 170, 2), (20700, 480, 192), (22100, 490, 207),
              (24300, 480, 192), (27100, 480, 268), (29300, 480, 207),
              (31500, 480, 175), (33500, 480, 175)]
    trace = play(exe, run, load(7) + arcade, {
        25800: "194e0f74349e9d6b5c3f9361ddff7a6da99a88cfff1975178366703c01053432",
        39000: "3894373ccbb1af47e4ff9be98fa8cdd57157b8336b04bd231e0e125ec9d91a91",
    })
    assert "rb s12_army.bin" in trace and "rb s12_adv.bin" in trace


def tactical(exe, game, work):
    run = prepare(game, work, 1)
    path = run / "MACROSS1.SAV"
    if not path.exists() or digest(path) != TACTICAL:
        print("Skipping supplied tactical save (missing or changed)")
        return

    # Launch Skull Squadron, choose a hex and save before the enemy turn.
    deploy = [(24000, 343, 342), (28000, 45, 155), (29700, 213, 145), (31000, 480, 320)]
    save = [(34000, 440, 341), (35000, 342, 341), (36500, 202, 340),
            (38000, 210, 182), (39300, 480, 320)]
    play(exe, run, load(1) + deploy + save, {
        23500: "b9cf3c8713f3cdb8bb9eb08794fac12da1660f923c476a32929e54da35237e87",
        40400: "33fa51a12c76a5d5f32a6c4bbae5da484effb68991ee8f41cfaf74a546eb4707",
    })
    assert digest(run / "MACROSS3.SAV") == "2732d023174358595629bbfd0d8738d530eae7b117449b6be06ea60f683ef471"

    end_turn = [(24000, 438, 340), (25000, 438, 340), (26000, 480, 321)]
    dialogue = [(t, 260, 90) for t in range(69000, 81600, 780)]
    save_again = [(83500, 440, 341), (84500, 342, 341), (85500, 202, 340),
                  (86500, 210, 198), (87500, 480, 320)]
    trace = play(exe, run, load(3) + end_turn + dialogue + save_again, {
        53000: "c6818fbde7ccafa10f284cc147beb342235af38a98029b1e2ace3c6d343952f9",
        82000: "8c6bb78404adf35ae0f31ee070ac7a08e785f825c8e0160d28c5c9b6e438f645",
        88600: "28d895a6a965d46a5367056696b48f2d2f669b2620abc0657c2bedde2e4a4b3e",
    })
    assert "rb battle.ozm" in trace and "rb macvoc.MVO" in trace
    assert digest(run / "MACROSS4.SAV") == "a01a7b72ec54ecea6fc2d8083c38c2cd47eb1a0d209e5dbfa55a5fa6762fe24f"

    # Same turn-two state, different attack commands.
    move = [(24000, 211, 142), (25000, 200, 343), (26000, 236, 132),
            (27000, 470, 320), (29000, 246, 345)]
    missile = [(30000, 199, 344), (31000, 161, 205), (32000, 247, 125), (33000, 470, 320)]
    play(exe, run, load(4) + move + missile, {
        37000: "1b7e1a057ced29cfdd73c757ebe1a0b51445fd85847b49e615d6dbdc5ffb1f0b",
        43300: "2f5a45e8e28f8307fcefdf206860e352a801a4f7f9675092812ff656df6b01a0",
    })
    combat = [(30000, 246, 345), (31000, 247, 125), (33000, 470, 320),
              (43000, 378, 157), (44500, 438, 343), (45500, 470, 320)]
    # The enemy moves first. Select three fighters on turn two, shoot,
    # cancel a move, and change from fighter to battroid mode.
    select = [(171000, 350, 256), (174000, 191, 145), (176000, 348, 159)]
    fighters = [(178000, 246, 343), (179000, 199, 205), (180000, 319, 144),
                (181000, 467, 320), (195000, 198, 342), (196000, 320, 176),
                (197000, 478, 318), (198000, 321, 190, 2), (199000, 296, 345),
                (200000, 304, 265), (201000, 298, 344), (202000, 471, 319)]
    turn_two = load(4) + move + combat + select
    play(exe, run, turn_two + fighters, {
        58000: "c0cd0506cb19cd3fad30b300a03720591c3545712e5143f8976503e9a85acd12",
        71500: "590f3a7290c612edb8675186502932a01680489324130751c67781665658a599",
        183000: "d54a03b1e9ea290b58168b3f693b29d9ad40555d87c673b49a22c05cc5f7d1f3",
        200600: "9f90d3a222a83dc6c0c2bdd5ef0285aa998ec0a99d0acd02bc206484a667d908",
        204000: "10435702bb3bba1ca02b1ccf433d999efa223208ea04ad7914bcf17e4c79a251",
    })
    # Accept a move instead. The fighter's remaining movement falls from 5 to 4.
    accept = [(178000, 200, 342), (179000, 352, 160), (179500, 478, 319),
              (180500, 320, 176), (181000, 478, 319)]
    play(exe, run, turn_two + accept, {
        181500: "37d97a0be83c990298caedfa1874da6c77b468ae24817642b1a725fe399f3d8d",
    })

    formation = [(24000, 213, 142), (25100, 296, 343), (27000, 184, 148),
                 (28000, 470, 320), (30600, 438, 343), (31700, 299, 342)]
    play(exe, run, load(4) + formation, {
        33000: "aade683dc7b209d1a465549203804253acabe49bd8467fe6014ef47ce0080015",
    })
    pilot = [(24000, 440, 340), (25000, 196, 342), (28000, 247, 342), (31000, 292, 342)]
    play(exe, run, load(1) + pilot, {
        32700: "46d50d4b7ed465663506d77c548cd45c9e996b9322268a3550ca5260d4262250",
    })
    # Fast display uses a separate text roster. Choose the fighter column,
    # return through both lists, then open the fast deployment menu.
    roster = [(24000, 440, 340), (25000, 296, 342), (26000, 245, 342),
              (27000, 440, 340), (28000, 196, 342), (30500, 213, 176),
              (32000, 202, 150), (35000, 260, 310), (36500, 204, 152, 2),
              (37800, 211, 178, 2), (39100, 340, 343), (41200, 235, 175)]
    play(exe, run, load(1) + roster, {
        33300: "666e2a16c0a79054bf25baa569b12fc45d0219de5ad4e0535354e4c4acb0cf52",
        42700: "eb5b82d8c6889b70e27b345ecf43dca6b0d06f0f63f07643ae39d2a432866e01",
    })
    refit = [(24000, 389, 342), (29000, 50, 157), (32000, 195, 342), (35000, 245, 342)]
    play(exe, run, load(1) + refit, {
        33100: "0570d1bdd61fec13bafabdbc9f79e4e0fd3b53286fa680801136bb1fa462df41",
        36500: "ea7d02fce878a445d7b4d77a22a1b038770ed8da54b2a608e4d33823c0974a82",
    })
    options = [(24000, 440, 340), (25000, 247, 342), (26200, 243, 344),
               (27200, 438, 342), (28200, 247, 342), (29200, 198, 344),
               (30300, 438, 342), (31300, 295, 344), (32300, 247, 343),
               (35000, 438, 342), (36000, 340, 343), (37000, 440, 345), (38000, 478, 320)]
    play(exe, run, load(1) + options, {
        43000: "e8194e6b282b766e9be7fc6e3f4e94a81d9b4ddc7edac7a6bf670d39057b29e2",
    })


def scripts(exe, game, work):
    run = prepare(game, work, 0)
    path = run / "MACROSS0.SAV"
    if not path.exists() or digest(path) != CABIN:
        return
    # The cabin record is a script resume. Two words at 0210h hold the
    # FILE.DEF index and bytecode position. Both direct resumes are special.
    save = bytearray(path.read_bytes())
    struct.pack_into("<HH", save, 0x210, 0x1A, 4521)
    (run / "MACROSS5.SAV").write_bytes(save)
    factory = [(25000, 245, 342), (27000, 240, 343), (28500, 312, 232), (29500, 460, 231),
               (30500, 470, 320), (33300, 296, 342), (35700, 199, 342), (37200, 340, 204),
               (38500, 440, 315), (39500, 469, 323), (41000, 342, 343), (42500, 472, 320)]
    play(exe, run, load(5) + factory, {
        38000: "a0ac4087892f30943cd2b6d5f66a045a58013084ee385f7210dc6d26c65ee7d5",
        40700: "cb5f8357a44afa88b136162f9aa25a481f16453a14cf6915c6416b71fe0dde69",
        52000: "18adf9153f5ca29d95e09cf9b12de0bf757c55262a4705d8b64e57f09ba82b2e",
    }, special=True)

    struct.pack_into("<H", save, 2, 13)
    struct.pack_into("<HH", save, 0x210, 0x4E, 2)
    (run / "MACROSS6.SAV").write_bytes(save)
    trace = play(exe, run, load(6), {
        43000: "10e1ea82c6423f998064aabe99f35683b9c30848cb8d53b2a24e024e26b69617",
        151000: "6c25144e38f7981ceca484dd873e10fc16fc2c256851a73c3528fc4fe7297ced",
        280000: "26579f32d952f56ac21351fda185629a7790b8018c96386ad4250a9a7d2cb26f",
    }, special=True)
    assert "rb GRL-END8.OZM" in trace


def check(exe, game, work):
    reference.check(game)
    smoke.check(exe, game, work)
    opening(exe, game, work)
    ship(exe, game, work)
    tactical(exe, game, work)
    scripts(exe, game, work)

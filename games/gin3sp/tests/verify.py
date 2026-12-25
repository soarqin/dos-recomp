"""Normal menu loads of campaign saves and the three original scenarios."""

import re
import shutil
import struct
from concurrent.futures import ThreadPoolExecutor

from common.replay import directory, replay
from .smoke import TABLES, check as smoke, check_frames, click, frame, start


def clicks(t, *actions):
    return "".join(click(t + 450 * i, *action) for i, action in enumerate(actions))


def scenario(slot, side):
    return start(230) + clicks(2900, (334, 249 + 20 * slot), (317, side))


def load(slot):
    return start(230) + click(2900, 300, 90 + 20 * slot)


def saves(exe, run):
    # Use S1's first strategic execution to make a tactical save.
    events = (scenario(0, 167) + clicks(4600, (574, 91), (556, 88))
              + frame(34000, 2) + clicks(34000, (254, 300), (254, 310), (300, 130))
              + frame(36000, 3))
    log = replay(exe, run, events)
    assert "rb work.dt8" in log and all(f"wb+ {name}.dt1" in log for name in TABLES)
    assert (run / "work.dt1").read_bytes()[2:6] == bytes.fromhex("01085d00")

    # Sortie, select commander, approve deputy, apply the V formation, save.
    events = load(0) + clicks(
        4200, (380, 90), (380, 90), (400, 150), (492, 289), (476, 311), (509, 269),
        (510, 310), (511, 312), (575, 90), (560, 130), (300, 150),
    ) + frame(9150, 2)
    log = replay(exe, run, events)
    assert "wb+ fleet.dt2" in log and (run / "work.dt2").read_bytes()[53] == 1
    check_frames(run, log, {2: "6ef033335d2da9eb2f108d5043cf940b99000c9a5a16788a927fd8e37bbfa6ca"})

    events = (start(189) + click(3100, 443, 330) + click(4150, 450, 330)
              + clicks(5200, (575, 90), (560, 130), (300, 170)) + frame(6550, 2))
    log = replay(exe, run, events)
    assert "wb+ work.dt3" in log and (run / "work.dt3").read_bytes()[12] == 1
    check_frames(run, log, {2: "f089951669edd4814cbf74895a909dbd2b3671f6debaafb03d4c38274570989b"})


RESULTS = (
    ("35976c7dae3c8d688f44894e807fa2a82148aa80425d02e177cb99bff3c63fa6",
     "114faabfa50d0f05d630a34797f66054d4935b777572edd439374aa8d57764f9"),
    ("c6176de2fb7c70ae06192698d0df2b9bcef81a1daa404be4b7f9f98e4f031181",
     "6f7be8ac77523a036d63fcbb20c1c4e10755f7d1c514c9169d7ab4f5a554a749"),
)
CREDITS = (
    ("afb313c01d0e7868215da7c6f19cfb06b78ffeb8629d454960bcb19d4680a9ad",
     "a8fa967d1c1e17ad6dca234e5de3ed88d8eaccca2ec060ce53ef625752b6ee41"),
    ("a0f12e7d091614608b30316eed5d6e1918850304c0bb70e35cdc91a5a0b67d0b",
     "24f0b05807d27af8272c31226246ca3bb87df8a7fee0bc63dddf972df8d44922"),
)


def capture(run, slot, capital):
    # 0821:078E recalculates control from planet owners before checking the
    # first and last systems. Change just one capital's planets, leaving the
    # old STELLAR owner for the normal capture report.
    path = run / f"planet.dt{slot}"
    planets = bytearray(path.read_bytes())
    assert len(planets) == 81 * 82
    for i in (range(76, 81) if capital else range(4)):
        assert planets[82 * i + 17] == capital
        planets[82 * i + 17] = 1 - capital
    path.write_bytes(planets)


def ending(exe, run, player, capital):
    slot = 3 if player else 0
    capture(run, slot, capital)
    events = (load(slot) + clicks(4400, (574, 91), (556, 88))
              + frame(14000, 2) + click(14000, 461, 309) + frame(30000, 3))
    if player != capital:
        events += frame(48000, 4) + frame(364000, 5) + click(375000, 300, 180) + frame(380000, 6)
    log = replay(exe, run, events, timeout=180)
    assert "exit 0 4c00" in log
    check_frames(run, log, {2: RESULTS[player][capital]})
    if player == capital:
        assert "exit 2 4c00" in log and "load 3" not in log
    else:
        assert f"exec ending.exe 9 {player + 1}" in log and "exit 3 " in log
        assert f"rb end_{player + 1}f.mds" in log and "failed" not in log
        check_frames(run, log, {4: CREDITS[player][0], 5: CREDITS[player][1]})


def combat(exe, run):
    events = (load(1) + clicks(7200, (220, 236), (220, 230), (211, 272), (211, 300),
                              (254, 300), (254, 230))
              + frame(15000, 2) + frame(25000, 3) + frame(39000, 4)
              + clicks(39000, (380, 300), (378, 227)) + frame(80000, 5))
    log = replay(exe, run, events)
    assert "rb work.dt1" in log and "rb comani.bmg" in log
    assert re.search(r"OPL [1-9]\d+ PCM [1-9]\d{4,} peak [1-9]", log)
    check_frames(run, log, {
        3: "67220ef741b1daac5ce0e29f5b10a09c805d9dea5f190cc9258f65cb316e4baa",
        4: "b6cd97f6e7c0938f5a89d33b4d43f0d5244000d7f1cf0b5d175903d06ad2d569",
        5: "6c7be57bfe4d32c1eca071402c42711a3363d5421f9ae4582da8adb39eb3ff8d",
    })


def opening(exe, run):
    log = replay(exe, run, frame(86000, 1) + click(86500, 320, 180) + frame(90500, 2))
    assert "rb sptit.350" in log and "load 2" in log
    assert re.search(r"OPL [1-9]\d{3,}", log)
    check_frames(run, log, {1: "f4e7d8cd7acf7e5054dbd0c8c98f5f641f08f118114133a61f4b7217a6b6a214"})


SCENARIOS = (
    (0, 167, "b987db60e34e90c1db3db6bb20b619fd2eea83bde23e8d99d1be83d2907920cc"),
    (0, 187, "da7613b03b68d683b8f286649c17079eaa24ea1ba225b0d05f97b5bbc8d5fc9d"),
    (1, 167, "18c9980893ad8f47fa8a6bc0e0206156ac638f4c3b2ca14c17eb6f62a965fb51"),
    (1, 187, "8d1cd110d1a8b8c548234e5b35a3476643ed26774db84e402245433b1559b1e6"),
    (2, 167, "b2c0055a87d81a8a6efd8b8e985524c248d779477ad69a9d90fb4e0fb65792d7"),
    (2, 187, "f72603207ad5b084bc589a3f4f23f217d507dd2507ec51ccb90c9a0293141b94"),
)


def encounter(exe, run, slot, side, digest):
    events = (scenario(slot, side) + clicks(4600, (574, 91), (556, 88)) + frame(35000, 2)
              + clicks(38000, (393, 326), (393, 228)) + frame(68000, 3))
    log = replay(exe, run, events)
    assert f"rb work.dt{'89A'[slot]}" in log and "frame 3 module 2" in log
    check_frames(run, log, {2: digest})


# Source save, clicks, additional time for game processing, final frame.
MENUS = (
    # Open the MIDI interface selector and return to FM.
    (0, ((575, 90), (555, 150), (352, 326), (360, 230), (340, 73), (414, 330)), 3200,
     "55ac1a14f89b04c2e3f73ac2d3b9ea354c6c5932aad5f5a7adec231fb5150957"),
    # Switch off music in the strategic settings.
    (0, ((575, 90), (555, 150), (412, 68), (417, 327)), 3200,
     "f393e1727a23fc09ba27faae326037ca53a908fe6a7cb3b5d63adfcd9fd18127"),
    # Deployment
    (2, ((410, 270), (494, 310), (494, 270), (97, 117), (430, 230), (574, 90), (553, 89)), 6600,
     "6244996ab2cd6ad239081142753236a09ed990c8386fe4cb429aa066811e4ddd"),
    # Reassignment
    (2, ((410, 270), (494, 330), (494, 330), (493, 264), (430, 230)), 0,
     "6a135024e39dcee1578e7fe628632365fe56014ed5757ebbc536f04ecf40a6bb"),
    # Recon
    (0, ((380, 90), (380, 110), (437, 129), (513, 129), (539, 346), (398, 167), (486, 289), (592, 349)), 0,
     "b71408cb56b2f007b5ea01410f164ce378c1b001a640a951b256da9bc1c5f73b"),
    # Admirals
    (0, ((480, 90), (473, 129), (415, 152), (398, 240), (442, 296)), 0,
     "963cd99ac3dd89adb428c458f605e5a1519e756ad93b985170eee37adfcadf30"),
    # Taxes
    (0, ((380, 90), (380, 130), (484, 248), (468, 287), (416, 330), (400, 150), (490, 290), (430, 230), (462, 329)), 0,
     "702a3c0fbce78db88ec420249d9e3b08950c937eeccead10b540d8b8930e4ab8"),
    # Production
    (0, ((380, 90), (380, 150), (215, 170), (217, 190), (233, 171), (460, 330), (410, 150), (489, 290), (504, 330)), 0,
     "0a95351fc26a6a85631480e303617bcf1e08b930935fb99ba583f7e3107b2aed"),
    # Fleet lists
    (0, ((480, 90), (473, 110), (410, 151), (430, 186), (400, 170), (415, 220)), 0,
     "5b6620c037203baa7979212625a8dab8bc8c2bdec589990d840e85b0523d2b85"),
    # High taxes
    (0, ((380, 90), (380, 130), (472, 244), (472, 244), (472, 244), (472, 244), (472, 244), (472, 244), (472, 244), (460, 330), (575, 90), (555, 89)), 6000,
     "064244fca7f3f9bf89b85eded2d9ea7f33dba079546a6b0ca8d87235480c4838"),
    # Withdrawal
    (1, ((254, 300), (254, 269), (365, 230)), 7400,
     "ceae2caf2bba24037519028fb2a90647f804452525042fd8e735a32623f4ff82"),
    # Battle roster
    (1, ((254, 300), (254, 249), (315, 160)), 0,
     "93cb43650cc9cfba478fb4ebac2e4fa46a367a816559381fb13e40093ca98446"),
    # Battle planets
    (1, ((254, 300), (254, 249), (129, 50), (102, 95), (320, 220)), 0,
     "ea5f30286618e1f27cb9eb5ce685d8b643d9a60905ff2f415efb5df16fcd19ff"),
    # Battle opponents
    (1, ((254, 300), (254, 249), (232, 51), (102, 95), (320, 220)), 0,
     "26c5792e2d85c1099890d5370edd6e9a0b2dc28df7288b43f76cff6f8a50f5ee"),
    # Search
    (1, ((220, 236), (220, 269), (225, 270), (228, 294), (365, 230)), 0,
     "6001057a8482913398c3bf6f091ba897913f396193c436af6c58d14369f996f5"),
    # Fire
    (1, ((220, 236), (220, 250), (190, 250), (191, 270), (254, 300), (254, 230)), 14500,
     "c1f38248848046bfce330baaad85ace5dc94a6f18f346d4ceb8518147927e921"),
    # Settings
    (1, ((254, 300), (254, 330), (336, 310), (336, 329), (270, 310), (290, 352), (336, 348), (254, 300), (254, 230)), 7400,
     "c0dbd85ae1161dc77788ff305686b0c79b73ad60b997f7a550bb573390c8ae4c"),
    # Background
    (0, ((575, 90), (556, 150), (360, 102), (370, 145), (362, 202), (345, 228), (426, 316), (415, 348), (575, 90), (556, 89)), 4300,
     "71655491e9cac46fd3cd1a2f073937edf339cca04b1e97d806460def2a3405e3"),
    # Invalid destination
    (2, ((410, 270), (494, 310), (494, 310), (198, 167), (430, 230)), 0,
     "f9879bcc1020e30474217249873c99754a30399397e0956de19c11197ecddcc2"),
    # Wait
    (2, ((410, 270), (494, 310), (494, 350), (431, 229), (494, 350), (574, 90), (550, 88)), 4600,
     "5755ba9369700bf488671c57509657d90ce1db0209484efc72e8e931886b47a9"),
    # Custom formation
    (0, ((380, 90), (380, 90), (400, 150), (492, 289), (476, 311), (190, 214), (224, 198), (380, 152), (214, 228), (510, 268), (511, 268), (511, 310), (412, 270)), 0,
     "b56f21f48aceb8c457040d558da95228a774a691dfc3e698423888e270533539"),
    # Finance
    (3, ((380, 90), (380, 130), (484, 248), (468, 287), (416, 330), (400, 150), (490, 290), (430, 230), (462, 329)), 0,
     "0bd6ecaf0de6ad3378376b3dbd4a305957519c949d8856e7cc3c38dba4816a9c"),
    # Formation
    (2, ((410, 270), (494, 330), (493, 350), (431, 230), (411, 270), (494, 310)), 0,
     "f1014e5d87e5d0e839d2a177d836ca0fa38eabfe377b43d5e155dcc630085f08"),
    # Mid battle load
    (1, ((254, 300), (254, 290), (333, 90)), 2000,
     "2c04340aff14dc045b79967dfee2a40e2e4b94e22058c163d5f2f44248d54ddd"),
    # Vice admiral
    (0, ((380, 90), (380, 90), (400, 150), (492, 289), (360, 307), (410, 88), (492, 289), (476, 311), (509, 269), (510, 270), (511, 312)), 0,
     "fba1f4b8140be009f1f0bb51e5073b47fc2586f89f633b8c3db29b9441e24364"),
)


def menu(exe, run, slot, actions, delay, digest):
    t = (4200, 7200, 4300, 4300)[slot]
    events = load(slot) + clicks(t, *actions) + frame(t + len(actions) * 450 + delay, 2)
    log = replay(exe, run, events)
    assert f"rb work.dt{slot}" in log
    check_frames(run, log, {2: digest})


def next_month(exe, run, turn, empty, digest):
    # WORK+4 and index+14 count three-day turns from January 796.
    path = run / "work.dt0"
    work = bytearray(path.read_bytes())
    work[4:6] = turn.to_bytes(2, "little")
    if empty:
        work[62:66] = bytes(4)
    path.write_bytes(work)
    with (run / "SAVEDATA.IDX").open("r+b") as f:
        f.seek(14)
        f.write(work[4:6])
    events = (load(0) + clicks(4200, (574, 91), (556, 88))
              + clicks(12500, (445, 330), (445, 330)) + click(14600, 445, 330)
              + click(15950, 445, 330) + frame(16400, 2))
    log = replay(exe, run, events)
    check_frames(run, log, {2: digest})


def two_players(exe, run):
    events = (scenario(0, 207) + clicks(4600, (430, 230), (574, 91), (556, 88))
              + clicks(8000, (430, 230), (574, 91), (556, 88))
              + frame(14000, 2) + click(14000, 430, 230) + frame(27000, 3))
    log = replay(exe, run, events)
    check_frames(run, log, {
        2: "43bee056d95c130ba6635af0c3fe292181f01411a21234391652c76e6df2cbb4",
        3: "bff43407d90928ba05ab5862c0c31fdd6872f6fb4f7f00a27e60e750612552d5",
    })


def write_field(path, offset, data):
    with path.open("r+b") as f:
        f.seek(offset)
        f.write(data)


def service(exe, run, amount, *, supply=False):
    # Group 0 begins at strength 3000. Group 90 is the adjoining support
    # unit in the first Imperial fleet. Keep its class in sync with FLEET.
    path = run / "ship.dt1"
    if supply:
        # Use a transport of the same class as S1's group 153 and start
        # the recipient with empty missile and fighter stores.
        data = path.read_bytes()
        assert data[153 * 78 + 4] == 5 and data[90 * 78 + 4] == 6
        write_field(run / "fleet.dt1", 54, bytes([5]))
        write_field(path, 90 * 78 + 4, bytes([5]))
        write_field(path, 90 * 78 + 8, struct.pack("<HHHII", 3000, 3000, 3000, amount, amount))
        write_field(path, 14, bytes(8))
    else:
        write_field(path, 8, struct.pack("<H", amount))
    events = (load(1) + clicks(7200, (252, 174), (252, 208), (247, 206), (576, 350),
                               (254, 300), (254, 230))
              + clicks(25000, (247, 206), (247, 206, 2), (254, 300), (254, 310), (320, 189))
              + frame(27950, 2))
    log = replay(exe, run, events)
    assert "wb+ ship.dt4" in log
    ships = (run / "ship.dt4").read_bytes()
    if supply:
        assert struct.unpack_from("<II", ships, 14) == (min(amount, 12000), min(amount, 36000))
    else:
        assert struct.unpack_from("<H", ships, 8)[0] == min(amount + 1000, 3000)


def replenish(exe, run, amount):
    service(exe, run, amount, supply=True)


def occupation(exe, run, defense):
    # Transfer fleet six from Valhalla to Fezzan. Update the two counts in
    # the system records. Defense is the current value, not the maximum.
    write_field(run / "fleet.dt2", 5 * 122 + 6, bytes([14]))
    write_field(run / "stellar.dt2", 40, bytes([0]))
    write_field(run / "stellar.dt2", 14 * 126 + 40, bytes([1]))
    events = load(2)
    if defense is not None:
        write_field(run / "planet.dt2", 34 * 82 + 20, struct.pack("<H", defense))
        events += clicks(4300, (574, 91), (556, 88)) + frame(15000, 2) + frame(27000, 3)
        log = replay(exe, run, events)
        check_frames(run, log, {
            2: ("129a9b54761268acf0fbe732c96b462e59a317413fd12203b9d066677b896c8b"
                if defense == 1 else
                "a45de1a9abb8fdaab9f7efa0294106e7d46bbe9e87220803f48388a136ca01cc"),
            3: "0f145a5b9cb8289eaaa971a0daecc12cf92e233a6b4b0d2941dceba20c929c2b",
        })
    else:
        events += clicks(4300, (480, 90), (475, 110), (415, 50), (415, 50), (490, 308),
                         (494, 290), (430, 230), (490, 350), (320, 200, 2), (574, 90), (556, 88))
        events += clicks(11000, (574, 90), (556, 88)) + clicks(20500, (574, 90), (556, 88))
        log = replay(exe, run, events + frame(31400, 2))
        check_frames(run, log, {2: "d1f2d8b1def1d2d90cbf5f3750b57fb2d0efcf03843051a3b388cdb6bdda9d12"})


def iserlohn(run):
    # Shift all three attacking fleets as a group, keeping the formation,
    # current and target coordinates in agreement. Leave hidden units hidden.
    for table, size, coords in (("fleet", 122, (92, 100)), ("ship", 78, (26, 40, 52))):
        path = run / f"{table}.dt5"
        records = bytearray(path.read_bytes())
        for at in range(0, len(records), size):
            fleet = records[at + 1] if table == "ship" else at // size
            if fleet not in (3, 7, 14) or records[at] == 255:
                continue
            for field in coords:
                x, y = struct.unpack_from("<HH", records, at + field)
                if x != 0xFFFF:
                    struct.pack_into("<HH", records, at + field, x + 492, y + 975)
        path.write_bytes(records)
    write_field(run / "work.dt5", 38, struct.pack("<HH", 696, 880))


def fortress(exe, run, action):
    iserlohn(run)
    events = load(5)
    if action == "execute":
        events += clicks(7500, (386, 310), (386, 225)) + frame(95000, 2)
        events += clicks(154000, (388, 320), (388, 235)) + frame(229000, 3) + frame(276000, 4)
        frames = {
            2: "da975c9db28378388e2ea60286f2479693d6b3b4406980c43f954e8bc5f0cfc0",
            3: "dea57c9d2c54977db93c24e2c9f139955f7237b4df390afd547ee1f4e7ca29ba",
            4: "20d78f72e437f3759bd82751b2a85e5d5afb9a252bea96fabffd96ec4767bcd4",
        }
    elif action == "inspect":
        events += clicks(7500, (224, 174), (224, 185), (320, 260), (320, 260), (320, 260))
        events += frame(9750, 2) + clicks(9750, (335, 200), (330, 200, 2), (386, 310), (386, 225))
        events += frame(25000, 3)
        frames = {
            2: "3c4d0a0831a90d7a2017615c40347e1d8931742fac180fa727903c25716e51de",
            3: "fe25a7859dc44d9fb31e8ea57803f8c059e170056f1ff859d73f3c58e2ff5ad1",
        }
    else:
        events += clicks(7500, (261, 222), (261, 247), (320, 260), (320, 275), (360, 245),
                         (300, 250, 2), (386, 310), (386, 225))
        events += click(24500, 286, 210) + frame(24950, 2)
        events += click(24950, 294, action) + frame(25400, 3)
        frames = {
            2: "db94af71e1653c150e59adf61b023bc6e4715743eb62b5bd730aa57cb7555145",
            3: {
                210: "a6f1019fb3e432386005d103304c98ff543ea9ea427bc9e19272c77948e5f05a",
                230: "d961c796e4e1244aa7b28730269041777b02568bb05c259fe2c5c80b735065b1",
                250: "ede630d793f05b3f48171f12ae1a2bcb2f01bf37157c9191baa3b9d85c7c8e42",
            }[action],
        }
    log = replay(exe, run, events, timeout=180)
    check_frames(run, log, frames)


def midi(exe, run, victory):
    # Roland MPU-401 at port 330h, selected in the isolated configuration.
    write_field(run / "MUSIC.INI", 4, struct.pack("<H", 0x330))
    if victory:
        capture(run, 0, 1)
        events = (load(0) + clicks(4400, (574, 91), (556, 88))
                  + click(14000, 461, 309) + frame(54000, 2))
        log = replay(exe, run, events)
        assert "rb end_1m.mds" in log
        check_frames(run, log, {2: CREDITS[0][0]})
    else:
        events = (click(7000, 330, 150) + click(9000, 300, 230)
                  + "9450 k 0 0 28\n9515 k 0 0 156\n"
                  + clicks(13000, (330, 249), (330, 168))
                  + clicks(15600, (574, 91), (556, 88)) + frame(32000, 2))
        log = replay(exe, run, events)
        assert "rb open_m.mds" in log and "rb bgm_0m.mds" in log
        check_frames(run, log, {2: "aac0ee0e4bcf2178bfabdacfc5e3e925f77a5164c3f9d6bf0731aa26bc4807f3"})
    assert re.search(r"MIDI [1-9]\d{2,}", log)


def lists(exe, run, actions, digest):
    events = scenario(0, 167) + clicks(4600, *actions) + frame(4600 + 450 * len(actions), 2)
    log = replay(exe, run, events)
    check_frames(run, log, {2: digest})


# System resources, taxes, fleet orders, commander and enemy information.
LISTS = (
    (((412, 250), (418, 268), (460, 250), (231, 211), (570, 247), (437, 266), (456, 294)),
     "52c96c0f8eb34837e81bbe810ecaf3b0f8b5003aa16889c1dbc7b13062c8fe68"),
    (((480, 90), (477, 150), (445, 89), (440, 288), (320, 250, 2), (320, 250, 2),
      (320, 250, 2), (480, 90), (477, 110), (530, 30), (588, 30), (406, 78)),
     "3cc5142fe30f115ca7690155d4aa9e86d7138f66c7acb059a6be8954d755f210"),
    (((480, 90), (470, 90), (400, 310), (400, 310), (512, 248), (425, 274), (430, 230)),
     "420197240e46424017658970310e9afbbc6799c7b8a00cd3a94931ef00a391a2"),
    (((575, 248), (409, 274), (409, 274), (430, 230)),
     "4ea2955de31a1887d885530970c0222aab5d2ddc3d1039385faec4911516c6c2"),
    (((480, 90), (470, 90), (400, 310), (400, 310), (410, 248), (425, 274), (430, 230)),
     "38d8ecde82e28334ef711092da332fa67d394b2f1d224f6586bae41727daecda"),
    (((480, 90), (471, 90), (427, 93), (421, 175)),
     "3dff102e292ab8c66a9ede0df5f8a7d379c2f746f61418170f9a54a2a74d2d76"),
    (((480, 90), (471, 109), (427, 93), (421, 175)),
     "f0371ea31fe7a52faeef31871b47fe3d4ada3bf59ea63d3a94f50c829b50b38e"),
    (((480, 90), (471, 130), (427, 93), (421, 175)),
     "488f4f0987273e3bb6de1cf624e2a9902052d9fbc87031506d562e262ffbd038"),
    (((480, 90), (471, 150), (427, 93), (421, 175)),
     "685a6cb30193f070f4059922c723576456891048b43d414e1fe0771ef75438ce"),
    (((480, 90), (470, 90), (588, 28), (410, 110), (411, 180), (329, 190, 2)),
     "ea8f571c7dd7466aada309d91443133ead697373b63ecf47a889d38c63376139"),
    (((480, 90), (470, 109), (526, 46), (415, 87), (416, 160), (330, 196, 2)),
     "6fe8efeb2f7aa1c717ab155a926f965c4d4b1886d454e2b044d957e59dfd980d"),
    (((480, 90), (470, 90), (520, 28), (410, 110), (415, 270), (320, 180, 2)),
     "2b1becccccd0e05d995d1956fb30ffae6f80f1bb1fbfb77c0845178bbd067c4d"),
)


def close_range(exe, run, y, digest):
    # S1's sixteenth Alliance fleet consists of one group and its flagship.
    # Place it ahead of the Imperial vanguard at two engagement distances.
    pos = struct.pack("<HH", 1152, y)
    for offset in (92, 100):
        write_field(run / "fleet.dt1", 31 * 122 + offset, pos)
    for unit in (176, 177):
        for offset in (40, 52):
            write_field(run / "ship.dt1", unit * 78 + offset, pos)
    write_field(run / "ship.dt1", 176 * 78 + 26, pos)
    events = load(1) + clicks(7200, (247, 206), (247, 245), (247, y + 6),
                              (254, 300), (254, 230)) + frame(36000, 2)
    log = replay(exe, run, events)
    check_frames(run, log, {2: digest})


def check(exe, game, work):
    original = smoke(exe, game, work)
    saves(exe, original)
    # S2 supplies the starting fleet composition for the fortress battle.
    events = scenario(1, 167) + clicks(4600, (574, 91), (556, 88))
    events += clicks(33500, (390, 302), (386, 313), (300, 209)) + frame(34850, 2)
    log = replay(exe, original, events)
    assert "wb+ work.dt5" in log
    cases = [(ending, player, capital) for player in (0, 1) for capital in (0, 1)]
    cases += [(fortress, mode) for mode in ("execute", "inspect", 210, 230, 250)]
    cases += [(service, strength) for strength in (1999, 2000, 2001, 3000)]
    cases += [(replenish, n) for n in (0, 11999, 12000, 12001, 35999, 36000, 36001, 72000)]
    cases += [(occupation, defense) for defense in (1, 500, None)]
    cases += [(lists, *case) for case in LISTS]
    cases += [(combat,), (opening,), (two_players,), (midi, True), (midi, False)]
    cases += [
        (close_range, 306, "c81015782c47627f8b98f38642d54a23f8c6d4505241516f4cf3330b560078e6"),
        (close_range, 364, "d18cb2590a6f4cc5a716ad7a0a9034b19f75bdf1830a5dd6bd466623ec1a7728"),
        (next_month, 9, False, "1304739c7ef15e97332a3beb41873e3c98b4f6b9fc41598fcc9126128fce6e4a"),
        (next_month, 119, False, "3145414a2b62f90582d5eec1a4d4b197776ceceb1f6b7fe8c4adcca6caee9909"),
        (next_month, 9, True, "26873215375ec8f250286647a48510cdf6477159eb0428a2dc95b6f44ae686f2"),
    ]
    cases += [(encounter, *case) for case in SCENARIOS]
    cases += [(menu, *case) for case in MENUS]

    # Copy only game resources and the freshly written DOS saves.
    sources = [src for src in original.iterdir()
               if src.suffix.lower() not in (".dll", ".raw", ".txt", ".bin") and src.name != exe.name]

    def test(case):
        fn, *args = case
        run = directory(work)
        for src in sources:
            shutil.copyfile(src, run / src.name)
        try:
            fn(exe, run, *args)
        except Exception as exc:
            raise RuntimeError(f"{fn.__name__} {args} failed in {run}") from exc

    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(test, cases))
    print("Verified campaign, tactical orders, scenario starts and both endings")

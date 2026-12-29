"""CDP playback and mount errors in private copies of the disc layout."""

import shutil

from common import replay
from common.dos import dos_file
from ..generate import package_assets
from .controls import load
from .smoke import frame


def check(exe, game, work):
    # The fixed campaign positions never request tracks 5 or 13. Use the
    # original track selector with a different assignment in this copy.
    run = replay.directory(work, "tracks-")
    package_assets(game, run)
    shutil.copyfile(dos_file(game, "SCHWA01.SAV"), run / "SCHWA01.SAV")
    config = run / "CD_TRK.CFG"
    data = config.read_bytes()
    data = data.replace(b"OPENING  = 2 3", b"OPENING  = 5 3")
    data = data.replace(b"GAMEMAIN = 4 6 13 15 15", b"GAMEMAIN = 4 13 13 15 15")
    config.write_bytes(data)
    trace = replay.replay(exe, run, load(1) + "32000 f 0 0 1\n", special=True)
    assert "CD play 5 at 41292 length 11911" in trace
    assert "CD play 13 at 132639 length 11127" in trace
    frame(run, 1, "3071194790806b3f10cc6b68b18908300228db854415c73855d3af4487223c8c")

    # These failures precede CPU startup and cannot produce a block bitmap.
    if replay.coverage_dir is None:
        invalid = replay.directory(work, "invalid-")
        cd = dos_file(game, "CD")
        dest = invalid / "CD"
        dest.mkdir()

        def rejected(message):
            trace = replay.replay(exe, invalid, "1 f 0 0 1\n", timeout=15, expected_exit=1)
            assert message in trace and "load 0" not in trace, trace[:200]

        rejected("Cannot open CD/schex.cue")
        shutil.copyfile(dos_file(cd, "schex.cue"), dest / "schex.cue")
        (dest / "schex.iso").write_bytes(bytes(2048))
        rejected("Cannot mount ISO 9660 data track")
        shutil.copyfile(dos_file(cd, "schex.iso"), dest / "schex.iso")
        rejected("Cannot read CD track CD/Track02.OGG")

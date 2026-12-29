"""Menu branches and tactical equipment from unchanged starting records."""

from common import replay
from .campaign import RESUME
from .smoke import AIM, OFFICE, TITLE, click, frame, key


def candidates(exe, run):
    script = (AIM + click(1650, 40, 45) + "1700 f\n" + click(1820, 155, 79)
              + click(1920, 78, 186) + "2010 f\n" + click(2110, 155, 65)
              + click(2260, 128, 186) + "2320 f\n2323 q\n")
    replay.replay(exe, run, script)
    frame(run, 1700, "0ede5447512d8bcf97185b290ddd48bda01a23cb30fd432c36bcac4e67a462fc")
    frame(run, 2010, "c43ee6e49b96d4350cae561df6442e971a93111a325a75fed892ed898e4027a6")
    frame(run, 2320, "7af792be82045de4cbe80da61901405df2ec9726f0d371aa54c2c58615b576cd")


def difficult(exe, run):
    script = (TITLE + click(750, 155, 54) + click(890, 155, 123) + click(1050, 156, 93)
              + click(1230, 180, 120) + click(1450, 180, 107) + click(1630, 174, 184)
              + "1730 f\n" + click(1810, 40, 42) + "1900 f\n2143 q\n")
    replay.replay(exe, run, script)
    frame(run, 1730, "e9926a951b327002597330e342d6a8362cc3be384e5cd4805a048469e9d6c868")
    frame(run, 1900, "05a348a673d4b62a4f8333361471fcc5404713a4a70a583acbe20ccf38785d80")


def panels(exe, run):
    replay.replay(exe, run, OFFICE + click(1250, 75, 68) + click(1400, 75, 68)
                  + "1500 f\n1503 q\n")
    frame(run, 1500, "3d8b04df5c00e402796b949be4c434b71665bc7607f17b606649442692af0b06")
    script = (OFFICE + click(1260, 15, 45) + click(1400, 15, 45) + "1520 f\n"
              + click(1650, 64, 34) + click(1750, 75, 48) + "1830 f\n1833 q\n")
    replay.replay(exe, run, script)
    frame(run, 1520, "6d09ffe88920b6f1c013b726ea7616b51efaf78a04c0d332fa92f84cc62adadd")
    frame(run, 1830, "596fef080145a87cfb15436533052a39098915631b4e5d253fd2b422633996cb")


def inventory(exe, run):
    script = (RESUME + click(1240, 153, 8) + click(1370, 77, 111, 2) + "1420 f\n"
              + click(1530, 155, 80) + click(1600, 76, 116)
              + click(1750, 176, 133) + "1830 f\n1833 q\n")
    replay.replay(exe, run, script)
    frame(run, 1420, "1d9c464b15ce6492c6bf5fe8f396cdb9a169e02f7e0bce06317c42799e65609a")
    frame(run, 1830, "22e5c71e7a49351640fe92239240304e7cbd39d03aeb5317e590a415495db9a6")


def settings(exe, run):
    script = (RESUME + click(1240, 215, 7) + click(1350, 125, 54) + click(1480, 128, 96)
              + "1550 f\n" + click(1680, 145, 146) + "1790 f\n1800 q\n")
    replay.replay(exe, run, script)
    frame(run, 1550, "85f30dbba30bf3974c5b45fb2626c07465a698caeea84d656fc4998e1aff0317")
    frame(run, 1790, "19631d9ec3ccafc76cad6e74647950c48b3f99c5e38d0aab3ca87bf3b0e829d6")


def abandon(exe, run):
    script = (RESUME + click(1240, 245, 7) + click(1350, 225, 100)
              + click(1470, 160, 100) + "1900 f\n1910 q\n")
    replay.replay(exe, run, script)
    frame(run, 1900, "60aafdc4ec2325ba7d054a950a2a688cdb9f6e107706569267131371c0a306e7")


def unattended(exe, run):
    replay.replay(exe, run, "350 f\n580 f\n850 f\n1980 f\n1983 q\n")
    frame(run, 350, "7ff47e092fc1f54b5fb9125dc30d9edd8d3b852a1e2c692bc5c1cdddaf4f1eec")
    frame(run, 580, "589e5ff567fe8ad7c79054acfcd85da37b69dc75268937ae22bc4199d6d2904e")
    frame(run, 850, "ba25f7f82d6ceccba9b38317e7276244c252c44cc2ef77bb26bfc1cb87b058d8")
    frame(run, 1980, "d8cdad1a944daaceaa11d20059fb7f0e921c1bdd3e1211c96145a6ec0aedcb37")


def squad(exe, run):
    # Keep browsing after hiring Gary and add Jimmy to the same flight.
    events = (AIM + click(1660, 209, 186) + click(1740, 40, 45) + click(1850, 165, 72)
              + "".join(click(1950 + 70 * i, 207, 186) for i in range(4))
              + click(2250, 35, 45) + click(2370, 149, 80) + "2410 f\n"
              + click(2450, 32, 185) + click(2590, 229, 102) + click(2710, 229, 102)
              + click(2910, 55, 147) + click(3040, 55, 147) + "3950 f\n"
              + click(4030, 154, 76) + click(4150, 154, 76)
              + click(4310, 296, 130) + click(4450, 293, 185) + click(4600, 148, 70)
              + click(4750, 294, 184) + click(4890, 294, 185) + click(5150, 228, 100)
              + "5790 f\n" + click(5900, 24, 76) + click(6020, 201, 142)
              + click(6130, 201, 142) + "6300 f\n6303 q\n")
    replay.replay(exe, run, events)
    frame(run, 2410, "66f82eac5e52009cbfb3753de390e43f5b58ffedc4bac51f9194266f29915ab5")
    frame(run, 3950, "9ebf182e2130e0017f89f961b2d10c6509070941f3d53a4cb2de02b10bdb56fb")
    frame(run, 5790, "756328e0adcbd66e13d267f38989c891548956ee48523f9371e527ebefe0117a")
    frame(run, 6300, "8a974b5ffdb5e820b0db336d35e6042521f4fcac9c339af84c8da1bb678bf8c3")


def overview(exe, run):
    script = (RESUME + key(1250, 81) + "1340 f\n" + click(1440, 208, 128, 2)
              + "1530 f\n" + key(1660, 73) + "1750 f\n1753 q\n")
    replay.replay(exe, run, script)
    frame(run, 1340, "10bb2f206cb43425f9b7966db2afb1c23724d11e40cac696d8cc37f093b1c1e6")
    frame(run, 1530, "2894ae02307b24930a2543ebe89e0e1baf9054b4c3a569b3b39b43222efc3501")
    frame(run, 1750, "d4714d89b05eb87810bd6b9a2984dcd4dabbb549b8ba0740e99e1ee1ee628e32")

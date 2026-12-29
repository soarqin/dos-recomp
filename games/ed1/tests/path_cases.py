"""Compare each resident and overlay dispatch unit with its relocated DOS bytes."""

from common import replay
from common.tests import paths
from common.tests.paths import AX, BP, BX, CS, CX, DS, ES, IP, SI, SP, SS, put, stack_slot

# Retry the exits from the missing-file message and the returns into the
# last map's text loop and the last battle's EXEC handoff.
EXTRA = {"finish": [(4, 0x800, 0x1CF6), (6, 0x800, 0x1CF3),
                    (5, 0x800, 0x5CF5), (5, 0x800, 0x9742)]}


def images(port, game):
    # Cache both sides of the resident/overlay boundary for the path runner.
    rows = (replay.coverage_dir / "blocks.txt").read_text(encoding="ascii").splitlines()
    index = {row: i for i, row in enumerate(rows)}
    programs = list(port.analysis(game))
    Runner.bridges = {}
    for m, base, data, _, _, code, heads in programs:
        if m in (5, 807, 1005):
            Runner.bridges[m] = dict(paths.inventory(m, base, data, code, heads, index))
            if m == 5:
                resident = data[:0xDC00]
            elif m == 807:
                event = data[0xE000:]
            else:
                battle = data[0xDC00:]
    for m, base, data, _, _, code, heads in programs:
        if m == 5:
            data = resident + battle + event
        elif m >= 256:
            data = resident + data[0xDC00:]
        yield m, base, data, code, heads


class Runner(paths.Runner):
    def path(self, blocks, first, variant):
        path = super().path(blocks, first, variant)
        if len(path) != 1 or first[0] < 5:
            return path
        # Follow a direct call, jump or return across PROG's window boundary.
        ip = self.state[IP]
        module = 5 if ip < 0xDC00 else 1005 if ip < 0xE000 else 807
        if module == first[0] or first[0] in (6, 7) or (first[0] != 5 and module != 5):
            return path
        key = module, self.state[CS], ip
        block = self.bridges[module].get(key)
        at = key[1] * 16 + ip
        if block and self.dos[at:at + len(block.raw)] == block.raw and self.execute(key, block):
            path.append(key)
        return path


def setup(key, block, variant, state, ram):
    m, cs, ip = key
    if m == 0 and ip in (0x222, 0x263):
        put(ram, state[ES], state[BX] + 2, 0x2FF, cs)
    if m == 1:
        # Chain to an IRET with a real saved IP, CS and flags.
        put(ram, cs, 0x105, 0x17A, cs)
        put(ram, state[SS], state[SP], 0x12A, cs, 0x202)
    if variant == "finish" and m == 5:
        if ip == 0x5CF5:
            put(ram, state[SS], state[SP] + 16, 0xE28D)
        else:
            put(ram, state[SS], state[SP] + 4, 0xDEBB)
    if m == 5 and ip == 0x383E:
        put(ram, state[DS], state[SI], 0xFF)
    if m == 5 and ip == 0x4DC3:
        state[AX] = 0x1000
    if m == 5 and ip == 0x77CE:
        state[CX] = 0x101
    if m == 6 and 0x51F8 <= ip <= 0x523B:
        state[BP] = 16  # Width loaded at 51F5h before the planar copies.
        state[AX] = 0xA000
    if m >= 256 and variant == "frame" and block.ops[-1].mnemonic == "ret":
        put(ram, state[SS], stack_slot(block.ops, state), 0x8D86 if m >= 896 else 0x8560)


COUNTS = {
    0: 1405, 1: 58, 2: 196, 3: 190, 4: 1248, 5: 3794, 6: 894, 7: 1437,
    256: 392, 264: 230, 272: 108, 276: 72, 277: 68, 279: 33, 280: 181, 284: 10,
    285: 43, 286: 88, 290: 43, 294: 37, 295: 41, 297: 41, 299: 41, 301: 65,
    303: 69, 306: 45, 308: 100, 310: 81, 312: 179, 316: 68, 318: 16, 319: 52,
    321: 14, 322: 47, 324: 29, 327: 16, 328: 51, 330: 55, 332: 31, 334: 102,
    336: 114, 340: 100, 343: 106, 345: 73, 346: 32, 350: 51, 352: 89, 354: 87,
    356: 45, 359: 117, 363: 30, 365: 34, 367: 34, 369: 96, 372: 106, 376: 95,
    379: 63, 381: 64, 383: 69, 387: 71, 390: 54, 392: 54, 394: 436, 399: 30,
    401: 59, 403: 101, 404: 101, 408: 85, 411: 105, 415: 59, 417: 49, 420: 82,
    424: 52, 426: 36, 427: 27, 428: 32, 429: 36, 430: 72, 434: 38, 435: 30,
    436: 51, 438: 121, 440: 113, 442: 62, 445: 75, 449: 73, 453: 73, 457: 60,
    460: 38, 463: 167, 465: 114, 466: 113, 470: 44, 472: 44, 474: 96, 475: 79,
    477: 97, 479: 71, 483: 11, 484: 27, 488: 43, 489: 18, 490: 15, 494: 122,
    496: 42, 497: 74, 498: 129, 500: 80, 504: 103, 508: 79, 512: 165, 514: 40,
    515: 44, 516: 65, 518: 88, 522: 54, 524: 54, 526: 141, 530: 75, 533: 58,
    534: 58, 535: 134, 538: 177, 540: 117, 544: 99, 546: 99, 548: 43, 549: 68,
    552: 61, 555: 53, 557: 98, 562: 58, 565: 44, 567: 99, 569: 59, 573: 58,
    576: 93, 577: 81, 580: 40, 582: 25, 586: 47, 588: 106, 590: 93, 591: 37,
    592: 47, 593: 81, 594: 57, 595: 67, 596: 40, 597: 81, 599: 44, 601: 23,
    605: 61, 608: 83, 611: 65, 613: 46, 615: 52, 616: 108, 618: 2, 622: 78,
    626: 43, 628: 34, 632: 11, 633: 47, 635: 53, 638: 58, 641: 50, 643: 82,
    648: 75, 652: 116, 655: 64, 659: 98, 662: 110, 666: 82, 668: 65, 669: 24,
    670: 112, 673: 26, 674: 133, 676: 100, 679: 88, 683: 96, 687: 86, 691: 71,
    694: 57, 697: 120, 700: 6, 702: 105, 705: 33, 707: 47, 709: 6, 713: 107,
    717: 95, 721: 73, 725: 78, 728: 13, 731: 90, 734: 108, 738: 99, 742: 69,
    744: 67, 748: 64, 752: 47, 756: 42, 759: 182, 762: 148, 765: 70, 766: 183,
    769: 78, 770: 145, 773: 94, 774: 159, 778: 103, 782: 31, 783: 47, 784: 72,
    786: 97, 788: 67, 789: 79, 791: 65, 792: 62, 793: 63, 794: 50, 795: 57,
    796: 78, 797: 82, 798: 85, 800: 93, 802: 82, 804: 84, 805: 84, 806: 105,
    807: 72, 896: 17, 897: 16, 898: 44, 899: 44, 900: 17, 901: 17, 902: 17,
    903: 28, 904: 28, 905: 18, 906: 17, 907: 15, 908: 12, 909: 16, 910: 17,
    911: 12, 912: 18, 913: 26, 914: 15, 915: 51, 916: 37, 917: 15, 918: 39,
    919: 33, 920: 26, 921: 30, 922: 51, 923: 44, 924: 54, 925: 62, 926: 32,
    927: 32, 928: 17, 929: 35, 930: 17, 931: 17, 932: 17, 933: 17, 934: 17,
    935: 17, 936: 74, 937: 23, 938: 36, 939: 56, 940: 36, 941: 48, 942: 15,
    943: 37, 944: 42, 945: 33, 946: 63, 947: 15, 948: 51, 949: 64, 950: 29,
    951: 20, 952: 21, 953: 29, 954: 12, 955: 25, 956: 36, 957: 11, 958: 17,
    959: 29, 960: 16, 961: 39, 962: 35, 963: 61, 964: 38, 965: 54, 966: 50,
    967: 75, 968: 30, 969: 35, 970: 47, 971: 57, 972: 33, 973: 47, 974: 34,
    975: 33, 976: 53, 977: 26, 978: 25, 979: 52, 980: 9, 981: 54, 982: 72,
    983: 34, 984: 76, 985: 68, 986: 36, 987: 26, 988: 23, 989: 47, 990: 66,
    991: 55, 992: 64, 993: 19, 994: 38, 995: 28, 996: 53, 997: 47, 998: 63,
    999: 95, 1000: 42, 1001: 63, 1002: 69, 1003: 78, 1004: 67, 1005: 84,
}

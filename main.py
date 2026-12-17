#!/usr/bin/env python3
"""Entry for the make.fun contest u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.

A golden retriever sits proudly in front of a sofa whose cushion seam has
just burst open. Fluff drifts through the air and the dog wears a perfectly
calm denial face. Everything is drawn with plain stdlib maths and written
out as a PNG using only zlib and struct.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2
S = W * SS
STRIDE = S * 3

buf = bytearray(STRIDE * S)

DARK = (56, 42, 38)
WALL_TOP = (188, 184, 206)
WALL_BOT = (158, 152, 180)
FLOOR = (176, 118, 74)
FLOOR_DARK = (146, 92, 54)
RUG = (152, 180, 198)
RUG_DARK = (118, 148, 168)
TEAL = (44, 110, 106)
TEAL_DARK = (30, 79, 76)
TEAL_MID = (54, 130, 124)
TEAL_LIGHT = (72, 156, 148)
CREAM = (253, 246, 230)
CREAM_MID = (240, 227, 201)
CREAM_SHADE = (210, 193, 163)
GOLD = (226, 169, 78)
GOLD_DARK = (191, 133, 47)
GOLD_LIGHT = (246, 206, 137)
MUZZLE = (252, 238, 209)
NOSE = (56, 42, 38)
PINK = (231, 148, 148)
RED = (183, 70, 74)
WHITE = (255, 252, 244)


def span(y, x0, x1, col):
    if y < 0 or y >= S:
        return
    if x0 < 0:
        x0 = 0
    if x1 > S:
        x1 = S
    x0 = int(x0)
    x1 = int(x1)
    if x1 <= x0:
        return
    i = (y * S + x0) * 3
    buf[i:i + (x1 - x0) * 3] = bytes(col) * (x1 - x0)


def span_a(y, x0, x1, col, alpha):
    if y < 0 or y >= S:
        return
    if x0 < 0:
        x0 = 0
    if x1 > S:
        x1 = S
    x0 = int(x0)
    x1 = int(x1)
    if x1 <= x0:
        return
    ia = 255 - alpha
    cr, cg, cb = col[0] * alpha, col[1] * alpha, col[2] * alpha
    i = (y * S + x0) * 3
    for _ in range(x1 - x0):
        buf[i] = (buf[i] * ia + cr) // 255
        buf[i + 1] = (buf[i + 1] * ia + cg) // 255
        buf[i + 2] = (buf[i + 2] * ia + cb) // 255
        i += 3


def ell(cx, cy, rx, ry, col, alpha=255):
    if rx <= 0 or ry <= 0:
        return
    cx *= SS
    cy *= SS
    rx *= SS
    ry *= SS
    y0 = max(0, int(cy - ry))
    y1 = min(S, int(cy + ry) + 1)
    for y in range(y0, y1):
        dy = (y + 0.5 - cy) / ry
        t = 1.0 - dy * dy
        if t <= 0.0:
            continue
        dx = rx * math.sqrt(t)
        if alpha >= 255:
            span(y, cx - dx, cx + dx, col)
        else:
            span_a(y, cx - dx, cx + dx, col, alpha)


def ell_o(cx, cy, rx, ry, col, line_col, ow):
    ell(cx, cy, rx + ow, ry + ow, line_col)
    ell(cx, cy, rx, ry, col)


def poly(pts, col, alpha=255):
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0 = max(0, int(min(ys)))
    y1 = min(S, int(max(ys)) + 1)
    n = len(p)
    for y in range(y0, y1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            ax, ay = p[i]
            bx, by = p[(i + 1) % n]
            if ay <= yc < by or by <= yc < ay:
                xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            if alpha >= 255:
                span(y, xs[i], xs[i + 1], col)
            else:
                span_a(y, xs[i], xs[i + 1], col, alpha)


def grow(pts, k):
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]


def poly_o(pts, col, line_col, k=1.07):
    poly(grow(pts, k), line_col)
    poly(pts, col)


def rect(x0, y0, x1, y1, col, alpha=255):
    for y in range(max(0, int(y0 * SS)), min(S, int(y1 * SS))):
        if alpha >= 255:
            span(y, x0 * SS, x1 * SS, col)
        else:
            span_a(y, x0 * SS, x1 * SS, col, alpha)


def _rrect_fill(x0, y0, x1, y1, r, col):
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    ell(x0 + r, y0 + r, r, r, col)
    ell(x1 - r, y0 + r, r, r, col)
    ell(x0 + r, y1 - r, r, r, col)
    ell(x1 - r, y1 - r, r, r, col)


def rrect(x0, y0, x1, y1, r, col, line_col=None, ow=0):
    if line_col is not None and ow:
        _rrect_fill(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, line_col)
    _rrect_fill(x0, y0, x1, y1, r, col)


def line(x0, y0, x1, y1, w, col, alpha=255):
    d = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(d * 1.4))
    for i in range(steps + 1):
        t = i / steps
        ell(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w * 0.5, w * 0.5, col, alpha)


def arc(cx, cy, rx, ry, a0, a1, w, col):
    steps = max(6, int(abs(a1 - a0) * max(rx, ry) * 0.06))
    px = py = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        x = cx + rx * math.cos(a)
        y = cy + ry * math.sin(a)
        if px is not None:
            line(px, py, x, y, w, col)
        px, py = x, y


def puff(cx, cy, r, shade=CREAM_SHADE):
    ell(cx + r * 0.05, cy + r * 0.14, r, r * 0.88, shade)
    ell(cx, cy, r * 0.97, r * 0.9, CREAM_MID)
    ell(cx, cy, r * 0.9, r * 0.84, CREAM)
    ell(cx - r * 0.22, cy - r * 0.26, r * 0.5, r * 0.42, WHITE)


def background():
    for y in range(S):
        t = y / (S - 1.0)
        if t < 0.78:
            k = t / 0.78
            col = (
                int(WALL_TOP[0] + (WALL_BOT[0] - WALL_TOP[0]) * k),
                int(WALL_TOP[1] + (WALL_BOT[1] - WALL_TOP[1]) * k),
                int(WALL_TOP[2] + (WALL_BOT[2] - WALL_TOP[2]) * k),
            )
        else:
            col = FLOOR
        span(y, 0, S, col)
    rect(0, 782, 1024, 812, FLOOR_DARK)
    rect(0, 812, 1024, 822, (198, 142, 94))
    for i in range(5):
        y = 842 + i * 44
        rect(0, y, 1024, y + 5, FLOOR_DARK)


def rug():
    ell(505, 912, 468, 102, RUG_DARK)
    ell(505, 906, 450, 90, RUG)
    ell(505, 902, 372, 70, RUG_DARK, 90)
    ell(505, 898, 350, 60, RUG)
    ell(505, 890, 248, 38, (170, 196, 210), 130)


def sofa():
    ell(512, 872, 392, 46, (118, 82, 54), 90)
    rect(238, 772, 286, 806, (110, 74, 48))
    rect(742, 772, 790, 806, (110, 74, 48))
    rrect(196, 800, 300, 828, 14, (110, 74, 48))
    rrect(730, 800, 834, 828, 14, (110, 74, 48))

    rrect(186, 382, 848, 700, 52, TEAL, DARK, 9)
    rrect(210, 402, 500, 686, 42, TEAL_MID)
    rrect(514, 402, 824, 686, 42, TEAL_MID)
    rect(206, 664, 828, 690, TEAL_DARK)

    rrect(196, 636, 838, 768, 26, TEAL_DARK, DARK, 9)
    rrect(216, 606, 506, 706, 30, TEAL_LIGHT, DARK, 8)
    rrect(516, 606, 818, 706, 30, TEAL_LIGHT, DARK, 8)
    ell(352, 638, 108, 20, (100, 180, 172), 150)
    ell(676, 638, 108, 20, (100, 180, 172), 150)

    rrect(146, 542, 268, 790, 44, TEAL, DARK, 9)
    rrect(766, 542, 888, 790, 44, TEAL, DARK, 9)
    ell(207, 600, 40, 58, (88, 170, 162), 140)
    ell(827, 600, 40, 58, (88, 170, 162), 140)
    ell(207, 742, 34, 28, TEAL_DARK, 120)
    ell(827, 742, 34, 28, TEAL_DARK, 120)

    for x in range(546, 596, 24):
        line(x, 610, x + 9, 596, 5, (214, 236, 228), 130)
    for x in range(828, 902, 24):
        line(x, 604, x + 9, 590, 5, (214, 236, 228), 130)


def burst_seam():
    hole = [
        (592, 614), (610, 596), (630, 610), (652, 588), (674, 606),
        (698, 584), (722, 604), (746, 586), (768, 604), (790, 592),
        (812, 610), (816, 632), (798, 650), (766, 658), (728, 660),
        (690, 658), (652, 652), (620, 640), (596, 632),
    ]
    poly(grow(hole, 1.06), DARK)
    poly(hole, (32, 70, 68))
    lining = [
        (600, 622), (628, 606), (656, 596), (692, 592), (730, 598),
        (762, 592), (794, 602), (812, 618), (806, 626), (772, 610),
        (736, 606), (698, 600), (658, 604), (628, 614), (604, 632),
    ]
    poly(lining, (246, 235, 210))

    for flap in ([(586, 612), (614, 592), (620, 620)], [(814, 610), (788, 588), (782, 618)]):
        poly(grow(flap, 1.10), DARK)
        poly(flap, TEAL_LIGHT)

    ell(704, 690, 96, 26, (188, 172, 144), 90)
    puff(628, 640, 19)
    puff(806, 628, 13)
    puff(640, 666, 15)
    puff(686, 680, 23)
    puff(736, 668, 14)
    puff(784, 662, 18)
    puff(660, 692, 11)


def fluff():
    puffs = [
        (716, 556, 42), (762, 512, 58), (808, 468, 74), (856, 412, 70),
        (886, 348, 56), (908, 292, 40), (792, 400, 50), (748, 448, 36),
        (838, 542, 40), (886, 470, 28), (872, 522, 24), (806, 592, 26),
        (768, 566, 22),
    ]
    for cx, cy, r in puffs:
        puff(cx, cy, r)
    puff(950, 240, 22)
    puff(986, 372, 14)
    puff(612, 396, 18)
    puff(292, 404, 15)
    puff(918, 852, 28)
    puff(846, 888, 20)
    puff(628, 922, 17)
    puff(474, 446, 20)
    for cx, cy, r in ((890, 486, 18), (766, 578, 14), (664, 542, 11)):
        ell(cx, cy, r, r * 0.8, CREAM_SHADE, 110)


def dog():
    ell(400, 906, 186, 34, (118, 82, 54), 100)

    tail = [
        (258, 872), (206, 840), (176, 792), (154, 734), (172, 702),
        (206, 712), (218, 754), (238, 800), (278, 848),
    ]
    poly_o(tail, GOLD, DARK, 1.09)
    ell(180, 712, 26, 24, GOLD_LIGHT)
    arc(150, 690, 40, 34, 3.7, 4.9, 6, DARK)
    arc(168, 664, 30, 26, 3.8, 4.9, 5, DARK)

    ell(398, 770, 162, 132, DARK)
    ell(398, 766, 154, 124, GOLD)
    ell(346, 734, 84, 70, GOLD_LIGHT, 90)
    ell_o(398, 782, 82, 78, MUZZLE, DARK, 8)
    ell(432, 726, 58, 38, WHITE, 110)

    rrect(314, 796, 368, 896, 24, DARK)
    rrect(320, 798, 362, 890, 20, GOLD)
    rrect(434, 796, 488, 896, 24, DARK)
    rrect(440, 798, 482, 890, 20, GOLD)
    ell_o(338, 896, 30, 18, GOLD_LIGHT, DARK, 7)
    ell_o(462, 896, 30, 18, GOLD_LIGHT, DARK, 7)
    line(332, 852, 354, 854, 4, GOLD_DARK)
    line(446, 852, 468, 854, 4, GOLD_DARK)

    ell_o(400, 538, 114, 104, GOLD, DARK, 9)
    ell(366, 496, 70, 52, GOLD_LIGHT, 110)

    ell_o(296, 572, 46, 100, GOLD_DARK, DARK, 9)
    ell_o(504, 572, 46, 100, GOLD_DARK, DARK, 9)
    ell(288, 548, 26, 66, GOLD, 120)
    ell(512, 548, 26, 66, GOLD, 120)

    ell_o(400, 606, 84, 56, MUZZLE, DARK, 8)
    ell(400, 566, 30, 23, DARK)
    ell(400, 563, 25, 18, NOSE)
    ell(391, 557, 9, 5, (108, 90, 84), 150)
    line(400, 584, 400, 600, 6, DARK)
    arc(374, 598, 26, 18, 0.15, 1.4, 7, DARK)
    arc(426, 598, 26, 18, 1.75, 3.0, 7, DARK)

    for ex in (350, 450):
        arc(ex, 518, 25, 17, 3.55, 5.9, 8, DARK)
        arc(ex, 512, 29, 19, 3.7, 5.7, 4, GOLD_LIGHT)
    ell(326, 552, 19, 11, PINK, 120)
    ell(474, 552, 19, 11, PINK, 120)
    line(332, 492, 368, 486, 6, GOLD_DARK)
    line(468, 492, 432, 486, 6, GOLD_DARK)

    rrect(322, 664, 478, 700, 18, RED, DARK, 7)
    ell_o(400, 702, 19, 19, (240, 214, 120), DARK, 5)
    ell(400, 702, 12, 12, (214, 178, 74))


def accents():
    for x, y in ((590, 646), (578, 674), (584, 618)):
        line(x, y, x - 28, y + 16, 5, TEAL_DARK, 150)
    for x, y, r in ((938, 314, 9), (962, 288, 6), (912, 284, 5)):
        ell(x, y, r, r, WHITE, 170)


def vignette(pix):
    cx = cy = (W - 1) / 2.0
    for y in range(H):
        dy = (y - cy) / cy
        base = y * W * 3
        for x in range(W):
            dx = (x - cx) / cx
            d = dx * dx + dy * dy
            if d > 0.7:
                i = base + x * 3
                a = int(min(1.0, (d - 0.7) / 0.8) * 44)
                ia = 255 - a
                pix[i] = (pix[i] * ia + 26 * a) // 255
                pix[i + 1] = (pix[i + 1] * ia + 20 * a) // 255
                pix[i + 2] = (pix[i + 2] * ia + 16 * a) // 255


def downsample():
    out = bytearray(W * H * 3)
    o = 0
    for y in range(H):
        r0 = (y * SS) * STRIDE
        r1 = r0 + STRIDE
        for x in range(W):
            c = (x * SS) * 3
            i0 = r0 + c
            i1 = r1 + c
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
            o += 3
    return out


def write_png(path, w, h, rgb):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    rug()
    sofa()
    burst_seam()
    fluff()
    dog()
    accents()
    small = downsample()
    vignette(small)

    target = "/output/entry.png"
    if not os.path.isdir("/output"):
        target = os.path.join("output", "entry.png")
        os.makedirs("output", exist_ok=True)
    size = write_png(target, W, H, small)
    print("wrote %s (%dx%d, %d bytes)" % (target, W, H, size))


if __name__ == "__main__":
    main()

"""Draw the entry image: a golden retriever pretending it never touched the sofa cushion.

One 1024x1024 PNG, drawn from scratch with nothing but the standard library: a tiny software
renderer (anti aliased ellipses, rounded rectangles, polygons and strokes over an RGB buffer) and
a PNG writer built on zlib and struct. Run it and it writes /output/entry.png, or output/entry.png
when /output is not there.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024


# --------------------------------------------------------------------------------------------------
# raster canvas
# --------------------------------------------------------------------------------------------------


class Canvas:
    __slots__ = ("w", "h", "buf")

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def px(self, x, y, r, g, b, a=1.0):
        if a <= 0.0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        buf = self.buf
        if a >= 1.0:
            buf[i] = int(r)
            buf[i + 1] = int(g)
            buf[i + 2] = int(b)
            return
        buf[i] = int(buf[i] + (r - buf[i]) * a)
        buf[i + 1] = int(buf[i + 1] + (g - buf[i + 1]) * a)
        buf[i + 2] = int(buf[i + 2] + (b - buf[i + 2]) * a)

    # -- primitives --------------------------------------------------------------------------
    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, grad=None, feather=1.0):
        """Filled ellipse; grad is (top colour, bottom colour) blended over the ellipse height."""
        if rx <= 0 or ry <= 0:
            return
        w = self.w
        h = self.h
        x0 = max(0, int(cx - rx - 1))
        x1 = min(w - 1, int(cx + rx + 1))
        y0 = max(0, int(cy - ry - 1))
        y1 = min(h - 1, int(cy + ry + 1))
        inv_rx = 1.0 / rx
        inv_ry = 1.0 / ry
        scale = min(rx, ry)
        buf = self.buf
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) * inv_ry
            dy2 = dy * dy
            if dy2 > 1.0 + 4.0 * inv_ry * inv_ry:
                continue
            t = (y - (cy - ry)) / (2.0 * ry) if grad is not None else 0.0
            if grad is not None:
                c0, c1 = grad
                cr = c0[0] + (c1[0] - c0[0]) * t
                cg = c0[1] + (c1[1] - c0[1]) * t
                cb = c0[2] + (c1[2] - c0[2]) * t
            else:
                cr, cg, cb = color
            base = y * w
            for x in range(x0, x1 + 1):
                dx = (x + 0.5 - cx) * inv_rx
                d = math.sqrt(dx * dx + dy2)
                cov = (1.0 - d) * scale + 0.5
                if cov <= 0.0:
                    continue
                if cov > 1.0:
                    cov = 1.0
                a = cov * alpha
                i = (base + x) * 3
                if a >= 1.0:
                    buf[i] = int(cr)
                    buf[i + 1] = int(cg)
                    buf[i + 2] = int(cb)
                else:
                    buf[i] = int(buf[i] + (cr - buf[i]) * a)
                    buf[i + 1] = int(buf[i + 1] + (cg - buf[i + 1]) * a)
                    buf[i + 2] = int(buf[i + 2] + (cb - buf[i + 2]) * a)

    def rrect(self, x0, y0, x1, y1, rad, color, alpha=1.0, grad=None):
        """Filled rounded rectangle with an analytic edge."""
        w = self.w
        h = self.h
        rad = min(rad, (x1 - x0) * 0.5, (y1 - y0) * 0.5)
        cx = (x0 + x1) * 0.5
        cy = (y0 + y1) * 0.5
        ix = max(0, int(x0 - 1))
        ax = min(w - 1, int(x1 + 1))
        iy = max(0, int(y0 - 1))
        ay = min(h - 1, int(y1 + 1))
        buf = self.buf
        for y in range(iy, ay + 1):
            t = (y - y0) / (y1 - y0) if grad is not None else 0.0
            if grad is not None:
                c0, c1 = grad
                cr = c0[0] + (c1[0] - c0[0]) * t
                cg = c0[1] + (c1[1] - c0[1]) * t
                cb = c0[2] + (c1[2] - c0[2]) * t
            else:
                cr, cg, cb = color
            dy = max(y0 + rad - (y + 0.5), (y + 0.5) - (y1 - rad), 0.0)
            base = y * w
            for x in range(ix, ax + 1):
                px = x + 0.5
                dx = max(x0 + rad - px, px - (x1 - rad), 0.0)
                if dx > 0.0 and dy > 0.0:
                    d = math.hypot(dx, dy) - rad
                elif dx > 0.0:
                    d = dx - rad
                elif dy > 0.0:
                    d = dy - rad
                else:
                    d = max(x0 - px, px - x1, y0 - (y + 0.5), (y + 0.5) - y1)
                cov = 0.5 - d
                if cov <= 0.0:
                    continue
                if cov > 1.0:
                    cov = 1.0
                a = cov * alpha
                i = (base + x) * 3
                if a >= 1.0:
                    buf[i] = int(cr)
                    buf[i + 1] = int(cg)
                    buf[i + 2] = int(cb)
                else:
                    buf[i] = int(buf[i] + (cr - buf[i]) * a)
                    buf[i + 1] = int(buf[i + 1] + (cg - buf[i + 1]) * a)
                    buf[i + 2] = int(buf[i + 2] + (cb - buf[i + 2]) * a)

    def poly(self, pts, color, alpha=1.0):
        """Filled polygon, 3x3 supersampled for a clean edge."""
        w = self.w
        h = self.h
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0 = max(0, int(min(xs)) - 1)
        x1 = min(w - 1, int(max(xs)) + 1)
        y0 = max(0, int(min(ys)) - 1)
        y1 = min(h - 1, int(max(ys)) + 1)
        n = len(pts)
        buf = self.buf
        cr, cg, cb = color
        offs = (0.1667, 0.5, 0.8333)
        for y in range(y0, y1 + 1):
            base = y * w
            for x in range(x0, x1 + 1):
                hits = 0
                for oy in offs:
                    py = y + oy
                    for ox in offs:
                        px = x + ox
                        inside = False
                        j = n - 1
                        for i in range(n):
                            xi, yi = pts[i]
                            xj, yj = pts[j]
                            if (yi > py) != (yj > py):
                                xint = xi + (py - yi) * (xj - xi) / (yj - yi)
                                if px < xint:
                                    inside = not inside
                            j = i
                        if inside:
                            hits += 1
                if not hits:
                    continue
                a = (hits / 9.0) * alpha
                i = (base + x) * 3
                if a >= 1.0:
                    buf[i] = int(cr)
                    buf[i + 1] = int(cg)
                    buf[i + 2] = int(cb)
                else:
                    buf[i] = int(buf[i] + (cr - buf[i]) * a)
                    buf[i + 1] = int(buf[i + 1] + (cg - buf[i + 1]) * a)
                    buf[i + 2] = int(buf[i + 2] + (cb - buf[i + 2]) * a)

    def stroke(self, pts, width, color, alpha=1.0, cap=True):
        """Thick anti aliased polyline, distance field based."""
        w = self.w
        h = self.h
        r = width * 0.5
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0 = max(0, int(min(xs) - r - 1))
        x1 = min(w - 1, int(max(xs) + r + 1))
        y0 = max(0, int(min(ys) - r - 1))
        y1 = min(h - 1, int(max(ys) + r + 1))
        segs = []
        for i in range(len(pts) - 1):
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            dx = bx - ax
            dy = by - ay
            ll = dx * dx + dy * dy
            segs.append((ax, ay, dx, dy, ll if ll > 0 else 1e-6))
        buf = self.buf
        cr, cg, cb = color
        for y in range(y0, y1 + 1):
            base = y * w
            for x in range(x0, x1 + 1):
                px = x + 0.5
                py = y + 0.5
                best = 1e9
                for ax, ay, dx, dy, ll in segs:
                    t = ((px - ax) * dx + (py - ay) * dy) / ll
                    if t < 0.0:
                        t = 0.0
                    elif t > 1.0:
                        t = 1.0
                    qx = ax + t * dx - px
                    qy = ay + t * dy - py
                    d = qx * qx + qy * qy
                    if d < best:
                        best = d
                d = math.sqrt(best) - r
                cov = 0.5 - d
                if cov <= 0.0:
                    continue
                if cov > 1.0:
                    cov = 1.0
                a = cov * alpha
                i = (base + x) * 3
                if a >= 1.0:
                    buf[i] = int(cr)
                    buf[i + 1] = int(cg)
                    buf[i + 2] = int(cb)
                else:
                    buf[i] = int(buf[i] + (cr - buf[i]) * a)
                    buf[i + 1] = int(buf[i + 1] + (cg - buf[i + 1]) * a)
                    buf[i + 2] = int(buf[i + 2] + (cb - buf[i + 2]) * a)

    def soft(self, cx, cy, rx, ry, color, strength=0.5):
        """Soft radial glow or shadow: alpha falls off with the square of the distance."""
        w = self.w
        h = self.h
        x0 = max(0, int(cx - rx))
        x1 = min(w - 1, int(cx + rx))
        y0 = max(0, int(cy - ry))
        y1 = min(h - 1, int(cy + ry))
        cr, cg, cb = color
        buf = self.buf
        inv = 1.0 / (rx * rx)
        invy = 1.0 / (ry * ry)
        for y in range(y0, y1 + 1):
            dy = y + 0.5 - cy
            base = y * w
            for x in range(x0, x1 + 1):
                dx = x + 0.5 - cx
                d = dx * dx * inv + dy * dy * invy
                if d >= 1.0:
                    continue
                a = strength * (1.0 - d) ** 2
                i = (base + x) * 3
                buf[i] = int(buf[i] + (cr - buf[i]) * a)
                buf[i + 1] = int(buf[i + 1] + (cg - buf[i + 1]) * a)
                buf[i + 2] = int(buf[i + 2] + (cb - buf[i + 2]) * a)


# --------------------------------------------------------------------------------------------------
# png output
# --------------------------------------------------------------------------------------------------


def write_png(path, canvas):
    w = canvas.w
    h = canvas.h
    buf = canvas.buf
    raw = bytearray()
    stride = w * 3
    prev = bytearray(stride)
    for y in range(h):
        row = buf[y * stride:(y + 1) * stride]
        sub = bytearray(stride)
        up = bytearray(stride)
        for i in range(stride):
            left = row[i - 3] if i >= 3 else 0
            sub[i] = (row[i] - left) & 0xFF
            up[i] = (row[i] - prev[i]) & 0xFF
        s0 = sum(v if v < 128 else 256 - v for v in row)
        s1 = sum(v if v < 128 else 256 - v for v in sub)
        s2 = sum(v if v < 128 else 256 - v for v in up)
        if s1 < s0 and s1 <= s2:
            raw.append(1)
            raw += sub
        elif s2 < s0:
            raw.append(2)
            raw += up
        else:
            raw.append(0)
            raw += row
        prev = row
    comp = zlib.compress(bytes(raw), 9)
    out = bytearray()
    out += b"\x89PNG\r\n\x1a\n"
    out += struct.pack(">I", 13) + b"IHDR" + struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    out += struct.pack(">I", zlib.crc32(b"IHDR" + struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) & 0xFFFFFFFF)
    out += struct.pack(">I", len(comp)) + b"IDAT" + comp
    out += struct.pack(">I", zlib.crc32(b"IDAT" + comp) & 0xFFFFFFFF)
    out += struct.pack(">I", 0) + b"IEND" + struct.pack(">I", zlib.crc32(b"IEND") & 0xFFFFFFFF)
    with open(path, "wb") as fh:
        fh.write(bytes(out))
    return len(out)


# --------------------------------------------------------------------------------------------------
# palette
# --------------------------------------------------------------------------------------------------

WALL_TOP = (250, 236, 214)
WALL_BOT = (233, 209, 178)
FLOOR_A = (198, 150, 100)
FLOOR_B = (176, 128, 84)
RUG = (168, 84, 78)
RUG_LIGHT = (196, 112, 100)
CREAM = (249, 242, 227)
CREAM_SHADE = (223, 208, 183)
SOFA_DARK = (37, 84, 88)
SOFA_MID = (52, 112, 114)
SOFA_LIGHT = (74, 140, 138)
GOLD = (214, 155, 68)
GOLD_LIGHT = (232, 178, 92)
GOLD_DARK = (176, 118, 44)
MUZZLE = (247, 226, 180)
NOSE = (58, 44, 36)
EYE_WHITE = (253, 250, 242)
PUPIL = (44, 32, 26)
SHADOW = (120, 92, 70)


def _bezier(p0, p1, p2, n):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return pts


def background(c):
    for y in range(H):
        t = y / (H - 1)
        r = WALL_TOP[0] + (WALL_BOT[0] - WALL_TOP[0]) * t
        g = WALL_TOP[1] + (WALL_BOT[1] - WALL_TOP[1]) * t
        b = WALL_TOP[2] + (WALL_BOT[2] - WALL_TOP[2]) * t
        c.buf[y * W * 3:(y + 1) * W * 3] = bytes((int(r), int(g), int(b))) * W
    # warm pool of light behind the sofa
    c.soft(520, 380, 460, 380, (255, 246, 226), 0.55)
    # floor
    c.rrect(0, 742, W, H, 0, FLOOR_A)
    for i in range(14):
        y = 742 + i * 22
        c.rrect(0, y, W, y + 3, 0, FLOOR_B, 0.35)
    for i in range(7):
        x = 40 + i * 150
        c.rrect(x, 742, x + 4, H, 0, FLOOR_B, 0.25)
    c.rrect(0, 736, W, 748, 0, (238, 222, 198))
    # rug
    c.ellipse(512, 892, 448, 132, (150, 74, 70), 0.9)
    c.ellipse(512, 886, 420, 118, RUG)
    c.ellipse(512, 882, 372, 96, RUG_LIGHT, 0.55)
    c.ellipse(512, 880, 300, 72, (150, 74, 70), 0.35)
    # picture on the wall
    c.rrect(92, 96, 268, 262, 10, (128, 96, 66))
    c.rrect(104, 108, 256, 250, 6, (246, 234, 210))
    c.ellipse(180, 160, 24, 24, (246, 200, 112))
    c.poly([(108, 244), (156, 190), (196, 228), (226, 196), (252, 244)], (128, 168, 148))
    c.poly([(108, 244), (140, 214), (170, 244)], (110, 150, 132))


def sofa_back(c):
    # drop shadow under the sofa
    c.soft(512, 780, 470, 70, (96, 70, 52), 0.45)
    # back rest
    c.rrect(146, 392, 878, 592, 54, SOFA_DARK, grad=(SOFA_LIGHT, SOFA_DARK))
    # rolled top of the back
    c.rrect(146, 386, 878, 452, 33, SOFA_LIGHT)
    c.rrect(160, 392, 864, 424, 16, (98, 164, 158), 0.55)
    # arms
    c.rrect(104, 470, 244, 742, 58, SOFA_MID, grad=(SOFA_LIGHT, SOFA_DARK))
    c.rrect(780, 470, 920, 742, 58, SOFA_MID, grad=(SOFA_LIGHT, SOFA_DARK))
    c.ellipse(174, 508, 62, 34, (108, 172, 164), 0.45)
    c.ellipse(850, 508, 62, 34, (108, 172, 164), 0.45)


def sofa_seat(c):
    # seat base
    c.rrect(150, 556, 874, 748, 34, SOFA_MID, grad=(SOFA_LIGHT, SOFA_DARK))
    # three seat cushions, the right one is the exploded one
    c.rrect(232, 540, 430, 648, 26, CREAM, grad=(CREAM, CREAM_SHADE))
    c.rrect(438, 540, 636, 648, 26, CREAM, grad=(CREAM, CREAM_SHADE))
    c.rrect(644, 540, 800, 648, 26, CREAM, grad=(CREAM, CREAM_SHADE))
    for x0 in (232, 438, 644):
        c.rrect(x0 + 12, 552, x0 + 178, 574, 10, (255, 251, 240), 0.5)
        c.stroke([(x0 + 4, 646), (x0 + 186, 646)], 4, (206, 190, 166), 0.7)
    # seat front piping
    c.stroke([(160, 660), (864, 660)], 5, (94, 156, 152), 0.55)
    # legs
    c.rrect(196, 740, 236, 780, 8, (104, 72, 46))
    c.rrect(788, 740, 828, 780, 8, (104, 72, 46))



def exploded_cushion(c):
    """The right cushion is shredded, with a jagged tear and stuffing pouring out."""
    tear = [(660, 562), (686, 550), (704, 566), (726, 550), (744, 568), (764, 554), (782, 572),
            (774, 610), (748, 624), (724, 610), (702, 626), (682, 606), (660, 614)]
    c.poly(tear, (66, 50, 40))
    c.poly([(678, 572), (704, 564), (722, 578), (744, 566), (764, 580), (756, 600), (732, 606),
            (710, 596), (690, 606), (678, 594)], (104, 80, 62))
    # stuffing bursting up and out of the tear
    blobs = [(690, 536, 44, 36), (730, 512, 50, 40), (772, 534, 42, 34), (700, 490, 36, 30),
             (748, 478, 32, 28), (784, 572, 32, 28), (664, 592, 28, 24), (738, 566, 36, 30),
             (712, 460, 26, 22)]
    for x, y, rx, ry in blobs:
        c.ellipse(x + 4, y + 7, rx, ry, (200, 184, 160), 0.32)
    for x, y, rx, ry in blobs:
        c.ellipse(x, y, rx, ry, CREAM, grad=((255, 252, 244), (230, 218, 196)))
    for x, y, rx, ry in blobs[:6]:
        c.ellipse(x - rx * 0.28, y - ry * 0.32, rx * 0.42, ry * 0.38, (255, 255, 250), 0.6)
    # fluff spilling over the cushion edge
    c.ellipse(700, 640, 34, 20, CREAM)
    c.ellipse(760, 646, 26, 16, CREAM)
    c.ellipse(660, 650, 22, 14, CREAM)


def dog(c):
    """The golden retriever, sitting up proudly in the middle of the sofa."""
    # soft shadow on the cushion under the dog
    c.ellipse(432, 664, 156, 40, (168, 148, 126), 0.42)
    # tail, a smooth plume curling up behind the body
    tail = _bezier((392, 662), (300, 646), (286, 546), 46)
    for i, (tx, ty) in enumerate(tail):
        t = i / (len(tail) - 1)
        tr = 27 - 14 * t
        c.ellipse(tx, ty, tr, tr * 0.95, GOLD_DARK)
    for i, (tx, ty) in enumerate(tail):
        t = i / (len(tail) - 1)
        if i % 2:
            continue
        tr = 15 - 8 * t
        c.ellipse(tx - 3, ty - 2, tr, tr * 0.9, GOLD_LIGHT)
    # body, chest out
    c.ellipse(432, 592, 118, 134, GOLD, grad=(GOLD_LIGHT, GOLD_DARK))
    # chest patch
    c.ellipse(432, 606, 78, 104, (243, 212, 156), 0.95)
    # front legs with paws
    c.rrect(408, 594, 444, 712, 18, GOLD_LIGHT)
    c.rrect(462, 594, 498, 712, 18, GOLD_LIGHT)
    c.ellipse(426, 712, 29, 19, (247, 222, 172))
    c.ellipse(480, 712, 29, 19, (247, 222, 172))
    c.stroke([(414, 706), (428, 706)], 5, (208, 170, 114), 0.8)
    c.stroke([(478, 706), (492, 706)], 5, (208, 170, 114), 0.8)
    # ears behind the skull, long and floppy
    c.ellipse(318, 492, 32, 82, GOLD_DARK)
    c.ellipse(546, 492, 32, 82, GOLD_DARK)
    # head
    c.ellipse(432, 416, 104, 94, GOLD, grad=(GOLD_LIGHT, GOLD_DARK))
    # ear fronts with a soft fold
    c.ellipse(326, 500, 24, 66, (198, 138, 56))
    c.ellipse(538, 500, 24, 66, (198, 138, 56))
    c.stroke([(316, 462), (306, 520)], 7, (170, 114, 44), 0.55)
    c.stroke([(548, 462), (558, 520)], 7, (170, 114, 44), 0.55)
    # fluff stuck on the left ear
    c.ellipse(322, 546, 17, 14, CREAM)
    c.ellipse(310, 538, 10, 9, CREAM)
    # muzzle
    c.ellipse(432, 484, 60, 45, MUZZLE)
    c.ellipse(432, 466, 50, 28, (252, 240, 206), 0.8)
    # nose with a shine
    c.ellipse(432, 456, 24, 17, NOSE)
    c.ellipse(444, 449, 8, 6, (146, 130, 120), 0.85)
    # mouth, a small closed smile that curls up at the corners
    c.stroke([(432, 470), (432, 482)], 6, (122, 94, 70))
    c.stroke([(420, 486), (436, 498), (432, 500), (468, 498), (484, 486)], 7, (122, 94, 70))
    c.stroke([(484, 486), (490, 480)], 6, (122, 94, 70), 0.9)
    # a small tongue tip, the least convincing alibi in the room
    c.ellipse(478, 500, 13, 10, (226, 124, 130))
    c.ellipse(478, 496, 9, 6, (240, 150, 154), 0.9)
    # eyes: both pupils pressed hard into the far corner of each white, which is what makes the
    # glance read as a sideways look even at thumbnail size
    c.ellipse(412, 398, 29, 31, EYE_WHITE)
    c.ellipse(494, 398, 29, 31, EYE_WHITE)
    c.ellipse(425, 402, 15, 17, PUPIL)
    c.ellipse(507, 402, 15, 17, PUPIL)
    c.ellipse(430, 394, 5, 5, (255, 255, 255), 0.95)
    c.ellipse(512, 394, 5, 5, (255, 255, 255), 0.95)
    # thin upper lids, not enough to look sleepy
    c.stroke([(382, 376), (410, 368), (438, 376)], 5, GOLD_DARK, 0.9)
    c.stroke([(466, 376), (494, 368), (522, 376)], 5, GOLD_DARK, 0.9)
    # lower lids turn the stare into a squint, the look of a dog with a plan
    c.stroke([(386, 416), (412, 423), (438, 416)], 5, GOLD_DARK, 0.85)
    c.stroke([(468, 416), (494, 423), (520, 416)], 5, GOLD_DARK, 0.85)
    # brows: one level, one raised, the whole alibi
    c.stroke([(382, 350), (436, 344)], 10, GOLD_DARK)
    c.stroke([(470, 330), (522, 344)], 10, GOLD_DARK)
    # fluff on the head, the giveaway
    c.ellipse(432, 326, 42, 29, CREAM)
    c.ellipse(418, 318, 26, 20, CREAM)
    c.ellipse(486, 316, 27, 21, CREAM)
    c.ellipse(432, 312, 22, 17, (255, 253, 246))
    c.ellipse(430, 306, 13, 11, (255, 255, 252), 0.9)
    c.ellipse(390, 352, 15, 12, CREAM, 0.95)


def _lcg(seed):
    """A tiny deterministic generator so every tuft differs but the image is reproducible."""
    state = (seed * 1103515245 + 12345) & 0x7FFFFFFF

    def nxt(lo, hi):
        nonlocal state
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        return lo + (state >> 8) % (hi - lo + 1)

    return nxt


def fluff_cloud(c, x, y, r, seed=0):
    """One drifting tuft: a few overlapping lobes with a soft shadow and a wispy edge."""
    rnd = _lcg(seed + 3)
    c.ellipse(x + r * 0.22, y + r * 0.34, r * 1.05, r * 0.82, (182, 160, 136), 0.3)
    lobes = 5
    pts = []
    for i in range(lobes):
        ang = (i / lobes) * 6.28318 + (seed % 7) * 0.21
        lx = x + math.cos(ang) * r * 0.52
        ly = y + math.sin(ang) * r * 0.44
        lr = r * (0.52 + rnd(0, 22) / 100.0)
        pts.append((lx, ly, lr))
    for lx, ly, lr in pts:
        c.ellipse(lx, ly, lr, lr * 0.92, (250, 245, 234))
    c.ellipse(x, y, r * 0.72, r * 0.66, (254, 251, 245))
    for i in range(3):
        ang = (seed + i) * 2.1
        hx = x + math.cos(ang) * r * 0.66
        hy = y + math.sin(ang) * r * 0.58
        c.ellipse(hx, hy, r * 0.24, r * 0.22, (255, 254, 250), 0.9)
    c.ellipse(x - r * 0.3, y - r * 0.34, r * 0.3, r * 0.26, (255, 255, 252), 0.8)


def drifting_fluff(c):
    tufts = [
        (150, 330, 30), (232, 246, 22), (322, 196, 16), (410, 168, 12), (520, 150, 18),
        (612, 178, 26), (700, 224, 20), (786, 168, 14), (868, 268, 24), (922, 352, 18),
        (108, 430, 18), (196, 386, 14), (296, 300, 20), (404, 262, 14), (556, 246, 16),
        (664, 300, 24), (760, 340, 18), (842, 404, 26), (930, 470, 16), (60, 250, 14),
        (140, 176, 12), (352, 120, 10), (474, 96, 14), (596, 108, 10), (720, 120, 12),
        (900, 190, 10), (964, 300, 12), (36, 520, 16), (250, 560, 12), (330, 520, 10),
        (700, 640, 16), (820, 612, 12), (880, 700, 20), (120, 660, 14), (180, 706, 12),
        (420, 760, 12), (560, 748, 14), (660, 786, 16), (760, 830, 12), (300, 828, 14),
        (520, 860, 10), (900, 856, 14), (60, 780, 12), (980, 620, 12), (980, 760, 10),
    ]
    for i, (x, y, r) in enumerate(tufts):
        fluff_cloud(c, x, y, r, i)


def foreground_fluff(c):
    # a couple of big tufts in front of the sofa, for depth
    fluff_cloud(c, 116, 806, 44, 7)
    fluff_cloud(c, 936, 792, 38, 11)
    fluff_cloud(c, 640, 700, 20, 5)


def render():
    c = Canvas(W, H)
    background(c)
    sofa_back(c)
    sofa_seat(c)
    exploded_cushion(c)
    dog(c)
    drifting_fluff(c)
    foreground_fluff(c)
    return c


def output_path():
    for path in ("/output/entry.png", "output/entry.png"):
        folder = os.path.dirname(path) or "."
        try:
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, ".probe"), "wb"):
                pass
            os.remove(os.path.join(folder, ".probe"))
            return path
        except OSError:
            continue
    return "entry.png"


def main():
    c = render()
    path = output_path()
    size = write_png(path, c)
    print("wrote %s %dx%d %d bytes" % (path, W, H, size))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

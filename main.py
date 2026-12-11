#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A broccoli gets a midnight haircut from a carrot barber.
Stdlib only: hand-rolled raster canvas, 2x supersampling, PNG via zlib.
Writes /output/entry.png (override with ENTRY_OUTPUT env var).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor


def C(hexstr):
    return tuple(int(hexstr[i:i + 2], 16) for i in (1, 3, 5))


# palette
NAVY = C("#0a1020")
WALL_TOP = C("#2b5568")
WALL_BOT = C("#152a3d")
WALL_EDGE = C("#3d7186")
SHELF = C("#7fa3b5")
SHELF_DARK = C("#46687c")
CREAM = C("#fff3d6")
WARM = C("#ffd98a")
GREEN_D = C("#17452a")
GREEN_M = C("#2e7d46")
GREEN_L = C("#57b06a")
GREEN_PALE = C("#bfe3b0")
STEM = C("#cfe8b8")
ORANGE = C("#f5821f")
ORANGE_D = C("#c25e0d")
ORANGE_L = C("#ffa54d")
RED = C("#d63a3a")
RED_D = C("#9e2424")
SILVER = C("#dfe7ee")
SILVER_D = C("#8fa3b3")
INK = C("#14202b")
WHITE = C("#ffffff")
PINK = C("#ff9d9d")
YELLOW = C("#f7c948")
YELLOW_D = C("#d99a16")
BROWN = C("#5b3a24")


class Canvas:
    def __init__(self, w, h, ss):
        self.w, self.h, self.ss = w * ss, h * ss, ss
        self.px = bytearray(self.w * self.h * 3)
        self.clip = None  # (x0, y0, x1, y1) in output coords
        self.clip_poly = None  # convex polygon in output coords

    def _span(self, y, x0, x1, color, alpha=1.0):
        if y < 0 or y >= self.h:
            return
        if self.clip_poly:
            fy = y / self.ss
            xs = []
            pts = self.clip_poly
            for i in range(len(pts)):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % len(pts)]
                if (ay <= fy < by) or (by <= fy < ay):
                    xs.append(ax + (fy - ay) * (bx - ax) / (by - ay))
            if len(xs) < 2:
                return
            x0 = max(x0, int(min(xs) * self.ss))
            x1 = min(x1, int(max(xs) * self.ss))
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 1.0:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            ia = 1.0 - alpha
            r, g, b = color
            for i in range(base, base + n * 3, 3):
                self.px[i] = int(self.px[i] * ia + r * alpha)
                self.px[i + 1] = int(self.px[i + 1] * ia + g * alpha)
                self.px[i + 2] = int(self.px[i + 2] * ia + b * alpha)

    def _clip_y(self, y0, y1):
        if self.clip:
            y0 = max(y0, int(self.clip[1] * self.ss))
            y1 = min(y1, int(self.clip[3] * self.ss))
        return y0, y1

    def _clip_x(self, x0, x1):
        if self.clip:
            x0 = max(x0, int(self.clip[0] * self.ss))
            x1 = min(x1, int(self.clip[2] * self.ss))
        return x0, x1

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        s = self.ss
        ya, yb = self._clip_y(int(y0 * s), int(y1 * s))
        xa, xb = self._clip_x(int(x0 * s), int(x1 * s))
        for y in range(ya, yb + 1):
            self._span(y, xa, xb, color, alpha)

    def rrect(self, x0, y0, x1, y1, rad, color, alpha=1.0):
        s = self.ss
        ya, yb = self._clip_y(int(y0 * s), int(y1 * s))
        for y in range(ya, yb + 1):
            fy = y / s
            dy = max(y0 + rad - fy, fy - (y1 - rad), 0.0)
            dx = rad - math.sqrt(max(rad * rad - dy * dy, 0.0)) if dy else 0.0
            xa, xb = self._clip_x(int((x0 + dx) * s), int((x1 - dx) * s))
            self._span(y, xa, xb, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        s = self.ss
        ya, yb = self._clip_y(int((cy - ry) * s), int((cy + ry) * s))
        for y in range(ya, yb + 1):
            t = (y / s - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            xa, xb = self._clip_x(int((cx - dx) * s), int((cx + dx) * s))
            self._span(y, xa, xb, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ring(self, cx, cy, r, width, color, alpha=1.0):
        s = self.ss
        ya, yb = self._clip_y(int((cy - r) * s), int((cy + r) * s))
        ri = r - width
        for y in range(ya, yb + 1):
            t = (y / s - cy) / r
            if abs(t) > 1:
                continue
            dxo = r * math.sqrt(1 - t * t)
            dyy = abs(y / s - cy)
            if dyy < ri:
                dxi = math.sqrt(max(ri * ri - dyy * dyy, 0.0))
                for a, b in ((cx - dxo, cx - dxi), (cx + dxi, cx + dxo)):
                    xa, xb = self._clip_x(int(a * s), int(b * s))
                    self._span(y, xa, xb, color, alpha)
            else:
                xa, xb = self._clip_x(int((cx - dxo) * s), int((cx + dxo) * s))
                self._span(y, xa, xb, color, alpha)

    def poly(self, pts, color, alpha=1.0):
        s = self.ss
        ys = [p[1] for p in pts]
        ya, yb = self._clip_y(int(min(ys) * s), int(max(ys) * s))
        n = len(pts)
        for y in range(ya, yb + 1):
            fy = y / s
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= fy < y2) or (y2 <= fy < y1):
                    xs.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                xa, xb = self._clip_x(int(xs[i] * s), int(xs[i + 1] * s))
                self._span(y, xa, xb, color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=1.0):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / 3))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0):
        steps = max(4, int(abs(a1 - a0) * r / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p

    def gradient_rect(self, x0, y0, x1, y1, top, bot):
        steps = 64
        for i in range(steps):
            t = i / (steps - 1)
            col = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            ya = y0 + (y1 - y0) * i / steps
            yb = y0 + (y1 - y0) * (i + 1) / steps
            self.rect(x0, ya, x1, yb + 1, col)

    def downsample(self):
        s, w, h = self.ss, self.w // self.ss, self.h // self.ss
        out = bytearray(w * h * 3)
        src = self.px
        for y in range(h):
            for x in range(w):
                r = g = b = 0
                for dy in range(s):
                    base = ((y * s + dy) * self.w + x * s) * 3
                    for dx in range(s):
                        i = base + dx * 3
                        r += src[i]
                        g += src[i + 1]
                        b += src[i + 2]
                o = (y * w + x) * 3
                n = s * s
                out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
        return bytes(out), w, h


def write_png(path, rgb, w, h):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", comp)
           + chunk(b"IEND", b""))
    assert len(png) <= 1024 * 1024, f"PNG too large: {len(png)}"
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def eye(cv, cx, cy, rx, ry, look_x, look_y):
    cv.ellipse(cx, cy, rx + 4, ry + 4, INK)
    cv.ellipse(cx, cy, rx, ry, WHITE)
    px, py = cx + look_x, cy + look_y
    cv.circle(px, py, rx * 0.48, INK)
    cv.circle(px - rx * 0.16, py - ry * 0.18, rx * 0.16, WHITE)


def floret(cv, cx, cy, r, base=GREEN_M):
    for dx, dy, rr, col in ((-0.55, 0.25, 0.62, GREEN_D), (0.55, 0.25, 0.62, GREEN_D),
                            (0, -0.35, 0.72, base), (-0.3, 0.45, 0.55, GREEN_L),
                            (0.35, 0.45, 0.55, base)):
        cv.circle(cx + dx * r, cy + dy * r, rr * r + 3, GREEN_D)
        cv.circle(cx + dx * r, cy + dy * r, rr * r, col)


def draw(cv):
    # ---- fridge interior ----
    cv.rect(0, 0, W, H, NAVY)
    cv.rrect(58, 42, 966, 982, 46, WALL_EDGE)
    cv.rrect(74, 58, 950, 966, 36, WALL_BOT)
    cv.gradient_rect(80, 64, 944, 830, WALL_TOP, WALL_BOT)
    # side-wall shading
    cv.poly([(80, 64), (150, 64), (128, 830), (80, 830)], NAVY, 0.35)
    cv.poly([(944, 64), (874, 64), (896, 830), (944, 830)], NAVY, 0.35)
    # faint back shelf line + wall seams
    cv.rect(96, 318, 928, 330, SHELF_DARK, 0.55)
    cv.rect(96, 318, 928, 323, SHELF, 0.5)
    for x in (300, 512, 724):
        cv.rect(x, 90, x + 4, 800, NAVY, 0.18)
    # lamp + glow
    for spread, alpha in ((330, 0.05), (250, 0.05), (175, 0.05)):
        cv.poly([(512 - 72, 104), (512 + 72, 104),
                 (512 + spread, 818), (512 - spread, 818)], WARM, alpha)
    cv.rrect(428, 66, 596, 104, 18, INK)
    cv.rrect(440, 74, 584, 98, 12, CREAM)
    cv.ellipse(512, 110, 130, 18, WARM, 0.30)

    # ---- clock: 3 a.m. ----
    cv.circle(192, 196, 64, INK)
    cv.circle(192, 196, 56, CREAM)
    for k in range(12):
        a = k * math.pi / 6
        cv.circle(192 + 44 * math.sin(a), 196 - 44 * math.cos(a),
                  5 if k % 3 == 0 else 3, INK)
    cv.line(192, 196, 192, 158, 9, INK)          # minute hand up
    cv.line(192, 196, 230, 196, 11, RED)         # hour hand at 3
    cv.circle(192, 196, 8, INK)

    # ---- barber mirror (left) ----
    cv.ellipse(196, 528, 88, 122, YELLOW_D)
    cv.ellipse(196, 528, 76, 110, C("#bfe0ea"))
    cv.ellipse(172, 492, 34, 52, WHITE, 0.45)    # glass shine
    floret(cv, 212, 566, 34, GREEN_M)            # broccoli reflection
    cv.rect(188, 646, 204, 678, YELLOW_D)
    cv.rrect(156, 676, 236, 694, 8, YELLOW_D)
    # barber pole beside mirror
    cv.rrect(104, 398, 138, 640, 16, INK)
    cv.clip = (108, 402, 134, 636)
    cv.rect(108, 402, 134, 636, WHITE)
    for i in range(7):
        y = 388 + i * 38
        cv.poly([(104, y + 22), (138, y), (138, y + 18), (104, y + 40)],
                RED if i % 2 == 0 else C("#2b6cb0"))
    cv.clip = None
    cv.rrect(100, 386, 142, 404, 8, SILVER_D)
    cv.rrect(100, 634, 142, 652, 8, SILVER_D)

    # ---- shelf floor + crisper drawer ----
    cv.rect(80, 818, 944, 850, SHELF)
    cv.rect(80, 818, 944, 828, C("#c4dbe6"))
    cv.rect(80, 850, 944, 960, C("#1d3a4d"))
    cv.rrect(120, 878, 904, 938, 18, C("#26506a"))
    cv.rrect(432, 896, 592, 912, 8, SHELF_DARK)

    # shadows
    cv.ellipse(452, 828, 210, 26, NAVY, 0.4)
    cv.ellipse(800, 828, 140, 22, NAVY, 0.4)

    # ---- broccoli client ----
    # barber chair peeking under cape
    cv.rrect(268, 796, 636, 838, 20, RED_D)
    cv.rrect(268, 796, 636, 818, 16, RED)
    cv.rect(438, 830, 466, 852, SILVER_D)
    # cape (striped, clipped to bell shape)
    cape = [(352, 596), (552, 596), (612, 812), (292, 812)]
    cv.poly([(x + (6 if x > 452 else -6), y + 4) for x, y in cape], INK)
    cv.poly(cape, CREAM)
    cv.clip_poly = cape
    for i, x in enumerate(range(330, 640, 52)):
        col = RED if i % 2 == 0 else C("#2b8a9e")
        cv.poly([(x - 34, 812), (x - 8, 812), (x + 18, 596), (x - 4, 596)], col, 0.85)
    cv.clip_poly = None
    cv.line(352, 596, 292, 812, 7, INK, 0.55)
    cv.line(552, 596, 612, 812, 7, INK, 0.55)
    # stem neck + collar
    cv.poly([(412, 540), (492, 540), (500, 612), (404, 612)], STEM)
    cv.rrect(386, 584, 518, 626, 18, WHITE)
    cv.rrect(386, 584, 518, 600, 14, C("#e8e2d2"))
    # floret head: cluster of circles, dark outline pass then fill
    head = [(318, 442, 92, GREEN_M), (368, 348, 108, GREEN_L),
            (468, 300, 112, GREEN_M), (560, 356, 96, GREEN_L),
            (586, 456, 84, GREEN_M), (452, 428, 128, GREEN_M),
            (356, 492, 82, GREEN_L), (548, 500, 80, GREEN_M),
            (452, 520, 92, GREEN_M)]
    for cx, cy, r, _ in head:
        cv.circle(cx, cy, r + 6, GREEN_D)
    for cx, cy, r, col in head:
        cv.circle(cx, cy, r, col)
    # floret texture dots
    for cx, cy, r in ((368, 330, 16), (452, 282, 18), (540, 340, 14),
                      (318, 430, 14), (420, 392, 15), (512, 428, 14),
                      (356, 478, 12), (566, 462, 12)):
        cv.circle(cx, cy, r * 0.62, GREEN_D, 0.22)
        cv.circle(cx - r * 0.2, cy - r * 0.2, r * 0.26, GREEN_L, 0.4)
    # freshly cut flat top (pale) on the right of the head
    cv.ellipse(578, 318, 92, 40, GREEN_D)
    cv.ellipse(578, 312, 88, 37, GREEN_PALE)
    for cx, cy in ((528, 306), (578, 298), (626, 308), (552, 322), (604, 322)):
        cv.circle(cx, cy, 11, GREEN_L)
        cv.circle(cx, cy, 5, GREEN_M)
    # face: eyes glancing up at the scissors, small "o" mouth
    eye(cv, 398, 492, 33, 41, 13, -14)
    eye(cv, 492, 492, 33, 41, 13, -14)
    cv.arc(398, 446, 36, math.pi * 1.15, math.pi * 1.75, 9, GREEN_D)
    cv.arc(492, 446, 36, math.pi * 1.25, math.pi * 1.85, 9, GREEN_D)
    cv.ellipse(445, 562, 17, 21, INK)
    cv.ellipse(445, 568, 10, 12, C("#7a2e35"))
    cv.ellipse(348, 548, 26, 15, PINK, 0.65)
    cv.ellipse(542, 548, 26, 15, PINK, 0.65)

    # ---- cheese block the barber stands on ----
    cv.poly([(688, 818), (914, 818), (914, 742), (724, 742)], YELLOW_D)
    cv.poly([(688, 818), (914, 818), (914, 758), (706, 758)], YELLOW)
    cv.poly([(724, 742), (914, 742), (914, 758), (706, 758)], C("#ffdf8a"))
    for cx, cy, r in ((762, 790, 17), (846, 798, 13), (812, 772, 9)):
        cv.circle(cx, cy, r, YELLOW_D)
        cv.circle(cx - 3, cy - 3, r * 0.6, C("#eab308"))

    # ---- carrot barber ----
    # leafy hair
    for pts in ([(756, 372), (716, 268), (762, 300), (786, 372)],
                [(786, 366), (786, 252), (826, 306), (822, 372)],
                [(818, 372), (862, 278), (866, 352), (840, 380)]):
        cv.poly([(x, y) for x, y in pts], GREEN_D)
        cv.poly([(x * 0.98 + 16, y + 8) for x, y in pts], GREEN_M)
    # body (tapered), outline pass then fill
    body = [(732, 368), (848, 368), (798, 756)]
    cv.poly([(724, 360), (856, 360), (798, 766)], ORANGE_D)
    cv.poly(body, ORANGE)
    cv.poly([(752, 368), (790, 368), (798, 700)], ORANGE_L, 0.55)
    for y, x0, x1 in ((452, 752, 776), (540, 772, 800), (628, 786, 808)):
        cv.line(x0, y, x1, y + 6, 8, ORANGE_D, 0.8)  # carrot ridges
    # apron
    cv.poly([(754, 566), (832, 566), (818, 688), (770, 688)], WHITE)
    cv.poly([(754, 566), (832, 566), (830, 594), (756, 594)], C("#e8e2d2"))
    cv.rrect(780, 624, 810, 658, 8, C("#dfe7ee"))
    # face: focused eyes looking left, moustache, smile
    eye(cv, 766, 452, 25, 31, -10, -6)
    eye(cv, 820, 452, 25, 31, -10, -6)
    cv.arc(766, 414, 27, math.pi * 1.1, math.pi * 1.8, 8, ORANGE_D)
    cv.arc(820, 414, 27, math.pi * 1.2, math.pi * 1.9, 8, ORANGE_D)
    cv.ellipse(772, 512, 30, 13, BROWN)
    cv.ellipse(816, 512, 30, 13, BROWN)
    cv.arc(794, 520, 26, math.pi * 0.15, math.pi * 0.85, 8, INK)
    # bow tie
    cv.poly([(794, 552), (752, 532), (752, 572)], RED)
    cv.poly([(794, 552), (836, 532), (836, 572)], RED)
    cv.circle(794, 552, 11, RED_D)
    # carrot stands on its tip, planted in the cheese
    cv.ellipse(798, 752, 30, 8, YELLOW_D, 0.7)

    # bent arm reaching up-left to the scissors
    cv.line(744, 576, 688, 512, 30, ORANGE_D)
    cv.line(688, 512, 722, 382, 30, ORANGE_D)
    cv.line(744, 576, 688, 512, 21, ORANGE)
    cv.line(688, 512, 722, 382, 21, ORANGE)
    # other arm holding a comb
    cv.line(842, 580, 892, 652, 30, ORANGE_D)
    cv.line(842, 580, 892, 652, 21, ORANGE)
    cv.circle(894, 656, 19, ORANGE)
    cv.rrect(884, 606, 910, 664, 8, INK)
    for i in range(5):
        cv.rect(910, 612 + i * 11, 928, 618 + i * 11, INK)

    # ---- giant scissors cutting a tuft ----
    pivot = (648, 272)
    # blades (open V toward the broccoli)
    cv.poly([pivot, (512, 176), (540, 164), (664, 248)], SILVER_D)
    cv.poly([pivot, (520, 180), (544, 172), (660, 250)], SILVER)
    cv.poly([pivot, (528, 384), (556, 392), (666, 296)], SILVER_D)
    cv.poly([pivot, (538, 378), (560, 384), (662, 294)], SILVER)
    # handle shanks + rings
    cv.line(pivot[0], pivot[1], 716, 196, 17, SILVER_D)
    cv.line(pivot[0], pivot[1], 724, 348, 17, SILVER_D)
    cv.ring(738, 182, 40, 17, SILVER_D)
    cv.ring(738, 182, 40, 11, SILVER)
    cv.ring(748, 366, 40, 17, SILVER_D)
    cv.ring(748, 366, 40, 11, SILVER)
    cv.circle(pivot[0], pivot[1], 14, INK)
    cv.circle(pivot[0], pivot[1], 8, YELLOW)
    # carrot hand gripping the lower ring
    cv.circle(722, 380, 22, ORANGE_D)
    cv.circle(722, 380, 17, ORANGE)

    # tuft being snipped + falling florets with motion lines
    floret(cv, 586, 238, 40)
    for cx, cy, r in ((652, 452, 30), (612, 566, 24), (688, 606, 20)):
        cv.line(cx - 6, cy - r - 28, cx - 6, cy - r - 10, 5, WHITE, 0.35)
        cv.line(cx + 16, cy - r - 22, cx + 16, cy - r - 8, 5, WHITE, 0.3)
        floret(cv, cx, cy, r)
    # clippings on the shelf
    for cx, cy, r in ((330, 824, 13), (398, 832, 10), (520, 826, 12),
                      (600, 834, 9), (648, 822, 11), (272, 830, 9)):
        cv.ellipse(cx, cy, r, r * 0.55, GREEN_M)
        cv.ellipse(cx - 3, cy - 2, r * 0.5, r * 0.3, GREEN_L)
    # sparkles near the fresh cut
    for cx, cy, r in ((500, 208, 16), (676, 150, 13), (452, 262, 11)):
        cv.poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
                 (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
                 (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
                 (cx - r * 0.28, cy - r * 0.28)], WARM)

    # ---- vignette: dark fridge-door edges ----
    for i in range(26):
        a = 0.028
        cv.rect(0, i * 2, W, i * 2 + 2, NAVY, a)
        cv.rect(0, H - i * 2 - 2, W, H - i * 2, NAVY, a)
        cv.rect(i * 2, 0, i * 2 + 2, H, NAVY, a)
        cv.rect(W - i * 2 - 2, 0, W - i * 2, H, NAVY, a)


def main():
    cv = Canvas(W, H, SS)
    draw(cv)
    rgb, w, h = cv.downsample()
    out = os.environ.get("ENTRY_OUTPUT") or "/output/entry.png"
    try:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        size = write_png(out, rgb, w, h)
    except OSError:
        if os.environ.get("ENTRY_OUTPUT"):
            raise
        out = os.path.join(os.getcwd(), "entry.png")
        size = write_png(out, rgb, w, h)
    print(f"wrote {out} {w}x{h} {size} bytes")


if __name__ == "__main__":
    main()

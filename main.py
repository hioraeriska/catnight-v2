#!/usr/bin/env python3
"""One square picture: a sleepy cat cashier, a mouse customer, 3 a.m.

Pure-stdlib deterministic renderer. Draws at 2x and box-downsamples to
1024x1024, then writes a PNG with zlib/struct only (no PIL in grader).
"""
import math
import os
import struct
import zlib

S = 2
W = 1024 * S
buf = bytearray(W * W * 3)


def hx(c):
    return (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16))


def blend(x, y, col, a):
    if a <= 0 or x < 0 or y < 0 or x >= W or y >= W:
        return
    i = (y * W + x) * 3
    if a >= 1:
        buf[i], buf[i + 1], buf[i + 2] = col
    else:
        buf[i] = int(buf[i] * (1 - a) + col[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + col[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + col[2] * a)


def span(y, x0, x1, col, a=1.0):
    y = int(round(y * S))
    if y < 0 or y >= W:
        return
    lo = max(0, int(round(x0 * S)))
    hi = min(W - 1, int(round(x1 * S)))
    if a >= 1:
        row = bytes(col) * (hi - lo + 1)
        i = (y * W + lo) * 3
        buf[i:i + len(row)] = row
    else:
        for x in range(lo, hi + 1):
            blend(x, y, col, a)


def rect(x, y, w, h, col, a=1.0):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy / S, x, x + w, col, a)


def ellipse(cx, cy, rx, ry, col, a=1.0):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = (yy / S - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy / S, cx - dx, cx + dx, col, a)


def rrect(x, y, w, h, r, col, a=1.0):
    rect(x + r, y, w - 2 * r, h, col, a)
    rect(x, y + r, w, h - 2 * r, col, a)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, col, a)


def poly(pts, col, a=1.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], col, a)


def line(x1, y1, x2, y2, wdt, col, a=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                wdt / 2, wdt / 2, col, a)


def curve(pts, wdt, col, a=1.0):
    # Catmull-Rom through pts.
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(len(p) - 3):
        for j in range(24):
            t = j / 24
            x = 0.5 * ((2 * p[i + 1][0]) + (-p[i][0] + p[i + 2][0]) * t +
                       (2 * p[i][0] - 5 * p[i + 1][0] + 4 * p[i + 2][0] - p[i + 3][0]) * t * t +
                       (-p[i][0] + 3 * p[i + 1][0] - 3 * p[i + 2][0] + p[i + 3][0]) * t ** 3)
            y = 0.5 * ((2 * p[i + 1][1]) + (-p[i][1] + p[i + 2][1]) * t +
                       (2 * p[i][1] - 5 * p[i + 1][1] + 4 * p[i + 2][1] - p[i + 3][1]) * t * t +
                       (-p[i][1] + 3 * p[i + 1][1] - 3 * p[i + 2][1] + p[i + 3][1]) * t ** 3)
            ellipse(x, y, wdt / 2, wdt / 2, col, a)


def arc(cx, cy, rx, ry, a0, a1, wdt, col, a=1.0):
    steps = 90
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        pt = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(prev[0], prev[1], pt[0], pt[1], wdt, col, a)
        prev = pt


def background():
    top, bot = hx("#173c46"), hx("#0a2029")
    for y in range(1024):
        t = y / 1023
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        rect(0, y, 1024, 1, c)
    # Warm pool of lamplight behind the cat.
    for r, a in ((430, 0.10), (350, 0.12), (270, 0.14)):
        ellipse(470, 400, r, r * 0.82, hx("#ffca7a"), a)
    # Hanging lamp.
    line(470, 0, 470, 62, 7, hx("#0d2b33"))
    poly([(392, 108), (548, 108), (512, 58), (428, 58)], hx("#f4b942"))
    ellipse(470, 112, 78, 15, hx("#ffe9b0"))
    ellipse(470, 150, 150, 42, hx("#ffd98a"), 0.20)
    # Left shelves of snacks, kept soft so the cat owns the frame.
    shelf_cols = ["#e2604f", "#f0b64a", "#63b97e", "#5d8fd6", "#b07cc6"]
    for row, sy in enumerate((238, 372, 506)):
        rect(26, sy + 74, 282, 10, hx("#0d2b33"))
        for i in range(5):
            x = 38 + i * 56
            c = hx(shelf_cols[(i + row) % 5])
            rrect(x, sy, 44, 76, 9, c, 0.88)
            rrect(x + 7, sy + 12, 30, 20, 6, hx("#ffffff"), 0.35)
            ellipse(x + 22, sy + 52, 10, 10, hx("#ffffff"), 0.45)
    # Clock at three.
    ellipse(128, 128, 56, 56, hx("#f7ecd2"))
    ellipse(128, 128, 56, 56, hx("#0d2b33"), 0.0)
    for k in range(12):
        t = k * math.pi / 6
        ellipse(128 + 44 * math.sin(t), 128 - 44 * math.cos(t), 4, 4, hx("#31505a"))
    line(128, 128, 128, 92, 7, hx("#22343b"))
    line(128, 128, 160, 128, 7, hx("#d94f3d"))
    ellipse(128, 128, 7, 7, hx("#22343b"))
    # Right window: deep night, moon, stars, sleepy streetlamp.
    rrect(742, 104, 252, 342, 22, hx("#0d2b33"))
    rrect(758, 120, 220, 310, 14, hx("#14264d"))
    for sx, sy, sr in ((792, 168, 4), (842, 140, 3), (806, 250, 3),
                       (908, 300, 4), (780, 338, 3), (936, 168, 3), (866, 372, 3)):
        ellipse(sx, sy, sr, sr, hx("#ffeec2"))
    ellipse(916, 190, 38, 38, hx("#f7e3a1"))
    ellipse(896, 176, 34, 34, hx("#14264d"))
    rect(862, 120, 10, 310, hx("#0d2b33"))
    rect(758, 268, 220, 10, hx("#0d2b33"))
    ellipse(812, 392, 30, 30, hx("#ffca7a"), 0.28)
    ellipse(812, 392, 13, 13, hx("#ffd98a"))
    line(812, 405, 812, 430, 7, hx("#0d2b33"))
    # Drinks fridge peeking behind the till.
    rrect(640, 210, 92, 300, 14, hx("#1d5a66"))
    rrect(652, 226, 68, 268, 10, hx("#bfe6ea"), 0.85)
    for row in range(4):
        for i in range(3):
            rrect(660 + i * 22, 240 + row * 64, 15, 42, 5,
                  hx(shelf_cols[(i + row * 2) % 5]), 0.9)


FUR = hx("#f2a24a")
FUR_D = hx("#d97c2b")
FUR_L = hx("#ffc06e")
CREAM = hx("#fff1d6")
INK = hx("#3a2418")
TEAL = hx("#0f766e")
TEAL_D = hx("#0a5751")


def cat_body():
    # Tail curling up behind the counter, striped, tip flicking.
    curve([(268, 700), (196, 640), (182, 520), (226, 438), (286, 420)],
          58, FUR)
    curve([(268, 700), (196, 640), (182, 520), (226, 438), (286, 420)],
          58, FUR_D, 0.25)
    for tx, ty in ((200, 560), (214, 478), (252, 432)):
        ellipse(tx, ty, 26, 13, FUR_D, 0.75)
    ellipse(292, 418, 30, 26, CREAM)
    # Body in a teal uniform vest over a cream belly.
    ellipse(462, 690, 205, 190, FUR)
    ellipse(462, 690, 205, 190, FUR_D, 0.18)
    poly([(330, 560), (594, 560), (640, 760), (284, 760)], TEAL)
    ellipse(462, 700, 96, 118, CREAM)
    poly([(462, 560), (408, 640), (462, 720), (516, 640)], hx("#e8f4f1"))
    line(462, 640, 462, 760, 6, TEAL_D)
    # Name tag with a paw print instead of lettering.
    rrect(536, 636, 74, 44, 10, hx("#ffffff"))
    ellipse(573, 662, 11, 9, TEAL)
    for dx, dy in ((-15, -8), (-5, -13), (6, -13), (15, -8)):
        ellipse(573 + dx, 662 + dy, 5, 6, TEAL)
    # Left paw folded under the chin stack (drawn later, on counter).


def cat_head():
    # Ears first, inner-ear pink, one ear flopped with tiredness.
    poly([(282, 300), (300, 118), (420, 238)], FUR)
    poly([(306, 272), (316, 168), (386, 238)], hx("#f6a8a0"))
    poly([(642, 300), (632, 128), (506, 238)], FUR)
    poly([(618, 272), (612, 176), (540, 238)], hx("#f6a8a0"))
    poly([(632, 128), (686, 190), (640, 250)], FUR_D)
    # Big round head with soft shading.
    ellipse(462, 408, 252, 218, FUR)
    ellipse(462, 452, 252, 190, FUR_D, 0.16)
    ellipse(392, 330, 170, 120, FUR_L, 0.45)
    # Forehead stripes.
    for dx in (-72, -26, 26, 72):
        curve([(462 + dx, 212), (462 + dx * 1.05, 252), (462 + dx, 286)],
              15, FUR_D, 0.8)
    for sx, sy in ((258, 408), (266, 462), (666, 408), (658, 462)):
        curve([(sx, sy), (sx + (34 if sx < 462 else -34), sy + 8)], 13, FUR_D, 0.7)
    # Cream muzzle and cheeks.
    ellipse(462, 500, 150, 102, CREAM)
    ellipse(352, 486, 62, 44, hx("#f6a8a0"), 0.45)
    ellipse(572, 486, 62, 44, hx("#f6a8a0"), 0.45)
    # Cap sitting properly between the ears, tilted a tired few degrees.
    poly([(356, 252), (576, 224), (600, 282), (338, 306)], TEAL)
    poly([(338, 306), (600, 282), (628, 316), (366, 342)], TEAL_D)
    ellipse(468, 258, 24, 20, hx("#f4b942"))
    ellipse(468, 258, 11, 9, hx("#d94f3d"))
    # Eyes: left shut in a sleepy curve, right half-open, glancing
    # down at the mouse customer it is too tired to serve.
    arc(368, 408, 52, 34, math.pi * 0.12, math.pi * 0.88, 11, INK)
    ellipse(556, 414, 54, 46, hx("#ffffff"))
    ellipse(540, 424, 27, 34, hx("#2e7d5b"))
    ellipse(538, 426, 13, 24, INK)
    ellipse(532, 412, 7, 9, hx("#ffffff"))
    # Heavy lid sliding down over the open eye.
    poly([(498, 372), (614, 372), (614, 404), (498, 420)], FUR)
    curve([(500, 416), (556, 402), (612, 402)], 10, INK)
    # Droopy brows.
    curve([(316, 356), (368, 342), (420, 354)], 10, FUR_D)
    curve([(504, 348), (556, 338), (608, 350)], 10, FUR_D)
    # Nose, tiny open yawn-mouth, one fang.
    poly([(440, 482), (484, 482), (462, 504)], hx("#e2604f"))
    ellipse(462, 540, 30, 24, hx("#7c3a34"))
    ellipse(462, 552, 20, 12, hx("#e88a8a"))
    poly([(438, 522), (452, 522), (445, 544)], hx("#ffffff"))
    curve([(462, 504), (462, 522)], 6, INK)
    # Whiskers, drooping.
    for x1, y1, x2, y2 in ((330, 492, 196, 478), (332, 516, 204, 528),
                           (594, 492, 724, 474), (592, 516, 716, 532)):
        curve([(x1, y1), ((x1 + x2) / 2, (y1 + y2) / 2 + 14), (x2, y2)],
              6, hx("#ffffff"), 0.9)
    # Sleepy Zzz drifting from the shut eye (shapes, no lettering).
    for zx, zy, zs, za in ((238, 300, 26, 0.95), (196, 244, 36, 0.8),
                           (142, 176, 48, 0.6)):
        line(zx, zy, zx + zs, zy, 9, hx("#bfe6ea"), za)
        line(zx + zs, zy, zx, zy + zs, 9, hx("#bfe6ea"), za)
        line(zx, zy + zs, zx + zs, zy + zs, 9, hx("#bfe6ea"), za)


def till_and_scanner():
    # Complete till, fully inside the frame this time.
    rrect(724, 452, 218, 196, 20, hx("#22343b"))
    rrect(744, 472, 178, 78, 12, hx("#123f35"))
    for i in range(4):
        ellipse(776 + i * 38, 511, 11, 11, hx("#7be3a8"))
    for row in range(3):
        for i in range(4):
            rrect(748 + i * 48, 566 + row * 28, 36, 20, 6, hx("#d8e2e6"))
    # Receipt spilling out and puddling on the counter.
    curve([(900, 452), (936, 520), (906, 600), (940, 676)], 34, hx("#fff7e6"))
    curve([(900, 452), (936, 520), (906, 600), (940, 676)], 34, hx("#e8dcc2"), 0.35)
    for rx, ry in ((922, 510), (916, 566), (924, 626)):
        line(rx - 12, ry, rx + 12, ry + 4, 5, hx("#b9c4c9"))
    ellipse(902, 700, 62, 16, hx("#fff7e6"))
    ellipse(902, 696, 44, 11, hx("#f3e8cf"))
    # Scanner glass set into the counter.
    poly([(612, 676), (792, 676), (826, 738), (578, 738)], hx("#22343b"))
    poly([(632, 686), (772, 686), (798, 728), (606, 728)], hx("#9fd8e8"))
    # Red laser fan and beep rings: the paw has fallen asleep mid-scan.
    for tx in (648, 702, 756):
        line(702, 660, tx, 724, 6, hx("#e83a30"), 0.9)
    for r, a in ((52, 0.95), (84, 0.65), (116, 0.4)):
        arc(702, 640, r, r * 0.66, math.pi * 1.12, math.pi * 1.88, 9,
            hx("#ff6b5e"), a)


def counter():
    # Counter top with a warm front edge.
    poly([(0, 700), (1024, 664), (1024, 742), (0, 782)], hx("#f0d9ae"))
    poly([(0, 700), (1024, 664), (1024, 690), (0, 728)], hx("#fff0cd"))
    rect(0, 742, 1024, 282, hx("#0e4a52"))
    rect(0, 742, 1024, 14, hx("#f4b942"))
    # Lit snack display filling the lower frame (no empty panels).
    rrect(44, 792, 936, 196, 18, hx("#0a363e"))
    cols = ["#e2604f", "#f0b64a", "#63b97e", "#5d8fd6", "#b07cc6", "#e88a8a"]
    for row in range(2):
        for i in range(9):
            x = 70 + i * 102
            y = 812 + row * 92
            rrect(x, y, 78, 74, 10, hx(cols[(i + row * 3) % 6]), 0.92)
            rrect(x + 10, y + 12, 58, 22, 7, hx("#ffffff"), 0.38)
            ellipse(x + 39, y + 54, 13, 11, hx("#ffffff"), 0.5)
    poly([(44, 792), (420, 792), (240, 988), (44, 988)], hx("#ffffff"), 0.07)
    # Belt strip under the purchases.
    poly([(300, 716), (600, 700), (640, 742), (330, 760)], hx("#2b3a42"))
    for i in range(5):
        line(340 + i * 58, 716 - i * 2, 372 + i * 58, 748 - i * 2, 6,
             hx("#54666f"))


def paws_and_props():
    # Chin resting on a stack of folded paws at the counter edge,
    # toe beans showing so they read as paws, not loaves.
    ellipse(398, 720, 92, 36, FUR_D, 0.35)
    ellipse(392, 706, 84, 34, FUR)
    ellipse(456, 692, 76, 32, FUR_L)
    for dx in (-40, -14, 14, 40):
        ellipse(456 + dx, 682, 9, 12, hx("#f2a0a0"), 0.9)
    ellipse(456, 704, 17, 12, hx("#f2a0a0"), 0.9)
    # Long stretched arm, paw asleep flat on a tuna can over the scanner.
    curve([(580, 640), (648, 636), (700, 650)], 64, FUR)
    curve([(580, 640), (648, 636), (700, 650)], 64, FUR_D, 0.18)
    rrect(660, 634, 86, 56, 10, hx("#5d8fd6"))
    ellipse(703, 636, 43, 12, hx("#d8e2e6"))
    ellipse(703, 668, 19, 14, hx("#ffffff"), 0.8)
    poly([(690, 668), (716, 668), (703, 682)], hx("#5d8fd6"))
    ellipse(706, 628, 56, 32, FUR)
    for dx in (-34, -12, 12, 34):
        ellipse(706 + dx, 616, 8, 11, hx("#f2a0a0"), 0.95)
    ellipse(706, 638, 15, 11, hx("#f2a0a0"), 0.95)
    # Seventh coffee, steam curling past the whiskers.
    poly([(168, 652), (240, 652), (230, 736), (178, 736)], hx("#ffffff"))
    rect(162, 640, 84, 18, hx("#d94f3d"))
    rect(174, 682, 60, 30, hx("#f0b64a"))
    ellipse(204, 697, 11, 9, hx("#ffffff"))
    for sx in (188, 218):
        curve([(sx, 628), (sx - 14, 596), (sx + 8, 566), (sx - 6, 536)],
              7, hx("#ffffff"), 0.75)
    # A lone milk bottle waiting its turn on the belt.
    rrect(522, 628, 40, 84, 12, hx("#ffffff"))
    rect(534, 612, 16, 20, hx("#5d8fd6"))
    rrect(528, 656, 28, 34, 6, hx("#bfe6ea"))


def mouse_customer():
    # The one comic detail: a mouse customer on tiptoe, coin held high,
    # waiting for a cashier who is asleep on the scanner.
    grey, grey_d, pink = hx("#9aa7b1"), hx("#74828d"), hx("#f2b8c6")
    curve([(58, 742), (22, 706), (30, 652)], 9, pink)
    ellipse(104, 700, 46, 54, grey)
    ellipse(104, 716, 30, 38, hx("#e8edf0"))
    ellipse(112, 622, 44, 40, grey)
    ellipse(76, 588, 24, 24, grey)
    ellipse(76, 588, 13, 13, pink)
    ellipse(140, 584, 24, 24, grey)
    ellipse(140, 584, 13, 13, pink)
    poly([(138, 618), (186, 634), (140, 650)], grey)
    ellipse(182, 634, 8, 7, pink)
    ellipse(128, 616, 8, 10, INK)
    ellipse(131, 612, 3, 3, hx("#ffffff"))
    curve([(132, 640), (158, 648)], 5, grey_d)
    for x2, y2 in ((196, 622), (198, 640)):
        line(168, 632, x2, y2, 4, hx("#ffffff"), 0.85)
    # Arm stretched up with a gold coin.
    curve([(140, 676), (176, 640), (196, 596)], 20, grey)
    ellipse(202, 578, 27, 27, hx("#f4b942"))
    ellipse(202, 578, 19, 19, hx("#ffd98a"))
    ellipse(202, 578, 8, 8, hx("#f4b942"))
    # Tiptoe feet and a basket with a cheese wedge.
    ellipse(84, 754, 22, 10, pink)
    ellipse(128, 754, 22, 10, pink)
    poly([(36, 716), (86, 716), (78, 762), (44, 762)], hx("#b07a45"))
    poly([(46, 716), (84, 690), (88, 716)], hx("#ffd23e"))
    for hx_, hy_ in ((62, 706), (74, 700)):
        ellipse(hx_, hy_, 6, 5, hx("#e8a91c"))


def render():
    background()
    cat_body()
    cat_head()
    counter()
    till_and_scanner()
    paws_and_props()
    mouse_customer()


def write_png(path):
    # Box-downsample 2x -> 1024x1024, filter-0 rows, zlib PNG.
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for c in range(3):
                raw.append((buf[i0 + c] + buf[i0 + 3 + c] +
                            buf[i1 + c] + buf[i1 + 3 + c]) // 4)
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    render()
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    write_png(os.path.join(out, "entry.png"))


if __name__ == "__main__":
    main()

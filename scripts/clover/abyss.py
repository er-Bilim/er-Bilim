"""The second picture: the same water, much deeper. An octopus sits over a laptop, an anglerfish is its desk lamp.

The lamp is as bright as the week was busy (commits). No words here, only the drawing.
Drawn like jelly.py, only inside out: pale pencil on dark paper.
"""
import math
import random

from jelly import CHALK, DEFS, G, brush, fill, smooth

W, H = 1200, 440
NIGHT, WATER, MIST, PALE = "#0f242c", "#1c3a45", "#48707d", "#a9c6cb"
FX, FY = 292, 236                            # the fish
LX, LY = 262, -138                           # its lamp, measured from the fish


def chalk(pts, w, rnd, c=PALE, **k):
    return brush(pts, w, rnd, fill=c, **{"taper": (.5, .3), "wob": .25, **k})


BODY = [(150, -30), (126, -72), (84, -106), (26, -124), (-44, -116), (-104, -84), (-146, -44), (-168, -22), (-168, 16), (-140, 36), (-92, 74), (-30, 104), (44, 112), (110, 94), (152, 60), (170, 24)]
MOUTH = [(150, -30), (112, -14), (74, 6), (52, 26), (60, 44), (92, 52), (134, 44), (170, 24), (164, -4)]


def fish(rnd):
    """A round, slightly offended anglerfish, looking to the right."""
    body = smooth(BODY, 8)
    o = [fill(body, NIGHT)]
    o.append(G("wash", fill(body, WATER, .95), fill(smooth([(-150, -30), (-60, -100), (40, -112), (10, -50), (-60, 0), (-120, 20)]), MIST, .42),
               fill(smooth([(-120, 40), (-40, 40), (50, 74), (120, 80), (40, 108), (-50, 96)]), "#0b1b22", .75),
               fill(smooth([(70, -104), (120, -74), (146, -34), (108, -22), (70, -30), (56, -70)]), PALE, .30)))
    # pencil that follows the round of the body
    hat = []
    for i in range(58):
        t = i / 57
        x = -150 + 196 * t
        top = -118 * math.sin(math.pi * min(1, (t * .80 + .16))) ** .8
        l = rnd.uniform(34, 74)
        y = top + rnd.uniform(16, 34)
        hat.append(chalk([(x, y), (x - 7 - 6 * (1 - t), y + l * .5), (x - 5, y + l)], rnd.uniform(1.3, 2.3), rnd, MIST, taper=(.3, .1)))
    for i in range(34):
        t = i / 33
        x = -128 + 250 * t
        y = 56 + 40 * math.sin(math.pi * (t * .9 + .05)) - rnd.uniform(8, 20)
        hat.append(chalk([(x, y), (x + 9, y - 13), (x + 14, y - 28)], 1.4, rnd, MIST, taper=(.4, .1)))
    o.append(G("pencil", *hat))
    # the mouth, darkest thing in the picture, and far too many teeth
    mouth = smooth(MOUTH, 7)
    o.append(fill(mouth, "#071318"))
    teeth = []
    lower = [(66, 47, 20), (80, 51, 30), (95, 52, 24), (110, 51, 36), (125, 47, 27), (139, 42, 34), (152, 35, 22)]
    upper = [(141, -25, 20), (127, -19, 30), (112, -13, 22), (97, -6, 28), (83, 2, 18), (70, 10, 14)]
    for (x, y, l), s in [(q, -1) for q in lower] + [(q, 1) for q in upper]:
        lean = rnd.uniform(-3, 3)
        p = smooth([(x - 4.5, y), (x - 1.8 + lean * .4, y + s * l * .55), (x + lean, y + s * l), (x + 2.2 + lean * .4, y + s * l * .5), (x + 4.5, y)], 4)
        teeth.append(fill(p, "#dbe9e8") + chalk(p, 1, rnd, NIGHT))
    o.append(G("pen", *teeth))
    o.append(G("pen", chalk(smooth(MOUTH[:4], 7, False), 3.4, rnd, CHALK), chalk(smooth(MOUTH[3:8], 7, False), 3.6, rnd, CHALK)))
    # contour, drawn twice
    o.append(G("pen", chalk(smooth(BODY, 8, False), 3.2, rnd, PALE), chalk([(x * 1.015 - 2, y * 1.03 - 3) for x, y in smooth(BODY[1:7], 8, False)], 1.5, rnd, PALE),
               chalk([(x * .99, y * 1.03 + 3) for x, y in smooth(BODY[10:15], 8, False)], 1.4, rnd, MIST)))
    # back fin: soft spines with skin between them
    spines = []
    for i, (x, y) in enumerate([(-20, -120), (-46, -115), (-70, -105), (-93, -92), (-114, -76)]):
        l = (40, 46, 44, 36, 26)[i]
        spines.append(((x, y), (x - l * .55, y - l * .8)))
    skin = [spines[0][0]] + [q for a, b in zip(spines, spines[1:]) for q in (a[1], ((a[1][0] + b[1][0]) / 2 + 6, (a[1][1] + b[1][1]) / 2 + 9))] + [spines[-1][1], spines[-1][0]]
    o.append(G("wash", fill(skin, MIST, .55)) + G("pen", *[chalk([a, ((a[0] + b[0]) / 2 - 2, (a[1] + b[1]) / 2 - 3), b], 2.2, rnd) for a, b in spines], chalk(skin[1:-1], 1.6, rnd)))
    # gill, warts
    o.append(G("pen", chalk(smooth([(6, -44), (-14, -14), (-12, 24), (8, 50)], 7, False), 2.6, rnd), chalk(smooth([(-6, -34), (-23, -10), (-21, 18), (-6, 38)], 7, False), 1.5, rnd, MIST),
               *[chalk(smooth([(x + r * math.cos(t), y + r * math.sin(t)) for t in (j * 1.05 for j in range(6))], 4), 1.4, rnd, PALE, closed=True) for x, y, r in ((-62, -62, 6), (-88, -40, 4), (-48, -36, 3.5), (-104, -12, 5), (-72, -8, 3), (24, 84, 4), (-20, 74, 5), (-54, 54, 3.5), (48, -92, 4))]))
    # side fin
    f = smooth([(-30, 20), (-56, 26), (-84, 44), (-92, 62), (-70, 62), (-74, 76), (-52, 68), (-46, 78), (-30, 58), (-22, 40)], 6)
    o.append(G("wash", fill(f, MIST, .8)) + G("pen", chalk(f, 2.2, rnd, closed=True), *[chalk([(-30, 34), (-48 - 5 * k, 44 + 5 * k), a], 1.3, rnd) for k, a in enumerate([(-86, 60), (-70, 70), (-48, 72)])]))
    # eye
    ring = lambda r: [(86 + r * math.cos(j * math.pi / 14), -54 + r * math.sin(j * math.pi / 14)) for j in range(28)]  # noqa: E731
    o.append(G("pen", fill(ring(20), WATER), chalk(ring(20), 2.2, rnd, closed=True), fill(ring(14.5), "#e6f0ee"), chalk(ring(14.5), 1.6, rnd, NIGHT, closed=True))
             + f'<ellipse cx="91" cy="-56" rx="6.200" ry="7.200" fill="{NIGHT}"/><circle cx="93.500" cy="-59.500" r="2.300" fill="{CHALK}"/>')
    o.append(G("pen", chalk(smooth([(66, -76), (82, -81), (102, -76), (112, -66)], 6, False), 3.4, rnd, PALE)))
    # the rod
    rod = smooth([(56, -114), (74, -164), (122, -204), (186, -210), (238, -188), (LX - 2, LY - 34)], 9, False)
    o.append(G("pen", chalk(rod, 4.6, rnd, taper=(1, .45)), chalk([(x + 1, y - 4) for x, y in rod[:26]], 1.3, rnd, MIST)))
    return "".join(o)


def eyelid():
    lid = [(86 + 16 * math.cos(j * math.pi / 14), -54 + 16 * math.sin(j * math.pi / 14)) for j in range(28)]
    return fill(lid, MIST) + brush([(71, -52), (80, -46), (92, -46), (101, -52)], 2.6, random.Random(1), fill=NIGHT)


def tail(rnd):
    """Drawn around its root at 0,0."""
    t = smooth([(6, -20), (-22, -34), (-54, -62), (-78, -70), (-70, -40), (-84, -20), (-72, 2), (-82, 26), (-64, 46), (-34, 34), (6, 16)], 7)
    return G("wash", fill(t, WATER), fill(t, MIST, .5)) + G("pen", chalk(t, 2.6, rnd, closed=True), *[chalk([(0, y * .3), (-34, y * .7), (-70, y)], 1.4, rnd) for y in (-52, -28, -6, 18, 34)])


def bottom(rnd):
    """The sea floor in pale pencil: a sand line, stones, two weeds and a starfish."""
    sand = [(x, 392 + 9 * math.sin(x / 120 + .6) + 5 * math.sin(x / 47)) for x in range(-20, W + 21, 12)]
    o = [G("wash", fill(sand + [(W + 20, H + 20), (-20, H + 20)], WATER, .9))]
    marks = [chalk(sand, 2.6, rnd, MIST, taper=(1, 1))]
    for _ in range(150):
        x = rnd.uniform(0, W)
        y = 392 + 9 * math.sin(x / 120 + .6) + 5 * math.sin(x / 47) + rnd.uniform(5, 48)
        l = rnd.uniform(5, 26)
        marks.append(chalk([(x, y), (x + l * .5, y - 1.5), (x + l, y)], rnd.uniform(1, 1.9), rnd, MIST))
    o.append(G("pencil", *marks))
    for x, y, r in ((74, 392, 26), (112, 400, 15), (1090, 396, 30), (1136, 402, 18), (596, 399, 14)):
        s = smooth([(x + r * math.cos(t) * k, y + r * .62 * math.sin(t) * k) for t, k in ((j * math.pi / 4, rnd.uniform(.86, 1.12)) for j in range(8))], 6)
        o.append(fill(s, NIGHT) + G("wash", fill(s, MIST, .6)) + G("pen", chalk(s, 2.2, rnd, closed=True)) + G("pencil", *[chalk([(x - r * .1 + 4 * k, y + r * .1), (x + 4 * k, y + r * .45)], 1.4, rnd) for k in range(4)]))
    for x, h, ph in ((36, 150, 0), (54, 104, 1.2), (1164, 170, .5), (1146, 96, 2)):
        c = [(x + 13 * math.sin(t / 18 * 5 + ph) * (t / 18) ** .6, 396 - h * t / 18) for t in range(19)]
        o.append(G("wash", brush(c, 13, rnd, taper=(.5, .15), wob=0, fill=MIST), op=.8) + G("pen", chalk(c, 1.8, rnd)))
    sx, sy = 206, 408
    star = smooth([(sx + (25 if j % 2 == 0 else 10) * math.cos(j * math.pi / 5 - 1.4), sy + (16 if j % 2 == 0 else 6.500) * math.sin(j * math.pi / 5 - 1.4)) for j in range(10)], 4)
    o.append(G("wash", fill(star, PALE, .8)) + G("pen", chalk(star, 2.2, rnd, CHALK, closed=True)))
    return "".join(o)


# ------------------------------------------------------------------ the octopus

OX, OY = 872, 210                            # between its eyes
DESK = 344


def tentacle(pts, w0, w1, rnd, side=1, tone=MIST, suckers=(.25, .95)):
    """A tapering arm with suckers along one edge."""
    c = smooth(pts, 10, False)
    n = len(c) - 1
    a, b = [], []
    for i, (x, y) in enumerate(c):
        p, q = c[max(i - 1, 0)], c[min(i + 1, n)]
        k = math.dist(p, q) or 1
        nx, ny = -(q[1] - p[1]) / k, (q[0] - p[0]) / k
        h = (w0 + (w1 - w0) * (i / n) ** .8) / 2
        a.append((x + nx * h, y + ny * h))
        b.append((x - nx * h, y - ny * h))
    tip = [(c[-1][0] + (c[-1][0] - c[-2][0]) * .8, c[-1][1] + (c[-1][1] - c[-2][1]) * .8)]
    shape = a + tip + b[::-1]
    o = [fill(shape, NIGHT), G("wash", fill(shape, WATER), fill(shape, tone, .62))]
    dots = []
    d, last = 0, -99
    for i in range(1, n):
        d += math.dist(c[i], c[i - 1])
        t = i / n
        r = (w0 + (w1 - w0) * t ** .8) * .15
        if suckers[0] < t < suckers[1] and d - last > r * 3.3 and r > .9:
            last = d
            e = (a if side > 0 else b)[i]
            x, y = c[i][0] + (e[0] - c[i][0]) * .56, c[i][1] + (e[1] - c[i][1]) * .56
            dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{PALE}" fill-opacity=".55" stroke="{PALE}" stroke-width="1"/>')
    o.append(G("pen", *dots, chalk(a, 2.4, rnd, taper=(.7, .5)), chalk(b, 2.4, rnd, taper=(.7, .5)), chalk([a[-1]] + tip + [b[-1]], 2, rnd, taper=(1, 1))))
    return "".join(o)


def octopus_back(rnd):
    """Everything behind the laptop: resting arms, the head, the glasses."""
    at = lambda *q: [(OX + x, OY + y) for x, y in q]  # noqa: E731
    o = [tentacle(at((-40, 60), (-96, 118), (-104, 168), (-62, 186), (-40, 172), (-52, 162)), 30, 7, rnd, 1, WATER),
         tentacle(at((44, 60), (92, 120), (112, 170), (160, 188), (186, 170), (172, 156), (160, 166)), 30, 6, rnd, -1, WATER),
         # one arm scratches the head
         tentacle(at((-46, 44), (-98, 34), (-128, -16), (-112, -74), (-74, -96), (-54, -82), (-66, -70)), 29, 7, rnd, 1)]
    head = smooth(at((-56, 44), (-60, 14), (-74, -20), (-84, -66), (-62, -116), (-12, -140), (44, -130), (80, -92), (84, -44), (66, -8), (58, 18), (56, 46), (0, 60)), 9)
    o.append(fill(head, NIGHT))
    o.append(G("wash", fill(head, WATER), fill(head, MIST, .60), fill(smooth(at((-70, -30), (-78, -72), (-54, -112), (-10, -132), (6, -96), (-24, -60), (-40, -20))), PALE, .42),
               fill(smooth(at((30, -128), (76, -92), (80, -40), (58, 0), (52, 40), (20, 40), (44, -20), (52, -70))), "#0f2a34", .55)))
    hat = []
    for i in range(30):                          # pencil on the shaded side
        t = i / 29
        x, y = 34 + 44 * math.sin(math.pi * (t * .8 + .1)), -118 + 150 * t
        hat.append(chalk(at((x, y), (x - 7, y + 9), (x - 20, y + 16)), 1.4, rnd, PALE, taper=(.4, .1)))
    o.append(G("pencil", *hat, op=.7))
    o.append(G("pencil", chalk(smooth(at((-68, -52), (-60, -92), (-32, -118)), 7, False), 6, rnd, CHALK, taper=(.2, .2)), chalk(smooth(at((-70, -32), (-71, -40)), 5, False), 5, rnd, CHALK)))
    o.append(G("pen", chalk(head[:-10], 3, rnd, PALE), chalk([(x * 1.0 + 3, y - 4) for x, y in head[36:78]], 1.4, rnd, PALE),
               *[chalk(smooth(at(*[(x + r * math.cos(t), y + r * .8 * math.sin(t)) for t in (j * 1.05 for j in range(6))]), 4), 1.4, rnd, PALE, closed=True) for x, y, r in ((12, -108, 7), (32, -96, 4.5), (-6, -86, 4), (50, -74, 6), (30, -66, 3.5), (-30, -98, 3.5))]))
    # the tip of the scratching arm, over the head
    o.append(tentacle(at((-108, -78), (-88, -98), (-62, -90), (-52, -70), (-64, -60)), 15, 6, rnd, 1, suckers=(0, 0)))
    # eyes behind round glasses, looking down at the screen
    for q in (-1, 1):
        ex, ey = OX + q * 29, OY + 2
        ring = lambda r, k=1: [(ex + r * math.cos(j * math.pi / 14), ey + r * k * math.sin(j * math.pi / 14)) for j in range(28)]  # noqa: E731,B023
        o.append(G("pen", fill(ring(17), "#e6f0ee"), chalk(ring(17), 1.8, rnd, NIGHT, closed=True)) + f'<rect x="{ex - 9.500}" y="{ey + 3}" width="17" height="8.500" rx="4" fill="{NIGHT}"/><circle cx="{ex - 5}" cy="{ey + 5.500}" r="2" fill="{CHALK}"/>'
                 + G("pen", chalk(ring(24, .98), 3.4, rnd, CHALK, closed=True)))
    o.append(G("pen", chalk(smooth(at((-6, -2), (0, -6), (6, -2)), 5, False), 3.4, rnd, CHALK, taper=(1, 1)), chalk(at((-53, 0), (-64, -4)), 3, rnd, CHALK), chalk(at((53, 0), (62, -4)), 3, rnd, CHALK),
               chalk(smooth(at((-46, -30), (-32, -36), (-16, -31)), 5, False), 3.4, rnd), chalk(smooth(at((14, -34), (28, -41), (44, -36)), 5, False), 3.4, rnd)))
    # an arm with a book, and two that go round the laptop
    bx, by = 1016, 214
    left = smooth([(bx, by + 34), (bx - 18, by + 24), (bx - 44, by + 28), (bx - 50, by - 26), (bx - 22, by - 32), (bx - 2, by - 22)], 6, False)
    right = smooth([(bx, by + 34), (bx + 18, by + 22), (bx + 42, by + 22), (bx + 46, by - 32), (bx + 20, by - 34), (bx - 2, by - 22)], 6, False)
    page = "#c3d6d6"
    o.append(tentacle([(OX + 46, OY + 46), (OX + 86, OY + 78), (OX + 132, OY + 74), (bx - 6, by + 50), (bx + 6, by + 34)], 28, 13, rnd, 1, suckers=(.1, .85)))
    o.append(fill(left, NIGHT) + fill(right, NIGHT) + G("wash", fill(left, page), fill(right, page, .8)) + G("pen", chalk(left + [left[0]], 2.4, rnd, CHALK, taper=(1, 1)), chalk(right + [right[0]], 2.4, rnd, CHALK, taper=(1, 1)),
             *[chalk([(bx - 42 + 1.2 * k, by - 15 + 9 * k), (bx - 25, by - 19 + 9 * k), (bx - 9, by - 11 + 9 * k)], 1.7, rnd, WATER) for k in range(4)], *[chalk([(bx + 7, by - 12 + 9 * k), (bx + 22, by - 21 + 9 * k), (bx + 38 - 6 * (k == 3), by - 21 + 9 * k)], 1.7, rnd, WATER) for k in range(4)]))
    o.append(tentacle([(bx - 2, by + 52), (bx + 12, by + 40), (bx + 8, by + 22), (bx - 4, by + 20)], 14, 7, rnd, 1, suckers=(0, 0)))
    for q in (-1, 1):
        o.append(tentacle(at((q * 40, 40), (q * 80, 46), (q * 99, 66), (q * 93, 96)), 28, 19, rnd, q, suckers=(.35, .9)))
    return "".join(o)


def lids():
    o = ""
    for q in (-1, 1):
        ex, ey = OX + q * 29, OY + 2
        o += fill([(ex + 17.5 * math.cos(j * math.pi / 14), ey + 17.5 * math.sin(j * math.pi / 14)) for j in range(28)], MIST) + brush([(ex - 14, ey + 5), (ex, ey + 11), (ex + 14, ey + 5)], 2.4, random.Random(1), fill=NIGHT)
    return o


def desk(rnd):
    """A slab on two piles of stones, the laptop from behind and a mug with an arm round it."""
    o = []
    for x, y, a, b in ((754, 401, 50, 15), (748, 376, 39, 14), (1012, 402, 47, 14), (1018, 380, 40, 12), (1009, 363, 31, 9)):
        s = smooth([(x - a, y + b * .5), (x - a * .92, y - b * .7), (x - a * .4, y - b), (x + a * .5, y - b * .92), (x + a * .96, y - b * .5), (x + a, y + b * .6), (x + a * .4, y + b), (x - a * .6, y + b)], 6)
        o.append(fill(s, NIGHT) + G("wash", fill(s, WATER), fill(s, MIST, .5)) + G("pen", chalk(s, 2.2, rnd, closed=True)) + G("pencil", *[chalk([(x + a * .3 + 5 * k, y - b * .2), (x + a * .3 - 3 + 5 * k, y + b * .6)], 1.4, rnd) for k in range(4)]))
    slab = smooth([(690, DESK + 2), (760, DESK - 3), (880, DESK), (1000, DESK - 3), (1064, DESK + 3), (1058, DESK + 17), (960, DESK + 21), (820, DESK + 19), (700, DESK + 18)], 7)
    o.append(fill(slab, NIGHT) + G("wash", fill(slab, WATER), fill(slab, MIST, .85)) + G("pen", chalk(slab, 2.6, rnd, closed=True)) + G("pencil", *[chalk([(704 + 11.5 * k, DESK + 9), (700 + 11.5 * k, DESK + 17)], 1.5, rnd) for k in range(31)]))
    lid = [(OX - 74, DESK - 88), (OX + 74, DESK - 88), (OX + 80, DESK - 4), (OX - 80, DESK - 4)]
    base = [(OX - 92, DESK - 5), (OX + 92, DESK - 5), (OX + 88, DESK + 3), (OX - 88, DESK + 3)]
    loop = lambda p: p + [p[0]]  # noqa: E731
    o.append(fill(lid, NIGHT) + G("wash", fill(lid, "#2a4d5a"), fill([(OX - 74, DESK - 88), (OX - 10, DESK - 88), (OX - 48, DESK - 4), (OX - 80, DESK - 4)], PALE, .28)) + fill(base, "#2f5563")
             + G("pen", chalk(loop(lid), 3, rnd, CHALK, taper=(1, 1)), chalk(loop(base), 2.2, rnd, CHALK, taper=(1, 1))))
    # the mug
    mx = 736
    mug = [(mx - 19, DESK - 42), (mx + 19, DESK - 42), (mx + 17, DESK - 2), (mx - 17, DESK - 2)]
    o.append(G("pen", brush(smooth([(mx - 18, DESK - 34), (mx - 35, DESK - 32), (mx - 34, DESK - 14), (mx - 17, DESK - 12)], 6, False), 6, rnd, fill=PALE, taper=(1, 1)))
             + fill(mug, NIGHT) + G("wash", fill(mug, PALE, .8)) + G("pen", chalk(loop(mug), 2.6, rnd, CHALK, taper=(1, 1)), chalk(smooth([(mx - 19, DESK - 42), (mx, DESK - 37), (mx + 19, DESK - 42)], 6, False), 2, rnd, CHALK)))
    # an arm round the mug
    o.append(tentacle([(OX - 82, DESK - 30), (OX - 98, DESK - 6), (OX - 118, DESK - 12), (mx + 14, DESK - 26), (mx - 6, DESK - 18), (mx - 16, DESK - 22)], 19, 7, rnd, -1, suckers=(.1, .6)))
    return "".join(o)


def typing(q):
    """The end of an arm that comes round the laptop and taps the keys."""
    return tentacle([(q * 34, -46), (q * 40, -22), (q * 24, -6), (q * 6, -6), (-q * 4, 0)], 19, 7, random.Random(5 + q), q, suckers=(.1, .8))


def lure(rnd, glow):
    """The real thing: a soft swelling at the end of the rod, full of glowing bacteria, with a fringe of thin threads."""
    neck = smooth([(-3, -30), (-4, -18), (-13, -8), (-19, 6), (-15, 20), (-4, 26), (6, 25), (16, 18), (19, 4), (12, -9), (4, -18), (3, -30)], 7, False)
    core = smooth([(-10, 6), (-7, -3), (2, -6), (10, 0), (10, 10), (3, 17), (-6, 15)], 7)
    o = []
    for x, y, dx, l, w in ((-15, 16, -13, 24, 2.2), (-9, 23, -7, 34, 2.6), (-1, 26, 1, 27, 2), (6, 25, 8, 38, 2.6), (13, 20, 13, 25, 2.2), (-18, 4, -17, 13, 1.8), (18, 2, 17, 14, 1.8)):
        c = smooth([(x, y), (x + dx * .35 - 3, y + l * .4), (x + dx * .8 + 2, y + l * .72), (x + dx, y + l)], 7, False)
        o.append(brush(c, w, rnd, taper=(1, .3), fill=PALE) + f'<circle cx="{x + dx:.1f}" cy="{y + l:.1f}" r="{w * .95:.1f}" fill="{CHALK}"/>')
    o.append(fill(neck, WATER) + fill(neck, "#cfe6e0", .35 + .35 * glow) + fill(core, "#f6fdf8", .45 + .55 * glow) + brush(neck, 2.4, rnd, taper=(1, 1), fill=CHALK))
    o.append("".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{CHALK}" fill-opacity=".8"/>' for x, y, r in ((-13, 9, 1.5), (14, 11, 1.7), (-8, -7, 1.3), (9, -8, 1.2), (12, 18, 1.2), (-9, 19, 1.3))))
    return "".join(o)


def picture(st, now, days, bake=None):
    week = st.get("weekly", 0)
    glow = .35 + .65 * min(1, week / 25)                       # a busy week makes a bright lamp
    sheet = lambda b, w, h, vb: f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{vb}"><defs>{DEFS}</defs>{b}</svg>'  # noqa: E731
    if bake is None:
        put = lambda sv, x, y, w, h, al=True: f'<svg x="{x}" y="{y}" width="{w}" height="{h}"' + sv[sv.index(" viewBox"):]  # noqa: E731
    else:
        put = lambda sv, x, y, w, h, al=True: f'<image href="{bake(sv, w, h, al)}" x="{x}" y="{y}" width="{w}" height="{h}"/>'  # noqa: E731
    rnd = random.Random(21)
    dark = [f'<rect width="{W}" height="{H}" fill="{NIGHT}"/>']
    pools = []
    for _ in range(16):
        x, y, r = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(70, 190)
        pools.append(fill(smooth([(x + r * rnd.uniform(.7, 1.2) * math.cos(t), y + r * .6 * rnd.uniform(.7, 1.2) * math.sin(t)) for t in (j * math.pi / 4 for j in range(8))]), rnd.choice([WATER, "#0a1a20", "#16303a"]), .5))
    dark.append(G("wash", *pools))
    rain = [chalk([(x + 5, y), (x + 2, y + l * .5), (x, y + l)], rnd.uniform(3, 5), rnd, "#1d3d48", taper=(.5, .5)) for x, y, l in ((rnd.uniform(0, W), rnd.uniform(-20, 380), rnd.uniform(40, 80)) for _ in range(520))]
    dark.append(G("pencil", *rain, op=.7))
    dark.append(bottom(rnd))
    rb = random.Random(31)
    dark.append(octopus_back(rb))
    o = [put(sheet("".join(dark), W, H, f"0 0 {W} {H}"), 0, 0, W, H, False)]

    lx, ly = FX + LX, FY + LY
    tint = "#dcefe9"
    o.append(f'<g class="blink2">{lids()}</g>')
    o.append(put(sheet(desk(random.Random(33)), 440, 260, "660 160 440 260"), 660, 160, 440, 260))
    for k, q in enumerate((-1, 1)):
        o.append(f'<g transform="translate({OX + q * 58} {DESK - 4})"><g class="tap" style="animation-delay:-{k * .5}s">{put(sheet(typing(q), 110, 80, "-55 -62 110 80"), -55, -62, 110, 80)}</g></g>')
    o.append(f'<g class="swim"><circle cx="{lx}" cy="{ly}" r="330" fill="url(#lamp)" opacity="{glow:.2f}"/><g class="pulse"><circle cx="{lx}" cy="{ly}" r="96" fill="url(#lamp)" opacity="{glow:.2f}"/></g>'
             f'<g transform="translate({FX - 160} {FY - 4})"><g class="wag">{put(sheet(tail(random.Random(3)), 110, 140, "-92 -78 110 140"), -92, -78, 110, 140)}</g></g>')
    o.append(f'<g transform="translate({FX} {FY})">{put(sheet(fish(random.Random(5)), 470, 350, "-190 -226 470 350"), -190, -226, 470, 350)}<g class="blink">{eyelid()}</g></g>')
    o.append(f'<g transform="translate({lx} {ly - 34})"><g class="sway"><g transform="translate(0 28)">{lure(random.Random(9), glow)}</g></g></g></g>')

    # specks of marine snow
    r3 = random.Random(4)
    for k in range(3):
        dots = "".join(f'<circle cx="{r3.uniform(10, W - 10):.0f}" cy="{r3.uniform(-20, 360):.0f}" r="{r3.choice([1.1, 1.5, 2.1])}"/>' for _ in range(13))
        o.append(f'<g class="snow" fill="{PALE}" style="animation-delay:-{k * 6}s">{dots}</g>')
    for k, (x, r) in enumerate(((732, 5), (742, 3.500), (727, 3))):      # tea, but under water
        o.append(f'<g class="up" style="animation-delay:-{k * 1.4:.1f}s"><circle cx="{x}" cy="{DESK - 52}" r="{r}" fill="none" stroke="{PALE}" stroke-width="1.500"/></g>')

    def wave(name, sec, fn, kind="alternate", ease=True):      # one shared beat of 0.1 s, as in jelly.py
        q = lambda p: (1 - math.cos(math.pi * p / 10)) / 2 if ease else p / 10  # noqa: E731
        return f"@keyframes {name}{{" + "".join(f"{p * 10}%{{{fn(q(p))}}}" for p in range(11)) + f"}}.{name}{{animation:{name} {sec}s steps({sec}) infinite {kind}}}"
    style = (wave("swim", 5, lambda q: f"transform:translate({12 * q:.2f}px,{-9 * q:.2f}px)") + wave("wag", 1, lambda q: f"transform:scaleX({1 - .16 * q:.3f}) skewY({-4 + 8 * q:.2f}deg)")
             + wave("sway", 3, lambda q: f"transform:rotate({-6 + 12 * q:.2f}deg)") + wave("pulse", 2, lambda q: f"opacity:{1 - .35 * q:.3f}")
             + wave("snow", 18, lambda q: f"transform:translate({10 * math.sin(q * 7):.1f}px,{70 * q:.1f}px);opacity:{min(.8, q * 5, (1 - q) * 5):.2f}", "normal", False)
             + wave("tap", 1, lambda q: f"transform:translateY({-7 * math.sin(math.pi * 3 * q) ** 2:.1f}px)", "normal", False)
             + wave("up", 4, lambda q: f"transform:translate({5 * math.sin(q * 8):.1f}px,{-58 * q:.1f}px);opacity:{min(1, q * 6, (1 - q) * 3):.2f}", "normal", False)
             + ".blink2{animation:blink 7s step-end infinite -3s;opacity:0}.blink{animation:blink 6s step-end infinite;opacity:0}@keyframes blink{0%{opacity:0}96%{opacity:1}99%{opacity:0}}"
             "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    alt = "Deep under water an octopus in round glasses types on a laptop, with a mug and a book in its other arms. An anglerfish lights the desk with its lure."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img"><title>{alt}</title>'
            f'<defs><clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath><radialGradient id="lamp"><stop offset="0" stop-color="{tint}" stop-opacity=".62"/><stop offset=".35" stop-color="{tint}" stop-opacity=".20"/><stop offset="1" stop-color="{tint}" stop-opacity="0"/></radialGradient></defs>'
            f'<style>{style}</style><g clip-path="url(#card)">{"".join(o)}</g></svg>')

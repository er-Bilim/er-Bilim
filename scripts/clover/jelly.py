"""The profile picture: a moon jelly under water, pencil and thin watercolour on grey-green paper.

A moon jelly really does carry a four-leaf shape in its bell; about one day in ten it turns green.
The dark pencilled deep at the bottom is the last year of contributions: one column of strokes a day, the higher the more.
"""
import math
import random

import typo
from typo import text

typo.FONTS["rubik"] = ("Rubik.ttf", {"wght": 440})
typo.FONTS["rubikM"] = ("Rubik.ttf", {"wght": 560})
typo.FONTS["rubikB"] = ("Rubik.ttf", {"wght": 800})

W, H = 1200, 1000
PAPER, INK, CHALK = "#c6d3d1", "#17262c", "#f4f9f7"
WASH, SLATE, DEEP = "#8db4bf", "#5f7f8b", "#1f3c46"
GREEN = "#3f9a55"
SURF = 742                                   # where the deep begins on a day without commits

DEFS = """
<filter id="pencil" x="-5%" y="-5%" width="110%" height="110%" color-interpolation-filters="sRGB">
  <feTurbulence type="fractalNoise" baseFrequency=".62 .5" numOctaves="2" seed="3" result="n"/>
  <feColorMatrix in="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 5.2 0 0 -1.85" result="a"/>
  <feComposite in="SourceGraphic" in2="a" operator="in"/>
</filter>
<filter id="pen" x="-5%" y="-5%" width="110%" height="110%">
  <feTurbulence type="fractalNoise" baseFrequency=".045" numOctaves="2" seed="8"/>
  <feDisplacementMap in="SourceGraphic" scale="2.6" xChannelSelector="R" yChannelSelector="G"/>
</filter>
<filter id="wash" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB">
  <feTurbulence type="fractalNoise" baseFrequency=".013" numOctaves="3" seed="5" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="15" xChannelSelector="R" yChannelSelector="G" result="d"/>
  <feGaussianBlur in="d" stdDeviation="3.2" result="b"/>
  <feComposite in="d" in2="b" operator="arithmetic" k2="1" k3="-.92" result="rim"/>
  <feTurbulence type="fractalNoise" baseFrequency=".02 .03" numOctaves="4" seed="21" result="p"/>
  <feColorMatrix in="p" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.5 0 0 0 .06" result="pa"/>
  <feComposite in="d" in2="pa" operator="in" result="body"/>
  <feMerge><feMergeNode in="body"/><feMergeNode in="rim"/></feMerge>
</filter>
<filter id="wash2" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB">
  <feTurbulence type="fractalNoise" baseFrequency=".012" numOctaves="2" seed="5" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="9" xChannelSelector="R" yChannelSelector="G" result="d"/>
  <feGaussianBlur in="d" stdDeviation="2.4" result="b"/>
  <feComposite in="d" in2="b" operator="arithmetic" k2="1" k3="-.9" result="rim"/>
  <feMerge><feMergeNode in="d"/><feMergeNode in="rim"/></feMerge>
</filter>
<filter id="paper" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
  <feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="2" result="n"/>
  <feDiffuseLighting in="n" surfaceScale=".16" diffuseConstant="1.10" lighting-color="#fff" result="l"><feDistantLight azimuth="225" elevation="62"/></feDiffuseLighting>
  <feComposite in="l" in2="SourceGraphic" operator="arithmetic" k1="1.03" k2="0" k3="0" k4="0"/>
</filter>
"""


def resample(pts, step):
    out = [pts[0]]
    acc = 0
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        if not d:
            continue
        t = step - acc
        while t <= d:
            out.append((a[0] + (b[0] - a[0]) * t / d, a[1] + (b[1] - a[1]) * t / d))
            t += step
        acc = (acc + d) % step
    if math.dist(out[-1], pts[-1]) > .4:
        out.append(pts[-1])
    return out


def smooth(pts, n=8, closed=True):
    """Catmull-Rom curve through the points."""
    out, N = [], len(pts)
    for i in range(N if closed else N - 1):
        g = lambda k: pts[(i + k) % N] if closed else pts[min(max(i + k, 0), N - 1)]  # noqa: E731,B023
        p0, p1, p2, p3 = g(-1), g(0), g(1), g(2)
        for j in range(n):
            t = j / n
            out.append(tuple(.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)))
    return out if closed else out + [pts[-1]]


def outline(word, x, y, size):
    """The word as one flattened path, ready to be washed and inked. Returns (path, right edge)."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    gs, cmap, upm = typo._font("rubikB")
    k = size / upm
    d = []
    for ch in word:
        gl = gs[cmap[ord(ch)]]
        pen = DecomposingRecordingPen(gs)
        gl.draw(pen)
        cur, cs = None, []
        for op, a in pen.value:
            if op == "moveTo":
                cs.append([a[0]])
                cur = a[0]
            elif op == "lineTo":
                cs[-1].append(a[0])
                cur = a[0]
            elif op in ("qCurveTo", "curveTo"):
                pts = [cur] + list(a)
                if op == "qCurveTo":
                    quads, q0 = [], pts[0]
                    for i in range(1, len(pts) - 1):
                        e = pts[i + 1] if i == len(pts) - 2 else ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)
                        quads.append((q0, pts[i], e))
                        q0 = e
                    for q0, q1, q2 in quads:
                        cs[-1] += [tuple((1 - t) ** 2 * q0[j] + 2 * t * (1 - t) * q1[j] + t * t * q2[j] for j in (0, 1)) for t in (.25, .5, .75, 1)]
                else:
                    cs[-1] += [tuple((1 - t) ** 3 * pts[0][j] + 3 * t * (1 - t) ** 2 * pts[1][j] + 3 * t * t * (1 - t) * pts[2][j] + t ** 3 * pts[3][j] for j in (0, 1)) for t in (.2, .4, .6, .8, 1)]
                cur = a[-1]
        for c in cs:
            pts = [(x + px * k, y - py * k) for px, py in c]
            pts = resample(pts + [pts[0]], 12)[:-1]
            d.append("M" + "L".join(f"{px:.1f} {py:.1f}" for px, py in pts) + "Z")
        x += gl.width * k * .985
    return "".join(d), x


def T(s, x, y, size, fill=INK, anchor="start", kind="rubik"):
    return text(s, x, y, size, fill, anchor, kind)[0]


def width(s, size, kind="rubik"):
    return text(s, 0, 0, size, INK, "start", kind)[1]


def G(f, *parts, op=1, extra=""):
    return f'<g filter="url(#{f})"' + (f' opacity="{op}"' if op != 1 else "") + f" {extra}>" + "".join(parts) + "</g>"


def brush(pts, w, rnd, taper=(.35, .2), wob=.3, closed=False, fill=INK, step=4.5):
    """A stroke with weight, sampled finely enough to stay round in tight curls."""
    if closed:
        pts = pts + [pts[0]]
    length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    if length < 1.5:
        return ""
    p = resample(pts, max(1.4, min(step, length / 10)))
    n = len(p)
    ph, a_, b_ = rnd.uniform(0, 6.3), [], []
    dx = dy = 0
    for i, (x, y) in enumerate(p):
        q, r = p[max(i - 1, 0)], p[min(i + 1, n - 1)]
        d = math.dist(q, r) or 1
        nx, ny = -(r[1] - q[1]) / d, (r[0] - q[0]) / d
        t = i / max(n - 1, 1)
        k = .85 + .15 * math.sin(2 * math.pi * t + ph) if closed else min(1, taper[0] + (1 - taper[0]) * t / .28, taper[1] + (1 - taper[1]) * (1 - t) / .28)
        h = max(.3, w * k * (.92 + .14 * math.sin(t * length / 38 + ph)) / 2)
        dx, dy = dx * .8 + rnd.uniform(-wob, wob) * .55, dy * .8 + rnd.uniform(-wob, wob) * .55      # the hand drifts, it does not tremble
        a_.append(f"{x + nx * h + dx:.1f} {y + ny * h + dy:.1f}")
        b_.append(f"{x - nx * h + dx:.1f} {y - ny * h + dy:.1f}")
    return f'<path d="M{"L".join(a_ + b_[::-1])}Z" fill="{fill}"/>'


def fill(pts, c, op=1):
    return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in pts)}Z" fill="{c}"' + (f' opacity="{op}"' if op != 1 else "") + "/>"


def pen(pts, w, rnd, c=INK, tp=(.25, .15), blot=0):
    """A quick pen line; now and then it leaves a drop where it stopped."""
    s = brush(pts, w, rnd, taper=tp, wob=.25, fill=c)
    if blot and rnd.random() < blot:
        x, y = pts[-1] if rnd.random() < .6 else pts[len(pts) // 2]
        s += f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{w * rnd.uniform(.8, 1.3):.1f}" ry="{w * rnd.uniform(.7, 1.1):.1f}" fill="{c}"/>'
    return s


# ------------------------------------------------------------------ the jelly

def flow(x0, y0, length, ph, amp, drift, pinch=.35, n=30, cx=0):
    """A line that hangs in the water and is carried off by the current."""
    out = []
    for i in range(n + 1):
        t = i / n
        x = cx + (x0 - cx) * (1 - pinch * t) + amp * t ** .8 * math.sin(2 * math.pi * (t * 1.15) + ph) + drift * t ** 1.7
        out.append((x, y0 + length * (t - .06 * math.sin(math.pi * t))))
    return out


def rim(a, b, lobes=16, depth=9, n=6):
    """The scalloped margin of the bell, all the way round (front half first)."""
    pts = []
    for i in range(lobes * n):
        t = 2 * math.pi * i / (lobes * n)
        k = abs(math.sin(lobes * t / 2)) ** .7
        pts.append((a * math.cos(t), b * math.sin(t) + depth * k * (.4 + .6 * max(0, math.sin(t))) - depth * .3))
    return pts


def dome(a, b, h):
    return [(-a * math.cos(math.pi * i / 40) * (1 - .05 * math.sin(math.pi * i / 40)), -h * math.sin(math.pi * i / 40) ** .82) for i in range(41)]


def tentacles(a, b, rnd, n, ln, drift, front):
    lines, washes = [], []
    for i in range(n):
        t = math.pi * (i + rnd.uniform(.2, .8)) / n
        x, y = -a * .97 * math.cos(t), (b if front else -b) * math.sin(t) * .9 + 4
        l = ln * rnd.uniform(.5, 1) * (.8 + .3 * math.sin(t))
        p = flow(x, y, l, rnd.uniform(-.5, .5) + x / a * .7, a * rnd.uniform(.08, .17), drift * rnd.uniform(.8, 1.15))
        lines.append(pen(p, rnd.choice([1.2, 1.5, 2.1]) * (1 if a > 100 else .75), rnd, blot=.16, tp=(.6, .1)))
        if i % 5 == 2:                       # some of them are only colour
            q = flow(x + 8, y, l * .9, rnd.uniform(-.6, .6) + x / a * .7, a * .17, drift)
            w = a * rnd.uniform(.03, .055)
            washes.append(brush(q, w, rnd, taper=(.4, .1), wob=0, fill=rnd.choice([WASH, SLATE])))
    return "".join(washes), "".join(lines)


def arms(a, rnd, ln, drift):
    """Four frilled mouth-arms: a translucent ribbon between two ruffled pen lines."""
    w_, l_ = [], []
    for k, x in enumerate((-.34, -.12, .12, .34)):
        c = flow(a * x, 6, ln * (.92, 1, .86, .74)[k], .5 * k - .4, a * .19, drift * (1, .85, 1.1, .9)[k], n=150)
        e1, e2 = [], []
        n = len(c) - 1
        for i, (px, py) in enumerate(c):
            t = i / n
            p, q = c[max(i - 1, 0)], c[min(i + 1, n)]
            d = math.dist(p, q) or 1
            nx, ny = -(q[1] - p[1]) / d, (q[0] - p[0]) / d
            h = (a * .10) * (1 - t) ** .6 * (.75 + .25 * math.sin(t * 9 + k))
            r1, r2 = h + a * .034 * math.sin(i * .62 + 1.2 * math.sin(i * .11 + k)) * (1 - t * .7), h + a * .034 * math.sin(i * .70 + 2 + 1.2 * math.sin(i * .13)) * (1 - t * .7)
            e1.append((px + nx * r1, py + ny * r1))
            e2.append((px - nx * r2, py - ny * r2))
        e1, e2 = smooth(e1, 2, False), smooth(e2, 2, False)
        w_.append(fill(e1 + e2[::-1], (WASH, SLATE, WASH, SLATE)[k], .5))
        l_.append(pen(e1, 2 if a > 100 else 1.2, rnd, tp=(.6, .1)) + pen(e2, 1.6 if a > 100 else 1, rnd, tp=(.6, .1)) + pen(c[5:110], 1.2, rnd, tp=(.3, .1)))
    return "".join(w_), "".join(l_)


def leaf4(s, c, line, rnd, lucky, squash=.56):
    """The four horseshoes of a moon jelly, seen at an angle."""
    out, pens = [], []
    for k in range(4):
        a = math.radians(45 + 90 * k + 6)
        ca, sa = math.cos(a), math.sin(a)
        P = lambda u, v: ((u * ca - v * sa) * s, (u * sa + v * ca) * s * squash)  # noqa: E731,B023
        outer = smooth([P(*q) for q in ((.10, 0), (.30, -.36), (.66, -.50), (.98, -.34), (.92, 0), (.98, .34), (.66, .50), (.30, .36))], 6)
        inner = smooth([P(*q) for q in ((.34, 0), (.46, -.19), (.66, -.27), (.80, -.16), (.76, 0), (.80, .16), (.66, .27), (.46, .19))], 6)
        out.append(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in outer)}Z' + ("" if lucky else f'M{"L".join(f"{x:.1f} {y:.1f}" for x, y in inner)}Z') + f'" fill="{c}" fill-rule="evenodd"/>')
        pens.append(brush(outer, line, rnd, closed=True, wob=.3, fill=INK) + brush(inner, line * .6, rnd, closed=True, wob=.3, fill=INK))
        pens += [brush([P(.40 + .07 * j, .30 * q), P(.44 + .08 * j, .43 * q)], line * .5, rnd, fill=INK) for j in range(5) for q in (-1, 1)]
    return "".join(out), "".join(pens)


def bell(a, rnd, lucky, detail=1):
    b, h = a * .27, a * .80
    d, r = dome(a, b, h), rim(a, b)
    front = [p for p in r[:len(r) // 2 + 1]]
    body = d + front
    o = [fill(body, PAPER, .55)]                              # a little of the paper back, the water behind shows through
    # washes: two pools that overlap, a darker one under the crown
    o.append(G("wash", fill(body, WASH, .50), fill(smooth([(-a * .9, -a * .05), (-a * .7, -h * .62), (-a * .2, -h * .93), (a * .05, -h * .6), (-a * .25, -a * .1), (-a * .5, a * .16)]), SLATE, .38),
               fill(smooth([(a * .30, -h * .86), (a * .80, -h * .5), (a * .93, a * .02), (a * .55, a * .2), (a * .62, -h * .3)]), WASH, .55)))
    cy = -h * .43
    # canals: fine pencil lines from the clover to the margin
    lines = []
    if detail:
        for i in range(74):
            t = 2 * math.pi * i / 74 + rnd.uniform(-.02, .02)
            x1, y1 = a * .52 * math.cos(t), cy + a * .29 * math.sin(t)
            x2, y2 = a * .95 * math.cos(t), (b if math.sin(t) > 0 else h * .52) * math.sin(t) * .96 + (0 if math.sin(t) > 0 else cy * .55)
            if math.sin(t) < 0:
                x2, y2 = a * .90 * math.cos(t), cy + (h * .53) * math.sin(t)
            mx, my = (x1 + x2) / 2 * 1.03, (y1 + y2) / 2 + (-6 if math.sin(t) > 0 else -3)
            lines.append(brush(smooth([(x1, y1), (mx, my), (x2, y2)], 6, False), 1.5, rnd, taper=(.2, .5), wob=.2))
            if i % 3 == 0:
                lines.append(brush([(mx, my), ((mx + x2) / 2 + 6, (my + y2) / 2), (x2 + 9 * (1 if i % 2 else -1), y2)], 1.1, rnd, wob=.2))
    o.append(G("pencil", *lines, op=.75))
    w4, p4 = leaf4(a * .47, GREEN if lucky else SLATE, max(1.6, a * .013), rnd, lucky)
    at = f'transform="translate({-a * .02:.1f} {cy:.1f})"'
    o.append(f"<g {at}>" + G("wash", w4, op=.95 if lucky else .8) + (G("wash", w4, op=.7) if lucky else "") + G("pen", p4) + "</g>")
    # contour: two passes that do not quite agree
    lw = max(2, a * .017)
    o.append(G("pen", pen(d, lw, rnd, tp=(.4, .5)), pen([(x * 1.012 + 2, y * 1.02 - 3) for x, y in d[5:31]], lw * .5, rnd),
               pen(front, lw * .95, rnd, tp=(.6, .5)), pen([(x * .93, y * .9 - 7) for x, y in front[4:-4]], lw * .5, rnd)))
    # chalk light on the crown
    o.append(G("pencil", brush(smooth([(-a * .66, -h * .55), (-a * .46, -h * .76), (-a * .2, -h * .89)], 6, False), a * .035, rnd, fill=CHALK), brush(smooth([(-a * .74, -h * .38), (-a * .70, -h * .47)], 6, False), a * .03, rnd, fill=CHALK)))
    return "".join(o)


def small(a, seed, lucky=False):
    rnd = random.Random(seed)
    w1, l1 = tentacles(a, a * .27, rnd, 9, a * 2.9, -a * .8, True)
    w2, l2 = arms(a, rnd, a * 2.3, -a * .75)
    return G("wash", w1, w2, op=.7) + G("pen", l1, l2, op=.85) + bell(a, rnd, lucky, 0)


# ------------------------------------------------------------------ the deep

def heights(days):
    """How far above SURF the pencil reaches on each day."""
    top = max((c for _, c in days), default=1) or 1
    return [168 * (c / top) ** .55 if c else 0 for _, c in days]


def deep(days, rnd):
    n = max(len(days), 1)
    step = (W + 16) / n
    hs = heights(days)
    env = [(-20, H + 20), (-20, SURF)] + [(i * step - 8, SURF + 16 - .72 * sum(hs[max(0, i - 4):i + 5]) / len(hs[max(0, i - 4):i + 5])) for i in range(0, n, 3)] + [(W + 20, SURF), (W + 20, H + 20)]
    o = [G("wash", fill(env, SLATE, .85))]
    pools = []
    for _ in range(26):
        x, y, r = rnd.uniform(0, W), rnd.uniform(SURF + 10, H), rnd.uniform(40, 130)
        pools.append(fill(smooth([(x + r * rnd.uniform(.7, 1.2) * math.cos(t), y + r * .6 * rnd.uniform(.7, 1.2) * math.sin(t)) for t in (j * math.pi / 4 for j in range(8))]), rnd.choice([DEEP, SLATE, "#33586a"]), .34))
    o.append(G("wash", *pools))
    o.append(G("wash", fill([(-20, SURF + 92), (300, SURF + 80), (700, SURF + 94), (W + 20, SURF + 82), (W + 20, H + 20), (-20, H + 20)], "#16323c", .72)))
    # pencil: the first row reaches as high as the day, the rows below fill the water like knitting
    marks = []
    for i, h in enumerate(hs):
        x = i * step - 8
        y = SURF - h + rnd.uniform(-3, 3)
        l = h + rnd.uniform(46, 74)
        lean = rnd.uniform(1, 6)
        marks.append(brush([(x + lean, y), (x + lean * .5 + rnd.uniform(-1, 1), y + l * .5), (x, y + l)], rnd.uniform(3.2, 5), rnd, taper=(.6, .5), wob=.3, fill=DEEP))
    for row in range(5):
        for i in range(0, int(W / 6.5) + 3):
            x, y = i * 6.5 + rnd.uniform(-2.4, 2.4) - 6, SURF + 30 + row * 48 + rnd.uniform(-14, 14)
            l = rnd.uniform(44, 74)
            marks.append(brush([(x + 6, y), (x + 3, y + l * .5), (x, y + l)], rnd.uniform(4, 7) * (1 if row < 2 else .8), rnd, taper=(.5, .5), wob=.3, fill=rnd.choice([DEEP, "#16303a", "#16303a"])))
    o.append(G("pencil", *marks, op=.86))
    return "".join(o)


def garland(days, rnd):
    """A chalk string over the deep: a pennant for every day (the last two months at most), a clover where one was found."""
    n = len(days)
    x0, x1 = 40, W - 40
    y = lambda x: 768 + 9 * math.sin(x / 61) + 15 * math.sin(x / 190 + 1)  # noqa: E731
    o = [brush([(x, y(x)) for x in range(x0 - 60, x1 + 61, 8)], 2.6, rnd, wob=.7, taper=(1, 1), fill=CHALK)]
    where = None
    for i, (d, lucky) in enumerate(days):
        x = x0 + (x1 - x0) * (i + .5) / n
        yy = y(x)
        if lucky:
            where = (x, yy)
            if i < n - 1:
                o.append(clover(x, yy + 20, 12, CHALK, rnd))
        else:
            s = min(9, (x1 - x0) / n * .32) * rnd.uniform(.8, 1.15)
            k = rnd.uniform(-3, 3)
            o.append(brush([(x - s, yy + 1), (x + k, yy + s * 2.3), (x + s, yy + 1)], 2, rnd, wob=.5, taper=(.8, .5), fill=CHALK))
    return "".join(o), (x0 + (x1 - x0) * (n - .5) / n, y(x1 - (x1 - x0) * .5 / n))


def clover(x, y, s, c, rnd, solid=False):
    o = []
    for k in range(4):
        a = math.radians(45 + 90 * k + 8)
        P = lambda u, v: (x + s * (u * math.cos(a) - v * math.sin(a)), y + s * (u * math.sin(a) + v * math.cos(a)))  # noqa: E731,B023
        l = smooth([P(0, 0), P(.55, -.48), P(1.05, -.42), P(.98, 0), P(1.05, .42), P(.55, .48)], 5)
        o.append((fill(l, c) if solid else "") + brush(l, 2, rnd, closed=True, wob=.3, fill=c))
    return "".join(o) + brush([(x, y), (x + s * .2, y + s), (x + s * .1, y + s * 1.7)], 2, rnd, fill=c)


def lettering(word, x, y, size, rnd):
    """The name: a wash that fills the letters loosely, and a pen outline that slipped a little to the side."""
    d, x2 = outline(word, x, y, size)
    d2, _ = outline(word, x + 6, y - 5, size)
    # the colour ran down and settled at the foot of the letters
    pool = smooth([(x - 20, y + 20), (x - 20, y - 46), (x + 70, y - 66), (x + 170, y - 34), (x + 260, y - 62), (x + 350, y - 40), (x2 + 20, y - 74), (x2 + 20, y + 20)], 8)
    pool2 = smooth([(x + 150, y - 150), (x + 260, y - 158), (x + 300, y - 96), (x + 230, y - 70), (x + 160, y - 96)], 8)
    return (f'<clipPath id="nm"><path d="{d}"/></clipPath>' + G("wash2", f'<path d="{d}" fill="{SLATE}" opacity=".72"/>') + f'<g clip-path="url(#nm)">{G("wash2", fill(pool, DEEP, .5), fill(pool2, DEEP, .28))}</g>'
            + G("pen", f'<path d="{d2}" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>'))


def bubble(x, y, r, rnd):
    c = [(x + r * math.cos(t) * rnd.uniform(.98, 1.02), y + r * math.sin(t) * rnd.uniform(.98, 1.02)) for t in (j * math.pi / 14 for j in range(28))]
    return brush(c, max(1.2, r * .09), rnd, closed=True, wob=.2) + brush([(x - r * .5, y - r * .25), (x - r * .3, y - r * .52), (x - r * .02, y - r * .62)], max(1.4, r * .13), rnd, fill=CHALK)


def picture(st, now, days, bake=None):
    today, lucky = days[-1]
    stats, rnd = st["stats"], random.Random(4)
    contrib = st.get("calendar", {}).get("days", [])
    wrap = lambda b, w, h, vb: f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{vb}"><defs>{DEFS}</defs>{b}</svg>'  # noqa: E731

    # ---- the sheet: everything that stands still
    s = [f'<rect width="{W}" height="{H}" fill="{PAPER}" filter="url(#paper)"/>']
    ribbons = []                                          # slow currents of colour, like loose hair in the ref water
    for x, y, l, am, dr, w, c in ((610, -30, 620, 60, -190, 26, WASH), (560, -30, 560, 46, -120, 13, SLATE), (1130, -30, 700, 70, -60, 24, WASH), (1180, 60, 600, 50, -90, 12, SLATE), (60, 300, 460, 40, 60, 20, WASH), (330, 330, 430, 44, -40, 13, WASH)):
        ribbons.append(brush(flow(x, y, l, x / 90, am, dr, 0, cx=x), w, rnd, wob=0, taper=(.3, .1), fill=c))
    s.append(G("wash", *ribbons, op=.42))
    loose = [pen(flow(x, y, l, x / 70, am, dr, 0, cx=x), w, rnd, blot=.6) for x, y, l, am, dr, w in ((640, -20, 560, 66, -180, 2), (655, -20, 420, 60, -120, 1.4), (1096, -20, 640, 64, -40, 2), (1150, 20, 520, 60, -70, 1.4), (90, 330, 380, 40, 40, 1.6), (350, 350, 360, 44, -30, 1.5))]
    s.append(G("pencil", *loose, op=.8))
    s.append(lettering("Bilim", 74, 238, 176, rnd))
    s.append(deep(contrib, rnd))
    gl, (tx, ty) = garland(days, rnd)
    s.append(G("pencil", gl))
    if lucky:
        s.append(G("pen", clover(tx, ty + 22, 15, "#7fd08c", rnd, True)))
    sheet = wrap("".join(s), W, H, f"0 0 {W} {H}")

    # ---- the jelly in parts, so that it can breathe
    a = 188
    r1, r2, r3 = random.Random(11), random.Random(12), random.Random(13)
    bx, by, bw, bh = -330, -190, 620, 760
    wb, lb = tentacles(a, a * .27, r1, 15, 470, -130, False)
    wa, la = arms(a, r2, 440, -120)
    wf, lf = tentacles(a, a * .27, r3, 21, 520, -150, True)
    vb = f"{bx} {by} {bw} {bh}"
    parts = [("a", wrap(G("wash", wb, op=.6) + G("pen", lb, op=.75) + G("wash", wa, op=.95) + G("pen", la), bw, bh, vb)),
             ("c", wrap(G("wash", wf, op=.75) + G("pen", lf), bw, bh, vb)), ("d", wrap(bell(a, random.Random(14), lucky), bw, 300, f"{bx} {by} {bw} 300"))]
    if bake is None:
        put = lambda sv, x, y, w, h, al=True: f'<svg x="{x}" y="{y}" width="{w}" height="{h}"' + sv[sv.index(" viewBox"):]  # noqa: E731
    else:
        put = lambda sv, x, y, w, h, al=True: f'<image href="{bake(sv, w, h, al)}" x="{x}" y="{y}" width="{w}" height="{h}"/>'  # noqa: E731
    o = [put(sheet, 0, 0, W, H, False)]
    o.append(f'<g class="s1"><g transform="translate(508 470) rotate(12)">{put(wrap(small(44, 5), 260, 250, "-150 -50 260 250"), -150, -50, 260, 250)}</g></g>')
    o.append(f'<g class="s2"><g transform="translate(1106 560) rotate(-10)">{put(wrap(small(30, 9), 180, 170, "-105 -35 180 170"), -105, -35, 180, 170)}</g></g>')
    o.append('<g class="swim"><g transform="translate(860 262) rotate(-11)">' + "".join(f'<g class="{c}">{put(sv, bx, by, bw, 300 if c == "d" else bh)}</g>' for c, sv in parts) + "</g></g>")
    rb = random.Random(6)
    for i, (x, y, r) in enumerate(((560, 330, 9), (586, 292, 5), (1128, 250, 14), (1098, 300, 6), (430, 420, 7), (668, 560, 6), (1040, 640, 8), (180, 560, 10), (206, 604, 5), (300, 640, 6))):
        o.append(f'<g class="up" style="animation-delay:-{i * 1.6:.1f}s">{bubble(x, y, r, rb)}</g>')

    # ---- words and numbers
    o.append(T("fullstack developer", 80, 296, 31, INK, kind="rubikM"))
    lg = st.get("langs_gh", {}).get("langs", [])
    total = sum(l["bytes"] for l in lg) or 1
    x, X1 = 60, W - 60
    ln = X1 - x
    for name, pct in [(l["name"], 100 * l["bytes"] / total) for l in lg[:5]]:
        w = ln * pct / 100
        o.append(brush([(x + 3, 846), (x + w * .5, 845), (x + w - 5, 846)], 7, rnd, wob=.5, taper=(.7, .6), fill=CHALK) + T(name, x + 3 if w > 90 else x + 3, 876, 20, CHALK, kind="rubikM"))
        x += w if w > width(name, 20, "rubikM") + 12 else width(name, 20, "rubikM") + 14
    hours = str(st.get("all_time", "")).split(" ")[0] or "0"
    cells = [(f"{stats['commits']:,}", "commits"), (f"{stats['prs']:,}", "pull requests"), (hours, "hours coding"), (str(st["found"]), f"clovers in {st['searched']} days")]
    for x, (big, sm) in zip((60, 350, 610, 900), cells):
        o.append(T(big, x, 942, 44, CHALK, kind="rubikB") + T(sm, x + 1, 970, 20, CHALK))
    alt = (f"Bilim, fullstack developer. A pencil and watercolour drawing: a moon jelly drifts over the deep. {stats['commits']:,} commits, {stats['prs']} pull requests, "
           f"{stats['issues']} issues, {hours} hours of coding." + (" Today the four-leaf shape in its bell is green." if lucky else ""))
    # Everything that moves shares one beat of 0.1 s, so the browser repaints ten times a second and not for every part apart.
    # The steps are smaller than a pixel, which the eye reads as smooth.
    def wave(name, sec, fn, kind="alternate", ease=True):
        q = lambda p: (1 - math.cos(math.pi * p / 10)) / 2 if ease else p / 10  # noqa: E731
        return f"@keyframes {name}{{" + "".join(f"{p * 10}%{{{fn(q(p))}}}" for p in range(11)) + f"}}.{name}{{animation:{name} {sec}s steps({sec}) infinite {kind}}}"
    move = lambda x, y: (lambda q: f"transform:translate({x * q:.2f}px,{y * q:.2f}px)")  # noqa: E731
    style = (wave("swim", 6, move(-10, -20)) + wave("s1", 8, move(-9, -16)) + wave("s2", 9, move(8, -14))
             + wave("a", 4, lambda q: f"transform:skewX({-3 + 6 * q:.2f}deg) scaleY({1.02 - .05 * q:.3f})")
             + wave("c", 4, lambda q: f"transform:skewX({4 - 7 * q:.2f}deg) scaleY({1.03 - .06 * q:.3f})") + wave("d", 3, lambda q: f"transform:scale({1 - .035 * q:.4f},{1 + .035 * q:.4f})")
             + wave("up", 16, lambda q: f"transform:translate({5 * math.sin(q * 9):.1f}px,{70 - 220 * q:.1f}px);opacity:{min(1, q * 8, (1 - q) * 5):.2f}", "normal", False) +
             "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img"><title>{alt}</title>'
            f'<defs><clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs><style>{style}</style><g clip-path="url(#card)">{"".join(o)}</g></svg>')


def link_button(kind, handle):
    """A scrap of the same paper under the picture: water at the bottom, a pen outline that slipped a little."""
    rnd = random.Random(kind)
    w = int(max(width(kind, 22, "rubikM"), width(handle, 16)) + 46)
    h = 66
    corner = [(5, 5), (w - 6, 4), (w - 5, h - 6), (6, h - 5)]
    level = [(5, 38), (w * .25, 35), (w * .5, 38.5), (w * .75, 36), (w - 5, 38), (w - 5, h - 6), (6, h - 5)]
    water = smooth(level[:5], 6, False) + level[5:]
    edge = "".join(pen([a, ((a[0] + b[0]) / 2 + rnd.uniform(-1, 1), (a[1] + b[1]) / 2 + rnd.uniform(-1, 1)), b], 2.4, rnd, tp=(.6, .5)) for a, b in zip([(x + q, y - 2) for (x, y), q in zip(corner, (-2, 3, 2, -2))], [(x + q, y - 1) for (x, y), q in zip(corner[1:] + corner[:1], (4, 1, -3, 0))]))
    body = fill(corner, PAPER) + fill(water, SLATE, .9) + fill([(x, y + 13 + 2 * math.sin(x / 17)) if y < 45 else (x, y) for x, y in water], DEEP, .5) + edge
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{kind}: {handle}</title>{body}'
            + T(kind, 22, 29, 22, INK, kind="rubikM") + T(handle, 22, 53, 16, CHALK) + "</svg>")

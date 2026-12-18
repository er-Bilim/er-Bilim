"""The profile picture: one tall watercolour night over the moon.

The golden train is the language chart (one carriage per language, as long as its share of the code),
the lamps on the horizon are the stats, the observatory window counts the hours at the keyboard,
and about one day in ten a four-leaf clover falls out of the train and grows by the footprints.
"""
import math
import random

import typo
from typo import text

typo.FONTS["rubik"] = ("Rubik.ttf", {"wght": 430})

GRAPHITE = "#5e5862"
SAGE2 = "#4f7f3a"

DEFS = """
<filter id="fibers" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency=".012 .35" numOctaves="2" seed="11" result="n"/>
  <feColorMatrix in="n" type="matrix" values="0 0 0 0 .5  0 0 0 0 .45  0 0 0 0 .38  0 0 0 .07 -.01"/>
  <feComposite in2="SourceGraphic" operator="in"/>
</filter>
<filter id="wash" x="-10%" y="-10%" width="120%" height="120%">
  <feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="4" seed="4" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="16" xChannelSelector="R" yChannelSelector="G" result="d"/>
  <feGaussianBlur in="d" stdDeviation="1.4" result="b"/>
  <feTurbulence type="fractalNoise" baseFrequency=".6" numOctaves="2" seed="9" result="g"/>
  <feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -.9 1.15" result="gm"/>
  <feComposite in="b" in2="gm" operator="in" result="gran"/>
  <feMorphology in="d" operator="erode" radius="1.6" result="inner"/>
  <feComposite in="d" in2="inner" operator="out" result="edge"/>
  <feMerge><feMergeNode in="gran"/><feMergeNode in="edge"/></feMerge>
</filter>
<filter id="wash2" x="-10%" y="-10%" width="120%" height="120%">
  <feTurbulence type="fractalNoise" baseFrequency=".02" numOctaves="3" seed="21" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="26" xChannelSelector="R" yChannelSelector="G" result="d"/>
  <feGaussianBlur in="d" stdDeviation="3"/>
</filter>
<filter id="pencil" x="-5%" y="-5%" width="110%" height="110%">
  <feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="2" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="1.6" xChannelSelector="R" yChannelSelector="G" result="d"/>
  <feTurbulence type="fractalNoise" baseFrequency="1.4" numOctaves="1" seed="5" result="g"/>
  <feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.2 1.25" result="gm"/>
  <feComposite in="d" in2="gm" operator="in"/>
</filter>
<filter id="soft"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="ink" x="-10%" y="-10%" width="120%" height="120%">
  <feTurbulence type="fractalNoise" baseFrequency=".08" numOctaves="2" seed="6" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="3" xChannelSelector="R" yChannelSelector="G" result="d"/>
  <feMorphology in="d" operator="erode" radius="1" result="inner"/>
  <feComposite in="d" in2="inner" operator="out" result="edge"/>
  <feColorMatrix in="edge" type="matrix" values=".8 0 0 0 0  0 .8 0 0 0  0 0 .8 0 0  0 0 0 .6 0" result="edge2"/>
  <feMerge><feMergeNode in="d"/><feMergeNode in="edge2"/></feMerge>
</filter>
<filter id="bloom" x="-30%" y="-30%" width="160%" height="160%">
  <feTurbulence type="fractalNoise" baseFrequency=".012" numOctaves="4" seed="31" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="60" xChannelSelector="R" yChannelSelector="G" result="d"/>
  <feGaussianBlur in="d" stdDeviation="14"/>
</filter>
"""

STYLE = ""   # no endless CSS animation: GitHub shows the SVG as an image, and any running animation makes the browser repaint every filter every frame


def svg(w, h, body, title, rx=18):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
            f'<title>{title}</title><defs>{DEFS}<clipPath id="card"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath></defs>{STYLE}'
            f'<g clip-path="url(#card)">{body}</g></svg>')


def blob(cx, cy, rx, ry, rnd, n=14, j=.18):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1 + rnd.uniform(-j, j)
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    d = f"M{(pts[0][0] + pts[-1][0]) / 2:.1f} {(pts[0][1] + pts[-1][1]) / 2:.1f}"
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        d += f" Q{p[0]:.1f} {p[1]:.1f} {(p[0] + q[0]) / 2:.1f} {(p[1] + q[1]) / 2:.1f}"
    return d + "Z"


def wash(d, color, op=.55, f="wash"):
    return f'<path d="{d}" fill="{color}" opacity="{op}" filter="url(#{f})"/>'


def pencil(d, w=1.3, op=.85, color=GRAPHITE, fill="none"):
    return f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="{fill}" stroke-linecap="round" stroke-linejoin="round" opacity="{op}" filter="url(#pencil)"/>'


def cloud(cx, cy, w, h, rnd, color, op=.5):
    parts = []
    for k in range(5):
        parts.append(blob(cx + rnd.uniform(-w * .4, w * .4), cy + rnd.uniform(-h * .25, h * .2), w * rnd.uniform(.25, .42), h * rnd.uniform(.35, .55), rnd))
    return f'<g opacity="{op}" filter="url(#bloom)">' + "".join(f'<path d="{p}" fill="{color}"/>' for p in parts) + '</g>'


def clover_leaf(x, y, s, rot, color):
    # a single heart-shaped leaflet x4 = a four-leaf clover, drawn small, flying in the wind
    leaf = f"M0 0 C{-s * .9:.1f} {-s * .5:.1f} {-s * .7:.1f} {-s * 1.25:.1f} 0 {-s * .85:.1f} C{s * .7:.1f} {-s * 1.25:.1f} {s * .9:.1f} {-s * .5:.1f} 0 0Z"
    g = "".join(f'<path d="{leaf}" transform="rotate({a})" fill="{color}"/>' for a in (0, 90, 180, 270))
    return f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot})">{g}<path d="M0 0 q{s * .6:.1f} {s * .7:.1f} {s * .3:.1f} {s * 1.5:.1f}" stroke="{SAGE2}" stroke-width="1" fill="none"/></g>'


def train(x, y, s=1.0, cars=2, lamp="#fff6d0"):
    """A little golden steam train (pencil + honey wash), drawn facing right."""
    out = []
    gold, gold2, dk = "#e6c675", "#c9a24f", "#6d5a3a"
    def box(x0, y0, w, h, c, op=.9, r=4):
        d = f"M{x0 + r} {y0} H{x0 + w - r} Q{x0 + w} {y0} {x0 + w} {y0 + r} V{y0 + h} H{x0} V{y0 + r} Q{x0} {y0} {x0 + r} {y0}Z"
        out.append(wash(d, c, op, "ink") + pencil(d, 1.1, .8, dk))
    cx = x
    for k in range(cars):   # carriages
        box(cx, y + 6 * s, 74 * s, 34 * s, gold)
        out.append(pencil(f"M{cx - 2} {y + 6 * s} q{39 * s} {-8 * s} {78 * s} 0", 1.1, .8, dk))
        for wk in range(4):
            wx = cx + 7 * s + wk * 16.5 * s
            win = f"M{wx} {y + 13 * s} h{11 * s} v{11 * s} h{-11 * s}Z"
            out.append(f'<path d="{win}" fill="#fff3c8"/>' + pencil(win, .8, .7, dk))
        for wx in (cx + 14 * s, cx + 60 * s):
            out.append(f'<circle cx="{wx}" cy="{y + 42 * s}" r="{5.5 * s}" fill="{gold2}" stroke="{dk}" stroke-width="1"/>')
        out.append(pencil(f"M{cx + 74 * s} {y + 30 * s} h{8 * s}", 1.2, .8, dk))
        cx += 82 * s
    # locomotive: cab, boiler, dome, chimney, cowcatcher, big wheels
    box(cx, y - 4 * s, 30 * s, 44 * s, gold)
    out.append(pencil(f"M{cx - 3} {y - 4 * s} h{36 * s}", 1.4, .8, dk))
    out.append(f'<path d="M{cx + 7 * s} {y + 4 * s} h{15 * s} v{12 * s} h{-15 * s}Z" fill="#fff3c8"/>')
    bx = cx + 30 * s
    boiler = f"M{bx} {y + 10 * s} H{bx + 62 * s} Q{bx + 72 * s} {y + 10 * s} {bx + 72 * s} {y + 24 * s} Q{bx + 72 * s} {y + 38 * s} {bx + 62 * s} {y + 38 * s} H{bx}Z"
    out.append(wash(boiler, gold, .92, "ink") + pencil(boiler, 1.1, .8, dk))
    for rx in (bx + 16 * s, bx + 36 * s):
        out.append(pencil(f"M{rx} {y + 10 * s} v{28 * s}", .9, .6, dk))
    dome = f"M{bx + 24 * s} {y + 10 * s} q{6 * s} {-12 * s} {12 * s} 0"
    out.append(wash(dome + "Z", gold2, .9, "ink") + pencil(dome, 1, .8, dk))
    chim = f"M{bx + 50 * s} {y + 10 * s} v{-12 * s} h{-3 * s} v{-5 * s} h{14 * s} v{5 * s} h{-3 * s} v{12 * s}Z"
    out.append(wash(chim, "#b8924a", .95, "ink") + pencil(chim, 1, .8, dk))
    out.append(f'<circle cx="{bx + 74 * s}" cy="{y + 22 * s}" r="{4 * s}" fill="{lamp}"/>')
    cc = f"M{bx + 64 * s} {y + 38 * s} l{14 * s} {10 * s} h{-16 * s}Z"
    out.append(wash(cc, gold2, .9, "ink") + pencil(cc, 1, .8, dk))
    for wx, r in ((cx + 14 * s, 9), (bx + 14 * s, 9.5), (bx + 36 * s, 9.5), (bx + 56 * s, 6)):
        out.append(f'<circle cx="{wx}" cy="{y + 42 * s}" r="{r * s}" fill="{gold2}" stroke="{dk}" stroke-width="1.1"/>'
                   f'<path d="M{wx - r * s * .7} {y + 42 * s} h{r * s * 1.4} M{wx} {y + 42 * s - r * s * .7} v{r * s * 1.4}" stroke="{dk}" stroke-width=".8" opacity=".7"/>')
    out.append(pencil(f"M{bx + 14 * s} {y + 42 * s} H{bx + 36 * s}", 1.6, .8, dk))
    # steam rolling back over the carriages
    sx, sy = bx + 52 * s, y - 12 * s
    puffs = "".join(f'<circle cx="{sx - k * 24 * s:.1f}" cy="{sy - k * 4 * s - (k % 2) * 7:.1f}" r="{(8 + k * 3) * s:.1f}" fill="#f3eee2" opacity="{.8 - k * .09:.2f}"/>' for k in range(8))
    out.insert(0, f'<g filter="url(#wash2)">{puffs}</g>')
    return "".join(out)


W, H = 1200, 1560
HOR = 1080                      # top of the moon
R = 3200                        # moon radius, so the horizon curves gently
CREAM = "#efe6cf"
MUTE = "#a7b5c9"
INK = "#3a3540"
GOLD = "#e3bd62"
GREEN = "#6aa04a"


def T(s, x, y, size, fill=CREAM, anchor="start", kind="rubik"):
    return text(s, x, y, size, fill, anchor, kind)[0]


def ground(x):
    return HOR + R - math.sqrt(R * R - (x - W / 2) ** 2)


def sky(rnd):
    b = ['<linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d1529"/>'
         '<stop offset=".45" stop-color="#16244a"/><stop offset=".72" stop-color="#22396a"/><stop offset="1" stop-color="#2f4b7d"/></linearGradient>',
         f'<rect width="{W}" height="{H}" fill="url(#night)"/>']
    b.append(f'<g filter="url(#fibers)"><rect width="{W}" height="{H}" fill="#16244a"/></g>')
    # big soft ultramarine washes, a warm haze rising from the moon
    b.append(cloud(300, 260, 760, 300, rnd, "#2d4f8c", .35))
    b.append(cloud(980, 640, 620, 320, rnd, "#35558c", .3))
    b.append(cloud(200, 900, 700, 260, rnd, "#3d5a8a", .25))
    b.append(cloud(700, 1010, 1200, 220, rnd, "#c9b58a", .2))
    # stars thin out towards the horizon
    for _ in range(260):
        y = rnd.uniform(0, 1) ** 1.7 * (HOR - 40)
        x = rnd.uniform(0, W)
        r = rnd.choice([.5, .7, .9, 1.1, 1.5]) * (1.2 if y < 300 else 1)
        b.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#fffaf0" opacity="{rnd.uniform(.35, .95):.2f}"/>')
    for k in range(7):   # a few that twinkle
        x, y = rnd.uniform(0, W), rnd.uniform(20, 500)
        b.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="1.8" fill="#fff6dc"/>')
    # the earth, small and far
    ex, ey = 1060, 150
    b.append(f'<circle cx="{ex}" cy="{ey}" r="34" fill="#9fc0e6" opacity=".12" filter="url(#soft)"/>')
    b.append(f'<circle cx="{ex}" cy="{ey}" r="24" fill="#4f7fc0" filter="url(#ink)"/>')
    b.append(wash(blob(ex - 7, ey - 5, 11, 8, rnd), "#7fa36a", .85, "ink") + wash(blob(ex + 9, ey + 9, 7, 5, rnd), "#7fa36a", .8, "ink"))
    b.append(wash(blob(ex + 2, ey - 14, 14, 4, rnd), "#f4f6fb", .8, "ink"))
    b.append(f'<path d="M{ex - 24} {ey} a24 24 0 0 0 48 0 a24 14 0 0 1 -48 0" fill="#0d1529" opacity=".35"/>')
    return "".join(b)


def coach(x, y, w, color, k, dk="#3b3140"):
    """One carriage, painted in its language's colour, with lit windows."""
    h = 36
    d = f"M{x + 5} {y} H{x + w - 5} Q{x + w} {y} {x + w} {y + 5} V{y + h} H{x} V{y + 5} Q{x} {y} {x + 5} {y}Z"
    out = [f'<path d="{d}" fill="{color}" opacity=".92" filter="url(#ink)"/>', pencil(d, 1.1, .75, dk),
           pencil(f"M{x - 2} {y} q{w / 2:.0f} -7 {w + 4} 0", 1.1, .75, dk)]
    n = max(1, int((w - 10) // 22))
    gap = (w - n * 12) / (n + 1)
    for i in range(n):
        wx = x + gap + i * (12 + gap)
        out.append(f'<rect x="{wx:.1f}" y="{y + 8}" width="12" height="12" rx="1.5" fill="#fff1c2"/>')
    wheels = [x + 10, x + w - 10] if w > 40 else [x + w / 2]
    for wx in wheels:
        out.append(f'<circle cx="{wx:.0f}" cy="{y + h + 3}" r="5" fill="#b8924a" stroke="{dk}" stroke-width="1"/>')
    out.append(pencil(f"M{x - 8} {y + 26} h8", 1.2, .8, dk))
    return "".join(out)


def language_train(langs):
    """The train is the chart: every carriage is a language, as long as its share of the code."""
    total_len = 760
    b = []
    front = 830                        # where the locomotive starts
    y = 0
    x = front - 10
    cars = []
    for name, pct, col in langs:
        w = max(30, total_len * pct / 100)
        x -= w + 8
        cars.append((x, w, name, pct, col))
    for k, (cx, w, name, pct, col) in enumerate(cars):
        b.append(coach(cx, y, w, col, k))
        lab = f"{pct:.0f}%" if pct >= 1 else f"{pct:.1f}%"
        if k % 2 == 0:   # labels alternate above and below, so the short carriages don't collide
            b.append(T(name, cx + w / 2, y - 16, 17, CREAM, "middle", "rubik"))
            b.append(T(lab, cx + w / 2, y - 38, 14, MUTE, "middle", "rubik"))
        else:
            b.append(T(name, cx + w / 2, y + 68, 17, CREAM, "middle", "rubik"))
            b.append(T(lab, cx + w / 2, y + 88, 14, MUTE, "middle", "rubik"))
    b.append(train(front, -6, 1.0, cars=0))
    tail = cars[-1][0]
    # a faint trail of stardust behind and ahead
    b.append(pencil(f"M{tail - 330} 52 Q{tail - 150} 48 {tail - 10} 44", .9, .35, "#e9dcb2"))
    return "".join(b), tail


def lamp(x, big, small):
    """A station lamp post standing on the moon, with a sign."""
    gy = ground(x)
    top = gy - 150
    sw = max(text(big, 0, 0, 30, INK, kind="rubik")[1], text(small, 0, 0, 16, INK, kind="rubik")[1]) + 34
    out = [f'<circle cx="{x}" cy="{top}" r="40" fill="#ffe7a0" opacity=".18" filter="url(#soft)"/>',
           f'<path d="M{x} {gy + 4} V{top + 10} M{x} {top + 22} H{x + 6 + sw:.0f}" stroke="#0a0e18" stroke-width="4" stroke-linecap="round"/>',
           f'<path d="M{x - 11} {top + 10} h22 M{x - 8} {top - 12} h16 l4 -6 h-24z" stroke="#0a0e18" stroke-width="2.4" fill="#0a0e18"/>',
           f'<rect x="{x - 9}" y="{top - 10}" width="18" height="19" fill="#ffe7a0"/>']
    sx, sy = x + 6, top + 28
    sign = f"M{sx} {sy} h{sw:.0f} v66 h{-sw:.0f}z"
    out += [f'<path d="M{sx + 12} {top + 22} v6 M{sx + sw - 12:.0f} {top + 22} v6" stroke="#0a0e18" stroke-width="1.6"/>',
            f'<path d="{sign}" fill="{CREAM}" filter="url(#ink)"/>', pencil(sign, 1, .55, "#3b3140"),
            T(big, sx + 16, sy + 36, 30, INK), T(small, sx + 17, sy + 56, 16, "#6b6470", kind="rubik")]
    return "".join(out)


def observatory(x, hours):
    """A small domed observatory; its base is levelled with a heap of moon dust, the telescope looks at the train."""
    yb = ground(x - 70) - 2
    out = []
    mound = f"M{x - 110} {ground(x - 110) + 4:.0f} Q{x - 86} {yb:.0f} {x - 66} {yb:.0f} H{x + 66} Q{x + 92} {yb + 2:.0f} {x + 118} {ground(x + 118) + 4:.0f}Z"
    out.append(f'<path d="{mound}" fill="#e6d8ae"/>' + wash(mound, "#d6c592", .6, "ink"))
    out.append(f'<circle cx="{x}" cy="{yb - 60}" r="95" fill="#ffd98a" opacity=".13" filter="url(#soft)"/>')
    # telescope first, so the dome covers its back end
    out.append(f'<g transform="rotate(-38 {x} {yb - 66})"><rect x="{x - 9}" y="{yb - 150}" width="18" height="90" rx="3" fill="#c9a24f" filter="url(#ink)"/>'
               f'<rect x="{x - 12}" y="{yb - 154}" width="24" height="10" rx="2" fill="#a8823c"/></g>')
    dome = f"M{x - 66} {yb - 58} A66 66 0 0 1 {x + 66} {yb - 58}Z"
    out.append(wash(dome, "#c3c9d3", .97, "ink") + wash(f"M{x + 10} {yb - 122} A66 66 0 0 1 {x + 66} {yb - 58} H{x + 20}Z", "#8f98a8", .55, "ink"))
    slit = f"M{x - 13} {yb - 123} Q{x - 30} {yb - 100} {x - 42} {yb - 68} L{x - 24} {yb - 62} Q{x - 12} {yb - 96} {x + 3} {yb - 122}Z"
    out.append(f'<path d="{slit}" fill="#1a2236"/>')
    out.append(pencil(dome, 1.2, .8, "#2a2230") + pencil(f"M{x - 70} {yb - 58} H{x + 70}", 2.4, .9, "#2a2230"))
    base = f"M{x - 62} {yb - 58} H{x + 62} V{yb - 6} Q{x + 62} {yb} {x + 56} {yb} H{x - 56} Q{x - 62} {yb} {x - 62} {yb - 6}Z"
    out.append(wash(base, "#a79a8c", .97, "ink") + wash(f"M{x + 20} {yb - 58} H{x + 62} V{yb} H{x + 20}Z", "#7f7368", .4, "ink") + pencil(base, 1.2, .8, "#2a2230"))
    for k in range(1, 3):
        out.append(pencil(f"M{x - 62} {yb - 58 + k * 19} H{x + 62}", .8, .35, "#2a2230"))
    out.append(f'<circle cx="{x - 22}" cy="{yb - 30}" r="15" fill="#ffe2a0"/>' + pencil(f"M{x - 22} {yb - 45} a15 15 0 1 0 .1 0", 1.2, .9, "#2a2230")
               + pencil(f"M{x - 37} {yb - 30} h30 M{x - 22} {yb - 45} v30", .9, .8, "#2a2230"))
    door = f"M{x + 14} {yb} V{yb - 34} Q{x + 14} {yb - 44} {x + 26} {yb - 44} Q{x + 38} {yb - 44} {x + 38} {yb - 34} V{yb}Z"
    out.append(wash(door, "#5a4660", .95, "ink") + pencil(door, 1, .8, "#2a2230"))
    out.append(T(f"{hours:,}", x + 40, yb - 200, 46, CREAM, "middle"))
    out.append(T("hours at the keyboard", x + 40, yb - 172, 18, MUTE, "middle", "rubik"))
    return "".join(out)


def keko(x):
    """keko the leonberger, sitting with his back to us, watching the train."""
    gy = ground(x) + 4
    fur, dark = "#b27a3e", "#4a3326"
    body = f"M{x - 30} {gy} C{x - 38} {gy - 40} {x - 22} {gy - 72} {x} {gy - 74} C{x + 22} {gy - 72} {x + 38} {gy - 40} {x + 30} {gy}Z"
    head = blob(x, gy - 86, 21, 19, random.Random(2), 12, .08)
    out = [wash(body, fur, .95, "ink"), wash(head, fur, .97, "ink"),
           wash(f"M{x - 20} {gy - 98} q-10 10 -6 26 q8 -6 10 -18z", dark, .9, "ink"),
           wash(f"M{x + 20} {gy - 98} q10 10 6 26 q-8 -6 -10 -18z", dark, .9, "ink"),
           wash(blob(x, gy - 56, 18, 20, random.Random(4), 10, .12), "#d09a5a", .6, "ink"),
           pencil(f"M{x + 26} {gy - 4} q30 4 34 -22 q2 -10 -6 -14", 7, .9, fur),
           pencil(body, 1, .5, dark)]
    return "".join(out)


def piki(x):
    """piki the ragdoll, next to keko: cream body, darker ears and tail."""
    gy = ground(x) + 3
    body = f"M{x - 17} {gy} C{x - 22} {gy - 26} {x - 12} {gy - 44} {x} {gy - 45} C{x + 12} {gy - 44} {x + 22} {gy - 26} {x + 17} {gy}Z"
    head = blob(x, gy - 54, 13, 12, random.Random(7), 10, .06)
    out = [wash(body, "#e8dcc4", .97, "ink"), wash(head, "#e8dcc4", .97, "ink"),
           wash(f"M{x - 12} {gy - 58} l-2 -16 l12 9z", "#7a5f50", .95, "ink"),
           wash(f"M{x + 12} {gy - 58} l2 -16 l-12 9z", "#7a5f50", .95, "ink"),
           pencil(f"M{x - 15} {gy - 3} q-26 2 -26 -20", 6, .9, "#8a6c5a"),
           pencil(body, .9, .45, "#5a4a44")]
    return "".join(out)


def moon(rnd):
    cx, cy = W / 2, HOR + R
    d = f"M{cx - R} {cy} A{R} {R} 0 0 1 {cx + R} {cy}Z"
    out = [f'<path d="{d}" fill="#e6d8ae"/>', wash(d, "#f2e8cc", .7, "wash"),
           f'<path d="{d}" fill="none" stroke="#fff6dc" stroke-width="8" opacity=".5" filter="url(#soft)"/>']
    for (bx, by, rx, ry, c, o) in [(240, 1400, 420, 80, "#cdbb8a", .5), (900, 1300, 380, 60, "#d6c592", .45), (620, 1520, 600, 70, "#c6b383", .45)]:
        out.append(wash(blob(bx, by, rx, ry, rnd), c, o))
    for _ in range(46):
        x = rnd.uniform(0, W)
        yy = rnd.uniform(ground(x) + 18, H - 10)
        k = (yy - HOR) / (H - HOR)
        rx = rnd.uniform(8, 26) * (.5 + k)
        ry = rx * (.22 + .18 * k)
        cr = f"M{x - rx:.0f} {yy:.0f} a{rx:.0f} {ry:.1f} 0 1 0 {2 * rx:.0f} 0 a{rx:.0f} {ry:.1f} 0 1 0 {-2 * rx:.0f} 0"
        out.append(f'<path d="{cr}" fill="#c4b282" opacity=".45" filter="url(#ink)"/>')
        out.append(pencil(f"M{x - rx:.0f} {yy:.0f} a{rx:.0f} {ry:.1f} 0 0 1 {2 * rx:.0f} 0", .9, .5, "#8a7b58"))
    return "".join(out)


def clover_path(days, rnd):
    """Footprints across the moon, one pair a day (the last few weeks); a clover grows wherever one fell.
    days: [(date, lucky)], oldest first, the last one is today."""
    out = []
    x0, x1, y0 = 470, 1120, 1400
    step = min(17, (x1 - x0) / max(len(days) - 1, 1))
    for i, (d, luck) in enumerate(days):
        px = x0 + i * step
        py = y0 + 30 * math.sin(i / 7) + 0.6 * i
        off = -6 if i % 2 else 6
        out.append(f'<ellipse cx="{px:.0f}" cy="{py + off:.0f}" rx="7" ry="3.4" fill="#9c8a5e" opacity=".8"/>'
                   f'<ellipse cx="{px + 1:.0f}" cy="{py + off + 1:.0f}" rx="5" ry="2" fill="#f6ecd0" opacity=".45"/>')
        last = i == len(days) - 1
        if luck:
            out.append(pencil(f"M{px:.0f} {py - 4:.0f} q-2 -10 1 -20", 1.4, .9, "#4f7f3a"))
            out.append(clover_leaf(px + 1, py - 26, 9, rnd.uniform(-20, 20), GREEN))
            if not last:
                out.append(T(d.strftime("%d.%m"), px, py + 30, 13, "#7d6f52", "middle"))
        if last:
            out.append(pencil(f"M{px + 14:.0f} {py:.0f} v-44", 1.4, .9, "#5a4a3a")
                       + f'<path d="M{px + 14:.0f} {py - 44:.0f} l20 6 l-20 6z" fill="{GOLD}" filter="url(#ink)"/>')
            out.append(T("today", px + 18, py + 30, 13, "#7d6f52", "middle"))
    return "".join(out), x0 + (len(days) - 1) * step


def falling_clover(x0, y0, x1, y1):
    """On a lucky day one four-leaf clover slips out of the train: drawn still, halfway down, with a dotted trail.
    (No animation on purpose: GitHub shows the SVG as an image, and any animation makes the browser repaint
    every watercolour filter on every frame, which lags the whole profile page.)"""
    hx, hy = x0, y0 + 390          # in the open sky between "Now" and the lamps
    p = f"M{x0} {y0} C{x0 - 120} {y0 + 130} {x0 + 110} {y0 + 240} {hx} {hy - 16}"
    return (f'<path d="{p}" stroke="#cfe6bf" stroke-width="1.6" stroke-dasharray="2 9" stroke-linecap="round" fill="none" opacity=".55"/>'
            + clover_leaf(hx, hy, 12, 28, "#7dba57"))




# muted pigments for the usual languages; anything else gets GitHub's colour
PIGMENTS = {"TypeScript": "#3f6ea6", "HTML": "#b5603f", "Python": "#5d7f6e", "JavaScript": "#c99a2e", "CSS": "#8a6a4a",
            "SCSS": "#a94f63", "Vue": "#5f8f6a", "Go": "#4f8fa6", "Java": "#9a6a3a", "C#": "#6a5a8a"}
WEATHER = {"sunny": "clear sky", "clear": "clear sky", "cloudy": "a few clouds", "rain": "a quiet, cloudy week"}


def carriages(langs_gh, top=5):
    """Languages by bytes of code: the biggest five, the rest in one small grey carriage."""
    langs = langs_gh.get("langs", [])
    total = sum(l["bytes"] for l in langs) or 1
    cars = [(l["name"], 100 * l["bytes"] / total, PIGMENTS.get(l["name"], l.get("color") or "#9f998c")) for l in langs[:top]]
    rest = 100 * sum(l["bytes"] for l in langs[top:]) / total
    if rest >= .05:
        cars.append(("other", rest, "#9f998c"))
    return cars


def hours_of(all_time):
    try:
        return int(all_time.split(" ")[0].replace(",", ""))
    except (ValueError, IndexError, AttributeError):
        return 0


def scene(st, now, days):
    """The picture in three layers: the still watercolour, the train (it drifts) and the light things that move."""
    rnd = random.Random(11)
    stats = st["stats"]
    lucky = days[-1][1]
    langs_gh = st.get("langs_gh", {})
    b = [sky(rnd)]
    if st.get("weather") in ("cloudy", "rain"):     # a slow week: clouds drift over the stars
        b.append(cloud(760, 220, 900, 260, rnd, "#2a3d63", .55) + cloud(300, 520, 700, 200, rnd, "#24365a", .45))
    b.append(T("Bilim", 70, 132, 92))
    b.append(T("fullstack developer", 74, 176, 24, "#d6dbe4"))
    line = f"{WEATHER.get(st.get('weather'), 'clear sky')}, {st.get('weekly', 0)} commits this week"
    if st.get("repo"):
        line += f", now in {st['repo']}"
    b.append(T(line, 74, 210, 19, MUTE))
    tr, tail = language_train(carriages(langs_gh))
    b.append(T("Languages", 70, 330, 30))
    b.append(T(f"one carriage each, as long as its share of the code in {langs_gh.get('repos', 0)} repos", 70, 360, 17, MUTE))
    train_layer = f'<g transform="translate(150 470) rotate(-4)">{tr}</g>'
    y = 640
    b.append(T("Now", 70, y, 30))
    notes = dict(now)
    lines = [f"building {notes['building']},", f"shipping {notes['shipping']},", f"studying {notes['studying']},",
             f"and still prefers {notes['prefers']}."]
    for i, ln in enumerate(lines):
        b.append(T(ln, 72, y + 40 + i * 32, 22))
    b.append(moon(rnd))
    path, end_x = clover_path(days, rnd)
    b.append(path)
    lamps = [(110, f"{stats['commits']:,}", "commits"), (380, f"{stats['prs']:,}", "pull requests"), (600, f"{stats['issues']:,}", "issues")]
    for x, big, small in lamps:
        b.append(lamp(x, big, small))
    b.append(observatory(960, hours_of(st.get("all_time", ""))))
    b.append(keko(820) + piki(774))
    found, searched = st["found"], st["searched"]
    b.append(T("Four-leaf clovers", 70, 1270, 30, INK))
    b.append(T(f"{found} fell from the train in {searched} days.", 72, 1304, 20, "#5d5560"))
    b.append(T("About one day in ten, nobody knows which.", 72, 1332, 20, "#5d5560"))
    b.append(T("One fell today." if lucky else "None today.", 72, 1372, 22, "#3f7a32" if lucky else "#5d5560"))
    alt = (f"Bilim, fullstack developer. A golden night train over the moon: {stats['commits']:,} commits, "
           f"{stats['prs']} pull requests, {stats['issues']} issues. " + ("A four-leaf clover fell today." if lucky else ""))
    # what moves: nothing here may use a filter, so a frame costs almost nothing
    a = []
    r2 = random.Random(5)
    for k in range(16):        # stars that twinkle
        x, yy = r2.uniform(20, W - 20), r2.uniform(20, 560) if k < 12 else r2.uniform(560, 900)
        a.append(f'<circle cx="{x:.0f}" cy="{yy:.0f}" r="{r2.choice([1.4, 1.8, 2.2])}" fill="#fff6dc" class="tw" '
                 f'style="animation-delay:{-r2.randrange(0, 8) * .5}s"/>')
    a.append('<path d="M0 0 h-90" stroke="url(#streak)" stroke-width="2" stroke-linecap="round" class="shoot"/>')
    for k, (x, _, _) in enumerate(lamps):   # the lamps breathe a little
        a.append(f'<circle cx="{x}" cy="{ground(x) - 150:.0f}" r="44" fill="url(#glow)" class="lampg" style="animation-delay:{-k * 1.5}s"/>')
    yb = ground(960 - 70) - 2
    a.append(f'<circle cx="{960 - 22}" cy="{yb - 30:.0f}" r="40" fill="url(#glow)" class="lampg" style="animation-delay:-2s"/>')
    if lucky:
        a.append(falling_clover_anim(780, 478, end_x, 1372))
    return "".join(b), train_layer, "".join(a), alt.strip()


ANIM_DEFS = ('<radialGradient id="glow"><stop offset="0" stop-color="#ffe7a0" stop-opacity=".55"/><stop offset="1" stop-color="#ffe7a0" stop-opacity="0"/></radialGradient>'
             '<linearGradient id="streak" x1="0" x2="1"><stop offset="0" stop-color="#fff6dc"/><stop offset="1" stop-color="#fff6dc" stop-opacity="0"/></linearGradient>')
# The train sways smoothly (30 steps a second, eased like a pendulum). Everything else moves in steps on a shared
# half-second beat (stop-motion, like a paper theatre), so the browser repaints only when something changes.
ANIM_STYLE = """<style>
.drift{animation:drift 8s steps(24) infinite alternate}@keyframes drift{0%{transform:translate(-0.0px,0.0px)}10%{transform:translate(-0.6px,0.1px)}20%{transform:translate(-2.3px,0.6px)}30%{transform:translate(-4.9px,1.2px)}40%{transform:translate(-8.3px,2.1px)}50%{transform:translate(-12.0px,3.0px)}60%{transform:translate(-15.7px,3.9px)}70%{transform:translate(-19.1px,4.8px)}80%{transform:translate(-21.7px,5.4px)}90%{transform:translate(-23.4px,5.9px)}100%{transform:translate(-24.0px,6.0px)}}
.tw{animation:tw 4s steps(8) infinite}@keyframes tw{0%,100%{opacity:.15}50%{opacity:1}}
.lampg{animation:lampg 3s steps(6) infinite alternate}@keyframes lampg{from{opacity:.5}to{opacity:1}}
.shoot{animation:shoot 11s linear infinite;opacity:0}@keyframes shoot{0%{transform:translate(980px,40px);opacity:0}1%{opacity:1}5%{transform:translate(640px,170px);opacity:0}100%{transform:translate(640px,170px);opacity:0}}
@media (prefers-reduced-motion:reduce){.drift,.tw,.lampg,.shoot{animation:none}}
</style>"""


def _bezier(p0, p1, p2, p3, t):
    u = 1 - t
    return tuple(u ** 3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))


def falling_clover_anim(x0, y0, x1, y1):
    """On a lucky day a four-leaf clover slips out of the train, again and again, and drifts down to the moon:
    a CSS keyframe for every quarter second (see ANIM_STYLE), a little faster as it falls."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    seg1 = ((x0, y0), (x0 - 120, y0 + 220), (mx + 160, y0 + 380), (mx, my))
    seg2 = ((mx, my), (2 * mx - (mx + 160), 2 * my - (y0 + 380)), (x1 - 140, y1 - 160), (x1, y1 - 30))
    n = 44                                   # 11 s of falling, then a second of rest
    frames = []
    for k in range(n):
        t = (k / (n - 1)) ** 1.25 * 2
        x, y = _bezier(*seg1, t) if t <= 1 else _bezier(*seg2, t - 1)
        frames.append(f"{k / 48 * 100:.2f}%{{transform:translate({x:.0f}px,{y:.0f}px) rotate({k * 23 % 360}deg);opacity:1}}")
    frames.append(f"{n / 48 * 100:.2f}%,100%{{transform:translate({x1}px,{y1 - 30}px);opacity:0}}")
    css = ("<style>.fall{animation:fall 12s step-end infinite;opacity:0}@keyframes fall{" + "".join(frames) + "}"
           "@media (prefers-reduced-motion:reduce){.fall{animation:none}}</style>")
    return css + f'<g class="fall">{clover_leaf(0, 0, 11, 0, "#7dba57")}</g>'


TRAIN_BOX = (0, 300, 1200, 300)   # the strip of sky the train sprite covers


def picture(st, now, days, bake=None):
    """bake(svg, w, h, transparent) -> data URI of a raster, or None.
    With a baker the watercolour is flattened into pictures and only light vector things move on top
    (GitHub shows the SVG as an image: animating filters directly would repaint them every frame and lag the page).
    Without one the picture is all vector and still."""
    bg, train_layer, anim, alt = scene(st, now, days)
    if bake is None:
        lucky = days[-1][1]
        extra = falling_clover(780, 478, 0, 1372) if lucky else ""
        return svg(W, H, bg + train_layer + extra, alt, rx=18)
    bg_uri = bake(svg(W, H, bg, "", rx=0), W, H, False)
    x, y, w, h = TRAIN_BOX
    tr_svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x} {y} {w} {h}"><defs>{DEFS}</defs>{train_layer}</svg>')
    tr_uri = bake(tr_svg, w, h, True)
    body = (f'<image href="{bg_uri}" width="{W}" height="{H}"/>'
            f'<g class="drift"><image href="{tr_uri}" x="{x}" y="{y}" width="{w}" height="{h}"/></g>' + anim)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">'
            f'<title>{alt}</title><defs>{ANIM_DEFS}<clipPath id="card"><rect width="{W}" height="{H}" rx="18"/></clipPath></defs>{ANIM_STYLE}'
            f'<g clip-path="url(#card)">{body}</g></svg>')


def link_button(kind, handle):
    """A small cream ticket for each link under the picture: where to, and the handle on the stub."""
    big = text(kind, 0, 0, 22, INK, kind="rubik")[1]
    small = text(handle, 0, 0, 15, INK, kind="rubik")[1]
    stub = 30
    w, h = int(max(big, small) + 44 + stub), 64
    n = 9   # the notches of a ticket, half circles on both short sides
    d = (f"M6 2 H{w - 6} Q{w - 2} 2 {w - 2} 6 V{h / 2 - n} A{n} {n} 0 0 0 {w - 2} {h / 2 + n} V{h - 6} Q{w - 2} {h - 2} {w - 6} {h - 2} "
         f"H6 Q2 {h - 2} 2 {h - 6} V{h / 2 + n} A{n} {n} 0 0 0 2 {h / 2 - n} V6 Q2 2 6 2Z")
    body = (f'<path d="{d}" fill="{CREAM}"/>'
            f'<path d="M{stub} 10 V{h - 10}" stroke="#b9ad92" stroke-width="1.4" stroke-dasharray="2 4"/>'
            f'<circle cx="{stub / 2 + 1}" cy="{h / 2}" r="4" fill="{GOLD}"/>'
            + T(kind, stub + 16, 30, 22, INK) + T(handle, stub + 17, 50, 15, "#6b6470"))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
            f'<title>{kind}: {handle}</title>{body}</svg>')

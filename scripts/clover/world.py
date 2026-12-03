"""The floating island: an isometric voxel world that reacts to your GitHub/WakaTime activity.

What drives what:
  season (month)            -> materials: grass, crowns, roofs, flowers, falling petals/leaves/snow
  phase (Bishkek hour)      -> sky palette, night overlay, lit windows, stars, fireflies
  commits this week         -> weather: sun (+ rainbow), clouds, rain / snow
  total commits             -> island growth: new buildings unlock every few hundred commits
  WakaTime languages        -> districts: TypeScript forest, Python lake (+ waterfall), C++ cliffs, other = meadow
  lucky days                -> the clover garden on the islet (one clover per lucky day)
  date                      -> holidays (New Year, Nooruz, Halloween)
  date + phase hash         -> rare events: shooting star, aurora, a cat on the bench, rainbow
"""
import datetime as dt
import hashlib
import math
import random

from ink import leaf_pts
from typo import text

INK = "#2b2540"

SEASONS = {
    "winter": dict(top="#fbfcff", top2="#eef2fb", side=("#b9c0d8", "#9ea6c4"), leaf="#9fd3a8", crown="#f4f7fd",
                   roof="#f7f9fc", flower="#ffffff", water="#a9c8e6", fall="snow", tag="snow on the ground"),
    "spring": dict(top="#a9d8a0", top2="#f5b8ca", side=("#d7b49c", "#c19a80"), leaf="#7cc68c", crown="#f5b8ca",
                   roof="#e98d8d", flower="#f5a9bf", water="#9fd0ec", fall="petals", tag="blossom"),
    "summer": dict(top="#8fcf7c", top2="#b6e08f", side=("#d9b391", "#c39876"), leaf="#5fb36f", crown="#5fb36f",
                   roof="#e07a5f", flower="#ffd884", water="#7cc3ea", fall=None, tag="summer"),
    "autumn": dict(top="#e7a85d", top2="#d9874b", side=("#c99272", "#ad775c"), leaf="#7cc68c", crown="#f0c06a",
                   roof="#c9653f", flower="#e7a85d", water="#9cc6e4", fall="leaves", tag="falling leaves"),
}
SKY = {
    "morning": ("#f9d9c4", "#f1e4ef"),
    "day": None,  # season-specific, below
    "evening": ("#f2b38f", "#b39ad1"),
    "night": ("#161b36", "#3a3b6b"),
}
DAY_SKY = {"winter": ("#dfe6f4", "#c8cfe8"), "spring": ("#fbe3ea", "#dfe9f6"), "summer": ("#d3eef4", "#f8e7c4"), "autumn": ("#f6d9c7", "#e6c6dc")}
STONE = ("#f3ece4", "#ddd1c4", "#c5b6a6")
LANG_COL = ["#7cc68c", "#8fb8de", "#c9b8a6", "#f0c06a"]
DISTRICT = ["forest", "lake", "cliffs", "meadow"]

# island growth: (commits needed, what appears)
UNLOCKS = [(0, "hut"), (100, "tree"), (300, "waterfall"), (500, "islet"), (800, "windmill"), (1200, "second hut"),
           (1600, "lighthouse"), (2000, "balloon"), (2500, "observatory"), (3500, "second islet"), (5000, "castle")]


def shade(hex_, f):
    c = [int(hex_[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{max(0, min(255, round(v * f))):02x}" for v in c)


def mix(a, b, t):
    a = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def chance(key, odds):
    return int(hashlib.sha256(key.encode()).hexdigest(), 16) % odds == 0


def poly(pts):
    return "M" + " L".join(f"{a:.1f} {b:.1f}" for a, b in pts) + "Z"


# ---------------------------------------------------------------- iso engine
class Iso:
    def __init__(self, ox, oy, s):
        self.ox, self.oy, self.s = ox, oy, s
        self.cubes = {}
        self.extra = {}
        self.mat = {}

    def P(self, x, y, z):
        return self.ox + (x - y) * self.s, self.oy + (x + y) * self.s / 2 - z * self.s

    def add(self, x, y, z, top, left=None, right=None):
        self.cubes[(x, y, z)] = (top, left or shade(top, .86), right or shade(top, .74))

    def put(self, key, markup):
        self.extra[key] = self.extra.get(key, "") + markup

    def face(self, x, y, z, f, u0, v0, u1, v1):
        P = self.P
        if f == "top":
            pts = [P(x + u0, y + v0, z + 1), P(x + u1, y + v0, z + 1), P(x + u1, y + v1, z + 1), P(x + u0, y + v1, z + 1)]
        elif f == "px":
            pts = [P(x + 1, y + u0, z + v0), P(x + 1, y + u1, z + v0), P(x + 1, y + u1, z + v1), P(x + 1, y + u0, z + v1)]
        else:
            pts = [P(x + u0, y + 1, z + v0), P(x + u1, y + 1, z + v0), P(x + u1, y + 1, z + v1), P(x + u0, y + 1, z + v1)]
        return poly(pts)

    def render(self):
        out = []
        for (x, y, z) in sorted(self.cubes, key=lambda c: (c[0] + c[1], c[2])):
            top, left, right = self.cubes[(x, y, z)]
            P = self.P
            h = (x * 73856093 ^ y * 19349663 ^ z * 83492791) & 0xffff
            tex = self.s >= 9
            if (x, y, z + 1) not in self.cubes:
                out.append(f'<path d="{poly([P(x, y, z + 1), P(x + 1, y, z + 1), P(x + 1, y + 1, z + 1), P(x, y + 1, z + 1)])}" fill="{top}"/>')
                if tex:   # a couple of lighter / darker pixels so blocks read as textured, not flat
                    u, v = .15 + (h % 5) * .14, .15 + (h // 5 % 5) * .14
                    out.append(f'<path d="{poly([P(x + u, y + v, z + 1), P(x + u + .2, y + v, z + 1), P(x + u + .2, y + v + .2, z + 1), P(x + u, y + v + .2, z + 1)])}" fill="{shade(top, 1.07)}"/>')
                    if h & 32:
                        u2, v2 = (u + .45) % .75 + .05, (v + .3) % .75 + .05
                        out.append(f'<path d="{poly([P(x + u2, y + v2, z + 1), P(x + u2 + .16, y + v2, z + 1), P(x + u2 + .16, y + v2 + .16, z + 1), P(x + u2, y + v2 + .16, z + 1)])}" fill="{shade(top, .93)}"/>')
            if (x, y + 1, z) not in self.cubes:
                out.append(f'<path d="{poly([P(x, y + 1, z), P(x + 1, y + 1, z), P(x + 1, y + 1, z + 1), P(x, y + 1, z + 1)])}" fill="{left}"/>')
                if tex and h & 2:
                    u, v = .12 + (h >> 4) % 6 * .13, .15 + (h >> 7) % 5 * .14
                    out.append(f'<path d="{poly([P(x + u, y + 1, z + v), P(x + u + .18, y + 1, z + v), P(x + u + .18, y + 1, z + v + .16), P(x + u, y + 1, z + v + .16)])}" fill="{shade(left, .9)}"/>')
            if (x + 1, y, z) not in self.cubes:
                out.append(f'<path d="{poly([P(x + 1, y, z), P(x + 1, y + 1, z), P(x + 1, y + 1, z + 1), P(x + 1, y, z + 1)])}" fill="{right}"/>')
                if tex and h & 4:
                    u, v = .12 + (h >> 9) % 6 * .13, .15 + (h >> 3) % 5 * .14
                    out.append(f'<path d="{poly([P(x + 1, y + u, z + v), P(x + 1, y + u + .18, z + v), P(x + 1, y + u + .18, z + v + .16), P(x + 1, y + u, z + v + .16)])}" fill="{shade(right, 1.08)}"/>')
            m = self.mat.get((x, y, z))
            if m and self.s >= 12:
                out.append(self._detail(x, y, z, m, top, left, right, h))
            if (x, y, z) in self.extra:
                out.append(self.extra[(x, y, z)])
        return "".join(out)

    def _detail(self, x, y, z, m, top, left, right, h):
        """Material detail on the visible faces: mortar for stone, planks for wood, shingles for roofs, leaves for crowns."""
        vis = {"top": (x, y, z + 1) not in self.cubes, "py": (x, y + 1, z) not in self.cubes, "px": (x + 1, y, z) not in self.cubes}
        out = []

        def lines(f, col, rects):
            d = "".join(self.face(x, y, z, f, *r) for r in rects)
            out.append(f'<path d="{d}" fill="{col}"/>')
        for f, base in (("py", left), ("px", right)):
            if not vis[f]:
                continue
            if m == "stone":
                off = .3 if (x + y + z) % 2 else .6
                lines(f, shade(base, .88), [(0, .48, 1, .53), (off, 0, off + .05, .48), ((off + .45) % .9, .53, (off + .45) % .9 + .05, 1)])
            elif m == "wood":
                lines(f, shade(base, .86), [(0, .32, 1, .35), (0, .65, 1, .68)])
            elif m == "roof":
                lines(f, shade(base, .84), [(0, .3, 1, .36), (0, .64, 1, .7)])
            elif m == "leaf":
                lines(f, shade(base, 1.1), [(.15 + (h >> 2) % 4 * .15, .5, .3 + (h >> 2) % 4 * .15, .65), (.55, .2 + (h >> 5) % 3 * .1, .7, .32 + (h >> 5) % 3 * .1)])
                lines(f, shade(base, .86), [(.2 + (h >> 4) % 3 * .2, .12, .32 + (h >> 4) % 3 * .2, .24)])
            elif m == "earth":
                lines(f, shade(base, .86), [(.2 + (h % 4) * .15, .3 + (h >> 3) % 3 * .2, .3 + (h % 4) * .15, .38 + (h >> 3) % 3 * .2)])
        if vis["top"] and m == "leaf":
            lines("top", shade(top, 1.08), [(.2, .2, .4, .4), (.55, .5, .75, .7)])
            lines("top", shade(top, .9), [(.6, .15, .75, .3)])
        if vis["top"] and m == "roof":
            lines("top", shade(top, .88), [(0, .45, 1, .55)])
        return "".join(out)

    def flat_clover(self, cx, cy, z, L, fill, leaves=4):
        rnd = random.Random(3)
        out = []
        for i in range(leaves):
            a = math.radians(i * 360 / leaves + (45 if leaves == 4 else 0))
            pts = leaf_pts(L, rnd, 0, 40)
            ca, sa = math.cos(a), math.sin(a)
            out.append(f'<path d="{poly([self.P(cx + px * ca - py * sa, cy + px * sa + py * ca, z) for px, py in pts])}" '
                       f'fill="{fill}" stroke="{shade(fill, .7)}" stroke-width="1.2"/>')
        return "".join(out)


def standing_clover(cx, cy, L, col, leaves=4, stem=40):
    rr = random.Random(5)
    out = [f'<path d="M{cx:.1f} {cy:.1f} q-3 {-stem / 2:.1f} 0 {-stem:.1f}" stroke="{shade(col, .6)}" stroke-width="2.2" fill="none" stroke-linecap="round"/>']
    for i in range(leaves):
        a = math.radians(i * 360 / leaves + (45 if leaves == 4 else 0))
        pts = [(cx + px * math.cos(a) - py * math.sin(a), cy - stem + (px * math.sin(a) + py * math.cos(a)) * .8) for px, py in leaf_pts(L, rr, 0, 36)]
        out.append(f'<path d="{poly(pts)}" fill="{col}" stroke="{shade(col, .65)}" stroke-width="1.2"/>')
    return "".join(out)


def sparkle(x, y, r, delay=0, fill="#fffbe6"):
    q = r * .2
    return (f'<path d="M{x:.1f} {y - r:.1f} Q{x + q:.1f} {y - q:.1f} {x + r:.1f} {y:.1f} Q{x + q:.1f} {y + q:.1f} {x:.1f} {y + r:.1f} '
            f'Q{x - q:.1f} {y + q:.1f} {x - r:.1f} {y:.1f} Q{x - q:.1f} {y - q:.1f} {x:.1f} {y - r:.1f}Z" fill="{fill}" class="tw" style="animation-delay:{delay:.1f}s"/>')


STYLE = """<style>
  .bob { animation: bob 5s ease-in-out infinite alternate; } @keyframes bob { from { transform: translateY(-5px); } to { transform: translateY(5px); } }
  .bob2 { animation: bob 7s ease-in-out infinite alternate-reverse; }
  .fall { animation: fall linear infinite; } @keyframes fall { from { transform: translate(0,0) rotate(0deg); } to { transform: translate(var(--dx),var(--dy)) rotate(var(--r)); } }
  .rain { animation: rain .7s linear infinite; } @keyframes rain { from { transform: translate(0,0); } to { transform: translate(-14px,60px); } }
  .drift { animation: drift 40s ease-in-out infinite alternate; } @keyframes drift { from { transform: translateX(-40px); } to { transform: translateX(40px); } }
  .glow { animation: glow 4s ease-in-out infinite; } @keyframes glow { 0%,100% { opacity: .55; } 50% { opacity: 1; } }
  .tw { transform-box: fill-box; transform-origin: center; animation: tw 2.2s ease-in-out infinite; } @keyframes tw { 0%,100% { transform: scale(.5); opacity: .35; } 50% { transform: scale(1.1); opacity: 1; } }
  .pour { animation: pour .9s linear infinite; } @keyframes pour { to { stroke-dashoffset: -28; } }
  .vine { transform-box: fill-box; transform-origin: top; animation: vine 4s ease-in-out infinite alternate; } @keyframes vine { from { transform: rotate(-5deg); } to { transform: rotate(5deg); } }
  .bird { animation: bird 16s ease-in-out infinite; } @keyframes bird { 50% { transform: translate(60px,-14px); } }
  .spin { transform-box: fill-box; transform-origin: center; animation: spin 6s linear infinite; } @keyframes spin { to { transform: rotate(360deg); } }
  .whale { animation: whale 16s ease-in-out infinite alternate; } @keyframes whale { from { transform: translate(14px, 6px); } to { transform: translate(-26px, -10px); } }
  .fluke { animation: fluke 3.4s ease-in-out infinite alternate; } @keyframes fluke { from { transform: rotate(-7deg); } to { transform: rotate(7deg); } }
  .fin { animation: fluke 2.6s ease-in-out infinite alternate-reverse; }
  .spout { transform-box: fill-box; transform-origin: center; animation: spout 5s ease-out infinite; opacity: 0; } @keyframes spout { 0% { transform: translate(0,0) scale(.3); opacity: 0; } 10% { opacity: .9; } 40% { transform: translate(-4px,-22px) scale(1.4); opacity: 0; } 100% { opacity: 0; } }
  .drip { animation: drip 4s ease-in infinite; } @keyframes drip { 0%, 60% { transform: translateY(0); opacity: 0; } 65% { opacity: 1; } 100% { transform: translateY(60px); opacity: 0; } }
  .blink { transform-box: fill-box; transform-origin: center; animation: blink 5s infinite; } @keyframes blink { 0%, 90%, 96%, 100% { transform: scaleY(1); } 93% { transform: scaleY(.08); } }
  .flap { transform-box: fill-box; transform-origin: center; animation: flap .22s ease-in-out infinite alternate; } @keyframes flap { to { transform: scaleX(.25); } }
  .bounce { animation: bounce 1.1s cubic-bezier(.5,0,.5,1) infinite alternate; } @keyframes bounce { to { transform: translateY(-22px); } }
  .hop { animation: hop 3.2s ease-in-out infinite; } @keyframes hop { 0%, 70%, 100% { transform: translate(0,0); } 76% { transform: translate(-6px,-9px); } 82% { transform: translate(-12px,0); } 88% { transform: translate(-6px,-7px); } 94% { transform: translate(0,0); } }
  .swish { animation: swish 1.8s ease-in-out infinite alternate; } @keyframes swish { from { transform: rotate(-12deg); } to { transform: rotate(14deg); } }
  .puff2 { transform-box: fill-box; transform-origin: center; animation: puff2 3.3s ease-out infinite; opacity: 0; } @keyframes puff2 { 0% { transform: translate(0,0) scale(.4); opacity: .8; } 100% { transform: translate(-22px,-40px) scale(1.8); opacity: 0; } }
  .ripple { transform-box: fill-box; transform-origin: center; animation: ripple 3.6s ease-out infinite; } @keyframes ripple { 0% { transform: scale(.2); opacity: 1; } 100% { transform: scale(1.4); opacity: 0; } }
  .burst { animation: burst 3.3s ease-out infinite; opacity: 0; } @keyframes burst { 0% { transform: scale(.1); opacity: 0; } 8% { opacity: 1; } 60% { transform: scale(1); opacity: .9; } 100% { transform: scale(1.15); opacity: 0; } }
  .snowfl { animation: snowfl linear infinite; } @keyframes snowfl { from { transform: translate(0,0); } to { transform: translate(-30px,230px); } }
  .wag { animation: wag .45s ease-in-out infinite alternate; } @keyframes wag { from { transform: rotate(-16deg); } to { transform: rotate(16deg); } }
  .zz { animation: zz 3s ease-out infinite; opacity: 0; } @keyframes zz { 0% { transform: translate(0,0); opacity: 0; } 20% { opacity: 1; } 100% { transform: translate(10px,-26px); opacity: 0; } }
  .breathe { transform-box: fill-box; transform-origin: bottom; animation: breathe 3.2s ease-in-out infinite; } @keyframes breathe { 50% { transform: scaleY(1.06); } }
  .hover { animation: hover 2.6s ease-in-out infinite alternate; } @keyframes hover { from { transform: translateY(0); } to { transform: translateY(-8px); } }
  .beam { transform-box: view-box; animation: beam 6s ease-in-out infinite alternate; } @keyframes beam { from { opacity: .15; } to { opacity: .6; } }
  .fly { animation: fly 9s ease-in-out infinite alternate; } @keyframes fly { from { transform: translate(-10px,6px); } to { transform: translate(14px,-8px); } }
  .star { stroke-dasharray: 0 300; animation: star 9s ease-in infinite; }
  @keyframes star { 0%, 80% { stroke-dasharray: 0 300; stroke-dashoffset: 0; opacity: 0; } 82% { opacity: 1; } 92% { stroke-dasharray: 70 300; stroke-dashoffset: -110; } 100% { stroke-dasharray: 0 300; stroke-dashoffset: -220; opacity: 0; } }
  .aurora { animation: aur 12s ease-in-out infinite alternate; } @keyframes aur { from { opacity: .25; transform: translateX(-20px); } to { opacity: .7; transform: translateX(20px); } }
  .rise { transform-box: fill-box; transform-origin: bottom; animation: rise 1.8s cubic-bezier(.2,.8,.2,1) both; } @keyframes rise { from { transform: scaleY(0); } }
  .sway2 { transform-box: fill-box; transform-origin: bottom; animation: sway2 3.5s ease-in-out infinite alternate; } @keyframes sway2 { from { transform: rotate(-6deg); } to { transform: rotate(6deg); } }
  @media (prefers-reduced-motion: reduce) { * { animation: none !important; } .star { display: none; } }
</style>"""


def svg(W, H, body, label, sky):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">'
            f'<defs>{STYLE}<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{sky[0]}"/><stop offset="1" stop-color="{sky[1]}"/></linearGradient>'
            f'<radialGradient id="halo"><stop offset="0" stop-color="#ffffff" stop-opacity=".9"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="warm"><stop offset="0" stop-color="#ffd98a" stop-opacity=".8"/><stop offset="1" stop-color="#ffd98a" stop-opacity="0"/></radialGradient>'
            f'<clipPath id="cl"><rect width="{W}" height="{H}" rx="18"/></clipPath></defs>'
            f'<g clip-path="url(#cl)"><rect width="{W}" height="{H}" fill="url(#bg)"/>{body}</g></svg>')


# ---------------------------------------------------------------- state
def make_state(today, phase, season, stats, waka, weekly, latest_repo, lucky_today, found):
    commits = stats["commits"]
    if weekly >= 25:
        weather = "sunny"
    elif weekly >= 8:
        weather = "clear"
    elif weekly >= 1:
        weather = "cloudy"
    else:
        weather = "rain"
    md = (today.month, today.day)
    holiday = None
    if md >= (12, 15) or md <= (1, 7):
        holiday = "new year"
    elif (3, 19) <= md <= (3, 23):
        holiday = "nooruz"
    elif (10, 28) <= md <= (11, 1):
        holiday = "halloween"
    key = f"{today.isoformat()}:{phase}"
    rare = set()
    if phase == "night" and chance(key + "star", 4):
        rare.add("shooting star")
    if phase == "night" and season == "winter" and chance(key + "aurora", 3):
        rare.add("aurora")
    if chance(key + "cat", 6):
        rare.add("cat")
    if weather == "sunny" and phase != "night" and chance(key + "rainbow", 2):
        rare.add("rainbow")
    unlocked = [name for need, name in UNLOCKS if commits >= need]
    nxt = next(((need, name) for need, name in UNLOCKS if commits < need), None)
    langs = []
    for l in waka["languages"]:
        if len(langs) < 3:
            langs.append((l["name"], l["percent"], l.get("hours", 0)))
    rest = waka["languages"][3:]
    if rest:
        langs.append(("Other", sum(l["percent"] for l in rest), sum(l.get("hours", 0) for l in rest)))
    return dict(today=today, phase=phase, season=season, stats=stats, weekly=weekly, weather=weather, holiday=holiday,
                rare=rare, unlocked=unlocked, next=nxt, langs=langs, total=waka.get("total", ""), wrange=waka.get("range", "last 30 days"), all_time=waka.get("all_time", ""), repo=latest_repo,
                lucky=lucky_today, found=found, level=commits // 100,
                festive=md >= (12, 1) or md <= (1, 7),          # garlands, snowman, lights on the board
                hats=md >= (12, 15) or md <= (1, 7),            # santa hats on keko and piki
                gift=md >= (12, 24) or md <= (1, 7),            # the chest is wrapped as a present
                fireworks=(md == (12, 31) and phase in ("evening", "night")) or (md == (1, 1) and phase == "night"),
                ny_days=(dt.date(today.year + 1, 1, 1) - today).days if today.month == 12 else 0,
                outing=outing(today, phase))


def outing(today, phase):
    """Where the pets are: Sunday daytime both ride the sky whale; Wednesday daytime piki chases bees in the meadow."""
    if phase == "night":
        return None
    return {6: "whale", 2: "meadow"}.get(today.weekday())


def sky_colors(st):
    sky = SKY[st["phase"]] or DAY_SKY[st["season"]]
    if st["weather"] in ("cloudy", "rain") and st["phase"] != "night":
        sky = (mix(sky[0], "#9aa3b5", .45 if st["weather"] == "rain" else .25), mix(sky[1], "#9aa3b5", .45 if st["weather"] == "rain" else .25))
    return sky


# ---------------------------------------------------------------- the island
def build_island(st, ox=860, oy=118, s=20):
    p = SEASONS[st["season"]]
    night = st["phase"] == "night"
    rnd = random.Random(4)
    iso = Iso(ox, oy, s)
    lights, under, front, overlay_skip = [], [], [], []
    U = set(st["unlocked"])

    N = 9
    cells = [(x, y) for x in range(N) for y in range(N) if (x - 4) ** 2 + (y - 4) ** 2 <= 4.7 ** 2]
    for x, y in cells:
        iso.add(x, y, 0, p["top2"] if rnd.random() < .18 else p["top"], p["side"][0], p["side"][1])
        r2 = (x - 4) ** 2 + (y - 4) ** 2
        iso.add(x, y, -1, p["side"][0], p["side"][0], p["side"][1])
        iso.mat[(x, y, -1)] = "earth"
        for z, rr in [(-2, 3.7), (-3, 2.8), (-4, 1.9), (-5, 1.0)]:
            if r2 <= rr ** 2:
                iso.add(x, y, z, shade(p["side"][0], .95), shade(p["side"][0], .8), shade(p["side"][1], .75))
    used = set()

    def stone(x, y, z):
        iso.add(x, y, z, *STONE)
        iso.mat[(x, y, z)] = "stone"
        used.add((x, y))

    def wood(x, y, z):
        iso.add(x, y, z, "#d9a877", "#b98a5e", "#9c7049")
        iso.mat[(x, y, z)] = "wood"
        used.add((x, y))

    def roof(x, y, z):
        iso.add(x, y, z, p["roof"])
        iso.mat[(x, y, z)] = "roof"

    def window(x, y, z, f, lit=True, shelf=False):
        col = "#ffd98a" if (night or lit) else "#3a3550"
        iso.put((x, y, z), f'<path d="{iso.face(x, y, z, f, .26, .16, .74, .76)}" fill="#7a5238"/>'
                           f'<path d="{iso.face(x, y, z, f, .3, .2, .7, .72)}" fill="{col}"/>')
        if lit or night:   # curtains + cross bars + a sill
            iso.put((x, y, z), f'<path d="{iso.face(x, y, z, f, .3, .2, .37, .72)}" fill="#e98d8d" opacity=".85"/>'
                               f'<path d="{iso.face(x, y, z, f, .63, .2, .7, .72)}" fill="#e98d8d" opacity=".85"/>'
                               f'<path d="{iso.face(x, y, z, f, .485, .2, .515, .72)}" fill="#7a5238"/>'
                               f'<path d="{iso.face(x, y, z, f, .3, .445, .7, .475)}" fill="#7a5238"/>'
                               f'<path d="{iso.face(x, y, z, f, .24, .12, .76, .17)}" fill="#c9a27a"/>')
        if shelf:  # tiny manga spines in the hut window
            for k, c in enumerate(["#e98d8d", "#8fb8de", "#f2d27a", "#b9a6e0"]):
                iso.put((x, y, z), f'<path d="{iso.face(x, y, z, f, .33 + k * .09, .22, .4 + k * .09, .5)}" fill="{c}"/>')
        if night:
            cx, cy = iso.P(x + (1 if f == "px" else .5), y + (1 if f == "py" else .5), z + .5)
            lights.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="16" fill="url(#warm)" class="glow"/>')

    # --- tower (height grows with commits)
    tower_h = 2 + min(4, st["stats"]["commits"] // 600)
    for z in range(1, tower_h + 1):
        for x, y in [(2, 2), (3, 2), (2, 3), (3, 3)]:
            stone(x, y, z)
    iso.put((3, 3, 1), f'<path d="{iso.face(3, 3, 1, "py", .25, 0, .75, .8)}" fill="#6b4a36"/>')
    for z in range(3, tower_h + 1, 2):
        window(3, 2, z, "px", lit=False)
        window(2, 3, z, "py", lit=False)
    stairs = [(4, 4, 1), (4, 3, 2), (4, 2, 3), (4, 1, 4), (3, 1, 5), (2, 1, 6)][:max(2, tower_h - 1)]
    for x, y, z in stairs:
        stone(x, y, z)
    top_z = tower_h + 1
    gx, gy = iso.P(3, 3, top_z)
    iso.put((3, 3, tower_h), f'<circle cx="{gx:.0f}" cy="{gy:.0f}" r="50" fill="url(#halo)" class="glow"/>' + iso.flat_clover(3, 3, top_z, 1.0, p["leaf"]))
    if "castle" in U:  # turrets on the tower corners
        for x, y in [(2, 2), (3, 2), (2, 3)]:
            roof(x, y, top_z)
    if "observatory" in U:
        for z in (1, 2):
            stone(5, 1, z)
        dx, dy = iso.P(5.5, 1.5, 3)
        iso.put((5, 1, 2), f'<path d="M{dx - 18:.1f} {dy:.1f} a18 18 0 0 1 36 0z" fill="#e8edf5" stroke="#9aa4b8" stroke-width="1.4"/>'
                           f'<path d="M{dx - 3:.1f} {dy - 17:.1f} l14 -14 l4 4 l-14 14z" fill="#5a6078"/>')

    # --- hut (+ manga in the window), second hut
    def hut(x0, y0, sign=False):
        for x, y in [(x0, y0), (x0 + 1, y0), (x0, y0 + 1), (x0 + 1, y0 + 1)]:
            for z in (1, 2):
                wood(x, y, z)
            roof(x, y, 3)
        roof(x0, y0, 4)
        roof(x0 + 1, y0, 4)
        iso.put((x0 + 1, y0 + 1, 1), f'<path d="{iso.face(x0 + 1, y0 + 1, 1, "py", .3, 0, .7, .85)}" fill="#6b4a36"/>')
        window(x0 + 1, y0, 2, "px", lit=True, shelf=True)
        window(x0, y0 + 1, 2, "py", lit=True)
        P = iso.P
        # chimney + smoke
        iso.put((x0 + 1, y0, 4), ibox(P, x0 + 1.5, y0 + .2, 5, .32, .32, .75, *_C("#9a8c86")) + ibox(P, x0 + 1.46, y0 + .16, 5.7, .4, .4, .12, *_C("#7d706b")))
        sx_, sy_ = P(x0 + 1.66, y0 + .36, 5.9)
        iso.put((x0 + 1, y0, 4), "".join(f'<circle cx="{sx_:.1f}" cy="{sy_:.1f}" r="5" fill="{"#f1eef6" if not night else "#8d88a6"}" class="puff2" style="animation-delay:{k * 1.1:.1f}s"/>' for k in range(3)))
        # porch lantern by the door
        lx_, ly_ = P(x0 + 1.95, y0 + 2.02, 1.75)
        iso.put((x0 + 1, y0 + 1, 1), f'<rect x="{lx_ - 2.5:.1f}" y="{ly_ - 3:.1f}" width="5" height="6" rx="1" fill="#ffd884" stroke="#5a3a22" stroke-width="1"/>')
        if night or st["phase"] == "evening":
            lights.append(f'<circle cx="{lx_:.0f}" cy="{ly_:.0f}" r="12" fill="url(#warm)" class="glow"/>')
        # flower box under the front window
        iso.put((x0, y0 + 1, 2), ibox(P, x0 + .22, y0 + 2, 2.02, .56, .1, .1, *_C("#8a5a3a"))
                + "".join(f'<circle cx="{P(x0 + .3 + k * .14, y0 + 2.05, 2.15)[0]:.1f}" cy="{P(x0 + .3 + k * .14, y0 + 2.05, 2.15)[1]:.1f}" r="1.8" fill="{c}"/>'
                          for k, c in enumerate(["#f5a9bf", "#ffd884", "#ffffff", "#c9a7f0"])))
        if st["season"] == "winter":   # icicles along the eaves
            for k in range(6):
                ix_, iy_ = P(x0 + .15 + k * .35, y0 + 2, 3)
                iso.put((x0 + 1, y0 + 1, 3), f'<path d="M{ix_ - 1.5:.1f} {iy_:.1f} l1.5 {5 + (k % 3) * 2} l1.5 {-5 - (k % 3) * 2}z" fill="#eef6ff"/>')
        if st["season"] == "winter":
            for x, y in [(x0, y0), (x0 + 1, y0)]:
                iso.put((x, y, 4), f'<path d="{iso.face(x, y, 4, "px", 0, .8, 1, 1)}" fill="#ffffff"/>')

    hut(6, 2)
    if "second hut" in U:
        hut(6, 5)

    # --- windmill
    if "windmill" in U:
        for z in (1, 2, 3):
            iso.add(1, 2, z, "#efe6da", "#d8c9b8", "#bfae9b")
            used.add((1, 2))
        roof(1, 2, 4)
        hx, hy = iso.P(2, 2.5, 3.6)
        blades = "".join(f'<path d="M0 0 L-3 -28 L3 -28Z" fill="#f3ece4" stroke="{shade(INK, 1.4)}" stroke-width="1" transform="rotate({a})"/>' for a in (0, 90, 180, 270))
        iso.put((1, 2, 4), f'<g transform="translate({hx:.1f} {hy:.1f})"><g class="spin">{blades}<circle r="3" fill="{INK}"/></g></g>')

    # --- reserved spot for holiday props (front, visible)
    hx, hy = 3, 7
    used.add((hx, hy))
    # --- you: sitting on the edge with a laptop, legs over the side
    used.update({(1, 7), (2, 7)})
    iso.put((1, 7, 0), coder(iso, 1, 7, night))
    if st["holiday"] == "new year":
        for c in [(2, 7), (4, 7), (3, 6), (3, 8)]:
            used.add(c)

    # --- districts by language share
    lang = st["langs"]
    tot = sum(l[1] for l in lang) or 1
    free = [(x, y) for x, y in cells if (x, y) not in used and 1 <= (x - 4) ** 2 + (y - 4) ** 2]
    angle = lambda c: (math.degrees(math.atan2(c[1] - 4, c[0] - 4)) - 45 + 360 + 180 / 2 * (lang[1][1] / tot if len(lang) > 1 else 0)) % 360
    order = [1, 0, 2, 3]  # python (the lake) faces the front, then TS, C++, other going round
    bounds, acc = [], 0
    for i in order:
        if i < len(lang):
            bounds.append((acc, acc + 360 * lang[i][1] / tot, i))
            acc += 360 * lang[i][1] / tot
    district = {}
    for c in free:
        a = angle(c)
        for lo, hi, i in bounds:
            if lo <= a < hi:
                district[c] = i
    # python lake (+ waterfall over the front edge)
    lake = sorted([c for c, i in district.items() if i == 1], key=lambda c: -(c[0] + c[1]))
    lake_n = max(2, round(len([c for c in district.values() if c == 1]) * .4))
    lake = lake[:lake_n]
    for x, y in lake:
        iso.cubes.pop((x, y, 0), None)
        iso.add(x, y, -1, p["water"], shade(p["water"], .85), shade(p["water"], .7))
        used.add((x, y))
    waterfall = None
    if "waterfall" in U and lake:
        edge = max(lake, key=lambda c: c[1] * 10 + c[0])
        waterfall = edge
    for c, i in district.items():
        if c in used:
            continue
        x, y = c
        if i == 0 and rnd.random() < .32:  # typescript forest
            h = rnd.choice([1, 1, 2])
            for z in range(1, h + 1):
                iso.add(x, y, z, shade(p["side"][1], 1.05), shade(p["side"][1], .9), shade(p["side"][1], .8))
            iso.add(x, y, h + 1, p["crown"])
            iso.mat[(x, y, h + 1)] = "leaf"
            used.add(c)
        elif i == 2 and rnd.random() < .35:  # c++ cliffs
            for z in range(1, rnd.choice([1, 2]) + 1):
                iso.add(x, y, z, "#c9c3cf", "#a9a2b3", "#8e879a")
            used.add(c)
        else:  # meadow: flowers and tufts
            fx, fy = iso.P(x + rnd.uniform(.3, .7), y + rnd.uniform(.3, .7), 1)
            if rnd.random() < .5:
                iso.put((x, y, 0), f'<path d="M{fx:.1f} {fy:.1f} v-7" stroke="#4f8a5b" stroke-width="1.4"/>'
                        + "".join(f'<circle cx="{fx + dx:.1f}" cy="{fy - 8 + dy:.1f}" r="2.2" fill="{p["flower"]}"/>' for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)))
                        + f'<circle cx="{fx:.1f}" cy="{fy - 8:.1f}" r="1.3" fill="#ffe7a3"/>')
            else:
                iso.put((x, y, 0), "".join(f'<path d="M{fx + dx:.1f} {fy:.1f} q{dx * .4:.1f} -5 {dx * .9:.1f} -9" stroke="{shade(p["leaf"], .8)}" '
                                           f'stroke-width="1.5" fill="none" stroke-linecap="round"/>' for dx in (-3, 0, 3)))

    # --- cozy props on what's left of the meadow
    rc = random.Random(f"cozy{st['level']}")
    P = iso.P
    meadow = [c for c in cells if c not in used and (c[0], c[1], 0) in iso.cubes and (c[0], c[1], 1) not in iso.cubes
              and 1 <= (c[0] - 4) ** 2 + (c[1] - 4) ** 2]
    rc.shuffle(meadow)
    kinds = ["lantern", "barrel", "bush", "crate", "mushrooms", "pot", "logs", "lantern", "bush", "rock"]
    for (x, y), kind in zip(meadow, kinds):
        u, v = rc.uniform(.25, .55), rc.uniform(.25, .55)
        bx, by = x + u, y + v
        if kind == "lantern":
            m = ibox(P, bx, by, 1, .08, .08, .75, *_C("#5a4a44")) + ibox(P, bx - .07, by - .07, 1.75, .22, .22, .2, *_C("#ffd884"))
            m += ibox(P, bx - .09, by - .09, 1.95, .26, .26, .06, *_C("#5a4a44"))
            if night or st["phase"] == "evening":
                gx_, gy_ = P(bx + .04, by + .04, 1.85)
                lights.append(f'<circle cx="{gx_:.0f}" cy="{gy_:.0f}" r="14" fill="url(#warm)" class="glow"/>')
        elif kind == "barrel":
            m = ibox(P, bx, by, 1, .3, .3, .38, *_C("#a8693d")) + ibox(P, bx - .01, by - .01, 1.1, .32, .32, .05, *_C("#5a4a44")) + ibox(P, bx - .01, by - .01, 1.27, .32, .32, .05, *_C("#5a4a44"))
        elif kind == "crate":
            m = ibox(P, bx, by, 1, .32, .32, .3, *_C("#c99a6a")) + ibox(P, bx + .2, by + .05, 1.3, .2, .2, .18, *_C("#d9b07e"))
        elif kind == "bush":
            g_ = shade(p["crown"] if st["season"] != "winter" else "#e8eef8", .92)
            m = ibox(P, bx, by, 1, .42, .36, .26, *_C(g_)) + ibox(P, bx + .1, by + .06, 1.26, .26, .24, .16, *_C(shade(g_, 1.06)))
            if st["season"] in ("summer", "autumn"):
                m += "".join(f'<circle cx="{P(bx + dx, by + .37, 1.12 + dz)[0]:.1f}" cy="{P(bx + dx, by + .37, 1.12 + dz)[1]:.1f}" r="1.4" fill="#e0574c"/>' for dx, dz in ((.1, .05), (.25, .12), (.33, .02)))
        elif kind == "mushrooms":
            m = ""
            for dx, dy, h_ in ((0, 0, .18), (.18, .1, .12), (.08, .22, .1)):
                m += ibox(P, bx + dx + .04, by + dy + .04, 1, .06, .06, h_, *_C("#f3ece4")) + ibox(P, bx + dx, by + dy, 1 + h_, .14, .14, .06, *_C("#e0574c"))
        elif kind == "pot":
            m = ibox(P, bx, by, 1, .22, .22, .18, *_C("#c97a5a")) + ibox(P, bx + .04, by + .04, 1.18, .14, .14, .2, *_C(p["leaf"]))
        elif kind == "logs":
            m = "".join(ibox(P, bx, by + k * .14, 1 + (k % 2) * .0, .42, .12, .12, *_C("#9c7049")) for k in range(3)) + ibox(P, bx, by + .07, 1.12, .42, .12, .12, *_C("#8a5a3a"))
        else:   # rock
            m = ibox(P, bx, by, 1, .3, .24, .14, *_C("#b8b2c0")) + ibox(P, bx + .06, by + .04, 1.14, .16, .14, .08, *_C("#c9c3cf"))
        used.add((x, y))
        iso.put((x, y, 0), m)
    # stepping stones from the hut door towards the tower
    for (x, y) in [(5, 4), (6, 4)]:
        if (x, y, 0) in iso.cubes and (x, y, 1) not in iso.cubes:
            iso.put((x, y, 0), "".join(f'<path d="{iso.face(x, y, 0, "top", u, v, u + .26, v + .2)}" fill="#cfc8c0"/>' for u, v in ((.1, .4), (.55, .35))))
    # ivy climbing the tower
    for (x, y, z, f) in [(3, 2, 1, "px"), (3, 2, 2, "px"), (2, 3, 1, "py")]:
        for k in range(5):
            u, v = .1 + ((k * 37 + x * 11 + z * 7) % 70) / 100, .05 + ((k * 23 + z * 13) % 60) / 100
            iso.put((x, y, z), f'<path d="{iso.face(x, y, z, f, u, v, u + .14, v + .12)}" fill="{shade(p["leaf"], .85 if k % 2 else 1)}"/>')

    # --- holiday props
    if st["holiday"] == "halloween":
        iso.add(hx, hy, 1, "#f08a3c", "#d9742a", "#bf6020")
        iso.put((hx, hy, 1), f'<path d="{iso.face(hx, hy, 1, "py", .2, .45, .4, .7)}" fill="#2b2540"/><path d="{iso.face(hx, hy, 1, "py", .6, .45, .8, .7)}" fill="#2b2540"/>'
                             f'<path d="{iso.face(hx, hy, 1, "py", .25, .15, .75, .3)}" fill="#2b2540"/>')
        if night:
            cx, cy = iso.P(hx + .5, hy + 1, 1.5)
            lights.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="20" fill="url(#warm)" class="glow"/>')
    elif st["holiday"] == "new year":
        # voxel fir: two wide tiers, a narrow top, a gold star cube; garland lights on the visible faces
        g1, g2, g3 = "#4f9a62", "#5fae72", "#6fbf80"
        plus = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]
        iso.add(hx, hy, 1, "#8f6643")  # trunk
        for dx, dy in plus:
            iso.add(hx + dx, hy + dy, 2, g1)
        iso.add(hx, hy, 3, g2)
        iso.add(hx, hy, 4, g3)
        iso.add(hx, hy, 5, "#f2c94c", "#d9ad35", "#c0962a")
        if st["season"] == "winter":  # snow on the lower tier
            for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                iso.put((hx + dx, hy + dy, 2), f'<path d="{iso.face(hx + dx, hy + dy, 2, "top", .1, .1, .9, .9)}" fill="#ffffff" opacity=".85"/>')
        bulbs = ["#ffd98a", "#f28b82", "#9fd0ec", "#f5a9bf"]
        for (x, y, z, f) in [(hx + 1, hy, 2, "px"), (hx, hy + 1, 2, "py"), (hx, hy, 3, "px"), (hx, hy, 3, "py"), (hx, hy, 4, "px"), (hx, hy, 4, "py")]:
            for k in range(3):
                u, v = rnd.uniform(.15, .85), rnd.uniform(.2, .8)
                cx, cy = iso.P(x + (1 if f == "px" else u), y + (1 if f == "py" else u), z + v)
                lights.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.6" fill="{rnd.choice(bulbs)}" class="tw" style="animation-delay:{-rnd.uniform(0, 2):.1f}s"/>')
        sx_, sy_ = iso.P(hx + .5, hy + .5, 6.3)
        lights.append(sparkle(sx_, sy_, 9, fill="#ffe7a3"))
        if night:
            cx, cy = iso.P(hx + .5, hy + .5, 3)
            lights.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="44" fill="url(#warm)" class="glow"/>')
        # gift boxes
        for (x, y), c in [((2, 8), "#e98d8d"), ((4, 8), "#8fb8de")]:
            if (x, y, 0) in iso.cubes:
                gb = Iso(*iso.P(x + .5, y + .2, 1), 6)
                gb.add(0, 0, 0, c)
                gb.put((0, 0, 0), f'<path d="{gb.face(0, 0, 0, "top", .42, 0, .58, 1)}" fill="#fff7d6"/><path d="{gb.face(0, 0, 0, "top", 0, .42, 1, .58)}" fill="#fff7d6"/>')
                front.append(gb.render())
    elif st["holiday"] == "nooruz":
        a0, a1 = iso.P(3, 2.5, tower_h + .6), iso.P(7, 2.5, 4.6)
        flags = ""
        for k in range(1, 8):
            t = k / 8
            fx = a0[0] + (a1[0] - a0[0]) * t
            fy = a0[1] + (a1[1] - a0[1]) * t + 16 * math.sin(math.pi * t)
            flags += f'<path d="M{fx - 5:.1f} {fy:.1f} L{fx + 5:.1f} {fy:.1f} L{fx:.1f} {fy + 10:.1f}Z" fill="{["#e63946", "#f4a261", "#2a9d8f", "#e9c46a"][k % 4]}"/>'
        front.append(f'<path d="M{a0[0]:.1f} {a0[1]:.1f} Q{(a0[0] + a1[0]) / 2:.1f} {(a0[1] + a1[1]) / 2 + 18:.1f} {a1[0]:.1f} {a1[1]:.1f}" stroke="{INK}" stroke-width="1.2" fill="none"/>{flags}')

    body = iso.render()

    # waterfall
    if waterfall:
        x, y = waterfall
        a0, a1 = iso.P(x, y + 1, 0), iso.P(x + 1, y + 1, 0)
        depth = 100  # the water thins out into mist instead of running off the card
        wf = (f'<linearGradient id="wfade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{p["water"]}" stop-opacity=".9"/>'
              f'<stop offset=".6" stop-color="{p["water"]}" stop-opacity=".55"/><stop offset="1" stop-color="{p["water"]}" stop-opacity="0"/></linearGradient>'
              f'<path d="M{a0[0]:.1f} {a0[1]:.1f} L{a1[0]:.1f} {a1[1]:.1f} L{a1[0]:.1f} {a1[1] + depth:.1f} L{a0[0]:.1f} {a0[1] + depth:.1f}Z" fill="url(#wfade)"/>')
        for k in range(5):
            xk = a0[0] + (a1[0] - a0[0]) * (k + .5) / 5
            yk = a0[1] + (a1[1] - a0[1]) * (k + .5) / 5
            wf += f'<path d="M{xk:.1f} {yk:.1f} V{yk + depth * .8:.1f}" stroke="#ffffff" stroke-width="1.6" stroke-dasharray="10 18" class="pour" style="animation-delay:{-k * .27:.2f}s" opacity=".6"/>'
        mx, my = (a0[0] + a1[0]) / 2, a1[1] + depth * .85
        wf += "".join(f'<circle cx="{mx + dx:.1f}" cy="{my + dy:.1f}" r="{r}" fill="#ffffff" opacity=".28" class="glow" style="animation-delay:{-k:.1f}s"/>'
                      for k, (dx, dy, r) in enumerate([(-10, 0, 10), (8, 4, 12), (0, 12, 9), (-16, 12, 7), (16, 14, 7)]))
        front.append(wf)
        if "rainbow" in st["rare"]:
            cx, cy = (a0[0] + a1[0]) / 2, a1[1] + 90
            front.insert(0, "".join(f'<path d="M{cx - r} {cy} A{r} {r} 0 0 1 {cx + r} {cy}" stroke="{c}" stroke-width="5" fill="none" opacity=".45"/>'
                                    for r, c in zip(range(150, 115, -7), ["#f28b82", "#fbbc6c", "#fde58a", "#9fd6a8", "#8fb8de", "#b9a6e0"])))
    # vines + crystals under the island
    for k in range(9):
        vx, vy = iso.P(rnd.uniform(1.5, 8), rnd.uniform(1.5, 8), -2)
        ln = rnd.uniform(20, 46)
        under.append(f'<path d="M{vx:.1f} {vy:.1f} q{rnd.uniform(-6, 6):.1f} {ln / 2:.1f} 0 {ln:.1f}" stroke="{shade(p["leaf"], .75)}" stroke-width="1.8" '
                     f'fill="none" stroke-linecap="round" class="vine" style="animation-delay:{-rnd.uniform(0, 4):.1f}s"/>')
    cx_, cy_ = iso.P(4.5, 4.5, -5)
    for dx, h, col in [(-10, 22, "#b9a6e0"), (4, 30, "#cdb8f0"), (14, 16, "#a58fd6")]:
        under.append(f'<path d="M{cx_ + dx - 5:.1f} {cy_:.1f} L{cx_ + dx:.1f} {cy_ + h:.1f} L{cx_ + dx + 5:.1f} {cy_:.1f}Z" fill="{col}"/>')
        if night:
            lights.append(f'<circle cx="{cx_ + dx:.1f}" cy="{cy_ + h / 2:.1f}" r="12" fill="#cdb8f0" opacity=".35" class="glow"/>')

    # islet: bridge, garden of found clovers, bench (+cat), lantern / lighthouse, clay modules
    islet_markup = ""
    if "islet" in U:
        il = Iso(ox, oy, s)
        for x in (11, 12):
            for y in (3, 4, 5):
                il.add(x, y, 0, p["top"], p["side"][0], p["side"][1])
        for x, y in [(11, 4), (12, 4)]:
            il.add(x, y, -1, shade(p["side"][0], .95), shade(p["side"][0], .8), shade(p["side"][1], .75))
        # lighthouse or lantern
        if "lighthouse" in U:
            for z in (1, 2, 3):
                il.add(12, 3, z, "#f3ece4" if z % 2 else "#e98d8d")
            lx, ly = il.P(12.5, 3.5, 4)
            il.put((12, 3, 3), f'<rect x="{lx - 6:.1f}" y="{ly - 14:.1f}" width="12" height="14" fill="#ffd98a" stroke="{INK}" stroke-width="1.4"/>'
                               f'<path d="M{lx - 8:.1f} {ly - 14:.1f} L{lx:.1f} {ly - 24:.1f} L{lx + 8:.1f} {ly - 14:.1f}Z" fill="{p["roof"]}"/>')
            if night or st["phase"] == "evening":
                lights.append(f'<path d="M{lx:.1f} {ly - 7:.1f} L{lx + 170:.1f} {ly - 50:.1f} L{lx + 170:.1f} {ly + 30:.1f}Z" fill="#ffe7a3" class="beam"/>')
        else:
            lx, ly = il.P(12.5, 3.5, 1)
            il.put((12, 3, 0), f'<path d="M{lx:.1f} {ly:.1f} V{ly - 34:.1f}" stroke="#3a3550" stroke-width="2.5"/>'
                               f'<rect x="{lx - 5:.1f}" y="{ly - 46:.1f}" width="10" height="12" rx="2" fill="#ffd98a" stroke="#3a3550" stroke-width="1.5"/>')
            lights.append(f'<circle cx="{lx:.1f}" cy="{ly - 40:.1f}" r="{20 if night else 12}" fill="url(#warm)" class="glow"/>')
        # bench (+ cat sometimes)
        bx0, by0 = il.P(11.2, 5.4, 1)
        bench = (f'<path d="M{bx0:.1f} {by0:.1f} l18 9 M{bx0:.1f} {by0 - 7:.1f} l18 9" stroke="#8f6643" stroke-width="3" stroke-linecap="round"/>'
                 f'<path d="M{bx0 + 2:.1f} {by0 + 1:.1f} v6 M{bx0 + 16:.1f} {by0 + 8:.1f} v6" stroke="#6b4a36" stroke-width="2"/>')
        if "cat" in st["rare"]:
            cxk, cyk = bx0 + 9, by0 - 4
            bench += (f'<ellipse cx="{cxk:.1f}" cy="{cyk:.1f}" rx="6" ry="4.5" fill="#2b2540"/><circle cx="{cxk + 5:.1f}" cy="{cyk - 5:.1f}" r="3.6" fill="#2b2540"/>'
                      f'<path d="M{cxk + 3:.1f} {cyk - 8:.1f} l1 -3 l1.5 3 M{cxk + 6:.1f} {cyk - 8:.1f} l1 -3 l1.5 3" fill="#2b2540"/>'
                      f'<path d="M{cxk - 6:.1f} {cyk:.1f} q-6 -2 -5 -9" stroke="#2b2540" stroke-width="2" fill="none" stroke-linecap="round"/>')
        il.put((11, 5, 0), bench)
        # garden: one standing clover per lucky day, the newest one glows if today is lucky
        n = min(st["found"], 12)
        spots = [(11.25 + (k % 4) * .5, 3.2 + (k // 4) * .45) for k in range(n)]
        garden = ""
        for k, (gxk, gyk) in enumerate(spots):
            px_, py_ = il.P(gxk, gyk, 1)
            newest = st["lucky"] and k == n - 1
            if newest:
                garden += f'<circle cx="{px_:.1f}" cy="{py_ - 14:.1f}" r="26" fill="url(#halo)" class="glow"/>'
            garden += f'<g class="sway2">{standing_clover(px_, py_, 5.5 if not newest else 7, p["leaf"], 4, 14 if not newest else 20)}</g>'
        il.put((11, 3, 0), garden)
        # clay modules (tiny cubes) by the bench
        clay = Iso(*il.P(12.2, 5.1, 1), 5)
        for (x, y, z), c in [((0, 0, 0), "#e9b3a0"), ((1, 0, 0), "#a9c9e9"), ((0, 0, 1), "#f2d27a")]:
            clay.add(x, y, z, c)
        il.put((12, 5, 0), clay.render())
        bridge = ""
        for k in range(9):
            bridge += f'<path d="{iso.face(9 + k * .22, 4, 0, "top", 0, 0, .17, 1)}" fill="#c99a6a" stroke="#8f6643" stroke-width=".8"/>'
        r0, r1 = iso.P(9, 4, 1.3), iso.P(11, 4, 1.3)
        bridge += f'<path d="M{r0[0]:.1f} {r0[1]:.1f} Q{(r0[0] + r1[0]) / 2:.1f} {(r0[1] + r1[1]) / 2 + 8:.1f} {r1[0]:.1f} {r1[1]:.1f}" stroke="#8f6643" stroke-width="1.6" fill="none"/>'
        islet_markup = bridge + il.render()

    # now-building signpost by the hut
    if st["repo"]:
        sx0, sy0 = iso.P(5.5, 3.5, 1)
        front.append(f'<path d="M{sx0:.1f} {sy0:.1f} v-26" stroke="#6b4a36" stroke-width="3"/>'
                     f'<path d="M{sx0 - 2:.1f} {sy0 - 30:.1f} l26 13 v10 l-26 -13z" fill="#e7c49a" stroke="#6b4a36" stroke-width="1.6"/>')

    # second islet: a little floating rock with a tree, drifting on its own
    if "second islet" in U:
        i2 = Iso(ox - 250, oy + 210, s * .8)
        for x, y in [(0, 0), (1, 0), (0, 1), (1, 1)]:
            i2.add(x, y, 0, p["top"], p["side"][0], p["side"][1])
        i2.add(0, 0, -1, shade(p["side"][0], .9))
        i2.add(1, 1, 1, shade(p["side"][1], 1.05)); i2.add(1, 1, 2, p["crown"])
        front.append(f'</g><g class="bob2">{i2.render()}</g><g>')

    # balloon, built from cubes like everything else
    extra_air = ""
    if "balloon" in U:
        bx_, by_ = ox - 230, oy + 40
        bal = Iso(bx_, by_, 8)
        stripes = ["#e98d8d", "#f6e1c8"]
        layers = {0: [(1, 1), (2, 1), (1, 2), (2, 2)],
                  1: [(x, y) for x in range(4) for y in range(4) if (x, y) not in [(0, 0), (3, 3), (0, 3), (3, 0)]],
                  2: [(x, y) for x in range(4) for y in range(4)],
                  3: [(x, y) for x in range(4) for y in range(4)],
                  4: [(x, y) for x in range(4) for y in range(4) if (x, y) not in [(0, 0), (3, 3), (0, 3), (3, 0)]],
                  5: [(1, 1), (2, 1), (1, 2), (2, 2)]}
        for z, cs in layers.items():
            for x, y in cs:
                bal.add(x, y, z + 4, stripes[x % 2])
        bal.add(1, 1, 0, "#c99a6a", "#a97a4c", "#8f6643")  # basket
        bal.add(2, 1, 0, "#c99a6a", "#a97a4c", "#8f6643")
        bal.add(1, 2, 0, "#c99a6a", "#a97a4c", "#8f6643")
        bal.add(2, 2, 0, "#c99a6a", "#a97a4c", "#8f6643")
        ropes = ""
        for (x, y) in [(1, 1), (3, 1), (1, 3), (3, 3)]:
            p0, p1 = bal.P(x, y, 1), bal.P(x + (0 if x == 1 else 0), y, 4)
            ropes += f'<path d="M{p0[0]:.1f} {p0[1]:.1f} L{p1[0]:.1f} {p1[1]:.1f}" stroke="{INK}" stroke-width="1" opacity=".55"/>'
        extra_air = f'<g class="fly">{ropes}{bal.render()}</g>'
    # fireflies on summer nights
    if night and st["season"] in ("summer", "spring"):
        for k in range(10):
            fx, fy = iso.P(rnd.uniform(0, 9), rnd.uniform(0, 9), rnd.uniform(1, 3))
            lights.append(f'<circle cx="{fx:.0f}" cy="{fy:.0f}" r="2" fill="#f7f3a0" class="tw" style="animation-delay:{-rnd.uniform(0, 2):.1f}s"/>')

    world = f'<g class="bob">{"".join(under)}{body}{islet_markup}{"".join(front)}</g>{extra_air}'
    return world, "".join(lights), iso


# ---------------------------------------------------------------- the dog
DOG_NAME = "keko"


def dog_mood(st):
    """happy: committed today · waiting: not yet today · sleep: night, or 3+ quiet days."""
    days = (st.get("calendar") or {}).get("days") or []
    if st["phase"] == "night":
        return "sleep"
    if not days:
        return "waiting"
    if days[-1][1] > 0:
        return "happy"
    quiet = 0
    for _, c in reversed(days):
        if c:
            break
        quiet += 1
    return "sleep" if quiet >= 3 else "waiting"


def ibox(P, x, y, z, dx, dy, dz, top, py, px):
    return (f'<path d="{poly([P(x, y, z + dz), P(x + dx, y, z + dz), P(x + dx, y + dy, z + dz), P(x, y + dy, z + dz)])}" fill="{top}"/>'
            f'<path d="{poly([P(x, y + dy, z), P(x + dx, y + dy, z), P(x + dx, y + dy, z + dz), P(x, y + dy, z + dz)])}" fill="{py}"/>'
            f'<path d="{poly([P(x + dx, y, z), P(x + dx, y + dy, z), P(x + dx, y + dy, z + dz), P(x + dx, y, z + dz)])}" fill="{px}"/>')


def _C(c, d=1):
    return shade(c, 1.07 * d), shade(c, .86 * d), shade(c, .7 * d)


def santa_hat(P, x, y, z, w, dpt, d=1):
    """Stepped voxel santa hat sitting on a head whose top face starts at (x, y, z), size w x dpt."""
    red, white = "#d9453f", "#fbf7f0"
    out = [ibox(P, x - .15, y - .15, z, w + .3, dpt + .3, .55 * w / 4, *_C(white, d))]
    z += .55 * w / 4
    for k, f in enumerate((.8, .55, .32)):
        ww, dd = w * f, dpt * f
        out.append(ibox(P, x + (w - ww) / 2 + k * .12 * w, y + (dpt - dd) / 2 - k * .1 * dpt, z, ww, dd, .3 * w, *_C(red, d)))
        z += .3 * w
    out.append(ibox(P, x + w * .55, y + dpt * .05, z - .05 * w, .22 * w, .22 * w, .22 * w, *_C(white, d)))
    return "".join(out)


def dog(P, v, mood, night, hat=False):
    """A voxel leonberger (golden coat, lighter mane, black mask, dark hanging ears), facing the viewer (+y).
    P: projection in voxel units, v: pixels per voxel (for strokes)."""
    d = .8 if night else 1
    coat, leg, mane, ear, mask, paw = "#cf8f4c", "#b0723c", "#e6b071", "#5a3620", "#2a2230", "#e9c08e"
    B = lambda x, y, z, dx, dy, dz, c: out.append(ibox(P, x, y, z, dx, dy, dz, *_C(c, d)))  # noqa: E731
    out = []
    face = lambda y, x0, z0, x1, z1: poly([P(x0, y, z0), P(x1, y, z0), P(x1, y, z1), P(x0, y, z1)])  # noqa: E731

    if mood == "happy":   # standing, tail wagging, tongue out
        ax, ay = P(3, 1, 7.6)
        tail = []
        for (x, y, z, dx, dy, dz) in [(2.2, -1.2, 7.4, 1.6, 1.6, 1.6), (2.2, -2.4, 8.6, 1.6, 1.6, 1.8), (2.3, -2.9, 10.2, 1.4, 1.4, 1.4)]:
            tail.append(ibox(P, x, y, z, dx, dy, dz, *_C(mane, d)))
        out.append(f'<g class="wag" style="transform-origin:{ax:.1f}px {ay:.1f}px">{"".join(tail)}</g>')
        for x in (1, 3.6):
            B(x, 1.2, 0, 1.4, 1.6, 4.2, leg); B(x, 1.2, 0, 1.4, 1.6, 1, paw)
        B(.6, 1, 4, 4.8, 8.6, 4, coat)
        B(1.6, 1.4, 8, 2.8, 6, .5, shade(coat, .9))          # darker saddle
        for x in (1, 3.6):
            B(x, 8.2, 0, 1.4, 1.6, 4.2, leg); B(x, 8.2, 0, 1.4, 1.6, 1, paw)
        B(0, 7.4, 3.6, 6, 3.4, 5.6, mane)                     # the lion mane
        B(.9, 9.2, 8.6, 4.2, 1.4, .7, "#d9534f")              # collar
        tgx, tgy = P(3, 10.6, 8.4)
        out.append(f'<circle cx="{tgx:.1f}" cy="{tgy:.1f}" r="{v * .45:.1f}" fill="#ffd25a" stroke="#b8862e" stroke-width="1"/>')
        B(.4, 10.2, 9, 1.1, 2.2, 3.2, ear)
        B(1, 9.6, 8.4, 4, 3.6, 4, coat)                        # head
        B(.2, 12.6, 8.2, 5.6, .3, 1.2, mane)                   # cheek fluff
        B(1.9, 13.2, 8.4, 2.2, 2, 2, mask)                     # muzzle
        out.append(f'<path d="{face(13.21, 1.1, 10.2, 4.9, 11.6)}" fill="{shade(mask, 1.4)}" opacity=".55"/>')   # mask round the eyes
        out.append('<g class="blink">' + "".join(f'<path d="{face(13.22, ex, 10.6, ex + .9, 11.3)}" fill="#f7f1e3"/><path d="{face(13.23, ex + .2, 10.6, ex + .7, 11.1)}" fill="{INK}"/>' for ex in (1.5, 3.6)) + '</g>')
        out.append(f'<path d="{face(15.21, 2.6, 9.2, 3.4, 10.4)}" fill="{INK}"/>')                # nose
        out.append(f'<path d="{face(15.22, 2.6, 7.4, 3.4, 8.6)}" fill="#f08a9a"/>')               # tongue
        B(4.5, 10.2, 9, 1.1, 2.2, 3.2, ear)
    else:                 # lying: head up while waiting, head on the paws while asleep
        sleep = mood == "sleep"
        tail = [(5.6, 1.5, 0, 1.4, 3, 1.4), (5.4, 4.5, 0, 1.4, 3, 1.2)] if sleep else [(2.2, -1.6, 0, 1.6, 2.8, 1.4), (2.3, -3.6, .2, 1.4, 2.2, 1.2)]
        for t in tail[::-1] if not sleep else []:
            B(*t, mane)
        B(.4, 1, 0, 5.2, 8.6, 3.8, coat)
        B(1.4, 1.4, 3.8, 3.2, 6, .4, shade(coat, .9))
        if sleep:
            for t in tail:
                B(*t, mane)
        B(0, 7.4, 0, 6, 3.4, 5, mane)
        if not sleep:
            B(.9, 9.2, 4.9, 4.2, 1.4, .7, "#d9534f")
        for x in (1, 3.6):
            B(x, 10.4, 0, 1.4, 3.8, 1, paw)
        hz = 1 if sleep else 4.6
        B(.4, 10.2, hz + .8, 1.1, 2.2, 3, ear)
        B(1, 9.6, hz, 4, 3.6, 4, coat)
        B(1.9, 13.2, hz, 2.2, 2, 2, mask)
        out.append(f'<path d="{face(13.21, 1.1, hz + 1.8, 4.9, hz + 3.2)}" fill="{shade(mask, 1.4)}" opacity=".55"/>')
        out.append(f'<path d="{face(15.21, 2.6, hz + .8, 3.4, hz + 2)}" fill="{INK}"/>')
        if sleep:
            for ex in (1.5, 3.6):
                out.append(f'<path d="{face(13.22, ex, hz + 2.2, ex + .9, hz + 2.5)}" fill="{INK}"/>')
        else:
            out.append('<g class="blink">' + "".join(f'<path d="{face(13.22, ex, hz + 2.2, ex + .9, hz + 2.9)}" fill="#f7f1e3"/><path d="{face(13.23, ex + .2, hz + 2.2, ex + .7, hz + 2.7)}" fill="{INK}"/>' for ex in (1.5, 3.6)) + '</g>')
        B(4.5, 10.2, hz + .8, 1.1, 2.2, 3, ear)
        if sleep:
            zx, zy = P(5, 12, hz + 6)
            for k in range(3):
                out.append(f'<path d="M{zx:.1f} {zy:.1f} h{v * 1.4:.1f} l{-v * 1.4:.1f} {v * 1.6:.1f} h{v * 1.4:.1f}" stroke="{"#e8e4f4" if night else INK}" '
                           f'stroke-width="{v * .35:.1f}" fill="none" stroke-linejoin="round" class="zz" style="animation-delay:{k:.0f}s"/>')
    if hat:
        top = 12.4 if mood == "happy" else (1 if mood == "sleep" else 4.6) + 4
        out.append(santa_hat(P, 1.3, 9.9, top, 3.4, 3.0, .8 if night else 1))
    title = {"happy": "happy: there was a commit today", "waiting": "waiting for today's commit", "sleep": "asleep"}[mood]
    return f'<g><title>{DOG_NAME} is {title}</title>{"".join(out)}</g>'


def dog_friends(P, v, mood, night, opened, cx0, cy0):
    """So keko is not bored: a ball, a little bird on the chest, a butterfly (a firefly at night)."""
    out = []
    # ball: bounces when keko is happy, otherwise rests by the paws
    bx, by = P(8.2, 14.5, 0)
    ball = (f'<circle cx="{bx:.1f}" cy="{by - 9:.1f}" r="9" fill="#e0574c"/>'
            f'<path d="M{bx - 9:.1f} {by - 9:.1f} a9 9 0 0 0 18 0z" fill="#f7f1e3"/>'
            f'<path d="M{bx - 9:.1f} {by - 9:.1f} h18" stroke="{INK}" stroke-width="1.4"/><circle cx="{bx - 3:.1f}" cy="{by - 13:.1f}" r="2" fill="#ffffff" opacity=".7"/>')
    out.append(f'<ellipse cx="{bx:.1f}" cy="{by:.1f}" rx="8" ry="3" fill="{INK}" opacity=".15"/>')
    out.append(f'<g class="bounce">{ball}</g>' if mood == "happy" else ball)
    # a little bird on the chest (not at night)
    if not night:
        wx, wy = P(cx0 + 8.6, cy0 - .7, 13.2) if opened else P(cx0 + 7.5, cy0 + 3, 8.6)
        bird = (f'<ellipse cx="{wx:.1f}" cy="{wy - 6:.1f}" rx="7" ry="5.5" fill="#6a8fd6"/>'
                f'<circle cx="{wx - 5:.1f}" cy="{wy - 11:.1f}" r="4.2" fill="#6a8fd6"/>'
                f'<path d="M{wx - 9:.1f} {wy - 11:.1f} l-4 1.5 l4 1.5z" fill="#f0a63c"/>'
                f'<circle cx="{wx - 6:.1f}" cy="{wy - 12:.1f}" r="1.1" fill="{INK}"/>'
                f'<ellipse cx="{wx - 1:.1f}" cy="{wy - 4:.1f}" rx="4" ry="2.6" fill="#f3eee6"/>'
                f'<path d="M{wx + 6:.1f} {wy - 7:.1f} l6 -3 l-1 5z" fill="#4f6fb4"/>'
                f'<path d="M{wx - 2:.1f} {wy - 1:.1f} v2 M{wx + 1:.1f} {wy - 1:.1f} v2" stroke="#f0a63c" stroke-width="1.2"/>')
        out.append(f'<g class="hop">{bird}</g>')
    # butterfly (firefly at night) circling around keko's head
    hx, hy = P(3, 12, 14.5)
    path = f"M{hx + 34:.1f} {hy:.1f} a34 13 0 1 1 -68 0 a34 13 0 1 1 68 0"
    if night:
        bug = '<circle r="6" fill="url(#halo)" opacity=".9"/><circle r="2" fill="#f7f3a0"/>'
    else:
        bug = ('<g class="flap"><path d="M0 0 C-7 -9 -10 -2 -2 1Z M0 0 C7 -9 10 -2 2 1Z" fill="#f5a9bf"/>'
               '<path d="M0 0 C-5 6 -7 2 -1 1Z M0 0 C5 6 7 2 1 1Z" fill="#e98d8d"/></g><path d="M0 -3 v5" stroke="#2b2540" stroke-width="1.2"/>')
    out.append(f'<g>{bug}<animateMotion dur="9s" repeatCount="indefinite" path="{path}"/></g>')
    return "".join(out)


SYNODIC = 29.530588853
PHASE_NAMES = ["new moon", "waxing crescent", "first quarter", "waxing gibbous",
               "full moon", "waning gibbous", "last quarter", "waning crescent"]


def moon_age(day):
    """Days since the last new moon, at midnight in Bishkek (18:00 UTC). Reference new moon: 2000-01-06 18:14 UTC."""
    from datetime import datetime, timezone
    ref = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)
    t = datetime(day.year, day.month, day.day, 18, 0, tzinfo=timezone.utc)
    return ((t - ref).total_seconds() / 86400) % SYNODIC


def moon_name(day):
    return PHASE_NAMES[int((moon_age(day) / SYNODIC) * 8 + .5) % 8]


def moon(day, cx, cy, R):
    """Tonight's real moon: lit part = outer half-circle + elliptic terminator (northern hemisphere view)."""
    age = moon_age(day)
    th = 2 * math.pi * age / SYNODIC
    lit = (1 - math.cos(th)) / 2
    rx = R * abs(math.cos(th))
    top, bot = f"{cx:.1f} {cy - R:.1f}", f"{cx:.1f} {cy + R:.1f}"
    if th < math.pi:   # waxing: right side lit
        d = f"M{top} A{R} {R} 0 0 1 {bot} A{rx:.2f} {R} 0 0 {0 if math.cos(th) > 0 else 1} {top}Z"
    else:              # waning: left side lit
        d = f"M{top} A{R} {R} 0 0 0 {bot} A{rx:.2f} {R} 0 0 {1 if math.cos(th) > 0 else 0} {top}Z"
    out = [f'<g><title>{moon_name(day)} · {round(lit * 100)}% lit</title>',
           f'<circle cx="{cx}" cy="{cy}" r="{R * 3.2:.0f}" fill="url(#halo)" opacity="{.15 + .5 * lit:.2f}"/>',
           f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#ffffff" opacity=".1"/>']
    if lit > .01:
        out.append(f'<clipPath id="moonlit"><path d="{d}"/></clipPath><path d="{d}" fill="#f4f1e6"/>'
                   f'<g clip-path="url(#moonlit)" fill="#d9d3c2">'
                   f'<circle cx="{cx - R * .3:.1f}" cy="{cy - R * .25:.1f}" r="{R * .2:.1f}"/>'
                   f'<circle cx="{cx + R * .35:.1f}" cy="{cy + R * .2:.1f}" r="{R * .14:.1f}"/>'
                   f'<circle cx="{cx - R * .05:.1f}" cy="{cy + R * .45:.1f}" r="{R * .1:.1f}"/></g>')
    out.append('</g>')
    return "".join(out)


def sky_layer(st, W, H, rnd):
    """Weather and sky decoration drawn behind/in front of the island."""
    back, fore = [], []
    p = SEASONS[st["season"]]
    night = st["phase"] == "night"
    if night:
        for _ in range(60):
            x, y = rnd.uniform(0, W), rnd.uniform(0, H * .55)
            if rnd.random() < .22:   # a pixel star: a little plus
                c_ = rnd.choice(["#ffffff", "#ffe9a8", "#cfe3ff", "#ffd0dc"])
                back.append(f'<path d="M{x - 1:.0f} {y - 4:.0f}h2v3h3v2h-3v3h-2v-3h-3v-2h3z" fill="{c_}" class="tw" style="animation-delay:{-rnd.uniform(0, 3):.1f}s;animation-duration:{rnd.uniform(2, 5):.1f}s"/>')
            else:
                back.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{rnd.choice([1.5, 2, 2.5])}" height="{rnd.choice([1.5, 2, 2.5])}" fill="#fff" class="tw" style="animation-delay:{-rnd.uniform(0, 3):.1f}s;animation-duration:{rnd.uniform(2, 5):.1f}s"/>')
        back.append(moon(st["today"], W - 120, 78, 24))
        if "aurora" in st["rare"]:
            for k, c in enumerate(["#7ee0b5", "#9fd0ec", "#c9a6f0"]):
                back.append(f'<path d="M600 {70 + k * 18} C760 {20 + k * 20} 900 {120 + k * 10} 1200 {50 + k * 22}" stroke="{c}" stroke-width="{26 - k * 6}" fill="none" '
                            f'opacity=".35" class="aurora" style="animation-delay:{-k * 3}s" stroke-linecap="round"/>')
        if "shooting star" in st["rare"]:
            back.append(f'<path d="M520 30 L700 110" stroke="#fff" stroke-width="2" stroke-linecap="round" class="star"/>')
    elif st["weather"] in ("sunny", "clear"):
        sx = W - 120 if st["phase"] != "evening" else W - 160
        sy = 80 if st["phase"] == "day" else 130
        back.append(f'<circle cx="{sx}" cy="{sy}" r="72" fill="url(#halo)" class="glow"/><circle cx="{sx}" cy="{sy}" r="26" fill="#ffe3a0"/>')
    clouds = {"sunny": 1, "clear": 2, "cloudy": 5, "rain": 6}[st["weather"]]
    ccol = "#ffffff" if st["weather"] in ("sunny", "clear") else "#e6e8ef"
    if night:
        ccol = "#5a5c87"
    for k in range(clouds):
        cx, cy, sc = rnd.uniform(660, 1120), rnd.uniform(40, 220), rnd.uniform(.7, 1.2)
        back.append(f'<g class="drift" style="animation-delay:{-k * 6}s" opacity=".8"><ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{70 * sc:.0f}" ry="{20 * sc:.0f}" fill="{ccol}"/>'
                    f'<ellipse cx="{cx + 30 * sc:.0f}" cy="{cy - 14 * sc:.0f}" rx="{40 * sc:.0f}" ry="{20 * sc:.0f}" fill="{ccol}"/></g>')
    # precipitation
    if st["weather"] == "rain":
        kind = "snow" if st["season"] == "winter" else "rain"
    else:
        kind = p["fall"]
        if st["season"] == "winter" and st["weather"] in ("sunny", "clear"):
            kind = None
    if kind == "rain":
        for _ in range(70):
            x, y = rnd.uniform(0, W + 40), rnd.uniform(-60, H)
            fore.append(f'<path d="M{x:.0f} {y:.0f} l-5 18" stroke="#8fa6c8" stroke-width="1.4" opacity=".6" class="rain" style="animation-delay:{-rnd.uniform(0, .7):.2f}s"/>')
    elif kind:
        n = {"snow": 60, "petals": 26, "leaves": 22}[kind]
        for _ in range(n):
            x, y = rnd.uniform(0, W), rnd.uniform(-80, H * .5)
            dur = rnd.uniform(9, 16)
            dx, dy, r = rnd.uniform(20, 90), H + 100, rnd.choice([-1, 1]) * rnd.uniform(120, 420)
            if kind == "snow":
                body = f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.uniform(1.8, 3.4):.1f}" fill="#fff"/>'
            elif kind == "petals":
                body = f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="5.5" ry="3.2" fill="#f5a9bf"/>'
            else:
                body = f'<rect x="{x:.0f}" y="{y:.0f}" width="7" height="7" rx="1.5" fill="{rnd.choice(["#e7a85d", "#d9874b", "#f0c06a"])}"/>'
            fore.append(f'<g class="fall" style="--dx:{dx:.0f}px;--dy:{dy:.0f}px;--r:{r:.0f}deg;transform-origin:{x:.0f}px {y:.0f}px;'
                        f'animation-duration:{dur:.1f}s;animation-delay:{-rnd.uniform(0, dur):.1f}s">{body}</g>')
    if not night:
        for k, (bx, by) in enumerate([(700, 70), (730, 58), (1080, 110)]):
            back.append(f'<path d="M{bx} {by} q5 -5 10 0 q5 -5 10 0" stroke="#4a4560" stroke-width="1.8" fill="none" stroke-linecap="round" class="bird" style="animation-delay:{-k * 1.7:.1f}s"/>')
    return "".join(back), "".join(fore)


PIXEL = {  # 5x7 block letters
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    ",": ["..", "..", "..", "..", "..", "#.", "#."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    " ": ["..", "..", "..", "..", "..", "..", ".."],
}


def block_name(word, x0, y0, s, st, mode="oblique"):
    """The name built from cubes. oblique: letters stay horizontal (front faces square), depth goes up-right."""
    p = SEASONS[st["season"]]
    night = st["phase"] == "night"
    body = ("#efe6da", "#d6c9b8", "#bfae9b") if night else ("#4a4270", "#2b2540", "#3b3358")
    cells = []
    col = 0
    for ch in word:
        g = PIXEL[ch]
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == "#":
                    cells.append((col + c, 6 - r))
        col += len(g[0]) + 1
    occ = set(cells)
    d = s * .5  # depth offset (up-right)
    back, fronts = [], []
    # extrusions (top + right faces) first, front faces last: the front plane always covers the depth
    for (c, r) in sorted(cells, key=lambda t: (-t[0], t[1])):
        x, y = x0 + c * s, y0 - (r + 1) * s
        if (c, r + 1) not in occ:
            back.append(f'<path d="M{x:.1f} {y:.1f} l{d:.1f} {-d:.1f} h{s} l{-d:.1f} {d:.1f}Z" fill="{p["top"]}"/>')
        if (c + 1, r) not in occ:
            back.append(f'<path d="M{x + s:.1f} {y:.1f} l{d:.1f} {-d:.1f} v{s} l{-d:.1f} {d:.1f}Z" fill="{body[1]}"/>')
        fronts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}" fill="{body[0]}"/>'
                      f'<rect x="{x + .5:.1f}" y="{y + .5:.1f}" width="{s - 1}" height="{s - 1}" fill="none" stroke="{body[2]}" stroke-width="1" opacity=".5"/>')
    out = back + fronts
    # grass tufts / snow on some top faces
    rnd = random.Random(7)
    for (c, r) in cells:
        if (c, r + 1) not in occ and rnd.random() < .35:
            x, y = x0 + c * s + s * .4, y0 - (r + 1) * s - d * .4
            if st["season"] == "winter":
                continue
            out.append("".join(f'<path d="M{x + k:.1f} {y:.1f} q{k * .3:.1f} -4 {k * .7:.1f} -7" stroke="{shade(p["leaf"], .8)}" stroke-width="1.4" fill="none" stroke-linecap="round"/>' for k in (-2.5, 0, 2.5)))
    return "".join(out), col * s - s


def short_time(t):
    """'1,234 hrs 56 mins' -> '1,234 h'; '54 hrs 35 mins' -> '54h 35m'."""
    import re
    h = re.search(r"([\d,]+)\s*hr", t)
    m = re.search(r"(\d+)\s*min", t)
    if h and int(h.group(1).replace(",", "")) >= 100:
        return f"{h.group(1)} h"
    return " ".join(x for x in [f"{h.group(1)}h" if h else "", f"{m.group(1)}m" if m else ""] if x) or t


def chip(x, y, label, dark=False):
    t, w = text(label, x + 14, y + 25, 20, "#f3eee6" if dark else INK, kind="monoB")
    bg = "#ffffff" if not dark else "#2b2540"
    return f'<rect x="{x}" y="{y}" width="{w + 28:.0f}" height="36" rx="18" fill="{bg}" opacity="{.62 if not dark else .7}"/>{t}', w + 28


def coder(iso, X, Y, night):
    """A tiny figure on the island's edge: black hair, dark hoodie, laptop on the knees (clover on the lid)."""
    P = lambda x, y, z: iso.P(X + x, Y + y, z)  # noqa: E731
    d = .8 if night else 1
    out = []
    B = lambda c, *bx: out.append(ibox(P, *bx, *_C(c, d)))  # noqa: E731
    hood, jeans, skin, hair, shoe = "#3b3653", "#5d7fb0", "#f2d3b8", "#1f1b2b", "#f3eee6"
    B(jeans, .34, .66, 1, .32, .34, .12)             # thighs on the edge
    for lx in (.36, .53):
        B(jeans, lx, 1.0, .58, .11, .1, .5)          # shins over the side
        B(shoe, lx, 1.0, .5, .11, .14, .09)
    B(hood, .3, .4, 1, .4, .3, .5)                   # torso
    B(hood, .27, .38, 1.38, .46, .2, .14)            # hood bunched on the shoulders
    B(skin, .34, .44, 1.5, .32, .3, .3)              # head
    B(hair, .32, .42, 1.76, .36, .34, .1)
    B(hair, .32, .42, 1.56, .36, .08, .22)           # back of the hair
    # laptop: base on the knees, lid up facing him (we see the back of the lid)
    B("#c9cdd8", .32, .68, 1.12, .36, .26, .03)
    B("#aeb4c4", .32, .66, 1.15, .36, .03, .28)
    lx, ly = P(.5, .69, 1.29)
    out.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="1.3" fill="#5fb36f"/>')
    if night:
        gx, gy = P(.5, .6, 1.45)
        out.append(f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="3.5" fill="#bfe3ff" opacity=".45" class="glow"/>')
    # legs swing a little
    return f'<g><title>Bilim, coding on the edge of the island</title>{"".join(out)}</g>'


def sky_whale(st, ox, oy, v=5.2):
    """A slow voxel whale drifting behind the island, with a tiny meadow (and a tree) growing on its back."""
    night = st["phase"] == "night"
    p = SEASONS[st["season"]]
    d = .95 if night else 1
    P = lambda x, y, z: (ox + (x - y) * v, oy + (x + y) * v / 2 - z * v)  # noqa: E731
    body, back_, belly = "#7896cf", "#5f7dba", "#e8eef9"
    out, tail = [], []
    B = lambda c, *bx: out.append(ibox(P, *bx, *_C(c, d)))  # noqa: E731
    face_y = lambda y, x0, z0, x1, z1: poly([P(x0, y, z0), P(x1, y, z0), P(x1, y, z1), P(x0, y, z1)])  # noqa: E731
    sx, sy = P(5, 4, 8)
    for k in range(3):
        out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{v * .9:.1f}" fill="{"#dfe9f7" if not night else "#9fb4dc"}" class="spout" style="animation-delay:{k * .5:.1f}s"/>')
    B(body, 0, 1, .6, 2.2, 6, 5.6)                   # rounded snout
    B(body, 2, 0, 0, 8, 8, 7)                        # head
    B(back_, 3, 1, 7, 6.4, 6, .5)
    B(body, 10, .5, .5, 10, 7, 6)
    B(body, 20, 1.8, 1.4, 6, 4.4, 4.4)
    ax, ay = P(26, 4, 3.6)
    tail.append(ibox(P, 26, 2.8, 2.4, 4, 2.4, 2.2, *_C(body, d)))
    tail.append(ibox(P, 29, -2.2, 3.1, 2.6, 12.4, .7, *_C(back_, d)))
    out.append(f'<g class="fluke" style="transform-origin:{ax:.1f}px {ay:.1f}px">{"".join(tail)}</g>')
    bc = shade(belly, d)
    out.append(f'<path d="{face_y(7.01, 0, .6, 2.2, 2.2)}" fill="{bc}"/><path d="{face_y(8.01, 2, 0, 10, 2.4)}" fill="{bc}"/>'
               f'<path d="{face_y(7.51, 10, .5, 20, 2.2)}" fill="{bc}"/><path d="{face_y(6.21, 20, 1.4, 26, 2.4)}" fill="{bc}"/>')
    out.append(f'<path d="{face_y(8.02, 2.6, 4.2, 3.8, 5.3)}" fill="{INK}"/>')
    mx0, my0 = P(2, 8.02, 2.6); mx1, my1 = P(8, 8.02, 2.5)
    out.append(f'<path d="M{mx0:.1f} {my0:.1f} Q{(mx0 + mx1) / 2:.1f} {(my0 + my1) / 2 + 3:.1f} {mx1:.1f} {my1:.1f}" stroke="{shade(body, .55)}" stroke-width="1.4" fill="none"/>')
    fx, fy = P(9, 8, 1.6)
    out.append(f'<g class="fin" style="transform-origin:{fx:.1f}px {fy:.1f}px">{ibox(P, 8, 8, 1.2, 4, 3.4, .6, *_C(back_, d))}</g>')
    grass = mix(p["top"], "#9fd38a", .6) if st["season"] == "autumn" else p["top"]
    B(grass, 9, 1.5, 6.5, 10, 5, .7)
    B(shade(p["side"][1], 1.05), 15, 3, 7.2, 1, 1, 2.2)
    B(p["crown"] if st["season"] != "winter" else "#f4f7fd", 14, 2, 9.4, 3, 3, 2.4)
    for cx, cy in [(11, 3), (12.5, 5), (17.5, 4.5)]:
        px_, py_ = P(cx, cy, 7.2)
        out.append(f'<circle cx="{px_ - 2:.1f}" cy="{py_:.1f}" r="1.8" fill="{p["leaf"]}"/><circle cx="{px_ + 2:.1f}" cy="{py_:.1f}" r="1.8" fill="{p["leaf"]}"/>'
                   f'<circle cx="{px_:.1f}" cy="{py_ - 2:.1f}" r="1.8" fill="{p["leaf"]}"/>')
    if st.get("outing") == "whale":   # sunday: keko and piki ride along
        q = .33
        PD = lambda x, y, z: P(9.4 + x * q, 1.5 + y * q, 7.2 + z * q)  # noqa: E731
        PK = lambda x, y, z: P(17.3 + x * q, 3.2 + y * q, 7.2 + z * q)  # noqa: E731
        out.append(dog(PD, v * q, "waiting", night, hat=st.get("hats")))
        out.append(cat(PK, v * q, "waiting", night, hat=st.get("hats")))
    dx_, dy_ = P(19, 6.5, 6.5)
    out.append(f'<circle cx="{dx_:.1f}" cy="{dy_:.1f}" r="1.6" fill="{p["water"]}" class="drip"/>')
    if night:
        for x, z in [(4, 1.2), (8, .9), (12.5, 1.4), (16, 1.1), (21, 2.2)]:
            gx, gy = P(x, 7.6 if x < 19 else 6.2, z + 1.4)
            out.append(f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="6" fill="url(#halo)" class="glow" style="animation-delay:{x * .3:.1f}s"/>'
                       f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="1.6" fill="#bff3ff"/>')
    return f'<g class="whale"><title>a sky whale passing by</title>{"".join(out)}</g>'


# ---------------------------------------------------------------- header
def fireworks(rnd):
    """New year's eve: bursts over the sky, each one a ring of sparks that blooms and fades."""
    out = []
    cols = ["#ffd98a", "#f28b82", "#9fd0ec", "#a8e0a0", "#f5a9bf", "#c9a7f0"]
    for k, (x, y) in enumerate([(520, 70), (700, 46), (1080, 60), (610, 140), (1140, 150), (450, 120)]):
        c = cols[k % len(cols)]
        rays = []
        for a in range(14):
            ang = a / 14 * 2 * math.pi
            r0, r1 = 6, 30 + rnd.uniform(-4, 6)
            rays.append(f'<path d="M{x + r0 * math.cos(ang):.1f} {y + r0 * math.sin(ang):.1f} L{x + r1 * math.cos(ang):.1f} {y + r1 * math.sin(ang):.1f}" '
                        f'stroke="{c}" stroke-width="2.2" stroke-linecap="round"/>')
            rays.append(f'<circle cx="{x + (r1 + 5) * math.cos(ang):.1f}" cy="{y + (r1 + 5) * math.sin(ang):.1f}" r="1.6" fill="{c}"/>')
        out.append(f'<g class="burst" style="transform-origin:{x}px {y}px;animation-delay:{k * .55:.2f}s">{"".join(rays)}</g>')
    return "".join(out)


def header(st):
    W, H = 1200, 420
    rnd = random.Random(st["today"].toordinal())
    back, fore = sky_layer(st, W, H, rnd)
    world, lights, _ = build_island(st)
    night = st["phase"] == "night"
    b = [back, sky_whale(st, 548, 300, 4.6), world]
    if night:
        b.append(f'<rect width="{W}" height="{H}" fill="#141a33" opacity=".42"/>')
    elif st["phase"] == "evening":
        b.append(f'<rect width="{W}" height="{H}" fill="#f2a072" opacity=".12"/>')
    b.append(lights)
    if st.get("fireworks"):
        b.append(fireworks(rnd))
    b.append(f'<mask id="bottomfade"><linearGradient id="bf" x1="0" y1="0" x2="0" y2="1"><stop offset=".78" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
             f'<rect width="{W}" height="{H}" fill="url(#bf)"/></mask><g mask="url(#bottomfade)">{fore}</g>')
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    nm, _ = block_name("BILIM", 66, 156, 16, st)
    b.append(nm)
    t, _ = text("fullstack developer", 70, 198, 24, ink, kind="mono"); b.append(t)
    t, _ = text("builds small worlds, one block at a time", 70, 236, 20, sub, kind="mono"); b.append(t)
    weather_word = {"sunny": "sunny", "clear": "clear", "cloudy": "cloudy", "rain": "snowing" if st["season"] == "winter" else "raining"}[st["weather"]]
    rows = [f"{weather_word} · {st['weekly']} commits this week"]
    if st["repo"]:
        rows.append(f"now building: {st['repo']}")

    md = (st["today"].month, st["today"].day)
    if st["today"].month == 12 and md < (12, 31):
        rows.append(f"{st['ny_days']} day{'s' if st['ny_days'] != 1 else ''} to new year")
    elif md == (12, 31):
        rows.append("new year's eve")
    elif st["holiday"]:
        rows.append({"new year": "happy new year", "nooruz": "nooruz mairamy", "halloween": "spooky week"}[st["holiday"]])
    y = 270
    for r in rows:
        c, _ = chip(58, y, r, dark=night)
        b.append(c)
        y += 44
    label = f"Bilim — fullstack developer. Island level {st['level']}, {weather_word}."
    return svg(W, H, "".join(b), label, sky_colors(st))


# ---------------------------------------------------------------- cards
THEMES = {  # each card gets its own colour, day / night
    "dusk":   (("#e6e2f6", "#cbc3ec"), ("#262650", "#3b3872")),
    "teal":   (("#dcf2ee", "#b4dfd6"), ("#14313a", "#1d4a52")),
    "forest": (("#e4f2da", "#c2e2b2"), ("#17291f", "#234030")),
    "ocean":  (("#dceaf8", "#b6d3ef"), ("#13223d", "#1b3560")),
    "sunset": (("#fde9d6", "#f5c6b6"), ("#2c1d3b", "#4a2a4e")),
    "wine":   (("#f5e2e6", "#e2bcc7"), ("#2c1823", "#482238")),
    "sage":   (("#e7f0de", "#cde1c1"), ("#1b2928", "#253a39")),
    "wood":   (("#f1e5d4", "#dfcab0"), ("#28212c", "#3a2d38")),
}


def card_sky(st, theme=None):
    if theme in THEMES:
        return THEMES[theme][1] if st["phase"] == "night" else THEMES[theme][0]
    return SKY[st["phase"]] if st["phase"] in ("night",) else DAY_SKY[st["season"]]


def stats_card(st):
    W, H = 600, 340
    s = st["stats"]
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    p = SEASONS[st["season"]]
    b = []
    t, _ = text("in blocks", 30, 56, 34, ink, kind="title"); b.append(t)
    t, _ = text(f"rank {s['level']}", 570, 52, 22, ink, "end", "monoB"); b.append(t)
    data = [(s["commits"], "commits"), (s["prs"], "PRs"), (s["issues"], "issues"), (s["stars"], "stars")]
    cols = [p["top"], "#b9a6e0", "#8fb8de", p["leaf"]]
    for i, (n, k) in enumerate(data):
        h = max(1, round(math.log2(n + 1) * .55))
        iso = Iso(84 + i * 140, 190, 18)
        for z in range(h):
            topc = z == h - 1
            for x in (0, 1):
                if topc:
                    iso.add(x, 0, z, cols[i])
                else:
                    iso.add(x, 0, z, *STONE)
        b.append(f'<g class="rise" style="animation-delay:{i * .15}s">{iso.render()}</g>')
        v = f"{n / 1000:.1f}K".replace(".0K", "K") if n >= 1000 else str(n)
        t, _ = text(v, 84 + i * 140 + 9, 256, 26, ink, "middle", "monoB"); b.append(t)
        t, _ = text(k, 84 + i * 140 + 9, 282, 20, sub, "middle", "mono"); b.append(t)
    nxt = st["next"]
    k = lambda n: f"{n / 1000:g}K" if n >= 1000 else str(n)
    line = f"level {st['level']} · next: {nxt[1]} @ {k(nxt[0])}" if nxt else f"level {st['level']} · all unlocked"
    t, _ = text(line, 300, 326, 20, sub, "middle", kind="mono"); b.append(t)
    return svg(W, H, "".join(b), "GitHub stats", card_sky(st, "dusk"))


def districts_card(st):
    W, H = 600, 340
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    p = SEASONS[st["season"]]
    b = []
    t, _ = text("districts", 30, 56, 34, ink, kind="title"); b.append(t)
    t, _ = text(short_time(st["total"]), 570, 52, 22, ink, "end", "monoB"); b.append(t)
    sub_line = f"languages, {st['wrange']}"
    t, _ = text(sub_line, 30, 86, 20, sub, kind="mono"); b.append(t)
    icons = []
    # forest / lake / cliffs / meadow icons
    for i in range(4):
        iso = Iso(52, 120 + i * 54, 12)
        if i == 0:
            iso.add(0, 0, 0, shade(p["side"][1], 1.05)); iso.add(0, 0, 1, p["crown"])
        elif i == 1:
            iso.add(0, 0, 0, p["water"])
        elif i == 2:
            iso.add(0, 0, 0, "#c9c3cf"); iso.add(0, 0, 1, "#c9c3cf")
        else:
            iso.add(0, 0, 0, p["top"])
        icons.append(iso.render())
    names = ["forest", "lake", "cliffs", "meadow"]
    order_icon = {0: 0, 1: 1, 2: 2, 3: 3}
    for i, (name, pct, hrs) in enumerate(st["langs"][:4]):
        y = 140 + i * 54
        b.append(icons[order_icon[i]])
        t, _ = text(f"{name}", 92, y, 22, ink, kind="monoB"); b.append(t)
        t, nw = text(names[i], 92 + 230, y, 20, sub, kind="mono"); b.append(t)
        t, _ = text(f"{pct:.0f}% · {hrs:.0f}h", 570, y, 20, ink, "end", "monoB"); b.append(t)
    return svg(W, H, "".join(b), "Languages as island districts", card_sky(st))


def garden_footer(st):
    """Full-width strip of meadow: one tuft per day since the luck started. One day in ten grows four leaves.
    Today has a flag; the days ahead are still sprouts (the next four-leaf is only hinted at)."""
    W, H = 1200, 220
    p = SEASONS[st["season"]]
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    L = st.get("luck") or {}
    days = L.get("days") or []
    today = L.get("today", st["today"].isoformat())
    b = []
    n = len(days) or 30
    k = min(32.0, 540 / n)
    ox, oy = 1160 - n * k, 112
    D, E = 2.2, .6
    P = lambda x, y, z: (ox + x * k - y * .35 * k, oy + y * .55 * k - z * .95 * k)  # noqa: E731
    d = .75 if night else 1
    snow = st["season"] == "winter"
    grass = (mix(p["top"], "#9fd38a", .6) if st["season"] == "autumn" else p["top"]) if not snow else "#f4f7fd"
    strip = []
    # the strip: earth front, grass top with a slight checker so every day is a tile
    front_c, side_c = ("#b9c6e2", "#9fb0d4") if snow else (p["side"][0], p["side"][1])
    strip.append(f'<path d="{poly([P(0, D, 0), P(n, D, 0), P(n, D, -E), P(0, D, -E)])}" fill="{shade(front_c, d)}"/>')
    strip.append(f'<path d="{poly([P(n, 0, 0), P(n, D, 0), P(n, D, -E), P(n, 0, -E)])}" fill="{shade(side_c, d)}"/>')
    for i, (ds, luck) in enumerate(days):
        future = ds > today
        c = (shade("#f7f9ff" if i % 2 else "#e6ecf8", d * (.94 if future else 1)) if snow
             else shade(grass, d * (1 if i % 2 else .95) * (.9 if future else 1)))
        strip.append(f'<path d="{poly([P(i, 0, 0), P(i + 1, 0, 0), P(i + 1, D, 0), P(i, D, 0)])}" fill="{c}"/>')
    # rainbow behind the strip on a lucky day
    lucky_today = st["lucky"]
    if lucky_today:
        ti = next((i for i, (ds, _) in enumerate(days) if ds == today), 0)
        rx, ry = P(ti + .5, D / 2, 0)
        arcs = "".join(f'<path d="M{rx - 70 - j * 7:.1f} {ry:.1f} A{70 + j * 7} {56 + j * 6} 0 0 1 {rx + 70 + j * 7:.1f} {ry:.1f}" stroke="{col}" stroke-width="6" fill="none" opacity=".45"/>'
                       for j, col in enumerate(["#b9a6f0", "#8fc3f0", "#9fd38a", "#ffe08a", "#f7b27a", "#f08f8f"]))
        b.append(arcs)
    tufts = []
    for i, (ds, luck) in enumerate(days):
        future, is_today = ds > today, ds == today
        x, y = i + .5, D / 2
        cx, cy = P(x, y, 0)
        delay = f'style="animation-delay:{-i * .25:.2f}s"'
        if future:
            tufts.append(f'<path d="M{cx:.1f} {cy:.1f} v-6 M{cx:.1f} {cy - 4:.1f} q-4 -2 -5 -5 M{cx:.1f} {cy - 5:.1f} q4 -2 5 -5" stroke="{shade(p["leaf"], d * .9)}" stroke-width="1.5" fill="none" stroke-linecap="round"/>')
            continue
        if is_today:
            fx, fy = P(x + .25, .4, 0)
            tufts.append(f'<path d="M{fx:.1f} {fy:.1f} v-34" stroke="{ink}" stroke-width="2"/><path d="M{fx:.1f} {fy - 34:.1f} l16 5 l-16 5z" fill="#ffd884" stroke="{INK}" stroke-width="1.2"/>')
        if snow and not luck:
            tufts.append(f'<ellipse cx="{cx:.1f}" cy="{cy - 2:.1f}" rx="6" ry="3" fill="#ffffff"/>')
            continue
        if luck:
            tufts.append(f'<circle cx="{cx:.1f}" cy="{cy - 16:.1f}" r="22" fill="url(#halo)" class="glow" {delay}/>')
            tufts.append(f'<g class="sway2" {delay}>{standing_clover(cx, cy, 6.2 * k / 22, shade("#5fbf6a", d), 4, 22 * k / 22)}</g>')
            tufts.append(sparkle(cx + 10, cy - 30, 3.5, -i * .3))
        else:
            tufts.append(f'<g class="sway2" {delay}>{standing_clover(cx, cy, 4.2 * k / 22, shade(p["leaf"], d), 3, (12 + (i * 7) % 6) * k / 22)}</g>')
    # a bee drifting over the meadow (a firefly at night)
    bx0, by0 = P(2, 1, 3.2)
    bx1, _ = P(n - 2, 1, 3.2)
    path = f"M{bx0:.1f} {by0:.1f} C{bx0 + 120:.1f} {by0 - 40:.1f} {bx1 - 160:.1f} {by0 + 30:.1f} {bx1:.1f} {by0 - 10:.1f} C{bx1 - 120:.1f} {by0 - 50:.1f} {bx0 + 160:.1f} {by0 + 20:.1f} {bx0:.1f} {by0:.1f}"
    bee = ('<circle r="7" fill="url(#halo)"/><circle r="2.2" fill="#f7f3a0"/>' if night else
           '<g class="flap"><ellipse cx="-2" cy="-5" rx="4" ry="3" fill="#ffffff" opacity=".85"/><ellipse cx="3" cy="-5" rx="4" ry="3" fill="#ffffff" opacity=".85"/></g>'
           '<ellipse rx="5" ry="3.6" fill="#ffd25a"/><path d="M-1 -3.4 v6.8 M2 -3.2 v6.4" stroke="#2b2540" stroke-width="1.4"/>')
    tufts.append(f'<g>{bee}<animateMotion dur="14s" repeatCount="indefinite" path="{path}"/></g>')
    if st.get("outing") == "meadow":   # wednesday: piki chases the bee, a little behind it
        cv = 2.3
        PC0 = lambda x, y, z: ((x - y) * cv - 2 * cv, (x + y) * cv / 2 - z * cv + 18)  # noqa: E731
        kitty = cat(PC0, cv, "happy", night, hat=st.get("hats"))
        tufts.append(f'<g>{kitty}<animateMotion dur="14s" begin="-1.6s" repeatCount="indefinite" path="{path}"/></g>')
    # a ladybug on today's tile
    b.append(f'<g class="bob">{"".join(strip)}{"".join(tufts)}</g>')
    if snow:   # snowfall over the whole strip
        rf = random.Random(st["today"].toordinal())
        b.append("".join(f'<circle cx="{rf.uniform(560, 1190):.0f}" cy="{rf.uniform(-10, 40):.0f}" r="{rf.uniform(1.2, 2.6):.1f}" fill="#ffffff" opacity=".9" '
                         f'class="snowfl" style="animation-duration:{rf.uniform(6, 11):.1f}s;animation-delay:{-rf.uniform(0, 10):.1f}s"/>' for _ in range(34)))
    # date ticks
    for i, (ds, _) in enumerate(days):
        ti_ = next((j for j, (dd, _) in enumerate(days) if dd == today), -9)
        if ds == today or (i % 7 == 0 and abs(i - ti_) > 2):
            tx, ty = P(i + .5, D, -E)
            lab = "today" if ds == today else dt.date.fromisoformat(ds).strftime("%b %-d").lower()
            t, _ = text(lab, tx, ty + 24, 14, ink if ds == today else sub, "middle", "monoB" if ds == today else "mono"); b.append(t)

    found, searched, nxt = st["found"], L.get("searched", 1), L.get("next_in", 0)
    if lucky_today:
        head = "four leaves today!"
    elif st["season"] == "winter":
        head = "the meadow sleeps under snow"
    else:
        head = "three leaves today"
    t, _ = text(head, 40, 72, 24, ink, kind="monoB" if lucky_today else "mono"); b.append(t)
    t, _ = text(f"{found} found in {searched} day{'s' if searched != 1 else ''} · one day in ten", 40, 106, 19, sub, kind="mono"); b.append(t)
    hint = "the wind says: tomorrow" if nxt == 1 else (f"the wind says: in {nxt} days" if nxt <= 4 else "the wind says nothing yet")
    t, _ = text(hint, 40, 138, 19, sub, kind="mono"); b.append(t)
    # the garden of found four-leaves, as a little row of pots
    gx = 40
    for g in range(min(found, 12)):
        px_, py_ = gx + 6 + g * 34, 190
        b.append(f'<path d="M{px_ - 11} {py_ - 14} h22 l-3 16 h-16z" fill="#c9805a"/><rect x="{px_ - 12}" y="{py_ - 18}" width="24" height="5" rx="1" fill="#b46e4b"/>')
        b.append(f'<g class="sway2" style="animation-delay:{-g * .4:.1f}s">{standing_clover(px_, py_ - 17, 4.6, p["leaf"], 4, 14)}</g>')
    if found > 12:
        t, _ = text(f"+{found - 12}", gx + 12 * 30 + 6, 182, 16, sub, kind="mono"); b.append(t)
    if not found:
        t, _ = text("(the garden is empty for now)", 40, 182, 16, sub, kind="mono"); b.append(t)
    return svg(W, H, "".join(b), "Clover meadow — daily luck", card_sky(st, "sage"))

def divider():
    W, H = 1200, 36
    iso = Iso(600, 6, 9)
    iso.add(0, 0, 0, "#a9d8a0")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
            f'<path d="M150 18 H560 M640 18 H1050" stroke="#6b6680" stroke-width="1.4" stroke-dasharray="2 8" stroke-linecap="round"/>{iso.render()}</svg>')


# ---------------------------------------------------------------- link buttons (one svg per link, so each can be a link)
ICONS = {
    # generic glyphs, not brand logos: paper plane, briefcase, camera
    "telegram": '<path d="M2 11 L20 3 L15 20 L10 14 Z" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/><path d="M10 14 L20 3" stroke="{c}" stroke-width="2"/>',
    "linkedin": '<rect x="2" y="7" width="18" height="12" rx="2" fill="none" stroke="{c}" stroke-width="2"/><path d="M8 7 V4 H14 V7 M2 12 H20" fill="none" stroke="{c}" stroke-width="2"/>',
    "instagram": '<rect x="2" y="3" width="18" height="17" rx="5" fill="none" stroke="{c}" stroke-width="2"/><circle cx="11" cy="11.5" r="4" fill="none" stroke="{c}" stroke-width="2"/><circle cx="16" cy="7" r="1.3" fill="{c}"/>',
}


def link_button(kind, handle, st):
    """A raised block with the handle on its face; depth goes up-right like the block name."""
    p = SEASONS[st["season"]]
    _, tw = text(handle, 0, 0, 20, "#000", kind="monoB")
    H, d = 72, 10
    w = round(52 + tw + 20)
    W = w + d + 10
    x, y, h = 4, d + 4, H - d - 10
    face, side, edge = "#f6efe6", "#4a4270", "#2b2540"
    out = [f'<path d="M{x} {y} l{d} {-d} h{w} l{-d} {d}Z" fill="{p["top"]}"/>',
           f'<path d="M{x + w} {y} l{d} {-d} v{h} l{-d} {d}Z" fill="{side}"/>',
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{face}" stroke="{edge}" stroke-width="2"/>']
    out.append(f'<g transform="translate({x + 16} {y + h / 2 - 11})">{ICONS[kind].format(c=edge)}</g>')
    t, tw = text(handle, x + 52, y + h / 2 + 7, 20, edge, kind="monoB")
    out.append(t)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{kind}: {handle}">'
            f'<title>{kind}: {handle}</title>{"".join(out)}</svg>')


def time_card(st):
    """All-time coding total (public WakaTime badge) as a big number built from blocks."""
    import re
    W, H = 600, 340
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    p = SEASONS[st["season"]]
    m = re.search(r"([\d,]+)\s*hr", st.get("all_time", "") or "")
    hours = m.group(1) if m else "0"
    b = []
    t, _ = text("at the keyboard", 30, 56, 34, ink, kind="title"); b.append(t)
    t, _ = text("all time, by WakaTime", 30, 86, 20, sub, kind="mono"); b.append(t)
    word = hours + " H"
    cols = sum(len(PIXEL[c][0]) + 1 for c in word) - 1
    s_ = min(12, int(520 / cols))
    num, nw = block_name(word, (W - cols * s_) / 2, 230, s_, st)
    b.append(num)
    h_int = int(hours.replace(",", "") or 0)
    days = h_int / 24
    t, _ = text(f"≈ {days:.0f} days of pure coding", W / 2, 300, 20, sub, "middle", "mono"); b.append(t)
    return svg(W, H, "".join(b), f"{hours} hours of coding, all time", card_sky(st, "teal"))


# ---------------------------------------------------------------- rhythm: when the commits happen (replaces the WakaTime languages card)
def rhythm_card(st):
    """24 iso columns, one per hour of the day (Bishkek time), height = commits in that hour.
    The strip behind the columns is the sky at that hour; the island's own day/night colours."""
    W, H = 600, 340
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    p = SEASONS[st["season"]]
    hours = st.get("hours") or [0] * 24
    top = max(hours) or 1
    peak = max(range(24), key=lambda h: hours[h]) if any(hours) else None
    nightly = sum(hours[h] for h in list(range(22, 24)) + list(range(0, 6)))
    morning = sum(hours[h] for h in range(6, 11))
    total = sum(hours)
    if not total:
        title = "rhythm"
    elif nightly / total >= .3:
        title = "night owl"
    elif morning / total >= .3:
        title = "early bird"
    else:
        title = "daytime coder"
    b = []
    t, _ = text(title, 30, 56, 34, ink, kind="title"); b.append(t)
    t, _ = text("when the commits happen" + (f" · peak {peak:02d}:00" if peak is not None else ""), 30, 86, 20, sub, kind="mono"); b.append(t)
    # sky strip: night -> dawn -> day -> dusk -> night
    stops = [(0, "#1d2242"), (5, "#2c2f5c"), (7, "#f2b38f"), (10, "#cfe3ee"), (16, "#d9e9f0"), (19, "#f2a072"), (21, "#4a3f78"), (24, "#1d2242")]
    grad = "".join(f'<stop offset="{h / 24:.3f}" stop-color="{c}"/>' for h, c in stops)
    x0, x1, base = 36, 564, 250
    b.append(f'<linearGradient id="daysky" x1="0" x2="1">{grad}</linearGradient>'
             f'<rect x="{x0}" y="{base + 2}" width="{x1 - x0}" height="12" rx="6" fill="url(#daysky)"/>')
    # columns
    step = (x1 - x0) / 24
    iso = Iso(0, 0, step * .42)
    cols = []
    for h in range(24):
        n = hours[h]
        hgt = 0 if not n else max(1, round(n / top * 7))
        cx = x0 + step * (h + .5)
        sub_iso = Iso(cx, base - step * .21, step * .42)
        is_night = h >= 22 or h < 6
        colr = "#8f86c9" if is_night else p["top"]
        for z in range(hgt):
            c = colr if z == hgt - 1 else STONE[0]
            if z == hgt - 1:
                sub_iso.add(0, 0, z, c)
            else:
                sub_iso.add(0, 0, z, *STONE)
        cols.append(f'<g class="rise" style="animation-delay:{h * .03:.2f}s">{sub_iso.render()}</g>')
    b.append("".join(cols))
    # moon / sun markers and hour ticks
    for h, lab in [(0, "00"), (6, "06"), (12, "12"), (18, "18"), (23, "23")]:
        t, _ = text(lab, x0 + step * (h + .5), base + 38, 20, sub, "middle", "mono"); b.append(t)
    if peak is not None:  # soft glow behind the busiest hour
        px = x0 + step * (peak + .5)
        b.insert(3, f'<circle cx="{px:.0f}" cy="{base - 50}" r="46" fill="url(#halo)" class="glow"/>')
    streak, best = st.get("streak", 0), st.get("best_streak", 0)
    t, _ = text(f"streak {streak} days  ·  best {best}", 30, 324, 20, ink, kind="monoB"); b.append(t)
    return svg(W, H, "".join(b), f"{title}: commit hours", card_sky(st))


# ---------------------------------------------------------------- archipelago: every public repo is its own little floating island
LANG_COLORS = {"TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Python": "#3572A5", "Vue": "#41b883", "HTML": "#e34c26",
               "CSS": "#663399", "SCSS": "#c6538c", "C++": "#f34b7d", "Go": "#00ADD8", "Rust": "#dea584", None: "#9aa0a6"}


def archipelago_card(st):
    """Full-width card: the latest public repos as floating islands in a row."""
    W, H = 1200, 340
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    p = SEASONS[st["season"]]
    repos = (st.get("repos") or [])[:4]
    b = []
    t, _ = text("archipelago", 40, 58, 34, ink, kind="title"); b.append(t)
    t, _ = text("one island per repo · roof = language · size = commits", 40, 90, 20, sub, kind="mono"); b.append(t)
    if not repos:
        return svg(W, H, "".join(b), "archipelago", card_sky(st))
    top_c = max(r["commits"] for r in repos) or 1
    n_r = len(repos)
    for i, r in enumerate(repos):
        cx = W * (i + .5) / n_r
        n = 2 if r["commits"] < top_c * .3 else (3 if r["commits"] < top_c * .7 else 4)
        s_ = 16
        iso = Iso(cx, 172 + (4 - n) * s_ * .5, s_)
        off = -(n - 1) / 2
        for x in range(n):
            for y in range(n):
                iso.add(x, y, 0, p["top2"] if (x + y + i) % 5 == 0 else p["top"], p["side"][0], p["side"][1])
        for z, k in [(-1, 0), (-2, 1)]:
            for x in range(k, n - k):
                for y in range(k, n - k):
                    iso.add(x, y, z, shade(p["side"][0], .92 - .08 * -z), shade(p["side"][0], .8), shade(p["side"][1], .75))
        lc = LANG_COLORS.get(r.get("lang"), LANG_COLORS[None])
        floors = 1 + min(2, int(math.log10(max(r.get("size", 1), 10))) - 1)
        hx = hy = 0 if n < 3 else 1
        for z in range(1, floors + 1):
            iso.add(hx, hy, z, "#f3ece4", "#ddd1c4", "#c5b6a6")
            iso.put((hx, hy, z), f'<path d="{iso.face(hx, hy, z, "px", .3, .25, .7, .7)}" fill="{"#ffd98a" if night else "#5a6078"}"/>')
        iso.add(hx, hy, floors + 1, lc)
        if r.get("stars"):
            fx, fy = iso.P(n - .5, n - .5, 1)
            iso.put((n - 1, n - 1, 0), f'<path d="M{fx:.1f} {fy:.1f} v-30" stroke="{INK}" stroke-width="2.2"/>'
                                      f'<path d="M{fx:.1f} {fy - 30:.1f} l18 6 l-18 6z" fill="#ffd884" stroke="{INK}" stroke-width="1.4"/>')
        b.append(f'<g class="{"bob" if i % 2 == 0 else "bob2"}">{iso.render()}</g>')
        name = r["name"] if len(r["name"]) <= 18 else r["name"][:17] + "…"
        t, _ = text(name, cx, 282, 22, ink, "middle", "monoB"); b.append(t)
        meta = f"{(r.get('lang') or '-').lower()} · {r['commits']}" + (f" ·  {r['stars']}" if r.get("stars") else "")
        t, mw = text(meta, cx + 9, 314, 20, sub, "middle", "mono"); b.append(t)
        if r.get("stars"):
            cw = mw / len(meta); i0 = meta.rindex("  ") + .5
            sx, sy = cx + 9 - mw / 2 + cw * (i0 + .5), 307
            pts = " ".join(f"{sx + (6.5 if k % 2 == 0 else 2.8) * math.sin(k * math.pi / 5):.1f},{sy - (6.5 if k % 2 == 0 else 2.8) * math.cos(k * math.pi / 5):.1f}" for k in range(10))
            b.append(f'<polygon points="{pts}" fill="#e8b04a"/>')
        b.append(f'<circle cx="{cx - mw / 2 - 3:.0f}" cy="{307}" r="6" fill="{lc}"/>')
    return svg(W, H, "".join(b), "archipelago of repositories", card_sky(st))


GREENS = ["#d5ecbf", "#a9d891", "#78c06c", "#46a05a"]


def terrain_card(st):
    """Full-width card: the last year of contributions as a strip of land.
    Each day is a column (height = contributions), empty days are water, the best day grows a lucky clover."""
    W, H = 1200, 390
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    cal = st.get("calendar") or {}
    days = cal.get("days") or []
    b = []
    t, _ = text("a year of land", 40, 58, 34, ink, kind="title"); b.append(t)
    t, _ = text("a block per day · empty days are water", 40, 90, 20, sub, kind="mono"); b.append(t)
    if not days:
        return svg(W, H, "".join(b), "a year of contributions", card_sky(st))

    from datetime import date as _d
    first = _d.fromisoformat(days[0][0])
    off = (first.weekday() + 1) % 7            # GitHub weeks start on Sunday
    cells = {}
    for i, (ds, c) in enumerate(days):
        k = i + off
        cells[(k // 7, k % 7)] = (ds, c)
    weeks = max(x for x, _ in cells) + 1
    top_c = max(c for _, c in days) or 1
    best = max(days, key=lambda d: d[1])[0]

    vx, vy, hz, uy = -11.5, 8.2, 15, 1.7
    ux = (W - 90 - 7 * -vx) / weeks
    ox = 45 + 7 * -vx
    oy = 168

    def P(x, y, z):
        return ox + x * ux + y * vx, oy + x * uy + y * vy - z * hz

    def lvl(c):
        return 0 if c == 0 else 1 + min(3, int(4 * c / (top_c + 1)))

    heights = [0.28, 1.0, 1.7, 2.6, 3.7]
    snow = st["season"] == "winter"
    dim = .62 if night else 1
    water = shade("#7cc3ea", .55 if night else 1)
    out, deco = [], []
    for x in range(weeks):
        for y in range(7):
            cells.setdefault((x, y), ("", 0))
    rock, rock2 = shade("#a98068", dim * .9), shade("#a98068", dim * .72)
    out.append(f'<path d="{poly([P(0, 7, 0), P(weeks, 7, 0), P(weeks, 7, -.9), P(0, 7, -.9)])}" fill="{rock}"/>')
    out.append(f'<path d="{poly([P(weeks, 0, 0), P(weeks, 7, 0), P(weeks, 7, -.9), P(weeks, 0, -.9)])}" fill="{rock2}"/>')
    for (x, y) in sorted(cells, key=lambda c: (c[0] + c[1], c[0])):
        ds, c = cells[(x, y)]
        L = lvl(c)
        z = heights[L]
        top = water if L == 0 else shade(("#f4f7fd" if snow and L >= 3 else GREENS[L - 1]), dim)
        side = shade(top, .84) if L == 0 else shade("#c99c78", dim * (1 - .03 * L))
        right = shade(side, .82)
        out.append(f'<path d="{poly([P(x, y + 1, 0), P(x + 1, y + 1, 0), P(x + 1, y + 1, z), P(x, y + 1, z)])}" fill="{side}"/>')
        out.append(f'<path d="{poly([P(x + 1, y, 0), P(x + 1, y + 1, 0), P(x + 1, y + 1, z), P(x + 1, y, z)])}" fill="{right}"/>')
        if L:   # grass lip on the sides
            g = shade(GREENS[L - 1] if not (snow and L >= 3) else "#f4f7fd", dim * .9)
            lip = max(z - .35, 0)
            out.append(f'<path d="{poly([P(x, y + 1, lip), P(x + 1, y + 1, lip), P(x + 1, y + 1, z), P(x, y + 1, z)])}" fill="{g}"/>')
            out.append(f'<path d="{poly([P(x + 1, y, lip), P(x + 1, y + 1, lip), P(x + 1, y + 1, z), P(x + 1, y, z)])}" fill="{shade(g, .85)}"/>')
        out.append(f'<path d="{poly([P(x, y, z), P(x + 1, y, z), P(x + 1, y + 1, z), P(x, y + 1, z)])}" fill="{top}"/>')
        cx, cy = P(x + .5, y + .5, z)
        if ds == best and c:
            out.append(f'<circle cx="{cx:.1f}" cy="{cy - 14:.1f}" r="22" fill="url(#halo)" class="glow"/>')
            out.append(standing_clover(cx, cy, 7, "#5fbf6a", 4, 16))
            deco.append(sparkle(cx + 12, cy - 26, 5, .4))
        elif L == 4:
            out.append(standing_clover(cx, cy, 4.5, shade("#5fb36f", dim), 3, 9))
        elif L == 0 and (x * 7 + y) % 11 == 3:
            out.append(f'<path d="M{cx - 4:.1f} {cy:.1f} h8" stroke="#ffffff" stroke-opacity=".6" stroke-width="1.6" stroke-linecap="round" class="tw" style="animation-delay:{(x % 5) * .7:.1f}s"/>')
        if ds == days[-1][0]:
            fx, fy = cx, cy
    # today: a small flag
    deco.append(f'<path d="M{fx:.1f} {fy:.1f} v-34" stroke="{ink}" stroke-width="2.2"/>'
                f'<path d="M{fx:.1f} {fy - 34:.1f} l18 6 l-18 6z" fill="#ffd884" stroke="{INK}" stroke-width="1.4"/>')
    b.append("".join(out) + "".join(deco))

    # month labels along the front edge
    seen = set()
    for (x, y), (ds, _) in sorted(cells.items()):
        m = ds[:7]
        if y == 0 and ds and ds[8:] <= "07" and m not in seen and x > 0:
            seen.add(m)
            lx, ly = P(x + .5, 7, 0)
            t, _ = text(_d.fromisoformat(ds).strftime("%b").lower(), lx, ly + 36, 16, sub, "middle", "mono"); b.append(t)

    # numbers, top right
    total, cur, longest = cal.get("total", sum(c for _, c in days)), cal.get("streak", 0), cal.get("longest", 0)
    x = W - 40
    for val, lab in [(f"{longest}d", "best streak"), (f"{cur}d", "streak"), (f"{total:,}", "this year")]:
        t, lw = text(lab, x, 90, 18, sub, "end", "mono"); b.append(t)
        t, vw = text(val, x, 58, 30, ink, "end", "monoB"); b.append(t)
        x -= max(lw, vw) + 34
    return svg(W, H, "".join(b), "a year of contributions as land", card_sky(st))


def _ago(iso_ts, now):
    from datetime import datetime, timezone
    t = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    m = int((now - t).total_seconds() // 60)
    if m < 60:
        return f"{max(m, 1)}m ago"
    if m < 60 * 24:
        return f"{m // 60}h ago"
    d = m // (60 * 24)
    return "yesterday" if d == 1 else f"{d}d ago"


def train_card(st, now=None):
    """Full-width card: a little voxel train, one wagon per recent commit, rolling through the meadow."""
    from datetime import datetime, timezone
    now = now or datetime.now(timezone.utc)
    W, H = 1200, 384
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    p = SEASONS[st["season"]]
    commits = (st.get("commits") or [])[:4]
    k = 19.0
    ox, oy = 120, 196

    def P(x, y, z):
        return ox + x * k - y * .35 * k, oy + y * .68 * k - z * .95 * k

    def box(x, y, z, dx, dy, dz, top, front=None, right=None, extra=""):
        front, right = front or shade(top, .84), right or shade(top, .7)
        return (f'<path d="{poly([P(x, y, z + dz), P(x + dx, y, z + dz), P(x + dx, y + dy, z + dz), P(x, y + dy, z + dz)])}" fill="{top}"{extra}/>'
                f'<path d="{poly([P(x, y + dy, z), P(x + dx, y + dy, z), P(x + dx, y + dy, z + dz), P(x, y + dy, z + dz)])}" fill="{front}"{extra}/>'
                f'<path d="{poly([P(x + dx, y, z), P(x + dx, y + dy, z), P(x + dx, y + dy, z + dz), P(x + dx, y, z + dz)])}" fill="{right}"{extra}/>')

    def wheel(x, r=.48):
        cx, cy = P(x, 2.62, .42)
        R = r * k
        return (f'<g class="spin"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R:.1f}" fill="#3a3350" stroke="#c9b48a" stroke-width="2"/>'
                f'<path d="M{cx - R + 3:.1f} {cy:.1f} H{cx + R - 3:.1f} M{cx:.1f} {cy - R + 3:.1f} V{cy + R - 3:.1f}" stroke="#c9b48a" stroke-width="1.6"/></g>'
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.2" fill="#c9b48a"/>')

    dim = .65 if night else 1
    grass = shade(mix(p["top"], "#9fd38a", .6) if st["season"] == "autumn" else p["top"], dim)
    earth = shade(p["side"][0], dim)
    period = 6
    dxp, dyp = period * k, 0
    css = (f'<style>.roll{{animation:roll 2.4s linear infinite}}@keyframes roll{{to{{transform:translate({-dxp:.1f}px,{-dyp:.1f}px)}}}}'
           '.spin{transform-box:fill-box;transform-origin:center;animation:spin .9s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}'
           '.puff{transform-box:fill-box;transform-origin:center;animation:puff 2.4s ease-out infinite;opacity:0}'
           '@keyframes puff{0%{transform:translate(0,0) scale(.4);opacity:.85}100%{transform:translate(-64px,-26px) scale(1.8);opacity:0}}'
           '.rum{animation:rum .35s ease-in-out infinite alternate}@keyframes rum{to{transform:translateY(1.2px)}}'
           '@media (prefers-reduced-motion: reduce){.roll,.spin,.puff,.rum{animation:none}.puff{opacity:.5}}</style>')
    b = [css]
    # ground: a long strip of meadow, with ties and tufts sliding past
    b.append(f'<path d="{poly([P(-12, -3, 0), P(80, -3, 0), P(80, 6, 0), P(-12, 6, 0)])}" fill="{grass}"/>')
    b.append(f'<path d="{poly([P(-12, 6, 0), P(80, 6, 0), P(80, 6, -.9), P(-12, 6, -.9)])}" fill="{earth}"/>')
    b.append(f'<path d="{poly([P(-12, .1, .01), P(80, .1, .01), P(80, 3.1, .01), P(-12, 3.1, .01)])}" fill="{shade("#b8a48c", dim)}"/>')
    rnd = random.Random(11)
    pattern = []
    for _ in range(7):
        pattern.append((rnd.uniform(0, period), rnd.choice([-2.4, -1.4, 3.8, 4.6, 5.4]), rnd.random() < .4))
    roll = []
    for base in range(-12, 80, period):
        for t in range(0, period * 2, 3):
            x = base + t / 2
            roll.append(box(x, .25, 0, .55, 2.7, .12, shade("#8a6a52", dim), shade("#6f533f", dim), shade("#5c4433", dim)))
        for (dx, y, clover) in pattern:
            cx, cy = P(base + dx, y, 0)
            if clover:
                roll.append(standing_clover(cx, cy, 4.2, shade(p["leaf"], dim), 3, 10))
            else:
                roll.append(f'<path d="M{cx - 5:.1f} {cy:.1f} l2 -8 l2 6 l2 -9 l2 9 l2 -6" stroke="{shade(p["leaf"], dim * .8)}" stroke-width="1.6" fill="none" stroke-linecap="round"/>')
    b.append(f'<g class="roll">{"".join(roll)}</g>')
    for y in (.75, 2.15):
        b.append(f'<path d="{poly([P(-12, y, .22), P(80, y, .22), P(80, y + .14, .22), P(-12, y + .14, .22)])}" fill="#d5d0dc"/>')
        b.append(f'<path d="{poly([P(-12, y + .14, .1), P(80, y + .14, .1), P(80, y + .14, .22), P(-12, y + .14, .22)])}" fill="#8f8aa0"/>')

    # wagons (oldest at the back / left), locomotive at the front / right
    xs = 0.0
    train, labels = [], []
    for i, c in enumerate(reversed(commits)):
        lc = LANG_COLORS.get(c.get("lang"), LANG_COLORS[None])
        a = xs
        if i:
            cx0, cy0 = P(a - 1.5, 1.5, .75); cx1, cy1 = P(a, 1.5, .75)
            train.append(f'<path d="M{cx0:.1f} {cy0:.1f} L{cx1:.1f} {cy1:.1f}" stroke="#3a3350" stroke-width="3"/>')
        train.append(box(a, .45, .45, 9, 2.15, .45, shade("#7a5a46", dim)))
        train.append(box(a + .15, .5, .9, 8.7, 2.05, .55, shade("#c98f5e", dim)))
        h = int(hashlib.sha256(c.get("oid", c["msg"]).encode()).hexdigest(), 16)
        crates = 1 + h % 3
        for j in range(crates):
            cx_ = a + .6 + j * 2.8
            hh = 1.1 + ((h >> (4 + j)) % 3) * .35
            train.append(box(cx_, .75, 1.45, 2.3, 1.6, hh, shade(lc, dim), shade(lc, dim * .82), shade(lc, dim * .66)))
            tx, ty = P(cx_ + 1.15, 2.35, 1.45 + hh / 2)
            train.append(f'<path d="M{tx - 6:.1f} {ty:.1f} h12" stroke="#ffffff" stroke-opacity=".55" stroke-width="2"/>')
        if (h >> 9) % 4 == 0:
            cx_, cy_ = P(a + 8.1, 1.6, 1.45)
            train.append(standing_clover(cx_, cy_, 4.5, "#6cc47a", 4, 12))
        for wx in (a + 1.3, a + 2.5, a + 6.5, a + 7.7):
            train.append(wheel(wx))
        # label under the wagon
        lx, ly = P(a + 4.5, 6, -.9)
        repo = c["repo"] if len(c["repo"]) <= 16 else c["repo"][:15] + "…"
        msg = c["msg"] if len(c["msg"]) <= 16 else c["msg"][:15].rstrip() + "…"
        t, _ = text(repo, lx, ly + 30, 18, ink, "middle", "monoB"); labels.append(t)
        t, _ = text(msg, lx, ly + 53, 16, sub, "middle", "mono"); labels.append(t)
        t, _ = text(_ago(c["date"], now), lx, ly + 74, 15, sub, "middle", "mono"); labels.append(t)
        xs += 10.6
    # locomotive
    a = xs
    if commits:
        cx0, cy0 = P(a - 1.5, 1.5, .75); cx1, cy1 = P(a, 1.5, .75)
        train.append(f'<path d="M{cx0:.1f} {cy0:.1f} L{cx1:.1f} {cy1:.1f}" stroke="#3a3350" stroke-width="3"/>')
    g, g2 = shade("#4f9a5e", dim), shade("#3c7a49", dim)
    train.append(box(a, .45, .45, 8.6, 2.15, .5, shade("#3a3350", dim)))
    train.append(box(a, .4, .95, 2.8, 2.25, 2.9, g2))                        # cab
    wx0, wy0 = P(a + .7, 2.65, 2.4)
    win = "#ffd98a" if night else "#cfe6f0"
    train.append(f'<path d="{poly([P(a + .6, 2.65, 2.2), P(a + 2.2, 2.65, 2.2), P(a + 2.2, 2.65, 3.25), P(a + .6, 2.65, 3.25)])}" fill="{win}"/>')
    train.append(box(a - .25, .25, 3.85, 3.3, 2.55, .3, shade("#2f2a44", dim)))   # roof
    train.append(box(a + 2.8, .6, .95, 5.0, 1.85, 1.9, g))                     # boiler
    for bx in (a + 4.2, a + 6.2):
        train.append(f'<path d="{poly([P(bx, 2.45, .95), P(bx + .25, 2.45, .95), P(bx + .25, 2.45, 2.85), P(bx, 2.45, 2.85)])}" fill="#e3c37a"/>')
    train.append(box(a + 6.0, 1.15, 2.85, .8, .8, 1.3, shade("#2f2a44", dim)))  # chimney
    smx, smy = P(a + 6.4, 1.55, 4.3)
    for d in range(3):
        b_col = "#e9e6f0" if not night else "#8d88a6"
        train.append(f'<circle cx="{smx:.1f}" cy="{smy - 4:.1f}" r="10" fill="{b_col}" class="puff" style="animation-delay:{d * .8:.1f}s"/>')
    lx_, ly_ = P(a + 7.8, 2.0, 1.9)
    lampx, lampy = P(a + 7.8, 1.5, 1.6)
    train.append(f'<circle cx="{P(a + 7.8, 1.5, 1.9)[0]:.1f}" cy="{P(a + 7.8, 1.5, 1.9)[1]:.1f}" r="5" fill="#ffd98a" stroke="#3a3350" stroke-width="1.5"/>')
    train.append(box(a + 7.8, .5, .95, .5, 2.05, .4, shade("#c9b48a", dim)))   # buffer
    if night:
        hx, hy = P(a + 7.9, 1.5, 1.9)
        train.insert(0, f'<path d="M{hx:.1f} {hy:.1f} L{hx + 260:.1f} {hy - 30:.1f} L{hx + 260:.1f} {hy + 50:.1f}Z" fill="url(#beam)"/>')
    for wx in (a + 1.4, a + 3.6, a + 5.4, a + 7.2):
        train.append(wheel(wx, .55 if wx > a + 3 else .48))
    b.append(f'<defs><linearGradient id="beam"><stop offset="0" stop-color="#ffe6a3" stop-opacity=".55"/><stop offset="1" stop-color="#ffe6a3" stop-opacity="0"/></linearGradient></defs>')
    b.append(f'<g class="rum">{"".join(train)}</g>')
    b.extend(labels)

    t, _ = text("commit express", 40, 58, 34, ink, kind="title"); b.append(t)
    t, _ = text("one wagon per commit · cargo = language", 40, 90, 20, sub, kind="mono"); b.append(t)
    nxt = st.get("next")
    kk = lambda n: f"{n / 1000:g}K" if n >= 1000 else str(n)  # noqa: E731
    stop = f"next stop: {nxt[1]}" if nxt else "last stop: the castle"
    t, _ = text(stop, W - 40, 58, 22, ink, "end", "monoB"); b.append(t)
    if nxt:
        t, _ = text(f"at {kk(nxt[0])} commits", W - 40, 90, 18, sub, "end", "mono"); b.append(t)
    return svg(W, H, "".join(b), "recent commits as a little train", card_sky(st))


# ---------------------------------------------------------------- daily chest
LOOT = [  # name, rarity, weight
    ("mushroom", "common", 32), ("apple", "common", 32), ("scroll", "common", 28), ("carrot", "common", 28),
    ("bone", "uncommon", 20), ("potion", "uncommon", 16), ("clover", "uncommon", 16),
    ("crystal", "rare", 11), ("golden bone", "rare", 9),
    ("crown", "legendary", 3),
]
RARITY = {"common": "#a9a3b8", "uncommon": "#5fb36f", "rare": "#4f8fe0", "legendary": "#e6a832"}

SPRITES = {
    "mushroom": ["...kkkk...", "..krrwrk..", ".krwrrrrk.", "krrrrrwrrk", "kkkkkkkkkk", "...kwwk...", "...kwwk...", "...kwwk...", "..kwwwwk..", "...kkkk..."],
    "apple": [".....kg...", "....kgk...", "..kkkkkk..", ".krrrrrrk.", "krhrrrrrrk", "krhrrrrrrk", "krrrrrrrrk", "krrrrrrrrk", ".krrrrrrk.", "..kkkkkk.."],
    "scroll": ["kkkkkkkkkk", "kyyyyyyyyk", "kkkkkkkkkk", ".kppppppk.", ".kpllllpk.", ".kppppppk.", ".kpllllpk.", "kkkkkkkkkk", "kyyyyyyyyk", "kkkkkkkkkk"],
    "carrot": ["...g..g...", "....gg....", "..kkkkkk..", "..kooook..", "..kowook..", "...kook...", "...kook...", "....kk....", "....k.....", ".........."],
    "bone": ["..........", "..........", ".kk....kk.", "kwwkkkkwwk", ".kwwwwwwk.", ".kwwwwwwk.", "kwwkkkkwwk", ".kk....kk.", "..........", ".........."],
    "golden bone": ["..........", "..........", ".kk....kk.", "kyykkkkyyk", ".kyhyyyyk.", ".kyyyyyyk.", "kyykkkkyyk", ".kk....kk.", "..........", ".........."],
    "potion": ["...kkkk...", "...kcck...", "....kk....", "...kbbk...", "..kbbbbk..", ".kvvvvvvk.", ".kvwvvvvk.", ".kvvvvvvk.", "..kvvvvk..", "...kkkk..."],
    "clover": ["...kkk....", "..kgggk...", "..kgdgk...", "kkkkgkkkk.", "kgggkgggk.", "kgdgkgdgk.", ".kkk.kkk..", "....k.....", "....k.....", ".........."],
    "crystal": ["....kk....", "...kwck...", "..kwccck..", ".kwcccdck.", "kwcccdcdck", ".kccccddk.", "..kccddk..", "...kcdk...", "....kk....", ".........."],
    "crown": ["..........", "k...k...k.", "kk.kyk.kk.", "kykyyykyk.", "kyyyyyyyk.", "kyryybyyk.", "kyyyyyyyk.", "kooooooook", "kkkkkkkkk.", ".........."],
}
SPRITE_PAL = {"k": "#2b2540", "r": "#e0574c", "w": "#fff3e6", "h": "#ffb0a8", "g": "#5fb36f", "d": "#3f8a4e", "y": "#ffd25a",
              "p": "#f3e2b3", "l": "#c9a66b", "o": "#f08a3c", "b": "#cfe6f0", "v": "#b07ae0", "c": "#7ee0e0", "e": "#e6a832"}
SPRITE_PAL_ITEM = {"scroll": {"y": "#b9805a"}, "potion": {"c": "#b9805a"}, "crown": {"o": "#e6a832", "b": "#6aa8e8"}, "golden bone": {"h": "#fff1b8"}}


def sprite(name, x, y, px, silhouette=False, night=False):
    """Pixel sprite as one path per colour (much lighter than a rect per run)."""
    pal = dict(SPRITE_PAL, **SPRITE_PAL_ITEM.get(name, {}))
    runs = {}
    for r, row in enumerate(SPRITES[name]):
        c = 0
        while c < len(row):
            ch = row[c]
            if ch == ".":
                c += 1
                continue
            n = 1
            while c + n < len(row) and row[c + n] == ch:
                n += 1
            col = ("#8b86a3" if night else "#c9c3d8") if silhouette else pal[ch]
            runs.setdefault(col, []).append(f"M{x + c * px:.1f} {y + r * px:.1f}h{n * px + .3:.1f}v{px + .3:.1f}h{-(n * px + .3):.1f}z")
            c += n
    return "".join(f'<path d="{"".join(v)}" fill="{k}"/>' for k, v in runs.items())

def loot(day_iso):
    if day_iso[5:] == "12-31":       # new year's eve: the chest always holds the crown
        return "crown", "legendary"
    h = int(hashlib.sha256(f"chest:{day_iso}".encode()).hexdigest(), 16) % sum(w for *_, w in LOOT)
    for name, rar, w in LOOT:
        if h < w:
            return name, rar
        h -= w


CAT_NAME = "piki"


def cat(P, v, mood, night, hat=False):
    """piki, a ragdoll: cream coat, darker seal points (ears, mask, tail), white mitts, blue eyes. Faces +y."""
    d = .82 if night else 1
    cream, white, point, dark, pink = "#f1e6d6", "#fffaf2", "#9a8172", "#6e594d", "#f3a6b2"
    out = []
    B = lambda x, y, z, dx, dy, dz, c: out.append(ibox(P, x, y, z, dx, dy, dz, *_C(c, d)))  # noqa: E731
    face = lambda y, x0, z0, x1, z1: poly([P(x0, y, z0), P(x1, y, z0), P(x1, y, z1), P(x0, y, z1)])  # noqa: E731
    if mood == "sleep":       # curled up, tail wrapped round the front
        B(0, 0, 0, 5, 4.4, 2.6, cream)
        B(.4, .4, 2.6, 4.2, 3.4, .5, shade(cream, .97))
        B(.2, 3.4, .1, 3.2, 2.6, 2.7, cream)                  # head resting
        B(.9, 5.6, .5, 1.8, .5, 1.3, point)                   # mask
        out.append(f'<path d="{face(6.01, 1.1, 1.6, 1.8, 1.8)}" fill="{INK}"/><path d="{face(6.01, 2.0, 1.6, 2.7, 1.8)}" fill="{INK}"/>')
        B(.3, 3.8, 2.8, .9, 1, .9, dark); B(2.5, 3.8, 2.8, .9, 1, .9, dark)   # ears
        B(3.4, 3.6, 0, 3.2, 1.4, 1.1, dark)                  # tail round the front
        B(5.2, .6, 0, 1.4, 4.4, 1.1, dark)
        zx, zy = P(2, 5, 4.6)
        for k in range(2):
            out.append(f'<path d="M{zx:.1f} {zy:.1f} h{v:.1f} l{-v:.1f} {v * 1.2:.1f} h{v:.1f}" stroke="{"#e8e4f4" if night else INK}" stroke-width="{v * .3:.1f}" '
                       f'fill="none" class="zz" style="animation-delay:{k * 1.5 + .7:.1f}s"/>')
        title = "asleep next to keko"
    else:                     # sitting up, tail swishing
        tx, ty = P(4, 1, 1)
        tail = ibox(P, 4, -.6, 0, 1.3, 1.3, 1.2, *_C(dark, d)) + ibox(P, 4.3, -1.6, .8, 1.2, 1.2, 2.6, *_C(dark, d))
        out.append(f'<g class="swish" style="transform-origin:{tx:.1f}px {ty:.1f}px">{tail}</g>')
        B(0, 0, 0, 4, 4, 4.4, cream)                          # body
        B(.4, 3.5, .6, 3.2, 1.1, 3.4, white)                  # fluffy chest
        for x in (.6, 2.4):
            B(x, 4, 0, 1, 1.1, .9, white)                     # white mitts
        B(.2, 2.6, 4.2, 3.6, 3.2, 3.4, cream)                 # head
        B(.1, 5.2, 4.3, 3.8, .5, 1.1, white)                  # cheek ruff
        B(.9, 5.8, 4.8, 2.2, .3, 2.2, point)                  # seal-point mask
        B(.3, 3.0, 7.6, 1.1, 1.1, 1.3, dark); B(2.6, 3.0, 7.6, 1.1, 1.1, 1.3, dark)   # ears
        out.append(f'<path d="{face(6.11, .6, 7.7, 1.2, 8.4)}" fill="{pink}"/><path d="{face(6.11, 2.8, 7.7, 3.4, 8.4)}" fill="{pink}"/>'
                   if False else "")
        out.append('<g class="blink">' + "".join(
            f'<path d="{face(6.12, ex, 6.0, ex + .8, 6.7)}" fill="#5aa9e6"/><path d="{face(6.13, ex + .25, 6.0, ex + .55, 6.7)}" fill="{INK}"/>'
            for ex in (1.0, 2.2)) + '</g>')
        out.append(f'<path d="{face(6.12, 1.75, 5.25, 2.25, 5.6)}" fill="{pink}"/>')
        title = "watching over the chest" if mood == "waiting" else "happy, sitting by the chest"
    if hat:
        if mood == "sleep":
            out.append(santa_hat(P, .6, 3.6, 2.8, 2.4, 2.2, .82 if night else 1))
        else:
            out.append(santa_hat(P, .7, 3.1, 7.6, 2.6, 2.6, .82 if night else 1))
    return f'<g><title>{CAT_NAME} is {title}</title>{"".join(out)}</g>'


def cottage(P, v, night, d, garland=False):
    """A little cottage: cream walls, red stepped roof, round-top door, a lit window, chimney with smoke."""
    out = []
    wall, roof, wood = "#efe2c8", "#b8573f", "#8a5a3a"
    out.append(ibox(P, 0, 0, 0, 11, 8, 6.4, *_C(wall, d)))
    for k, (inset, dz) in enumerate([(0, 1.1), (1.2, 1.1), (2.4, 1.1), (3.6, 1)]):
        out.append(ibox(P, -.4 + inset, -.4, 6.4 + sum(h for _, h in [(0, 1.1), (1.2, 1.1), (2.4, 1.1)][:k]), 11.8 - 2 * inset, 8.8, dz, *_C(shade(roof, 1 - .04 * k), d)))
    # stone footing, plank lines on the walls, shingle lines on the roof steps
    fy_ = lambda y, x0, z0, x1, z1: poly([P(x0, y, z0), P(x1, y, z0), P(x1, y, z1), P(x0, y, z1)])  # noqa: E731
    fx_ = lambda x, y0, z0, y1, z1: poly([P(x, y0, z0), P(x, y1, z0), P(x, y1, z1), P(x, y0, z1)])  # noqa: E731
    out.append(f'<path d="{fy_(8.01, 0, 0, 11, .9)}{fx_(11.01, 0, 0, 8, .9)}" fill="{shade("#b9ad9e", d)}"/>')
    out.append(f'<path d="{"".join(fy_(8.02, k * 1.1 + (.55 if k % 2 else 0), 0, k * 1.1 + (.55 if k % 2 else 0) + .08, .9) for k in range(10))}" fill="{shade("#8f8478", d)}"/>')
    out.append(f'<path d="{"".join(fy_(8.01, 0, z, 11, z + .1) + fx_(11.01, 0, z, 8, z + .1) for z in (2, 3.2, 4.4, 5.6))}" fill="{shade(wall, .9 * d)}"/>')
    acc = 6.4
    for k, (inset, dz) in enumerate([(0, 1.1), (1.2, 1.1), (2.4, 1.1), (3.6, 1)]):
        y1, x1 = 8.4, 11.4 - inset
        out.append(f'<path d="{fy_(y1 + .01, -.4 + inset, acc + dz * .45, x1, acc + dz * .52)}{fx_(x1 + .01, -.4, acc + dz * .45, y1, acc + dz * .52)}" fill="{shade(roof, .82 * d)}"/>')
        acc += dz
    # chimney + smoke
    out.append(ibox(P, 8.2, 1.2, 8.6, 1.4, 1.4, 3, *_C("#8c7f7a", d)))
    sx, sy = P(8.9, 1.9, 11.8)
    for k in range(3):
        out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{v * .9:.1f}" fill="{"#efeaf4" if not night else "#8d88a6"}" class="puff2" style="animation-delay:{k * 1.1:.1f}s"/>')
    fy = lambda y, x0, z0, x1, z1: poly([P(x0, y, z0), P(x1, y, z0), P(x1, y, z1), P(x0, y, z1)])  # noqa: E731
    fx = lambda x, y0, z0, y1, z1: poly([P(x, y0, z0), P(x, y1, z0), P(x, y1, z1), P(x, y0, z1)])  # noqa: E731
    # door with a round top on the front, steps
    out.append(f'<path d="{fy(8.01, 3.6, 0, 6.2, 3.8)}" fill="{wood}"/>')
    a, b_ = P(3.6, 8.01, 3.8), P(6.2, 8.01, 3.8)
    out.append(f'<path d="M{a[0]:.1f} {a[1]:.1f} Q{(a[0] + b_[0]) / 2:.1f} {(a[1] + b_[1]) / 2 - 2.6 * v:.1f} {b_[0]:.1f} {b_[1]:.1f}Z" fill="{wood}"/>')
    kx, ky = P(5.7, 8.02, 1.9)
    out.append(f'<circle cx="{kx:.1f}" cy="{ky:.1f}" r="1.6" fill="#ffd25a"/>')
    out.append(ibox(P, 3.2, 8, 0, 3.4, 1.2, .4, *_C("#b9ad9e", d)))
    # windows: front and side, warm at night
    lit = "#ffd98a" if night else "#cfe6f0"
    for (x0, x1) in [(7.6, 9.8), (.9, 2.9)]:
        out.append(f'<path d="{fy(8.01, x0, 2.6, x1, 4.6)}" fill="{lit}" stroke="{wood}" stroke-width="2"/>')
    out.append(f'<path d="{fx(11.01, 2.4, 2.6, 5.4, 4.6)}" fill="{lit}" stroke="{wood}" stroke-width="2"/>')
    if night:
        for (x, y, z) in [(8.7, 8.3, 3.6), (1.9, 8.3, 3.6), (11.3, 3.9, 3.6)]:
            gx, gy = P(x, y, z)
            out.append(f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="{v * 3:.1f}" fill="url(#warm)" class="glow"/>')
    # flower box under the side window
    out.append(ibox(P, 11, 2.2, 2, .7, 3.4, .5, *_C(wood, d)))
    for k in range(4):
        fx_, fy_ = P(11.4, 2.6 + k * .85, 2.5)
        out.append(f'<circle cx="{fx_:.1f}" cy="{fy_ - 2:.1f}" r="2.2" fill="{["#f5a9bf", "#ffd884", "#f6f2ff", "#e98d8d"][k]}"/>')
    if garland:   # bulbs along the front and side eaves
        bulbs = ["#ffd98a", "#f28b82", "#9fd0ec", "#a8e0a0"]
        pts = [(-0.4 + k * .9, 8.4, 6.3) for k in range(14)] + [(11.4, 8.4 - k * .9, 6.3) for k in range(1, 10)]
        a0 = P(*pts[0])
        wire = " ".join(f"{'M' if k == 0 else 'L'}{P(*q)[0]:.1f} {P(*q)[1] + (2 if k % 2 else 0):.1f}" for k, q in enumerate(pts))
        out.append(f'<path d="{wire}" stroke="#3a3350" stroke-width="1" fill="none"/>')
        for k, q in enumerate(pts):
            gx, gy = P(*q)
            out.append(f'<circle cx="{gx:.1f}" cy="{gy + 3:.1f}" r="2.4" fill="{bulbs[k % 4]}" class="tw" style="animation-delay:{-(k % 5) * .4:.1f}s"/>')
    return "".join(out)


def chest_card(st):
    """Full-width card: keko and piki's yard. One chest per day; a commit opens it.
    The collection is rebuilt from the contribution calendar, so nothing has to be stored."""
    W, H = 1200, 420
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    p = SEASONS[st["season"]]
    days = (st.get("calendar") or {}).get("days") or []
    today = days[-1][0] if days else st["today"].isoformat()
    opened = bool(days) and days[-1][1] > 0
    item, rar = loot(today)
    got = {}
    for ds, c in days:
        if c:
            n, _ = loot(ds)
            got[n] = got.get(n, 0) + 1
    mood = dog_mood(st)
    b = []

    v = 7.6
    ox, oy = 300, 150
    P = lambda x, y, z: (ox + (x - y) * v, oy + (x + y) * v / 2 - z * v)  # noqa: E731
    d = .78 if night else 1
    grass = mix(p["top"], "#9fd38a", .6) if st["season"] == "autumn" else p["top"]
    snow = st["season"] == "winter"
    scene = [ibox(P, -2, -8, -4.8, 36, 30, 1.8, *_C(shade(p["side"][0], .9), d)),
             ibox(P, 2, -4, -6.6, 28, 22, 1.8, *_C(shade(p["side"][1], .9), d)),
             ibox(P, 9, 3, -8.2, 14, 10, 1.6, *_C(shade(p["side"][1], .8), d)),
             ibox(P, -4, -10, -3, 40, 34, 3, *_C(grass if not snow else "#f4f7fd", d))]
    # hanging roots under the island
    for (x, y, ln) in [(4, 24, 26), (14, 24, 34), (26, 24, 20), (36, 6, 30), (36, 16, 22)]:
        a = P(x, y, -3)
        scene.append(f'<path d="M{a[0]:.1f} {a[1]:.1f} q5 {ln / 2:.0f} -1 {ln:.0f}" stroke="{shade(p["leaf"], .8 * d)}" stroke-width="1.8" fill="none" class="sway2"/>')
    # stone path from the door, grass tufts, flowers, a little fence
    for k in range(5):
        scene.append(ibox(P, 3.8 + (k % 2) * .8, 1.6 + k * 2.4, 0, 2.2, 1.6, .15, *_C("#c8bdb0", d)))
    rnd = random.Random(8)
    for _ in range(26):
        x, y = rnd.uniform(-3, 35), rnd.uniform(-9, 23)
        if -1 < x < 13 and -8 < y < 1:
            continue
        tx, ty = P(x, y, 0)
        if rnd.random() < .3:
            scene.append(f'<path d="M{tx:.1f} {ty:.1f} v-6" stroke="{shade(p["leaf"], .8 * d)}" stroke-width="1.3"/>'
                         f'<circle cx="{tx:.1f}" cy="{ty - 7:.1f}" r="2.2" fill="{rnd.choice(["#f5a9bf", "#ffd884", "#ffffff", "#c9a7f0"])}"/>')
        else:
            scene.append(f'<path d="M{tx - 4:.1f} {ty:.1f} q1 -6 2 -9 M{tx:.1f} {ty:.1f} v-11 M{tx + 4:.1f} {ty:.1f} q-1 -6 -2 -9" '
                         f'stroke="{shade(p["leaf"], .85 * d)}" stroke-width="1.6" fill="none" stroke-linecap="round"/>')
    # a little pond with lily pads and a ripple
    water = shade(p["water"], .75 if night else 1)
    scene.append(f'<path d="{poly([P(24, 7, .02), P(32, 7, .02), P(33, 11, .02), P(32, 15, .02), P(25, 15, .02), P(23.5, 11, .02)])}" fill="{shade(water, .8)}"/>')
    scene.append(f'<path d="{poly([P(24.6, 7.6, .03), P(31.4, 7.6, .03), P(32.3, 11, .03), P(31.4, 14.4, .03), P(25.6, 14.4, .03), P(24.2, 11, .03)])}" fill="{water}"/>')
    for (x, y) in [(24, 7), (27, 6.6), (30.5, 6.7), (33, 9.5), (33.2, 13), (31, 15.2), (27.5, 15.3), (24.6, 14.6), (23.3, 10.8)]:
        scene.append(ibox(P, x - .5, y - .5, 0, 1.1, 1, .45, *_C("#b9b2a8", d)))
    for (x, y, r) in [(26.5, 10, 5), (29.6, 12.6, 4)]:
        lx, ly = P(x, y, .05)
        scene.append(f'<ellipse cx="{lx:.1f}" cy="{ly:.1f}" rx="{r + 2}" ry="{r * .55:.1f}" fill="#5fa86a"/><circle cx="{lx + 2:.1f}" cy="{ly - 2:.1f}" r="2.2" fill="#f5c1d0"/>')
    rx_, ry_ = P(29, 9.5, .05)
    scene.append(f'<ellipse cx="{rx_:.1f}" cy="{ry_:.1f}" rx="10" ry="4" fill="none" stroke="#ffffff" stroke-opacity=".6" stroke-width="1.4" class="ripple"/>')
    for k in range(7):
        scene.append(ibox(P, 36 - .5, -9 + k * 2.6, 0, .5, .5, 2.4, *_C("#b98a5e", d)))
    scene.append(ibox(P, 36 - .45, -9, 1.6, .4, 16, .4, *_C("#c99a6a", d)))
    # the cottage at the back
    PC = lambda x, y, z: P(x - 1, y - 9, z)  # noqa: E731
    scene.append(cottage(PC, v, night, d, garland=st.get("festive")))
    # the chest, right side
    wood, gold = ("#c94a44", "#f3e9d6") if st.get("gift") else ("#a8693d", "#e3b04b")
    chest = []
    cx0, cy0 = 22, -6
    gt, gpy, _ = _C(gold, d)

    def bands(y0, dy, z0, dz):
        for bx in (cx0 + .7, cx0 + 8.4):
            chest.append(f'<path d="{poly([P(bx, y0, z0 + dz), P(bx + .9, y0, z0 + dz), P(bx + .9, y0 + dy, z0 + dz), P(bx, y0 + dy, z0 + dz)])}" fill="{gt}"/>'
                         f'<path d="{poly([P(bx, y0 + dy, z0), P(bx + .9, y0 + dy, z0), P(bx + .9, y0 + dy, z0 + dz), P(bx, y0 + dy, z0 + dz)])}" fill="{gpy}"/>')
    if opened:
        chest.append(ibox(P, cx0, cy0 - 1.4, 6, 10, 1.4, 6.4, *_C(shade(wood, 1.1), d)))
        bands(cy0 - 1.45, 1.5, 6, 6.5)
    chest.append(ibox(P, cx0, cy0, 0, 10, 6, 6, *_C(wood, d)))
    if opened:
        chest.append(f'<path d="{poly([P(cx0 + .6, cy0 + .6, 6.01), P(cx0 + 9.4, cy0 + .6, 6.01), P(cx0 + 9.4, cy0 + 5.4, 6.01), P(cx0 + .6, cy0 + 5.4, 6.01)])}" fill="#3a2418"/>')
        bands(cy0 - .05, 6.1, 0, 6.05)
    else:
        chest.append(ibox(P, cx0, cy0, 6, 10, 6, 2.6, *_C(shade(wood, 1.12), d)))
        bands(cy0 - .05, 6.1, 0, 8.65)
    chest.append(ibox(P, cx0 + 4.3, cy0 + 6, 4.2, 1.4, .5, 2.2, *_C(gold, d)))
    if st.get("gift") and not opened and not (mood == "waiting" and st.get("outing") is None):
        bx_, by_ = P(cx0 + 5, cy0 + 3, 8.7)
        chest.append(f'<path d="M{bx_:.1f} {by_:.1f} c-14 -12 -22 2 0 0 c14 -12 22 2 0 0" fill="#f3e9d6" stroke="#c9b48a" stroke-width="1.2"/>'
                     f'<circle cx="{bx_:.1f}" cy="{by_:.1f}" r="3" fill="#f3e9d6" stroke="#c9b48a"/>')
    kx, ky = P(cx0 + 5, cy0 + 6.5, 5)
    chest.append(f'<rect x="{kx - 1.5:.1f}" y="{ky - 2:.1f}" width="3" height="5" fill="#5a3a22"/>')
    scene.append("".join(chest))
    # cozy bits: lanterns along the path, a woodpile, a mailbox, pots by the door, a bench by the pond, bushes, mushrooms
    warm_on = night or st["phase"] == "evening"
    for (lx, ly) in [(11.6, 1.5), (11.6, 9)]:
        scene.append(ibox(P, lx, ly, 0, .45, .45, 4.2, *_C("#4f4248", d)) + ibox(P, lx - .35, ly - .35, 4.2, 1.15, 1.15, 1.1, *_C("#ffd884", d))
                     + ibox(P, lx - .45, ly - .45, 5.3, 1.35, 1.35, .3, *_C("#4f4248", d)))
        if warm_on:
            gx_, gy_ = P(lx + .2, ly + .2, 4.8)
            scene.append(f'<circle cx="{gx_:.1f}" cy="{gy_:.1f}" r="34" fill="url(#warm)" class="glow"/>')
    for k in range(4):   # woodpile by the cottage
        for j_ in range(3 - (k // 2)):
            scene.append(ibox(P, 11.4, -8 + j_ * 1.05 + (k % 2) * .5, k * .95, 2.8, .95, .95, *_C("#9c7049" if (j_ + k) % 2 else "#8a5a3a", d)))
    scene.append(ibox(P, -1.6, 1.6, 0, .4, .4, 3.6, *_C("#7a5a46", d)) + ibox(P, -2.3, 1, 3.6, 1.8, 1.4, 1.2, *_C("#5f86c9", d)))
    mfx, mfy = P(-.5, 1, 4.4)
    scene.append(f'<path d="M{mfx:.1f} {mfy:.1f} v-10 h7 v4 h-7" fill="#e0574c" stroke="#a8352e" stroke-width=".8"/>')
    for (fx0, c_) in [(2.1, "#f5a9bf"), (7.6, "#ffd884")]:
        scene.append(ibox(P, fx0, -.6, 0, 1, 1, .9, *_C("#c97a5a", d)) + ibox(P, fx0 + .2, -.4, .9, .6, .6, .8, *_C(p["leaf"], d)))
        tx_, ty_ = P(fx0 + .5, -.1, 1.9)
        scene.append(f'<circle cx="{tx_:.1f}" cy="{ty_:.1f}" r="2.4" fill="{c_}"/>')
    scene.append(ibox(P, 20.5, 15.6, 1, 3.6, 1.2, .3, *_C("#c99a6a", d)) + ibox(P, 20.5, 15.4, 1.3, 3.6, .3, 1.2, *_C("#b98a5e", d))
                 + ibox(P, 20.7, 15.8, 0, .3, .9, 1, *_C("#7a5a46", d)) + ibox(P, 23.7, 15.8, 0, .3, .9, 1, *_C("#7a5a46", d)))
    bush = (p["crown"] if not snow else "#eef3fb")
    for (bx_, by_) in [(-3.4, -4), (33.4, -1.5), (13, -2)]:
        scene.append(ibox(P, bx_, by_, 0, 2.4, 2.2, 1.5, *_C(shade(bush, .92), d)) + ibox(P, bx_ + .5, by_ + .4, 1.5, 1.4, 1.3, .9, *_C(bush, d)))
    for (mx_, my_, h_) in [(29, 20.5, 1.1), (30.2, 21.2, .8), (28.6, 21.6, .6)]:
        scene.append(ibox(P, mx_ + .2, my_ + .2, 0, .35, .35, h_, *_C("#f3ece4", d)) + ibox(P, mx_, my_, h_, .8, .8, .35, *_C("#e0574c", d)))
    # piki: on the closed chest while waiting, by the chest when happy, curled up next to keko at night
    if mood == "waiting" and not opened:
        PK = lambda x, y, z: P(x + cx0 + 3, y + cy0 + .8, z + 8.6)  # noqa: E731
    elif mood == "sleep":
        PK = lambda x, y, z: P(x + 11, y + 9, z)  # noqa: E731
    else:
        PK = lambda x, y, z: P(x + 20, y + 4, z)  # noqa: E731
    PD = lambda x, y, z: P(x + 4, y + 6, z)  # noqa: E731
    away = st.get("outing")
    hats = st.get("hats")
    if away != "whale":
        scene.append(dog(PD, v, mood, night, hat=hats))
    if away is None:
        scene.append(cat(PK, v, mood, night, hat=hats))
    if away == "whale":   # a note pinned to the door
        nx, ny = PC(4.9, 8.02, 3.2)
        scene.append(f'<g transform="rotate(-6 {nx:.1f} {ny:.1f})"><rect x="{nx - 13:.1f}" y="{ny - 9:.1f}" width="26" height="18" fill="#fff8e6" stroke="#c9b48a"/>'
                     f'<path d="M{nx - 8:.1f} {ny - 3:.1f} h16 M{nx - 8:.1f} {ny + 1:.1f} h12 M{nx - 8:.1f} {ny + 5:.1f} h14" stroke="#9a8f80" stroke-width="1.2"/>'
                     f'<circle cx="{nx:.1f}" cy="{ny - 8:.1f}" r="2" fill="#e0574c"/><title>gone whale riding · back tomorrow</title></g>')
    # a snowman in the yard in winter, with a scarf when it's festive
    if snow:
        sx0, sy0 = 32, 2.5
        scene.append(ibox(P, sx0, sy0, 0, 3.4, 3.4, 3, *_C("#fbfbff", d)))
        scene.append(ibox(P, sx0 + .5, sy0 + .5, 3, 2.4, 2.4, 2.3, *_C("#fbfbff", d)))
        scene.append(ibox(P, sx0 + .9, sy0 + .9, 5.3, 1.6, 1.6, 1.6, *_C("#fbfbff", d)))
        if st.get("festive"):
            scene.append(ibox(P, sx0 + .4, sy0 + .4, 5.05, 2.6, 2.6, .45, *_C("#d9453f", d)))
            scene.append(ibox(P, sx0 + 1.9, sy0 + 2.9, 3.9, .5, .3, 1.2, *_C("#d9453f", d)))
        scene.append(ibox(P, sx0 + .8, sy0 + .8, 6.9, 2, 2, .25, *_C("#3a3350", d)))
        scene.append(ibox(P, sx0 + 1.1, sy0 + 1.1, 7.15, 1.4, 1.4, 1.2, *_C("#3a3350", d)))
        nx, ny = P(sx0 + 1.7, sy0 + 2.5, 6.1)
        scene.append(f'<path d="M{nx:.1f} {ny:.1f} l-7 3 l7 1z" fill="#f08a3c"/>')
        ex, ey = P(sx0 + 1.7, sy0 + 2.5, 6.6)
        scene.append(f'<circle cx="{ex - 3:.1f}" cy="{ey:.1f}" r="1.2" fill="{INK}"/><circle cx="{ex + 3:.1f}" cy="{ey - 1:.1f}" r="1.2" fill="{INK}"/>')
        for k in range(3):
            bx_, by_ = P(sx0 + 1.7, sy0 + 3.41, .8 + k * .8)
            scene.append(f'<circle cx="{bx_:.1f}" cy="{by_:.1f}" r="1.3" fill="{INK}"/>')
    # a tree at the front corner
    crown = p["crown"] if not snow else "#f4f7fd"
    scene.append(ibox(P, 33.4, 19.4, 0, 1.2, 1.2, 4.6, *_C(shade(p["side"][1], 1.05), d)))
    scene.append(ibox(P, 31.6, 17.6, 4.2, 4.8, 4.8, 3.4, *_C(crown, d)))
    scene.append(ibox(P, 32.6, 18.6, 7.6, 2.8, 2.8, 1.8, *_C(shade(crown, 1.06), d)))
    # ball, bird, butterfly
    bx, by = P(14, 21, 0)
    ball = (f'<circle cx="{bx:.1f}" cy="{by - 8:.1f}" r="8" fill="#e0574c"/><path d="M{bx - 8:.1f} {by - 8:.1f} a8 8 0 0 0 16 0z" fill="#f7f1e3"/>'
            f'<path d="M{bx - 8:.1f} {by - 8:.1f} h16" stroke="{INK}" stroke-width="1.3"/>')
    scene.append(f'<ellipse cx="{bx:.1f}" cy="{by:.1f}" rx="7" ry="2.6" fill="{INK}" opacity=".15"/>' + (f'<g class="bounce">{ball}</g>' if mood == "happy" else ball))
    if not night:
        wx, wy = P(cx0 + 8.6, cy0 - .7, 13.2) if opened else (P(cx0 + 8.4, cy0 + 3, 8.6) if mood != "waiting" else P(cx0 + 1.2, cy0 + 3, 8.6))
        bird = (f'<ellipse cx="{wx:.1f}" cy="{wy - 6:.1f}" rx="7" ry="5.5" fill="#6a8fd6"/><circle cx="{wx - 5:.1f}" cy="{wy - 11:.1f}" r="4.2" fill="#6a8fd6"/>'
                f'<path d="M{wx - 9:.1f} {wy - 11:.1f} l-4 1.5 l4 1.5z" fill="#f0a63c"/><circle cx="{wx - 6:.1f}" cy="{wy - 12:.1f}" r="1.1" fill="{INK}"/>'
                f'<ellipse cx="{wx - 1:.1f}" cy="{wy - 4:.1f}" rx="4" ry="2.6" fill="#f3eee6"/><path d="M{wx + 6:.1f} {wy - 7:.1f} l6 -3 l-1 5z" fill="#4f6fb4"/>')
        scene.append(f'<g class="hop">{bird}</g>')
    hx, hy = P(7, 18, 14.5)
    path = f"M{hx + 34:.1f} {hy:.1f} a34 13 0 1 1 -68 0 a34 13 0 1 1 68 0"
    bug = ('<circle r="6" fill="url(#halo)" opacity=".9"/><circle r="2" fill="#f7f3a0"/>' if night else
           '<g class="flap"><path d="M0 0 C-7 -9 -10 -2 -2 1Z M0 0 C7 -9 10 -2 2 1Z" fill="#f5a9bf"/><path d="M0 0 C-5 6 -7 2 -1 1Z M0 0 C5 6 7 2 1 1Z" fill="#e98d8d"/></g>'
           '<path d="M0 -3 v5" stroke="#2b2540" stroke-width="1.2"/>')
    scene.append(f'<g>{bug}<animateMotion dur="9s" repeatCount="indefinite" path="{path}"/></g>')
    # the name sign by the path
    sx, sy = P(19, 24, 0)
    plank = "#c99a6a" if not night else "#8f6e50"
    t, nw = text(f"{DOG_NAME} & {CAT_NAME}", sx, sy - 30, 15, INK, "middle", "monoB")
    scene.append(f'<rect x="{sx - 2.5:.1f}" y="{sy - 44:.1f}" width="5" height="44" fill="{shade(plank, .7)}"/>'
                 f'<rect x="{sx - nw / 2 - 10:.1f}" y="{sy - 49:.1f}" width="{nw + 20:.1f}" height="26" rx="4" fill="{plank}" stroke="{shade(plank, .65)}" stroke-width="2"/>{t}')
    if opened:
        ix, iy = P(cx0 + 5, cy0 + 3, 15)
        scene.append(f'<circle cx="{ix:.1f}" cy="{iy:.1f}" r="52" fill="url(#halo)" class="glow"/>'
                     f'<g class="hover">{sprite(item, ix - 22, iy - 22, 4.4)}</g>'
                     + sparkle(ix - 32, iy - 16, 6, 0) + sparkle(ix + 30, iy - 4, 5, .8) + sparkle(ix + 16, iy - 34, 4, 1.5))
    else:
        qx, qy = P(cx0 + 5, cy0 + 3, 15 if mood != "waiting" else 18)
        t, _ = text("?", qx, qy + 12, 38, sub, "middle", "monoB")
        scene.append(f'<g class="hover">{t}</g>')
    b.append(f'<g class="bob">{"".join(scene)}</g>')

    # --- text + collection, right side
    X0 = 700
    t, _ = text("daily chest", X0, 58, 34, ink, kind="title"); b.append(t)
    if opened:
        t, w = text(f"today: {item}", X0, 92, 20, ink, kind="monoB"); b.append(t)
        t, _ = text(f"· {rar}", X0 + w + 10, 92, 20, RARITY[rar], kind="mono"); b.append(t)
    else:
        t, _ = text("closed · a commit today opens it", X0, 92, 20, sub, kind="mono"); b.append(t)
    t, _ = text(f"{sum(got.values())} found", W - 40, 58, 20, sub, "end", "mono"); b.append(t)
    for i, (name, rar_, _) in enumerate(LOOT):
        col, row = i % 5, i // 5
        x, y = X0 + col * 93, 124 + row * 100
        n = got.get(name, 0)
        b.append(f'<rect x="{x}" y="{y}" width="84" height="90" rx="12" fill="{"#ffffff" if not night else "#2c2f5a"}" fill-opacity="{.45 if not night else .55}"/>')
        b.append(f'<rect x="{x + 30}" y="{y + 81}" width="24" height="4" rx="2" fill="{RARITY[rar_]}"/>')
        b.append(sprite(name, x + 24, y + 12, 3.6, silhouette=not n, night=night))
        t, _ = text(f"×{n}" if n else "???", x + 42, y + 70, 17, ink if n else sub, "middle", "monoB" if n else "mono"); b.append(t)
    who = {"happy": f"{DOG_NAME} is happy · {CAT_NAME} approves", "waiting": f"{DOG_NAME} waits · {CAT_NAME} guards the lid",
           "sleep": f"{DOG_NAME} and {CAT_NAME} are asleep"}[mood]
    if st.get("outing") == "whale":
        who = f"{DOG_NAME} and {CAT_NAME} went whale riding"
    elif st.get("outing") == "meadow":
        who = f"{DOG_NAME} {'is happy' if mood == 'happy' else 'waits'} · {CAT_NAME} is out chasing bees"
    t, _ = text(who, X0, 362, 18, sub, kind="mono"); b.append(t)
    return svg(W, H, "".join(b), "keko and piki's yard with the daily chest", card_sky(st, "sunset"))

# ---------------------------------------------------------------- languages (GitHub, private repos included)
def _lang_rows(st, k=6):
    d = st.get("langs_gh") or {}
    rows = sorted(d.get("langs", []), key=lambda r: -r["bytes"])
    total = sum(r["bytes"] for r in rows) or 1
    top, rest = rows[:k], rows[k:]
    out = [dict(r, pct=100 * r["bytes"] / total, color=r.get("color") or LANG_COLORS.get(r["name"], LANG_COLORS[None])) for r in top]
    if rest:
        out.append({"name": "other", "bytes": sum(r["bytes"] for r in rest), "pct": 100 * sum(r["bytes"] for r in rest) / total,
                    "color": "#b9b3c6", "repos": None})
    return out, d


def _size(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} TB"


FOSSILS = {  # tiny things buried in each layer (a pun per language). k = dark, w = bone, a/b = accents
    "python": ["..www....", ".w...w...", ".....w...", "...ww....", "..w......", ".w....w..", "..wwww..."],
    "typescript": ["...k.....", "..kak....", ".kaabk...", "kaaabbk..", ".kabbk...", "..kbk....", "...k....."],
    "javascript": ["..aaaa...", ".aaakaa..", "aakkkaa..", "aaakaaa..", ".aaaaa...", "..aaa....", "........."],
    "vue": ["ka.....ak", ".ka...ak.", "..ka.ak..", "...kak...", "....k....", ".........", "........."],
    "html": ["kkkkkkkk.", "kaakaaak.", "kkkkkkkk.", "kaaakaak.", "kkkkkkkk.", ".........", "........."],
    "css": ["...a.....", "..aaa....", ".aaaaa...", ".aawaa...", ".aaaaa...", "..aaa....", "........."],
    "dockerfile": [".....w...", "..kk.k...", "kkkkkk...", "kaaaaaak.", ".kaaaaak.", "..kkkkk..", "........."],
    "shell": ["...kk....", "..kwak...", ".kwawak..", "kwawawak.", ".kkkkkk..", ".........", "........."],
}


def _fossil(name, x, y, px, layer):
    if name.lower() == "python":   # a snake skeleton: wavy spine, ribs, skull
        bone, dk = "#f4ecda", shade(layer, .45)
        L = 13 * px
        out = [f'<path d="M{x:.1f} {y + 4 * px:.1f} q{L / 8:.1f} {-2.5 * px:.1f} {L / 4:.1f} 0 t{L / 4:.1f} 0 t{L / 4:.1f} 0 t{L / 4:.1f} 0" stroke="{bone}" stroke-width="{px:.1f}" fill="none" stroke-linecap="round"/>']
        for k in range(1, 12):
            rx_ = x + k * L / 12
            ph = math.sin(k / 12 * 4 * math.pi) * -1.25 * px
            out.append(f'<path d="M{rx_:.1f} {y + 4 * px + ph - 1.6 * px:.1f} v{3.2 * px:.1f}" stroke="{bone}" stroke-width="{px * .55:.1f}" opacity=".9"/>')
        out.append(f'<ellipse cx="{x + L + 1.6 * px:.1f}" cy="{y + 4 * px:.1f}" rx="{2 * px:.1f}" ry="{1.4 * px:.1f}" fill="{bone}"/>'
                   f'<circle cx="{x + L + 2.2 * px:.1f}" cy="{y + 3.6 * px:.1f}" r="{px * .45:.1f}" fill="{dk}"/>')
        return f'<g opacity=".9"><title>a python fossil</title>{"".join(out)}</g>'
    rows = FOSSILS.get(name.lower())
    if not rows:
        return ""
    pal = {"k": shade(layer, .45), "w": "#f4ecda", "a": shade(layer, 1.35), "b": shade(layer, .8)}
    out = []
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch != ".":
                out.append(f'<rect x="{x + c * px:.1f}" y="{y + r * px:.1f}" width="{px + .2:.1f}" height="{px + .2:.1f}" fill="{pal[ch]}"/>')
    return f'<g opacity=".85"><title>a {name.lower()} fossil</title>{"".join(out)}</g>'


def strata_card(st):
    """Full width: a cut through the island, every layer of rock is a language (thickness = share of code)."""
    W, H = 1200, 430
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    p = SEASONS[st["season"]]
    rows, d = _lang_rows(st)
    b = []
    t, _ = text("what it's made of", 40, 58, 34, ink, kind="title"); b.append(t)
    n_rep, n_priv = d.get("repos", 0), d.get("private", 0)
    t, _ = text(f"a cut through the island · {n_rep} repos, {n_priv} of them private", 40, 90, 20, sub, kind="mono"); b.append(t)
    if not rows:
        return svg(W, H, "".join(b), "languages as layers of the island", card_sky(st, "ocean"))
    s = 16
    iso = Iso(236, 150, s)
    P = iso.P
    dim = .85 if night else 1
    total_h, mins = 9.6, .6
    hs = [max(mins, total_h * r["pct"] / 100) for r in rows]
    hs = [h * total_h / sum(hs) for h in hs]
    X, Y = 7, 4.4
    out, front = [], []
    rnd = random.Random(3)
    # floating pebbles around the block
    for (fx, fy, fz, sz) in [(-2.6, 2, -3, .9), (-1.5, 4.5, -1.6, .55), (-3.2, 6, -8.4, .55), (9.6, 1, -10.5, .5)]:
        front.append(f'<g class="bob" style="animation-delay:{fx:.1f}s">{ibox(P, fx, fy, fz, sz, sz, sz * .8, *_C(shade(p["side"][1], .9), dim))}</g>')
    # rocky tip, vines and a crystal underneath
    out.append(ibox(P, 1.2, .8, -total_h - 1.4, 4.6, 2.8, 1.4, *_C(shade(p["side"][1], .8), dim)))
    out.append(ibox(P, 2.6, 1.5, -total_h - 2.5, 2, 1.4, 1.1, *_C(shade(p["side"][1], .7), dim)))
    cx_, cy_ = P(3.6, 2.9, -total_h - 2.5)
    out.append(f'<path d="M{cx_ - 4:.1f} {cy_:.1f} l4 12 l4 -12z" fill="#9fe3e8" opacity=".9"/><path d="M{cx_ + 3:.1f} {cy_ - 1:.1f} l3 8 l3 -8z" fill="#7ccfe0"/>')
    for (vx, vy) in [(.6, 4.4), (3.0, 4.4), (5.6, 4.4), (7, 2.2)]:
        a, bq = P(vx, vy, -total_h)
        ln = 22 + (vx * 7) % 18
        out.append(f'<path d="M{a:.1f} {bq:.1f} q4 {ln / 2:.0f} -1 {ln:.0f}" stroke="{shade(p["leaf"], .8 * dim)}" stroke-width="1.8" fill="none" class="sway2"/>'
                   f'<circle cx="{a - 1:.1f}" cy="{bq + ln:.1f}" r="2" fill="{shade(p["leaf"], dim)}"/>')
    dx_, dy_ = P(3.6, 2.9, -total_h - 2.5)
    out.append(f'<circle cx="{dx_:.1f}" cy="{dy_ + 14:.1f}" r="1.8" fill="{p["water"]}" class="drip"/>')
    z = 0.0
    mids = []
    bounds_z = [0.0]
    for h in hs:
        bounds_z.append(bounds_z[-1] - h)
    STEP = .5
    nper = int(round((X + Y) / STEP))

    def off(k, n):   # stepped wobble of boundary k at perimeter step n (top and bottom of the block stay flat)
        if k == 0 or k == len(hs):
            return 0.0
        amp = min(.24, hs[k - 1] * .3, hs[k] * .3)
        hsh = (k * 2654435761 ^ n * 40503) & 0xffff
        return amp * ((hsh % 5) - 2) / 2

    def edge(k, face):   # points along boundary k on one face, as (x, y, z)
        pts = []
        rng = range(0, int(round(X / STEP))) if face == "py" else range(int(round(X / STEP)), nper)
        for n in rng:
            zz = bounds_z[k] + off(k, n)
            if face == "py":
                a_, b_ = n * STEP, (n + 1) * STEP
                pts += [(a_, Y, zz), (b_, Y, zz)]
            else:
                a_, b_ = Y - (n * STEP - X), Y - ((n + 1) * STEP - X)
                pts += [(X, a_, zz), (X, b_, zz)]
        return pts
    for li, (r, h) in enumerate(zip(rows, hs)):
        z0 = -z - h
        c = mix(r["color"], "#efe6d8", .18)
        top_, py_, px_ = _C(c, dim)
        for face, col in (("py", py_), ("px", px_)):
            upper, lower = edge(li, face), edge(li + 1, face)
            out.append(f'<path d="{poly([P(*q) for q in upper + lower[::-1]])}" fill="{col}"/>')
            out.append(f'<path d="M' + " L".join(f"{P(*q)[0]:.1f} {P(*q)[1]:.1f}" for q in lower) + f'" stroke="{shade(c, .55)}" stroke-width="1.3" fill="none" opacity=".55"/>')
        lr = random.Random(r["name"])
        # sediment lines
        for k in range(int(h * 1.6)):
            zz = z0 + h * (k + 1) / (int(h * 1.6) + 1)
            a0, a1, a2 = P(0, Y, zz), P(X, Y, zz + lr.uniform(-.08, .08)), P(X, 0, zz + lr.uniform(-.08, .08))
            out.append(f'<path d="M{a0[0]:.1f} {a0[1]:.1f} L{a1[0]:.1f} {a1[1]:.1f} L{a2[0]:.1f} {a2[1]:.1f}" stroke="{shade(c, .7)}" stroke-width="1" fill="none" opacity=".35" stroke-dasharray="{lr.randint(10, 30)} {lr.randint(4, 12)}"/>')
        for _ in range(int(2 + h * 3)):
            if lr.random() < .5:
                qx, qy = P(lr.uniform(.3, X - .3), Y, lr.uniform(z0 + .15, z0 + h - .15))
            else:
                qx, qy = P(X, lr.uniform(.3, Y - .3), lr.uniform(z0 + .15, z0 + h - .15))
            out.append(f'<ellipse cx="{qx:.1f}" cy="{qy:.1f}" rx="{lr.uniform(1.5, 3):.1f}" ry="1.4" fill="{shade(c, .6)}" opacity=".45"/>')
        # the fossil of this language, if the layer is thick enough
        if h * s >= 15:
            fx, fy = P(lr.uniform(1.2, X - 2.6), Y, z0 + h / 2)
            out.append(_fossil(r["name"], fx - 8, fy - 6 + 5, 2 if h * s < 26 else 2.6, c))
        if li == 0:   # a small mine in the top layer: tunnel, rails and a lantern
            m0, m1 = P(X, 2.4, z0 + .25), P(X, 3.6, z0 + .25)
            tx_, ty_ = P(X, 3.0, z0 + .25)
            out.append(f'<path d="M{m0[0]:.1f} {m0[1]:.1f} L{m1[0]:.1f} {m1[1]:.1f} L{m1[0]:.1f} {m1[1] - 18:.1f} Q{tx_:.1f} {ty_ - 30:.1f} {m0[0]:.1f} {m0[1] - 18:.1f}Z" fill="#241c2e"/>')
            zl = z0 + .25
            out.append(ibox(P, X, 2.2, zl - .2, 1.7, 1.6, .2, *_C("#9c7049", dim)))
            r0_, r1_ = P(X, 2.65, zl), P(X + 1.7, 2.65, zl)
            r2_, r3_ = P(X, 3.35, zl), P(X + 1.7, 3.35, zl)
            out.append(f'<path d="M{r0_[0]:.1f} {r0_[1]:.1f} L{r1_[0]:.1f} {r1_[1]:.1f} M{r2_[0]:.1f} {r2_[1]:.1f} L{r3_[0]:.1f} {r3_[1]:.1f}" stroke="#8f8aa0" stroke-width="1.6"/>')
            out.append(ibox(P, X + .45, 2.45, zl + .12, 1.05, 1.1, .7, *_C("#7d7684", dim)))
            for k, (gx, gy) in enumerate([(.55, 2.6), (.95, 2.95), (.6, 3.15), (1.05, 2.55)]):
                gc = rows[k % len(rows)]["color"]
                out.append(ibox(P, X + gx, gy, zl + .82, .32, .32, .3, *_C(mix(gc, "#ffffff", .2), dim)))
            for wx in (X + .6, X + 1.3):
                wcx, wcy = P(wx, 3.56, zl + .14)
                out.append(f'<circle cx="{wcx:.1f}" cy="{wcy:.1f}" r="3" fill="#3a3350"/>')
            lx_, ly_ = P(X, 2.15, z0 + 1.35)
            out.append(f'<circle cx="{lx_:.1f}" cy="{ly_:.1f}" r="{14 if night else 9}" fill="url(#halo)" class="glow"/>'
                       f'<rect x="{lx_ - 2.5:.1f}" y="{ly_ - 3:.1f}" width="5" height="6" rx="1" fill="#ffd884" stroke="#5a3a22" stroke-width="1"/>')
            # roots of the tree reaching into the top layer
            for rx_, rl in [(4.8, 1.3), (5.6, 1.0), (6.3, 1.5)]:
                r0 = P(rx_, Y, 0)
                r1 = P(rx_ + .3, Y, -rl)
                out.append(f'<path d="M{r0[0]:.1f} {r0[1]:.1f} Q{r0[0] - 4:.1f} {(r0[1] + r1[1]) / 2:.1f} {r1[0]:.1f} {r1[1]:.1f}" stroke="{shade(p["side"][1], .7)}" stroke-width="1.6" fill="none" opacity=".8"/>')
        mids.append(z0 + h / 2)
        z += h
    gx, gy = P(1.6, Y, -total_h + .4)
    out.append(f'<g><title>a bone keko buried</title><path d="M{gx - 7:.1f} {gy:.1f} h14" stroke="#ffd25a" stroke-width="3" stroke-linecap="round"/>'
               + "".join(f'<circle cx="{gx + dx:.1f}" cy="{gy + dy:.1f}" r="1.8" fill="#ffd25a"/>' for dx in (-8, 8) for dy in (-1.6, 1.6)) + '</g>')
    # top: grass, tree, flowers, a clover, a little signpost
    grass = mix(p["top"], "#9fd38a", .6) if st["season"] == "autumn" else p["top"]
    out.append(ibox(P, 0, 0, 0, X, Y, .6, *_C(grass, dim)))
    # a little cabin at the back corner, warm window, smoke
    out.append(ibox(P, .5, .4, .6, 2.2, 1.9, 1.4, *_C("#efe2c8", dim)))
    for k, (ins, dz) in enumerate([(0, .45), (.35, .4), (.7, .35)]):
        out.append(ibox(P, .3 + ins, .25, 2 + sum((.45, .4, .35)[:k]), 2.6 - 2 * ins, 2.2, dz, *_C(shade("#b8573f", 1 - .04 * k), dim)))
    out.append(ibox(P, 2.1, .7, 2.6, .3, .3, .8, *_C("#8c7f7a", dim)))
    smx, smy = P(2.25, .85, 3.5)
    out.append("".join(f'<circle cx="{smx:.1f}" cy="{smy:.1f}" r="4" fill="{"#f1eef6" if not night else "#8d88a6"}" class="puff2" style="animation-delay:{k_ * 1.1:.1f}s"/>' for k_ in range(3)))
    wl = "#ffd98a" if night or st["phase"] == "evening" else "#cfe6f0"
    out.append(f'<path d="{poly([P(1.2, 2.31, 1.1), P(1.9, 2.31, 1.1), P(1.9, 2.31, 1.7), P(1.2, 2.31, 1.7)])}" fill="{wl}" stroke="#7a5238" stroke-width="1.2"/>')
    out.append(f'<path d="{poly([P(2.71, .9, .6), P(2.71, 1.5, .6), P(2.71, 1.5, 1.5), P(2.71, .9, 1.5)])}" fill="#7a5238"/>')
    if night or st["phase"] == "evening":
        gx_, gy_ = P(1.55, 2.4, 1.4)
        out.append(f'<circle cx="{gx_:.1f}" cy="{gy_:.1f}" r="16" fill="url(#warm)" class="glow"/>')
    # a spring at the back edge pouring down the side
    wx0, wy0 = P(X, .35, .6)
    wx1, wy1 = P(X, .95, .6)
    fall = total_h + .6
    out.append(f'<path d="M{wx0:.1f} {wy0:.1f} L{wx1:.1f} {wy1:.1f} L{wx1:.1f} {wy1 + fall * s:.1f} L{wx0:.1f} {wy0 + fall * s:.1f}Z" fill="{p["water"]}" opacity=".75"/>')
    for k in range(3):
        xk = wx0 + (wx1 - wx0) * (k + .5) / 3
        yk = wy0 + (wy1 - wy0) * (k + .5) / 3
        out.append(f'<path d="M{xk:.1f} {yk:.1f} V{yk + fall * s:.1f}" stroke="#ffffff" stroke-width="1.4" stroke-dasharray="8 14" class="pour" style="animation-delay:{-k * .3:.1f}s" opacity=".7"/>')
    out.append(ibox(P, 5, 1.2, .6, .5, .5, 1.8, *_C(shade(p["side"][1], 1.05), dim)))
    crown = p["crown"] if st["season"] != "winter" else "#f4f7fd"
    out.append(ibox(P, 4.3, .5, 2.3, 1.9, 1.9, 1.5, *_C(crown, dim)))
    out.append(ibox(P, 4.8, 1, 3.8, 1, 1, .7, *_C(shade(crown, 1.06), dim)))
    for (fx, fy) in [(1.2, 3.4), (2.9, 3.9), (6.4, 3.6), (.8, 1.4)]:
        qx, qy = P(fx, fy, .6)
        out.append(f'<path d="M{qx:.1f} {qy:.1f} v-6" stroke="{shade(p["leaf"], .8)}" stroke-width="1.3"/><circle cx="{qx:.1f}" cy="{qy - 7:.1f}" r="2.2" fill="{["#f5a9bf", "#ffd884", "#ffffff", "#c9a7f0"][int(fx * 3) % 4]}"/>')
    cx_, cy_ = P(2.2, 2.2, .6)
    out.append(f'<g class="sway2">{standing_clover(cx_, cy_, 6, p["leaf"], 4, 14)}</g>')
    sx_, sy_ = P(3.6, 3.7, .6)
    out.append(f'<rect x="{sx_ - 1.2:.1f}" y="{sy_ - 18:.1f}" width="2.4" height="18" fill="#7a5a46"/><path d="M{sx_ - 13:.1f} {sy_ - 22:.1f} h22 l5 5 l-5 5 h-22z" fill="#c99a6a" stroke="#7a5a46" stroke-width="1"/>')
    t, _ = text("code", sx_ - 2, sy_ - 13, 9, INK, "middle", "monoB"); out.append(t)
    # around it: a cloud, a few birds and a tiny islet with a windmill, so the left side isn't empty
    cl = "#ffffff" if not night else "#8f8fb8"
    b.append(f'<g class="bob2" opacity=".85"><ellipse cx="96" cy="146" rx="40" ry="13" fill="{cl}"/><ellipse cx="120" cy="138" rx="24" ry="13" fill="{cl}"/>'
             f'<ellipse cx="78" cy="140" rx="18" ry="10" fill="{cl}"/></g>')
    for (bx, by) in [(410, 128), (430, 118), (448, 132)]:
        b.append(f'<path d="M{bx - 6} {by} q3 -4 6 0 q3 -4 6 0" stroke="{sub}" stroke-width="1.6" fill="none"/>')
    ii = Iso(74, 300, 13)
    for c in [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (2, 1, 0)]:
        ii.add(*c, *_C(grass, dim))
    for c in [(0, 0, -1), (1, 0, -1), (0, 1, -1), (1, 1, -1)]:
        ii.add(*c, *_C(shade(p["side"][0], .9), dim))
    ii.add(1, 1, -2, *_C(shade(p["side"][1], .85), dim))
    ii.add(0, 0, 1, *_C("#efe6d6", dim)); ii.add(0, 0, 2, *_C("#efe6d6", dim)); ii.add(0, 0, 3, *_C("#c97a5a", dim))
    hx, hy = ii.P(.5, 1, 3.4)
    blades = "".join(f'<path d="M0 0 L-2.6 -22 L2.6 -22Z" fill="#f3ece4" stroke="{shade(INK, 1.4)}" stroke-width=".8" transform="rotate({a_})"/>' for a_ in (0, 90, 180, 270))
    b.append(f'<g class="bob" style="animation-delay:-2s">{ii.render()}<g transform="translate({hx:.1f} {hy:.1f})"><g class="spin">{blades}<circle r="2" fill="{INK}"/></g></g></g>')
    b.append(f'<g class="bob">{"".join(out)}{"".join(front)}</g>')
    # labels: leader line, colour, name, a little bar, share, size and repos
    ys = [P(X, Y / 2, m)[1] for m in mids]
    gap = 36
    lab = list(ys)
    lab[0] = max(lab[0], 148)
    for i in range(1, len(lab)):
        lab[i] = max(lab[i], lab[i - 1] + gap)
    shift = max(0, lab[-1] - (H - 30))
    lab = [y - shift for y in lab]
    for i in range(len(lab) - 2, -1, -1):
        lab[i] = min(lab[i], lab[i + 1] - gap)
    top_pct = rows[0]["pct"] or 1
    for r, y0, y1 in zip(rows, ys, lab):
        ex, _ = P(X, Y / 2, 0)
        b.append(f'<path d="M{ex + 4:.1f} {y0:.1f} C{ex + 70:.1f} {y0:.1f} {450:.1f} {y1:.1f} {505:.1f} {y1:.1f} H530" stroke="{sub}" stroke-width="1.4" fill="none" opacity=".7"/>'
                 f'<circle cx="{ex + 4:.1f}" cy="{y0:.1f}" r="2.5" fill="{sub}"/>')
        b.append(f'<rect x="538" y="{y1 - 9:.1f}" width="18" height="18" rx="4" fill="{r["color"]}"/>')
        t, _ = text(r["name"].lower(), 568, y1 + 7, 21, ink, kind="monoB"); b.append(t)
        bw = 150 * r["pct"] / top_pct
        b.append(f'<rect x="736" y="{y1 - 4:.1f}" width="130" height="8" rx="4" fill="{sub}" opacity=".18"/>'
                 f'<rect x="736" y="{y1 - 4:.1f}" width="{max(bw * 130 / 150, 4):.1f}" height="8" rx="4" fill="{r["color"]}"/>')
        t, _ = text(f'{r["pct"]:.1f}%', 960, y1 + 7, 21, ink, "end", "monoB"); b.append(t)
        meta = _size(r["bytes"]) + (f' · {r["repos"]}' if r.get("repos") else "")
        t, mw = text(meta, 1160, y1 + 7, 18, sub, "end", "mono"); b.append(t)
    t, _ = text("size · repos", 1160, 120, 15, sub, "end", "mono"); b.append(t)
    return svg(W, H, "".join(b), "languages as layers of the island", card_sky(st, "ocean"))


def districts_gh_card(st):
    """Full width: a square plot of 100 tiles, 1 tile = 1% of all code; each language is a district with houses."""
    W, H = 1200, 360
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    p = SEASONS[st["season"]]
    rows, d = _lang_rows(st)
    b = []
    t, _ = text("districts", 40, 58, 34, ink, kind="title"); b.append(t)
    t, _ = text(f"1 tile = 1% of the code · {d.get('repos', 0)} repos, private too", 40, 90, 20, sub, kind="mono"); b.append(t)
    if not rows:
        return svg(W, H, "".join(b), "languages as districts", card_sky(st))
    # largest remainder → exactly 100 tiles
    raw = [r["pct"] for r in rows]
    cnt = [int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: -(raw[i] - cnt[i]))[:100 - sum(cnt)]:
        cnt[i] += 1
    owner = []
    for i, c in enumerate(cnt):
        owner += [i] * c
    # fill the 10x10 plot in a snake by diagonals so districts stay in one piece
    order = [(x, y) for x in range(10) for y in (range(10) if x % 2 == 0 else range(9, -1, -1))]
    tile = {c: owner[k] for k, c in enumerate(order)}
    iso = Iso(330, 150, 15)
    dim = .85 if night else 1
    for x in range(10):
        for y in range(10):
            iso.add(x, y, -1, *_C(shade(p["side"][0], .95), dim))
    for (x, y), i in tile.items():
        c = mix(rows[i]["color"], "#ffffff", .12)
        iso.add(x, y, 0, *_C(c, dim))
    # houses: about one per 6 tiles of a district, roofs in the language colour
    rnd = random.Random(7)
    for i in range(len(rows)):
        cells = [c for c, o in tile.items() if o == i]
        rnd.shuffle(cells)
        for (x, y) in cells[:max(1, len(cells) // 6) if rows[i]["name"] != "other" else 0]:
            hgt = 1 + (rnd.random() < .35)
            for zz in range(1, hgt + 1):
                iso.add(x, y, zz, *_C("#f3eee6" if not night else "#cfc8dc", dim))
            iso.add(x, y, hgt + 1, *_C(rows[i]["color"], dim))
            iso.put((x, y, 1), "")
    b.append(f'<g class="bob">{iso.render()}</g>')
    # legend
    y = 140
    for r, c in zip(rows, cnt):
        b.append(f'<rect x="680" y="{y - 13}" width="18" height="18" rx="4" fill="{r["color"]}"/>')
        t, _ = text(r["name"].lower(), 712, y + 3, 21, ink, kind="monoB"); b.append(t)
        t, _ = text(f'{c} tile{"s" if c != 1 else ""}', 1010, y + 3, 20, sub, "end", "mono"); b.append(t)
        t, _ = text(_size(r["bytes"]), 1160, y + 3, 20, ink, "end", "monoB"); b.append(t)
        y += 31
    return svg(W, H, "".join(b), "languages as districts", card_sky(st))


# ---------------------------------------------------------------- the "now" board (replaces the yaml block)
def _wrap(s, n):
    lines, cur = [], ""
    for w in s.split():
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur] if cur else lines


def now_card(st, notes):
    """A cork board: a tear-off calendar with today's date, four pinned notes, and a polaroid of keko and piki."""
    W, H = 1200, 260
    night = st["phase"] == "night"
    d = .82 if night else 1
    wood, cork = shade("#a8744c", d), shade("#d8b48a", d)
    b = []
    b.append(f'<rect x="26" y="20" width="1148" height="220" rx="14" fill="{wood}"/>'
             f'<rect x="26" y="20" width="1148" height="220" rx="14" fill="none" stroke="{shade(wood, .7)}" stroke-width="2"/>'
             f'<rect x="32" y="24" width="1136" height="4" rx="2" fill="{shade(wood, 1.15)}"/>')
    for (x, y) in [(38, 32), (1162, 32), (38, 228), (1162, 228)]:   # screws in the corners
        b.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{shade("#c9c3cf", d)}"/><path d="M{x - 2.5} {y} h5" stroke="{shade("#7d7684", d)}" stroke-width="1.2"/>')
    for y in (30, 232):
        b.append(f'<path d="M48 {y} H1152" stroke="{shade(wood, .82)}" stroke-width="1.2" stroke-dasharray="40 14 90 22" opacity=".7"/>')
    b.append(f'<rect x="44" y="40" width="1112" height="180" rx="6" fill="{cork}"/>')
    rnd = random.Random(4)
    b.append(f'<g fill="{shade(cork, .78)}" opacity=".55">' + "".join(f'<rect x="{rnd.uniform(48, 1150):.0f}" y="{rnd.uniform(44, 214):.0f}" width="{rnd.choice([2, 2, 3])}" height="2"/>' for _ in range(260)) + '</g>')
    b.append(f'<g fill="{shade(cork, 1.08)}" opacity=".6">' + "".join(f'<rect x="{rnd.uniform(48, 1150):.0f}" y="{rnd.uniform(44, 214):.0f}" width="2" height="2"/>' for _ in range(120)) + '</g>')
    # a coffee ring
    b.append(f'<circle cx="182" cy="128" r="17" fill="none" stroke="#7a4f30" stroke-width="3" opacity=".22"/>')
    # title + tear-off calendar
    t, _ = text("now", 70, 102, 44, shade("#5b3a24", d), kind="title"); b.append(t)
    today = st["today"]
    cx0, cy0 = 72, 120
    b.append(f'<rect x="{cx0 + 3}" y="{cy0 + 4}" width="92" height="86" rx="4" fill="#000" opacity=".16"/>'
             f'<rect x="{cx0}" y="{cy0}" width="92" height="86" rx="4" fill="#fbf7ef"/>'
             f'<rect x="{cx0}" y="{cy0}" width="92" height="24" rx="4" fill="#d9453f"/><rect x="{cx0}" y="{cy0 + 18}" width="92" height="6" fill="#d9453f"/>'
             + "".join(f'<circle cx="{cx0 + 14 + k * 16}" cy="{cy0 + 3}" r="2.6" fill="#5b3a24"/>' for k in range(5)))
    t, _ = text(today.strftime("%b").lower(), cx0 + 46, cy0 + 18, 15, "#fbf7ef", "middle", "monoB"); b.append(t)
    t, _ = text(str(today.day), cx0 + 46, cy0 + 66, 34, INK, "middle", "monoB"); b.append(t)
    t, _ = text(today.strftime("%a").lower(), cx0 + 46, cy0 + 82, 11, shade(INK, 1.7), "middle", "mono"); b.append(t)
    b.append(f'<path d="M{cx0} {cy0 + 86} l6 3 l6 -3 l6 3 l6 -3 l6 3 l6 -3 l6 3 l6 -3 l6 3 l6 -3 l6 3 l6 -3 l6 3 l6 -3 l2 1" fill="#fbf7ef" stroke="none"/>')
    # the four notes
    cols = ["#fff1a8", "#ffd6de", "#d6ecff", "#d9f2c9"]
    pins = ["#e0574c", "#4f8fe0", "#5fb36f", "#e6a832"]
    rots = [-2.2, 1.6, -1.1, 2.0]
    pen = shade(INK, 1.5)
    for i, (label, value) in enumerate(notes[:4]):
        x, y, w, h = 232 + i * 188, 54, 172, 154
        cx, cy = x + w / 2, y + h / 2
        lines = _wrap(value, 13)
        dn = .9 if night else 1
        body = [f'<rect x="{x + 4}" y="{y + 6}" width="{w}" height="{h}" fill="#000000" opacity=".16" rx="2"/>',
                f'<path d="M{x} {y} H{x + w} V{y + h - 18} L{x + w - 18} {y + h} H{x}Z" fill="{shade(cols[i], dn)}"/>',
                f'<path d="M{x + w} {y + h - 18} L{x + w - 18} {y + h - 18} L{x + w - 18} {y + h}Z" fill="{shade(cols[i], .85 * dn)}"/>']
        body.append("".join(f'<path d="M{x + 12} {y + 70 + k * 23} H{x + w - 12}" stroke="{shade(cols[i], .88 * dn)}" stroke-width="1"/>' for k in range(4)))   # ruled lines
        t, _ = text(label, x + 14, y + 34, 14, shade(INK, 1.7), kind="mono"); body.append(t)
        fs = 17 if len(lines) <= 3 else 15
        for k, ln in enumerate(lines[:4]):
            t, _ = text(ln, x + 14, y + 62 + k * (fs + 6), fs, INK, kind="monoB"); body.append(t)
        if i == 0:
            ci = Iso(x + w - 44, y + h - 58, 8)
            for c in [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]:
                ci.add(*c, *_C("#e9c98f"))
            ci.add(1, 1, 0, *_C("#8fc98f"))
            body.append(ci.render())
            body.append(f'<path d="M{x + 14} {y + 128} h40" stroke="#5fb36f" stroke-width="3" stroke-linecap="round"/>'
                        f'<path d="M{x + 14} {y + 128} h70" stroke="#5fb36f" stroke-width="3" stroke-linecap="round" opacity=".3"/>')
        if i == 1:
            ax, ay = x + w - 52, y + h - 40
            body.append(f'<path d="M{ax - 60} {ay + 14} q26 -22 46 -6" stroke="{pen}" stroke-width="1.6" fill="none" stroke-dasharray="4 5"/>'
                        f'<path d="M{ax - 12} {ay - 2} L{ax + 24} {ay - 16} L{ax + 8} {ay + 9} L{ax + 2} {ay} Z" fill="#ffffff" stroke="{pen}" stroke-width="1.6" stroke-linejoin="round"/>')
        if i == 2 and len(lines) <= 3:   # a tiny open book
            bx_, by_ = x + w - 46, y + h - 36
            body.append(f'<path d="M{bx_} {by_} q10 -6 20 0 q10 -6 20 0 v14 q-10 -6 -20 0 q-10 -6 -20 0z" fill="#ffffff" stroke="{pen}" stroke-width="1.4"/>'
                        f'<path d="M{bx_ + 20} {by_} v14" stroke="{pen}" stroke-width="1.2"/>')
        if i == 3:
            px_, py_ = x + w - 36, y + h - 30
            body.append(f'<g fill="#a8744c" opacity=".55"><ellipse cx="{px_}" cy="{py_}" rx="7" ry="6"/>'
                        + "".join(f'<circle cx="{px_ + dx}" cy="{py_ + dy}" r="2.6"/>' for dx, dy in [(-7, -8), (-2, -11), (3, -11), (8, -8)]) + '</g>')
        if i == 2:   # washi tape instead of a pin
            body.append(f'<rect x="{cx - 30:.0f}" y="{y - 8}" width="60" height="18" fill="#f5a9bf" opacity=".75" transform="rotate(-4 {cx:.0f} {y})"/>')
        else:
            body.append(f'<circle cx="{cx + 1:.0f}" cy="{y + 12}" r="7" fill="#000000" opacity=".18"/><circle cx="{cx:.0f}" cy="{y + 10}" r="7" fill="{pins[i]}"/>'
                        f'<circle cx="{cx - 2:.0f}" cy="{y + 8}" r="2.2" fill="#ffffff" opacity=".7"/>')
        b.append(f'<g transform="rotate({rots[i]} {cx:.0f} {cy:.0f})">{"".join(body)}</g>')
    # polaroid of keko and piki
    qx, qy, qw, qh = 994, 52, 146, 160
    pol = [f'<rect x="{qx + 4}" y="{qy + 6}" width="{qw}" height="{qh}" fill="#000" opacity=".18"/>',
           f'<rect x="{qx}" y="{qy}" width="{qw}" height="{qh}" fill="#fbfaf6"/>',
           f'<rect x="{qx + 10}" y="{qy + 10}" width="{qw - 20}" height="{qh - 46}" fill="#bfe3f0"/>',
           f'<rect x="{qx + 10}" y="{qy + 70}" width="{qw - 20}" height="{qh - 106}" fill="#8fcf7c"/>']
    PD = lambda x_, y_, z: (qx + 54 + (x_ - y_) * 2.7, qy + 64 + (x_ + y_) * 1.35 - z * 2.7)  # noqa: E731
    PCt = lambda x_, y_, z: (qx + 108 + (x_ - y_) * 2.7, qy + 82 + (x_ + y_) * 1.35 - z * 2.7)  # noqa: E731
    pol.append(f'<clipPath id="polclip"><rect x="{qx + 10}" y="{qy + 10}" width="{qw - 20}" height="{qh - 46}"/></clipPath>')
    pol.append(f'<g clip-path="url(#polclip)"><circle cx="{qx + 112}" cy="{qy + 28}" r="10" fill="#ffe49a"/>'
               f'{dog(PD, 2.7, "happy", False, hat=st.get("hats"))}{cat(PCt, 2.7, "happy", False, hat=st.get("hats"))}</g>')
    t, _ = text(f"{DOG_NAME} & {CAT_NAME}", qx + qw / 2, qy + qh - 14, 14, shade(INK, 1.3), "middle", "mono"); pol.append(t)
    pol.append(f'<rect x="{qx + qw / 2 - 26:.0f}" y="{qy - 8}" width="52" height="16" fill="#cfe6f0" opacity=".75"/>')
    b.append(f'<g transform="rotate(3 {qx + qw / 2} {qy + qh / 2})">{"".join(pol)}</g>')
    if st.get("festive"):
        bulbs = ["#ffd98a", "#f28b82", "#9fd0ec", "#a8e0a0"]
        pts = [(40 + k * 40, 24 + 7 * math.sin(k * .9)) for k in range(29)]
        b.append('<path d="' + " ".join(f"{'M' if k == 0 else 'L'}{x:.0f} {y:.1f}" for k, (x, y) in enumerate(pts)) + '" stroke="#3a3350" stroke-width="1.2" fill="none"/>')
        for k, (x, y) in enumerate(pts):
            b.append(f'<circle cx="{x:.0f}" cy="{y + 4:.1f}" r="3.4" fill="{bulbs[k % 4]}" class="tw" style="animation-delay:{-(k % 6) * .35:.1f}s"/>')
    return svg(W, H, "".join(b), "now: " + "; ".join(f"{a}: {v}" for a, v in notes), card_sky(st, "wood"))


# ---------------------------------------------------------------- year in review + trophies
SPRITES.update({
    "flame": ["....k.....", "...kok....", "...kook...", "..kooyok..", ".koyyyok..", ".koyyyyok.", "kooyyyyok.", "koyyyyyook", ".kooyyook.", "..kkkkkk.."],
    "cup": [".kkkkkkkk.", "kyyyhyyyek", "kyyyyyyyek", ".kyyyyyek.", "..kyyyek..", "...kyek...", "...kyek...", "...kyek...", "..kkkkkk..", ".keeeeeek."],
    "star": ["....kk....", "...kyyk...", "kkkkyykkkk", "kyyyyyyyyk", ".kyyyyyyk.", "..kyyyyk..", ".kyykkyyk.", ".kyk..kyk.", "kkk....kkk", ".........."],
    "castle": ["k.k.kk.k.k", "kkkkkkkkkk", "kssssssssk", "kskssssksk", "kssssssssk", "kssskksssk", "ksskkkkssk", "ksskkkkssk", "kssskksssk", "kkkkkkkkkk"],
    "magnifier": ["..kkkk....", ".kbbbbk...", "kbwbbbbk..", "kbbbbbbk..", "kbbbbbbk..", ".kbbbbk...", "..kkkkkk..", "......kllk", ".......kll", "........kk"],
    "merge": [".kk...kk..", "kggk.kggk.", ".kk...kk..", ".kg....kg.", ".kg...kg..", ".kg..kg...", ".kgkkg....", ".kggk.....", "kggk......", ".kk......."],
    "lightning": ["....kkkk..", "...kyyk...", "..kyyk....", ".kyyykkk..", "kyyyyyyk..", ".kkkyyk...", "...kyk....", "..kyk.....", ".kk.......", ".........."],
    "chest": ["..........", ".kkkkkkkk.", "knnnnnnnnk", "knnnnnnnnk", "kyyyyyyyyk", "knnnkknnnk", "knnnyynnnk", "knnnnnnnnk", "kkkkkkkkkk", ".........."],
    "globe": ["...kkkk...", "..kuuggk..", ".kuggguuk.", "kuugggguuk", "kuuuggugak", "kuuuuuggak", "kguuuuuuuk", ".kgguuuuk.", "..kuuuuk..", "...kkkk..."],
})
SPRITE_PAL.update({"n": "#a8693d", "s": "#c9c3d8", "l": "#8a5a3a", "u": "#6aa8e8", "a": "#4f8fe0"})
SPRITE_PAL_ITEM.update({"magnifier": {"b": "#cfe6f0"}, "castle": {"k": "#2b2540"}})

TROPHIES = [  # name, sprite, hint, test(year data, st)
    ("first crown", "crown", "a crown in the chest", lambda y, st: y["crowns_all"] >= 1),
    ("four leaves", "clover", "a four-leaf clover", lambda y, st: st["found"] >= 1),
    ("hoarder", "chest", "100 chest items", lambda y, st: y["items_all"] >= 100),
    ("on fire", "flame", "a 7-day streak", lambda y, st: y["longest_all"] >= 7),
    ("unstoppable", "flame", "100-day streak", lambda y, st: y["longest_all"] >= 100),
    ("2K commits", "cup", "2,000 commits", lambda y, st: st["stats"]["commits"] >= 2000),
    ("castle", "castle", "5,000 commits", lambda y, st: st["stats"]["commits"] >= 5000),
    ("polyglot", "globe", "5 languages", lambda y, st: y["langs"] >= 5),
    ("reviewer", "magnifier", "50 code reviews", lambda y, st: st["stats"].get("reviews", 0) >= 50),
    ("PR machine", "merge", "100 pull requests", lambda y, st: st["stats"]["prs"] >= 100),
    ("big day", "lightning", "20 in one day", lambda y, st: y["best_all"] >= 20),
    ("rising star", "star", "10 stars on repos", lambda y, st: st["stats"]["stars"] >= 10),
]
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
WEEKDAYS = "monday tuesday wednesday thursday friday saturday sunday".split()


def year_data(st):
    """Everything the year card and the trophy shelf need, from the contribution calendar."""
    import datetime as _dt
    today = st["today"]
    Y = today.year if today.month > 1 else today.year - 1
    days = (st.get("calendar") or {}).get("days") or []
    yd = [(ds, c) for ds, c in days if ds.startswith(str(Y))]
    months = [0] * 12
    wk = [0] * 7
    for ds, c in yd:
        d = _dt.date.fromisoformat(ds)
        months[d.month - 1] += c
        wk[d.weekday()] += c

    def streak(ds_list):
        best = run = 0
        for _, c in ds_list:
            run = run + 1 if c else 0
            best = max(best, run)
        return best
    crowns = sum(1 for ds, c in yd if c and loot(ds)[0] == "crown")
    best = max(yd, key=lambda r: r[1]) if yd else ("", 0)
    rows, _ = _lang_rows(st)
    return {
        "year": Y, "wrapped": today.month in (12, 1),
        "total": sum(c for _, c in yd), "active": sum(1 for _, c in yd if c), "months": months,
        "best": best, "longest": streak(yd), "weekday": WEEKDAYS[wk.index(max(wk))] if any(wk) else "-",
        "crowns": crowns, "items": sum(1 for _, c in yd if c),
        "top_lang": rows[0]["name"].lower() if rows else "-",
        "langs": sum(1 for r in rows if r["name"] != "other" and r["pct"] >= 1),
        "crowns_all": sum(1 for ds, c in days if c and loot(ds)[0] == "crown"),
        "items_all": sum(1 for _, c in days if c),
        "longest_all": max(streak(days), (st.get("calendar") or {}).get("longest", 0)),
        "best_all": max((c for _, c in days), default=0),
    }


def wrapped_card(st):
    """Year in review: months as voxel columns + six numbers. 'wrapped' in Dec/Jan, 'so far' the rest of the year."""
    W, H = 1200, 420
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    y = year_data(st)
    b = []
    num, nw = block_name(str(y["year"]), 44, 104, 10, st)
    b.append(num)
    t, _ = text("wrapped" if y["wrapped"] else "so far", 60 + nw, 96, 40, ink, kind="title"); b.append(t)
    t, _ = text("a year of blocks, month by month", 46, 134, 18, sub, kind="mono"); b.append(t)
    # months as columns
    k = 30
    ox, oy = 66, 360
    P = lambda x, yy, z: (ox + x * k - yy * .38 * k, oy + yy * .5 * k - z * k)  # noqa: E731
    mx = max(y["months"]) or 1
    bm = y["months"].index(max(y["months"]))
    d = .85 if night else 1
    cur = st["today"].month - 1 if not y["wrapped"] or st["today"].month == 12 else 11
    for i, m in enumerate(y["months"]):
        h = .25 + 5.2 * m / mx
        x0 = i * 1.32
        future = (st["today"].year == y["year"]) and i > st["today"].month - 1
        c = GREENS[min(3, int(4 * m / (mx + 1)))] if m else "#d9d3e6"
        if future:
            c = "#e6e1ef" if not night else "#4a4870"
        b.append(ibox(P, x0, 0, 0, 1, 1, h, *_C(c, d)))
        if m and not future:
            b.append(ibox(P, x0, 0, h - .18, 1, 1, .18, *_C(shade(c, 1.08), d)))
        lx, ly = P(x0 + .5, 1, 0)
        t, _ = text(MONTHS[i], lx - 4, ly + 26, 14, ink if i == bm else sub, "middle", "monoB" if i == bm else "mono"); b.append(t)
        if i == bm and m:
            cx, cy = P(x0 + .5, .5, h)
            b.append(f'<circle cx="{cx:.1f}" cy="{cy - 20:.1f}" r="30" fill="url(#halo)" class="glow"/>'
                     f'<g class="hover">{sprite("crown", cx - 15, cy - 40, 3)}</g>')
            t, _ = text(str(m), cx, cy - 46, 15, ink, "middle", "monoB"); b.append(t)
    # numbers
    bd = y["best"]
    best_day = dt.date.fromisoformat(bd[0]).strftime("%b %-d").lower() if bd[0] else "-"
    tiles = [(f"{y['total']:,}", "contributions"), (f"{y['active']}", "days keko was happy"),
             (f"{bd[1]}", f"best day · {best_day}"), (f"{y['longest']} days", "longest streak"),
             (y["weekday"], "favourite day"), (y["top_lang"], "top language")]
    for i, (val, lab) in enumerate(tiles):
        col, row = i % 2, i // 2
        x, yy = 640 + col * 268, 52 + row * 102
        b.append(f'<rect x="{x}" y="{yy}" width="252" height="88" rx="14" fill="{"#ffffff" if not night else "#2c2f5a"}" fill-opacity="{.5 if not night else .6}"/>')
        t, _ = text(val, x + 20, yy + 46, 28, ink, kind="monoB"); b.append(t)
        t, _ = text(lab, x + 20, yy + 72, 15, sub, kind="mono"); b.append(t)
    t, _ = text(f"chest: {y['items']} items · {y['crowns']} crown{'s' if y['crowns'] != 1 else ''} · {st['found']} four-leaf",
                640, 384, 16, sub, kind="mono"); b.append(t)
    return svg(W, H, "".join(b), f"{y['year']} in review", card_sky(st, "forest"))


def trophy_card(st):
    """A wooden cabinet of trophies. Locked ones sit under glass domes, with what opens them written on the shelf."""
    W, H = 1200, 450
    night = st["phase"] == "night"
    ink = "#f3eee6" if night else INK
    sub = "#c9c4dc" if night else shade(INK, 1.9)
    y = year_data(st)
    got = [t[3](y, st) for t in TROPHIES]
    d = .82 if night else 1
    wood, dark, brass = shade("#a8744c", d), shade("#6e4630", d), "#d9b24c"
    b = []
    t, _ = text("trophy shelf", 40, 58, 34, ink, kind="title"); b.append(t)
    t, _ = text(f"{sum(got)} of {len(TROPHIES)} · the rest are still under glass", 40, 90, 18, sub, kind="mono"); b.append(t)
    X0, X1, TOP = 40, 1160, 118
    # back panel: vertical planks with a little grain
    planks = []
    for k, x in enumerate(range(X0 + 22, X1 - 22, 46)):
        c = shade(dark, 1.06 if k % 2 else .96)
        planks.append(f'<rect x="{x}" y="{TOP}" width="46" height="{430 - TOP}" fill="{c}"/>'
                      f'<path d="M{x + 14} {TOP + 20 + (k * 37) % 60} v40 M{x + 30} {TOP + 120 + (k * 53) % 80} v50" stroke="{shade(c, .85)}" stroke-width="2"/>')
    b.append("".join(planks))
    # crown moulding, side posts, feet
    b.append(f'<rect x="{X0 - 8}" y="{TOP - 16}" width="{X1 - X0 + 16}" height="18" rx="3" fill="{wood}"/>'
             f'<rect x="{X0 - 8}" y="{TOP - 16}" width="{X1 - X0 + 16}" height="5" rx="2" fill="{shade(wood, 1.15)}"/>'
             f'<rect x="{X0}" y="{TOP}" width="22" height="{430 - TOP}" fill="{wood}"/><rect x="{X1 - 22}" y="{TOP}" width="22" height="{430 - TOP}" fill="{wood}"/>'
             f'<rect x="{X0 + 4}" y="{TOP}" width="4" height="{430 - TOP}" fill="{shade(wood, 1.12)}"/><rect x="{X1 - 18}" y="{TOP}" width="4" height="{430 - TOP}" fill="{shade(wood, 1.12)}"/>')
    # things on top of the cabinet: books, a plant, a candle, piki asleep
    bx = 760
    for k, (w_, h_, c) in enumerate([(14, 40, "#c94a44"), (12, 34, "#4f8fe0"), (16, 44, "#5fb36f"), (12, 30, "#e6a832")]):
        b.append(f'<rect x="{bx}" y="{TOP - 16 - h_}" width="{w_}" height="{h_}" fill="{shade(c, d)}"/><rect x="{bx + 2}" y="{TOP - 10 - h_}" width="{w_ - 4}" height="3" fill="#f3e9d6" opacity=".8"/>')
        bx += w_ + 2
    b.append(f'<g transform="rotate(14 {bx + 10} {TOP - 16})"><rect x="{bx + 2}" y="{TOP - 54}" width="14" height="38" fill="{shade("#b07ae0", d)}"/></g>')
    b.append(f'<path d="M880 {TOP - 16} l4 -26 h28 l4 26z" fill="{shade("#c97a5a", d)}"/>'
             + "".join(f'<path d="M{898 + dx} {TOP - 42} q{dx * .6} -14 {dx * 1.4} -22" stroke="{shade("#5fb36f", d)}" stroke-width="5" fill="none" stroke-linecap="round"/>' for dx in (-10, 0, 9)))
    b.append(f'<rect x="958" y="{TOP - 44}" width="10" height="28" rx="2" fill="#f3ece4"/><path d="M963 {TOP - 46} q-4 -6 0 -12 q4 6 0 12z" fill="#ffd884" class="glow"/>')
    if night:
        b.append(f'<circle cx="963" cy="{TOP - 52}" r="26" fill="url(#warm)" class="glow"/>')
    PK = lambda x_, y_, z: (1066 + (x_ - y_) * 7.5, TOP - 36 + (x_ + y_) * 3.75 - z * 7.5)  # noqa: E731
    b.append(cat(PK, 7.5, "sleep", night, hat=st.get("hats")))
    if st.get("festive"):
        bulbs = ["#ffd98a", "#f28b82", "#9fd0ec", "#a8e0a0"]
        pts = [(X0 + k * 37, TOP + 2 + 8 * abs(math.sin(k * .5))) for k in range(31)]
        b.append('<path d="' + " ".join(f"{'M' if k == 0 else 'L'}{x:.0f} {y_:.1f}" for k, (x, y_) in enumerate(pts)) + '" stroke="#2b2540" stroke-width="1.2" fill="none"/>')
        b.append("".join(f'<circle cx="{x:.0f}" cy="{y_ + 4:.1f}" r="3.3" fill="{bulbs[k % 4]}" class="tw" style="animation-delay:{-(k % 6) * .35:.1f}s"/>' for k, (x, y_) in enumerate(pts)))
    # lamps under the moulding throw soft light on the top shelf
    for lx in (220, 600, 980):
        b.append(f'<path d="M{lx - 16} {TOP + 6} L{lx - 150} 262 L{lx + 150} 262 L{lx + 16} {TOP + 6}Z" fill="#fff3c4" opacity="{.16 if night else .1}"/>'
                 f'<path d="M{lx - 14} {TOP} h28 l-6 9 h-16z" fill="{brass}"/><rect x="{lx - 6}" y="{TOP + 9}" width="12" height="3" fill="#fff3c4"/>')
    # two shelves
    for sy in (262, 412):
        b.append(f'<rect x="{X0 + 22}" y="{sy + 12}" width="{X1 - X0 - 44}" height="8" fill="#000000" opacity=".18"/>'
                 f'<rect x="{X0 + 14}" y="{sy - 5}" width="{X1 - X0 - 28}" height="6" fill="{shade(wood, 1.16)}"/>'
                 f'<rect x="{X0 + 14}" y="{sy + 1}" width="{X1 - X0 - 28}" height="12" fill="{wood}"/>')
    b.append(f'<rect x="{X0 + 6}" y="430" width="34" height="12" rx="2" fill="{dark}"/><rect x="{X1 - 40}" y="430" width="34" height="12" rx="2" fill="{dark}"/>')
    # trophies
    for i, (name, spr, hint, _) in enumerate(TROPHIES):
        col, row = i % 6, i // 6
        cx, base = 152 + col * 179, 257 + row * 150
        ok = got[i]
        # plinth with a brass nameplate
        pc = shade("#7a5238", d)
        b.append(f'<rect x="{cx - 46}" y="{base - 24}" width="92" height="24" rx="2" fill="{pc}"/><rect x="{cx - 46}" y="{base - 24}" width="92" height="5" rx="2" fill="{shade(pc, 1.2)}"/>'
                 f'<rect x="{cx - 40}" y="{base - 16}" width="80" height="13" rx="2" fill="{brass if ok else shade(brass, .7)}"/>')
        t, _ = text(name if ok else "???", cx, base - 6, 10, "#3a2a1a", "middle", "monoB"); b.append(t)
        if ok:
            b.append(f'<circle cx="{cx}" cy="{base - 52}" r="38" fill="url(#halo)" opacity=".55"/>')
            b.append(f'<g class="hover" style="animation-delay:{-i * .4:.1f}s">{sprite(spr, cx - 25, base - 80, 5, night=night)}</g>')
            b.append(sparkle(cx + 28, base - 78, 4, -i * .3))
        else:
            b.append(sprite(spr, cx - 20, base - 66, 4, silhouette=True, night=night))
            # glass dome
            b.append(f'<path d="M{cx - 34} {base - 24} V{base - 62} A34 34 0 0 1 {cx + 34} {base - 62} V{base - 24}Z" fill="#dff1ff" opacity=".28" stroke="#eaf6ff" stroke-opacity=".7" stroke-width="1.6"/>'
                     f'<path d="M{cx - 22} {base - 34} V{base - 64} A22 22 0 0 1 {cx - 6} {base - 86}" stroke="#ffffff" stroke-opacity=".75" stroke-width="3" fill="none" stroke-linecap="round"/>'
                     f'<rect x="{cx - 5}" y="{base - 100}" width="10" height="5" rx="2" fill="#eaf6ff" opacity=".8"/>')
            # what opens it, written on the shelf edge
            t, _ = text(hint, cx, base + 13, 11, "#f6ead6" if not night else "#e9dcc6", "middle", "mono"); b.append(t)
    return svg(W, H, "".join(b), f"trophy shelf: {sum(got)} of {len(TROPHIES)}", card_sky(st, "wine"))
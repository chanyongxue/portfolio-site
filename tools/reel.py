"""Homepage reel: a cursor at work on an abstract design canvas.

Sticky notes -> zoom out to a user journey map -> a hand-drawn line leads to a wireframe
that is dragged from web to mobile -> another line leads to a coffee cup, tapped for a refill
-> crossfade back to the start (loops).
Off-white paper with grain, off-black ink, one burgundy accent, pencil lines that "boil".

Usage: python3 reel.py still T out.png | python3 reel.py video out.mp4
"""
import math
import subprocess
import sys

import cairocffi as cairo
import cv2
import numpy as np

W, H, FPS, DUR = 1920, 800, 30, 26.4
T0 = 6.5  # the desk scene runs first; everything after is timed from T0
N = int(DUR * FPS)
PAPER = (0.937, 0.933, 0.913)
SHEET = (0.972, 0.969, 0.955)
INK = (0.102, 0.098, 0.094)
BURG = (0.478, 0.118, 0.173)
WHITE = (1, 1, 1)
WOOD = (0.84, 0.75, 0.62)
DESK = (0.885, 0.87, 0.835)
COFFEE = (0.23, 0.10, 0.09)


# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def seg(t, a, b):
    return clamp((t - a) / (b - a))


def ease(x):  # cubic in-out
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def back(x, s=1.9):
    x = clamp(x)
    if x == 0:
        return 0.0
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def lerp(a, b, p):
    return a + (b - a) * p


def catmull(pts, n=18):
    pts = np.asarray(pts, float)
    p = np.vstack([pts[0], pts, pts[-1]])
    out = []
    ts = np.linspace(0, 1, n, endpoint=False)[:, None]
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * ts + (2 * p0 - 5 * p1 + 4 * p2 - p3) * ts ** 2
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * ts ** 3))
    out.append(pts[-1:])
    return np.vstack(out)


class Path:
    """A smoothed polyline with arclength, so it can be drawn partly and wobbled like pencil."""

    def __init__(self, pts, seed, smooth=True, n=18):
        self.p = catmull(pts, n) if smooth else np.asarray(pts, float)
        d = np.linalg.norm(np.diff(self.p, axis=0), axis=1)
        self.s = np.concatenate([[0], np.cumsum(d)])
        self.L = self.s[-1]
        tang = np.gradient(self.p, axis=0)
        tang /= np.linalg.norm(tang, axis=1, keepdims=True) + 1e-9
        self.nrm = np.stack([-tang[:, 1], tang[:, 0]], 1)
        self.seed = seed

    def at(self, frac):
        s = clamp(frac) * self.L
        i = int(np.searchsorted(self.s, s))
        if i <= 0:
            return self.p[0]
        if i >= len(self.s):
            return self.p[-1]
        k = (s - self.s[i - 1]) / max(self.s[i] - self.s[i - 1], 1e-9)
        return self.p[i - 1] + (self.p[i] - self.p[i - 1]) * k

    def wobbled(self, boil, amp, frac=1.0, salt=0):
        rng = np.random.default_rng(self.seed * 977 + boil * 31 + salt)
        f = rng.uniform(0.008, 0.03, 3)
        ph = rng.uniform(0, 6.3, 3)
        a = rng.uniform(0.4, 1.0, 3)
        off = sum(a[j] * np.sin(self.s * f[j] + ph[j]) for j in range(3)) / 1.6 * amp
        q = self.p + self.nrm * off[:, None]
        if frac >= 1:
            return q
        s = frac * self.L
        i = int(np.searchsorted(self.s, s))
        if i < 2:
            return q[:1]
        k = (s - self.s[i - 1]) / max(self.s[i] - self.s[i - 1], 1e-9)
        return np.vstack([q[:i], q[i - 1] + (q[i] - q[i - 1]) * k])


def stroke_pts(ctx, q, width, color, alpha=1.0):
    if len(q) < 2:
        return
    ctx.new_path()
    ctx.move_to(*q[0])
    for x, y in q[1:]:
        ctx.line_to(x, y)
    ctx.set_source_rgba(*color, alpha)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def pencil(ctx, path, boil, frac=1.0, width=2.6, color=INK, amp=2.4, alpha=1.0, double=True):
    """A pencil line: one main pass and a thinner, slightly different second pass."""
    if frac <= 0:
        return
    stroke_pts(ctx, path.wobbled(boil, amp, frac), width, color, alpha)
    if double:
        stroke_pts(ctx, path.wobbled(boil, amp * 1.5, frac, salt=7), width * 0.45, color, alpha * 0.8)


def arrowhead(ctx, path, boil, width, color, size=22):
    tip = path.p[-1]
    back_pt = path.at(1 - min(0.06, 40 / max(path.L, 1)))
    d = tip - back_pt
    d /= np.linalg.norm(d) + 1e-9
    for ang in (2.6, -2.6):
        c, s = math.cos(ang), math.sin(ang)
        v = np.array([d[0] * c - d[1] * s, d[0] * s + d[1] * c])
        p = Path([tip, tip + v * size * 0.55, tip + v * size], path.seed + int(ang * 10), smooth=False)
        pencil(ctx, Path(p.p, p.seed, n=4), boil, 1, width, color, amp=1.0, double=False)


def rrect(ctx, x, y, w, h, r):
    r = max(0, min(r, w / 2, h / 2))
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def fill(ctx, color, alpha=1.0):
    ctx.set_source_rgba(*color, alpha)
    ctx.fill()


def text(ctx, s, x, y, size, color, face='Caveat', weight=cairo.FONT_WEIGHT_NORMAL, alpha=1.0):
    ctx.select_font_face(face, cairo.FONT_SLANT_NORMAL, weight)
    ctx.set_font_size(size)
    ctx.move_to(x, y)
    ctx.set_source_rgba(*color, alpha)
    ctx.show_text(s)


# ---------------------------------------------------------------- the world
rng = np.random.default_rng(4)
S, PITCH = 120, 144
COLS = [-300 + k * 620 for k in range(6)]
ROWS = [-400, -256, -112]
HEAD_Y = -540
S1_CENTER = (-300, -310)
S1_COLORS = ['w', 'w', 'b', 'w', 'k', 'w']

stickies = []  # dict: x, y, color, rot, t0, lines
order = 0
for k, cx in enumerate(COLS):
    for r, cy in enumerate(ROWS):
        for c in (-1, 0, 1):
            x, y = cx + c * PITCH, cy
            s1 = k == 0 and r < 2
            if not s1 and rng.random() < 0.18:
                continue
            if s1:
                idx = r * 3 + (c + 1)
                color = S1_COLORS[idx]
                t0 = 0.6 + idx * 0.52
            else:
                u = rng.random()
                color = 'w' if u < 0.68 else 'b' if u < 0.86 else 'k'
                dist = math.hypot(x - S1_CENTER[0], y - S1_CENTER[1])
                t0 = 4.35 + 2.1 * dist / 3300 + rng.uniform(0, 0.15)
            lines = []
            for j in range(rng.integers(2, 4)):
                ly = -30 + j * 24
                lx0 = -38
                lx1 = lx0 + rng.uniform(40, 78)
                lines.append(Path([(lx0, ly), ((lx0 + lx1) / 2, ly + rng.uniform(-3, 3)), (lx1, ly)],
                                  seed=order * 10 + j, n=8))
            stickies.append(dict(x=x, y=y, color=color, rot=rng.uniform(-0.05, 0.05), t0=t0, lines=lines,
                                 s1=s1, idx=(r * 3 + c + 1) if s1 else None))
            order += 1

headers = [dict(x=cx, t0=4.25 + k * 0.18) for k, cx in enumerate(COLS)]
head_links = [Path([(COLS[k] + 235, HEAD_Y), (COLS[k] + 310, HEAD_Y - 24), (COLS[k + 1] - 240, HEAD_Y)],
                   seed=300 + k) for k in range(5)]

# Emotion curve across the map, with a pain-point dip circled.
EMO = [(-560, 330), (-300, 250), (40, 380), (320, 300), (630, 220), (940, 410), (1250, 470),
       (1560, 330), (1870, 250), (2180, 180), (2490, 260), (2800, 150), (3060, 200)]
emo = Path(EMO, seed=500)
dip = Path([(1250 + 120 * math.cos(a), 470 + 70 * math.sin(a)) for a in np.linspace(-0.6, 2 * math.pi + 0.4, 14)],
           seed=510)
lanes = [Path([(-580, y), (3080, y)], seed=520 + i, n=4) for i, y in enumerate([-180, 30])]

# Map -> wireframe, and wireframe -> coffee, as loopy hand-drawn connectors.
FRAME_L, FRAME_T = 4510, -290
link1 = Path([(3060, 200), (3350, 120), (3560, 330), (3420, 430), (3330, 260), (3700, 60), (4050, 160),
              (4300, -20), (FRAME_L - 30, -10)], seed=600)
link2 = Path([(6840, -90), (7150, -160), (7420, 40), (7300, 140), (7230, -10), (7600, -60), (7900, 120),
              (8150, 70)], seed=610)

CUP = (8500, 40)
ripples_t = 20.3

# ---- phone + nationwide map
PHONE_C = (4690, 30)
PHONE = (4486, -352, 408, 764)


def proj(lon, lat):
    k = 2600 / (57.8 * 0.79)
    return (4542 + (lon + 124.8) * 0.79 * k, -585 + (49.4 - lat) * k)


US = [(-124.7, 48.4), (-123.0, 49.0), (-95.2, 49.0), (-94.8, 49.4), (-89.6, 48.0), (-84.8, 46.5), (-82.5, 45.3),
      (-82.4, 43.0), (-79.0, 43.3), (-76.8, 43.6), (-74.9, 45.0), (-71.5, 45.0), (-70.0, 46.7), (-69.2, 47.4),
      (-67.8, 47.1), (-67.0, 44.8), (-70.2, 43.6), (-70.6, 42.0), (-70.0, 41.7), (-71.5, 41.3), (-73.7, 40.6),
      (-74.0, 40.0), (-74.9, 38.9), (-75.5, 38.5), (-76.0, 37.0), (-75.5, 35.2), (-77.9, 33.9), (-79.2, 33.2),
      (-81.0, 32.0), (-81.4, 30.4), (-80.0, 26.7), (-80.4, 25.2), (-81.1, 25.1), (-81.8, 26.5), (-82.7, 28.0),
      (-82.9, 29.2), (-84.0, 30.0), (-85.4, 29.7), (-87.0, 30.4), (-89.6, 30.2), (-89.4, 29.1), (-90.5, 29.1),
      (-93.8, 29.7), (-95.0, 29.2), (-97.2, 27.6), (-97.4, 25.9), (-99.1, 26.4), (-100.3, 28.0), (-101.4, 29.8),
      (-103.1, 29.0), (-104.5, 29.6), (-106.5, 31.8), (-108.2, 31.8), (-108.2, 31.3), (-111.1, 31.3),
      (-114.8, 32.5), (-117.1, 32.5), (-118.4, 34.0), (-120.6, 34.6), (-121.9, 36.6), (-122.5, 37.8),
      (-123.8, 39.8), (-124.2, 41.9), (-124.1, 43.7), (-124.0, 46.3)]
US_POLY = np.array([proj(*p) for p in US], np.float32)
ORIGIN = np.array(proj(-121.5, 38.6))
CITIES = [(-122.3, 47.6), (-112.1, 33.4), (-111.9, 40.8), (-104.99, 39.7), (-96.8, 32.8), (-95.4, 29.8),
          (-94.6, 39.1), (-93.3, 44.98), (-87.6, 41.9), (-86.8, 36.2), (-84.4, 33.7), (-80.8, 35.2),
          (-80.2, 25.8), (-77.0, 38.9), (-74.0, 40.7), (-71.06, 42.36), (-118.2, 34.05), (-90.2, 38.6)]
CITY_PTS = [np.array(proj(*c)) for c in CITIES]
CITY_PTS.sort(key=lambda c: np.linalg.norm(c - ORIGIN))
ARCS = []
for i, c in enumerate(CITY_PTS):
    mid = (ORIGIN + c) / 2 + np.array([0, -0.18 * np.linalg.norm(c - ORIGIN)])
    ARCS.append(dict(path=Path([ORIGIN, mid, c], seed=1000 + i, n=24), t0=15.6 + i * 0.11, c=c))
for a in ARCS:
    a['t1'] = a['t0'] + 0.55 + a['path'].L / 6000
gx, gy = np.meshgrid(np.arange(4542, 7142, 30), np.arange(-585, 805, 30))
pts = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float32)
inside = np.array([cv2.pointPolygonTest(US_POLY, (float(x), float(y)), False) >= 0 for x, y in pts])
DOTS = pts[inside]
_d0 = np.linalg.norm(DOTS - ORIGIN, axis=1)
DOT_T = 14.6 + 1.1 * _d0 / _d0.max()
DOT_RED = np.where(_d0 < 160, 15.5 + 0.6 * _d0 / 160, 1e9)
for a in ARCS:
    d = np.linalg.norm(DOTS - a['c'], axis=1)
    DOT_RED = np.minimum(DOT_RED, np.where(d < 190, a['t1'] + 0.9 * d / 190, 1e9))

# Wireframe layouts (inner box coordinates). p=0 desktop, p=1 mobile.
DW, DH, MW, MH, BAR = 980, 580, 360, 640, 44


def wire_layout(iw, mobile):
    L = {}
    if not mobile:
        L['logo'] = (20, 18, 90, 22)
        for i in range(3):
            L[f'nav{i}'] = (iw - 300 + i * 95, 22, 70, 14)
        for i, w in enumerate((380, 330, 250)):
            L[f'h{i}'] = (40, 86 + i * 46, w, 30)
        L['cta'] = (40, 238, 150, 44)
        for i in range(4):
            L[f'av{i}'] = (iw - 440 + i * 24, 14, 30, 30)
        L['img'] = (iw / 2 + 20, 78, iw / 2 - 60, 210)
        cw = (iw - 80 - 40) / 3
        for i in range(3):
            L[f'c{i}'] = (40 + i * (cw + 20), 320, cw, 190)
    else:
        L['logo'] = (16, 16, 70, 20)
        for i in range(3):
            L[f'nav{i}'] = (iw - 42, 16 + i * 8, 26, 4)
        for i, w in enumerate((iw - 32, iw - 70, iw - 120)):
            L[f'h{i}'] = (16, 66 + i * 32, w, 22)
        L['cta'] = (16, 170, 130, 36)
        for i in range(4):
            L[f'av{i}'] = (iw - 124 + i * 16, 14, 24, 24)
        L['img'] = (16, 222, iw - 32, 140)
        for i in range(3):
            L[f'c{i}'] = (16, 378 + i * 200, iw - 32, 184)
    return L


LD, LM = wire_layout(DW - 24, False), wire_layout(MW - 24, True)
WIRE_KEYS = list(LD.keys())

steam = [Path([(CUP[0] - 50 + i * 50, -110), (CUP[0] - 30 + i * 50, -170), (CUP[0] - 60 + i * 50, -230),
               (CUP[0] - 35 + i * 50, -300)], seed=700 + i) for i in range(3)]


# ---------------------------------------------------------------- timing
def wire_p(t):
    return ease(seg(t, 11.0, 12.6))


def frame_w(t):
    p = wire_p(t)
    return lerp(DW, MW, p), lerp(DH, MH, p)


def camera_main(t):
    keys = [
        (0.0, -300, -310, 1.6),
        (4.0, -300, -310, 1.6),
        (7.0, 1250, -20, 0.47),
        (8.5, 1250, -20, 0.47),
        (10.1, 5000, 10, 1.0),
        (13.3, 5000, 10, 1.0),
        (13.9, 4760, 20, 0.92),
        (14.3, 4760, 20, 0.92),
        (15.8, 5842, 110, 0.52),
        (40.0, 5842, 110, 0.52),
    ]
    for (t0, x0, y0, z0), (t1, x1, y1, z1) in zip(keys, keys[1:]):
        if t <= t1:
            p = ease(seg(t, t0, t1))
            return lerp(x0, x1, p), lerp(y0, y1, p), math.exp(lerp(math.log(z0), math.log(z1), p))
    return keys[-1][1:]


DESK_KEYS = [
    (0.0, -640, -170, 0.62),
    (1.0, -640, -170, 0.62),
    (2.0, -1380, -170, 0.88),
    (4.15, -1380, -170, 0.88),
    (4.75, -300, -260, 0.62),
    (4.95, -300, -260, 0.62),
    (6.5, -300, -310, 1.6),
]


def camera(t):
    if t >= T0:
        return camera_main(t - T0)
    for (t0, x0, y0, z0), (t1, x1, y1, z1) in zip(DESK_KEYS, DESK_KEYS[1:]):
        if t <= t1:
            p = ease(seg(t, t0, t1))
            return lerp(x0, x1, p), lerp(y0, y1, p), math.exp(lerp(math.log(z0), math.log(z1), p))
    return DESK_KEYS[-1][1:]


def w2s(pt, cam):
    cx, cy, z = cam
    return np.array([(pt[0] - cx) * z + W / 2, (pt[1] - cy) * z + H / 2])


def handle_pt(t):
    w, h = frame_w(t)
    return (FRAME_L + w, FRAME_T + h / 2)


def cursor(t, cam):
    """Screen position of the cursor, and whether it is pressing."""
    st = [s for s in stickies if s['s1']]
    st.sort(key=lambda s: s['idx'])
    keys = [(0.0, ('s', (1500, 640)))]
    for s in st:
        keys.append((s['t0'] - 0.12, ('w', (s['x'] + 18, s['y'] + 14))))
        keys.append((s['t0'] + 0.08, ('w', (s['x'] + 18, s['y'] + 14))))
    keys += [
        (3.95, ('s', (1520, 600))),
        (5.6, ('s', (1450, 560))),
        (6.2, ('w', EMO[0])),
        (8.2, ('f', lambda tt: emo.at(seg(tt, 6.2, 8.2)))),
        (8.4, ('w', link1.p[0])),
        (10.0, ('f', lambda tt: link1.at(ease(seg(tt, 8.4, 10.0))))),
        (10.35, ('w', (FRAME_L + 120, FRAME_T + 160))),
        (10.6, ('w', (FRAME_L + 700, FRAME_T + 200))),
        (10.95, ('f', lambda tt: handle_pt(tt))),
        (12.75, ('f', lambda tt: handle_pt(tt))),
        (13.5, ('w', (5000, 200))),
        (14.05, ('w', (CTA_PT[0], CTA_PT[1]))),
        (14.25, ('w', (CTA_PT[0], CTA_PT[1]))),
        (15.6, ('s', (1540, 640))),
        (18.6, ('w', link2.p[0])),
        (20.0, ('f', lambda tt: link2.at(ease(seg(tt, 18.6, 20.0))))),
        (20.25, ('w', (CUP[0] + 10, CUP[1] - 10))),
        (21.5, ('w', (CUP[0] + 30, CUP[1] - 30))),
        (24.0, ('w', (CUP[0] + 60, CUP[1] - 60))),
    ]

    def pos(k, tt):
        kind, v = k
        if kind == 's':
            return np.array(v, float)
        if kind == 'w':
            return w2s(v, cam)
        return w2s(v(tt), cam)

    for (t0, k0), (t1, k1) in zip(keys, keys[1:]):
        if t <= t1:
            if k1[0] == 'f':
                return pos(k1, t), (10.95 <= t <= 12.75)
            p = ease(seg(t, t0, t1))
            a, b = pos(k0, t), pos(k1, t)
            return a + (b - a) * p, False
    return pos(keys[-1][1], t), False


CTA_PT = (FRAME_L + 12 + 16 + 65, FRAME_T + BAR + 4 + 170 + 18)
CLICKS = sorted([s['t0'] for s in stickies if s['s1']] + [10.35, 10.6, 10.95, 14.15])


def pressing(t):
    clicks = CLICKS
    for c in clicks:
        if c - 0.05 <= t <= c + 0.1:
            return True
    return 10.95 <= t <= 12.75


# ---------------------------------------------------------------- drawing
def draw_window(ctx, t, boil):
    a = 1 - seg(t, 4.0, 5.0)
    if a <= 0:
        return
    x, y, w, h = S1_CENTER[0] - 360, S1_CENTER[1] - 230, 720, 470
    ctx.save()
    rrect(ctx, x + 8, y + 10, w, h, 16)
    fill(ctx, INK, 0.12 * a)
    rrect(ctx, x, y, w, h, 16)
    fill(ctx, SHEET, a)
    # dot grid
    ctx.set_source_rgba(*INK, 0.16 * a)
    for gx in range(int(x) + 24, int(x + w), 24):
        for gy in range(int(y) + 64, int(y + h), 24):
            ctx.rectangle(gx, gy, 2, 2)
    ctx.fill()
    # toolbar
    ctx.save()
    rrect(ctx, x, y, w, h, 16)
    ctx.clip()
    ctx.rectangle(x, y, w, 44)
    fill(ctx, INK, a)
    ctx.restore()
    for i in range(4):
        ctx.rectangle(x + 18 + i * 34, y + 13, 18, 18)
        fill(ctx, BURG if i == 2 else WHITE, a)
    ctx.rectangle(x + w - 120, y + 16, 64, 12)
    fill(ctx, WHITE, 0.55 * a)
    ctx.rectangle(x + w - 44, y + 12, 26, 20)
    fill(ctx, BURG, a)
    rrect(ctx, x, y, w, h, 16)
    ctx.set_source_rgba(*INK, a)
    ctx.set_line_width(3)
    ctx.stroke()
    ctx.restore()


def draw_sticky(ctx, s, t, boil):
    p = seg(t, s['t0'], s['t0'] + 0.38)
    if p <= 0:
        return
    sc = back(p)
    ctx.save()
    ctx.translate(s['x'], s['y'])
    ctx.rotate(s['rot'])
    ctx.scale(sc, sc)
    col = {'w': WHITE, 'b': BURG, 'k': INK}[s['color']]
    ctx.rectangle(-S / 2 + 6, -S / 2 + 7, S, S)
    fill(ctx, INK, 0.14)
    ctx.rectangle(-S / 2, -S / 2, S, S)
    fill(ctx, col)
    ctx.rectangle(-S / 2, -S / 2, S, S)
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(3)
    ctx.stroke()
    lc = INK if s['color'] == 'w' else WHITE
    for j, ln in enumerate(s['lines']):
        f = seg(t, s['t0'] + 0.25 + j * 0.1, s['t0'] + 0.55 + j * 0.1)
        pencil(ctx, ln, boil, f, 3.0, lc, amp=1.2, double=False)
    ctx.restore()


def draw_map(ctx, t, boil):
    la = seg(t, 4.4, 5.4)
    for ln in lanes:
        pencil(ctx, ln, boil, la, 2.0, INK, amp=1.5, alpha=0.25, double=False)
    for k, hd in enumerate(headers):
        p = seg(t, hd['t0'], hd['t0'] + 0.4)
        if p <= 0:
            continue
        sc = back(p)
        ctx.save()
        ctx.translate(hd['x'], HEAD_Y)
        ctx.scale(sc, sc)
        rrect(ctx, -220, -32, 440, 64, 12)
        fill(ctx, INK)
        ctx.rectangle(-196, -9, [150, 120, 170, 110, 140, 160][k], 18)
        fill(ctx, WHITE)
        ctx.rectangle(150, -12, 46, 24)
        fill(ctx, BURG)
        ctx.restore()
    for i, ln in enumerate(head_links):
        f = seg(t, 5.4 + i * 0.22, 6.0 + i * 0.22)
        pencil(ctx, ln, boil, f, 4.0, INK, amp=3)
        if f >= 1:
            arrowhead(ctx, ln, boil, 4.0, INK, 26)
    f = seg(t, 6.2, 8.2)
    pencil(ctx, emo, boil, f, 7.0, BURG, amp=4)
    for i, pt in enumerate(EMO[1:-1]):
        if emo.s[np.argmin(np.linalg.norm(emo.p - np.array(pt), axis=1))] <= f * emo.L:
            ctx.arc(pt[0], pt[1], 13, 0, 2 * math.pi)
            fill(ctx, BURG)
    pencil(ctx, dip, boil, seg(t, 7.5, 8.3), 4.5, INK, amp=5)


def draw_wire(ctx, t, boil):
    w, h = frame_w(t)
    p = wire_p(t)
    x, y = FRAME_L, FRAME_T
    appear = seg(t, 9.6, 10.2)
    if appear <= 0:
        return
    # ghost of the desktop frame once dragging starts
    if t > 11.0:
        ghost = Path([(x, y), (x + DW, y), (x + DW, y + DH), (x, y + DH), (x, y)], seed=800, smooth=False)
        dense = Path(np.vstack([np.linspace(ghost.p[i], ghost.p[i + 1], 30) for i in range(4)]), 800, smooth=False)
        pencil(ctx, dense, boil, seg(t, 11.0, 11.6), 2.0, INK, amp=2, alpha=0.35 * (1 - seg(t, 13.3, 13.8)),
               double=False)
    ctx.save()
    sc = back(appear)
    ctx.translate(x + w / 2, y + h / 2)
    ctx.scale(sc, sc)
    ctx.translate(-(x + w / 2), -(y + h / 2))
    rrect(ctx, x + 10, y + 12, w, h, 18)
    fill(ctx, INK, 0.14)
    rrect(ctx, x, y, w, h, 18)
    fill(ctx, WHITE)
    ctx.save()
    rrect(ctx, x, y, w, h, 18)
    ctx.clip()
    ctx.rectangle(x, y, w, BAR)
    fill(ctx, INK)
    for i in range(3):
        ctx.rectangle(x + 18 + i * 22, y + 16, 12, 12)
        fill(ctx, BURG if i == 0 else WHITE)
    ix, iy = x + 12, y + BAR + 4
    for n, key in enumerate(WIRE_KEYS):
        a0 = 9.9 + n * 0.05
        if t < a0:
            continue
        pk = ease(seg(p, n * 0.025, 0.7 + n * 0.025))
        r = [lerp(LD[key][i], LM[key][i], pk) for i in range(4)]
        po = back(seg(t, a0, a0 + 0.3))
        rx, ry, rw, rh = ix + r[0], iy + r[1], r[2] * po, r[3]
        if key.startswith('h') or key == 'logo':
            ctx.rectangle(rx, ry, rw, rh)
            fill(ctx, INK)
        elif key.startswith('nav'):
            ctx.rectangle(rx, ry, rw, rh)
            fill(ctx, INK, 0.75)
        elif key.startswith('av'):
            ctx.arc(rx + r[2] / 2, ry + rh / 2, rh / 2 * po, 0, 2 * math.pi)
            fill(ctx, BURG if key == 'av1' else (INK if key == 'av3' else (0.85, 0.84, 0.82)))
            ctx.arc(rx + r[2] / 2, ry + rh / 2, rh / 2 * po, 0, 2 * math.pi)
            ctx.set_source_rgb(*WHITE)
            ctx.set_line_width(3)
            ctx.stroke()
        elif key == 'cta':
            rrect(ctx, rx, ry, rw, rh, rh / 2)
            fill(ctx, BURG)
        else:
            ctx.rectangle(rx, ry, rw, rh)
            fill(ctx, (0.9, 0.89, 0.87))
            ctx.rectangle(rx, ry, rw, rh)
            ctx.set_source_rgb(*INK)
            ctx.set_line_width(2.5)
            ctx.stroke()
            if key == 'img':
                ctx.move_to(rx, ry)
                ctx.line_to(rx + rw, ry + rh)
                ctx.move_to(rx + rw, ry)
                ctx.line_to(rx, ry + rh)
                ctx.set_line_width(2)
                ctx.stroke()
            else:
                ctx.arc(rx + 34, ry + 34, 20, 0, 2 * math.pi)
                fill(ctx, BURG if key == 'c1' else INK)
                ctx.rectangle(rx + 64, ry + 22, rw * 0.45, 10)
                fill(ctx, INK)
                ctx.rectangle(rx + 64, ry + 40, rw * 0.3, 7)
                fill(ctx, INK, 0.4)
                ctx.rectangle(rx + 14, ry + rh - 46, rw * 0.7, 9)
                fill(ctx, INK, 0.55)
                ctx.rectangle(rx + 14, ry + rh - 28, rw * 0.5, 9)
                fill(ctx, INK, 0.3)
    ctx.restore()
    rrect(ctx, x, y, w, h, 18)
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(4)
    ctx.stroke()
    # resize handle on the right edge
    if t > 10.6:
        hx, hy = x + w, y + h / 2
        on = 10.95 <= t <= 12.75
        rrect(ctx, hx - 7, hy - 30, 14, 60, 7)
        fill(ctx, BURG if on else WHITE)
        rrect(ctx, hx - 7, hy - 30, 14, 60, 7)
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(3)
        ctx.stroke()
    ctx.restore()
    # annotation once it is mobile
    f = seg(t, 12.5, 13.1)
    fo = 1 - seg(t, 13.3, 13.8)
    if f > 0 and fo > 0:
        ctx.push_group()
        arr = Path([(x + DW - 10, y - 50), (x + (DW + MW) / 2 + 40, y - 84), (x + MW + 40, y - 54)], seed=820)
        pencil(ctx, arr, boil, f, 4, BURG, amp=2.5)
        if f >= 1:
            arrowhead(ctx, arr, boil, 4, BURG, 26)
        text(ctx, 'web', x + DW - 40, y - 74, 46, BURG, alpha=f)
        text(ctx, 'mobile', x + MW + 70, y + 120, 64, BURG, alpha=seg(t, 12.8, 13.2))
        und = Path([(x + MW + 66, y + 140), (x + MW + 170, y + 136), (x + MW + 250, y + 142)], seed=830, n=6)
        pencil(ctx, und, boil, seg(t, 13.0, 13.4), 4, BURG, amp=1.5)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(fo)


def draw_opart(ctx, t, cx, cy):
    p = back(seg(t, ripples_t + 0.05, ripples_t + 0.7), 1.3)
    if p <= 0:
        return
    rx, ry = 560 * p, 250 * p
    period = 34
    shift = (t - ripples_t) * 60
    for i in range(7):
        k = 1 - i / 7
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(rx * k, ry * k)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        ctx.save()
        ctx.clip()
        ctx.set_source_rgb(*PAPER)
        ctx.paint()
        off = (shift * (1 if i % 2 else -1)) % (2 * period)
        x0 = cx - rx - 2 * period + off
        ctx.set_source_rgb(*INK)
        xx = x0 + (period if i % 2 else 0)
        while xx < cx + rx:
            ctx.rectangle(xx, cy - ry, period, 2 * ry)
            xx += 2 * period
        ctx.fill()
        ctx.restore()


def cup_shape(ctx, cx, cy):
    ctx.new_path()
    ctx.move_to(cx - 125, cy - 120)
    ctx.line_to(cx + 125, cy - 120)
    ctx.line_to(cx + 108, cy + 110)
    ctx.arc(cx + 68, cy + 110, 40, 0, math.pi / 2)
    ctx.line_to(cx - 68, cy + 150)
    ctx.arc(cx - 68, cy + 110, 40, math.pi / 2, math.pi)
    ctx.close_path()


def draw_coffee(ctx, t, boil):
    cx, cy = CUP
    draw_opart(ctx, t, cx, cy + 70)
    q = seg(t, ripples_t, ripples_t + 0.5)
    sy = 1 - 0.1 * math.sin(q * math.pi * 2) * (1 - q) if 0 < q < 1 else 1
    ctx.save()
    ctx.translate(cx, cy + 190)
    ctx.scale(1 / math.sqrt(sy), sy)
    ctx.translate(-cx, -(cy + 190))
    # paper outline so the cup reads over the stripes
    ctx.save()
    ctx.translate(cx, cy + 186)
    ctx.scale(230, 46)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    fill(ctx, PAPER)
    ctx.arc(cx + 150, cy - 10, 78, 0, 2 * math.pi)
    fill(ctx, PAPER)
    cup_shape(ctx, cx, cy)
    ctx.set_source_rgb(*PAPER)
    ctx.set_line_width(28)
    ctx.stroke()
    # saucer
    ctx.save()
    ctx.translate(cx, cy + 186)
    ctx.scale(205, 32)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    fill(ctx, INK)
    # handle
    ctx.arc(cx + 140, cy - 10, 58, -1.4, 1.5)
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(30)
    ctx.stroke()
    cup_shape(ctx, cx, cy)
    fill(ctx, INK)
    ctx.save()
    cup_shape(ctx, cx, cy)
    ctx.clip()
    ctx.rectangle(cx - 140, cy - 10, 280, 58)
    fill(ctx, BURG)
    ctx.rectangle(cx - 88, cy - 90, 16, 180)
    fill(ctx, WHITE, 0.22)
    ctx.restore()
    # rim and coffee
    ctx.save()
    ctx.translate(cx, cy - 120)
    ctx.scale(125, 24)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    fill(ctx, SHEET)
    ctx.save()
    ctx.translate(cx, cy - 116)
    ctx.scale(106, 17)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    fill(ctx, COFFEE)
    ctx.restore()
    # steam
    for i, st in enumerate(steam):
        f = seg(t, ripples_t + 0.25 + i * 0.12, ripples_t + 1.0 + i * 0.12)
        pencil(ctx, st, boil, f, 5, INK, amp=6)
    # pixel sparkles (the logo's blocky flake, small)
    spots = [(-260, -180), (250, -230), (-320, 40), (330, 60), (-170, -320), (190, -360)]
    for i, (dx, dy) in enumerate(spots):
        p = seg(t, ripples_t + 0.15 + i * 0.07, ripples_t + 0.55 + i * 0.07)
        fade = 1 - seg(t, ripples_t + 1.55 + i * 0.05, ripples_t + 1.95 + i * 0.05)
        if p <= 0 or fade <= 0:
            continue
        sc = back(p) * fade
        ctx.save()
        ctx.translate(cx + dx, cy + dy)
        ctx.scale(sc, sc)
        u = 12
        for ox, oy in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)]:
            ctx.rectangle(ox * u - u / 2, oy * u - u / 2, u, u)
        fill(ctx, BURG if i % 2 else INK)
        ctx.restore()
    a = seg(t, ripples_t + 0.5, ripples_t + 0.9)
    if a > 0:
        text(ctx, 'caffeinated.', cx + 600, cy - 20, 66, BURG, alpha=a)
        text(ctx, 'keep going', cx + 630, cy + 50, 54, INK, alpha=seg(t, ripples_t + 0.8, ripples_t + 1.2))
        k = Path([(cx + 870, cy + 34), (cx + 920, cy + 28), (cx + 970, cy + 36)], seed=900, n=6)
        pencil(ctx, k, boil, seg(t, ripples_t + 1.1, ripples_t + 1.4), 4, INK, amp=1.5)
        if t > ripples_t + 1.4:
            arrowhead(ctx, k, boil, 4, INK, 20)


def draw_cursor(ctx, t, cam):
    (x, y), _ = cursor(t, cam)
    press = pressing(t)
    pop = back(seg(t, 0.0, 0.35))
    if pop <= 0.01:
        return
    # click marks: three short strokes flicking out above the tip, like a hand-drawn "click!"
    for c in CLICKS:
        q = seg(t, c - 0.02, c + 0.5)
        if 0 < q < 1:
            grow = ease_out(seg(q, 0, 0.22))
            shrink = ease(seg(q, 0.55, 1))
            for inner, outer in (((14, -20), (14, -60)), ((34, -10), (40, -34)), ((45, -1), (76, -9))):
                ix, iy = x + inner[0] * 1.05, y + inner[1] * 1.05
                ox_, oy_ = x + outer[0] * 1.05, y + outer[1] * 1.05
                ax, ay = lerp(ix, ox_, shrink), lerp(iy, oy_, shrink)
                bx, by_ = lerp(ix, ox_, grow), lerp(iy, oy_, grow)
                if math.hypot(bx - ax, by_ - ay) > 2:
                    ctx.move_to(ax, ay)
                    ctx.line_to(bx, by_)
            ctx.set_source_rgb(*INK)
            ctx.set_line_width(5.5)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
    s = (0.84 if press else 1.0) * pop
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s * 2.1, s * 2.1)
    ctx.move_to(0, 0)
    ctx.line_to(0, 26)
    ctx.line_to(7, 20)
    ctx.line_to(12, 31)
    ctx.line_to(17, 29)
    ctx.line_to(12, 18)
    ctx.line_to(21, 18)
    ctx.close_path()
    ctx.set_source_rgb(*WHITE)
    ctx.set_line_width(3.2)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke_preserve()
    fill(ctx, BURG)
    ctx.restore()


def draw_phone_bezel(ctx, t):
    a = ease_out(seg(t, 13.3, 13.85))
    if a <= 0:
        return
    x, y, w, h = PHONE
    g = 1.12 - 0.12 * a
    ctx.save()
    ctx.translate(PHONE_C[0], PHONE_C[1])
    ctx.scale(g, g)
    ctx.translate(-PHONE_C[0], -PHONE_C[1])
    rrect(ctx, x + 12, y + 14, w, h, 62)
    fill(ctx, INK, 0.14 * a)
    rrect(ctx, x, y, w, h, 62)
    fill(ctx, INK, a)
    rrect(ctx, x + w / 2 - 50, y + 20, 100, 22, 11)
    fill(ctx, (0.25, 0.24, 0.23), a)
    rrect(ctx, x + w / 2 - 70, y + h - 30, 140, 8, 4)
    fill(ctx, (0.45, 0.44, 0.42), a)
    ctx.restore()


def phone_shrink(t):
    return 1 - 0.965 * ease(seg(t, 14.35, 15.35))


def draw_us(ctx, t, boil):
    if t < 14.5:
        return
    fade = 1.0
    side = 18
    up = np.clip((t - DOT_T) / 0.35, 0, 1)
    sc = np.where(up > 0, [back(u) for u in up], 0) * side
    red = t >= DOT_RED
    for col, mask in ((INK, ~red), (BURG, red)):
        idx = np.nonzero(mask & (sc > 0))[0]
        for i in idx:
            x, y = DOTS[i]
            k = sc[i]
            ctx.rectangle(x - k / 2, y - k / 2, k, k)
        ctx.set_source_rgba(*col, (0.82 if col is INK else 1) * fade)
        ctx.fill()
    for a in ARCS:
        f = seg(t, a['t0'], a['t1'])
        if f <= 0:
            continue
        pencil(ctx, a['path'], boil, ease_out(f), 4, BURG, amp=4,
               alpha=fade * (1 - 0.6 * seg(t, a['t1'], a['t1'] + 0.7)))
        q = seg(t, a['t1'], a['t1'] + 0.5)
        if q > 0:
            x, y = a['c']
            ctx.arc(x, y, 20 + 90 * ease_out(q), 0, 2 * math.pi)
            ctx.set_source_rgba(*BURG, (1 - q) * fade)
            ctx.set_line_width(6)
            ctx.stroke()
            k = 44 * back(seg(t, a['t1'], a['t1'] + 0.3))
            ctx.rectangle(x - k / 2, y - k / 2, k, k)
            fill(ctx, BURG, fade)
            ctx.rectangle(x - k / 5, y - k / 5, k / 2.5, k / 2.5)
            fill(ctx, WHITE, fade)
    if t > 15.2:
        k = 60 * back(seg(t, 15.2, 15.5))
        ox, oy = ORIGIN
        rrect(ctx, ox - k * 0.32, oy - k / 2, k * 0.64, k, k * 0.14)
        fill(ctx, INK, fade)
        ctx.rectangle(ox - k * 0.22, oy - k * 0.36, k * 0.44, k * 0.6)
        fill(ctx, BURG, fade)


# ---- the desk (opening, before T0)
COASTER = (-1450, 122)
LAMP_X = 420


def mug_shape(ctx, cx, by):
    ctx.new_path()
    ctx.move_to(cx - 85, by - 190)
    ctx.line_to(cx + 85, by - 190)
    ctx.line_to(cx + 75, by - 28)
    ctx.arc(cx + 47, by - 28, 28, 0, math.pi / 2)
    ctx.line_to(cx - 47, by)
    ctx.arc(cx - 47, by - 28, 28, math.pi / 2, math.pi)
    ctx.close_path()


def ellipse(ctx, cx, cy, rx, ry, rot=0.0):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(rot)
    ctx.scale(rx, ry)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()


GRAIN_RINGS = [Path([(COASTER[0] + 8 + rx * math.cos(a), COASTER[1] + 2 + rx * 0.26 * math.sin(a))
                     for a in np.linspace(0, 2 * math.pi, 16)], seed=1200 + i) for i, rx in enumerate((112, 76, 40))]
WALL_STICKY = [(-1620, -640, WHITE, -0.06), (-1470, -660, BURG, 0.05), (-1320, -630, WHITE, 0.03)]
WALL_LINES = [[Path([(-38, -24 + j * 22), (0, -22 + j * 22), (30 - 12 * j, -24 + j * 22)], seed=1300 + i * 5 + j, n=6)
               for j in range(3)] for i in range(3)]
MUG_STEAM = [Path([(-30 + i * 34, -205), (-12 + i * 34, -260), (-38 + i * 34, -320), (-16 + i * 34, -385)],
                  seed=1400 + i) for i in range(3)]
SWOOSH = [Path([(-120, -230), (-150, -205), (-140, -170)], seed=1450, n=8),
          Path([(118, -232), (150, -210), (142, -178)], seed=1451, n=8)]


def draw_desk_back(ctx, t, boil):
    # wall, desk top and front, laptop, lamp, coaster: everything behind the mug
    ctx.rectangle(-5000, -30, 10000, 360)
    fill(ctx, DESK)
    ctx.rectangle(-5000, 330, 10000, 1400)
    fill(ctx, INK)
    edge = Path([(-5000, -30), (5000, -30)], seed=1500, n=4)
    pencil(ctx, Path(np.linspace((-5000, -30), (5000, -30), 120), 1500, smooth=False), boil, 1, 3, INK, amp=2,
           double=False)
    for i, (x, y, col, rot) in enumerate(WALL_STICKY):
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(rot)
        ctx.rectangle(-60 + 5, -60 + 6, 120, 120)
        fill(ctx, INK, 0.12)
        ctx.rectangle(-60, -60, 120, 120)
        fill(ctx, col)
        ctx.rectangle(-60, -60, 120, 120)
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(3)
        ctx.stroke()
        ctx.rectangle(-8, -72, 16, 16)
        fill(ctx, INK if col is BURG else BURG)
        for ln in WALL_LINES[i]:
            pencil(ctx, ln, boil, 1, 3, WHITE if col is BURG else INK, amp=1, double=False)
        ctx.restore()
    # lamp
    ellipse(ctx, LAMP_X, 30, 110, 24)
    fill(ctx, INK)
    ctx.move_to(LAMP_X, 20)
    ctx.line_to(LAMP_X + 90, -380)
    ctx.line_to(LAMP_X + 300, -470)
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(22)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()
    ctx.arc(LAMP_X + 90, -380, 22, 0, 2 * math.pi)
    fill(ctx, INK)
    ctx.save()
    ctx.translate(LAMP_X + 300, -470)
    ctx.rotate(-0.35)
    ctx.move_to(-70, -40)
    ctx.line_to(70, -40)
    ctx.line_to(120, 70)
    ctx.line_to(-120, 70)
    ctx.close_path()
    fill(ctx, BURG)
    ctx.restore()
    # laptop: lid (the screen is the design window, drawn afterwards) and base
    ellipse(ctx, -300, 30, 600, 26)
    fill(ctx, INK, 0.12)
    rrect(ctx, -704, -590, 808, 552, 26)
    fill(ctx, INK)
    ctx.move_to(-770, -40)
    ctx.line_to(170, -40)
    ctx.line_to(250, 22)
    ctx.line_to(-850, 22)
    ctx.close_path()
    fill(ctx, (0.24, 0.23, 0.22))
    ctx.rectangle(-850, 14, 1100, 10)
    fill(ctx, INK)
    rrect(ctx, -380, -40, 160, 12, 6)
    fill(ctx, INK)
    # coaster
    cx, cy = COASTER
    ellipse(ctx, cx, cy + 16, 152, 40)
    fill(ctx, INK)
    ellipse(ctx, cx, cy, 152, 40)
    fill(ctx, WOOD)
    for r in GRAIN_RINGS:
        pencil(ctx, r, boil, 1, 2.2, INK, amp=1.2, alpha=0.45, double=False)
    ellipse(ctx, cx, cy, 152, 40)
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(4)
    ctx.stroke()


def mug_motion(t):
    # offset of the mug from its resting spot, its tilt, and the coffee's slosh angle
    a = ease_out(seg(t, 1.5, 2.6))
    b = ease(seg(t, 2.6, 3.0))
    ox = lerp(lerp(640, 40, a), 0, b)
    oy = lerp(lerp(-780, -90, a), 0, b)
    tilt = -0.07 * (1 - seg(t, 2.5, 2.95))
    if t < 3.0:
        slosh = 0.16 * (1 - seg(t, 2.6, 3.0)) * math.sin(t * 9)
    else:
        u = t - 3.0
        slosh = 0.32 * math.exp(-u * 3.2) * math.sin(u * 15)
    return ox, oy, tilt, slosh


def draw_hand(ctx, hx, hy):
    # a sleeve coming in from the top right, a burgundy cuff, and a fist around the handle
    ctx.move_to(hx + 60, hy - 60)
    ctx.line_to(hx + 600, hy - 760)
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(124)
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    ctx.stroke()
    ctx.move_to(hx + 52, hy - 50)
    ctx.line_to(hx + 92, hy - 102)
    ctx.set_source_rgb(*BURG)
    ctx.set_line_width(130)
    ctx.stroke()
    ctx.save()
    ctx.translate(hx + 6, hy - 4)
    ctx.rotate(-0.55)
    rrect(ctx, -58, -46, 116, 92, 34)
    fill(ctx, WHITE)
    rrect(ctx, -58, -46, 116, 92, 34)
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(5)
    ctx.stroke()
    for j in range(3):
        ctx.move_to(-48, -18 + j * 20)
        ctx.line_to(-14, -18 + j * 20)
    ctx.set_line_width(4)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()
    rrect(ctx, -70, -60, 64, 34, 17)
    fill(ctx, WHITE)
    rrect(ctx, -70, -60, 64, 34, 17)
    ctx.set_line_width(5)
    ctx.stroke()
    ctx.restore()


def draw_desk_front(ctx, t, boil):
    ox, oy, tilt, slosh = mug_motion(t)
    cx, by = COASTER[0] + ox, COASTER[1] + oy
    if t < 1.5:
        return
    q = seg(t, 3.0, 3.35)
    sq = 1 - 0.07 * math.sin(q * math.pi) if 0 < q < 1 else 1
    ctx.save()
    ctx.translate(cx, by)
    ctx.rotate(tilt)
    ctx.scale(1 / math.sqrt(sq), sq)
    # handle, body, band, rim, coffee
    ctx.arc(98, -100, 46, -1.5, 1.5)
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(24)
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    ctx.stroke()
    mug_shape(ctx, 0, 0)
    fill(ctx, INK)
    ctx.save()
    mug_shape(ctx, 0, 0)
    ctx.clip()
    ctx.rectangle(-100, -112, 200, 44)
    fill(ctx, BURG)
    ctx.rectangle(-58, -170, 13, 140)
    fill(ctx, WHITE, 0.22)
    ctx.restore()
    ellipse(ctx, 0, -190, 85, 18)
    fill(ctx, SHEET)
    ctx.save()
    ellipse(ctx, 0, -187, 73, 13)
    ctx.clip()
    ctx.set_source_rgb(*COFFEE)
    ctx.paint()
    ellipse(ctx, slosh * 90, -190 - abs(slosh) * 20, 80, 12, slosh * 0.9)
    fill(ctx, (0.36, 0.17, 0.14))
    ctx.restore()
    ctx.restore()
    # slosh: two swoosh marks and a couple of drops
    sw = seg(t, 3.0, 3.25)
    fo = 1 - seg(t, 3.55, 3.9)
    if sw > 0 and fo > 0:
        ctx.save()
        ctx.translate(cx, by)
        for p in SWOOSH:
            pencil(ctx, p, boil, sw, 4, INK, amp=1.5, alpha=fo, double=False)
        ctx.restore()
    for i, (vx, vy) in enumerate(((-40, -520), (55, -600))):
        u = t - 3.02 - i * 0.04
        if 0 < u < 0.42:
            x = cx + vx * u * 0.6
            y = by - 196 + vy * u + 2600 * u * u
            ctx.arc(x, y, 9 - i * 2, 0, 2 * math.pi)
            fill(ctx, COFFEE)
    # steam once it is down
    for i, st in enumerate(MUG_STEAM):
        f = seg(t, 3.5 + i * 0.12, 4.3 + i * 0.12)
        if f > 0:
            ctx.save()
            ctx.translate(cx, by)
            pencil(ctx, st, boil, f, 4, INK, amp=5)
            ctx.restore()
    # the hand: carries the mug in, lets go, leaves
    hx, hy = cx + 104, by - 100
    if t > 3.35:
        a = ease(seg(t, 3.35, 4.1))
        hx, hy = hx + 640 * a, hy - 760 * a
    if t < 4.1:
        draw_hand(ctx, hx, hy)


def draw_scene(ctx, t):
    boil = int(t * FPS) // 4
    cam = camera(t)
    tm = t - T0
    ctx.set_source_rgb(*PAPER)
    ctx.paint()
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.scale(cam[2], cam[2])
    ctx.translate(-cam[0], -cam[1])
    desk_a = 1 - seg(tm, 4.0, 5.0)
    if desk_a > 0:
        ctx.push_group()
        draw_desk_back(ctx, t, boil)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(desk_a)
    draw_window(ctx, tm, boil)
    if desk_a > 0 and t < T0:
        draw_desk_front(ctx, t, boil)
    draw_map(ctx, tm, boil)
    for st in stickies:
        draw_sticky(ctx, st, tm, boil)
    f1 = ease(seg(tm, 8.4, 10.0))
    pencil(ctx, link1, boil, f1, 4.5, INK, amp=3)
    if f1 >= 1:
        arrowhead(ctx, link1, boil, 4.5, INK, 30)
    draw_us(ctx, tm, boil)
    ps = phone_shrink(tm)
    if ps > 0.04 and tm < 15.4:
        ctx.save()
        ctx.translate(PHONE_C[0], PHONE_C[1])
        ctx.scale(ps, ps)
        ctx.translate(-PHONE_C[0], -PHONE_C[1])
        draw_phone_bezel(ctx, tm)
        draw_wire(ctx, tm, boil)
        ctx.restore()
    ctx.restore()
    if tm >= 0:
        draw_cursor(ctx, tm, cam)


# ---------------------------------------------------------------- grain
def make_grain():
    g = np.random.default_rng(11)
    layers = []
    for v in range(4):
        n = g.normal(0, 5, (H, W)).astype(np.float32)
        pos = np.clip(n, 0, 255).astype(np.uint8)
        neg = np.clip(-n, 0, 255).astype(np.uint8)
        layers.append((cv2.merge([pos] * 3), cv2.merge([neg] * 3)))
    # static speckles: warm brown flecks everywhere, light flecks that show on ink
    dark = np.zeros((H, W, 3), np.uint8)
    light = np.zeros((H, W, 3), np.uint8)
    for _ in range(900):
        x, y = g.integers(0, W), g.integers(0, H)
        r = g.choice([1, 1, 1, 2])
        cv2.circle(dark, (int(x), int(y)), int(r), (30, 45, 60), -1, cv2.LINE_AA)
    for _ in range(5000):
        x, y = g.integers(0, W), g.integers(0, H)
        cv2.circle(light, (int(x), int(y)), int(g.choice([1, 1, 2])), (48, 48, 48), -1, cv2.LINE_AA)
    return layers, dark, light


GRAIN = None


def render(t, surf, ctx):
    global GRAIN
    if GRAIN is None:
        GRAIN = make_grain()
    layers, dark, light = GRAIN
    ctx.save()
    draw_scene(ctx, t)
    ctx.restore()
    surf.flush()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4)
    img = cv2.cvtColor(a, cv2.COLOR_BGRA2RGB)
    pos, neg = layers[(int(t * FPS) // 3) % 4]
    img = cv2.subtract(cv2.add(img, pos), neg)
    img = cv2.subtract(img, dark)
    lum = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    mask = (lum < 110).astype(np.uint8)
    img = cv2.add(img, light, mask=mask, dst=img.copy())
    return img


def main():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    if sys.argv[1] == 'still':
        t = float(sys.argv[2])
        cv2.imwrite(sys.argv[3], cv2.cvtColor(render(t, surf, ctx), cv2.COLOR_RGB2BGR))
        return
    out = sys.argv[2]
    tmp = out.replace('.mp4', '.part.mp4')
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '17',
                           '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    first = render(0.0, surf, ctx).copy()
    fade0 = DUR - 0.8
    for i in range(N):
        t = i / FPS
        img = render(t, surf, ctx)
        if t > fade0:
            k = ease((t - fade0) / 0.8)
            img = cv2.addWeighted(img, 1 - k, first, k, 0)
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() == 0:
        import os
        os.replace(tmp, out)


if __name__ == '__main__':
    main()

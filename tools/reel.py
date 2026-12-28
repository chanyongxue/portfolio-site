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

W, H, FPS, DUR = 1920, 800, 30, 18.0
N = int(DUR * FPS)
PAPER = (0.937, 0.933, 0.913)
SHEET = (0.972, 0.969, 0.955)
INK = (0.102, 0.098, 0.094)
BURG = (0.478, 0.118, 0.173)
WHITE = (1, 1, 1)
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
link2 = Path([(5520, 420), (5800, 470), (6050, 320), (5950, 230), (5870, 360), (6200, 420), (6550, 260),
              (6900, 150)], seed=610)
scrib = Path([(-1250, -140), (-980, -170), (-1040, -40), (-1110, -110), (-860, -150), (-700, -120)], seed=620)

CUP = (7300, 40)
ripples_t = 15.05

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


def camera(t):
    keys = [
        (0.0, -300, -310, 1.22),
        (4.0, -300, -310, 1.22),
        (7.0, 1250, -20, 0.47),
        (8.5, 1250, -20, 0.47),
        (10.1, 5000, 10, 1.0),
        (13.3, 5000, 10, 1.0),
        (14.7, 7440, 10, 1.12),
        (18.0, 7440, 10, 1.12),
    ]
    for (t0, x0, y0, z0), (t1, x1, y1, z1) in zip(keys, keys[1:]):
        if t <= t1:
            p = ease(seg(t, t0, t1))
            return lerp(x0, x1, p), lerp(y0, y1, p), math.exp(lerp(math.log(z0), math.log(z1), p))
    return keys[-1][1:]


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
        (13.3, ('w', (5520, 420))),
        (14.7, ('f', lambda tt: link2.at(ease(seg(tt, 13.3, 14.7))))),
        (15.0, ('w', (CUP[0] + 10, CUP[1] - 10))),
        (16.2, ('w', (CUP[0] + 30, CUP[1] - 30))),
        (18.0, ('w', (CUP[0] + 60, CUP[1] - 60))),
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


def pressing(t):
    clicks = [s['t0'] for s in stickies if s['s1']] + [10.35, 10.6, ripples_t]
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
        pencil(ctx, dense, boil, seg(t, 11.0, 11.6), 2.0, INK, amp=2, alpha=0.35, double=False)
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
                ctx.rectangle(rx + 14, ry + rh - 46, rw * 0.6, 12)
                fill(ctx, INK)
                ctx.rectangle(rx + 14, ry + rh - 26, rw * 0.4, 8)
                fill(ctx, INK, 0.4)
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
    if f > 0:
        arr = Path([(x + DW - 10, y - 50), (x + (DW + MW) / 2 + 40, y - 84), (x + MW + 40, y - 54)], seed=820)
        pencil(ctx, arr, boil, f, 4, BURG, amp=2.5)
        if f >= 1:
            arrowhead(ctx, arr, boil, 4, BURG, 26)
        text(ctx, 'web', x + DW - 40, y - 74, 46, BURG, alpha=f)
        text(ctx, 'mobile', x + MW + 70, y + 120, 64, BURG, alpha=seg(t, 12.8, 13.2))
        und = Path([(x + MW + 66, y + 140), (x + MW + 170, y + 136), (x + MW + 250, y + 142)], seed=830, n=6)
        pencil(ctx, und, boil, seg(t, 13.0, 13.4), 4, BURG, amp=1.5)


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
        fade = 1 - seg(t, 16.6 + i * 0.05, 17.0 + i * 0.05)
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
    # ripples on the coffee tap
    for i in range(2):
        q = seg(t, ripples_t + i * 0.12, ripples_t + 0.55 + i * 0.12)
        if 0 < q < 1:
            ctx.arc(x, y, 8 + 70 * ease_out(q), 0, 2 * math.pi)
            ctx.set_source_rgba(*BURG, 1 - q)
            ctx.set_line_width(4)
            ctx.stroke()
    s = 0.86 if press else 1.0
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s * 1.25, s * 1.25)
    ctx.move_to(0, 0)
    ctx.line_to(0, 26)
    ctx.line_to(7, 20)
    ctx.line_to(12, 31)
    ctx.line_to(17, 29)
    ctx.line_to(12, 18)
    ctx.line_to(21, 18)
    ctx.close_path()
    ctx.set_source_rgb(*WHITE)
    ctx.set_line_width(4)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke_preserve()
    fill(ctx, BURG)
    ctx.restore()
    tx, ty = x + 26, y + 34
    ctx.select_font_face('Golos Text', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(18)
    tw = ctx.text_extents('Courtney')[4]
    rrect(ctx, tx, ty, tw + 22, 30, 15)
    fill(ctx, BURG)
    text(ctx, 'Courtney', tx + 11, ty + 21, 18, WHITE, face='Golos Text', weight=cairo.FONT_WEIGHT_BOLD)


def draw_scene(ctx, t):
    boil = int(t * FPS) // 4
    cam = camera(t)
    ctx.set_source_rgb(*PAPER)
    ctx.paint()
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.scale(cam[2], cam[2])
    ctx.translate(-cam[0], -cam[1])
    pencil(ctx, scrib, boil, 1, 2.4, INK, amp=3)
    draw_window(ctx, t, boil)
    draw_map(ctx, t, boil)
    for s in stickies:
        draw_sticky(ctx, s, t, boil)
    f1 = ease(seg(t, 8.4, 10.0))
    pencil(ctx, link1, boil, f1, 4.5, INK, amp=3)
    if f1 >= 1:
        arrowhead(ctx, link1, boil, 4.5, INK, 30)
    draw_wire(ctx, t, boil)
    f2 = ease(seg(t, 13.3, 14.7))
    pencil(ctx, link2, boil, f2, 4.5, INK, amp=3)
    if f2 >= 1:
        arrowhead(ctx, link2, boil, 4.5, INK, 30)
    draw_coffee(ctx, t, boil)
    ctx.restore()
    draw_cursor(ctx, t, cam)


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

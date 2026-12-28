"""Homepage reel, v3: real Next Gen Profile features wedged into a browser window ->
responsive reflow at real breakpoints -> phone -> Publish -> nationwide rollout. Loops.

Usage: python3 reel3.py still T out.png | python3 reel3.py video out.mp4
"""
import math
import os
import subprocess
import sys

import cairocffi as cairo
import cv2
import numpy as np

from reel import (PAPER, INK, BURG, WHITE, US, Path, clamp, ease_out, fill, lerp, make_grain, pencil, rrect, seg)
from reel import back as _back

W, H, FPS, DUR = 1920, 800, 30, 11.3
N = int(DUR * FPS)


def ease(x):  # quint in-out: snappy
    x = clamp(x)
    return 16 * x ** 5 if x < 0.5 else 1 - (-2 * x + 2) ** 5 / 2


def back(x, s=2.4):
    return _back(x, s)


# ---------------------------------------------------------------- real screen crops
SRC = '/home/claude/portfolio-site/public/images/work/next-gen-profile/next-gen-profile.webp'
CROPS = {
    'logo': (0, 0, 460, 100), 'navr': (1580, 0, 820, 100), 'side': (0, 130, 440, 430), 'rail': (0, 130, 110, 430),
    'header': (500, 160, 1860, 270), 'hdrm': (500, 160, 760, 270), 'act': (500, 505, 1190, 830),
    'comm': (1740, 505, 620, 485), 'cert': (1740, 1020, 620, 380), 'port': (500, 1370, 1190, 210),
}
_src = cv2.imread(SRC)
SURF = {}
_keep = []
for k, (x, y, w, h) in CROPS.items():
    c = cv2.resize(_src[y:y + h, x:x + w], (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    bgra = np.ascontiguousarray(cv2.cvtColor(c, cv2.COLOR_BGR2BGRA))
    buf = bytearray(bgra.tobytes())
    _keep.append(buf)
    SURF[k] = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, bgra.shape[1], bgra.shape[0],
                                                 bgra.shape[1] * 4)


def draw_img(ctx, key, x, y, w, h, alpha=1.0, radius=0.0):
    s = SURF[key]
    ctx.save()
    if radius:
        rrect(ctx, x, y, w, h, radius)
    else:
        ctx.rectangle(x, y, w, h)
    ctx.clip()
    ctx.translate(x, y)
    ctx.scale(w / s.get_width(), h / s.get_height())
    ctx.set_source_surface(s, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alpha)
    ctx.restore()


# ---------------------------------------------------------------- layouts (screenshot px)
S0 = 0.448                    # world units per screenshot px
FL, DW, MW, BAR = -550, 1100, 400, 40


def lay(kind):
    if kind == 'd':
        L = {k: (CROPS[k][0], CROPS[k][1], CROPS[k][2], CROPS[k][3], 1) for k in CROPS}
        L['rail'] = (0, 130, 110, 430, 0)
        L['hdrm'] = (500, 160, 760, 270, 0)
        return 2400, L
    if kind == 't':
        return 1700, {
            'logo': (0, 0, 460, 100, 1), 'navr': (880, 0, 820, 100, 1), 'side': (0, 130, 440, 430, 0),
            'rail': (0, 130, 110, 430, 1), 'header': (150, 150, 1520, 221, 1), 'hdrm': (150, 150, 622, 221, 0),
            'comm': (150, 410, 740, 579, 1), 'cert': (930, 410, 740, 454, 1), 'act': (150, 1030, 1520, 1060, 1),
            'port': (150, 2110, 1520, 268, 1)}
    return 860, {
        'logo': (20, 10, 370, 80, 1), 'navr': (430, 15, 410, 50, 1), 'side': (0, 130, 440, 430, 0),
        'rail': (0, 130, 110, 430, 0), 'header': (30, 130, 800, 116, 0), 'hdrm': (30, 130, 800, 284, 1),
        'comm': (30, 450, 800, 626, 1), 'cert': (30, 1100, 800, 490, 1), 'act': (30, 1620, 800, 558, 1),
        'port': (30, 2200, 800, 141, 1)}


LAYS = {k: lay(k) for k in 'dtm'}
ORDER = ['logo', 'navr', 'side', 'rail', 'header', 'hdrm', 'comm', 'cert', 'act', 'port']

# ---------------------------------------------------------------- timeline
WEDGES = [  # feature, entry offset from its slot (world), pick-up time
    ('header', (0, -430), 0.45), ('act', (-760, 120), 1.1), ('comm', (760, -60), 1.75),
    ('cert', (760, 180), 2.4), ('port', (0, 420), 3.05)]
DRAG = 0.42
T_GRAB, T_DRAG0, T_DRAG1 = 3.7, 3.8, 5.6
T_PHONE = 5.75
T_PUB = 6.5
T_SHRINK0, T_SHRINK1 = 6.65, 7.2
RIPPLE_T0 = 7.25
T_ARCS = 7.75


def width(t):
    return lerp(DW, MW, ease(seg(t, T_DRAG0, T_DRAG1)))


def _cross(wv):
    ts = np.linspace(T_DRAG0, T_DRAG1, 3000)
    return float(ts[np.argmin([abs(width(x) - wv) for x in ts])])


BP_T, BP_M = 851, 560
TC_T, TC_M = _cross(BP_T), _cross(BP_M)


def snap(t):
    return back(seg(t, TC_T, TC_T + 0.34)), back(seg(t, TC_M, TC_M + 0.34))


def frame_h(t):
    b1, b2 = snap(t)
    return lerp(lerp(700, 760, b1), 740, b2)


def rects(t):
    """World rects (x, y, w, h, alpha) of every element at time t, before wedge offsets."""
    w = width(t)
    h = frame_h(t)
    ix, iy = FL, -h / 2 + BAR
    iw_px = w / S0
    b1, b2 = snap(t)
    out = {}
    per = {}
    for kind in 'dtm':
        wd, L = LAYS[kind]
        k = iw_px / wd * S0
        per[kind] = {e: (ix + v[0] * k, iy + v[1] * k, v[2] * k, v[3] * k, v[4]) for e, v in L.items()}
    for e in ORDER:
        d, tt, m = per['d'][e], per['t'][e], per['m'][e]
        out[e] = tuple(lerp(lerp(d[i], tt[i], b1), m[i], b2) for i in range(5))
    return out


def wedge_state(t):
    """For each wedge feature: 'off', ('fly', progress) or ('in', q since landing)."""
    st = {}
    for e, off, ta in WEDGES:
        tb = ta + DRAG
        if t < ta:
            st[e] = None
        elif t < tb:
            st[e] = ('fly', (t - ta) / DRAG)
        else:
            st[e] = ('in', t - tb)
    return st


def pushes(t, R):
    """Neighbours get shoved away from each feature as it wedges in, then spring back."""
    off = {e: np.zeros(2) for e in ORDER}
    for e, _, ta in WEDGES:
        q = (t - ta - DRAG) / 0.38
        if not 0 <= q < 1:
            continue
        amp = 70 * math.sin(math.pi * q) * (1 - q) ** 0.6
        ex, ey, ew, eh, _ = R[e]
        c = np.array([ex + ew / 2, ey + eh / 2])
        for n in ORDER:
            if n == e:
                continue
            st = wedge_state(t).get(n)
            if n in dict((w[0], 1) for w in WEDGES) and (st is None or st[0] == 'fly'):
                continue
            nx, ny, nw, nh, _ = R[n]
            v = np.array([nx + nw / 2, ny + nh / 2]) - c
            d = np.linalg.norm(v) + 1e-6
            off[n] += v / d * amp / (1 + d / 500)
    return off


PHONE_C = (FL + MW / 2, 0)
PHONE = (FL - 24, -370 - 48, MW + 48, 740 + 96)
PUB = (FL + MW + 150, 0)  # Publish pill centre
# ---------------------------------------------------------------- map
def proj0(lon, lat):
    k = 2600 / (57.8 * 0.79)
    return ((lon + 124.8) * 0.79 * k, (49.4 - lat) * k)


SAC0 = np.array(proj0(-121.5, 38.6))
OFF = np.array(PHONE_C) - SAC0


def proj(lon, lat):
    return np.array(proj0(lon, lat)) + OFF


US_POLY = np.array([proj(*p) for p in US], np.float32)
ORIGIN = np.array(PHONE_C, float)
MAP_C = (OFF[0] + 1300, OFF[1] + 690)
CITIES = [(-122.3, 47.6), (-118.2, 34.05), (-112.1, 33.4), (-111.9, 40.8), (-104.99, 39.7), (-96.8, 32.8),
          (-95.4, 29.8), (-94.6, 39.1), (-93.3, 44.98), (-90.2, 38.6), (-87.6, 41.9), (-86.8, 36.2),
          (-84.4, 33.7), (-80.8, 35.2), (-80.2, 25.8), (-77.0, 38.9), (-74.0, 40.7), (-71.06, 42.36)]
CITY_PTS = sorted([proj(*c) for c in CITIES], key=lambda c: np.linalg.norm(c - ORIGIN))
ARCS = []
for i, c in enumerate(CITY_PTS):
    d = np.linalg.norm(c - ORIGIN)
    mid = (ORIGIN + c) / 2 + np.array([0, -0.2 * d])
    t0 = T_ARCS + i * 0.09
    ARCS.append(dict(path=Path([ORIGIN, mid, c], seed=2000 + i, n=28), c=c, t0=t0, t1=t0 + 0.3 + d / 7000,
                     kind=i % 2))
gx, gy = np.meshgrid(np.arange(OFF[0], OFF[0] + 2600, 29), np.arange(OFF[1], OFF[1] + 1400, 29))
pts = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float32)
DOTS = pts[[cv2.pointPolygonTest(US_POLY, (float(x), float(y)), False) >= 0 for x, y in pts]]
_d0 = np.linalg.norm(DOTS - ORIGIN, axis=1)
RIPPLE_V = 3200.0
DOT_T = RIPPLE_T0 + _d0 / RIPPLE_V
DOT_RED = np.where(_d0 < 170, RIPPLE_T0 + 0.3 + 0.6 * _d0 / 170, 1e9)
for a in ARCS:
    d = np.linalg.norm(DOTS - a['c'], axis=1)
    DOT_RED = np.minimum(DOT_RED, np.where(d < 175, a['t1'] + 0.8 * d / 175, 1e9))
OUTLINE = Path(np.vstack([np.linspace(US_POLY[i], US_POLY[(i + 1) % len(US_POLY)], 8, endpoint=False)
                          for i in range(len(US_POLY))] + [US_POLY[:1]]), seed=2100, smooth=False)
FLAKE = ['#..#..#', '.#.#.#.', '..###..', '#######', '..###..', '.#.#.#.', '#..#..#']


def draw_icon(ctx, cx, cy, size, alpha):
    rrect(ctx, cx - size / 2, cy - size / 2, size, size, size * 0.24)
    fill(ctx, BURG, alpha)
    u = size * 0.09
    for r, row in enumerate(FLAKE):
        for c, ch in enumerate(row):
            if ch == '#':
                ctx.rectangle(cx + (c - 3.5) * u, cy + (r - 3.5) * u, u, u)
    fill(ctx, WHITE, alpha)


def draw_device(ctx, x, y, kind, s):
    if s <= 0.01:
        return
    ctx.save()
    ctx.translate(x, y - 62 * s)
    ctx.scale(s, s)
    if kind == 0:  # laptop
        rrect(ctx, -30, -22, 60, 38, 5)
        fill(ctx, INK)
        ctx.rectangle(-24, -16, 48, 26)
        fill(ctx, BURG)
        ctx.move_to(-38, 16)
        ctx.line_to(38, 16)
        ctx.line_to(42, 24)
        ctx.line_to(-42, 24)
        ctx.close_path()
        fill(ctx, INK)
    else:  # phone
        rrect(ctx, -15, -26, 30, 52, 7)
        fill(ctx, INK)
        rrect(ctx, -11, -20, 22, 40, 3)
        fill(ctx, BURG)
    ctx.restore()


def draw_map(ctx, t, boil):
    if t < RIPPLE_T0 - 0.05:
        return
    # ripple that builds the map
    q = (t - RIPPLE_T0)
    if 0 < q < 1.0:
        r = q * RIPPLE_V
        ctx.arc(ORIGIN[0], ORIGIN[1], r, 0, 2 * math.pi)
        ctx.set_source_rgba(*BURG, 0.7 * (1 - q))
        ctx.set_line_width(10)
        ctx.stroke()
    pencil(ctx, OUTLINE, boil, ease(seg(t, RIPPLE_T0 + 0.15, RIPPLE_T0 + 1.1)), 3.5, INK, amp=2.5, alpha=0.55)
    side = 17
    up = np.clip((t - DOT_T) / 0.3, 0, 1)
    red = t >= DOT_RED
    for col, mask, al in ((INK, ~red, 0.78), (BURG, red, 1.0)):
        for i in np.nonzero(mask & (up > 0))[0]:
            k = back(up[i]) * side
            x, y = DOTS[i]
            ctx.rectangle(x - k / 2, y - k / 2, k, k)
        fill(ctx, col, al)
    for a in ARCS:
        f = seg(t, a['t0'], a['t1'])
        if f <= 0:
            continue
        pos = ease(f)
        fade = 1 - 0.65 * seg(t, a['t1'], a['t1'] + 0.8)
        pencil(ctx, a['path'], boil, pos, 4.5, BURG, amp=3, alpha=fade)
        if f < 1:  # packet travelling along the arc
            px_, py_ = a['path'].at(pos)
            ctx.rectangle(px_ - 13, py_ - 13, 26, 26)
            fill(ctx, BURG)
            ctx.rectangle(px_ - 5, py_ - 5, 10, 10)
            fill(ctx, WHITE)
        else:
            x, y = a['c']
            q2 = seg(t, a['t1'], a['t1'] + 0.4)
            if q2 < 1:
                ctx.arc(x, y, 16 + 80 * ease_out(q2), 0, 2 * math.pi)
                ctx.set_source_rgba(*BURG, 1 - q2)
                ctx.set_line_width(6)
                ctx.stroke()
            k = 24 * back(seg(t, a['t1'], a['t1'] + 0.3))
            ctx.rectangle(x - k / 2, y - k / 2, k, k)
            fill(ctx, BURG)
            ctx.rectangle(x - k / 5, y - k / 5, k / 2.5, k / 2.5)
            fill(ctx, WHITE)
            draw_device(ctx, x, y, a['kind'], back(seg(t, a['t1'] + 0.08, a['t1'] + 0.45)))


# ---------------------------------------------------------------- camera, cursor


# ---------------------------------------------------------------- frame, features, phone
def phone_amt(t):
    return ease_out(seg(t, T_PHONE, T_PHONE + 0.45))


def feature_rect(e, t, R, off):
    """Where a feature is drawn: flying in from outside, or in its slot (plus shove)."""
    x, y, w, h, a = R[e]
    st = wedge_state(t).get(e, ('in', 9))
    if st is None:
        return None
    for name, (ox, oy), ta in WEDGES:
        if name == e:
            break
    if st[0] == 'fly':
        p = ease(st[1])
        s = 1.08
        cx, cy = x + w / 2 + ox * (1 - p), y + h / 2 + oy * (1 - p)
        return (cx - w * s / 2, cy - h * s / 2, w * s, h * s, a, True)
    q = st[1] / 0.3
    sx = 1 + (0.08 - 0.16 * math.sin(min(q, 1) * math.pi)) * (1 - min(q, 1)) if q < 1 else 1
    sy = 1 + (0.08 + 0.08 * math.sin(min(q, 1) * math.pi)) * (1 - min(q, 1)) if q < 1 else 1
    cx, cy = x + w / 2 + off[e][0], y + h / 2 + off[e][1]
    return (cx - w * sx / 2, cy - h * sy / 2, w * sx, h * sy, a, False)


def draw_frame(ctx, t, boil):
    w, h = width(t), frame_h(t)
    x, y = FL, -h / 2
    ph = phone_amt(t)
    # breakpoint guides while dragging
    ga = seg(t, T_GRAB - 0.2, T_GRAB) * (1 - seg(t, T_DRAG1 + 0.1, T_DRAG1 + 0.4))
    if ga > 0:
        ctx.select_font_face('Golos Text', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(17)
        for bp, label, tc in ((BP_T, 'Tablet', TC_T), (BP_M, 'Mobile', TC_M), (DW, 'Desktop', 0)):
            gx = x + bp
            on = bool(tc) and t >= tc
            hit = 1 - seg(t, tc, tc + 0.5) if on else 0
            col = BURG if on else INK
            ctx.set_dash([8, 8])
            ctx.move_to(gx, -420)
            ctx.line_to(gx, 380)
            ctx.set_source_rgba(*col, ga * (0.35 + 0.5 * hit))
            ctx.set_line_width(2 + 2 * hit)
            ctx.stroke()
            ctx.set_dash([])
            ctx.move_to(gx + 10, -404)
            ctx.set_source_rgba(*col, ga * 0.9)
            ctx.show_text(label)
    rad = 16 + 30 * ph
    rrect(ctx, x + 10, y + 12, w, h, 16)
    fill(ctx, INK, 0.12 * (1 - ph))
    rrect(ctx, x, y, w, h, rad)
    fill(ctx, WHITE)
    R = rects(t)
    off = pushes(t, R)
    floating = []
    ctx.save()
    rrect(ctx, x, y, w, h, rad)
    ctx.clip()
    chrome = 1 - ph
    ctx.rectangle(x, y, w, BAR)
    fill(ctx, INK, chrome)
    for i in range(3):
        ctx.rectangle(x + 16 + i * 18, y + 15, 10, 10)
        fill(ctx, BURG if i == 0 else WHITE, chrome)
    uw = max(0, min(w - 140, 420))
    if uw > 40:
        rrect(ctx, x + 84, y + 9, uw, 22, 11)
        fill(ctx, (0.25, 0.24, 0.23), chrome)
        ctx.rectangle(x + 118 - 22, y + 17, 7, 7)
        fill(ctx, BURG, chrome)
        ctx.rectangle(x + 108, y + 18, min(uw * 0.5, 160), 5)
        fill(ctx, WHITE, 0.5 * chrome)
    if ph > 0:
        ctx.rectangle(x, y, w, BAR)
        fill(ctx, WHITE, ph)
        ctx.select_font_face('Golos Text', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(16)
        ctx.move_to(x + 30, y + 27)
        ctx.set_source_rgba(*INK, ph)
        ctx.show_text('9:41')
        for j in range(4):
            ctx.rectangle(x + w - 90 + j * 6, y + 24 - j * 3, 4, 4 + j * 3)
        rrect(ctx, x + w - 56, y + 16, 28, 12, 4)
        fill(ctx, INK, ph)
    for e in ORDER:
        fr = feature_rect(e, t, R, off)
        if fr is None or fr[4] < 0.02:
            continue
        if fr[5]:
            floating.append((e, fr))
            continue
        draw_img(ctx, e, fr[0], fr[1], fr[2], fr[3], clamp(fr[4]))
    ctx.restore()
    rrect(ctx, x, y, w, h, rad)
    ctx.set_source_rgba(*INK, 1 - ph)
    ctx.set_line_width(4)
    ctx.stroke()
    # resize handle and width readout
    if T_GRAB - 0.3 < t < T_DRAG1 + 0.4:
        a = seg(t, T_GRAB - 0.3, T_GRAB - 0.1) * (1 - seg(t, T_DRAG1 + 0.1, T_DRAG1 + 0.4))
        on = T_GRAB <= t <= T_DRAG1
        hx = x + w
        rrect(ctx, hx - 8, -34, 16, 68, 8)
        fill(ctx, BURG if on else WHITE, a)
        rrect(ctx, hx - 8, -34, 16, 68, 8)
        ctx.set_source_rgba(*INK, a)
        ctx.set_line_width(3)
        ctx.stroke()
        if t >= T_GRAB:
            lab = f'{int(round(390 + (w - MW) / (DW - MW) * (1440 - 390)))} px'
            ctx.select_font_face('Golos Text', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(18)
            tw = ctx.text_extents(lab)[4]
            rrect(ctx, hx - tw / 2 - 14, y + h + 14, tw + 28, 34, 17)
            fill(ctx, INK, a)
            ctx.move_to(hx - tw / 2, y + h + 37)
            ctx.set_source_rgba(*WHITE, a)
            ctx.show_text(lab)
    return floating


def draw_floating(ctx, floating):
    for e, (fx, fy, fw, fh, fa, _) in floating:
        rrect(ctx, fx + 12, fy + 16, fw, fh, 10)
        fill(ctx, INK, 0.18)
        rrect(ctx, fx - 4, fy - 4, fw + 8, fh + 8, 12)
        fill(ctx, WHITE)
        draw_img(ctx, e, fx, fy, fw, fh, 1, radius=8)
        rrect(ctx, fx - 4, fy - 4, fw + 8, fh + 8, 12)
        ctx.set_source_rgb(*BURG)
        ctx.set_line_width(3)
        ctx.stroke()


def draw_phone_body(ctx, t):
    a = phone_amt(t)
    if a <= 0:
        return
    x, y, w, h = PHONE
    g = 1.1 - 0.1 * a
    ctx.save()
    ctx.translate(*PHONE_C)
    ctx.scale(g, g)
    ctx.translate(-PHONE_C[0], -PHONE_C[1])
    rrect(ctx, x + 14, y + 18, w, h, 70)
    fill(ctx, INK, 0.16 * a)
    for sx, sy, sh in ((x - 6, y + 170, 70), (x - 6, y + 260, 70), (x + w - 2, y + 210, 110)):
        rrect(ctx, sx, sy, 8, sh, 4)
        fill(ctx, INK, a)
    rrect(ctx, x, y, w, h, 70)
    fill(ctx, INK, a)
    ctx.restore()


def draw_phone_front(ctx, t):
    a = phone_amt(t)
    if a <= 0:
        return
    x, y, w, h = PHONE
    rrect(ctx, x + w / 2 - 56, y + 30, 112, 30, 15)
    fill(ctx, INK, a)
    rrect(ctx, x + w / 2 - 70, y + h - 22, 140, 7, 3.5)
    fill(ctx, INK, 0.7 * a)
    ctx.save()
    rrect(ctx, FL, -370, MW, 740, 46)
    ctx.clip()
    ctx.move_to(FL + MW * 0.55, -380)
    ctx.line_to(FL + MW * 0.85, -380)
    ctx.line_to(FL + MW * 0.25, 380)
    ctx.line_to(FL - MW * 0.05, 380)
    ctx.close_path()
    fill(ctx, WHITE, 0.08 * a)
    ctx.restore()


def draw_publish(ctx, t):
    a = back(seg(t, T_PHONE + 0.35, T_PHONE + 0.6)) * (1 - seg(t, T_SHRINK0, T_SHRINK0 + 0.2))
    if a <= 0.01:
        return
    cx, cy = PUB
    press = 0.92 if T_PUB - 0.04 <= t <= T_PUB + 0.1 else 1
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(a * press, a * press)
    rrect(ctx, -96 + 6, -32 + 8, 192, 64, 32)
    fill(ctx, INK, 0.18)
    rrect(ctx, -96, -32, 192, 64, 32)
    fill(ctx, BURG)
    ctx.select_font_face('Golos Text', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(26)
    done = t >= T_PUB + 0.05
    lab = 'Published' if done else 'Publish'
    tw = ctx.text_extents(lab)[4]
    ctx.move_to(-tw / 2 - (12 if done else 0), 9)
    ctx.set_source_rgb(*WHITE)
    ctx.show_text(lab)
    if done:
        ctx.move_to(tw / 2 - 4, -2)
        ctx.line_to(tw / 2 + 4, 6)
        ctx.line_to(tw / 2 + 18, -9)
        ctx.set_line_width(4)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
    ctx.restore()


# ---------------------------------------------------------------- camera, cursor
KEYS_CAM = [
    (0.0, 0, 0, 0.98), (T_GRAB, 0, 0, 0.98), (4.7, -150, 0, 0.9), (T_DRAG1, -220, 0, 0.86),
    (T_SHRINK0, -220, 0, 0.86), (RIPPLE_T0 + 0.15, MAP_C[0], MAP_C[1] - 20, 0.47), (DUR, MAP_C[0], MAP_C[1] - 20, 0.47),
]


def camera(t):
    for (t0, x0, y0, z0), (t1, x1, y1, z1) in zip(KEYS_CAM, KEYS_CAM[1:]):
        if t <= t1:
            p = ease(seg(t, t0, t1))
            return lerp(x0, x1, p), lerp(y0, y1, p), math.exp(lerp(math.log(z0), math.log(z1), p))
    return KEYS_CAM[-1][1:]


def w2s(pt, cam):
    cx, cy, z = cam
    return np.array([(pt[0] - cx) * z + W / 2, (pt[1] - cy) * z + H / 2])


def grab_point(e, t):
    R = rects(t)
    fr = feature_rect(e, t, R, {k: np.zeros(2) for k in ORDER})
    if fr is None:
        x, y, w, h, _ = R[e]
        for name, (ox, oy), ta in WEDGES:
            if name == e:
                return (x + w * 0.35 + ox, y + h * 0.3 + oy)
    return (fr[0] + fr[2] * 0.35, fr[1] + fr[3] * 0.3)


def cursor(t, cam):
    keys = [(0.0, ('s', (1700, 720)))]
    for e, _, ta in WEDGES:
        keys.append((ta, ('f', lambda tt, e=e: grab_point(e, tt))))
        keys.append((ta + DRAG + 0.06, ('f', lambda tt, e=e: grab_point(e, tt))))
    keys += [
        (T_GRAB, ('f', lambda tt: (FL + width(tt), 0))),
        (T_DRAG1, ('f', lambda tt: (FL + width(tt), 0))),
        (T_PUB - 0.05, ('w', (PUB[0] + 30, PUB[1] + 6))),
        (T_PUB + 0.2, ('w', (PUB[0] + 30, PUB[1] + 6))),
        (T_SHRINK1, ('s', (1560, 700))),
        (DUR, ('s', (1600, 720))),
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
            p = ease(seg(t, t0, t1))
            a, b = pos(k0, t), pos(k1, t)
            if k0[0] == 'f' and k1[0] == 'f' and k0[1] is k1[1]:
                return b
            # while holding a feature, the cursor sticks to it
            for e, _, ta in WEDGES:
                if ta <= t <= ta + DRAG + 0.06:
                    return w2s(grab_point(e, t), cam)
            if T_GRAB <= t <= T_DRAG1:
                return w2s((FL + width(t), 0), cam)
            return a + (b - a) * p
    return pos(keys[-1][1], t)


CLICKS = [ta + DRAG for _, _, ta in WEDGES] + [T_GRAB, T_PUB]
HOLDS = [(ta - 0.04, ta + DRAG) for _, _, ta in WEDGES] + [(T_GRAB, T_DRAG1)]


def draw_cursor(ctx, t, cam):
    a = 1 - seg(t, T_SHRINK0 + 0.1, T_SHRINK1)
    if a <= 0:
        return
    x, y = cursor(t, cam)
    press = any(c - 0.05 <= t <= c + 0.1 for c in CLICKS) or any(h0 <= t <= h1 for h0, h1 in HOLDS)
    for c in CLICKS:
        q = seg(t, c - 0.02, c + 0.42)
        if 0 < q < 1:
            grow, shrink = ease_out(seg(q, 0, 0.22)), ease(seg(q, 0.55, 1))
            for inner, outer in (((14, -20), (14, -60)), ((34, -10), (40, -34)), ((45, -1), (76, -9))):
                ix, iy, ox, oy = x + inner[0], y + inner[1], x + outer[0], y + outer[1]
                ax, ay = lerp(ix, ox, shrink), lerp(iy, oy, shrink)
                bx, by = lerp(ix, ox, grow), lerp(iy, oy, grow)
                if math.hypot(bx - ax, by - ay) > 2:
                    ctx.move_to(ax, ay)
                    ctx.line_to(bx, by)
            ctx.set_source_rgba(*INK, a)
            ctx.set_line_width(5.5)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
    s = (0.84 if press else 1.0) * 2.1
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    ctx.move_to(0, 0)
    for px_, py_ in ((0, 26), (7, 20), (12, 31), (17, 29), (12, 18), (21, 18)):
        ctx.line_to(px_, py_)
    ctx.close_path()
    ctx.set_source_rgba(*WHITE, a)
    ctx.set_line_width(3.2)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke_preserve()
    fill(ctx, BURG, a)
    ctx.restore()


# ---------------------------------------------------------------- scene
def shrink(t):
    return 1 - 0.93 * ease(seg(t, T_SHRINK0, T_SHRINK1))


def draw_scene(ctx, t):
    boil = int(t * FPS) // 4
    cam = camera(t)
    ctx.set_source_rgb(*PAPER)
    ctx.paint()
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.scale(cam[2], cam[2])
    ctx.translate(-cam[0], -cam[1])
    draw_map(ctx, t, boil)
    s = shrink(t)
    icon_k = seg(t, T_SHRINK1 - 0.15, T_SHRINK1 + 0.02)
    floating = []
    if icon_k < 1:
        ctx.save()
        ctx.translate(*PHONE_C)
        ctx.scale(s, s)
        ctx.translate(-PHONE_C[0], -PHONE_C[1])
        ctx.push_group()
        draw_phone_body(ctx, t)
        floating = draw_frame(ctx, t, boil)
        draw_phone_front(ctx, t)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(1 - icon_k)
        ctx.restore()
    draw_publish(ctx, t)
    draw_floating(ctx, floating)
    if icon_k > 0:
        pop = back(seg(t, T_SHRINK1, T_SHRINK1 + 0.25))
        draw_icon(ctx, ORIGIN[0], ORIGIN[1], lerp(56, 96, pop), icon_k)
    ctx.restore()
    draw_cursor(ctx, t, cam)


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
    mask = (cv2.cvtColor(img, cv2.COLOR_RGB2GRAY) < 110).astype(np.uint8)
    return cv2.add(img, light, mask=mask, dst=img.copy())


def main():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    if sys.argv[1] == 'still':
        cv2.imwrite(sys.argv[3], cv2.cvtColor(render(float(sys.argv[2]), surf, ctx), cv2.COLOR_RGB2BGR))
        return
    out = sys.argv[2]
    tmp = out.replace('.mp4', '.part.mp4')
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '17',
                           '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    first = render(0.0, surf, ctx).copy()
    fade0 = DUR - 0.6
    for i in range(N):
        t = i / FPS
        img = render(t, surf, ctx)
        if t > fade0:
            k = ease((t - fade0) / 0.6)
            img = cv2.addWeighted(img, 1 - k, first, k, 0)
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() == 0:
        os.replace(tmp, out)


if __name__ == '__main__':
    main()

"""Homepage reel, v6: Coop AI, cut like a product launch reel.

Hard cuts between short scenes on flat colour, each with a slow push-in:
  S1 feature list (big type)  S2 "Coop AI" typed and selected  S3 extreme close-up of the chat
  input being typed, pulling back to the real input card, send  S4 question bubble, Thinking...,
  agent steps one by one  S5 shimmer placeholder, answer streams with real sources
  S6 the chat squeezes from desktop to a phone  S7 nationwide rollout map.

Usage: python3 reel6.py still T out.png | python3 reel6.py video out.mp4
"""
import math
import os
import subprocess
import sys

import cairocffi as cairo
import cv2
import numpy as np

from reel import (INK, BURG, WHITE, US, Path, clamp, ease_out, fill, lerp, pencil, rrect, seg)
from reel import back as _back

W, H, FPS, DUR = 1920, 800, 30, 15.9
N = int(DUR * FPS)
PAPER = (0.937, 0.933, 0.913)
BLACK = (0.07, 0.066, 0.063)
DEEP = (0.33, 0.075, 0.12)        # deep burgundy ground
PURPLE = (147 / 255, 74 / 255, 1.0)
LAV = (247 / 255, 243 / 255, 1.0)
LAV2 = (0.945, 0.915, 1.0)
LINE = (0.87, 0.87, 0.9)
GREYT = (0.45, 0.45, 0.5)
FONT = 'Golos Text'


def ease(x):
    x = clamp(x)
    return 16 * x ** 5 if x < 0.5 else 1 - (-2 * x + 2) ** 5 / 2


def back(x, s=2.2):
    return _back(x, s)


def font(ctx, size, weight=400):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if weight >= 600 else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def say(ctx, s, x, y, color, alpha=1.0):
    ctx.move_to(x, y)
    ctx.set_source_rgba(*color, alpha)
    ctx.show_text(s)
    ctx.new_path()


def tw(ctx, s):
    return ctx.text_extents(s)[4]


def wrap(ctx, words, maxw):
    lines, cur = [], ''
    for wd in words:
        trial = (cur + ' ' + wd).strip()
        if cur and tw(ctx, trial) > maxw:
            lines.append(cur)
            cur = wd
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def fit(ctx, s, maxw):
    if tw(ctx, s) <= maxw:
        return s
    while s and tw(ctx, s + '…') > maxw:
        s = s[:-1]
    return s + '…'


def shadow_card(ctx, x, y, w, h, r, color=WHITE, alpha=1.0):
    for k, al in ((26, 0.05), (16, 0.06), (8, 0.07)):
        rrect(ctx, x, y + k * 0.6, w, h, r + k / 3)
        fill(ctx, (0, 0, 0), al * alpha)
    rrect(ctx, x, y, w, h, r)
    fill(ctx, color, alpha)


def sparkle(ctx, cx, cy, r, color, alpha=1.0):
    for rr, dx, dy in ((r, 0, 0), (r * 0.48, r * 1.3, -r * 1.2)):
        ctx.move_to(cx + dx, cy + dy - rr)
        for a in range(1, 8):
            ang = a * math.pi / 4
            q = rr if a % 2 == 0 else rr * 0.28
            ctx.line_to(cx + dx + q * math.sin(ang), cy + dy - q * math.cos(ang))
        ctx.close_path()
        fill(ctx, color, alpha)


# ---------------------------------------------------------------- avatar (a sample person from the Next Gen designs)
_p = cv2.imread('/home/claude/portfolio-site/public/images/work/next-gen-profile/next-gen-profile.webp')[180:415, 515:750]
_p = cv2.resize(_p, (240, 240), interpolation=cv2.INTER_AREA)
_pa = np.ascontiguousarray(cv2.cvtColor(_p, cv2.COLOR_BGR2BGRA))
_pbuf = bytearray(_pa.tobytes())
AVATAR = cairo.ImageSurface.create_for_data(_pbuf, cairo.FORMAT_ARGB32, 240, 240, 960)


def avatar(ctx, cx, cy, r, alpha=1.0):
    ctx.save()
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    ctx.clip()
    ctx.translate(cx - r, cy - r)
    ctx.scale(2 * r / 240, 2 * r / 240)
    ctx.set_source_surface(AVATAR, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alpha)
    ctx.restore()


# ---------------------------------------------------------------- timeline
S1, S2, S3, S4, S6, S7 = 0.0, 2.3, 3.5, 6.2, 11.1, 12.4
Q = 'How can a veteran receive a VA loan?'
T_TYPE0, T_TYPE1 = 3.6, 3.6 + len(Q) * 0.042
T_PULL0, T_PULL1 = T_TYPE1 + 0.08, T_TYPE1 + 0.7
T_SEND = 6.0
ANSWER = ('A veteran can receive a VA loan by meeting eligibility criteria related to their length and '
          'character of service, obtaining a Certificate of Eligibility, and ensuring they meet credit and '
          'income standards.')
REFS = ['m26-7-chapter2-veterans-eligibility-and-entitlement (pg 2): Defines eligibility and entitlement for VA loans.',
        'm26-7-chapter2-veterans-eligibility-and-entitlement (pg 10): Outlines basic eligibility requirements.']
STEPS = [('search', 'Searching Agency Guidelines'), ('eye', 'Reading VA Lenders Handbook, chapter 2'),
         ('eye', 'Checking eligibility requirements'), ('pen', 'Writing an answer with sources')]
T_THINK = 6.55
T_STEP0, T_STEP_GAP = 7.05, 0.38
T_COLLAPSE = T_STEP0 + len(STEPS) * T_STEP_GAP + 0.15
T_SHIMMER0, T_ANS0, T_ANS1 = T_COLLAPSE + 0.15, T_COLLAPSE + 0.6, T_COLLAPSE + 1.6
T_REF = T_ANS1 + 0.05
T_CLICKREF = T_REF + 0.55
PHONE_C = (0, 0)
RIPPLE_T0 = S7 + 0.25
T_ARCS = RIPPLE_T0 + 0.45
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


# ---------------------------------------------------------------- scenes
def push(ctx, t, t0, t1, cx=W / 2, cy=H / 2, amt=0.045):
    """The slow push-in every scene has."""
    k = 1 + amt * clamp((t - t0) / (t1 - t0))
    ctx.translate(cx, cy)
    ctx.scale(k, k)
    ctx.translate(-cx, -cy)


FEATURES = ['Pick the guidelines to search', 'Ask in plain English', 'Get answers with sources',
            'Built for loan officers']


def scene_list(ctx, t):
    ctx.set_source_rgb(*BLACK)
    ctx.paint()
    push(ctx, t, S1, S2)
    font(ctx, 72)
    step = 0.5
    k = (t - S1 - 0.15) / step
    i = int(clamp(k, 0, len(FEATURES) - 1))
    frac = ease(clamp((k - i) / 0.35)) if k >= 0 else 0
    pos = i + (frac if i < len(FEATURES) - 1 and k - i > 0 else 0)
    pos = min(pos, len(FEATURES) - 1)
    for j, s in enumerate(FEATURES):
        y = H / 2 + 26 + (j - pos) * 112
        d = abs(j - pos)
        a = 1 - 0.68 * clamp(d)
        if d < 2.5:
            say(ctx, s, 150, y, WHITE, a * (1 - 0.6 * clamp(d - 1)))
    # a small burgundy marker beside the active line
    ctx.rectangle(108, H / 2 - 18, 14, 14)
    fill(ctx, BURG)


def scene_logo(ctx, t):
    ctx.set_source_rgb(*BLACK)
    ctx.paint()
    push(ctx, t, S2, S3)
    font(ctx, 150, 600)
    word = 'Coop AI'
    n = int(clamp((t - S2 - 0.08) / 0.38) * len(word))
    full = tw(ctx, word)
    x0, y0 = W / 2 - full / 2, H / 2 + 52
    sel = seg(t, S2 + 0.62, S2 + 0.72)
    swap = ease(seg(t, S2 + 0.86, S2 + 1.05))
    if sel > 0 and swap < 1:
        e = ctx.text_extents(word)
        bx, by, bw, bh = x0 - 10, y0 + e[1] - 12, full + 20, e[3] + 24
        a = 1 - swap
        ctx.rectangle(bx, by, bw * sel, bh)
        fill(ctx, BURG, a)
        for hx, hy in ((bx, by), (bx + bw, by), (bx, by + bh), (bx + bw, by + bh)):
            ctx.rectangle(hx - 7, hy - 7, 14, 14)
            fill(ctx, WHITE, a * sel)
            ctx.rectangle(hx - 7, hy - 7, 14, 14)
            ctx.set_source_rgba(*BURG, a * sel)
            ctx.set_line_width(3)
            ctx.stroke()
    if swap < 1:
        ctx.save()
        cx = W / 2
        ctx.translate(cx, H / 2)
        ctx.scale(1 - 0.85 * swap, 1 - 0.85 * swap)
        ctx.translate(-cx, -H / 2)
        say(ctx, word[:n], x0, y0, WHITE, 1 - swap)
        if sel <= 0 and (n < len(word) or int(t * 4) % 2 == 0):
            ctx.rectangle(x0 + tw(ctx, word[:n]) + 6, y0 - 108, 6, 128)
            fill(ctx, BURG)
        ctx.restore()
    if swap > 0:
        s = back(swap)
        sparkle(ctx, W / 2 - 20, H / 2, 70 * s, WHITE)


# --- the Coop AI input card, drawn in its own coordinates (centre 0,0)
CARD_W, CARD_H = 940, 150


def draw_input_card(ctx, t, typed, ready, chip_on=True, compact=False, w=CARD_W):
    x, y, h = -w / 2, -CARD_H / 2, CARD_H
    shadow_card(ctx, x, y, w, h, 22)
    rrect(ctx, x, y, w, h, 22)
    ctx.set_source_rgb(*LINE)
    ctx.set_line_width(2)
    ctx.stroke()
    font(ctx, 26)
    if typed:
        say(ctx, fit(ctx, typed, w - 60), x + 30, y + 52, INK)
        if int(t * 4) % 2 == 0 or not ready:
            ctx.rectangle(x + 32 + min(tw(ctx, typed), w - 60), y + 28, 2.6, 32)
            fill(ctx, PURPLE)
    else:
        say(ctx, 'Your question', x + 30, y + 52, GREYT)
    cy = y + h - 60
    cx = x + 24
    for i, (lab, icon) in enumerate((('Agency Guidelines', 'globe'), ('Internal Collections', 'doc'))):
        on = chip_on and i == 0
        font(ctx, 19, 600)
        cw = 50 if compact else tw(ctx, lab) + 86
        rrect(ctx, cx, cy, cw, 44, 22 if compact else 10)
        fill(ctx, LAV2 if on else WHITE)
        rrect(ctx, cx, cy, cw, 44, 22 if compact else 10)
        ctx.set_source_rgb(*(PURPLE if on or not compact else LINE))
        ctx.set_line_width(2.4 if on else 1.8)
        ctx.stroke()
        ix, iy = cx + 25, cy + 22
        if icon == 'globe':
            ctx.arc(ix, iy, 9, 0, 2 * math.pi)
            ctx.move_to(ix - 9, iy)
            ctx.line_to(ix + 9, iy)
            ctx.save()
            ctx.translate(ix, iy)
            ctx.scale(0.45, 1)
            ctx.arc(0, 0, 9, 0, 2 * math.pi)
            ctx.restore()
        else:
            ctx.rectangle(ix - 6, iy - 9, 12, 18)
        ctx.set_source_rgb(*PURPLE)
        ctx.set_line_width(2)
        ctx.stroke()
        if not compact:
            say(ctx, lab, cx + 44, cy + 29, PURPLE)
        cx += cw + 12
    for j, on in ((0, False), (1, ready)):
        ccx, ccy = x + w - 92 + j * 52, cy + 22
        ctx.arc(ccx, ccy, 22, 0, 2 * math.pi)
        fill(ctx, PURPLE if on else (0.95, 0.95, 0.96))
        if j == 1:
            ctx.move_to(ccx - 9, ccy)
            ctx.line_to(ccx + 8, ccy)
            ctx.move_to(ccx + 1, ccy - 7)
            ctx.line_to(ccx + 8, ccy)
            ctx.line_to(ccx + 1, ccy + 7)
        else:
            rrect(ctx, ccx - 4.5, ccy - 10, 9, 15, 4.5)
            ctx.move_to(ccx - 8, ccy + 1)
            ctx.arc_negative(ccx, ccy + 1, 8, math.pi, 0)
        ctx.set_source_rgb(*(WHITE if on else GREYT))
        ctx.set_line_width(2.3)
        ctx.stroke()
    return (x + w - 40, cy + 22)


def bubble_avatar(ctx, cx, cy, r, ring=BURG):
    # avatar in a speech-bubble ring, like a comment pin
    ctx.arc(cx, cy, r + 14, -math.pi / 2, math.pi)
    ctx.line_to(cx - r - 14, cy + r + 14)
    ctx.close_path()
    fill(ctx, ring)
    avatar(ctx, cx, cy, r)


S3_CAM = []


def s3_camera(t):
    """Extreme close-up following the caret, then pull back to the whole card."""
    font_k = 26
    typed = Q[:int(clamp((t - T_TYPE0) / (T_TYPE1 - T_TYPE0)) * len(Q))]
    return typed


def scene_input(ctx, t):
    ctx.set_source_rgb(*DEEP)
    ctx.paint()
    typed = Q[:int(clamp((t - T_TYPE0) / (T_TYPE1 - T_TYPE0)) * len(Q))] if t < T_SEND + 0.05 else ''
    ready = t >= T_TYPE1
    # caret x in card space
    font(ctx, 26)
    caret = -CARD_W / 2 + 32 + tw(ctx, typed)
    zc = 4.6
    cx_close = max(caret - 120, -CARD_W / 2 + 170)
    p = ease(seg(t, T_PULL0, T_PULL1))
    z = math.exp(lerp(math.log(zc), math.log(1.55), p))
    cx = lerp(cx_close, -60, p)
    cy = lerp(-CARD_H / 2 + 42, 0, p)
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.scale(z, z)
    ctx.translate(-cx, -cy)
    sendpt = draw_input_card(ctx, t, typed if t < T_SEND + 0.05 else Q, ready)
    bubble_avatar(ctx, -CARD_W / 2 - 92, -10, 44, ring=WHITE)
    ctx.restore()
    return sendpt, (cx, cy, z)


def answer_layout(ctx, colx, colw):
    font(ctx, 24)
    lines = wrap(ctx, ANSWER.split(), colw - 56)
    return lines


CHAT_Z = 1.45


def chat_cy(t):
    return lerp(250, 290, ease(seg(t, T_COLLAPSE, T_ANS0)))


def chat_to_screen(pt, t):
    k = CHAT_Z * (1 + 0.04 * clamp((t - S4) / (S6 - S4)))
    return ((pt[0] - W / 2) * k + W / 2, (pt[1] - chat_cy(t)) * k + H / 2)


def scene_chat(ctx, t):
    ctx.set_source_rgb(*PAPER)
    ctx.paint()
    k = CHAT_Z * (1 + 0.04 * clamp((t - S4) / (S6 - S4)))
    ctx.translate(W / 2, H / 2)
    ctx.scale(k, k)
    ctx.translate(-W / 2, -chat_cy(t))
    colx, colw = W / 2 - 520, 1040
    # question bubble with avatar
    up = back(seg(t, S4 + 0.02, S4 + 0.3))
    font(ctx, 26)
    qw = tw(ctx, Q) + 50
    bx, by = colx + colw - qw - 70, 52
    if up > 0:
        ctx.save()
        ctx.translate(bx + qw, by + 64)
        ctx.scale(up, up)
        ctx.translate(-(bx + qw), -(by + 64))
        rrect(ctx, bx, by, qw, 64, 20)
        fill(ctx, PURPLE)
        say(ctx, Q, bx + 25, by + 41, WHITE)
        avatar(ctx, colx + colw - 28, by + 40, 28)
        ctx.restore()
    top = 150
    # thinking -> steps -> collapsed summary
    if T_THINK <= t < T_COLLAPSE + 0.25:
        grow = ease(seg(t, T_STEP0 - 0.15, T_STEP0 + 0.1))
        nsteps = sum(1 for i in range(len(STEPS)) if t >= T_STEP0 + i * T_STEP_GAP)
        collapse = ease(seg(t, T_COLLAPSE, T_COLLAPSE + 0.22))
        ch_full = 40 + max(1, nsteps) * 62
        ch = lerp(lerp(76, ch_full, grow), 64, collapse)
        cw = lerp(lerp(340, 720, grow), 440, collapse)
        pop = back(seg(t, T_THINK, T_THINK + 0.25))
        ctx.save()
        ctx.translate(colx, top)
        ctx.scale(pop, pop)
        ctx.translate(-colx, -top)
        shadow_card(ctx, colx, top, cw, ch, 24)
        ctx.save()
        rrect(ctx, colx, top, cw, ch, 24)
        ctx.clip()
        if grow < 1 and collapse == 0:
            a = 1 - grow
            rrect(ctx, colx + 26, top + 22, 32, 32, 8)
            fill(ctx, PURPLE, a)
            ctx.save()
            ctx.translate(colx + 42, top + 38)
            ctx.rotate(t * 5)
            sparkle(ctx, 0, 0, 9, WHITE, a)
            ctx.restore()
            font(ctx, 26)
            dots = '.' * (1 + int(t * 6) % 3)
            say(ctx, 'Thinking' + dots, colx + 74, top + 47, INK, a)
        if grow > 0 and collapse < 1:
            for i, (icon, lab) in enumerate(STEPS):
                ts = T_STEP0 + i * T_STEP_GAP
                if t < ts:
                    continue
                q = ease_out(seg(t, ts, ts + 0.2))
                y = top + 30 + i * 62 + (1 - q) * 18
                a = q * (1 - collapse)
                live = t < ts + T_STEP_GAP and i < len(STEPS)
                col = INK if not live else lerp(0.45, 0.1, 0.5 + 0.5 * math.sin(t * 12))
                col = (col, col, col) if live else INK
                ix, iy = colx + 44, y + 18
                ctx.set_source_rgba(*GREYT, a)
                ctx.set_line_width(2.4)
                if icon == 'eye':
                    ctx.save()
                    ctx.translate(ix, iy)
                    ctx.scale(1, 0.55)
                    ctx.arc(0, 0, 14, 0, 2 * math.pi)
                    ctx.restore()
                    ctx.stroke()
                    ctx.arc(ix, iy, 5, 0, 2 * math.pi)
                    fill(ctx, GREYT, a)
                elif icon == 'search':
                    ctx.arc(ix - 2, iy - 2, 9, 0, 2 * math.pi)
                    ctx.move_to(ix + 5, iy + 5)
                    ctx.line_to(ix + 12, iy + 12)
                    ctx.stroke()
                else:
                    ctx.move_to(ix - 10, iy + 11)
                    ctx.line_to(ix - 8, iy + 3)
                    ctx.line_to(ix + 6, iy - 11)
                    ctx.line_to(ix + 12, iy - 5)
                    ctx.line_to(ix - 2, iy + 9)
                    ctx.close_path()
                    ctx.stroke()
                font(ctx, 26)
                say(ctx, lab, colx + 76, y + 28, col, a)
        if collapse > 0:
            font(ctx, 22)
            ctx.move_to(colx + 30, top + 33)
            ctx.line_to(colx + 38, top + 41)
            ctx.line_to(colx + 52, top + 25)
            ctx.set_source_rgba(*PURPLE, collapse)
            ctx.set_line_width(3)
            ctx.stroke()
            say(ctx, 'Searched 2 guideline sources', colx + 66, top + 40, GREYT, collapse)
        ctx.restore()
        ctx.restore()
    elif t >= T_COLLAPSE + 0.25:
        shadow_card(ctx, colx, top, 440, 64, 24)
        font(ctx, 22)
        ctx.move_to(colx + 30, top + 33)
        ctx.line_to(colx + 38, top + 41)
        ctx.line_to(colx + 52, top + 25)
        ctx.set_source_rgb(*PURPLE)
        ctx.set_line_width(3)
        ctx.stroke()
        say(ctx, 'Searched 2 guideline sources', colx + 66, top + 40, GREYT)
    # shimmer placeholder, then the answer with its sources
    ay = top + 92
    aw = 980
    lines = answer_layout(ctx, colx, aw)
    ah = 34 + len(lines) * 36 + 16 + 2 * 54
    if T_SHIMMER0 <= t < T_ANS0 + 0.1:
        a = seg(t, T_SHIMMER0, T_SHIMMER0 + 0.12) * (1 - seg(t, T_ANS0, T_ANS0 + 0.1))
        font(ctx, 20, 600)
        sparkle(ctx, colx + 14, ay - 6, 8, PURPLE, a)
        say(ctx, 'Answer', colx + 34, ay + 1, PURPLE, a)
        ctx.save()
        rrect(ctx, colx, ay + 16, aw, ah - 16, 20)
        ctx.clip()
        sx = colx - 400 + ((t - T_SHIMMER0) / 0.5 % 1) * (aw + 800)
        grad = cairo.LinearGradient(sx - 300, 0, sx + 300, 0)
        grad.add_color_stop_rgba(0, *LAV, 0)
        grad.add_color_stop_rgba(0.5, *PURPLE, 0.35 * a)
        grad.add_color_stop_rgba(1, *LAV, 0)
        ctx.set_source(grad)
        ctx.paint()
        ctx.restore()
        ctx.set_dash([12, 9])
        rrect(ctx, colx, ay + 16, aw, ah - 16, 20)
        ctx.set_source_rgba(*PURPLE, a)
        ctx.set_line_width(2.5)
        ctx.stroke()
        ctx.set_dash([])
    if t >= T_ANS0:
        pop = back(seg(t, T_ANS0, T_ANS0 + 0.25))
        ctx.save()
        ctx.translate(colx, ay)
        ctx.scale(pop, pop)
        ctx.translate(-colx, -ay)
        rrect(ctx, colx, ay, aw, ah, 20)
        fill(ctx, LAV)
        font(ctx, 24)
        words = ANSWER.split()
        n = int(clamp((t - T_ANS0) / (T_ANS1 - T_ANS0)) * len(words))
        shown = wrap(ctx, words[:n], aw - 56) if n else []
        for i, l in enumerate(shown):
            say(ctx, l, colx + 28, ay + 46 + i * 36, INK)
        ry = ay + 34 + len(lines) * 36 + 10
        for i in range(2):
            r = back(seg(t, T_REF + i * 0.13, T_REF + 0.25 + i * 0.13))
            if r <= 0:
                continue
            clicked = i == 0 and t >= T_CLICKREF
            ctx.save()
            ctx.translate(colx + 28, ry + 22)
            ctx.scale(r, r)
            ctx.translate(-(colx + 28), -(ry + 22))
            rrect(ctx, colx + 28, ry, aw - 56, 44, 10)
            fill(ctx, LAV2 if clicked else WHITE)
            if clicked:
                rrect(ctx, colx + 28, ry, aw - 56, 44, 10)
                ctx.set_source_rgb(*PURPLE)
                ctx.set_line_width(2.4)
                ctx.stroke()
            ctx.rectangle(colx + 44, ry + 12, 13, 18)
            ctx.set_source_rgb(*GREYT)
            ctx.set_line_width(2)
            ctx.stroke()
            font(ctx, 17, 600)
            s = fit(ctx, REFS[i], aw - 130)
            say(ctx, s, colx + 70, ry + 28, INK)
            ctx.rectangle(colx + 70, ry + 31, tw(ctx, s), 1.4)
            fill(ctx, INK)
            ctx.restore()
            ry += 54
        ctx.restore()
    return (colx + 28 + 260, ay + 34 + len(lines) * 36 + 10 + 22)


def chat_ui(ctx, t, x, y, w, h):
    """The finished conversation at any width (reflows), used for the desktop-to-phone squeeze."""
    ctx.save()
    rrect(ctx, x, y, w, h, 22)
    ctx.clip()
    ctx.set_source_rgb(*WHITE)
    ctx.paint()
    pad = 18 if w < 600 else 28
    font(ctx, 15)
    qw = min(tw(ctx, Q) + 30, w - 2 * pad)
    qlines = wrap(ctx, Q.split(), qw - 30)
    qh = len(qlines) * 21 + 20
    rrect(ctx, x + w - pad - qw, y + 60, qw, qh, 12)
    fill(ctx, PURPLE)
    for i, l in enumerate(qlines):
        say(ctx, l, x + w - pad - qw + 15, y + 85 + i * 21, WHITE)
    ay = y + 60 + qh + 16
    aw = min(w - 2 * pad, 620)
    lines = wrap(ctx, ANSWER.split(), aw - 30)
    ah = 22 + len(lines) * 21 + 10 + 2 * 34
    rrect(ctx, x + pad, ay, aw, ah, 12)
    fill(ctx, LAV)
    for i, l in enumerate(lines):
        say(ctx, l, x + pad + 15, ay + 28 + i * 21, INK)
    font(ctx, 11, 600)
    ry = ay + 22 + len(lines) * 21 + 4
    for i in range(2):
        rrect(ctx, x + pad + 12, ry, aw - 24, 26, 6)
        fill(ctx, WHITE)
        s = fit(ctx, REFS[i], aw - 60)
        say(ctx, s, x + pad + 22, ry + 17, INK)
        ry += 32
    # input at the bottom
    ih = 74
    iy = y + h - ih - 18
    rrect(ctx, x + pad, iy, w - 2 * pad, ih, 12)
    ctx.set_source_rgb(*LINE)
    ctx.set_line_width(1.5)
    ctx.stroke()
    font(ctx, 14)
    say(ctx, 'Your question', x + pad + 14, iy + 26, GREYT)
    compact = w < 600
    cx = x + pad + 12
    for i, lab in enumerate(('Agency Guidelines', 'Internal Collections')):
        font(ctx, 12, 600)
        cw = 30 if compact else tw(ctx, lab) + 26
        rrect(ctx, cx, iy + 38, cw, 26, 13 if compact else 7)
        fill(ctx, LAV2 if i == 0 else WHITE)
        rrect(ctx, cx, iy + 38, cw, 26, 13 if compact else 7)
        ctx.set_source_rgb(*PURPLE)
        ctx.set_line_width(1.5)
        ctx.stroke()
        if not compact:
            say(ctx, lab, cx + 13, iy + 55, PURPLE)
        cx += cw + 8
    ctx.arc(x + w - pad - 24, iy + 51, 14, 0, 2 * math.pi)
    fill(ctx, (0.95, 0.95, 0.96))
    ctx.restore()


def scene_squeeze(ctx, t):
    ctx.set_source_rgb(*BLACK)
    ctx.paint()
    push(ctx, t, S6, S7, amt=0.03)
    p = ease(seg(t, S6 + 0.1, S6 + 0.75))
    w = lerp(1180, 380, p)
    h = lerp(640, 700, p)
    x, y = W / 2 - w / 2, H / 2 - h / 2 + 10
    ph = back(seg(t, S6 + 0.8, S6 + 1.05))
    if ph > 0:
        k = lerp(1.12, 1.0, min(ph, 1))
        ctx.save()
        ctx.translate(W / 2, H / 2)
        ctx.scale(k, k)
        ctx.translate(-W / 2, -H / 2)
        rrect(ctx, x - 16, y - 50, w + 32, h + 100, 60)
        ctx.set_source_rgba(0.22, 0.21, 0.2, min(ph, 1))
        ctx.fill()
        rrect(ctx, x - 12, y - 46, w + 24, h + 92, 56)
        fill(ctx, (0.02, 0.02, 0.02), min(ph, 1))
        rrect(ctx, W / 2 - 50, y - 32, 100, 26, 13)
        fill(ctx, (0.12, 0.12, 0.12), min(ph, 1))
        ctx.restore()
    rrect(ctx, x, y, w, 40, 0)
    chat_ui(ctx, t, x, y, w, h)
    # px readout while squeezing
    a = seg(t, S6 + 0.05, S6 + 0.15) * (1 - seg(t, S6 + 0.8, S6 + 0.95))
    if a > 0:
        lab = f'{int(lerp(1440, 390, p))} px'
        font(ctx, 18, 600)
        wl = tw(ctx, lab)
        rrect(ctx, x + w - wl / 2 - 14 + 30, H / 2 - 17, wl + 28, 34, 17)
        fill(ctx, BURG, a)
        say(ctx, lab, x + w - wl / 2 + 30, H / 2 + 6, WHITE, a)
    return (x + w + 8, H / 2)


def scene_map(ctx, t):
    ctx.set_source_rgb(*PAPER)
    ctx.paint()
    z = 0.47 * (1 + 0.03 * seg(t, S7, DUR))
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.scale(z, z)
    ctx.translate(-MAP_C[0], -(MAP_C[1] - 20))
    boil = int(t * FPS) // 4
    draw_map(ctx, t, boil)
    pop = back(seg(t, S7 + 0.02, S7 + 0.25))
    if pop > 0:
        draw_icon(ctx, ORIGIN[0], ORIGIN[1], 96 * pop, 1)
    ctx.restore()


# ---------------------------------------------------------------- cursor
CLICKS = [T_SEND, T_CLICKREF]


def draw_cursor(ctx, t, x, y, press=False):
    for c in CLICKS + [S6 + 0.1]:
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
            ctx.set_source_rgb(*(WHITE if (S3 <= t < S4 or S6 <= t < S7) else INK))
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
    ctx.set_source_rgb(*WHITE)
    ctx.set_line_width(3.2)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke_preserve()
    fill(ctx, BURG)
    ctx.restore()


# ---------------------------------------------------------------- scene dispatch
def draw_scene(ctx, t):
    if t < S2:
        scene_list(ctx, t)
    elif t < S3:
        scene_logo(ctx, t)
    elif t < S4:
        ctx.save()
        (sx, sy), (cx, cy, z) = scene_input(ctx, t)
        ctx.restore()
        if t >= T_PULL1 - 0.25:
            px_, py_ = (sx - cx) * z + W / 2, (sy - cy) * z + H / 2
            k = ease(seg(t, T_PULL1 - 0.25, T_SEND - 0.05))
            x, y = lerp(1700, px_ - 6, k), lerp(760, py_ - 4, k)
            draw_cursor(ctx, t, x, y, T_SEND - 0.05 <= t <= T_SEND + 0.1)
    elif t < S6:
        ctx.save()
        rx, ry = scene_chat(ctx, t)
        ctx.restore()
        tx, ty = chat_to_screen((rx, ry), t)
        if t >= T_CLICKREF - 0.55:
            q = ease(seg(t, T_CLICKREF - 0.5, T_CLICKREF - 0.05))
            x, y = lerp(1980, tx, q), lerp(860, ty, q)
            draw_cursor(ctx, t, x, y, T_CLICKREF - 0.05 <= t <= T_CLICKREF + 0.1)
    elif t < S7:
        ctx.save()
        hx, hy = scene_squeeze(ctx, t)
        ctx.restore()
        if t < S6 + 0.95:
            draw_cursor(ctx, t, hx + 4, hy - 6, S6 + 0.05 <= t <= S6 + 0.75)
    else:
        scene_map(ctx, t)


def render(t, surf, ctx):
    ctx.save()
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    draw_scene(ctx, t)
    ctx.restore()
    surf.flush()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4)
    return cv2.cvtColor(a, cv2.COLOR_BGRA2RGB)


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
    for i in range(N):
        ff.stdin.write(render(i / FPS, surf, ctx).tobytes())
    ff.stdin.close()
    if ff.wait() == 0:
        os.replace(tmp, out)


if __name__ == '__main__':
    main()

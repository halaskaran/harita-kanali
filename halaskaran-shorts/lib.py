import sys, os, math, subprocess, glob
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
DUR = 114.6
U = '/mnt/user-data/uploads/'
O = '/home/claude/karun/out/'
rng = np.random.default_rng(7)

def img(p): return cv2.imread(p, cv2.IMREAD_COLOR)

# ---------- easing ----------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def eo(x): return 1 - (1 - x) ** 3
def eio(x): return 3 * x * x - 2 * x ** 3
def eback(x):
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

# ---------- background ----------
def make_bg():
    base = np.zeros((H, W, 3), np.float32)
    base[:] = (30, 20, 13)  # dark navy (BGR)
    low = cv2.resize(rng.normal(0, 1, (H // 40, W // 40)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    mid = cv2.resize(rng.normal(0, 1, (H // 8, W // 8)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    tex = low * 7 + mid * 3
    base += tex[..., None]
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    vig = np.clip(1.15 - d * 0.75, 0.25, 1.1)
    base *= vig[..., None]
    return np.clip(base, 0, 255).astype(np.uint8), vig.astype(np.float32)

BG, VIG = make_bg()
GRAIN = [np.clip(rng.normal(0, 6, (H, W)), -20, 20).astype(np.int16) for _ in range(4)]

def grain(fr, i):
    g = GRAIN[i % 4]
    out = fr.astype(np.int16) + g[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)

# ---------- compositing ----------
def over(dst, src, cx, cy, alpha=1.0):
    """paste RGBA src centred at (cx,cy)"""
    if alpha <= 0.003: return
    h, w = src.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0 + w), min(H, y0 + h)
    if dx1 <= dx0 or dy1 <= dy0: return
    s = src[sy0:sy0 + (dy1 - dy0), sx0:sx0 + (dx1 - dx0)]
    d = dst[dy0:dy1, dx0:dx1]
    a = s[..., 3:4].astype(np.float32) * (alpha / 255.0)
    d[:] = (s[..., :3].astype(np.float32) * a + d.astype(np.float32) * (1 - a)).astype(np.uint8)

def scaled(src, s):
    if abs(s - 1) < 1e-3: return src
    h, w = src.shape[:2]
    return cv2.resize(src, (max(2, int(w * s)), max(2, int(h * s))), interpolation=cv2.INTER_LINEAR)

def dimmed(src, k):
    out = src.copy()
    out[..., :3] = (out[..., :3].astype(np.float32) * k).astype(np.uint8)
    return out

def desat_dark(src, k):
    """k:0 normal -> 1 dark grey"""
    if k <= 0: return src
    out = src.copy()
    g = cv2.cvtColor(src[..., :3], cv2.COLOR_BGR2GRAY)[..., None].astype(np.float32)
    c = src[..., :3].astype(np.float32)
    mix = c * (1 - k) + g * k
    mix *= (1 - 0.65 * k)
    out[..., :3] = np.clip(mix, 0, 255).astype(np.uint8)
    return out

def with_shadow(rgba, blur=25, off=(14, 20), strength=0.65):
    h, w = rgba.shape[:2]
    pad = blur * 2 + max(off)
    out = np.zeros((h + pad * 2, w + pad * 2, 4), np.uint8)
    sh = np.zeros((h + pad * 2, w + pad * 2), np.float32)
    sh[pad + off[1]:pad + off[1] + h, pad + off[0]:pad + off[0] + w] = rgba[..., 3] / 255.0
    sh = cv2.GaussianBlur(sh, (0, 0), blur) * strength
    out[..., 3] = (sh * 255).astype(np.uint8)
    # composite card over shadow
    a = rgba[..., 3:4].astype(np.float32) / 255
    reg = out[pad:pad + h, pad:pad + w]
    ra = reg[..., 3:4].astype(np.float32) / 255
    na = a + ra * (1 - a)
    col = rgba[..., :3].astype(np.float32) * a / np.maximum(na, 1e-4)
    reg[..., :3] = col.astype(np.uint8)
    reg[..., 3] = (na[..., 0] * 255).astype(np.uint8)
    return out

def rotate_rgba(rgba, deg):
    h, w = rgba.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1.0)
    c, s = abs(M[0, 0]), abs(M[0, 1])
    nw, nh = int(h * s + w * c) + 2, int(h * c + w * s) + 2
    M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
    return cv2.warpAffine(rgba, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))

PAPER = (206, 222, 232)  # BGR warm off-white

def polaroid(im, inner_w, rot=0.0):
    h, w = im.shape[:2]
    ih = int(h * inner_w / w)
    pic = cv2.resize(im, (inner_w, ih), interpolation=cv2.INTER_CUBIC if inner_w > w else cv2.INTER_AREA)
    # slight warm grade
    pic = cv2.addWeighted(pic, 0.9, np.full_like(pic, (60, 90, 110)), 0.1, 0)
    b, bb = int(inner_w * 0.045), int(inner_w * 0.16)
    fw, fh = inner_w + 2 * b, ih + b + bb
    card = np.zeros((fh, fw, 4), np.uint8)
    paper = np.full((fh, fw, 3), PAPER, np.float32)
    paper += cv2.resize(rng.normal(0, 1, (fh // 6 + 1, fw // 6 + 1)).astype(np.float32), (fw, fh))[..., None] * 5
    card[..., :3] = np.clip(paper, 0, 255).astype(np.uint8)
    card[..., 3] = 255
    card[b:b + ih, b:b + inner_w, :3] = pic
    return with_shadow(rotate_rgba(card, rot))

# ---------- badges ----------
GOLD = (80, 178, 214)
def badge(r, kind='plain', base=(150, 170, 185)):
    S = 3
    R = r * S
    size = 2 * R + 8 * S
    c = size // 2
    im = np.zeros((size, size, 4), np.uint8)
    # inner gradient disc
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt((xx - c) ** 2 + (yy - c * 0.85) ** 2) / R
    col = np.array(base, np.float32)[None, None, :] * np.clip(1.15 - d * 0.55, 0.4, 1.2)[..., None]
    disc = np.zeros((size, size), np.uint8)
    cv2.circle(disc, (c, c), R, 255, -1, cv2.LINE_AA)
    im[..., :3] = np.clip(col, 0, 255).astype(np.uint8)
    im[..., 3] = disc
    sil = np.zeros((size, size), np.uint8)
    hx, hy, hr = c, int(c - R * 0.12), int(R * 0.30)
    cv2.circle(sil, (hx, hy), hr, 255, -1, cv2.LINE_AA)
    cv2.ellipse(sil, (c, int(c + R * 0.78)), (int(R * 0.66), int(R * 0.55)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    cv2.rectangle(sil, (c - int(hr * 0.45), hy), (c + int(hr * 0.45), int(c + R * 0.3)), 255, -1)
    if kind == 'cap':  # flat village cap
        cv2.ellipse(sil, (hx, hy - int(hr * 0.35)), (int(hr * 1.1), int(hr * 0.55)), 0, 180, 360, 255, -1, cv2.LINE_AA)
        cv2.ellipse(sil, (hx + int(hr * 0.55), hy - int(hr * 0.3)), (int(hr * 0.75), int(hr * 0.2)), -8, 0, 360, 255, -1, cv2.LINE_AA)
    if kind in ('hat',):  # fedora
        cv2.ellipse(sil, (hx, hy - int(hr * 0.5)), (int(hr * 1.55), int(hr * 0.22)), 0, 0, 360, 255, -1, cv2.LINE_AA)
        cv2.rectangle(sil, (hx - int(hr * 0.85), hy - int(hr * 1.35)), (hx + int(hr * 0.85), hy - int(hr * 0.5)), 255, -1, cv2.LINE_AA)
    sil_col = (18, 14, 12)
    a = (sil.astype(np.float32) / 255)[..., None]
    im[..., :3] = (im[..., :3] * (1 - a) + np.array(sil_col) * a).astype(np.uint8)
    if kind == 'tie':
        pts = np.array([[c, int(c + R * 0.33)], [c - int(R * 0.07), int(c + R * 0.42)], [c, int(c + R * 0.8)], [c + int(R * 0.07), int(c + R * 0.42)]])
        cv2.fillPoly(im, [pts], (40, 40, 150, 255), cv2.LINE_AA)
    if kind == 'glasses':
        for dx in (-1, 1):
            cv2.circle(im, (hx + dx * int(hr * 0.42), hy + int(hr * 0.05)), int(hr * 0.3), (170, 200, 215, 255), max(2, S * 2), cv2.LINE_AA)
    im[..., 3] = np.minimum(im[..., 3], disc)
    # ring
    cv2.circle(im, (c, c), R, (*GOLD, 255), 6 * S, cv2.LINE_AA)
    cv2.circle(im, (c, c), R + 4 * S, (40, 90, 110, 255), 2 * S, cv2.LINE_AA)
    im = cv2.resize(im, (size // S, size // S), interpolation=cv2.INTER_AREA)
    return with_shadow(im, blur=14, off=(6, 10), strength=0.7)

def badge_at(fr, b, x, y, t, t0, dark=0.0, alpha=1.0, pop=0.45):
    p = prog(t, t0, t0 + pop)
    if p <= 0: return
    s = 0.2 + 0.8 * eback(p)
    bb = desat_dark(b, dark) if dark > 0 else b
    over(fr, scaled(bb, s), x, y, alpha * min(1, p * 2.5))

# ---------- red X ----------
def red_x(fr, cx, cy, size, p, th=26):
    if p <= 0: return
    col = (30, 30, 205)
    p1, p2 = clamp(p * 2), clamp(p * 2 - 1)
    a = (cx - size, cy - size); b = (cx + size, cy + size)
    c = (cx + size, cy - size); d = (cx - size, cy + size)
    def stroke(s, e, q):
        if q <= 0: return
        ex = (int(s[0] + (e[0] - s[0]) * q), int(s[1] + (e[1] - s[1]) * q))
        cv2.line(fr, s, ex, (10, 10, 60), th + 10, cv2.LINE_AA)
        cv2.line(fr, s, ex, col, th, cv2.LINE_AA)
    stroke(a, b, eo(p1)); stroke(c, d, eo(p2))

# ---------- glow ----------
def add_glow(fr, strength, color=(60, 160, 230), cx=W // 2, cy=H // 2, rad=520):
    if strength <= 0: return fr
    small = np.zeros((H // 4, W // 4, 3), np.uint8)
    cv2.circle(small, (cx // 4, cy // 4), rad // 4, color, -1)
    small = cv2.GaussianBlur(small, (0, 0), rad / 8)
    g = cv2.resize(small, (W, H))
    return cv2.addWeighted(fr, 1.0, g, strength, 0)

def flash(fr, a, color=(200, 235, 255)):
    if a <= 0: return fr
    return cv2.addWeighted(fr, 1 - a, np.full_like(fr, color), a, 0)

# ---------- MAP ----------
K = 60.0; LON0, LAT1 = -84.0, 72.0; CS = math.cos(math.radians(45))
def proj(lon, lat): return ((lon - LON0) * K * CS, (LAT1 - lat) * K)
LATMIN = -48.0
MW, MH = int((60 - LON0) * K * CS), int((LAT1 - LATMIN) * K)

LAND = [
    # North America (east)
    [(-80, 25), (-80.5, 28), (-81, 31), (-79, 33.5), (-76, 35), (-76, 37), (-74, 39.5), (-72, 41), (-70, 41.5), (-70.5, 43),
     (-67, 44.5), (-66, 45), (-64, 45.5), (-61, 45.5), (-60, 47), (-56, 47.5), (-55.5, 50), (-56, 52), (-58, 54), (-61, 56),
     (-62, 58), (-64.5, 60), (-64, 62), (-70, 63), (-78, 62.5), (-82, 66), (-90, 72), (-90, 16), (-86, 16), (-83, 10), (-80, 9), (-77, 8), (-81, 14), (-81, 22)],
    # Greenland tip
    [(-44, 60), (-42, 61.5), (-41, 63), (-38, 65), (-32, 68), (-22, 70), (-22, 72), (-56, 72), (-53, 68), (-52, 66), (-51, 63), (-48, 61)],
    # Iceland
    [(-24, 65.5), (-22, 64), (-18, 63.4), (-14, 64.4), (-13.5, 65.5), (-17, 66.3), (-22, 66.4)],
    # Europe + Anatolia + Africa north (big outline)
    [(-9, 37), (-8.9, 42), (-8, 43.7), (-2, 43.4), (-1.2, 46), (-4.6, 48.4), (-1.5, 49.6), (1.5, 50.5), (3.5, 51.4), (5, 53.3),
     (8.5, 53.6), (8.2, 55.5), (8.5, 57), (10.5, 57.7), (10.5, 56), (12.5, 55.5), (11, 54), (14, 54), (18, 54.7), (21, 55.2),
     (21, 57), (24, 57.3), (23.5, 59.3), (28, 59.8), (30, 60.5), (24, 60.3), (22, 62), (21.5, 63.5), (25, 65.2), (30, 69.5), (40, 68), (60, 72),
     (60, 22), (57, 18), (52, 16), (44, 12.5), (43, 12), (51, 11.5), (48, 5), (42, -1), (40, -10), (40.5, -15), (35, -24), (32.5, -28.5), (28, -33), (20, -35), (18, -32), (15, -27), (12, -17), (13.5, -11), (9, -1), (9.5, 4), (5, 6), (-2, 5), (-8, 4.5), (-13, 8), (-17, 14), (-16, 22), (36, 22), (35.5, 28), (34.5, 29.5), (33, 28.5), (32.5, 30), (34.3, 31.3), (35, 33.2), (36, 34.6), (36, 36.6),
     (34.5, 36.8), (32.5, 36.1), (30.5, 36.6), (29, 36.6), (27.3, 37), (26.3, 38.5), (26.6, 40.2), (26.2, 40.5), (26.6, 41),
     (24, 40.6), (22.6, 40.5), (23.5, 38), (22.5, 36.5), (21.5, 37), (21, 38.5), (19.5, 40), (19.4, 41.8), (18.5, 42.5),
     (15.5, 43.7), (13.6, 45.6), (12.3, 45.2), (12.4, 44.2), (14, 42.5), (16, 41.4), (18.5, 40.2), (17, 39), (16.5, 38),
     (15.6, 38), (15.8, 40), (14, 41), (12, 41.8), (10.5, 43), (10, 44), (8.5, 44.3), (7, 43.6), (4.5, 43.5), (3.2, 43.2),
     (3.1, 42), (0.5, 40.5), (0, 38.8), (-0.7, 37.6), (-2.2, 36.7), (-5, 36.3), (-6.3, 36.8), (-7.5, 37.1)],
    [(-17, 14), (-16, 22), (-9.8, 30), (-8, 33.5), (-6, 35.8), (-2, 35.1), (3, 36.8), (10, 37.3), (11, 36.8), (10.5, 34.5), (11.5, 33.2),
     (15, 32.3), (19.5, 30.3), (20, 31.5), (23, 32.6), (25, 31.6), (29.5, 31), (32.3, 31.2), (33, 28.5), (36, 22)],
    # UK, Ireland
    [(-5.5, 50), (1.5, 51), (1.7, 52.7), (0, 53.5), (-1.5, 55), (-2, 57), (-3, 58.6), (-5, 58.6), (-6, 56.5), (-5, 55),
     (-3, 54.5), (-3, 53.3), (-4.5, 53.3), (-4, 51.6)],
    [(-10, 51.6), (-6, 52.2), (-6, 54), (-7.5, 55.3), (-10, 54.2)],
    # Scandinavia
    [(5.5, 58.2), (7, 58), (10.5, 59.3), (11.3, 58.5), (12.5, 56.2), (14.2, 55.4), (16, 56.5), (16.6, 57.5), (18.8, 59.5),
     (17.5, 61), (17.5, 62.5), (21, 64.5), (24, 66), (30, 70), (22, 70.5), (15, 69), (12, 65), (8, 63.5), (5, 62)],
    # South America
    [(-77, 8), (-72, 12), (-63, 10.8), (-60, 8.5), (-52, 5), (-50, 0), (-44, -2.5), (-35, -5), (-35.5, -9), (-39, -15), (-41, -22), (-48, -26),
     (-53, -34), (-57.5, -38), (-62, -39), (-65, -42), (-66, -46), (-68, -48), (-75, -48), (-74, -42), (-73.5, -37), (-71.5, -30), (-70.3, -18),
     (-76, -14), (-81, -6), (-80, -2), (-78.5, 1.5), (-77.5, 7)],
    # Madagascar, Arabia gulf left as land
    [(44, -25), (47, -25), (50, -16), (49.5, -12), (47, -14), (44, -18)],
    # islands
    [(12.4, 38), (15.6, 38.2), (15, 36.7), (12.5, 37.6)],
    [(23.5, 35.6), (26.3, 35.2), (24, 35)],
    [(8.4, 41), (9.7, 41), (9.6, 39), (8.4, 39)],
    [(8.6, 43), (9.5, 43), (9.4, 41.4), (8.7, 41.6)],
    [(32.3, 35), (34.6, 35.6), (33, 34.6)],
]
SEAS = [  # drawn over land
    [(28, 41.2), (28.6, 43.5), (29.7, 45.2), (31, 46.6), (33.5, 46), (36.5, 45.3), (38, 47), (39.5, 47), (38, 45), (41.5, 42),
     (40, 41), (36.5, 41.7), (35, 42), (33, 42), (31, 41.1), (29, 41.2)],
    [(48, 47), (50, 46), (53, 47), (54, 44), (52, 41), (53.5, 37), (50, 37), (49, 40), (47.5, 42.5), (48.5, 45), (47, 46)],  # Caspian
    [(32.5, 30), (32.3, 31.2), (34.3, 31.3), (34.5, 29.5), (33, 28.5)],  # (no-op fix)
    [(26.6, 41), (27.5, 40.4), (29.5, 40.5), (29, 41)],  # Marmara
]

def make_map():
    m = np.zeros((MH, MW, 3), np.float32)
    m[:] = (34, 22, 12)
    tex = cv2.resize(rng.normal(0, 1, (MH // 30, MW // 30)).astype(np.float32), (MW, MH), interpolation=cv2.INTER_CUBIC)
    m += tex[..., None] * 6
    land = np.zeros((MH, MW), np.uint8)
    def P(poly): return np.array([proj(a, b) for a, b in poly], np.int32)
    for poly in LAND: cv2.fillPoly(land, [P(poly)], 255, cv2.LINE_AA)
    for poly in SEAS[:2] + SEAS[3:]: cv2.fillPoly(land, [P(poly)], 0, cv2.LINE_AA)
    la = (land.astype(np.float32) / 255)[..., None]
    landcol = np.zeros_like(m); landcol[:] = (62, 72, 80)
    tex2 = cv2.resize(rng.normal(0, 1, (MH // 12, MW // 12)).astype(np.float32), (MW, MH), interpolation=cv2.INTER_CUBIC)
    landcol += tex2[..., None] * 8
    m = m * (1 - la) + landcol * la
    # coast line
    edges = cv2.morphologyEx(land, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    ea = (cv2.GaussianBlur(edges, (0, 0), 1.2).astype(np.float32) / 255)[..., None]
    m = m * (1 - ea * 0.8) + np.array((110, 160, 190), np.float32) * ea * 0.8
    out = np.clip(m, 0, 255).astype(np.uint8)
    # grid
    for lon in range(-80, 45, 10):
        x = int(proj(lon, 0)[0]); cv2.line(out, (x, 0), (x, MH), (60, 52, 44), 1, cv2.LINE_AA)
    for lat in range(30, 65, 10):
        y = int(proj(0, lat)[1]); cv2.line(out, (0, y), (MW, y), (60, 52, 44), 1, cv2.LINE_AA)
    return out

MAP = make_map()
USAK = (29.4, 38.7); NY = (-74.0, 40.7); IST = (29.0, 41.0); HAGEN = (7.47, 51.36)

def bez(p0, c, p2, s):
    return ((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * c[0] + s * s * p2[0], (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * c[1] + s * s * p2[1])

def route_pts(a, b, ctrl, n=400):
    P0, P2, Cc = proj(*a), proj(*b), proj(*ctrl)
    pts = [bez(P0, Cc, P2, i / n) for i in range(n + 1)]
    # arc-length
    L = [0.0]
    for i in range(1, len(pts)): L.append(L[-1] + math.dist(pts[i], pts[i - 1]))
    return pts, L

def map_frame(cx, cy, z, dimk=1.0):
    hy = H / 2 / z; hx = W / 2 / z
    cy = min(max(cy, hy), MH - hy) if MH > 2 * hy else MH / 2
    cx = min(max(cx, hx), MW - hx)
    M = np.float32([[z, 0, W / 2 - z * cx], [0, z, H / 2 - z * cy]])
    fr = cv2.warpAffine(MAP, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(30, 20, 11))
    fr = (fr.astype(np.float32) * VIG[..., None] * dimk).astype(np.uint8)
    return fr, M

def to_screen(M, p): return (M[0, 0] * p[0] + M[0, 2], M[1, 1] * p[1] + M[1, 2])

def draw_route(fr, M, pts, L, frac, spacing=26, z=1.0):
    if frac <= 0: return None
    target = L[-1] * frac
    d = 0.0; j = 0; head = None
    step = spacing / max(z, 0.3)
    while d <= target:
        while j < len(L) - 1 and L[j + 1] < d: j += 1
        q = (d - L[j]) / max(1e-6, (L[j + 1] - L[j])) if j < len(L) - 1 else 0
        p = (pts[j][0] + (pts[min(j + 1, len(pts) - 1)][0] - pts[j][0]) * q, pts[j][1] + (pts[min(j + 1, len(pts) - 1)][1] - pts[j][1]) * q)
        x, y = to_screen(M, p)
        cv2.circle(fr, (int(x), int(y)), 6, (150, 215, 240), -1, cv2.LINE_AA)
        head = (x, y)
        d += step
    return head

def marker(fr, x, y, t, t0, col=(50, 60, 220)):
    p = prog(t, t0, t0 + 0.35)
    if p <= 0 or not (-100 < x < W + 100 and -100 < y < H + 100): return
    r = int(14 * eback(p))
    for k in range(2):
        ph = ((t - t0) * 0.9 + k * 0.5) % 1.0
        rr = int(18 + ph * 60)
        ov = fr.copy()
        cv2.circle(ov, (int(x), int(y)), rr, col, 4, cv2.LINE_AA)
        a = (1 - ph) * 0.8 * p
        x0, y0, x1, y1 = max(0, int(x) - 90), max(0, int(y) - 90), min(W, int(x) + 90), min(H, int(y) + 90)
        if x1 - x0 < 2 or y1 - y0 < 2: continue
        fr[y0:y1, x0:x1] = cv2.addWeighted(ov[y0:y1, x0:x1], a, fr[y0:y1, x0:x1], 1 - a, 0)
    cv2.circle(fr, (int(x), int(y)), r + 4, (20, 20, 30), -1, cv2.LINE_AA)
    cv2.circle(fr, (int(x), int(y)), r, col, -1, cv2.LINE_AA)
    cv2.circle(fr, (int(x), int(y)), max(1, r // 3), (220, 230, 255), -1, cv2.LINE_AA)


FONT_SUB = ImageFont.truetype('/usr/share/fonts/truetype/google-fonts/ofl/firasans/FiraSans-Bold.ttf', 62)
MAXW = 940
def wrap(text):
    words = text.split(); lines = []; cur = ''
    for w_ in words:
        tst = (cur + ' ' + w_).strip()
        if FONT_SUB.getlength(tst) <= MAXW: cur = tst
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def chunks():
    out = []
    for a, b, text in SEGS:
        lines = wrap(text)
        n = (len(lines) + 1) // 2
        words = text.split(); tot = len(text); groups = []; cur = []; acc = 0
        for w_ in words:
            cur.append(w_); acc += len(w_) + 1
            if len(groups) < n - 1 and acc >= tot * (len(groups) + 1) / n:
                groups.append(wrap(' '.join(cur))); cur = []
        if cur: groups.append(wrap(' '.join(cur)))
        # balance lines in a group
        total = sum(len(' '.join(g)) for g in groups)
        t = a
        for g in groups:
            dur = (b - a) * len(' '.join(g)) / total
            out.append((t, t + dur, g)); t += dur
    return out

def render_text(lines):
    pad = 14
    lh = 76
    w = int(max(FONT_SUB.getlength(l) for l in lines)) + pad * 2
    h = lh * len(lines) + pad * 2
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        lw = FONT_SUB.getlength(l)
        d.text(((w - lw) / 2, pad + i * lh), l, font=FONT_SUB, fill=(255, 255, 255, 255), stroke_width=6, stroke_fill=(0, 0, 0, 255))
    arr = np.array(im)
    return cv2.cvtColor(arr, cv2.COLOR_RGBA2BGRA)


FONT_WM = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', 40)
def make_wm():
    txt = 'Halaskaran'
    w = int(FONT_WM.getlength(txt)) + 20
    im = Image.new('RGBA', (w, 64), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 6), txt, font=FONT_WM, fill=(214, 178, 90, 200), stroke_width=2, stroke_fill=(0, 0, 0, 150))
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGBA2BGRA)
WM = make_wm()


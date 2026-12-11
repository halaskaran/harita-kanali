"""Örnek Short: "Boyasız renkli iplik" (Uşak tekstil geri dönüşümü, Aralık 2026).
Yeni videolar bu dosya kopyalanıp SAHNELER ve SEGS değiştirilerek yapılır. Ayrıntı: STIL.md"""
import sys, os, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import *

DUR = 74.4
SS = 2  # supersample for icons

def finish(im, shadow=True, blur=12):
    im = cv2.resize(im, (im.shape[1] // SS, im.shape[0] // SS), interpolation=cv2.INTER_AREA)
    return with_shadow(im, blur=blur, off=(6, 10), strength=0.65) if shadow else im

def shade(col, k): return tuple(int(clamp(c * k, 0, 255)) for c in col)

BLUE, RED, YEL, GRN, WHT = (185, 105, 45), (55, 55, 205), (45, 190, 235), (80, 160, 70), (225, 228, 230)
GREY = (120, 120, 125)

# ---------- icons ----------
def skein(col, rx=80, ry=110):
    R = SS
    w, h = int(rx * 2.6 * R), int(ry * 2.4 * R)
    im = np.zeros((h, w, 4), np.uint8)
    cx, cy = w // 2, h // 2
    cv2.ellipse(im, (cx, cy), (rx * R, ry * R), 0, 0, 360, (*shade(col, 0.55), 255), -1, cv2.LINE_AA)
    r2 = np.random.default_rng(hash(col) % 1000)
    for k in range(46):
        a = r2.uniform(-25, 25)
        sx = rx * R * r2.uniform(0.55, 1.0); sy = ry * R * r2.uniform(0.75, 1.0)
        cv2.ellipse(im, (cx + int(r2.uniform(-6, 6) * R), cy), (int(sx), int(sy)), a, 0, 360, (*shade(col, r2.uniform(0.75, 1.25)), 255), max(1, R), cv2.LINE_AA)
    # wrap band
    bw = int(rx * R * 0.95)
    for k in range(9):
        y = cy - int(ry * R * 0.12) + k * 3 * R
        cv2.line(im, (cx - bw, y), (cx + bw, y + 2 * R), (*shade(col, 1.35), 255), 2 * R, cv2.LINE_AA)
    mask = np.zeros(im.shape[:2], np.uint8)
    cv2.ellipse(mask, (cx, cy), (rx * R + 2, ry * R + 2), 0, 0, 360, 255, -1, cv2.LINE_AA)
    im[..., 3] = np.minimum(im[..., 3], mask)
    # highlight
    hl = np.zeros_like(im)
    cv2.ellipse(hl, (cx - int(rx * R * .3), cy - int(ry * R * .35)), (int(rx * R * .35), int(ry * R * .25)), -30, 0, 360, (255, 255, 255, 60), -1, cv2.LINE_AA)
    a = hl[..., 3:4].astype(np.float32) / 255 * (mask[..., None] / 255.0)
    im[..., :3] = (im[..., :3] * (1 - a) + 255 * a).astype(np.uint8)
    return finish(im)

TSHIRT = [(-0.5, -0.32), (-0.2, -0.5), (-0.1, -0.43), (0, -0.4), (0.1, -0.43), (0.2, -0.5), (0.5, -0.32), (0.4, -0.08), (0.27, -0.15),
          (0.27, 0.5), (-0.27, 0.5), (-0.27, -0.15), (-0.4, -0.08)]
def tshirt(col, size=200):
    s = size * SS; w = h = int(s * 1.2)
    im = np.zeros((h, w, 4), np.uint8)
    pts = np.array([[w / 2 + x * s, h / 2 + y * s] for x, y in TSHIRT], np.int32)
    cv2.fillPoly(im, [pts], (*col, 255), cv2.LINE_AA)
    cv2.polylines(im, [pts], True, (*shade(col, 0.6), 255), 3 * SS, cv2.LINE_AA)
    cv2.ellipse(im, (w // 2, int(h / 2 - 0.42 * s)), (int(0.1 * s), int(0.06 * s)), 0, 0, 180, (*shade(col, 0.6), 255), 3 * SS, cv2.LINE_AA)
    return finish(im)

def paint_can():
    s = 2 * SS; im = np.zeros((280 * s // 2, 240 * s // 2, 4), np.uint8)
    w, h = im.shape[1], im.shape[0]; cx = w // 2
    cv2.rectangle(im, (cx - 70 * SS, 90 * SS), (cx + 70 * SS, 250 * SS), (150, 150, 160, 255), -1, cv2.LINE_AA)
    cv2.ellipse(im, (cx, 90 * SS), (70 * SS, 18 * SS), 0, 0, 360, (190, 190, 200, 255), -1, cv2.LINE_AA)
    cv2.ellipse(im, (cx, 90 * SS), (60 * SS, 13 * SS), 0, 0, 360, (*RED, 255), -1, cv2.LINE_AA)
    cv2.ellipse(im, (cx, 95 * SS), (75 * SS, 70 * SS), 0, 200, 340, (110, 110, 120, 255), 4 * SS, cv2.LINE_AA)
    cv2.rectangle(im, (cx - 70 * SS, 150 * SS), (cx + 70 * SS, 200 * SS), (*BLUE, 255), -1)
    for dx, l in ((-40, 50), (5, 80), (40, 35)):
        cv2.line(im, (cx + dx * SS, 98 * SS), (cx + dx * SS, (98 + l) * SS), (*RED, 255), 12 * SS, cv2.LINE_AA)
    return finish(im)

def flask():
    im = np.zeros((280 * SS, 240 * SS, 4), np.uint8); w = im.shape[1]; cx = w // 2
    body = np.array([[cx - 22 * SS, 30 * SS], [cx + 22 * SS, 30 * SS], [cx + 22 * SS, 110 * SS], [cx + 95 * SS, 250 * SS], [cx - 95 * SS, 250 * SS], [cx - 22 * SS, 110 * SS]])
    cv2.fillPoly(im, [body], (210, 215, 220, 255), cv2.LINE_AA)
    liq = np.array([[cx - 62 * SS, 185 * SS], [cx + 62 * SS, 185 * SS], [cx + 90 * SS, 242 * SS], [cx - 90 * SS, 242 * SS]])
    cv2.fillPoly(im, [liq], (80, 190, 90, 255), cv2.LINE_AA)
    cv2.polylines(im, [body], True, (120, 125, 130, 255), 4 * SS, cv2.LINE_AA)
    for bx, by, r in ((-20, 160, 9), (15, 140, 6), (0, 120, 5)):
        cv2.circle(im, (cx + bx * SS, by * SS), r * SS, (120, 210, 130, 255), 2 * SS, cv2.LINE_AA)
    return finish(im)

def drop():
    im = np.zeros((280 * SS, 240 * SS, 4), np.uint8); w = im.shape[1]; cx = w // 2
    cv2.circle(im, (cx, 175 * SS), 78 * SS, (225, 160, 70, 255), -1, cv2.LINE_AA)
    tri = np.array([[cx, 25 * SS], [cx + 70 * SS, 140 * SS], [cx - 70 * SS, 140 * SS]])
    cv2.fillPoly(im, [tri], (225, 160, 70, 255), cv2.LINE_AA)
    cv2.ellipse(im, (cx - 30 * SS, 175 * SS), (16 * SS, 34 * SS), 20, 0, 360, (250, 220, 170, 255), -1, cv2.LINE_AA)
    return finish(im)

def cotton():
    im = np.zeros((300 * SS, 300 * SS, 4), np.uint8); c = 150 * SS
    for a in range(5):
        ang = math.radians(-90 + a * 72)
        cv2.ellipse(im, (c + int(math.cos(ang) * 45 * SS), c + 20 * SS + int(math.sin(ang) * 28 * SS)), (34 * SS, 18 * SS), math.degrees(ang), 0, 360, (40, 70, 110, 255), -1, cv2.LINE_AA)
    for dx, dy, r in ((0, -40, 52), (-48, -5, 48), (48, -5, 48), (-25, 30, 44), (25, 30, 44)):
        cv2.circle(im, (c + dx * SS, c - 20 * SS + dy * SS), r * SS, (238, 242, 245, 255), -1, cv2.LINE_AA)
        cv2.circle(im, (c + dx * SS, c - 20 * SS + dy * SS), r * SS, (190, 195, 200, 255), 2 * SS, cv2.LINE_AA)
    return finish(im)

def box():
    im = np.zeros((260 * SS, 260 * SS, 4), np.uint8)
    S = SS
    front = np.array([[40, 100], [170, 100], [170, 230], [40, 230]]) * S
    top = np.array([[40, 100], [100, 50], [230, 50], [170, 100]]) * S
    side = np.array([[170, 100], [230, 50], [230, 180], [170, 230]]) * S
    cv2.fillPoly(im, [front], (60, 120, 175, 255), cv2.LINE_AA)
    cv2.fillPoly(im, [top], (95, 160, 210, 255), cv2.LINE_AA)
    cv2.fillPoly(im, [side], (45, 95, 140, 255), cv2.LINE_AA)
    cv2.line(im, (70 * S, 100 * S), (130 * S, 50 * S), (170, 210, 230, 255), 14 * S, cv2.LINE_AA)
    cv2.line(im, (105 * S, 100 * S), (105 * S, 230 * S), (170, 210, 230, 255), 14 * S, cv2.LINE_AA)
    return finish(im)

def star_pts(cx, cy, r, rot=-90):
    pts = []
    for k in range(10):
        rr = r if k % 2 == 0 else r * 0.42
        a = math.radians(rot + k * 36)
        pts.append([cx + rr * math.cos(a), cy + rr * math.sin(a)])
    return np.array(pts, np.int32)

def flag_tag(w=150, h=100):
    S = SS
    im = np.zeros((h * S, w * S, 4), np.uint8)
    cv2.rectangle(im, (0, 0), (w * S, h * S), (36, 10, 227, 255), -1)
    cy = h * S // 2
    cv2.circle(im, (int(w * S * 0.36), cy), int(h * S * 0.25), (255, 255, 255, 255), -1, cv2.LINE_AA)
    cv2.circle(im, (int(w * S * 0.40), cy), int(h * S * 0.20), (36, 10, 227, 255), -1, cv2.LINE_AA)
    cv2.fillPoly(im, [star_pts(int(w * S * 0.56), cy, int(h * S * 0.125), rot=-90 + 18 * 0)], (255, 255, 255, 255), cv2.LINE_AA)
    return finish(im, blur=8)

def shirt_badge():
    b = badge(120, 'plain', (150, 165, 175)).copy()
    h, w = b.shape[:2]
    dark = (b[..., 0] < 40) & (b[..., 1] < 40) & (b[..., 2] < 40) & (b[..., 3] > 200)
    yy = np.mgrid[0:h, 0:w][0]
    body = dark & (yy > h * 0.56)
    b[body, :3] = BLUE
    return b

SK = {n: skein(c) for n, c in (('blue', BLUE), ('red', RED), ('yel', YEL), ('grn', GRN), ('wht', WHT))}
SK_GREY = skein(GREY, 60, 82); SK_GOLD = skein((60, 175, 225), 60, 82)
SK_BLUE_BIG = skein(BLUE, 110, 150)
TS_BLUE = tshirt(BLUE, 230); TS_GREY = tshirt((150, 150, 155), 200)
ICONS = [paint_can(), flask(), drop()]
COTTON = cotton(); BOX = box(); FLAG = flag_tag(); PERSON = badge(120, 'plain', (150, 165, 175)); PERSON_SHIRT = shirt_badge()
SK_TR = skein((60, 60, 200), 95, 130); SK_CN = skein((90, 90, 160), 95, 130)

# scraps
SCR_COL = [BLUE, RED, YEL]
NSCR = 66
rs = np.random.default_rng(3)
SCRAPS = []
for i in range(NSCR):
    cls = i % 3
    col = shade(SCR_COL[cls], rs.uniform(0.8, 1.15))
    w_, h_ = int(rs.uniform(26, 46)), int(rs.uniform(16, 30))
    im = np.zeros((h_ * 2, w_ * 2, 4), np.uint8)
    cv2.rectangle(im, (0, 0), (w_ * 2 - 1, h_ * 2 - 1), (*col, 255), -1)
    im = rotate_rgba(cv2.resize(im, (w_, h_), interpolation=cv2.INTER_AREA), rs.uniform(0, 180))
    sx, sy = 540 + rs.normal(0, 95), 930 + rs.normal(0, 70) - abs(rs.normal(0, 40))
    SCRAPS.append(dict(cls=cls, im=im, sx=sx, sy=sy, tx=[260, 540, 820][cls] + rs.normal(0, 45), ty=1180 + rs.normal(0, 22) - abs(rs.normal(0, 30)), t0=23.3 + rs.uniform(0, 3.0)))

def draw_scraps(fr, t, glow_cls=None):
    for s in SCRAPS:
        p = eio(prog(t, s['t0'], s['t0'] + 0.7))
        x = s['sx'] + (s['tx'] - s['sx']) * p
        y = s['sy'] + (s['ty'] - s['sy']) * p - math.sin(math.pi * p) * 180
        over(fr, s['im'], x, y)

# ---------- map helpers ----------
CITY = {'usak': (29.4, 38.7), 'ist': (29.0, 41.0), 'bursa': (29.06, 40.18), 'izmir': (27.14, 38.42), 'ankara': (32.85, 39.93),
        'antep': (37.38, 37.07), 'denizli': (29.09, 37.78), 'adana': (35.32, 37.0), 'konya': (32.48, 37.87), 'kayseri': (35.48, 38.72),
        'berlin': (13.4, 52.5), 'milano': (9.2, 45.5), 'london': (-0.1, 51.5), 'madrid': (-3.7, 40.4), 'sofya': (23.3, 42.7),
        'ny': (-74.0, 40.7), 'saopaulo': (-46.6, -23.5), 'cairo': (31.2, 30.0), 'algiers': (3.0, 36.7), 'bogota': (-74.1, 4.6),
        'santiago': (-70.67, -33.45), 'lima': (-77.0, -12.0), 'paris': (2.35, 48.85)}

RCACHE = {}
def route(a, b, bend=0.22):
    key = (a, b, bend)
    if key not in RCACHE:
        A, B_ = CITY[a], CITY[b]
        d = math.dist(A, B_)
        mx, my = (A[0] + B_[0]) / 2, (A[1] + B_[1]) / 2
        RCACHE[key] = route_pts(A, B_, (mx, my + d * bend), n=300)
    return RCACHE[key]

def scr_particles(fr, M, pts, L, frac, t, cols=SCR_COL, rev=False):
    if frac <= 0.05: return
    for k in range(3):
        q = ((t * 0.55 + k / 3.0) % 1.0) * frac
        if rev: q = frac - q
        idx = min(len(pts) - 1, int(q * (len(pts) - 1)))
        x, y = to_screen(M, pts[idx])
        cv2.rectangle(fr, (int(x) - 7, int(y) - 5), (int(x) + 7, int(y) + 5), cols[k % len(cols)], -1, cv2.LINE_AA)

# ---------- scenes ----------
def bgcopy(): return BG.copy()

INTRO_POS = [('blue', 220, 800), ('red', 400, 700), ('yel', 540, 660), ('grn', 680, 700), ('wht', 860, 800)]
def draw_intro_skeins(fr, t, t0=0.1, glow=0.0, alpha=1.0):
    for i, (n, x, y) in enumerate(INTRO_POS):
        p = prog(t, t0 + i * 0.15, t0 + i * 0.15 + 0.5)
        if p <= 0: continue
        s = 0.3 + 0.7 * eback(p)
        yy = y + math.sin(t * 1.6 + i) * 10
        over(fr, scaled(SK[n], s * 0.9), x, yy, alpha)

def qmark_pts():
    pts = []
    cx, cy, r = 540, 1060, 95
    for k in range(0, 15):
        a = math.radians(200 + k * 13)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    last = pts[-1]
    for k in range(1, 6):
        pts.append((last[0] + (540 - last[0]) * k / 5, last[1] + (1225 - last[1]) * k / 5))
    return pts
QM = qmark_pts()

def s_intro(t):
    fr = bgcopy()
    g = eo(prog(t, 2.3, 3.2))
    if g > 0: fr = add_glow(fr, 0.35 * g, (60, 140, 200), 540, 760, 520)
    draw_intro_skeins(fr, t)
    p = prog(t, 4.05, 4.6)
    n = int(len(QM) * p)
    for (x, y) in QM[:n]:
        cv2.circle(fr, (int(x), int(y)), 9, (40, 40, 210), -1, cv2.LINE_AA)
    if p >= 1:
        cv2.circle(fr, (540, 1300), 15, (40, 40, 210), -1, cv2.LINE_AA)
    return fr

TR_C = proj(31.5, 40.0)
def s_usak(t):
    z = 0.62 + 0.06 * prog(t, 4.9, 9.5)
    fr, M = map_frame(TR_C[0], TR_C[1], z)
    ux, uy = to_screen(M, proj(*CITY['usak']))
    # tshirt floating down into Usak
    p = eio(prog(t, 5.8, 8.4))
    if p > 0 and p < 1:
        sx, sy = 540, 200
        x = sx + (ux - sx) * p + math.sin(p * 9) * 30 * (1 - p)
        y = sy + (uy - sy) * p
        over(fr, scaled(TS_BLUE, 0.6 - 0.35 * p), x, y)
    marker(fr, ux, uy, t, 8.4)
    return fr

GRID = [(140 + (i % 5) * 200, 820 + (i // 5) * 280) for i in range(10)]
def s_grid(t):
    fr = bgcopy()
    for i, (x, y) in enumerate(GRID):
        p = prog(t, 9.5 + i * 0.07, 9.9 + i * 0.07)
        if p <= 0: continue
        s = 0.3 + 0.7 * eback(p)
        g = prog(t, 11.6 + i * 0.25, 11.9 + i * 0.25) if i < 8 else 0
        over(fr, scaled(SK_GREY, s), x, y)
        if g > 0: over(fr, scaled(SK_GOLD, s), x, y, g)
    return fr

IN_TR = ['ist', 'bursa', 'izmir', 'ankara', 'antep', 'adana', 'konya', 'kayseri']
IN_AB = ['berlin', 'milano', 'london', 'sofya', 'paris']
def s_routes_in(t):
    zo = eio(prog(t, 17.7, 19.4))
    z = 0.68 * (1 - zo) + 0.40 * zo
    c0 = TR_C; c1 = proj(18.0, 45.0)
    cx, cy = c0[0] + (c1[0] - c0[0]) * zo, c0[1] + (c1[1] - c0[1]) * zo
    fr, M = map_frame(cx, cy, z)
    for i, c in enumerate(IN_TR):
        pts, L = route(c, 'usak', 0.18)
        f = eio(prog(t, 14.5 + i * 0.18, 15.6 + i * 0.18))
        draw_route(fr, M, pts, L, f, spacing=16, z=z)
        scr_particles(fr, M, pts, L, f, t + i * 0.13)
    for i, c in enumerate(IN_AB):
        pts, L = route(c, 'usak', 0.2)
        f = eio(prog(t, 18.6 + i * 0.25, 20.3 + i * 0.25))
        draw_route(fr, M, pts, L, f, spacing=20, z=z)
        scr_particles(fr, M, pts, L, f, t + i * 0.21)
    ux, uy = to_screen(M, proj(*CITY['usak']))
    marker(fr, ux, uy, t, 14.2)
    return fr

def s_sort(t):
    fr = bgcopy()
    sp = eo(prog(t, 21.2, 22.0))
    fr = add_glow(fr, 0.4 * sp, (90, 150, 200), 540, 930, 420)
    # pile glows for colour classes
    if t > 27.0:
        fr = add_glow(fr, 0.45 * eo(prog(t, 27.1, 27.6)) * (1 - 0.6 * prog(t, 28.6, 29.0)), (220, 120, 40), 260, 1180, 260)
    if t > 28.4:
        fr = add_glow(fr, 0.45 * eo(prog(t, 28.5, 29.0)), (50, 50, 230), 540, 1180, 260)
    a = eo(prog(t, 21.2, 21.8))
    tmp = fr.copy()
    draw_scraps(tmp, t)
    return cv2.addWeighted(fr, 1 - a, tmp, a, 0)

FIB = []
rf = np.random.default_rng(11)
for k in range(140):
    FIB.append((rf.normal(0, 90), rf.normal(0, 60), rf.uniform(20, 60), rf.uniform(0, 360), rf.uniform(40, 200)))

def s_fiber(t):
    fr = bgcopy()
    cx, cy = 540, 900
    # blue scraps pile fading into fiber
    pf = prog(t, 30.1, 31.6)
    pk = prog(t, 32.3, 33.1)
    if pf < 1:
        tmp = fr.copy()
        for s in SCRAPS:
            if s['cls'] == 0:
                over(tmp, s['im'], cx + (s['tx'] - 260) * 1.6, cy + (s['ty'] - 1180) * 1.6)
        fr = cv2.addWeighted(fr, pf, tmp, 1 - pf, 0)
    if pf > 0 and pk < 1:
        ov = fr.copy()
        for (dx, dy, r, a0, sw) in FIB:
            col = shade(BLUE, 1.0 + 0.3 * math.sin(a0))
            k = 1 - 0.85 * eio(pk)
            cv2.ellipse(ov, (int(cx + dx * k), int(cy + dy * k)), (int(r * k) + 2, int(r * 0.35 * k) + 1), a0 + t * 30, 0, sw, col, 2, cv2.LINE_AA)
        al = pf * (1 - pk)
        fr = cv2.addWeighted(fr, 1 - al, ov, al, 0)
    if pk > 0:
        p2 = prog(t, 33.6, 34.2)
        x = cx + (780 - cx) * eio(p2)
        over(fr, scaled(SK_BLUE_BIG, (0.3 + 0.7 * eback(pk)) * (1 - 0.25 * eio(p2))), x, cy)
        if p2 > 0:
            over(fr, scaled(TS_BLUE, 0.3 + 0.7 * eback(p2)), 290, cy)
            f = eio(prog(t, 34.2, 35.6))
            n = int(14 * f)
            for k in range(n + 1):
                xx = 410 + (650 - 410) * k / 14
                cv2.circle(fr, (int(xx), cy), 6, (220, 150, 80), -1, cv2.LINE_AA)
    return fr

def s_nodye(t):
    fr = bgcopy()
    xs = [220, 540, 860]
    for i, x in enumerate(xs):
        t0 = 36.5 + i * 0.8
        p = prog(t, t0, t0 + 0.45)
        if p <= 0: continue
        over(fr, scaled(ICONS[i], 0.3 + 0.7 * eback(p) * 0.85), x, 950)
        red_x(fr, x, 950, 85, prog(t, t0 + 0.35, t0 + 0.8), th=20)
    return fr

def s_war(t):
    fr = bgcopy()
    pc = prog(t, 39.8, 40.4)
    mv = eio(prog(t, 41.6, 42.4))
    x = 540 + (250 - 540) * mv; y = 920 + (560 - 920) * mv
    s = (0.3 + 0.7 * eback(pc)) * (1 - 0.35 * mv)
    if pc > 0: over(fr, scaled(COTTON, s), x, y)
    # chart
    pa = eo(prog(t, 42.0, 42.6))
    if pa > 0:
        ov = fr.copy()
        cv2.line(ov, (150, 1300), (950, 1300), (90, 150, 180), 3, cv2.LINE_AA)
        cv2.line(ov, (150, 1300), (150, 700), (90, 150, 180), 3, cv2.LINE_AA)
        fr = cv2.addWeighted(fr, 1 - pa, ov, pa, 0)
    pl = prog(t, 42.8, 46.6)
    if pl > 0:
        N = 60
        pts = []
        for k in range(N + 1):
            u = k / N
            yv = 0.12 * u + 0.88 * max(0, (u - 0.45) / 0.55) ** 1.6
            pts.append((170 + u * 760, 1270 - yv * 540 + math.sin(k * 1.7) * 8))
        m = max(1, int(N * eio(pl)))
        arr = np.array(pts[:m + 1], np.int32)
        glow = np.zeros_like(fr)
        cv2.polylines(glow, [arr], False, (40, 40, 230), 22, cv2.LINE_AA)
        glow = cv2.GaussianBlur(glow, (0, 0), 10)
        fr = cv2.add(fr, glow)
        cv2.polylines(fr, [arr], False, (60, 60, 235), 8, cv2.LINE_AA)
        hx, hy = arr[-1]
        cv2.circle(fr, (int(hx), int(hy)), 14, (220, 230, 255), -1, cv2.LINE_AA)
    return fr

WC = proj(13.0, 28.0)
EYES = ['ny', 'london', 'berlin', 'madrid', 'saopaulo', 'algiers', 'paris']
def s_world(t):
    z = 0.30
    fr, M = map_frame(WC[0], WC[1], z)
    for i, c in enumerate(EYES):
        pts, L = route(c, 'usak', 0.25)
        f = eio(prog(t, 47.4 + i * 0.3, 49.4 + i * 0.3))
        draw_route(fr, M, pts, L, f, spacing=13, z=z)
    ux, uy = to_screen(M, proj(*CITY['usak']))
    marker(fr, ux, uy, t, 47.2)
    pb = prog(t, 51.3, 53.6)
    if pb > 0:
        fr = add_glow(fr, 0.5 * math.sin(math.pi * min(1, pb * 1.2)), (60, 170, 230), int(ux), int(uy), 320)
        for k, n in enumerate(['blue', 'red', 'yel', 'grn', 'wht', 'blue']):
            pk = prog(t, 51.4 + k * 0.18, 51.9 + k * 0.18)
            if pk <= 0: continue
            a = math.radians(-90 + k * 60)
            rr = 90 + 150 * eo(pk)
            over(fr, scaled(SK[n], 0.42 * eback(min(1, pk * 1.3))), ux + math.cos(a) * rr, uy + math.sin(a) * rr)
    return fr

OUT = ['berlin', 'madrid', 'algiers', 'cairo', 'saopaulo', 'bogota', 'lima', 'santiago']
CHILE = proj(-70.67, -33.45)
def s_export(t):
    zo = eio(prog(t, 57.2, 59.2))
    z = 0.30 * (1 - zo) + 0.62 * zo
    c0 = WC; c1 = (CHILE[0] + 60, CHILE[1] - 300)
    cx, cy = c0[0] + (c1[0] - c0[0]) * zo, c0[1] + (c1[1] - c0[1]) * zo
    fr, M = map_frame(cx, cy, z)
    for i, c in enumerate(OUT):
        pts, L = route('usak', c, 0.25 if c != 'santiago' else 0.12)
        f = eio(prog(t, 53.9 + i * 0.3, 55.6 + i * 0.3))
        draw_route(fr, M, pts, L, f, spacing=13 if c != 'santiago' else 15, z=z)
        if c == 'santiago' and f > 0:
            k = 0.4 * eo(prog(t, 57.2, 58.0))
            if k > 0:
                # brighten chile route
                pass
    ux, uy = to_screen(M, proj(*CITY['usak']))
    marker(fr, ux, uy, t, 53.7)
    sx, sy = to_screen(M, CHILE)
    marker(fr, sx, sy, t, 57.6, (60, 170, 225))
    pb = prog(t, 58.4, 59.6)
    if pb > 0:
        by = sy - 160 - (1 - eo(pb)) * 900
        over(fr, scaled(BOX, 0.85), sx + 10, by)
        pf = prog(t, 60.4, 60.9)
        if pf > 0:
            over(fr, scaled(FLAG, 0.4 + 0.6 * eback(pf)), sx - 25, by + 15)
    return fr

def s_compare(t):
    fr = bgcopy()
    p = prog(t, 62.9, 63.5)
    tr = eo(prog(t, 63.3, 64.0)); cn = prog(t, 64.3, 65.0)
    if tr > 0: fr = add_glow(fr, 0.45 * tr, (60, 60, 220), 300, 950, 330)
    sx = (1 - eo(p)) * 700
    over(fr, SK_TR, 300 - sx, 950)
    over(fr, desat_dark(SK_CN, 0.7 * cn), 780 + sx, 950)
    if tr > 0:
        cv2.circle(fr, (300, 950), int(210 * eo(tr)), GOLD, 5, cv2.LINE_AA)
        pl = prog(t, 66.9, 67.5)
        sc = 1 + 0.35 * math.sin(math.pi * pl) if 0 < pl < 1 else 1
        if pl > 0: fr = add_glow(fr, 0.4 * math.sin(math.pi * min(1, pl)), (60, 60, 230), 300, 1220, 200)
        over(fr, scaled(FLAG, (0.4 + 0.6 * eback(tr)) * sc), 300, 1220)
    return fr

def s_final_shirt(t):
    fr = bgcopy()
    p = prog(t, 68.7, 69.3)
    over(fr, scaled(TS_BLUE, 0.3 + 0.7 * eback(p)), 540, 560)
    f = eio(prog(t, 71.1, 72.3))
    if f > 0:
        n = 16
        for k in range(int(n * f) + 1):
            cv2.circle(fr, (540, int(700 + (1010 - 700) * k / n)), 6, (150, 215, 240), -1, cv2.LINE_AA)
    pb = prog(t, 71.3, 71.8)
    if pb > 0:
        ps = prog(t, 72.4, 72.9)
        over(fr, scaled(PERSON, 0.3 + 0.7 * eback(pb)), 540, 1150)
        if ps > 0:
            fr = add_glow(fr, 0.35 * ps, (220, 140, 60), 540, 1150, 280)
            over(fr, PERSON_SHIRT, 540, 1150, eo(ps))
    out = prog(t, 73.5, 74.4)
    if out > 0: fr = (fr.astype(np.float32) * (1 - out)).astype(np.uint8)
    return fr

def s_end(t):
    fr = bgcopy()
    fr = add_glow(fr, 0.35, (60, 140, 200), 540, 760, 520)
    draw_intro_skeins(fr, t, t0=70.9)
    out = prog(t, 73.4, 74.4)
    if out > 0: fr = (fr.astype(np.float32) * (1 - out)).astype(np.uint8)
    return fr

SCENES = [(0.0, 5.2, s_intro), (4.9, 9.6, s_usak), (9.3, 14.5, s_grid), (14.2, 21.3, s_routes_in), (21.0, 30.2, s_sort),
          (29.9, 36.6, s_fiber), (36.3, 39.7, s_nodye), (39.4, 47.3, s_war), (47.0, 53.9, s_world), (53.6, 63.1, s_export),
          (62.8, 68.8, s_compare), (68.5, 74.4, s_final_shirt)]

SEGS = [(0.0, 2.03, "Bu ipliklerin hiçbiri boyanmıyor."), (2.36, 3.73, "Ama hepsi rengarenk."), (4.08, 4.53, "Nasıl mı?"),
 (5.01, 5.34, "Cevap,"), (5.80, 8.06, "attığın eski tişörtlerin gittiği şehirde:"), (8.49, 8.88, "Uşak."),
 (9.40, 14.12, "Türkiye'de tekstil atığından yapılan ipliğin neredeyse yüzde 80'i burada üretiliyor."),
 (14.50, 17.51, "Her yıl yaklaşık 900 bin ton kumaş kırpıntısı,"), (17.84, 20.94, "ülkenin dört bir yanından ve yurt dışından bu şehre geliyor."),
 (21.31, 22.79, "Sır ilk adımda saklı."), (23.18, 26.80, "Kırpıntılar tek tek elden geçiyor ve renklerine göre ayrılıyor."),
 (27.14, 29.81, "Maviler maviyle, kırmızılar kırmızıyla."), (30.16, 32.13, "Sonra didiklenip yeniden lif oluyor,"),
 (32.42, 33.32, "liften de iplik."), (33.63, 36.17, "Yani mavi tişörtler mavi iplik oluyor."),
 (36.48, 39.21, "Boya, kimyasal, fazladan su gerekmiyor."), (39.59, 41.17, "Bu yıl ise hikâye değişti."),
 (41.60, 46.89, "ABD-İran savaşıyla birlikte pamuğun fiyatı iki ayda yüzde 30'dan fazla arttı."),
 (47.28, 50.90, "Dünya daha ucuz bir kaynak aradı ve gözler Uşak'a çevrildi."), (51.28, 53.43, "Geri dönüştürülmüş ipliğe talep patladı."),
 (53.80, 57.06, "Bu ipliğin alıcıları Avrupa'dan Güney\u00a0Amerika'ya kadar uzanıyor."),
 (57.39, 62.71, "Hatta Şili'deki bir müşteri, paketlerin üzerine özellikle \"Made in Türkiye\" yazılmasını istedi."),
 (63.04, 66.55, "Çünkü orada Türk ipliği, Çin ipliğinden daha kaliteli biliniyor."),
 (66.89, 68.40, "Etiket, satışı artırıyor."), (68.72, 70.91, "Yani dolabından attığın o eski tişört,"),
 (71.14, 73.22, "bir gün Şili'de birinin üstünde olabilir.")]

import re as _re
VOICE = os.path.join(HERE, 'ses.mp3')  # ElevenLabs seslendirmesi
_raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', VOICE, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
_X = np.frombuffer(_raw, np.int16).astype(np.float32)
_E = np.array([np.sqrt(np.mean(_X[i:i + 320] ** 2)) for i in range(0, len(_X) - 320, 160)])
_DB = 20 * np.log10(_E + 1)
def dips(a, b):
    s_ = _DB[int(a * 100):int(b * 100)]; mx = s_.max(); out = []; i = 0
    while i < len(s_):
        if s_[i] < mx - 28:
            j = i
            while j < len(s_) and s_[j] < mx - 28: j += 1
            if j - i >= 3: out.append(a + (i + j) / 200)
            i = j
        else: i += 1
    return [d for d in out if a + 0.25 < d < b - 0.25]
SPOKEN = {"80'i": "sekseni", "900": "dokuzyüz", "30'dan": "otuzdan", "ABD-İran": "abedeiran"}
def slen(txt): return sum(len(SPOKEN.get(w, w)) + 1 for w in txt.split(' '))
def chunks():
    out = []
    for a, b, text in SEGS:
        lines = wrap(text)
        n = (len(lines) + 1) // 2
        words = text.split(' '); tot = slen(text); groups = []; cur = []; acc = 0
        for w_ in words:
            cur.append(w_); acc += slen(w_)
            if len(groups) < n - 1 and acc >= tot * (len(groups) + 1) / n:
                groups.append(' '.join(cur)); cur = []
        if cur: groups.append(' '.join(cur))
        dl = dips(a, b)
        tt = a; acc = 0
        for gi, g in enumerate(groups):
            acc += slen(g)
            end = a + (b - a) * acc / tot if gi < len(groups) - 1 else b
            if gi < len(groups) - 1 and dl:
                near = min(dl, key=lambda d: abs(d - end))
                if abs(near - end) < 0.7: end = near
            out.append((tt, end, wrap(g)))
            tt = end
    return out

SUBS = [(a, b, render_text(g)) for a, b, g in chunks()]
SUB_Y = 1560

def frame(i):
    t = i / FPS
    act = [s for s in SCENES if s[0] <= t < s[1]]
    if not act: act = [SCENES[-1]]
    if len(act) == 1:
        fr = act[0][2](t)
    else:
        a, b = act[0], act[1]
        al = (t - b[0]) / (a[1] - b[0])
        fr = cv2.addWeighted(a[2](t), 1 - al, b[2](t), al, 0)
    fr = grain(fr, i)
    for a, b, im in SUBS:
        if a - 0.05 <= t < b + 0.12:
            al = min(1, (t - a + 0.05) / 0.12, (b + 0.12 - t) / 0.12)
            over(fr, im, W / 2, SUB_Y, clamp(al))
            break
    over(fr, WM, W - 40 - WM.shape[1] / 2, 70)
    return fr

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        for ts in sys.argv[2:]:
            cv2.imwrite(os.path.join(HERE, f'still_{ts}.jpg'), frame(int(float(ts) * FPS)), [cv2.IMWRITE_JPEG_QUALITY, 88])
    else:
        a, b, outp = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        tmp = outp[:-4] + '.tmp.mp4'
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '24', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for i in range(a, b):
            p.stdin.write(frame(i).tobytes())
        p.stdin.close()
        if p.wait() == 0: os.replace(tmp, outp)

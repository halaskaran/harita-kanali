"""
Sahne: Osmanlı'nın Bithynia'da büyümesi, 1310 -> 1340 (1080p, 30 fps, ~11 sn)

  0.3  yıl kapsülü belirir
  0.5  Osmanlı elmas bayrağı + yazı;  0.8  Bizans elmas bayrağı + yazı
  1.3–2.3  kavisli altın ok Söğüt -> Bursa
  2.2–4.6  Bursa'da kuşatma halkaları
  3.6–5.8  toprak 1310 -> 1330 (Söğüt'ten dışa boyanır)
  6.2–8.4  toprak 1330 -> 1340
  yıl geçtikçe rozetler: Bursa 1326, İznik 1331
  kamera baştan sona yavaşça yaklaşır

Kullanım:
  bash veri_indir.sh                             # bir kez
  python3 sahne_bursa.py                         # mp4
  python3 sahne_bursa.py --still 2.5,5,10        # yalnızca seçili saniyelerden PNG
"""
import argparse
import math
import os
import subprocess
import time

import numpy as np
from scipy import ndimage
from PIL import Image

import harita as h

ap = argparse.ArgumentParser()
ap.add_argument("--data", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "veri"))
ap.add_argument("--out", default="cikti/sahne_bursa_1310_1340.mp4")
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--still", default="", help="virgülle saniyeler: yalnızca bu karelerin PNG'si")
a = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__))

OUT = (1920, 1080)
CANVAS = (2880, 1620)
DUR = 11.0
CAM0 = ((29.75, 40.25), 9.5)   # (merkez, genişlik derece)
CAM1 = ((29.45, 40.35), 7.4)
P = h.PALETTE
COLORS = {
    "Ottoman Empire": P["kirmizi"],
    "Byzantine Empire": P["mor"],
    "Beylik of Karasi": P["arduvaz"],
    "Germiyanids": P["hardal"],
    "Second Bulgarian Empire": P["zeytin"],
}
STEPS = [(1310, 1330, 3.6, 5.8), (1330, 1340, 6.2, 8.4)]
SOGUT = (30.18, 40.02)
EVENTS = [("Bursa", 29.06, 40.19, 1326), ("İznik", 29.72, 40.43, 1331)]
# Not: İzmit 1337'de alındı ama Cliopatria'nın 1333–1343 verisinde hâlâ Bizans'ta; haritayla çelişmesin diye eklenmedi.

t0 = time.time()
cv = h.View(center=CAM0[0], width_deg=CAM0[1], size=CANVAS)
sc = h.Scene(cv, os.path.join(a.data, "ne"), os.path.join(HERE, "polities_1280_1460.geojson"),
             os.path.join(a.data, "terrain"), COLORS)
OTT = sc.ids["Ottoman Empire"]
for name, lo, la, yr in EVENTS:
    print(f"{name}: {yr - 1} -> {sc.owner(1310, lo, la)} | 1330 -> {sc.owner(1330, lo, la)} | 1340 -> {sc.owner(1340, lo, la)}")
comp = {y: sc.compose(sc.labels(y)).astype(np.float32) for y in (1310, 1330, 1340)}
print("katmanlar hazır", round(time.time() - t0, 1), "sn")

H, W = sc.land.shape
sx, sy = cv.project(*SOGUT)
trans = []
for y0, y1, s0, s1 in STEPS:
    l0, l1 = sc.labels(y0), sc.labels(y1)
    changed = l0 != l1
    # görüntüsü değişen her piksel (eski sınır çizgileri dahil)
    changed_px = changed | np.any(comp[y0] != comp[y1], axis=2)
    # her piksel, yeni sahibinin eski sınırından uzaklığına göre sırayla boyanır
    d = np.full((H, W), -1.0, np.float32)
    norm = np.ones((H, W), np.float32)
    for X in np.unique(l1[changed_px]):
        tgt = changed_px & (l1 == X)
        if X > 0 and (l0 == X).any():
            dx = ndimage.distance_transform_edt(l0 != X).astype(np.float32)
            d[tgt] = dx[tgt]
            m = changed & (l1 == X)
            norm[tgt] = dx[m].max() if m.any() else 1.0
    idx = np.nonzero(changed_px)
    trans.append((y0, y1, s0, s1, idx, d[idx], norm[idx], (l1[idx] == OTT)))


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease_io(x):
    x = min(max(x, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * x)


def year_at(t):
    y = STEPS[0][0]
    for y0, y1, s0, s1 in STEPS:
        if t >= s1:
            y = y1
        elif t > s0:
            return y0 + (y1 - y0) * ease((t - s0) / (s1 - s0))
    return y


def event_time(yr):
    for i in range(int(DUR * 100)):
        if year_at(i / 100) >= yr:
            return i / 100
    return None


EV_T = {name: event_time(yr) for name, _, _, yr in EVENTS}
_static = {}


def base_at(t):
    for y0, y1, s0, s1, idx, d, norm, is_ott in trans:
        if s0 < t < s1:
            p = ease((t - s0) / (s1 - s0))
            feather = 22.0
            r = p * (norm + feather)
            al = np.where(d >= 0, np.clip((r - d) / feather, 0, 1), float(p >= 0.5))
            glow = np.exp(-((d - r + feather / 2) / feather) ** 2) * 70 * (al > 0) * is_ott * (d >= 0)
            img = comp[y0].copy()
            img[idx] = comp[y0][idx] * (1 - al[:, None]) + comp[y1][idx] * al[:, None] + glow[:, None]
            return h.to_image(img).convert("RGBA")
    y = STEPS[0][0]
    for y0, y1, s0, s1, *_ in trans:
        if t >= s1:
            y = y1
    if y not in _static:
        _static[y] = h.to_image(comp[y]).convert("RGBA")
    return _static[y].copy()


def camera(t):
    p = ease_io(t / DUR)
    lon = CAM0[0][0] + (CAM1[0][0] - CAM0[0][0]) * p
    lat = CAM0[0][1] + (CAM1[0][1] - CAM0[0][1]) * p
    wd = CAM0[1] + (CAM1[1] - CAM0[1]) * p
    v = h.View(center=(lon, lat), width_deg=wd, size=OUT)
    l, tp = (v.x0 - cv.x0) * cv.k, (v.y0 - cv.y0) * cv.k
    return (l, tp, l + v.wpx * cv.k, tp + v.hpx * cv.k)


def scaled(tile, s):
    if s <= 0:
        return None
    w, hh = max(1, int(tile.size[0] * s)), max(1, int(tile.size[1] * s))
    return tile.resize((w, hh), Image.BICUBIC)


# önceden hazırlanan süslemeler (kanvas pikseli)
T_OTT_FLAG = h.diamond_flag("ottoman", 150)
T_BYZ_FLAG = h.diamond_flag("byzantine", 150)
T_OTT_LAB = h.map_label("Osmanlı", 74)
T_BYZ_LAB = h.map_label("Bizans", 74)
T_BADGE = h.badge("ottoman", 66)
ott_pos = cv.project(30.62, 40.05)
byz_pos = cv.project(27.55, 41.30)
bursa = cv.project(29.06, 40.19)
ev_pos = {name: cv.project(lo, la) for name, lo, la, _ in EVENTS}


def frame(t):
    img = base_at(t)
    # kuşatma halkaları (Bursa)
    rp = ease((t - 2.2) / 0.4) * (1 - ease((t - 4.2) / 0.4))
    if rp > 0:
        img = h.ripple(img, bursa, t * 0.8, 130 * rp)
    # kavisli altın ok
    at = ease((t - 1.3) / 1.0)
    af = 1 - ease((t - 3.6) / 0.4)
    if at > 0 and af > 0:
        img = h.curved_arrow(img, cv.project(30.15, 40.30), cv.project(29.18, 40.24), bend=-0.30,
                             width=46, t=at, alpha=af)
    # fetih rozetleri
    for name, (x, y) in ev_pos.items():
        te = EV_T[name]
        if te is not None and t >= te:
            s = h.pop_scale((t - te) / 0.35)
            img = h.stamp(img, scaled(T_BADGE, s), x, y)
    # bayraklar ve yazılar
    for (flag, lab, (x, y)), st in (((T_OTT_FLAG, T_OTT_LAB, ott_pos), 0.5), ((T_BYZ_FLAG, T_BYZ_LAB, byz_pos), 0.8)):
        s = h.pop_scale((t - st) / 0.4)
        if s > 0:
            img = h.stamp(img, scaled(flag, s), x, y - 70)
            img = h.stamp(img, lab, x, y + 40, alpha=ease((t - st - 0.15) / 0.3), shadow=(0.06, 0.0, 0.05, 200))
    out = img.convert("RGB").resize(OUT, Image.LANCZOS, box=camera(t)).convert("RGBA")
    # ekrana sabit yıl kapsülü
    ps = h.pop_scale((t - 0.3) / 0.4)
    if ps > 0:
        pill = h.year_pill(int(round(year_at(t))), 76)
        out = h.stamp(out, scaled(pill, ps), OUT[0] / 2, OUT[1] - 78, shadow=(0.08, 0, 0.04, 140))
    return out.convert("RGB")


os.makedirs(os.path.join(HERE, "cikti"), exist_ok=True)
if a.still:
    for s in a.still.split(","):
        p = os.path.join(HERE, "cikti", f"kare_{float(s):04.1f}s.png")
        frame(float(s)).save(p)
        print("kare:", p)
else:
    n = int(DUR * a.fps)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT[0]}x{OUT[1]}",
         "-r", str(a.fps), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", a.out], stdin=subprocess.PIPE, cwd=HERE)
    for i in range(n):
        ff.stdin.write(frame(i / a.fps).tobytes())
        if i % 60 == 0:
            print(f"kare {i}/{n}  {round(time.time() - t0)} sn", flush=True)
    ff.stdin.close()
    ff.wait()
    print("kaydedildi:", a.out, round(time.time() - t0, 1), "sn")

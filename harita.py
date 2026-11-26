"""
Kingsmap tarzı harita çizim motoru (v2).

Referans görüntülerden çıkarılan stil (bkz. REHBER.md bölüm 4):
  - gri, keskin kabartmalı kara; neredeyse siyah deniz
  - yalnızca hikâyedeki devletler renkli (canlı renkler + ince çapraz çizgi dokusu),
    diğer devletler gri; tüm sınırlar ince beyaz çizgi
  - ana aktörlerde: beyaz çerçeveli elmas bayrak + kalın eğik beyaz büyük harf yazı
  - altta ortada koyu kapsül içinde altın sarısı yıl
  - kavisli, kuyruğu incelen altın/beyaz oklar
  - beyaz halkalı kırmızı rozetler (hilal-yıldız vb.), yayılan halka işaretleri
"""
import colorsys
import hashlib
import json
import math
import os
import urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage
from shapely.geometry import shape, box

TILE = 256
Z = 8  # projeksiyon için referans zoom (global piksel birimi)

# ---------------------------------------------------------------- stil
STYLE = {
    "sea": (20, 22, 27),
    "land": (104, 104, 104),
    "border": (245, 243, 238),
    "border_alpha": 0.90,
    "border_px_1080": 2.4,          # 1080p çıktıda sınır kalınlığı
    "shade_strength": 0.75,         # gri karada kabartma şiddeti
    "shade_colored": 0.40,          # renkli devletlerde kabartma (Kingsmap: renkler temiz kalır, dağlar hafif seçilir)
    "cutout_shadow": 0.38,          # renkli devletlerin zemine düşen gölgesi ("kâğıttan kesilmiş" kabarıklık)
    "rim_light": 0.10,              # renkli devletlerin kenarında hafif iç parlaklık
    "z_exaggeration": 3.0,
    "light_azimuth": 315,
    "light_altitude": 45,
    "vignette": 0.22,
    "gap_fill_deg": 0.15,
    "texture": 0.045,               # renkli alanlardaki çapraz çizgi dokusu şiddeti
    "texture_period_1080": 5.0,
    "gold": (243, 195, 58),         # #F3C33A
    "badge_red": (214, 52, 58),
    "ripple": (255, 120, 88),
    "pill_bg": (27, 29, 34, 230),
}

STYLE["mode"] = "kingsmap"
STYLE["glow"] = 0.0

# "altın" stili: kanalın kendi Shorts videosundan ("Osmanlı'nın en geniş toprakları") ölçüldü.
# Koyu lacivert deniz, neredeyse siyah kara, kısık komşu renkleri, koyu kırmızı ana devlet + parlayan altın sınır.
STYLE_ALTIN = {
    "mode": "altin",
    "sea": (20, 38, 58),            # #14263A
    "land": (36, 38, 35),           # #242623
    "border": (150, 140, 112),
    "border_alpha": 0.55,
    "border_px_1080": 1.6,
    "shade_strength": 0.22,
    "shade_colored": 0.12,
    "texture": 0.0,
    "vignette": 0.55,
    "cutout_shadow": 0.30,
    "rim_light": 0.0,
    "glow": 1.0,                    # ana devletin altın kenar parlaması
    "glow_color": (236, 190, 96),
    "gold": (236, 190, 96),
    "ripple": (236, 190, 96),
    "medal_cream": (201, 160, 80),
}
STYLE_KINGSMAP = dict(STYLE)

# altın stilde gri yerine kullanılan kısık komşu renkleri (Shorts'tan)
MUTED = [(60, 56, 42), (50, 63, 56), (69, 63, 75), (78, 70, 52), (59, 66, 80), (64, 74, 62), (82, 62, 58),
         (55, 60, 48)]


def use_style(name):
    STYLE.update(STYLE_ALTIN if name == "altin" else STYLE_KINGSMAP)


# Referanslardan okunan canlı palet
PALETTE = {
    "kirmizi": (217, 72, 75),      # Rusya kırmızısı
    "turuncu": (216, 116, 42),     # Osmanlı turuncusu
    "mor": (126, 84, 196),
    "pembe": (194, 80, 142),       # Britanya
    "lavanta": (98, 98, 208),      # Fransa
    "zeytin": (168, 154, 18),      # Avusturya
    "hardal": (168, 115, 0),       # Lehistan
    "arduvaz": (109, 120, 145),    # Prusya
    "mavi": (52, 110, 200),        # İsveç
}

NAMES_TR = {
    "Ottoman Empire": "Osmanlı", "Byzantine Empire": "Bizans", "Ilkhanate": "İlhanlı",
    "Sultanate of Rum": "Anadolu Selçuklu", "Beylik of Karaman": "Karamanoğulları",
    "Germiyanids": "Germiyanoğulları", "Beylik of Hamid": "Hamitoğulları",
    "Beylik of Karasi": "Karesioğulları", "Beylik of Aydin": "Aydınoğulları",
    "Beylik of Saruhan": "Saruhanoğulları", "Second Bulgarian Empire": "Bulgar Çarlığı",
    "Kingdom of Serbia": "Sırbistan", "Republic of Venice": "Venedik", "Republic of Genoa": "Ceneviz",
}


def stable_hue_color(name):
    h = int(hashlib.md5(name.encode()).hexdigest(), 16) % 360
    r, g, b = colorsys.hls_to_rgb(h / 360, 0.42, 0.35)
    return int(r * 255), int(g * 255), int(b * 255)


# ---------------------------------------------------------------- projeksiyon
def lonlat_to_gpx(lon, lat, z=Z):
    n = TILE * 2 ** z
    lon = np.asarray(lon, dtype=np.float64)
    lat = np.clip(np.asarray(lat, dtype=np.float64), -85, 85)
    x = (lon + 180.0) / 360.0 * n
    s = np.sin(np.radians(lat))
    y = (0.5 - np.log((1 + s) / (1 - s)) / (4 * np.pi)) * n
    return x, y


def gpx_to_lonlat(x, y, z=Z):
    n = TILE * 2 ** z
    lon = x / n * 360.0 - 180.0
    lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * np.asarray(y, dtype=np.float64) / n))))
    return lon, lat


class View:
    """Ekranda görünen alan: merkez (boylam, enlem), yatay genişlik (derece), çıktı boyutu."""

    def __init__(self, center, width_deg, size):
        self.W, self.H = size
        cx, cy = lonlat_to_gpx(*center)
        self.wpx = width_deg / 360.0 * TILE * 2 ** Z
        self.hpx = self.wpx * self.H / self.W
        self.x0 = float(cx) - self.wpx / 2
        self.y0 = float(cy) - self.hpx / 2
        self.k = self.W / self.wpx
        lon0, lat1 = gpx_to_lonlat(self.x0, self.y0)
        lon1, lat0 = gpx_to_lonlat(self.x0 + self.wpx, self.y0 + self.hpx)
        self.bbox = (float(lon0), float(lat0), float(lon1), float(lat1))

    def project(self, lon, lat):
        x, y = lonlat_to_gpx(lon, lat)
        return (x - self.x0) * self.k, (y - self.y0) * self.k


# ---------------------------------------------------------------- kabartma
def _tile(z, x, y, cache):
    os.makedirs(cache, exist_ok=True)
    p = os.path.join(cache, f"{z}_{x}_{y}.png")
    if not os.path.exists(p):
        url = f"https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png"
        with urllib.request.urlopen(url, timeout=60) as r:
            data = r.read()
        with open(p, "wb") as f:
            f.write(data)
    a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)
    return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768


def hillshade(view, cache, size):
    """Düz arazi = 1.0 olan kabartma çarpanı. Karo zoom'u çıktı çözünürlüğüne göre seçilir."""
    tz = Z
    while (view.wpx * 2 ** (tz - Z)) < size[0] * 0.9 and tz < 12:
        tz += 1
    f = 2 ** (tz - Z)
    x0, y0, wpx, hpx = view.x0 * f, view.y0 * f, view.wpx * f, view.hpx * f
    tx0, ty0 = int(x0 // TILE) - 1, int(y0 // TILE) - 1
    tx1, ty1 = int((x0 + wpx) // TILE) + 1, int((y0 + hpx) // TILE) + 1
    elev = np.vstack([np.hstack([_tile(tz, tx % 2 ** tz, ty, cache) for tx in range(tx0, tx1 + 1)])
                      for ty in range(ty0, ty1 + 1)])
    elev = ndimage.gaussian_filter(np.maximum(elev, 0), 0.7)
    ys = np.arange(elev.shape[0]) + ty0 * TILE
    _, lat = gpx_to_lonlat(0, ys, tz)
    res = 156543.03392 * np.cos(np.radians(lat)) / 2 ** tz
    gy, gx = np.gradient(elev)
    zf = STYLE["z_exaggeration"]
    dzdx = gx / res[:, None] * zf
    dzdn = -gy / res[:, None] * zf
    az, alt = np.radians(STYLE["light_azimuth"]), np.radians(STYLE["light_altitude"])
    L = np.array([np.cos(alt) * np.sin(az), np.cos(alt) * np.cos(az), np.sin(alt)])
    shade = (-dzdx * L[0] - dzdn * L[1] + L[2]) / np.sqrt(dzdx ** 2 + dzdn ** 2 + 1)
    shade = np.clip(shade, 0, 1) / np.sin(alt)
    out = np.clip(1 + STYLE["shade_strength"] * (shade - 1), 0.35, 1.35).astype(np.float32)
    cx0, cy0 = x0 - tx0 * TILE, y0 - ty0 * TILE
    img = Image.fromarray(out)
    return np.asarray(img.resize(size, Image.BICUBIC, box=(cx0, cy0, cx0 + wpx, cy0 + hpx)), dtype=np.float32)


# ---------------------------------------------------------------- vektör
def _polys(geom):
    if geom.geom_type == "Polygon":
        yield geom
    elif hasattr(geom, "geoms"):
        for g in geom.geoms:
            yield from _polys(g)


def rasterize(view, geoms):
    img = Image.new("L", (view.W, view.H), 0)
    d = ImageDraw.Draw(img)
    for g in geoms:
        for poly in _polys(g):
            if poly.is_empty:
                continue
            x, y = view.project(*np.asarray(poly.exterior.coords).T)
            if len(x) > 2:
                d.polygon(list(zip(x, y)), fill=255)
            for hole in poly.interiors:
                x, y = view.project(*np.asarray(hole.coords).T)
                if len(x) > 2:
                    d.polygon(list(zip(x, y)), fill=0)
    return np.asarray(img) > 0


def load_geojson(path, clip=None):
    g = json.load(open(path, encoding="utf-8"))
    out = []
    for f in g["features"]:
        s = shape(f["geometry"])
        if clip is not None:
            if not s.intersects(clip):
                continue
            s = s.intersection(clip)
        out.append((f["properties"], s))
    return out


class Scene:
    """
    Bir görünüm için sabit katmanlar + yıllara göre devlet etiketleri.
    colors: {Cliopatria adı: (r,g,b)} — yalnızca bunlar renkli, diğer devletler gri.
    """

    def __init__(self, view, ne_dir, polities_path, terrain_cache, colors, glow=None):
        self.view = view
        self.colors = colors
        lon0, lat0, lon1, lat1 = view.bbox
        clip = box(lon0 - 1, lat0 - 1, lon1 + 1, lat1 + 1)
        land = [s for _, s in load_geojson(os.path.join(ne_dir, "ne_10m_land.geojson"), clip)]
        lakes = [s for p, s in load_geojson(os.path.join(ne_dir, "ne_10m_lakes.geojson"), clip)
                 if (p.get("scalerank") or 0) <= 8]
        self.land = rasterize(view, land) & ~rasterize(view, lakes)
        self.shade = hillshade(view, terrain_cache, (view.W, view.H))
        # "(X)" biçimindeki üst kayıtlar (ör. "(Spanish Empire)") gerçek devletlerin üstüne biner; atla
        self.polities = [(p, g) for p, g in load_geojson(polities_path, clip) if not p["Name"].startswith("(")]
        self.names = sorted({p["Name"] for p, _ in self.polities})
        self.ids = {n: i + 1 for i, n in enumerate(self.names)}
        main = next(iter(colors), None)
        self.glow_id = self.ids.get(glow if glow is not None else main) if glow != "" else None
        self._labels = {}
        H, W = self.land.shape
        # sabit dokular
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        period = STYLE["texture_period_1080"] * W / 1920
        rng = np.random.default_rng(7)
        grain = ndimage.gaussian_filter(rng.normal(0, 1, (H, W)).astype(np.float32), 0.8)
        self.texture = (1 + STYLE["texture"] * np.sin(2 * np.pi * (xx + yy) / period)
                        + 0.02 * grain).astype(np.float32)
        sea_noise = ndimage.gaussian_filter(rng.normal(0, 1, (H, W)).astype(np.float32), 2.0)
        self.sea = np.array(STYLE["sea"], np.float32) * (1 + 0.06 * sea_noise)[..., None]
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
        self.vignette = (1 - STYLE["vignette"] * r ** 2).astype(np.float32)

    def labels(self, year):
        if year in self._labels:
            return self._labels[year]
        lab = np.zeros(self.land.shape, dtype=np.int32)
        items = [(p, s) for p, s in self.polities if p["FromYear"] <= year <= p["ToYear"]]
        items.sort(key=lambda t: -t[1].area)
        for p, s in items:
            lab[rasterize(self.view, [s])] = self.ids[p["Name"]]
        lab[~self.land] = 0
        empty = self.land & (lab == 0)
        if empty.any():
            dist, (iy, ix) = ndimage.distance_transform_edt(lab == 0, return_indices=True)
            px_per_deg = self.view.W / (self.view.bbox[2] - self.view.bbox[0])
            fill = empty & (dist <= STYLE["gap_fill_deg"] * px_per_deg)
            lab[fill] = lab[iy[fill], ix[fill]]
        self._labels[year] = lab
        return lab

    def lonlat_grid(self):
        """Her pikselin (boylam, enlem) değeri — maske fonksiyonları için."""
        H, W = self.land.shape
        xs = self.view.x0 + (np.arange(W) + 0.5) / self.view.k
        ys = self.view.y0 + (np.arange(H) + 0.5) / self.view.k
        lon, _ = gpx_to_lonlat(xs, np.zeros_like(xs))
        _, lat = gpx_to_lonlat(np.zeros_like(ys), ys)
        return lon[None, :], lat[:, None]

    def owner(self, year, lon, lat):
        x, y = self.view.project(lon, lat)
        i = self.labels(year)[int(y), int(x)]
        return self.names[i - 1] if i else None

    def compose(self, lab, hatch=None):
        """lab -> float RGB. hatch: isteğe bağlı (maske, renk) — taralı işgal bölgesi."""
        H, W = lab.shape
        pal = np.tile(np.array(STYLE["land"], np.float32), (len(self.names) + 1, 1))
        if STYLE["mode"] == "altin":
            for n, i in self.ids.items():
                pal[i] = MUTED[int(hashlib.md5(n.encode()).hexdigest(), 16) % len(MUTED)]
        colored = np.zeros(len(self.names) + 1, bool)
        for n, c in self.colors.items():
            if n in self.ids:
                pal[self.ids[n]] = c
                colored[self.ids[n]] = True
        col = colored[lab]
        # renkli alanlarda kabartma daha hafif: renkler çamurlaşmaz
        k = STYLE["shade_colored"] / STYLE["shade_strength"]
        shade = np.where(col, 1 + (self.shade - 1) * k, self.shade)
        rgb = pal[lab] * shade[..., None]
        rgb[col] *= self.texture[col][..., None]
        # kenarda hafif iç parlaklık + dışa düşen yumuşak gölge
        colf = col.astype(np.float32)
        s1 = W / 1920
        inner = colf - ndimage.gaussian_filter(colf, 3.0 * s1)
        rgb += (np.clip(inner, 0, 1) * 255 * STYLE["rim_light"])[..., None]
        sh = ndimage.gaussian_filter(ndimage.shift(colf, (6 * s1, 4 * s1), order=0), 7 * s1)
        rgb *= (1 - STYLE["cutout_shadow"] * sh * (1 - colf))[..., None]
        if hatch is not None:
            m, c = hatch
            stripes = (np.add.outer(np.arange(H), np.arange(W)) // max(1, int(9 * W / 1920))) % 2 == 0  # Kingsmap: kalın çapraz şerit
            mm = m & stripes
            rgb[mm] = np.array(c, np.float32) * shade[mm][..., None] * self.texture[mm][..., None]
        sea_sh = 1 - STYLE["cutout_shadow"] * sh  # gölge denize de düşer
        rgb[~self.land] = (self.sea * sea_sh[..., None])[~self.land]
        # sınırlar
        code = np.where(self.land, lab, -1)
        e = np.zeros((H, W), bool)
        dh = (code[:, 1:] != code[:, :-1]) & (np.maximum(code[:, 1:], code[:, :-1]) > 0)
        dv = (code[1:, :] != code[:-1, :]) & (np.maximum(code[1:, :], code[:-1, :]) > 0)
        e[:, 1:] |= dh; e[:, :-1] |= dh
        e[1:, :] |= dv; e[:-1, :] |= dv
        bpx = STYLE["border_px_1080"] * W / 1920
        it = max(0, int(round(bpx / 2)) - 1)
        if it:
            e = ndimage.binary_dilation(e, iterations=it)
        ef = ndimage.gaussian_filter(e.astype(np.float32), 0.6) * STYLE["border_alpha"]
        rgb = rgb * (1 - ef[..., None]) + np.array(STYLE["border"], np.float32) * ef[..., None]
        if STYLE["glow"] > 0 and getattr(self, "glow_id", None):
            m = (lab == self.glow_id).astype(np.float32)
            edge = np.clip(m - ndimage.grey_erosion(m, size=(max(2, int(3.4 * s1)),) * 2), 0, 1)
            edge = ndimage.gaussian_filter(edge, 0.8 * s1)
            gc = np.array(STYLE["glow_color"], np.float32)
            outer = ndimage.gaussian_filter(edge, 12 * s1) * (1 - m) * 2.4
            inner = ndimage.gaussian_filter(edge, 7 * s1) * m * 1.8
            a = np.clip(edge * 1.0 + outer * 0.75 + inner * 0.55, 0, 1) * STYLE["glow"]
            rgb = rgb * (1 - a[..., None]) + gc * a[..., None]
        return rgb * self.vignette[..., None]


def to_image(rgb):
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------- süsleme yardımcıları
FONT_DIR = "/usr/share/fonts/opentype/inter"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, f"{name}.otf"), max(1, int(size)))


def stamp(img, tile, cx, cy, alpha=1.0, shadow=(0.10, 0.04, 0.07, 170)):
    """tile (RGBA) görüntüsünü (cx, cy) merkezine gölgesiyle yapıştır. shadow: (bulanıklık, dx, dy, opaklık) tile boyuna oranla."""
    if alpha <= 0:
        return img
    if alpha < 1:
        tile = tile.copy()
        tile.putalpha(tile.getchannel("A").point(lambda v: int(v * alpha)))
    s = max(tile.size)
    blur, dx, dy, op = shadow
    pad = int(s * (blur * 3 + max(abs(dx), abs(dy)))) + 2
    big = Image.new("RGBA", (tile.size[0] + 2 * pad, tile.size[1] + 2 * pad), (0, 0, 0, 0))
    if op > 0:
        sh = Image.new("RGBA", tile.size, (0, 0, 0, 0))
        sh.putalpha(tile.getchannel("A").point(lambda v: v * op // 255))
        big.paste(sh, (pad + int(dx * s), pad + int(dy * s)), sh)
        big = big.filter(ImageFilter.GaussianBlur(max(1, blur * s)))
    big.alpha_composite(tile, (pad, pad))
    x, y = int(round(cx - big.size[0] / 2)), int(round(cy - big.size[1] / 2))
    # görüntü dışına taşan kısmı kırp
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(big.size[0], img.size[0] - x), min(big.size[1], img.size[1] - y)
    if sx1 <= sx0 or sy1 <= sy0:
        return img
    img.alpha_composite(big.crop((sx0, sy0, sx1, sy1)), (x + sx0, y + sy0))
    return img


def pop_scale(p):
    """0->1 arası ilerleme için esnek 'pop' ölçeği (0 -> 1.12 -> 1.0)."""
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    if p < 0.7:
        return 1.12 * (p / 0.7) ** 0.8
    return 1.12 - 0.12 * (p - 0.7) / 0.3


def _star(cx, cy, r, rot=-90, inner=0.45):
    pts = []
    for i in range(10):
        a = math.radians(rot + i * 36)
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


# ---------------------------------------------------------------- bayraklar
def flag_ottoman(s):
    im = Image.new("RGBA", (s, s), (200, 16, 46, 255))
    d = ImageDraw.Draw(im)
    c = s / 2
    R = s * 0.27
    d.ellipse([c - R * 1.25, c - R, c - R * 1.25 + 2 * R, c + R], fill=(255, 255, 255, 255))
    r2 = R * 0.80
    ox = c - R * 1.25 + R * 0.42
    d.ellipse([ox, c - r2, ox + 2 * r2, c + r2], fill=(200, 16, 46, 255))
    d.polygon(_star(c + R * 0.70, c, R * 0.42, rot=180), fill=(255, 255, 255, 255))
    return im


def flag_byzantine(s):
    """Palaiologos sancağı: kırmızı zemin, altın haç, dört köşede altın 'B' (ateş çeliği)."""
    gold = (240, 190, 60, 255)
    im = Image.new("RGBA", (s, s), (170, 20, 30, 255))
    d = ImageDraw.Draw(im)
    w = s * 0.11
    d.rectangle([s / 2 - w / 2, 0, s / 2 + w / 2, s], fill=gold)
    d.rectangle([0, s / 2 - w / 2, s, s / 2 + w / 2], fill=gold)
    f = font("Inter-Black", s * 0.26)
    for qx, qy, mirror in ((0.27, 0.27, True), (0.73, 0.27, False), (0.27, 0.73, True), (0.73, 0.73, False)):
        g = Image.new("RGBA", (int(s * 0.3), int(s * 0.3)), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((g.size[0] / 2, g.size[1] / 2), "B", font=f, fill=gold, anchor="mm")
        if mirror:
            g = g.transpose(Image.FLIP_LEFT_RIGHT)
        im.alpha_composite(g, (int(s * qx - g.size[0] / 2), int(s * qy - g.size[1] / 2)))
    return im


FLAGS = {"ottoman": flag_ottoman, "byzantine": flag_byzantine}


def diamond_flag(kind, size):
    """Beyaz çerçeveli elmas bayrak (bayrak dik, maske elmas)."""
    S = int(size)
    ss = 3
    B = S * ss
    flag = FLAGS[kind](B)
    out = Image.new("RGBA", (B, B), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    c = B / 2
    d.polygon([(c, 0), (B, c), (c, B), (0, c)], fill=(250, 250, 250, 255))
    inset = B * 0.085
    mask = Image.new("L", (B, B), 0)
    ImageDraw.Draw(mask).polygon([(c, inset), (B - inset, c), (c, B - inset), (inset, c)], fill=255)
    out.paste(flag, (0, 0), mask)
    # hafif parlaklık (üst yarı)
    hl = Image.new("RGBA", (B, B), (255, 255, 255, 0))
    ImageDraw.Draw(hl).polygon([(c, inset), (B - inset, c), (inset, c)], fill=(255, 255, 255, 28))
    hm = Image.new("L", (B, B), 0)
    ImageDraw.Draw(hm).polygon([(c, inset), (B - inset, c), (c, B - inset), (inset, c)], fill=255)
    out.paste(hl, (0, 0), Image.composite(hl.getchannel("A"), Image.new("L", (B, B), 0), hm))
    return out.resize((S, S), Image.LANCZOS)


def badge(kind, size):
    """Beyaz halkalı kırmızı rozet + amblem (ör. hilal-yıldız)."""
    S = int(size)
    ss = 3
    B = S * ss
    out = Image.new("RGBA", (B, B), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.ellipse([0, 0, B - 1, B - 1], fill=(250, 248, 242, 255))
    i = B * 0.10
    d.ellipse([i, i, B - i, B - i], fill=STYLE["badge_red"] + (255,))
    if kind == "ottoman":
        c = B / 2
        R = B * 0.24
        d.ellipse([c - R * 1.15, c - R, c - R * 1.15 + 2 * R, c + R], fill=(255, 255, 255, 255))
        r2 = R * 0.80
        ox = c - R * 1.15 + R * 0.42
        d.ellipse([ox, c - r2, ox + 2 * r2, c + r2], fill=STYLE["badge_red"] + (255,))
        d.polygon(_star(c + R * 0.78, c, R * 0.40, rot=180), fill=(255, 255, 255, 255))
    return out.resize((S, S), Image.LANCZOS)


def map_label(text, size, alpha=1.0):
    """Kalın eğik beyaz büyük harf yazı (gölge stamp ile eklenir)."""
    f = font("InterDisplay-ExtraBoldItalic", size)
    text = text.replace("i", "İ").replace("ı", "I").upper()  # Türkçe büyük harf
    l, t, r, b = f.getbbox(text)
    im = Image.new("RGBA", (r - l + int(size * 0.3), b - t + int(size * 0.3)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((im.size[0] / 2, im.size[1] / 2), text, font=f, fill=(255, 255, 255, 255), anchor="mm")
    return im


def year_pill(year, height):
    """Koyu kapsül içinde altın sarısı yıl."""
    hgt = int(height)
    f = font("Inter-ExtraBold", hgt * 0.56)
    tw = f.getlength(str(year))
    w = int(tw + hgt * 1.0)
    ss = 3
    im = Image.new("RGBA", (w * ss, hgt * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * ss - 1, hgt * ss - 1], radius=hgt * ss / 2, fill=STYLE["pill_bg"],
                        outline=(255, 255, 255, 38), width=ss * 2)
    im = im.resize((w, hgt), Image.LANCZOS)
    ImageDraw.Draw(im).text((w / 2, hgt / 2 + hgt * 0.02), str(year), font=f, fill=STYLE["gold"] + (255,), anchor="mm")
    return im


def curved_arrow(img, p0, p2, bend=0.25, width=26, color=None, t=1.0, alpha=1.0):
    """Kavisli, kuyruğa doğru incelen ok. bend: eğrilik (+/-). t: çizilme oranı."""
    if t <= 0 or alpha <= 0:
        return img
    color = color or STYLE["gold"]
    (x0, y0), (x2, y2) = p0, p2
    mx, my = (x0 + x2) / 2, (y0 + y2) / 2
    L = math.hypot(x2 - x0, y2 - y0)
    nx, ny = -(y2 - y0) / L, (x2 - x0) / L
    x1, y1 = mx + nx * L * bend, my + ny * L * bend
    N = 80
    ts = np.linspace(0, t, N)
    px = (1 - ts) ** 2 * x0 + 2 * (1 - ts) * ts * x1 + ts ** 2 * x2
    py = (1 - ts) ** 2 * y0 + 2 * (1 - ts) * ts * y1 + ts ** 2 * y2
    tx = 2 * (1 - ts) * (x1 - x0) + 2 * ts * (x2 - x1)
    ty = 2 * (1 - ts) * (y1 - y0) + 2 * ts * (y2 - y1)
    tn = np.hypot(tx, ty)
    ux, uy = tx / tn, ty / tn
    head_len, head_w = width * 2.4, width * 1.55
    # gövde son noktası: baş uzunluğu kadar geride
    seg = np.hypot(np.diff(px), np.diff(py))
    cum = np.concatenate([[0], np.cumsum(seg)])
    total = cum[-1]
    keep = cum <= max(total - head_len * 0.85, 1)
    bx, by, bux, buy = px[keep], py[keep], ux[keep], uy[keep]
    frac = np.linspace(0.18, 1.0, len(bx))  # kuyruk ince
    hw = width / 2 * frac
    left = list(zip(bx - buy * hw, by + bux * hw))
    right = list(zip(bx + buy * hw, by - bux * hw))
    ex, ey, eux, euy = px[-1], py[-1], ux[-1], uy[-1]
    hbx, hby = ex - eux * head_len, ey - euy * head_len
    head = [(hbx - euy * head_w, hby + eux * head_w), (ex, ey), (hbx + euy * head_w, hby - eux * head_w)]
    poly = left + [head[0], head[1], head[2]] + right[::-1]
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    pad = int(width * 2)
    ox, oy = int(min(xs)) - pad, int(min(ys)) - pad
    W, H = int(max(xs)) - ox + pad, int(max(ys)) - oy + pad
    ss = 3
    tile = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.polygon([((x - ox) * ss, (y - oy) * ss) for x, y in poly], fill=color + (255,),
              outline=(255, 250, 230, 255), width=int(ss * max(1.5, width * 0.08)))
    tile = tile.resize((W, H), Image.LANCZOS)
    return stamp(img, tile, ox + W / 2, oy + H / 2, alpha=alpha, shadow=(0.03, 0.006, 0.012, 150))


def ripple(img, center, phase, size, color=None, rings=3):
    """Yayılan halka işareti. phase: zamana bağlı (saniye * hız)."""
    color = color or STYLE["ripple"]
    S = int(size * 2.2)
    ss = 3
    tile = Image.new("RGBA", (S * ss, S * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    c = S * ss / 2
    for k in range(rings):
        p = (phase + k / rings) % 1.0
        r = (0.15 + 0.85 * p) * size * ss
        a = int(255 * (1 - p) ** 0.9)
        d.ellipse([c - r, c - r, c + r, c + r], outline=color + (a,), width=int(ss * max(3, size * 0.11)))
    r0 = size * 0.16 * ss
    d.ellipse([c - r0, c - r0, c + r0, c + r0], fill=color + (255,))
    tile = tile.resize((S, S), Image.LANCZOS)
    return stamp(img, tile, *center, shadow=(0, 0, 0, 0))


# ---------------------------------------------------------------- madalyonlar (kullanıcının görselleri)
def medallion(image_path, size, shape="circle"):
    """
    Kingsmap tarzı resim madalyonu.
      circle : krem çerçeveli yuvarlak (gemi, belge, kale gibi nesneler)
      diamond: beyaz çerçeveli elmas (portreler; resim dik durur, maske elmas)
    Görsel kare değilse ortadan kırpılır.
    """
    S = int(size)
    ss = 3
    B = S * ss
    src = Image.open(image_path).convert("RGBA")
    w, h = src.size
    m = min(w, h)
    src = src.crop(((w - m) // 2, (h - m) // 2, (w - m) // 2 + m, (h - m) // 2 + m))
    out = Image.new("RGBA", (B, B), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    mask = Image.new("L", (B, B), 0)
    md = ImageDraw.Draw(mask)
    if shape == "diamond":
        c = B / 2
        d.polygon([(c, 0), (B, c), (c, B), (0, c)], fill=(250, 250, 250, 255))
        i = B * 0.07
        md.polygon([(c, i), (B - i, c), (c, B - i), (i, c)], fill=255)
        inner = int(B - 2 * i)
        pic = src.resize((inner, inner), Image.LANCZOS)
        out.paste(pic, (int(i), int(i)), mask.crop((int(i), int(i), int(i) + inner, int(i) + inner)))
    else:
        d.ellipse([0, 0, B - 1, B - 1], fill=(120, 100, 76, 255))                 # ince koyu dış kenar
        r1 = B * 0.012
        d.ellipse([r1, r1, B - r1, B - r1], fill=STYLE.get("medal_cream", (206, 190, 168)) + (255,))
        i = B * 0.085
        md.ellipse([i, i, B - i, B - i], fill=255)
        inner = int(B - 2 * i)
        pic = src.resize((inner, inner), Image.LANCZOS)
        out.paste(pic, (int(i), int(i)), mask.crop((int(i), int(i), int(i) + inner, int(i) + inner)))
        # iç kenarda hafif gölge (resim çerçevenin içine gömülü gibi)
        ring = Image.new("RGBA", (B, B), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse([i, i, B - i, B - i], outline=(60, 45, 30, 120), width=int(B * 0.012))
        out.alpha_composite(ring.filter(ImageFilter.GaussianBlur(B * 0.006)))
    return out.resize((S, S), Image.LANCZOS)



# ---------------------------------------------------------------- altın stil: yazılar ve arayüz
FONT_SERIF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Cinzel-Variable.ttf")


def serif(size, weight=800):
    f = ImageFont.truetype(FONT_SERIF, max(1, int(size)))
    f.set_variation_by_axes([weight])
    return f


def tr_upper(text):
    return text.replace("i", "İ").replace("ı", "I").upper()


def gold_text(text, size, weight=850, spacing=0.0, top=(250, 222, 140), bottom=(196, 146, 66), shadow=True):
    """Altın gradyanlı serif yazı (Shorts'taki başlık gibi). Çok satır için '\n'."""
    f = serif(size, weight)
    lines = tr_upper(text).split("\n")
    ws = [f.getlength(l) + spacing * size * (len(l) - 1) for l in lines]
    lh = size * 1.08
    W, H = int(max(ws) + size * 0.6), int(lh * len(lines) + size * 0.5)
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    for k, (l, w) in enumerate(zip(lines, ws)):
        x = (W - w) / 2
        y = size * 0.2 + k * lh
        for ch in l:
            d.text((x, y), ch, font=f, fill=255)
            x += f.getlength(ch) + spacing * size
    grad = np.linspace(0, 1, H)[:, None, None]
    col = (np.array(top) * (1 - grad) + np.array(bottom) * grad).astype(np.uint8)
    img = Image.fromarray(np.repeat(col, W, axis=1), "RGB").convert("RGBA")
    img.putalpha(mask)
    if not shadow:
        return img
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.putalpha(mask.filter(ImageFilter.GaussianBlur(size * 0.10)).point(lambda v: min(255, v * 2)))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(Image.composite(Image.new("RGBA", (W, H), (0, 0, 0, 200)), out, sh.getchannel("A")))
    out.alpha_composite(img)
    return out


def caps_label(text, size, color=(205, 194, 168), spacing=0.12, weight="SemiBold", alpha=0.85):
    """Komşu devletler için küçük, harf aralıklı büyük harf yazı."""
    f = font(f"Inter-{weight}", size)
    lines = tr_upper(text).split("\n")
    ws = [sum(f.getlength(c) for c in l) + spacing * size * (len(l) - 1) for l in lines]
    W, H = int(max(ws) + 8), int(size * 1.3 * len(lines) + 8)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k, (l, w) in enumerate(zip(lines, ws)):
        x, y = (W - w) / 2, 4 + k * size * 1.3
        for c in l:
            d.text((x, y), c, font=f, fill=color + (int(255 * alpha),))
            x += f.getlength(c) + spacing * size
    return im


def city_tile(text, size=26, star=False):
    f = font("Inter-SemiBold", size)
    l, t, r, b = f.getbbox(text)
    dot = int(size * 0.42)
    w = dot * 2 + 10 + (r - l) + 6
    H = int(size * 1.6)
    im = Image.new("RGBA", (2 * w, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cy = H / 2
    if star:
        d.polygon(_star(w, cy, dot * 1.25, inner=0.45), fill=(242, 196, 96, 255), outline=(60, 40, 10, 255))
    else:
        d.ellipse([w - dot / 2, cy - dot / 2, w + dot / 2, cy + dot / 2], fill=(245, 242, 235, 255),
                  outline=(20, 20, 20, 255), width=2)
    d.text((w + dot * 1.1 + 6, cy), text, font=f, fill=(245, 242, 235, 255), anchor="lm")
    return im


def header(year, ruler=None, kicker=None, align="left"):
    """Sol üstte (yatay video): küçük başlık + altın çizgi + büyük altın yıl + hükümdar satırı."""
    parts = []
    if kicker:
        k = caps_label(kicker, 22, color=(232, 200, 130), spacing=0.22, alpha=0.95)
        line = Image.new("RGBA", (int(k.size[0] + 40), 16), (0, 0, 0, 0))
        dl = ImageDraw.Draw(line)
        dl.polygon(_star(8, 8, 7), fill=(236, 190, 96, 255))
        dl.line([(22, 8), (line.size[0], 8)], fill=(214, 172, 92, 200), width=2)
        parts += [k, line]
    parts.append(gold_text(str(year), 96, weight=900))
    if ruler:
        parts.append(caps_label(ruler, 20, color=(215, 205, 182), spacing=0.06, weight="Medium", alpha=0.9))
    W = max(p.size[0] for p in parts)
    H = sum(p.size[1] for p in parts) + 4 * len(parts)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    yy = 0
    for k, p in enumerate(parts):
        x = 0 if align == "left" else (W - p.size[0]) // 2
        if align == "left" and p.size[1] > 60:   # yılın serif iç boşluğunu telafi et
            x = -int(p.size[1] * 0.10)
        out.alpha_composite(p, (max(0, x), yy))
        yy += p.size[1] + 4
    return out


def caption(title, subtitle=None):
    """Alt solda olay başlığı: kırmızı dikey çizgi + büyük harf başlık + alt satır."""
    ft = font("Inter-ExtraBold", 40)
    fs = font("Inter-Medium", 25)
    title = tr_upper(title)
    tw = ft.getlength(title) + 0.06 * 40 * len(title)
    sw = fs.getlength(subtitle) if subtitle else 0
    W, H = int(max(tw, sw) + 40), 110 if subtitle else 70
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 6, 6, H - 6], fill=(184, 33, 40, 255))
    x = 24
    for c in title:
        d.text((x, 8), c, font=ft, fill=(248, 244, 236, 255))
        x += ft.getlength(c) + 0.06 * 40
    if subtitle:
        d.text((24, 64), subtitle, font=fs, fill=(214, 204, 182, 235))
    return im


def timeline(year, start, end, marks, width=1500):
    """Alt kısımda zaman çizelgesi: ince çizgi, olay noktaları, altın ilerleme ve tutamaç."""
    H = 70
    im = Image.new("RGBA", (width, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, x1, y = 60, width - 60, 22

    def X(v):
        return x0 + (x1 - x0) * (min(max(v, start), end) - start) / (end - start)
    d.line([(x0, y), (x1, y)], fill=(120, 116, 104, 200), width=3)
    d.line([(x0, y), (X(year), y)], fill=(236, 190, 96, 255), width=5)
    for m in marks:
        xm = X(m)
        c = (236, 190, 96, 255) if m <= year else (150, 146, 134, 220)
        d.ellipse([xm - 4, y - 4, xm + 4, y + 4], fill=c)
    xh = X(year)
    d.ellipse([xh - 11, y - 11, xh + 11, y + 11], fill=(250, 236, 200, 255), outline=(236, 190, 96, 255), width=3)
    f = font("Inter-Medium", 22)
    d.text((x0, y + 18), str(start), font=f, fill=(200, 194, 180, 230))
    d.text((x1, y + 18), str(end), font=f, fill=(200, 194, 180, 230), anchor="ra")
    return im


def legend(items):
    """items: [(etiket, renk, taralı_mı)]"""
    f = font("Inter-Medium", 24)
    tiles = []
    for text, col, hatched in items:
        sw = Image.new("RGBA", (40, 26), (0, 0, 0, 0))
        d = ImageDraw.Draw(sw)
        if hatched:
            d.rounded_rectangle([0, 0, 39, 25], radius=5, fill=(70, 26, 24, 255))
            for k in range(-30, 60, 8):
                d.line([(k, 26), (k + 26, 0)], fill=col + (255,), width=3)
            m = Image.new("L", (40, 26), 0)
            ImageDraw.Draw(m).rounded_rectangle([0, 0, 39, 25], radius=5, fill=255)
            sw.putalpha(m)
        else:
            d.rounded_rectangle([0, 0, 39, 25], radius=5, fill=col + (255,))
        d.rounded_rectangle([0, 0, 39, 25], radius=5, outline=(236, 190, 96, 220), width=2)
        tw = f.getlength(text)
        t = Image.new("RGBA", (int(40 + 14 + tw + 50), 30), (0, 0, 0, 0))
        t.alpha_composite(sw, (0, 2))
        ImageDraw.Draw(t).text((54, 15), text, font=f, fill=(235, 230, 220, 240), anchor="lm")
        tiles.append(t)
    W = sum(t.size[0] for t in tiles)
    out = Image.new("RGBA", (W, 30), (0, 0, 0, 0))
    x = 0
    for t in tiles:
        out.alpha_composite(t, (x, 0))
        x += t.size[0]
    return out

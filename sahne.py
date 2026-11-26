"""
Sahne çerçevesi: bir "Shot" = birkaç ölçekte harita kanvası + kamera ana kareleri + zamanlanmış olaylar.

  - Harita (topraklar, sınırlar, taramalar) kanvaslarda çizilir; kamera kanvastan kırpar.
  - Kamera geniş açılınca daha geniş kanvasa yumuşak geçiş yapılır (yakından uzağa kesintisiz zoom).
  - Bayrak, yazı, ok, rozet, halka ve yıl kapsülü ÇIKTI üzerinde, sabit piksel boyutunda çizilir
    (konumları boylam/enlemle verilir, kamerayla birlikte hareket eder).
"""
import math
import os
import subprocess
import time

import numpy as np
from PIL import Image
from scipy import ndimage

import harita as h

OUT = (1920, 1080)
HERE = os.path.dirname(os.path.abspath(__file__))


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease_io(x):
    x = min(max(x, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * x)


def ramp(t, t0, dur):
    return ease((t - t0) / dur) if dur > 0 else float(t >= t0)


# ---------------------------------------------------------------- olaylar (çıktı üzerinde)
class FlagLabel:
    """Elmas bayrak + kalın eğik yazı. kind=None ise yalnızca yazı."""

    def __init__(self, lonlat, text, kind=None, t_in=0.5, t_out=None, size=100, text_size=50):
        self.lonlat, self.t_in, self.t_out = lonlat, t_in, t_out
        self.flag = h.diamond_flag(kind, size) if kind else None
        self.label = h.map_label(text, text_size)
        self.size = size

    def draw(self, img, t, proj):
        if t < self.t_in:
            return img
        out = 1 - ramp(t, self.t_out, 0.4) if self.t_out is not None else 1.0
        if out <= 0:
            return img
        x, y = proj(*self.lonlat)
        s = h.pop_scale((t - self.t_in) / 0.4)
        if self.flag is not None:
            img = h.stamp(img, _scaled(self.flag, s), x, y - self.size * 0.45, alpha=out)
            ly = y + self.size * 0.30
        else:
            ly = y
        return h.stamp(img, self.label, x, ly, alpha=ramp(t, self.t_in + 0.15, 0.3) * out,
                       shadow=(0.06, 0.0, 0.05, 200))


class Arrow:
    def __init__(self, p0, p1, t0, dur=1.0, t_out=None, bend=0.25, width=30, color=None):
        self.p0, self.p1, self.t0, self.dur, self.t_out = p0, p1, t0, dur, t_out
        self.bend, self.width, self.color = bend, width, color

    def draw(self, img, t, proj):
        a = ramp(t, self.t0, self.dur)
        f = 1 - ramp(t, self.t_out, 0.4) if self.t_out is not None else 1.0
        if a <= 0 or f <= 0:
            return img
        return h.curved_arrow(img, proj(*self.p0), proj(*self.p1), bend=self.bend, width=self.width,
                              color=self.color, t=a, alpha=f)


class Ripple:
    def __init__(self, p, t0, t1, size=85):
        self.p, self.t0, self.t1, self.size = p, t0, t1, size

    def draw(self, img, t, proj):
        k = ramp(t, self.t0, 0.4) * (1 - ramp(t, self.t1 - 0.4, 0.4))
        if k <= 0:
            return img
        return h.ripple(img, proj(*self.p), t * 0.8, self.size * k)


class Badge:
    def __init__(self, p, t_in, kind="ottoman", size=44, t_out=None):
        self.p, self.t_in, self.t_out = p, t_in, t_out
        self.tile = h.badge(kind, size)

    def draw(self, img, t, proj):
        if t < self.t_in:
            return img
        f = 1 - ramp(t, self.t_out, 0.4) if self.t_out is not None else 1.0
        return h.stamp(img, _scaled(self.tile, h.pop_scale((t - self.t_in) / 0.35)), *proj(*self.p), alpha=f)


class CityMarker:
    """Beyaz nokta + küçük şehir adı."""

    def __init__(self, p, text, t_in, t_out=None, size=30):
        self.p, self.t_in, self.t_out = p, t_in, t_out
        f = h.font("InterDisplay-BoldItalic", size)
        l, tp, r, b = f.getbbox(text)
        dot = int(size * 0.55)
        w, hh = dot + 10 + (r - l) + 8, max(dot, b - tp) + 12
        self.tile = Image.new("RGBA", (2 * w, hh), (0, 0, 0, 0))
        from PIL import ImageDraw
        d = ImageDraw.Draw(self.tile)
        cy = hh / 2
        d.ellipse([w - dot / 2, cy - dot / 2, w + dot / 2, cy + dot / 2], fill=(255, 255, 255, 255),
                  outline=(30, 30, 30, 255), width=3)
        d.text((w + dot / 2 + 10, cy), text, font=f, fill=(255, 255, 255, 255), anchor="lm")

    def draw(self, img, t, proj):
        if t < self.t_in:
            return img
        f = 1 - ramp(t, self.t_out, 0.4) if self.t_out is not None else 1.0
        x, y = proj(*self.p)
        return h.stamp(img, _scaled(self.tile, h.pop_scale((t - self.t_in) / 0.35)), x, y,
                       alpha=f, shadow=(0.03, 0.0, 0.02, 200))


class GoldLabel:
    """Altın stil: ana devlet için altın gradyanlı serif yazı (çok satır için \\n)."""

    def __init__(self, lonlat, text, t_in=0.5, t_out=None, size=58, spacing=0.02):
        self.lonlat, self.t_in, self.t_out = lonlat, t_in, t_out
        self.tile = h.gold_text(text, size, spacing=spacing)

    def draw(self, img, t, proj):
        if t < self.t_in:
            return img
        f = ramp(t, self.t_in, 0.6) * (1 - ramp(t, self.t_out, 0.5) if self.t_out is not None else 1.0)
        if f <= 0:
            return img
        x, y = proj(*self.lonlat)
        sc = 0.94 + 0.06 * ramp(t, self.t_in, 0.6)
        return h.stamp(img, _scaled(self.tile, sc), x, y, alpha=f, shadow=(0, 0, 0, 0))


class CapsLabel:
    """Altın stil: komşu devletler için küçük harf aralıklı yazı."""

    def __init__(self, lonlat, text, t_in=0.5, t_out=None, size=22):
        self.lonlat, self.t_in, self.t_out = lonlat, t_in, t_out
        self.tile = h.caps_label(text, size)

    def draw(self, img, t, proj):
        if t < self.t_in:
            return img
        f = ramp(t, self.t_in, 0.5) * (1 - ramp(t, self.t_out, 0.5) if self.t_out is not None else 1.0)
        if f <= 0:
            return img
        return h.stamp(img, self.tile, *proj(*self.lonlat), alpha=f, shadow=(0.08, 0, 0.03, 160))


class City:
    """Altın stil: şehir noktası (başkent için altın yıldız) + ad."""

    def __init__(self, lonlat, text, t_in=0.5, t_out=None, star=False, size=26):
        self.lonlat, self.t_in, self.t_out = lonlat, t_in, t_out
        self.tile = h.city_tile(text, size, star)

    def draw(self, img, t, proj):
        if t < self.t_in:
            return img
        f = 1 - ramp(t, self.t_out, 0.4) if self.t_out is not None else 1.0
        if f <= 0:
            return img
        return h.stamp(img, _scaled(self.tile, h.pop_scale((t - self.t_in) / 0.35)), *proj(*self.lonlat),
                       alpha=f, shadow=(0.05, 0, 0.03, 200))


class Caption:
    """Altın stil: alt solda olay başlığı ('1302 · BAFEUS SAVAŞI'), soldan kayarak girer."""

    def __init__(self, t_in, t_out, title, subtitle=None):
        self.t_in, self.t_out = t_in, t_out
        self.tile = h.caption(title, subtitle)

    def draw(self, img, t, proj):
        if t < self.t_in or t > self.t_out + 0.6:
            return img
        a = ramp(t, self.t_in, 0.5) * (1 - ramp(t, self.t_out, 0.5))
        if a <= 0:
            return img
        x = 80 - 40 * (1 - ramp(t, self.t_in, 0.5)) + self.tile.size[0] / 2
        return h.stamp(img, self.tile, x, OUT[1] - 250, alpha=a, shadow=(0.03, 0, 0.02, 180))


class Medallion:
    """
    Kullanıcının görseli için Kingsmap tarzı madalyon. Dosya yoksa sessizce atlanır (uyarı yazılır).
      shape: "circle" (nesne/sahne) veya "diamond" (portre)
      offset: konuma göre piksel kaydırma (işaretin/yazının üstünü kapatmamak için)
    """

    def __init__(self, path, lonlat, t_in, t_out=None, size=150, shape="circle", offset=(0, 0)):
        self.lonlat, self.t_in, self.t_out, self.offset = lonlat, t_in, t_out, offset
        self.tile = None
        if os.path.exists(path):
            self.tile = h.medallion(path, size, shape)
        else:
            print(f"  [madalyon] görsel yok, atlandı: {os.path.relpath(path, HERE)}", flush=True)

    def draw(self, img, t, proj):
        if self.tile is None or t < self.t_in:
            return img
        f = 1 - ramp(t, self.t_out, 0.4) if self.t_out is not None else 1.0
        if f <= 0:
            return img
        x, y = proj(*self.lonlat)
        return h.stamp(img, _scaled(self.tile, h.pop_scale((t - self.t_in) / 0.4)), x + self.offset[0],
                       y + self.offset[1], alpha=f, shadow=(0.07, 0.02, 0.05, 190))


def _scaled(tile, s):
    if s <= 0:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    return tile.resize((max(1, int(tile.size[0] * s)), max(1, int(tile.size[1] * s))), Image.BICUBIC)


# ---------------------------------------------------------------- shot
class Shot:
    """
    canvases: [(merkez, genişlik_derece, (W,H))] — küçükten büyüğe (yakından uzağa)
    colors:   {Cliopatria adı: renk}
    base_year: başlangıç haritası yılı
    steps:    [(önceki_yıl, sonraki_yıl, başlangıç_sn, bitiş_sn)] — toprak geçişleri
    hatches:  [(t0, t1, maske_fonksiyonu(scene, lab) -> bool dizisi, renk, köken_lonlat)]
              — taralı bölge, kökenden dışa doğru açılır
    camera:   [(sn, (boylam, enlem), genişlik)] ana kareleri
    events:   FlagLabel/Arrow/Ripple/Badge listesi
    year_fn:  t -> gösterilecek yıl (None ise geçişlerden hesaplanır); pill=False ise kapsül yok
    """

    def __init__(self, name, duration, canvases, colors, base_year, steps=(), hatches=(), camera=(),
                 events=(), year_fn=None, pill=True, polities="polities_1200_1700.geojson", data=None,
                 time_scale=1.0, style="kingsmap", glow=None, ruler=None, kicker=None, timeline=None, legend=None,
                 header_pos="left"):
        # style="altin": koyu lacivert/altın stil (kanalın Shorts'u). ruler: hükümdar satırı, kicker: üst küçük başlık,
        # timeline: (başlangıç, bitiş, [işaret yılları]), legend: [(etiket, renk, taralı_mı)]
        self.style, self.ruler, self.kicker, self.timeline, self.legend = style, ruler, kicker, timeline, legend
        self.header_pos = header_pos  # "left" | "right": yıl başlığı köşesi (önemli harita alanını kapatmasın)
        h.use_style(style)
        # time_scale: gerçek süre / tasarım süresi. Tüm zamanlamalar (kamera, olaylar, geçişler) aynı oranda kayar.
        self.name, self.duration, self.time_scale = name, duration * time_scale, time_scale
        self.steps, self.hatches, self.camera, self.events = list(steps), list(hatches), list(camera), list(events)
        self.year_fn, self.pill, self.base_year = year_fn, pill, base_year
        data = data or os.path.join(HERE, "veri")
        t0 = time.time()
        self.cvs = []
        for center, width, size in canvases:
            v = h.View(center=center, width_deg=width, size=size)
            sc = h.Scene(v, os.path.join(data, "ne"), os.path.join(HERE, polities), os.path.join(data, "terrain"), colors,
                         glow=glow)
            self.cvs.append(self._prepare(sc))
        print(f"[{name}] katmanlar hazır {time.time() - t0:.1f} sn", flush=True)

    # -- hazırlık
    def _prepare(self, sc):
        years = [self.base_year] + [s[1] for s in self.steps]
        comp = {y: sc.compose(sc.labels(y)).astype(np.float32) for y in years}
        H, W = sc.land.shape
        trans = []
        for step in self.steps:
            y0, y1, s0, s1 = step[:4]
            origin = step[4] if len(step) > 4 else None  # renksiz devletlerin yayılma noktası
            l0, l1 = sc.labels(y0), sc.labels(y1)
            changed = l0 != l1
            changed_px = changed | np.any(np.abs(comp[y0] - comp[y1]) > 0.5, axis=2)
            d = np.full((H, W), -1.0, np.float32)
            norm = np.ones((H, W), np.float32)
            for X in np.unique(l1[changed_px]):
                tgt = changed_px & (l1 == X)
                if X > 0 and (l0 == X).any() and X in [sc.ids.get(n) for n in sc.colors]:
                    dx = ndimage.distance_transform_edt(l0 != X).astype(np.float32)
                    d[tgt] = dx[tgt]
                    m = changed & (l1 == X)
                    norm[tgt] = dx[m].max() if m.any() else 1.0
            rest = changed_px & (d < 0)
            if origin is not None and rest.any():
                ox, oy = sc.view.project(*origin)
                ry, rx = np.nonzero(rest)
                rd = np.hypot(rx - ox, ry - oy).astype(np.float32)
                d[ry, rx] = rd
                norm[ry, rx] = rd.max()
            idx = np.nonzero(changed_px)
            main = sc.ids.get(next(iter(sc.colors)), -1)  # ilk renk = ana devlet (parlayan kenar)
            trans.append((y0, y1, s0, s1, idx, d[idx], norm[idx], l1[idx] == main))
        hatch = []
        for t0, t1, mask_fn, color, origin in self.hatches:
            y = self._year_map_at(t0 + 1e-3)
            lab = sc.labels(y)
            m = mask_fn(sc, lab)
            alt = sc.compose(lab, hatch=(m, color)).astype(np.float32)
            ox, oy = sc.view.project(*origin)
            idx = np.nonzero(m)
            dist = np.hypot(idx[1] - ox, idx[0] - oy).astype(np.float32)
            hatch.append((t0, t1, idx, dist, float(dist.max()) if dist.size else 1.0, alt))
        return {"sc": sc, "comp": comp, "trans": trans, "hatch": hatch, "cache": {}}

    def _year_map_at(self, t):
        y = self.base_year
        for y0, y1, s0, s1, *_ in self.steps:
            if t >= s1:
                y = y1
        return y

    def year_at(self, t):
        if self.year_fn:
            return self.year_fn(t)
        y = self.base_year
        for y0, y1, s0, s1, *_ in self.steps:
            if t >= s1:
                y = y1
            elif t > s0:
                return y0 + (y1 - y0) * ease((t - s0) / (s1 - s0))
        return y

    # -- kanvas görüntüsü
    def _canvas_image(self, c, t):
        active_tr = [tr for tr in c["trans"] if tr[2] < t < tr[3]]
        active_h = [hh for hh in c["hatch"] if t > hh[0]]
        key = None
        if not active_tr and all(t >= hh[1] for hh in active_h):
            key = (self._year_map_at(t), len(active_h))
            if key in c["cache"]:
                return c["cache"][key]
        y = self._year_map_at(t)
        img = None
        for y0, y1, s0, s1, idx, d, norm, is_main in active_tr:
            p = ease((t - s0) / (s1 - s0))
            fe = 22.0 * c["sc"].view.W / 2880
            r = p * (norm + fe)
            al = np.where(d >= 0, np.clip((r - d) / fe, 0, 1), float(p >= 0.5))
            glow = np.exp(-((d - r + fe / 2) / fe) ** 2) * 70 * (al > 0) * is_main * (d >= 0)
            img = c["comp"][y0].copy()
            gcol = np.array(h.STYLE.get("glow_color", (255, 255, 255)), np.float32) / 255.0
            img[idx] = c["comp"][y0][idx] * (1 - al[:, None]) + c["comp"][y1][idx] * al[:, None] + glow[:, None] * gcol
        if img is None:
            img = c["comp"][y].copy() if active_h else c["comp"][y]
        for t0, t1, idx, dist, dmax, alt in active_h:
            p = ease((t - t0) / (t1 - t0))
            fe = 30.0
            al = np.clip((p * (dmax + fe) - dist) / fe, 0, 1)[:, None]
            if img is c["comp"][y]:
                img = img.copy()
            img[idx] = img[idx] * (1 - al) + alt[idx] * al
        pil = h.to_image(img)
        if key is not None:
            c["cache"][key] = pil
        return pil

    # -- kamera
    def cam_at(self, t):
        ks = self.camera
        if t <= ks[0][0]:
            k = ks[0]
            return k[1], k[2]
        for (ta, ca, wa), (tb, cb, wb) in zip(ks, ks[1:]):
            if t <= tb:
                p = ease_io((t - ta) / (tb - ta))
                lw = math.log(wa) + (math.log(wb) - math.log(wa)) * p  # zoom'da logaritmik geçiş
                return (ca[0] + (cb[0] - ca[0]) * p, ca[1] + (cb[1] - ca[1]) * p), math.exp(lw)
        k = ks[-1]
        return k[1], k[2]

    def frame(self, t_real):
        t = t_real / self.time_scale
        self._t = t
        center, width = self.cam_at(t)
        view = h.View(center=center, width_deg=width, size=OUT)
        # kamera alanını yeterli çözünürlükte kapsayan en yakın kanvası seç, sınırda yumuşak geçiş
        weights = []
        vcx, vcy = view.x0 + view.wpx / 2, view.y0 + view.hpx / 2
        for c in self.cvs:
            cv = c["sc"].view
            ccx, ccy = cv.x0 + cv.wpx / 2, cv.y0 + cv.hpx / 2
            # kamera alanı kanvasın ne kadarını kaplıyor (konum dahil); 1'den büyükse sığmaz
            fit = max((abs(vcx - ccx) + view.wpx / 2) / (cv.wpx / 2), (abs(vcy - ccy) + view.hpx / 2) / (cv.hpx / 2))
            weights.append(fit)
        chosen = len(self.cvs) - 1
        for i, fit in enumerate(weights):
            if fit <= 1.0:
                chosen = i
                break
        out = self._render_canvas(self.cvs[chosen], view)
        fit = weights[chosen]
        if chosen + 1 < len(self.cvs) and fit > 0.85:
            a = ease((fit - 0.85) / 0.15)
            other = self._render_canvas(self.cvs[chosen + 1], view)
            out = Image.blend(out, other, a)
        img = out.convert("RGBA")
        for ev in self.events:
            img = ev.draw(img, t, view.project)
        if self.style == "altin":
            return self._hud_altin(img, t).convert("RGB")
        if self.pill:
            ps = h.pop_scale(t / 0.4) if t < 0.4 else 1.0
            pill = h.year_pill(int(round(self.year_at(t))), 76)
            img = h.stamp(img, _scaled(pill, ps), OUT[0] / 2, OUT[1] - 78, shadow=(0.08, 0, 0.04, 140))
        return img.convert("RGB")

    def _hud_altin(self, img, t):
        # üst ve altta okunurluk için koyu geçiş
        if not hasattr(self, "_grad"):
            g = np.zeros((OUT[1], 1), np.float32)
            yy = np.arange(OUT[1])
            g[:, 0] = np.clip(1 - yy / 300, 0, 1) ** 1.6 * 0.55 + np.clip((yy - (OUT[1] - 300)) / 300, 0, 1) ** 1.6 * 0.85
            a2 = np.repeat(g, OUT[0], axis=1)
            xx = np.arange(OUT[0])[None, :]
            cx = xx if self.header_pos == "left" else (OUT[0] - xx)
            corner = np.clip(1 - np.hypot(cx / 900, yy[:, None] / 330), 0, 1) ** 1.4 * 0.75  # başlık köşesi
            a = (np.clip(a2 + corner, 0, 0.92) * 255).astype(np.uint8)
            self._grad = Image.new("RGBA", OUT, (4, 6, 10, 0))
            self._grad.putalpha(Image.fromarray(a))
        img.alpha_composite(self._grad)
        yr = int(round(self.year_at(t)))
        hd = h.header(yr, self.ruler, self.kicker)
        hx = 70 + hd.size[0] / 2 if self.header_pos == "left" else OUT[0] - 70 - hd.size[0] / 2
        img = h.stamp(img, hd, hx, 40 + hd.size[1] / 2, alpha=ramp(t, 0, 0.5), shadow=(0, 0, 0, 0))
        if self.timeline:
            st, en, marks = self.timeline
            tl = h.timeline(yr, st, en, marks)
            img = h.stamp(img, tl, OUT[0] / 2, OUT[1] - 58, shadow=(0, 0, 0, 0))
        if self.legend:
            lg = h.legend(self.legend)
            img = h.stamp(img, lg, OUT[0] / 2, OUT[1] - 120, alpha=ramp(t, 0.3, 0.5), shadow=(0, 0, 0, 0))
        return img

    def _render_canvas(self, c, view):
        cv = c["sc"].view
        l, tp = (view.x0 - cv.x0) * cv.k, (view.y0 - cv.y0) * cv.k
        box = (l, tp, l + view.wpx * cv.k, tp + view.hpx * cv.k)
        return self._canvas_image(c, self._t).resize(OUT, Image.LANCZOS, box=box)

    def render(self, path, fps=30, stills=None):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        if stills:
            outs = []
            for s in stills:
                p = path.replace(".mp4", f"_{s:04.1f}s.png")
                self.frame(s * self.time_scale).save(p)  # kare saniyeleri tasarım zamanıdır
                outs.append(p)
            return outs
        t0 = time.time()
        n = int(round(self.duration * fps))
        ff = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT[0]}x{OUT[1]}",
             "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p",
             path], stdin=subprocess.PIPE)
        for i in range(n):
            ff.stdin.write(self.frame(i / fps).tobytes())
        ff.stdin.close()
        ff.wait()
        print(f"[{self.name}] {n} kare -> {path} ({time.time() - t0:.0f} sn)", flush=True)
        return path


def concat(paths, out, xfade=0.5, fps=30, audio=None, music=None, lead=0.4, music_db=-20):
    """
    Sahneleri kısa çapraz geçişlerle birleştir.
    audio: sahne başına ses dosyası listesi (None olabilir); her ses kendi sahnesinin başına (+lead sn) yerleşir.
    music: isteğe bağlı fon müziği (döngüye alınır, sona doğru kısılır).
    """
    durs = [float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                           "-of", "csv=p=0", p]).strip()) for p in paths]
    inputs = sum((["-i", p] for p in paths), [])
    chain, last, offset = [], "[0:v]", 0.0
    starts = [0.0]
    for i in range(1, len(paths)):
        offset += durs[i - 1] - xfade
        starts.append(offset)
        lbl = f"[v{i}]"
        chain.append(f"{last}[{i}:v]xfade=transition=fade:duration={xfade}:offset={offset:.3f}{lbl}")
        last = lbl
    if len(paths) == 1:
        chain.append("[0:v]null[v0]")
        last = "[v0]"
    total = starts[-1] + durs[-1]
    maps = ["-map", last]
    n_in = len(paths)
    amix = []
    for i, a in enumerate(audio or []):
        if a:
            inputs += ["-i", a]
            ms = int((starts[i] + lead) * 1000)
            chain.append(f"[{n_in}:a]aresample=48000,adelay={ms}|{ms}[a{i}]")
            amix.append(f"[a{i}]")
            n_in += 1
    if music:
        inputs += ["-stream_loop", "-1", "-i", music]
        chain.append(f"[{n_in}:a]aresample=48000,volume={music_db}dB,atrim=0:{total:.2f},"
                     f"afade=t=out:st={max(0, total - 3):.2f}:d=3[mus]")
        amix.append("[mus]")
        n_in += 1
    if amix:
        chain.append(f"{''.join(amix)}amix=inputs={len(amix)}:normalize=0:duration=longest,atrim=0:{total:.2f}[aout]")
        maps += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(chain),
                           *maps, "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
                           "-r", str(fps), "-movflags", "+faststart", out])
    return out

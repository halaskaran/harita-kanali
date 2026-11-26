"""
Haritada Osmanlı İmparatorluğu — Kanca + Bölüm 1 (Selçuklu'nun çöküşünden Bursa'ya)

Senaryo metni ve kaynaklar: senaryo/bolum1.md (bu dosyadaki NARRATION ile aynı)

  python3 bolum1.py                       # tüm sahneler -> cikti/bolum1.mp4 + cikti/bolum1.srt
  python3 bolum1.py --only B,C            # yalnızca seçili sahneler
  python3 bolum1.py --still "A:2,12;D:20" # seçili saniyelerden PNG (hızlı kontrol)
"""
import argparse
import os

import numpy as np

import harita as h
import glob
import subprocess

from sahne import (Arrow, Badge, Caption, CapsLabel, City, CityMarker, FlagLabel, GoldLabel, Medallion,
                   Ripple, Shot, concat, HERE)

P = h.PALETTE
# Bölüm boyunca sabit renkler (bir devletin rengi video boyunca değişmez)
C_OSM, C_BIZ, C_SEL, C_KAR = P["kirmizi"], P["mor"], P["turuncu"], P["pembe"]
C_MOG = (52, 112, 106)  # koyu deniz yeşili: turuncu Selçuklu ile güçlü karşıtlık (taramada okunur)

SOGUT = (30.18, 40.02)
BURSA = (29.06, 40.19)
IZNIK = (29.72, 40.43)
IZMIT = (29.92, 40.77)
ISTANBUL = (28.98, 41.01)
KOSEDAG = (38.9, 40.1)       # Sivas–Erzincan arası; savaş yerinin tam konumu tartışmalı
BAFEUS = (29.75, 40.66)      # İzmit yakını; tam yeri bilinmiyor (yaklaşık)
VIYANA = (16.37, 48.21)
BUDIN = (19.04, 47.50)

NARRATION = {
    "A": ["1300'lerin başı. Anadolu'nun kuzeybatısında, Bizans sınırında, haritada zor seçilen küçük bir beylik.",
          "İki yüz yıldan biraz fazla bir süre sonra bu beyliğin toprakları Mısır'dan Tuna'ya uzanıyordu.",
          "1529'da orduları Viyana önündeydi.",
          "Küçük bir sınır beyliği nasıl üç kıtaya yayılan bir imparatorluğa dönüştü? Ve neden sonunda çöktü?",
          "Osmanlı İmparatorluğu'nun bütün hikâyesi, haritada."],
    "B": ["Hikâye Osman'dan yarım yüzyıl önce başlıyor.",
          "13. yüzyılın ortasında Anadolu'nun büyük kısmı Anadolu Selçuklu Devleti'nin elindeydi. Doğudan ise Moğollar ilerliyordu.",
          "26 Haziran 1243'te Kösedağ'da Moğol ordusu Selçuklu ordusunu ağır bir yenilgiye uğrattı.",
          "Selçuklular, Moğollara bağlı ve vergi veren bir devlete dönüştü."],
    "C": ["Moğol egemenliği altında Selçuklu otoritesi giderek zayıfladı.",
          "13. yüzyılın sonlarında Anadolu'da Türkmen beyleri kendi beyliklerini kurmaya başladı: Karamanoğulları, Germiyanoğulları, Aydınoğulları, Menteşeoğulları ve daha birçoğu.",
          "Selçuklu Devleti 14. yüzyılın ilk yıllarında tarih sahnesinden çekildi.",
          "Bu beyliklerden biri, en küçüklerinden biriydi ve Bizans sınırında yer alıyordu."],
    "D": ["Söğüt ve çevresindeki bu beyliğin başında Osman Bey vardı.",
          "Osmanlı kroniklerine göre babası Ertuğrul Gazi, Kayı boyundan küçük bir topluluğun lideriydi. Rivayete göre Selçuklu sultanı onlara Söğüt'ü yurt olarak vermişti.",
          "Ancak bu kroniklerin en eskisi, olaylardan yaklaşık yüz yıl sonra yazıldı; tarihçiler bu anlatıları dikkatle değerlendiriyor.",
          "Kesin olan şu: Osman'ın beyliği, Bizans sınırında akınlarla büyüyordu."],
    "E": ["Bizans bu tehdidi ciddiye almaya başladı.",
          "II. Andronikos'un generali Muzalon komutasındaki Bizans birliği, İzmit yakınlarındaki Bafeus'ta Osman'ın kuvvetleriyle karşılaştı.",
          "Çoğu kaynak bu çatışmayı 27 Temmuz 1302'ye tarihlendiriyor; bazı tarihçiler ise 1301'i savunuyor.",
          "Osman kazandı. Bizans, Bithynia kırsalının denetimini büyük ölçüde kaybetti; ancak surlarla çevrili şehirler bir süre daha direndi."],
    "F": ["Osman'ın oğlu Orhan döneminde, uzun bir kuşatmanın ardından 1326'da Bursa Osmanlıların eline geçti. 1331'de İznik düştü.",
          "Osman'ın ölüm tarihi tartışmalı; kaynaklar 1323-24 ile 1326 arasında farklı tarihler veriyor.",
          "Küçük beylik artık bir devlete dönüşüyordu ve gözü Marmara'nın öte yanındaydı."],
}
WPS = 2.2  # seslendirme hızı (kelime/sn) — gerçek kayıttan sonra sahne süreleri buna göre ayarlanır


def dur(key, extra=1.8):
    words = sum(len(s.split()) for s in NARRATION[key])
    return round(words / WPS + extra, 1)


def hatch_ellipse(name, center, rx, ry):
    """Bir devletin, merkez etrafındaki elips içinde kalan kısmı (bölge sınırı yerine yumuşak kenar)."""
    def fn(sc, lab):
        lon, lat = sc.lonlat_grid()
        inside = ((lon - center[0]) / rx) ** 2 + ((lat - center[1]) / ry) ** 2 <= 1
        return (lab == sc.ids.get(name, -1)) & inside
    return fn


def hatch_region(name, lon_min=-180, lon_max=180, lat_min=-90, lat_max=90):
    def fn(sc, lab):
        lon, lat = sc.lonlat_grid()
        box = (lon >= lon_min) & (lon <= lon_max) & (lat >= lat_min) & (lat <= lat_max)
        return (lab == sc.ids.get(name, -1)) & box
    return fn


STYLE = "altin"
KICKER = "Bölüm 1 · Kuruluş"
TIMELINE = (1240, 1922, [1243, 1302, 1326, 1331, 1453, 1529])
# altın stil renkleri (kanalın Shorts'undan): ana devlet koyu kırmızı, diğerleri kısık
A_OSM = (184, 33, 40)       # #B82128
A_BIZ = (96, 74, 120)       # kısık mor
A_SEL = (150, 94, 46)       # kısık turuncu-kahve
A_MOG = (74, 111, 94)       # #4A6F5E (Shorts'taki Safevi yeşili)
A_ILH = (74, 111, 94)
A_KAR = (112, 66, 74)
LEG_OSM = [("Osmanlı toprakları", A_OSM, False)]


def common(**kw):
    kw.setdefault("style", STYLE)
    kw.setdefault("kicker", KICKER)
    kw.setdefault("timeline", TIMELINE)
    return kw


def shot_A():
    d = dur("A")
    return Shot("A_kanca", d, **common(
        canvases=[((30.0, 40.05), 7.0, (2880, 1620)), ((27.5, 39.5), 20.0, (3840, 2160)),
                  ((22.5, 41.0), 58.0, (3840, 2160))],
        colors={"Ottoman Empire": A_OSM, "Byzantine Empire": A_BIZ},
        base_year=1310,
        steps=[(1310, 1362, 9.4, 11.4), (1362, 1453, 11.6, 13.8), (1453, 1520, 14.0, 16.4),
               (1520, 1529, 16.6, 17.6)],
        camera=[(0, (30.1, 40.1), 6.6), (3.6, (30.05, 40.1), 6.2), (8.8, (24.0, 40.5), 47.0),
                (d, (22.5, 42.3), 44.0)],
        kicker="Osmanlı İmparatorluğu",
        legend=LEG_OSM,
        events=[City(SOGUT, "Söğüt", 0.4, t_out=4.0),
                GoldLabel((30.75, 40.32), "Osmanlı\nBeyliği", t_in=0.8, t_out=4.2, size=50),
                CapsLabel((29.3, 41.05), "Bizans\nİmparatorluğu", t_in=1.3, t_out=4.2),
                City(ISTANBUL, "İstanbul", 13.4, star=True),
                Caption(13.4, 16.0, "1453 · İstanbul'un fethi", "Bizans İmparatorluğu sona erdi"),
                GoldLabel((33.5, 38.7), "Osmanlı\nİmparatorluğu", t_in=14.4, size=56),
                City(VIYANA, "Viyana", 17.9),
                Arrow(BUDIN, VIYANA, 17.8, 0.9, bend=0.3, width=24),
                Ripple(VIYANA, 18.4, d, size=70),
                Caption(18.4, d, "1529 · Viyana kuşatması", "Osmanlı orduları Orta Avrupa'da")]))


def shot_B():
    d = dur("B")
    return Shot("B_kosedag", d, **common(
        canvases=[((36.0, 39.3), 22.0, (3840, 2160))],
        colors={"Sultanate of Rum": A_SEL, "Mongol Empire": A_MOG},
        base_year=1243, year_fn=lambda t: 1243,
        ruler="Selçuklu Sultanı: II. Gıyaseddin Keyhüsrev",
        hatches=[(14.6, 18.0, lambda sc, lab: lab == sc.ids["Sultanate of Rum"], A_MOG, KOSEDAG)],
        camera=[(0, (35.0, 39.3), 19.0), (d, (36.0, 39.4), 16.5)],
        legend=[("Anadolu Selçuklu", A_SEL, False), ("Moğol egemenliği", A_MOG, True)],
        events=[GoldLabel((32.6, 38.7), "Anadolu\nSelçuklu Devleti", t_in=4.0, size=46),
                CapsLabel((43.0, 41.9), "Moğollar", t_in=6.0, size=26),
                CapsLabel((29.0, 40.6), "İznik\nİmparatorluğu", t_in=4.6),
                Arrow((43.2, 40.6), KOSEDAG, 7.0, 1.2, bend=0.25, width=30),
                Ripple(KOSEDAG, 8.6, 15.0, size=90),
                City(KOSEDAG, "Kösedağ", 8.8, t_out=15.0),
                Caption(8.8, 14.2, "1243 · Kösedağ Savaşı", "Moğollar Selçuklu ordusunu yendi"),
                Caption(14.8, d, "Moğol egemenliği", "Selçuklular vergi veren bir devlete dönüştü")]))


def shot_C():
    d = dur("C")
    return Shot("C_beylikler", d, **common(header_pos="right",
        canvases=[((30.4, 39.9), 9.5, (2880, 1620)), ((32.5, 39.3), 19.0, (3840, 2160))],
        colors={"Ottoman Empire": A_OSM, "Byzantine Empire": A_BIZ, "Ilkhanate": A_ILH,
                "Sultanate of Rum": A_SEL, "Beylik of Karaman": A_KAR},
        base_year=1294,
        steps=[(1294, 1310, 5.5, 10.5, (34.5, 38.6))],
        year_fn=lambda t: 1294 + 6 * min(max((t - 5.5) / 5.0, 0), 1),
        camera=[(0, (32.5, 39.3), 17.0), (19.0, (32.3, 39.3), 15.5), (d - 1.0, (30.3, 39.9), 8.4),
                (d, (30.3, 39.9), 8.2)],
        legend=LEG_OSM,
        events=[CapsLabel((38.6, 39.0), "İlhanlı", t_in=0.8, t_out=19.0, size=26),
                CapsLabel((28.9, 41.05), "Bizans\nİmparatorluğu", t_in=1.4),
                Caption(11.0, 18.6, "Anadolu beylikleri", "Selçuklu otoritesi dağılıyor"),
                CapsLabel((33.4, 37.25), "Karamanoğulları", t_in=11.5, t_out=18.5),
                CapsLabel((29.8, 39.05), "Germiyanoğulları", t_in=12.6, t_out=18.5),
                CapsLabel((27.6, 37.95), "Aydınoğulları", t_in=13.7, t_out=18.5, size=20),
                CapsLabel((28.4, 37.15), "Menteşeoğulları", t_in=14.6, t_out=18.5, size=20),
                GoldLabel((31.15, 40.3), "Osmanlı\nBeyliği", t_in=d - 5.5, size=48),
                Ripple(SOGUT, d - 5.8, d, size=60)]))


def shot_D():
    d = dur("D")
    return Shot("D_osman", d, **common(header_pos="right",
        canvases=[((29.9, 40.1), 7.0, (2880, 1620))],
        colors={"Ottoman Empire": A_OSM, "Byzantine Empire": A_BIZ},
        base_year=1310, year_fn=lambda t: 1300,
        ruler="Osmanlı Beyi: Osman Bey",
        camera=[(0, (30.0, 40.05), 5.6), (d, (29.85, 40.2), 4.7)],
        legend=LEG_OSM,
        events=[City(SOGUT, "Söğüt", 0.6),
                GoldLabel((30.85, 40.3), "Osmanlı\nBeyliği", t_in=1.4, size=52),
                CapsLabel((29.45, 40.98), "Bizans\nİmparatorluğu", t_in=2.6, size=24),
                Caption(4.0, 11.0, "Ertuğrul ve Söğüt", "Osmanlı kroniklerindeki anlatı (rivayet)"),
                Arrow((30.05, 40.15), IZNIK, d - 9.0, 0.9, t_out=d - 0.6, bend=-0.2, width=22),
                Arrow((30.0, 40.05), BURSA, d - 8.3, 0.9, t_out=d - 0.6, bend=0.25, width=22),
                Arrow((30.35, 40.25), IZMIT, d - 7.6, 0.9, t_out=d - 0.6, bend=0.2, width=22),
                Caption(d - 9.0, d, "Sınırda akınlar", "Bizans topraklarına doğru")]))


def shot_E():
    d = dur("E")
    return Shot("E_bafeus", d, **common(header_pos="right",
        canvases=[((29.8, 40.3), 7.0, (2880, 1620))],
        colors={"Ottoman Empire": A_OSM, "Byzantine Empire": A_BIZ},
        base_year=1310, year_fn=lambda t: 1302,
        ruler="Osmanlı Beyi: Osman Bey",
        hatches=[(d - 11.5, d - 7.5, hatch_ellipse("Byzantine Empire", (29.55, 40.42), 1.35, 0.62), A_OSM, BAFEUS)],
        camera=[(0, (29.85, 40.2), 4.7), (d, (29.6, 40.4), 4.3)],
        legend=LEG_OSM + [("Bizans denetimi zayıfladı", A_OSM, True)],
        events=[GoldLabel((30.85, 40.3), "Osmanlı\nBeyliği", t_in=0.3, size=52),
                CapsLabel((29.45, 40.98), "Bizans\nİmparatorluğu", t_in=0.5, size=24),
                Arrow((28.95, 40.95), (29.65, 40.68), 3.0, 1.0, t_out=12.0, bend=0.25, width=24,
                      color=(235, 232, 225)),
                Arrow((30.15, 40.08), (29.8, 40.58), 4.6, 1.0, t_out=12.0, bend=-0.3, width=26),
                Ripple(BAFEUS, 6.0, 14.0, size=90),
                City(BAFEUS, "Bafeus", 6.2, t_out=14.0),
                Caption(6.2, 14.0, "1302 · Bafeus Savaşı", "Bazı tarihçilere göre 1301"),
                City(BURSA, "Bursa", d - 6.0),
                City(IZNIK, "İznik", d - 5.6),
                City(IZMIT, "İzmit", d - 5.2),
                Caption(d - 6.0, d, "Surlu şehirler direniyor", "Bursa, İznik ve İzmit Bizans'ta")]))


def shot_F():
    d = dur("F")
    return Shot("F_bursa", d, **common(header_pos="right",
        canvases=[((29.5, 40.3), 9.5, (2880, 1620))],
        colors={"Ottoman Empire": A_OSM, "Byzantine Empire": A_BIZ},
        base_year=1310,
        steps=[(1310, 1330, 3.4, 6.6), (1330, 1340, 7.2, 9.6)],
        ruler="Osmanlı Beyi: Orhan Bey",
        camera=[(0, (29.6, 40.4), 4.3), (11.0, (29.4, 40.35), 6.0), (d, (28.6, 40.5), 6.6)],
        legend=LEG_OSM,
        events=[GoldLabel((30.85, 40.3), "Osmanlı\nBeyliği", t_in=0.3, size=52),
                CapsLabel((29.45, 40.98), "Bizans\nİmparatorluğu", t_in=0.5, size=24),
                Arrow((30.1, 40.3), (29.2, 40.24), 0.8, 1.0, t_out=3.4, bend=-0.3, width=26),
                Ripple(BURSA, 1.4, 5.6, size=85),
                City(BURSA, "Bursa", 5.3, star=True),
                Caption(5.3, 8.0, "1326 · Bursa'nın fethi", "Bursa beyliğin merkezi oldu"),
                City(IZNIK, "İznik", 8.0),
                Caption(8.2, 11.5, "1331 · İznik'in fethi", None),
                Arrow((28.7, 40.3), (26.9, 40.55), d - 4.5, 1.2, bend=-0.3, width=30)]))


SHOTS = {"A": shot_A, "B": shot_B, "C": shot_C, "D": shot_D, "E": shot_E, "F": shot_F}

# ---------------------------------------------------------------- kullanıcının görselleri ve sesi
# Görseller: gorseller/<ad>.png (kare, ~1024 px, resim tarzı). Dosya yoksa o madalyon atlanır.
# (dosya, konum, giriş sn, çıkış sn, biçim, piksel kaydırma) — zamanlar tasarım zamanıdır (ses gelince otomatik ölçeklenir)
GORSEL = os.path.join(HERE, "gorseller")
MEDALLIONS = {
    "A": [("viyana_kusatmasi", VIYANA, 18.6, None, "circle", (-150, 40))],
    "B": [("selcuklu_sultani", (32.6, 38.6), 4.4, None, "diamond", (0, -120)),
          ("mogol_suvarisi", (43.0, 41.9), 6.4, None, "circle", (-10, 130)),
          ("kosedag_savasi", KOSEDAG, 9.2, 15.0, "circle", (0, -150))],
    "C": [("turkmen_beyi", (31.0, 38.3), 11.3, 18.5, "circle", (0, 0))],
    "D": [("osman_bey", SOGUT, 1.0, None, "diamond", (-190, 20)),
          ("kronik", (28.4, 39.75), 11.5, 21.0, "circle", (0, 0))],
    "E": [("bizans_askerleri", (28.95, 40.95), 3.2, 12.0, "circle", (-60, -130)),
          ("bafeus_savasi", BAFEUS, 6.6, 14.0, "circle", (0, -160))],
    "F": [("orhan_gazi", (30.75, 40.18), 0.7, None, "diamond", (0, -190)),
          ("bursa_kusatmasi", BURSA, 1.6, 6.0, "circle", (0, -160))],
}


def audio_for(key):
    """ses/bolum1_<sahne>.(mp3|wav|m4a|ogg) varsa yolunu döndür."""
    for f in sorted(glob.glob(os.path.join(HERE, "ses", f"bolum1_{key}.*"))):
        return f
    return None


def audio_len(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", path]).strip())


def build(key):
    shot = SHOTS[key]()
    for name, ll, t_in, t_out, shape, off in MEDALLIONS.get(key, []):
        shot.events.append(Medallion(os.path.join(GORSEL, name + ".png"), ll, t_in, t_out, shape=shape, offset=off))
    a = audio_for(key)
    if a:
        real = audio_len(a) + 1.2  # sesin başında 0,4 sn, sonunda ~0,8 sn boşluk
        shot.time_scale = real / shot.duration
        shot.duration = real
        print(f"[{key}] ses: {os.path.basename(a)} -> sahne {real:.1f} sn (ölçek {shot.time_scale:.2f})", flush=True)
    return shot


def srt_time(s):
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_srt(keys, path, xfade=0.5):
    lines, n, offset = [], 1, 0.0
    for k in keys:
        d = dur(k)
        words = [len(s.split()) for s in NARRATION[k]]
        t = offset + 0.4
        for sent, w in zip(NARRATION[k], words):
            st = w / WPS
            lines += [str(n), f"{srt_time(t)} --> {srt_time(t + st)}", sent, ""]
            n += 1
            t += st + 0.15
        offset += d - xfade
    open(path, "w", encoding="utf-8").write("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="A,B,C,D,E,F")
    ap.add_argument("--still", default="")
    a = ap.parse_args()
    out = os.path.join(HERE, "cikti")
    os.makedirs(out, exist_ok=True)
    if a.still:
        for part in a.still.split(";"):
            k, ts = part.split(":")
            for p in build(k).render(os.path.join(out, f"bolum1_{k}.mp4"), stills=[float(x) for x in ts.split(",")]):
                print("kare:", p)
    else:
        keys = a.only.split(",")
        paths = [build(k).render(os.path.join(out, f"bolum1_{k}.mp4")) for k in keys]
        if len(keys) == len(SHOTS):
            music = next(iter(sorted(glob.glob(os.path.join(HERE, "ses", "muzik.*")))), None)
            concat(paths, os.path.join(out, "bolum1.mp4"), audio=[audio_for(k) for k in keys], music=music)
            write_srt(keys, os.path.join(out, "bolum1.srt"))
            print("bitti:", os.path.join(out, "bolum1.mp4"))

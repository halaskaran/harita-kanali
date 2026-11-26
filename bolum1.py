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
from sahne import Arrow, Badge, CityMarker, FlagLabel, Ripple, Shot, concat, HERE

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


def shot_A():
    d = dur("A")
    return Shot("A_kanca", d,
                canvases=[((30.0, 40.05), 7.0, (2880, 1620)), ((27.5, 39.5), 20.0, (3840, 2160)),
                          ((22.5, 41.0), 58.0, (3840, 2160))],
                colors={"Ottoman Empire": C_OSM, "Byzantine Empire": C_BIZ},
                base_year=1310,
                steps=[(1310, 1362, 9.4, 11.4), (1362, 1453, 11.6, 13.8), (1453, 1520, 14.0, 16.4),
                       (1520, 1529, 16.6, 17.6)],
                camera=[(0, (30.1, 40.1), 6.6), (3.6, (30.05, 40.1), 6.2), (8.8, (24.0, 40.5), 47.0),
                        (d, (22.5, 42.3), 44.0)],
                events=[CityMarker(SOGUT, "Söğüt", 0.4, t_out=4.0),
                        FlagLabel((30.85, 40.3), "Osmanlı", "ottoman", t_in=0.8, t_out=4.2),
                        FlagLabel((28.6, 40.85), "Bizans", "byzantine", t_in=1.3, t_out=4.2),
                        FlagLabel((34.0, 38.6), "Osmanlı", "ottoman", t_in=14.2),
                        Arrow(BUDIN, VIYANA, 17.8, 0.9, bend=0.3, width=26),
                        Ripple(VIYANA, 18.4, d, size=70)])


def shot_B():
    d = dur("B")
    return Shot("B_kosedag", d,
                canvases=[((36.0, 39.3), 22.0, (3840, 2160))],
                colors={"Sultanate of Rum": C_SEL, "Mongol Empire": C_MOG, "Nicaean Empire": C_BIZ},
                base_year=1243, year_fn=lambda t: 1243,
                hatches=[(14.6, 18.0, lambda sc, lab: lab == sc.ids["Sultanate of Rum"], C_MOG, KOSEDAG)],
                camera=[(0, (35.0, 39.3), 19.0), (d, (36.0, 39.4), 16.5)],
                events=[FlagLabel((32.6, 38.6), "Anadolu Selçuklu", t_in=4.0, text_size=46),
                        FlagLabel((43.0, 41.9), "Moğollar", t_in=6.0, text_size=46),
                        Arrow((43.2, 40.6), KOSEDAG, 7.0, 1.2, bend=0.25, width=34),
                        Ripple(KOSEDAG, 8.6, 15.0, size=90),
                        CityMarker(KOSEDAG, "Kösedağ", 8.8, t_out=15.0)])


def shot_C():
    d = dur("C")
    return Shot("C_beylikler", d,
                canvases=[((30.4, 39.9), 9.5, (2880, 1620)), ((32.5, 39.3), 19.0, (3840, 2160))],
                colors={"Ottoman Empire": C_OSM, "Byzantine Empire": C_BIZ, "Ilkhanate": C_MOG,
                        "Sultanate of Rum": C_SEL, "Beylik of Karaman": C_KAR},
                base_year=1294,
                steps=[(1294, 1310, 5.5, 10.5, (34.5, 38.6))],
                year_fn=lambda t: 1294 + 6 * min(max((t - 5.5) / 5.0, 0), 1),  # harita 1305–1313 verisi; kapsül 1300'de durur
                camera=[(0, (32.5, 39.3), 17.0), (19.0, (32.3, 39.3), 15.5), (d - 1.0, (30.3, 39.9), 8.4),
                        (d, (30.3, 39.9), 8.2)],
                events=[FlagLabel((38.6, 39.0), "İlhanlı", t_in=0.8, t_out=19.0, text_size=44),
                        FlagLabel((27.5, 41.4), "Bizans", "byzantine", t_in=1.4),
                        FlagLabel((33.4, 37.25), "Karamanoğulları", t_in=11.5, t_out=18.5, text_size=34),
                        FlagLabel((29.8, 39.05), "Germiyanoğulları", t_in=12.6, t_out=18.5, text_size=34),
                        FlagLabel((27.6, 37.95), "Aydınoğulları", t_in=13.7, t_out=18.5, text_size=30),
                        FlagLabel((28.4, 37.15), "Menteşeoğulları", t_in=14.6, t_out=18.5, text_size=30),
                        FlagLabel((31.0, 40.25), "Osmanlı", "ottoman", t_in=d - 5.5),
                        Ripple(SOGUT, d - 5.8, d, size=60)])


def shot_D():
    d = dur("D")
    return Shot("D_osman", d,
                canvases=[((29.9, 40.1), 7.0, (2880, 1620))],
                colors={"Ottoman Empire": C_OSM, "Byzantine Empire": C_BIZ, "Beylik of Karasi": P["arduvaz"],
                        "Germiyanids": P["hardal"]},
                base_year=1310, year_fn=lambda t: 1300,
                camera=[(0, (30.0, 40.05), 5.6), (d, (29.85, 40.2), 4.7)],
                events=[CityMarker(SOGUT, "Söğüt", 0.6),
                        FlagLabel((30.75, 40.18), "Osmanlı", "ottoman", t_in=1.4),
                        FlagLabel((28.3, 40.95), "Bizans", "byzantine", t_in=2.6),
                        Arrow((30.05, 40.15), IZNIK, d - 9.0, 0.9, t_out=d - 0.6, bend=-0.2, width=24),
                        Arrow((30.0, 40.05), BURSA, d - 8.3, 0.9, t_out=d - 0.6, bend=0.25, width=24),
                        Arrow((30.35, 40.25), IZMIT, d - 7.6, 0.9, t_out=d - 0.6, bend=0.2, width=24)])


def shot_E():
    d = dur("E")
    return Shot("E_bafeus", d,
                canvases=[((29.8, 40.3), 7.0, (2880, 1620))],
                colors={"Ottoman Empire": C_OSM, "Byzantine Empire": C_BIZ, "Beylik of Karasi": P["arduvaz"],
                        "Germiyanids": P["hardal"]},
                base_year=1310, year_fn=lambda t: 1302,
                hatches=[(d - 11.5, d - 7.5, hatch_ellipse("Byzantine Empire", (29.55, 40.42), 1.35, 0.62), C_OSM, BAFEUS)],
                camera=[(0, (29.85, 40.2), 4.7), (d, (29.6, 40.4), 4.3)],
                events=[FlagLabel((30.75, 40.18), "Osmanlı", "ottoman", t_in=0.3),
                        FlagLabel((28.3, 40.95), "Bizans", "byzantine", t_in=0.5),
                        Arrow((28.95, 40.95), (29.65, 40.68), 3.0, 1.0, t_out=12.0, bend=0.25, width=26,
                              color=(245, 245, 245)),
                        Arrow((30.15, 40.08), (29.8, 40.58), 4.6, 1.0, t_out=12.0, bend=-0.3, width=30),
                        Ripple(BAFEUS, 6.0, 14.0, size=90),
                        CityMarker(BAFEUS, "Bafeus", 6.2, t_out=14.0),
                        CityMarker(BURSA, "Bursa", d - 6.0),
                        CityMarker(IZNIK, "İznik", d - 5.6),
                        CityMarker(IZMIT, "İzmit", d - 5.2)])


def shot_F():
    d = dur("F")
    return Shot("F_bursa", d,
                canvases=[((29.5, 40.3), 9.5, (2880, 1620))],
                colors={"Ottoman Empire": C_OSM, "Byzantine Empire": C_BIZ, "Beylik of Karasi": P["arduvaz"],
                        "Germiyanids": P["hardal"], "Second Bulgarian Empire": P["zeytin"]},
                base_year=1310,
                steps=[(1310, 1330, 3.4, 6.6), (1330, 1340, 7.2, 9.6)],
                camera=[(0, (29.6, 40.4), 4.3), (11.0, (29.4, 40.35), 6.0), (d, (28.6, 40.5), 6.6)],
                events=[FlagLabel((30.75, 40.18), "Osmanlı", "ottoman", t_in=0.3),
                        FlagLabel((28.3, 40.95), "Bizans", "byzantine", t_in=0.5),
                        Arrow((30.1, 40.3), (29.2, 40.24), 0.8, 1.0, t_out=3.4, bend=-0.3, width=30),
                        Ripple(BURSA, 1.4, 5.6, size=85),
                        Badge(BURSA, 5.3), Badge(IZNIK, 8.0),
                        Arrow((28.7, 40.3), (26.9, 40.55), d - 4.5, 1.2, bend=-0.3, width=34)])


SHOTS = {"A": shot_A, "B": shot_B, "C": shot_C, "D": shot_D, "E": shot_E, "F": shot_F}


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
            for p in SHOTS[k]().render(os.path.join(out, f"bolum1_{k}.mp4"), stills=[float(x) for x in ts.split(",")]):
                print("kare:", p)
    else:
        keys = a.only.split(",")
        paths = [SHOTS[k]().render(os.path.join(out, f"bolum1_{k}.mp4")) for k in keys]
        if len(keys) == len(SHOTS):
            concat(paths, os.path.join(out, "bolum1.mp4"))
            write_srt(keys, os.path.join(out, "bolum1.srt"))
            print("bitti:", os.path.join(out, "bolum1.mp4"))

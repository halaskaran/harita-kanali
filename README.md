# Harita Kanalı

Haritalı tarih videoları için çizim motoru ve üretim rehberi.

- **REHBER.md** — video formülü, senaryo yapısı, görsel stil, yayın kontrol listesi, Osmanlı videosu planı
- **harita.py** — çizim motoru
- **sahne_bursa.py** — örnek sahne (Osmanlı 1310→1340)

```bash
pip install -r requirements.txt
bash veri_indir.sh
python3 sahne_bursa.py            # cikti/sahne_bursa_1310_1340.mp4
```

## Veri kaynakları ve lisanslar
- Tarihî sınırlar: Cliopatria (Seshat Global History Databank), CC BY 4.0
- Kıyılar ve göller: Natural Earth, kamu malı
- Yükselti: AWS Terrain Tiles (Mapzen terrarium)
- Yazı tipi: Inter (SIL Open Font License)

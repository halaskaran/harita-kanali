# Harita Kanalı — Claude için çalışma kuralları

Bu depo, Kingsmap tarzında haritalı tarih videoları üretmek içindir. Kullanıcı Türkçe konuşur; yanıtlar Türkçe olmalı.

## Her zaman uyulacak kurallar
- Video formülü, senaryo yapısı, açıklama şablonu, görsel stil ve yayın kontrol listesi **REHBER.md** dosyasındadır. Her yeni video, sahne ya da senaryo bu rehbere göre yapılır.
- Görsel stil (REHBER.md bölüm 4, v2): yalnızca hikâyedeki 3–5 devlet canlı renkli (çapraz çizgi dokulu), diğerleri gri; gri keskin kabartma, siyaha yakın deniz, ince beyaz sınırlar; ana aktörlerde elmas bayrak + kalın eğik beyaz büyük harf yazı; altta ortada koyu kapsülde altın sarısı yıl; kavisli altın oklar, beyaz halkalı kırmızı rozetler, yayılan halka işaretleri. Kamera yakın ve sürekli hareketli. İlk (v1) deneme beğenilmedi: çok renk, çok yazı ve uzak kamera kullanma.
- Her tarih ve sayı kaynağa dayanır; tartışmalı rakamlar aralık olarak verilir; rivayetler "rivayete göre" diye belirtilir. Uydurma bilgi yok.
- Sınırlar Cliopatria'dan gelir ve yaklaşıktır; önemli anlar bir tarih atlasıyla kontrol edilir.

## Teknik düzen
- Kurulum (her yeni oturumda bir kez): `pip install -r requirements.txt` ve `bash veri_indir.sh`. ffmpeg ve Inter yazı tipi gerekir.
- `harita.py`: çizim motoru (projeksiyon, kabartma, katmanlar, bayrak/rozet/ok/yazı/yıl kapsülü). Stil değerleri `STYLE` ve `PALETTE` sözlüklerindedir; devlet renkleri her sahnede `COLORS` ile seçilir.
- `sahne.py`: sahne çerçevesi. `Shot` = harita kanvasları (yakından uzağa birkaç ölçek; kamera açılınca otomatik geçiş) + kamera ana kareleri + toprak geçişleri (`steps`) + taramalı bölgeler (`hatches`) + olaylar (`FlagLabel`, `Arrow`, `Ripple`, `Badge`, `CityMarker`). Olaylar çıktı üzerinde sabit piksel boyutunda çizilir.
- `bolum1.py`: Kanca + Bölüm 1 (sahneler A–F). Seslendirme metni `NARRATION` içindedir; sahne süreleri kelime sayısından hesaplanır (`WPS`). `--still "A:2,12;D:20"` ile hızlı kare kontrolü, `--only B,C` ile seçili sahneler. Senaryo ve kaynaklar: `senaryo/bolum1.md`. Yeni bölümler bu dosya örnek alınarak yazılır.
- `sahne_bursa.py`: ilk tek sahne denemesi (eski; yeni işler `sahne.py` ile yapılır).
- `polities_1200_1700.geojson` (geniş bölge, -12..62 boylam) ve `polities_1280_1460.geojson`: Cliopatria'dan süzülmüş sınırlar. Adı "(...)" ile başlayan üst kayıtlar otomatik atlanır. Başka dönemler için: `bash veri_indir.sh --cliopatria` sonra `python3 cliopatria_suz.py --from Y0 --to Y1 --out polities_Y0_Y1.geojson`.
- Cliopatria dönemleri birkaç yıllık dilimlerdir (ör. 1305–1313); bir şehir rozeti koymadan önce `Scene.owner(yıl, boylam, enlem)` ile o yılda haritada gerçekten o devlete ait göründüğünü kontrol et.
- `veri/` (indirilen veriler) ve `cikti/` (videolar) depoya eklenmez.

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
- `sahne_bursa.py`: örnek sahne (1310→1340, Bursa ve İznik). Yeni sahneler bu dosya kopyalanarak yazılır. `--still 2.5,6` ile yalnızca seçili saniyelerin PNG'si alınır; tam videodan önce her zaman bununla kontrol et.
- `polities_1280_1460.geojson`: Cliopatria'dan 1280–1460 ve Avrupa/Orta Doğu için süzülmüş sınırlar. Başka dönemler için: `bash veri_indir.sh --cliopatria` sonra `python3 cliopatria_suz.py --from Y0 --to Y1 --out polities_Y0_Y1.geojson`.
- Cliopatria dönemleri birkaç yıllık dilimlerdir (ör. 1305–1313); bir şehir rozeti koymadan önce `Scene.owner(yıl, boylam, enlem)` ile o yılda haritada gerçekten o devlete ait göründüğünü kontrol et.
- `veri/` (indirilen veriler) ve `cikti/` (videolar) depoya eklenmez.

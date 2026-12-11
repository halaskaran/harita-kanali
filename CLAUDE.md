# Harita Kanalı — Claude için çalışma kuralları

Bu depo, Kingsmap tarzında haritalı tarih videoları üretmek içindir. Kullanıcı Türkçe konuşur; yanıtlar Türkçe olmalı.

## Her zaman uyulacak kurallar
- Video formülü, senaryo yapısı, açıklama şablonu, görsel stil ve yayın kontrol listesi **REHBER.md** dosyasındadır. Her yeni video, sahne ya da senaryo bu rehbere göre yapılır.
- **Görsel stil = "altın" stil** (kullanıcı en çok bunu beğendi; kanalın kendi Shorts'u "Osmanlı'nın en geniş toprakları"ndan alındı, REHBER.md bölüm 4): koyu lacivert deniz (#14263A), neredeyse siyah kara, komşular kısık koyu renkler, ana devlet koyu kırmızı (#B82128) + parlayan altın kenar; Cinzel serif altın yazılar (ana devlet adı, büyük yıl), komşular küçük harf aralıklı yazı, noktalı şehirler (başkent altın yıldız); köşede başlık + yıl + hükümdar satırı, alt solda olay başlığı ("1302 · BAFEUS SAVAŞI"), altta lejant ve zaman çizelgesi; bağlı/denetim bölgeleri çizgili tarama. `Shot(style="altin")`. Kingsmap stili (`style="kingsmap"`) yedek olarak duruyor; kullanıcı iki kez "amatör" buldu.
- Kullanıcı seslendirmeyi ve resim tarzı görselleri kendisi sağlar: `ses/` ve `gorseller/` (her klasörde OKU.md). Dosyalar gelince `python3 bolum1.py` sesli/madalyonlu üretir.
- Her tarih ve sayı kaynağa dayanır; tartışmalı rakamlar aralık olarak verilir; rivayetler "rivayete göre" diye belirtilir. Uydurma bilgi yok.
- Sınırlar Cliopatria'dan gelir ve yaklaşıktır; önemli anlar bir tarih atlasıyla kontrol edilir.

## Halaskaran Shorts
- Halaskaran kanalının Shorts videoları ve kapak fotoğrafları için ayarlar **halaskaran-shorts/STIL.md** dosyasındadır (Onoda stili video: ekranda yazı yok, altyazı altta, sağ üstte "Halaskaran" filigranı; kapak: eğik polaroid + beyaz/altın iki satır Montserrat ExtraBold başlık). Her Halaskaran Short'u ve kapağı bu dosyaya göre yapılır.

## Teknik düzen
- Kurulum (her yeni oturumda bir kez): `pip install -r requirements.txt` ve `bash veri_indir.sh`. ffmpeg ve Inter yazı tipi gerekir.
- `harita.py`: çizim motoru (projeksiyon, kabartma, katmanlar, bayrak/rozet/ok/yazı/yıl kapsülü). Stil değerleri `STYLE` ve `PALETTE` sözlüklerindedir; devlet renkleri her sahnede `COLORS` ile seçilir.
- `sahne.py`: sahne çerçevesi. `Shot` = harita kanvasları (yakından uzağa birkaç ölçek; kamera açılınca otomatik geçiş) + kamera ana kareleri + toprak geçişleri (`steps`) + taramalı bölgeler (`hatches`) + olaylar (`FlagLabel`, `Arrow`, `Ripple`, `Badge`, `CityMarker`). Olaylar çıktı üzerinde sabit piksel boyutunda çizilir.
- `fonts/Cinzel-Variable.ttf`: altın stil serif yazı tipi (OFL).
- `bolum1.py`: Kanca + Bölüm 1 (sahneler A–F). Seslendirme metni `NARRATION` içindedir; sahne süreleri kelime sayısından hesaplanır (`WPS`). `--still "A:2,12;D:20"` ile hızlı kare kontrolü, `--only B,C` ile seçili sahneler. Senaryo ve kaynaklar: `senaryo/bolum1.md`. Yeni bölümler bu dosya örnek alınarak yazılır.
- `sahne_bursa.py`: ilk tek sahne denemesi (eski; yeni işler `sahne.py` ile yapılır).
- `polities_1200_1700.geojson` (geniş bölge, -12..62 boylam) ve `polities_1280_1460.geojson`: Cliopatria'dan süzülmüş sınırlar. Adı "(...)" ile başlayan üst kayıtlar otomatik atlanır. Başka dönemler için: `bash veri_indir.sh --cliopatria` sonra `python3 cliopatria_suz.py --from Y0 --to Y1 --out polities_Y0_Y1.geojson`.
- Cliopatria dönemleri birkaç yıllık dilimlerdir (ör. 1305–1313); bir şehir rozeti koymadan önce `Scene.owner(yıl, boylam, enlem)` ile o yılda haritada gerçekten o devlete ait göründüğünü kontrol et.
- `veri/` (indirilen veriler) ve `cikti/` (videolar) depoya eklenmez.

# Harita Kanalı — Üretim Rehberi (Kingsmap tarzı)

> Bu dosya kanalın "ayar dosyası"dır. Her yeni videoda buradaki kurallar uygulanır.
> Kaynak model: Kingsmap — "Haritada Rus İmparatorluğu" (2.590 abone ile 5 günde 1,39 milyon izlenme, uzun video).
> Not: Görsel stil Kingsmap'in yedi ekran görüntüsünden çıkarılmıştır. Kanalın kullandığı yazılım ve proje ayarları bilinmiyor; süreler ve ışık açısı gibi değerler bizim başlangıç tahminimizdir ve ilk denemelerden sonra ince ayar yapılacaktır.

---

## 1. Video formülü

- **Format:** Uzun video, 18–30 dk. Konu: bir devletin haritada doğuşu → büyümesi → zirvesi → çöküşü.
- **Başlık kalıbı:** `Haritada [Devlet]: [Nasıl/Neden ...?]`
  - Örnek: "Haritada Rus İmparatorluğu: Rusya nasıl bu kadar büyüdü?"
- **Kanca (ilk 30 sn):** Zıt iki rakam + videonun sonunda cevaplanacak soru.
  - "200 yılda dünyanın en büyük ülkesi oldu — ama monarşi 8 günde çöktü. Neden?"
- **Açıklama metni şablonu** (Kingsmap ile aynı yapı):
  1. İki soruluk özet
  2. "BİLGİLERİ NASIL DOĞRULUYORUZ" (kaynak sayısı, sınır veri kümesi, ön kontrol, tartışmalı konular, yapay zekâ görselleri ekranda etiketli)
  3. "NELER ÖĞRENECEKSİNİZ" (5 madde = videonun bölümleri)
  4. "TARTIŞMALI KONULARDA DÜRÜSTÇE" (rakamlar tek sayı değil, aralık olarak)
  5. "Bir hata mı buldunuz? Kaynak bağlantısıyla yorumlara yazın." (yorumları tetikler)
  6. Zaman damgalı bölüm listesi
  7. Harita ve görsel kaynakları + lisanslar

## 2. Senaryo yapısı

| Bölüm | Süre | İçerik |
|---|---|---|
| Kanca | 0:00–0:30 | Zıt rakamlar + final sorusu. Ekranda zirvedeki harita bir anlığına gösterilir. |
| Başlangıç | 0:30–2:00 | İlk harita: komşular, coğrafya, "her şey buradan başladı" |
| Ana bölümler (4–6 adet) | her biri 2–5 dk | Her bölüm bir dönüm noktası. Her bölümün sonunda bir sonraki bölüm için merak bırakılır. |
| Orta kırılma | ortalar | Büyük bir zirve ya da neredeyse çöküş anı |
| Final | son 2–4 dk | Baştaki sorunun cevabı: "X nedeni" + tarihçilerin hâlâ tartıştığı noktalar |
| Kapanış | son 20 sn | Sonraki videoya yönlendirme |

**Kurallar**
- Her bilgi, tarih ve sayı kaynağa dayanır. Hedef: 40+ kaynak.
- Tartışmalı rakamlar aralık olarak verilir (ör. "1,7 ila 2,25 milyon").
- Efsane/rivayet olan bilgiler ekranda ve seslendirmede "rivayete göre" diye belirtilir.
- Her 10–15 saniyede ekranda yeni bir şey olmalı (sınır değişimi, ikon, zoom, etiket). Boş an yok.

## 3. Veri kaynakları (Kingsmap ile aynı açık veri)

| Katman | Kaynak | Lisans |
|---|---|---|
| Tarihî sınırlar | Cliopatria (Seshat Global History Databank) | CC BY 4.0 |
| Kıyı şeritleri, nehirler, göller | Natural Earth (10m ölçek) | Kamu malı |
| Ek coğrafi detay | OpenStreetMap | ODbL |
| Yükselti / gölgelendirme | AWS Terrain Tiles | açık veri |
| Uydu zemini (yalnızca yakın plan sahnelerde, isteğe bağlı) | Sentinel-2 cloudless — s2maps.eu (EOX) | CC BY 4.0 |
| Tablolar, fotoğraflar | Wikimedia Commons (kamu malı / CC0) | — |
| Bayrak ikonları | Wikimedia Commons örneklerinden yeniden çizim | yazarına göre CC BY-SA |

Cliopatria sınırları yaklaşıktır ve belirli yıllar için verilir. Önemli anlar için tarih atlasıyla ayrıca kontrol edilir.

## 4. Görsel stil — "altın" stil (v3, güncel)

Kaynak: kanalın kendi Shorts videosu ("Osmanlı'nın en geniş toprakları"). Uygulama: `harita.py` (`STYLE_ALTIN`, `gold_text`, `header`, `caption`, `timeline`, `legend`) ve `sahne.py` (`style="altin"`).

- **Zemin:** dağ kabartması çok hafif. Deniz koyu lacivert (#14263A); sahipsiz kara neredeyse siyah (#242623); kenarlarda güçlü vinyet.
- **Devletler:** ana devlet koyu kırmızı (#B82128) + **parlayan altın kenar** (#ECBE60); hikâyedeki diğer devletler kısık ama ayırt edilir renkler (mor, kahve, yeşil #4A6F5E); kalan devletler otomatik kısık koyu tonlar; ince soluk sınırlar.
- **Yazılar:** ana devlet adı **Cinzel** serif, altın gradyan ("OSMANLI BEYLİĞİ" → "OSMANLI İMPARATORLUĞU"); komşular küçük harf aralıklı büyük harf; şehirler beyaz nokta + ad, başkent altın yıldız.
- **Başlık köşesi:** küçük bölüm başlığı + altın çizgi/yıldız + **büyük altın yıl** + hükümdar satırı ("Osmanlı Beyi: Osman Bey"). Önemli harita alanını kapatmayan köşeye (sol/sağ üst) konur.
- **Olay başlığı:** alt solda kırmızı dikey çizgi + "1302 · BAFEUS SAVAŞI" + alt satır.
- **Altta:** lejant (Osmanlı toprakları / tâbi devletler-tarama) ve 1240–1922 zaman çizelgesi (olay noktaları + altın ilerleme).
- **Tarama:** bağlı devletler ya da denetim kaybı çapraz çizgili.
- **İşaretler:** altın kavisli oklar (Bizans hareketi beyaz), altın halkalar.
- **Madalyonlar:** kullanıcının görselleri; yuvarlak (altın çerçeve) veya elmas (portre).
- **Animasyon:** toprak, devletin kendi sınırından altın parıltılı kenarla yayılır; kamera sürekli yavaş hareket eder.

### Eski: Kingsmap stili (v2)


Uygulama: `harita.py` (STYLE, PALETTE ve çizim fonksiyonları). Örnek sahne: `sahne_bursa.py`.

**Zemin**
- Uydu görüntüsü yok. Kara gri (`#686868`) + keskin dağ kabartması (karo zoom'u çıktıya göre otomatik seçilir).
- Deniz neredeyse siyah (`#14161B`), çok hafif gren.
- Kenarlarda vinyet (%22).

**Devletler**
- **Yalnızca hikâyedeki 3–5 devlet renkli**, diğer tüm devletler gri. Gri devletlerin de ince beyaz sınırları var.
- Renkler opak, kabartma üzerine "multiply"; üstünde **ince çapraz çizgi dokusu** + hafif gren (baskı hissi).
- Tüm sınırlar ince açık renkli çizgi (1080p'de ~2,4 px).
- Canlı palet (referanslardan): kırmızı `#D9484B`, turuncu `#D8742A`, mor `#7E54C4`, pembe `#C2508E`, lavanta `#6262D0`, zeytin `#A89A12`, hardal `#A87300`, arduvaz `#6D7891`, mavi `#346EC8`.
- Ana devlet en canlı renk. Bir devletin rengi video boyunca değişmez.
- İşgal / tartışmalı bölge: çapraz **taralı** (çizgili) dolgu (`compose(hatch=...)`).

**Yazı ve bayrak (yalnızca ana aktörler)**
- **Elmas bayrak:** beyaz çerçeveli, 45° döndürülmüş kare maske, içinde dik bayrak, gölgeli. Yazının üstünde.
- **Yazı:** kalın, **eğik**, beyaz, BÜYÜK HARF (InterDisplay ExtraBold Italic), yumuşak gölge.
- Küçük devletlere yazı yok.

**Yıl göstergesi**
- Ekranın altında ortada, **koyu yuvarlak kapsül** içinde **altın sarısı** (`#F3C33A`) kalın rakamlar. Toprak değişirken sayarak ilerler.

**İşaretler**
- **Oklar:** kavisli, kuyruğa doğru incelen, altın sarısı (bazen beyaz), ince açık kontur + gölge. Çizilerek belirir, sonra söner.
- **Rozetler:** beyaz halkalı kırmızı daire + amblem (hilal-yıldız, kartal vb.). Fetih/kale yerlerinde "pop" ile belirir, kümelenebilir.
- **Halka işareti:** kuşatma/abluka/savaş yeri için dışa yayılan turuncu-kırmızı halkalar.
- **İllüstrasyon madalyonları:** yuvarlak veya elmas çerçevede resim tarzı küçük görseller (gemi, belge, portre). Bunlar ayrıca üretilir (yapay zekâ ise ekranda etiketlenir).

**Animasyon**
- Kamera olayın geçtiği bölgeye yakın; sürekli yavaş yaklaşma/kayma (ease-in-out).
- Toprak değişimi: her devlet yeni toprağına **kendi eski sınırından yayılarak** boyanır; ana devletin ilerleyen kenarında hafif parlama.
- Bayrak, rozet ve kapsül "pop" ile girer (0 → %112 → %100, ~0,4 sn).
- Çıktı: 1920×1080, 30 fps, H.264 (crf 15). 11 saniyelik sahne ~75 sn'de üretilir.

**Tarihsel dürüstlük notu:** Hilal-yıldızlı bayrak 1300'lerin Osmanlı'sı için tarihsel değil; izleyiciye tanıdık bir simge olarak kullanılıyor (Kingsmap da simgeleri bu şekilde kullanıyor). İstenirse dönemine uygun bir simgeyle değiştirilebilir.

## 5. Ses ve dublaj
- Ana dilde temiz seslendirme. Gürültüsüz kayıt, -14 LUFS civarı
- Alt müzik: telifsiz, epik/belgesel, seslendirmenin ~18–22 dB altında
- **YouTube'un otomatik dublaj özelliği açık** (çok dilli ses → küresel izleyici). Başlık ve açıklama çevirileri eklenir.

## 6. Yayın kontrol listesi
- [ ] Başlık kalıba uyuyor mu?
- [ ] Küçük resim: tek büyük harita + tek vurgu rengi + en fazla 3–4 kelime
- [ ] İlk 30 sn'de kanca var mı?
- [ ] Bölümler zaman damgalı mı?
- [ ] Açıklama şablonu ve kaynak/lisans listesi tamam mı?
- [ ] Tartışmalı rakamlar aralık olarak verildi mi?
- [ ] Yapay zekâ görselleri etiketli mi? YouTube'da "değiştirilmiş/sentetik içerik" beyanı yapıldı mı?
- [ ] Çok dilli ses açık mı?
- [ ] Bitiş ekranında sonraki video var mı?

---

## Video #1 — Haritada Osmanlı İmparatorluğu

**Başlık önerileri**
1. Haritada Osmanlı İmparatorluğu: Küçük bir beylik nasıl üç kıtaya yayıldı? *(önerilen)*
2. Haritada Osmanlı: 600 yıllık imparatorluk nasıl büyüdü, neden çöktü?
3. Osmanlı İmparatorluğu'nun tüm tarihi haritada: Söğüt'ten Lozan'a

**Kanca taslağı**
> "1300'lerde Bizans sınırında, haritada zor görünen küçük bir beylik. 250 yıl sonra Viyana kapılarında, üç kıtada. Peki bu imparatorluk nasıl büyüdü ve neden 1922'de sona erdi?"

**Bölüm planı**
1. **1300 civarı Anadolu:** Selçuklu sonrası beylikler, Bizans sınırı, Osman Bey'in beyliği ("400 çadır" anlatısı → *rivayet* olarak)
2. **Rumeli'ye geçiş:** Gelibolu (1354), Edirne'nin alınması (tarihi tartışmalı → aralık verilir), Balkanlar
3. **Orta kırılma 1:** Ankara Savaşı (1402) ve Fetret Devri. İmparatorluk neredeyse dağılıyor
4. **1453:** İstanbul'un fethi. Kuşatma, kamera şehre yaklaşır
5. **Zirveye tırmanış:** Yavuz (Mercidabık 1516, Ridaniye 1517), Kanuni (Mohaç 1526, Viyana 1529, Bağdat 1534, Preveze 1538)
6. **Zirve ve dönüş:** 1683 Viyana, 1699 Karlofça: ilk büyük toprak kaybı
7. **Rusya ile yüzyıllık rekabet:** Küçük Kaynarca (1774), Kırım'ın kaybı (1783). *Kingsmap'in Rus İmparatorluğu videosuyla bağlantılı konu; önerilenlerde birlikte çıkma ihtimali var*
8. **Uzun 19. yüzyıl:** Yunanistan, Mısır, 1878 Berlin, 1912–13 Balkan Savaşları
9. **Final:** I. Dünya Savaşı, Sevr (1920), saltanatın kaldırılması (1922), Lozan (1923). İmparatorluk neden çöktü? Tarihçilerin farklı görüşleri

**Neden bu konu?**
- Türkçe izleyicinin en çok aradığı tarih konusu. Dublajla Arap, Balkan ve Avrupa izleyicisine de hitap ediyor
- Haritada çok görsel: üç kıta, Akdeniz, büyük genişleme ve daralma
- Rakip videolar çok ama çoğu düşük veri kalitesinde. Kaynak şeffaflığı + 4K harita fark yaratır

**Sonraki video adayları:** Bizans ("1000 yıl ayakta kaldı, 1453'te neden düştü?"), Moğol İmparatorluğu, Selçuklular, Altın Orda, Göktürkler.

> Tüm tarih ve rakamlar senaryo aşamasında kaynaklardan tek tek doğrulanacaktır.

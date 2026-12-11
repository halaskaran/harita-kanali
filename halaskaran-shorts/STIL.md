# Halaskaran Shorts — stil ve üretim ayarları

Halaskaran YouTube kanalının Shorts videoları ve kapak fotoğrafları bu ayarlarla yapılır. Her yeni Short'ta bu dosya esas alınır.

## 1. Video stili ("Onoda stili")

- **Format:** 1080x1920, 30 fps, H.264. Hikâye Shorts'u 1,5–2 dakika, veri hikâyesi Shorts'u 60–75 saniye.
- **Zemin:** koyu, dokulu lacivert (BGR 30,20,13), hafif grenli, kenarlarda vinyet.
- **Ekranda yazı YOK.** Başlık, rakam, etiket, "ekrandaki yazı" kullanılmaz. Rakamlar ikonlarla anlatılır (ör. 10 ikondan 8'i altın rengine döner = %80).
- **Altyazı:** seslendirmenin aynısı; Fira Sans Bold 62 px, beyaz, 6 px siyah kontur, en fazla 2 satır, ekranın altında (blok merkezi y=1560). Seslendirmedeki duraklamalara göre zamanlanır (ffmpeg silencedetect); uzun cümle bölünürse geçiş, sesteki gerçek kelime arasına oturtulur. Altyazı her zaman seslendirmeye verilen **son** metinden yazılır.
- **Filigran:** "Halaskaran", DejaVu Serif Bold 40 px, altın (#D6B25A), sağ üst köşe.
- **Görsel dil:**
  - Stilize haritalar: koyu lacivert deniz, kahve-gri kara, ince altın kıyı çizgisi, krem renkli noktalı rota çizgileri, kırmızı nabız gibi atan işaretler.
  - Yuvarlak portre rozetleri: altın halkalı daire içinde silüet (kasket, fötr şapka, kravat, gözlük varyasyonları). Gerçek kişilerin fotoğrafı yerine silüet tercih edilir.
  - Polaroid kartlar: sıcak kırık beyaz çerçeve, hafif eğik, gölgeli; yandan/alttan kayarak gelir.
  - Kırmızı X: iki darbede çizilen kalın kırmızı çarpı.
  - Sahne geçişleri 0,3–0,4 sn çapraz geçiş.
- **Ses:** ElevenLabs, "Semih Bal" sesi. Müzik/efekt varsayılan olarak yok (kullanıcı ayrıca ekler).
- **Kapanış:** "Halaskaran kanalını takip et."

## 2. Kapak fotoğrafı stili

Kapakta yazı OLUR (videonun aksine).

- 1080x1920, koyu kömür grisi zemin (#161618 civarı), çok hafif doku.
- Üst bölümde konunun en çarpıcı fotoğrafı, eğik (~-3,5°) polaroid çerçeve içinde (merkez y≈770, iç genişlik 860 px).
- Altta iki satır büyük başlık, Montserrat ExtraBold, ~165 px, 10 px siyah kontur:
  - 1. satır beyaz (ör. "AVRUPALILAR")
  - 2. satır altın sarısı #F0C032 (ör. "MUMYA YEDİ")
- Sağ üstte "Halaskaran" filigranı.
- Araç: `python3 kapak.py FOTO.jpg "beyaz satır" "altın satır" cikti.jpg` (Türkçe büyük harf dönüşümü otomatik: i→İ).

## 3. Metin (senaryo) kuralları

- Her rakam ve tarih kaynağa dayanır; tartışmalı rakamlar aralıkla ya da "rivayete göre" diye verilir. Kaynaklar açıklamaya yazılır.
- Hikâye Shorts'u: merak uyandıran açılış cümlesi → olay örgüsü → kişisel/duygusal kapanış → takip çağrısı.
- Veri hikâyesi Shorts'u (@haritolog formatının Halaskaran uyarlaması): açılış sorusu → ikonlarla anlatılan rakam vuruşları → izleyicinin kendi hayatına bağlanan kapanış.
- Başkasının videosunun metni/görselleri kopyalanmaz; aynı konu kendi cümlelerimizle ve güncel kaynaklarla yazılır.
- Fotoğraflarda filigran/imza silinmez; telifli film kareleri ve tanınabilir oyuncular kullanılmaz. Ücretsiz kaynaklar: Wikimedia Commons, Pexels, Unsplash (açıklamada yazar adı).

## 4. Üretim akışı

1. Kullanıcı konu/haber gönderir → kaynaklı metin yazılır.
2. Kullanıcı ElevenLabs seslendirmesini gönderir (`ses.mp3`) ve gerekirse fotoğrafları.
3. `ornek_iplik.py` kopyalanır; `SEGS` (cümle + zaman) ve `SCENES` (sahneler) yeni videoya göre yazılır.
4. `python3 DOSYA.py still 4.5 20 61` ile birkaç kare kontrol edilir, sonra parçalar halinde render edilip ses eklenir:
   ```bash
   python3 DOSYA.py part 0 1116 parca0.mp4   # kare aralıkları
   ffmpeg -f concat -safe 0 -i liste.txt -c copy v.mp4
   ffmpeg -i v.mp4 -i ses.mp3 -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -af apad -t SÜRE cikti.mp4
   ```
5. Başlık (+ #shorts), açıklama (kaynaklarla) ve etiketler hazırlanır; kapak `kapak.py` ile yapılır.

## Dosyalar

- `lib.py` — ortak çizim altyapısı: zemin, polaroid, rozet, kırmızı X, parıltı, dünya haritası, rota/işaret, altyazı, filigran.
- `ornek_iplik.py` — tam örnek video ("Boyasız renkli iplik", Uşak tekstil geri dönüşümü).
- `kapak.py` — kapak fotoğrafı aracı.

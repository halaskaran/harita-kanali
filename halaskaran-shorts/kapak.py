"""Halaskaran kapak fotoğrafı: koyu zemin + eğik polaroid + iki satır büyük yazı.
Kullanım: python3 kapak.py FOTO.jpg "BEYAZ SATIR" "ALTIN SATIR" cikti.jpg"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lib import *
from PIL import Image, ImageDraw, ImageFont

MONTSERRAT = '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'

def tr_upper(s): return s.replace('i', 'İ').replace('ı', 'I').upper()

def kapak(foto, satir1, satir2, cikti, aci=-3.5):
    fr = np.zeros((H, W, 3), np.uint8); fr[:] = (24, 22, 22)
    low = cv2.resize(np.random.default_rng(9).normal(0, 1, (H // 30, W // 30)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    fr = np.clip(fr.astype(np.float32) + low[..., None] * 2.5, 0, 255).astype(np.uint8)
    over(fr, polaroid(cv2.imread(foto), 860, aci), 540, 770)
    over(fr, WM, W - 40 - WM.shape[1] / 2, 70)
    img = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(img)
    def font(sz):
        f = ImageFont.truetype(MONTSERRAT, sz)
        try: f.set_variation_by_name('ExtraBold')
        except Exception: pass
        return f
    def line(txt, y, col, sz=165):
        f = font(sz)
        while f.getlength(txt) > 980: sz -= 4; f = font(sz)
        d.text(((W - f.getlength(txt)) / 2, y), txt, font=f, fill=col, stroke_width=10, stroke_fill=(10, 10, 10))
    line(tr_upper(satir1), 1475, (255, 255, 255))
    line(tr_upper(satir2), 1640, (240, 192, 50))
    img.save(cikti, quality=93)

if __name__ == '__main__':
    kapak(*sys.argv[1:5])

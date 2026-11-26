"""
Cliopatria'dan belirli yıl aralığı ve bölge için sınırları süzer (sahne dosyaları bunu kullanır).

  bash veri_indir.sh --cliopatria
  python3 cliopatria_suz.py --from 1450 --to 1700 --bbox 5,25,60,55 --out polities_1450_1700.geojson
"""
import argparse
import json

from shapely.geometry import box, mapping, shape

ap = argparse.ArgumentParser()
ap.add_argument("--src", default="veri/clio/cliopatria.geojson")
ap.add_argument("--from", dest="y0", type=int, required=True)
ap.add_argument("--to", dest="y1", type=int, required=True)
ap.add_argument("--bbox", default="5,25,60,55", help="batı,güney,doğu,kuzey (derece)")
ap.add_argument("--out", required=True)
a = ap.parse_args()

B = box(*map(float, a.bbox.split(",")))
out = []
for f in json.load(open(a.src))["features"]:
    pr = f["properties"]
    if pr["Type"] != "POLITY" or pr["ToYear"] < a.y0 or pr["FromYear"] > a.y1:
        continue
    s = shape(f["geometry"])
    if s.intersects(B):
        out.append({"type": "Feature",
                    "properties": {k: pr[k] for k in ("Name", "FromYear", "ToYear")},
                    "geometry": mapping(s.intersection(B))})
json.dump({"type": "FeatureCollection", "features": out}, open(a.out, "w"))
print(len(out), "devlet kaydı ->", a.out)

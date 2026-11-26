#!/usr/bin/env bash
# Harita verilerini ./veri klasörüne indirir (depoya eklenmez).
#   ne/     Natural Earth 10m kara ve göller (kamu malı)
#   clio/   Cliopatria tarihî sınırlar (CC BY 4.0) — yalnızca yeni dönem süzmek için gerekir
#   terrain/ AWS Terrain Tiles önbelleği — sahne çizilirken otomatik dolar
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p veri/ne veri/clio veri/terrain
NE=https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson
for f in ne_10m_land ne_10m_lakes; do
  [ -s "veri/ne/$f.geojson" ] || curl -sfL -o "veri/ne/$f.geojson" "$NE/$f.geojson"
done
if [ "${1:-}" = "--cliopatria" ] && [ ! -s veri/clio/cliopatria.geojson ]; then
  curl -sfL -o veri/clio/cliopatria.geojson.zip \
    https://raw.githubusercontent.com/Seshat-Global-History-Databank/cliopatria/main/cliopatria.geojson.zip
  (cd veri/clio && unzip -o -q cliopatria.geojson.zip)
fi
echo "veri hazır: $(du -sh veri | cut -f1)"

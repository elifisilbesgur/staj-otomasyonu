#!/bin/sh
# Yedekten geri yükleme. Var olan veritabanının ve belgelerin yerine yedektekiler gelir.
#   sh yayin/geri_yukle.sh yedekler/veritabani-20270101-030000.dump yedekler/belgeler-20270101-030000.tar.gz
# Önce siteyi durdurur, bitince yeniden açar. Geri yüklemeden önce o anki hal de yedeklenir.
set -eu
cd "$(dirname "$0")/.."
DOSYA=$1
BELGELER=${2:-}
C="docker compose --env-file .env -f yayin/docker-compose.yayin.yml"
[ -f "$DOSYA" ] || { echo "Yedek bulunamadı: $DOSYA"; exit 1; }

echo "Şimdiki hal yedekleniyor..."
$C exec -T yedek sh /yedekle.sh
$C stop web backend
$C exec -T db pg_restore -U staj -d staj --clean --if-exists --no-owner < "$DOSYA"
if [ -n "$BELGELER" ]; then
  $C run --rm -T --no-deps -v "$(pwd)/$BELGELER:/geri.tar.gz:ro" --entrypoint sh backend \
    -c 'find /veri -mindepth 1 -delete && tar -C /veri -xzf /geri.tar.gz'
fi
$C start backend web
echo "Geri yüklendi."

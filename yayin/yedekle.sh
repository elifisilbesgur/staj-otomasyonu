#!/bin/sh
# Veritabanının ve yüklenen belgelerin yedeği. "yedek" servisi her gece YEDEK_SAATI'nde çalıştırır;
# elle almak için: docker compose --env-file .env -f yayin/docker-compose.yayin.yml exec yedek sh /yedekle.sh
# Yedekler /yedek klasörüne yazılır (sunucuda ./yedekler); YEDEK_GUN günden eskileri silinir.
set -eu
zaman=$(date +%Y%m%d-%H%M%S)
hedef=/yedek
mkdir -p "$hedef"
export PGPASSWORD="$POSTGRES_PASSWORD"

pg_dump -h db -U staj -d staj -Fc -f "$hedef/veritabani-$zaman.dump.tmp"
mv "$hedef/veritabani-$zaman.dump.tmp" "$hedef/veritabani-$zaman.dump"
tar -C /veri -czf "$hedef/belgeler-$zaman.tar.gz.tmp" .
mv "$hedef/belgeler-$zaman.tar.gz.tmp" "$hedef/belgeler-$zaman.tar.gz"

# Yedeğin açılabildiği denetlenir; bozuksa hata verir
pg_restore -l "$hedef/veritabani-$zaman.dump" > /dev/null
tar -tzf "$hedef/belgeler-$zaman.tar.gz" > /dev/null

find "$hedef" -name 'veritabani-*.dump' -mtime +"${YEDEK_GUN:-14}" -delete
find "$hedef" -name 'belgeler-*.tar.gz' -mtime +"${YEDEK_GUN:-14}" -delete
echo "$(date '+%Y-%m-%d %H:%M') yedek alındı: veritabani-$zaman.dump, belgeler-$zaman.tar.gz"

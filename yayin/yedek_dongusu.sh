#!/bin/sh
# Her gün YEDEK_SAATI'nde (sunucu saatiyle, varsayılan 03:00) bir yedek alır.
set -u
saat=${YEDEK_SAATI:-03:00}
while true; do
  simdi=$(date +%s)
  hedef=$(date -d "today $saat" +%s)
  [ "$hedef" -le "$simdi" ] && hedef=$(date -d "tomorrow $saat" +%s)
  sleep $((hedef - simdi))
  sh /yedekle.sh || echo "$(date '+%Y-%m-%d %H:%M') YEDEK ALINAMADI" >&2
done

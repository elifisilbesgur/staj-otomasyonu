# Sunucuda HTTPS ile yayına alma

Bu dosya, staj otomasyonunu bir Linux sunucusunda `https://` adresiyle açmak için adım adım yapılacakları anlatır.
Sunucudaki başka servislere dokunmaz: kendi kapsayıcılarını (`staj_yayin` adıyla) kurar, var olan web sunucusunu,
veritabanını ya da güvenlik duvarı kurallarını değiştirmez, yalnızca ekleme yapar.

Kurulanlar (`yayin/docker-compose.yayin.yml`):

| Servis | Görevi |
|---|---|
| `ollama` | İsteğe bağlı yerel yapay zekâ (`--profile yerel`). Dışarıya kapı açmaz |
| `web` | Caddy. Siteyi sunar, `/api` isteklerini arka uca iletir, HTTPS sertifikasını alır ve yeniler. Yükleme sınırı 60 MB |
| `backend` | FastAPI. Açılışta veritabanını günceller (göçler) |
| `db` | PostgreSQL 16. Dışarıya kapı açmaz |
| `yedek` | Her gece veritabanının ve yüklenen belgelerin yedeğini `yedekler/` klasörüne alır, 14 günden eskileri siler |

## 0. Gerekenler

- Ubuntu 22.04 ya da 24.04 bir sunucu ve oraya `sudo` yetkili bir hesap
- Bir alan adı (ör. `staj.ornek.edu.tr`). Üniversitenin alt alan adıysa Bilgi İşlem'den istenir
- Sunucu okulun ya da başkasınınsa: aşağıdaki 1. ve 4. adımları yapmadan önce sunucunun sorumlusuna sor

## 1. Sunucuya güvenli bağlantı (SSH anahtarı)

Parola yerine anahtarla bağlanmak daha güvenlidir. **Kendi bilgisayarında** (Windows'ta PowerShell, Mac/Linux'ta Terminal):

```sh
ssh-keygen -t ed25519 -C "staj-sunucu"        # Enter'a bas; istersen anahtar için parola koy
ssh-copy-id kullanici@SUNUCU_IP               # Windows'ta yoksa: type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh kullanici@SUNUCU_IP "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
ssh kullanici@SUNUCU_IP                        # parola sormadan girmeli
```

Anahtarla girebildiğini gördükten sonra, sunucu yalnızca sana aitse parolayla girişi kapat:

```sh
echo "PasswordAuthentication no" | sudo tee /etc/ssh/sshd_config.d/90-parola-kapali.conf
sudo sshd -t && sudo systemctl reload ssh
```

Bu pencereyi kapatmadan **yeni bir pencereden** yeniden bağlanmayı dene; bağlanamazsan dosyayı sil (`sudo rm /etc/ssh/sshd_config.d/90-parola-kapali.conf`) ve yeniden yükle.
Gizli anahtar (`id_ed25519`, `.pub` olmayan) kimseye gönderilmez, GitHub'a yüklenmez.

## 2. Docker var mı?

```sh
docker --version && docker compose version
```

Yoksa resmi kurulum: <https://docs.docker.com/engine/install/ubuntu/>. Sunucuda Docker zaten varsa yeniden kurma;
başka kapsayıcılar çalışıyorsa onlara dokunulmaz, bu kurulum kendi adıyla (`staj_yayin`) ayrı durur.

## 3. 80 ve 443 boş mu?

```sh
sudo ss -tlnp | grep -E ':(80|443) '
```

- **Hiçbir şey çıkmazsa → A yolu:** Caddy 80 ve 443'ü kullanır, sertifikayı kendisi alır. En kolayı budur.
- **nginx ya da apache çıkarsa → B yolu:** O web sunucusu kalır; staj sitesi yalnızca sunucunun içinden
  `127.0.0.1:8080`'de açılır, var olan web sunucusuna yeni bir site eklenir (6. adım).

## 4. Alan adını sunucuya yönlendir

Alan adının DNS ayarında bir **A kaydı**: `staj.ornek.edu.tr → SUNUCU_IP`. Yayılması birkaç dakika ile birkaç saat sürer.
Denetim: `ping staj.ornek.edu.tr` sunucunun IP'sini göstermeli.

Sunucuda `ufw` açıksa (`sudo ufw status`) yalnızca ekle, var olan kuralları silme ya da sıfırlama:

```sh
sudo ufw allow 80/tcp && sudo ufw allow 443/tcp      # B yolunda bu kapılar zaten açıktır
```

## 5. Kodu al ve ayarları yaz

```sh
cd ~
git clone https://github.com/elifisilbesgur/staj-otomasyonu.git
cd staj-otomasyonu
cp .env.example .env && chmod 600 .env
nano .env
```

`.env` içinde en az bunlar doldurulur (rastgele değerler için `openssl rand -hex 32`):

| Ayar | Ne yazılır |
|---|---|
| `POSTGRES_PASSWORD` | Uzun rastgele parola (`openssl rand -hex 24`) |
| `JWT_GIZLI_ANAHTAR` | Uzun rastgele anahtar (`openssl rand -hex 32`) |
| `STAJ_SIFRELEME_ANAHTARI` | 7. adımdaki komutla üretilir. **Kaybolursa TC ve IBAN'lar okunamaz; ayrıca bir yerde sakla** |
| `ALAN_ADI` | A yolu: `staj.ornek.edu.tr` · B yolu: `:80` |
| `WEB_HTTP_KAPI`, `WEB_HTTPS_KAPI` | A yolu: `80` ve `443` · B yolu: `127.0.0.1:8080` ve `127.0.0.1:8443` |
| `SITE_ADRESI` | `https://staj.ornek.edu.tr` |
| `IZINLI_ALAN_ADLARI` | `balikesir.edu.tr,ogr.balikesir.edu.tr` (`ornek.test` çıkarılır) |
| `OGRENCI_ALAN_ADLARI` | `ogr.balikesir.edu.tr` |
| `BASKAN_EPOSTA`, `KOMISYON_UYESI_EPOSTA` | Komisyonun gerçek adresleri |
| `SMTP_...` | Giriş kodu e-postası için; yoksa kimse giriş yapamaz (ayarlar listesine bak) |
| `OKUMA_SAGLAYICI`, `IMZA_KONTROLU_SAGLAYICI` | Gerçek formlar için `yerel` (aşağıdaki "Yerel yapay zekâ"). Formda kişisel bilgi var, buluta gönderilmez |
| `YAPAY_ZEKA_SAGLAYICI` ve anahtar | Soru-cevap ve sohbet için `claude` ya da `gemini`; bunlara kişisel bilgi gitmez. Boşsa kapalı |

`ORTAM` yazmana gerek yok; yayın dosyası `uretim` yapar (giriş kodu ekrana yazılmaz, tarih elle değişmez, çerez yalnızca https'te gider).

## 6. B yolu: var olan nginx'e site ekle (A yolunda geç)

Yalnızca yeni bir dosya eklenir; başka sitelerin ayarlarına dokunulmaz.

```sh
sudo tee /etc/nginx/sites-available/staj <<'NGINX'
server {
    listen 80;
    server_name staj.ornek.edu.tr;
    client_max_body_size 60m;
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }
}
NGINX
sudo ln -s /etc/nginx/sites-available/staj /etc/nginx/sites-enabled/staj
sudo nginx -t && sudo systemctl reload nginx
sudo apt install -y certbot python3-certbot-nginx     # yoksa
sudo certbot --nginx -d staj.ornek.edu.tr             # sertifikayı alır, https'e yönlendirmeyi ekler
```

`nginx -t` hata verirse `reload` yapma; eklediğin iki dosyayı sil, başka hiçbir şey değişmemiş olur.

## 7. Başlat

```sh
C="docker compose --env-file .env -f yayin/docker-compose.yayin.yml"
$C run --rm --no-deps backend python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# çıkan anahtarı .env'de STAJ_SIFRELEME_ANAHTARI'na yaz, sonra:
$C up -d --build
$C ps                     # dört servis "Up", backend "healthy" olmalı
$C logs -f web backend    # sertifika alındı mı, hata var mı (Ctrl+C ile çık)
```

Tarayıcıda `https://staj.ornek.edu.tr` açılmalı, adres çubuğunda kilit görünmeli. Telefon bildirimi için de `https` şarttır.

## 7b. Yerel yapay zekâ (form okuma ve imza/kaşe kontrolü)

Formlarda T.C. kimlik no, IBAN ve imza var; bunlar sunucudaki modelde okunur, internete çıkmaz.

- Gereken: en az 16 GB bellek. Ekran kartı yoksa bir form 1-3 dakikada okunur; okuma arka planda sırayla yapıldığı için
  öğrenci beklemez, sonuç gelince ekran kendiliğinden yenilenir. NVIDIA ekran kartı varsa çok daha hızlıdır.
- `.env`: `OKUMA_SAGLAYICI=yerel`, `IMZA_KONTROLU_SAGLAYICI=yerel`, `YEREL_MODEL=qwen3-vl:8b-instruct` (başka bir görsel model de yazılabilir).

```sh
$C --profile yerel up -d ollama
$C exec ollama ollama pull qwen3-vl:8b-instruct      # bir kez, birkaç GB indirir
$C up -d backend
```

Model kapalıysa ya da indirilmediyse okuma "bekliyor"da kalır ve 10 dakikada bir yeniden denenir; imza kontrolünde
"Elle kontrol gerekli" yazar. Başvuru durmaz.

## 8. Yedek

- Her gece 03.00'te `yedekler/` klasörüne `veritabani-...dump` ve `belgeler-...tar.gz` yazılır, 14 günden eskiler silinir
  (`YEDEK_SAATI`, `YEDEK_GUN`). Her yedeğin açılabildiği alınırken denetlenir.
- Elle yedek: `$C exec yedek sh /yedekle.sh`
- Yedek yalnızca aynı sunucuda durursa sunucu bozulunca o da gider. Haftada bir **kendi bilgisayarına** çek:
  `scp -r kullanici@SUNUCU_IP:~/staj-otomasyonu/yedekler ./staj-yedekleri`
- Yedekte belgeler ve kişisel bilgiler var; çektiğin klasörü kimseyle paylaşma.
- `.env` dosyasının (özellikle `STAJ_SIFRELEME_ANAHTARI`) bir kopyasını ayrıca güvenli bir yerde tut. Anahtarsız yedekteki TC ve IBAN okunamaz.

Geri yükleme (önce o anki hal kendiliğinden yedeklenir, site birkaç saniye kapanır):

```sh
sh yayin/geri_yukle.sh yedekler/veritabani-20270101-030000.dump yedekler/belgeler-20270101-030000.tar.gz
```

## 9. Güncelleme

```sh
cd ~/staj-otomasyonu
$C exec yedek sh /yedekle.sh      # önce yedek
git pull
$C up -d --build                   # göçler açılışta çalışır
```

## Sorun olursa

| Belirti | Bak |
|---|---|
| Site açılmıyor | `$C ps`, `$C logs web` · DNS doğru mu (`ping`), 80/443 açık mı |
| "Sertifika alınamadı" | A kaydı sunucuyu göstermeli, 80 dışarıdan açık olmalı |
| Giriş kodu gelmiyor | `$C logs backend`; `SMTP_...` ayarları |
| 413 hatası (dosya büyük) | B yolunda nginx'te `client_max_body_size 60m;` var mı |
| Kapsayıcıları durdurmak | `$C down` (veriler silinmez). **`down -v` veritabanını siler, kullanma** |

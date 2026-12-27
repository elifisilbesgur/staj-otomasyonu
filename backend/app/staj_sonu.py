"""Staj bittikten sonrası: teslim, komisyonun değerlendirmesi ve sonuç (hocanın isteği, 23 Aralık 2026).

Akış:
1. Stajın son günü gelince öğrenci defterinin taramasını (tek PDF), vlog bağlantısını ve EK-2'li stajda banka
   dekontunu yükler, danışmanını seçip gönderir: "Belgeler bekleniyor" -> "Değerlendirmede".
2. Komisyon elden verilen ıslak imzalı başvuru belgesini ve sicil fişinin zarfını teslim aldığını işaretler.
   Fiziksel defter yalnızca komisyon isterse teslim edilir.
3. Komisyon defterde düzeltme isteyebilir; başvuru "Belgeler bekleniyor" durumuna döner.
4. Komisyon sicil fişindeki notları yazar ve kaç iş gününü kabul ettiğini belirtir. Bütün günler kabul edilirse staj
   başarılıdır ve danışmana bildirilir; danışman OBS'ye kendisi işler.

Teslim süresi: yaz stajında güz yarıyılı başladıktan, dönem içi stajda staj bittikten sonra 30 gün. Geç teslim
durdurulmaz, komisyona işaretlenir.

Sicil fişi gizlidir: notları ve taraması öğrenciye, danışmana ve büroya gitmez.
"""

from datetime import date, timedelta
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ayarlar, belge_dosyasi, bildirimler, saat
from app.basvuru_islemleri import IsKuraliHatasi, durum_degistir, gecerli_belgeler, islem_yaz
from app.form_alanlari import katki_isteniyor
from app.kontrol_listesi import donem_maddeleri
from app.modeller import (
    AkademikTakvim, Basvuru, BasvuruDurumu, Belge, Kullanici, Rol, StajSonu, StajTuru,
)
from app.tarih import okunur_tarih

DEFTER, DEKONT, SICIL = "DEFTER", "DEKONT", "SICIL"
BELGE_ADLARI = {DEFTER: "Staj defteri", DEKONT: "Banka dekontu", SICIL: "Staj sicil fişi"}
OGRENCI_BELGELERI = (DEFTER, DEKONT)

# Sicil fişi formundaki değerlendirme (okulun formu, 15.02.2023): beş başlık, harf notu ve sayı karşılığı
SICIL_BASLIKLARI = {
    "devam": "Devam durumu", "sorumluluk": "Sorumluluk duygusu", "vaktinde": "İşi vaktinde ve tam yapma",
    "grup": "Grup çalışmasına yatkınlık", "gelisim": "Kendisini geliştirme isteği",
}
NOTLAR = {"A": 4, "B": 3, "C": 2, "D": 1}
NOT_ADLARI = {"A": "Pekiyi", "B": "İyi", "C": "Orta", "D": "Başarısız"}

# Elden teslim edilenler
BASVURU_BELGESI, SICIL_FISI, FIZIKSEL_DEFTER = "basvuru_belgesi", "sicil_fisi", "defter"
TESLIM_ADLARI = {BASVURU_BELGESI: "Islak imzalı başvuru belgesi", SICIL_FISI: "Sicil fişi (kapalı zarf)",
                 FIZIKSEL_DEFTER: "Staj defterinin kendisi"}

# Onaylanmış ama stajı bitince teslim aşamasına geçecek durumlar. Yurt dışı stajı "Onaylandı"da kalır.
SUREN_DURUMLAR = (BasvuruDurumu.onaylandi.value, BasvuruDurumu.buroda.value, BasvuruDurumu.stajda.value)
BEKLENEN, DEGERLENDIRMEDE = BasvuruDurumu.belgeler_bekleniyor.value, BasvuruDurumu.degerlendirmede.value
SONUCLANAN = (BasvuruDurumu.tamamlandi.value, BasvuruDurumu.basarisiz.value)
STAJ_SONU_DURUMLARI = (BEKLENEN, DEGERLENDIRMEDE, *SONUCLANAN)


# --- süre ---------------------------------------------------------------------------------


def guz_baslangici(db: Session, yil: int) -> date | None:
    """Yazdan sonraki güz yarıyılının ilk günü; yönetim panelinden girilir."""
    return db.scalar(select(AkademikTakvim.baslangic).where(
        AkademikTakvim.akademik_yil == f"{yil}-{yil + 1}", AkademikTakvim.olay == "guz_yariyili"))


def son_teslim(db: Session, basvuru: Basvuru) -> date | None:
    """Yaz stajında güz yarıyılının başlangıcı girilmediyse None."""
    sure = timedelta(days=ayarlar.deger(db, basvuru.donem_id, "teslim_suresi_gun"))
    if basvuru.staj_turu == StajTuru.donem_ici.value:
        return basvuru.bitis + sure
    guz = guz_baslangici(db, basvuru.donem.yil)
    return None if guz is None else guz + sure


def teslim_kurali(db: Session, basvuru: Basvuru) -> str:
    sure = ayarlar.deger(db, basvuru.donem_id, "teslim_suresi_gun")
    neyden = "staj bittikten" if basvuru.staj_turu == StajTuru.donem_ici.value else "güz yarıyılı başladıktan"
    return f"Teslim süresi {neyden} sonra {sure} gündür."


# --- istenenler ---------------------------------------------------------------------------


def _acik(db: Session, basvuru: Basvuru, ad: str) -> bool:
    return ayarlar.acik_mi(db, basvuru.donem_id, ad)


def dekont_gerekli(db: Session, basvuru: Basvuru) -> bool:
    """Ücretin bir kısmını devlet ödeyecekse (EK-2) ödeme dekontu istenir."""
    if not _acik(db, basvuru, "banka_dekontu"):
        return False
    form = basvuru.form.bilgiler if basvuru.form is not None else None
    return katki_isteniyor(form) if form else "EK-2" in gecerli_belgeler(basvuru)


def istenen_belgeler(db: Session, basvuru: Basvuru) -> list[str]:
    return ([DEFTER] if _acik(db, basvuru, "staj_defteri") else []) + ([DEKONT] if dekont_gerekli(db, basvuru) else [])


def elden_teslimler(db: Session, basvuru: Basvuru) -> list[str]:
    ss = basvuru.staj_sonu
    return [BASVURU_BELGESI] + ([SICIL_FISI] if _acik(db, basvuru, "sicil_fisi") else []) + (
        [FIZIKSEL_DEFTER] if ss is not None and ss.defter_istendi is not None else [])


def danismanlar(db: Session) -> list[Kullanici]:
    return list(db.scalars(select(Kullanici).where(Kullanici.rol == Rol.danisman, Kullanici.aktif)
                           .order_by(Kullanici.ad_soyad, Kullanici.id)))


def eksikler(db: Session, basvuru: Basvuru) -> list[str]:
    """Öğrencinin göndermeden önce tamamlaması gerekenler."""
    ss, yuklenen = basvuru.staj_sonu, gecerli_belgeler(basvuru)
    cikti = [f"{BELGE_ADLARI[t]} yüklenmedi." for t in istenen_belgeler(db, basvuru) if t not in yuklenen]
    if _acik(db, basvuru, "vlog") and not (ss and ss.vlog_baglantisi):
        cikti.append("Vlog bağlantısı yazılmadı.")
    if danismanlar(db) and not (ss and ss.danisman_id):
        cikti.append("Danışman seçilmedi.")
    return cikti


def eldeki_eksikler(db: Session, basvuru: Basvuru) -> list[str]:
    teslim = basvuru.staj_sonu.teslimler if basvuru.staj_sonu is not None else {}
    return [t for t in elden_teslimler(db, basvuru) if t not in teslim]


# --- öğrenci ------------------------------------------------------------------------------


def kayit(db: Session, basvuru: Basvuru) -> StajSonu:
    if basvuru.staj_sonu is None:
        basvuru.staj_sonu = StajSonu(basvuru_id=basvuru.id, teslimler={}, sicil_notlari={})
        db.flush()
    return basvuru.staj_sonu


def _talep_bekliyor(basvuru: Basvuru) -> bool:
    return any(t.durum == "bekliyor" for t in basvuru.talepler)


def teslime_gecir(db: Session, basvuru: Basvuru) -> bool:
    """Stajı biten onaylı başvuruyu teslim aşamasına alır. Karar bekleyen iptal talebi varsa önce o sonuçlanır."""
    if basvuru.durum not in SUREN_DURUMLAR or saat.bugun() <= basvuru.bitis or _talep_bekliyor(basvuru):
        return False
    durum_degistir(db, basvuru, BasvuruDurumu.belgeler_bekleniyor, None, "Staj bitti; teslim edilecek belgeler bekleniyor.")
    son = son_teslim(db, basvuru)
    bildirimler.yaz(db, basvuru.ogrenci_id, "Stajın bitti, belgelerini teslim et", (
        f"{'Son gün ' + okunur_tarih(son) + '.' if son else teslim_kurali(db, basvuru)} Neleri teslim edeceğin "
        "\"Staj sonu\" sayfasında yazıyor."), basvuru.id, "hatirlatma", "/staj-sonu")
    db.flush()
    return True


def _degistirilebilir_mi(db: Session, basvuru: Basvuru) -> None:
    teslime_gecir(db, basvuru)
    if basvuru.durum == BEKLENEN or (basvuru.durum in SUREN_DURUMLAR and saat.bugun() == basvuru.bitis):
        return
    if basvuru.durum == DEGERLENDIRMEDE:
        raise IsKuraliHatasi(409, "Belgelerini gönderdin; komisyon düzeltme istemeden değiştiremezsin.")
    if basvuru.durum in SUREN_DURUMLAR:
        raise IsKuraliHatasi(409, "İptal ya da tarih talebin karar bekliyor." if saat.bugun() > basvuru.bitis else
                             f"Belgelerini stajın son gününden ({okunur_tarih(basvuru.bitis)}) itibaren yükleyebilirsin.")
    raise IsKuraliHatasi(409, "Bu başvuru için staj sonu belgesi yüklenmez.")


def yuklenebilir_mi(db: Session, basvuru: Basvuru, tur: str) -> None:
    if tur not in istenen_belgeler(db, basvuru):
        raise IsKuraliHatasi(422, f"{BELGE_ADLARI.get(tur, tur)} bu stajda istenmiyor.")
    _degistirilebilir_mi(db, basvuru)


def belge_yaz(db: Session, basvuru: Basvuru, yukleyen: Kullanici, tur: str, icerik: bytes, mime: str, uzanti: str,
              ad: str | None, sayfa: int | None = None) -> Belge:
    """Bu belgeler okuma servisine gitmez."""
    belge = Belge(
        basvuru_id=basvuru.id, tur=tur, dosya_adi=belge_dosyasi.kaydet(icerik, uzanti),
        ozgun_ad=belge_dosyasi.ozgun_ad_temizle(ad), ozet=belge_dosyasi.ozet(icerik), mime_turu=mime,
        boyut=len(icerik), yukleyen_id=yukleyen.id, yukleme=saat.simdi(), yukleme_gunu=saat.bugun(),
        okuma_durumu="okundu")
    db.add(belge)
    if tur == DEFTER:
        kayit(db, basvuru).defter_sayfa = sayfa
    db.flush()
    db.refresh(basvuru, ["belgeler"])
    islem_yaz(db, "belge_yuklendi", kullanici_id=yukleyen.id, basvuru_id=basvuru.id, belge_id=belge.id, yeni=tur,
              ayrinti={"boyut": len(icerik), "tur": mime})
    return belge


def baglanti_denetle(adres: str) -> str:
    adres = adres.strip()
    try:
        parca = urlsplit(adres)
        gecerli = parca.scheme in ("http", "https") and "." in (parca.hostname or "") and not parca.username
    except ValueError:
        gecerli = False
    if not gecerli or any(k.isspace() for k in adres) or len(adres) > 500:
        raise IsKuraliHatasi(422, "Videonun bağlantısını https:// ile başlayan adresiyle yaz.")
    return adres


def bilgi_kaydet(db: Session, basvuru: Basvuru, ogrenci: Kullanici, vlog: str | None, danisman_id: int | None) -> None:
    _degistirilebilir_mi(db, basvuru)
    ss = kayit(db, basvuru)
    yeni = baglanti_denetle(vlog) if vlog and vlog.strip() else None
    if danisman_id is not None and danisman_id not in {d.id for d in danismanlar(db)}:
        raise IsKuraliHatasi(422, "Danışmanını listeden seç.")
    if yeni != ss.vlog_baglantisi or danisman_id != ss.danisman_id:
        islem_yaz(db, "staj_sonu_bilgisi", kullanici_id=ogrenci.id, basvuru_id=basvuru.id,
                  eski=ss.vlog_baglantisi, yeni=yeni, ayrinti={"danisman": danisman_id})
    ss.vlog_baglantisi, ss.danisman_id = yeni, danisman_id
    db.flush()


def gonder(db: Session, basvuru: Basvuru, ogrenci: Kullanici) -> None:
    _degistirilebilir_mi(db, basvuru)
    if saat.bugun() <= basvuru.bitis:
        raise IsKuraliHatasi(409, "Belgelerini staj bittikten sonra gönderebilirsin. Yüklediklerin kayıtlı.")
    eksik = eksikler(db, basvuru)
    if eksik:
        raise IsKuraliHatasi(422, " ".join(eksik))
    ss = kayit(db, basvuru)
    sayfa_sorunu = _az_sayfa(db, basvuru)
    if sayfa_sorunu:
        raise IsKuraliHatasi(422, sayfa_sorunu)
    ss.gonderim_zamani = saat.simdi()
    ss.ilk_gonderim_gunu = ss.ilk_gonderim_gunu or saat.bugun()
    duzeltme, ss.duzeltme_notu = ss.duzeltme_notu is not None, None
    durum_degistir(db, basvuru, BasvuruDurumu.degerlendirmede, ogrenci.id, "Öğrenci staj sonu belgelerini gönderdi.")
    bildirimler.komisyona(db, "Düzeltilen defter geldi" if duzeltme else "Staj defteri geldi", (
        f"{ogrenci.ad_soyad} staj sonu belgelerini gönderdi. \"Başvurular\" sayfasının \"Değerlendirme\" sekmesinde."),
        basvuru.id)
    db.flush()


def _madde_acik(db: Session, basvuru: Basvuru, no: int) -> bool:
    madde = donem_maddeleri(db, basvuru.donem_id).get(no)
    return madde is not None and madde.acik


def _az_sayfa(db: Session, basvuru: Basvuru) -> str | None:
    """38. kontrol: her staj günü için en az bir sayfa."""
    ss = basvuru.staj_sonu
    if DEFTER not in istenen_belgeler(db, basvuru) or not _madde_acik(db, basvuru, 38) or ss is None \
            or ss.defter_sayfa is None or ss.defter_sayfa >= basvuru.gun_sayisi:
        return None
    return (f"Defterin {ss.defter_sayfa} sayfa. {basvuru.gun_sayisi} iş günü için, her güne en az bir sayfa düşecek "
            "biçimde hazırlanmalı.")


# --- komisyon ------------------------------------------------------------------------------


def _durum_iste(basvuru: Basvuru, *durumlar: str) -> None:
    if basvuru.durum not in durumlar:
        raise IsKuraliHatasi(409, "Bu işlem başvurunun şu anki durumunda yapılamaz.")


def teslim_isaretle(db: Session, basvuru: Basvuru, uye: Kullanici, ne: str, alindi: bool) -> None:
    if ne not in elden_teslimler(db, basvuru):
        raise IsKuraliHatasi(422, "Bu belge elden teslim edilmiyor.")
    _durum_iste(basvuru, *SUREN_DURUMLAR, BEKLENEN, DEGERLENDIRMEDE)
    # Bölüm sayfası: defter yüklenmeden sicil fişi kabul edilmez
    if ne == SICIL_FISI and alindi and DEFTER in istenen_belgeler(db, basvuru) and DEFTER not in gecerli_belgeler(basvuru):
        raise IsKuraliHatasi(409, "Öğrenci defterini yüklemeden sicil fişi teslim alınmaz.")
    ss = kayit(db, basvuru)
    teslimler = dict(ss.teslimler)
    if alindi == (ne in teslimler):
        return
    if alindi:
        teslimler[ne] = {"gun": saat.bugun().isoformat(), "zaman": saat.simdi().isoformat(), "uye_id": uye.id}
    else:
        teslimler.pop(ne)
    ss.teslimler = teslimler
    islem_yaz(db, "elden_teslim", kullanici_id=uye.id, basvuru_id=basvuru.id, yeni=ne,
              neden="Teslim alındı." if alindi else "Teslim işareti kaldırıldı.")
    if alindi:
        bildirimler.yaz(db, basvuru.ogrenci_id, "Belgen teslim alındı", f"{TESLIM_ADLARI[ne]} komisyona ulaştı.", basvuru.id, adres="/staj-sonu")
    db.flush()


def defteri_iste(db: Session, basvuru: Basvuru, uye: Kullanici, notu: str | None) -> None:
    """Komisyon fiziksel defteri de ister; istemedikçe öğrenci yalnızca taramayı yükler."""
    _durum_iste(basvuru, BEKLENEN, DEGERLENDIRMEDE)
    ss = kayit(db, basvuru)
    if ss.defter_istendi is not None:
        raise IsKuraliHatasi(409, "Defterin kendisi zaten istendi.")
    ss.defter_istendi, ss.defter_istek_notu = saat.simdi(), (notu or "").strip() or None
    islem_yaz(db, "defter_istendi", kullanici_id=uye.id, basvuru_id=basvuru.id, neden=ss.defter_istek_notu)
    bildirimler.yaz(db, basvuru.ogrenci_id, "Komisyon defterinin kendisini istiyor", (
        "Staj defterini komisyona elden teslim et." + (f" Not: {ss.defter_istek_notu}" if ss.defter_istek_notu else "")),
        basvuru.id, "duzeltme", "/staj-sonu")
    db.flush()


def duzeltme_iste(db: Session, basvuru: Basvuru, uye: Kullanici, notu: str) -> None:
    _durum_iste(basvuru, DEGERLENDIRMEDE)
    notu = notu.strip()
    if not notu:
        raise IsKuraliHatasi(422, "Öğrencinin neyi düzelteceğini yaz.")
    kayit(db, basvuru).duzeltme_notu = notu
    durum_degistir(db, basvuru, BasvuruDurumu.belgeler_bekleniyor, uye.id, notu)
    bildirimler.yaz(db, basvuru.ogrenci_id, "Defterinde düzeltme istendi", (
        "Komisyonun notunu \"Staj sonu\" sayfasında oku, düzeltip yeniden gönder."), basvuru.id, "duzeltme", "/staj-sonu")
    db.flush()


def notlari_yaz(db: Session, basvuru: Basvuru, uye: Kullanici, notlar: dict[str, str | None]) -> None:
    _durum_iste(basvuru, BEKLENEN, DEGERLENDIRMEDE)
    temiz = {k: str(v).strip().upper() for k, v in notlar.items() if v}
    if not set(temiz) <= set(SICIL_BASLIKLARI) or not set(temiz.values()) <= set(NOTLAR):
        raise IsKuraliHatasi(422, "Sicil fişindeki not A, B, C ya da D olmalı.")
    ss = kayit(db, basvuru)
    if SICIL_FISI not in ss.teslimler:
        raise IsKuraliHatasi(409, "Önce sicil fişini teslim aldığını işaretle.")
    ss.sicil_notlari = temiz
    islem_yaz(db, "sicil_notlari", kullanici_id=uye.id, basvuru_id=basvuru.id)      # notlar kayda yazılmaz
    db.flush()


def ortalama(notlar: dict[str, str]) -> float | None:
    return round(sum(NOTLAR[n] for n in notlar.values()) / len(notlar), 2) if notlar else None


def sonuc_engelleri(db: Session, basvuru: Basvuru) -> list[str]:
    """Başarılı sayılmadan önce tamamlanması gerekenler."""
    ss = basvuru.staj_sonu
    cikti = [f"{TESLIM_ADLARI[t]} teslim alınmadı." for t in eldeki_eksikler(db, basvuru)]
    if _acik(db, basvuru, "sicil_fisi") and _madde_acik(db, basvuru, 35) and (
            ss is None or set(ss.sicil_notlari) != set(SICIL_BASLIKLARI)):
        cikti.append("Sicil fişindeki beş not da yazılmadı.")
    return cikti


def uyarilar(db: Session, basvuru: Basvuru) -> list[str]:
    """Komisyonun karardan önce bakması gerekenler; hiçbiri kararı engellemez."""
    ss, cikti = basvuru.staj_sonu, []
    if ss is None:
        return []
    son = son_teslim(db, basvuru)
    if son and _madde_acik(db, basvuru, 43):
        if ss.ilk_gonderim_gunu and ss.ilk_gonderim_gunu > son:
            cikti.append(f"Defter {(ss.ilk_gonderim_gunu - son).days} gün geç yüklendi; son gün {okunur_tarih(son)} idi.")
        gec = [TESLIM_ADLARI[t] for t in (BASVURU_BELGESI, SICIL_FISI)
               if t in ss.teslimler and date.fromisoformat(ss.teslimler[t]["gun"]) > son]
        if gec:
            cikti.append(f"Geç teslim edildi: {', '.join(gec)}.")
    if "D" in ss.sicil_notlari.values():
        cikti.append("Sicil fişinde D (Başarısız) notu var.")
    ort = ortalama(ss.sicil_notlari)
    sinir = ayarlar.deger(db, basvuru.donem_id, "sicil_gecme_ortalamasi")
    if ort is not None and sinir is not None and len(ss.sicil_notlari) == len(SICIL_BASLIKLARI) and ort < sinir:
        cikti.append(f"Sicil fişi ortalaması {_sayi(ort)}; geçme sınırı {_sayi(sinir)}.")
    if ss.vlog_baglantisi and _madde_acik(db, basvuru, 41):
        en_az = ayarlar.deger(db, basvuru.donem_id, "vlog_en_az_dakika")
        cikti.append(f"Videoya bak: en az {en_az} dakika, stajın ilk, orta ve son gününden bölümler olmalı.")
    return cikti


def _sayi(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def sonuclandir(db: Session, basvuru: Basvuru, uye: Kullanici, kabul_gun: int, notu: str | None) -> None:
    """Sicil fişinin altındaki "... iş günü kabulü, ... iş günü red". Bütün günler kabulse staj başarılıdır."""
    _durum_iste(basvuru, DEGERLENDIRMEDE)
    if not 0 <= kabul_gun <= basvuru.gun_sayisi:
        raise IsKuraliHatasi(422, f"Kabul edilen gün 0 ile {basvuru.gun_sayisi} arasında olmalı.")
    notu = (notu or "").strip() or None
    basarili = kabul_gun == basvuru.gun_sayisi
    if basarili:
        engel = sonuc_engelleri(db, basvuru)
        if engel:
            raise IsKuraliHatasi(409, " ".join(engel))
    elif notu is None:
        raise IsKuraliHatasi(422, "Günlerin neden kabul edilmediğini yaz; öğrenci bunu görecek.")
    ss = kayit(db, basvuru)
    ss.kabul_gun, ss.sonuc_notu, ss.sonuc_zamani, ss.sonuc_uye_id = kabul_gun, notu, saat.simdi(), uye.id
    red = basvuru.gun_sayisi - kabul_gun
    durum_degistir(db, basvuru, BasvuruDurumu.tamamlandi if basarili else BasvuruDurumu.basarisiz, uye.id,
                   notu or f"{kabul_gun} iş günü kabul edildi.")
    if basarili:
        bildirimler.yaz(db, basvuru.ogrenci_id, "Stajın kabul edildi",
                        f"{kabul_gun} iş günün kabul edildi. OBS'ye danışmanın işleyecek.", basvuru.id, adres="/staj-sonu")
        _danismana(db, basvuru, "Staj başarılı, OBS'ye işlenecek", (
            f"{_kim(basvuru)}, {_hangi_staj(basvuru)} ({okunur_tarih(basvuru.baslangic)} - {okunur_tarih(basvuru.bitis)}): "
            f"{kabul_gun} iş günü kabul edildi. OBS'ye işleyebilirsin."))
    else:
        bildirimler.yaz(db, basvuru.ogrenci_id, "Stajın kabul edilmedi" if kabul_gun == 0 else "Stajının bir bölümü kabul edilmedi",
                        f"{kabul_gun} iş günü kabul, {red} iş günü red. Nedeni \"Staj sonu\" sayfasında yazıyor.", basvuru.id, adres="/staj-sonu")
    db.flush()


def sonucu_geri_al(db: Session, basvuru: Basvuru, uye: Kullanici, neden: str) -> None:
    """Yanlış verilen karar düzeltilebilsin diye; kim, ne zaman, neden geri aldığı kaydedilir."""
    _durum_iste(basvuru, *SONUCLANAN)
    neden = neden.strip()
    if not neden:
        raise IsKuraliHatasi(422, "Sonucu neden geri aldığını yaz.")
    ss, basariliydi = kayit(db, basvuru), basvuru.durum == BasvuruDurumu.tamamlandi.value
    ss.kabul_gun = ss.sonuc_notu = ss.sonuc_zamani = ss.sonuc_uye_id = None
    durum_degistir(db, basvuru, BasvuruDurumu.degerlendirmede, uye.id, neden)
    bildirimler.yaz(db, basvuru.ogrenci_id, "Staj sonucun yeniden değerlendiriliyor",
                    "Komisyon verdiği sonucu geri aldı; yeni sonuç sana bildirilecek.", basvuru.id, adres="/staj-sonu")
    if basariliydi:
        _danismana(db, basvuru, "Staj sonucu geri alındı", (
            f"{_kim(basvuru)}, {_hangi_staj(basvuru)}: komisyon sonucu yeniden değerlendiriyor. OBS'ye işlediysen bekle."))
    db.flush()


def _kim(basvuru: Basvuru) -> str:
    return f"{basvuru.ogrenci.ad_soyad} ({basvuru.ogrenci.ogrenci_no})"


def _hangi_staj(basvuru: Basvuru) -> str:
    return f"{basvuru.kacinci_staj}. staj"


def _danismana(db: Session, basvuru: Basvuru, baslik: str, metin: str) -> None:
    ss = basvuru.staj_sonu
    alici = db.get(Kullanici, ss.danisman_id) if ss.danisman_id else None
    if alici is not None and alici.aktif:
        bildirimler.yaz(db, alici.id, baslik, metin, basvuru.id)
    else:
        bildirimler.komisyona(db, "Danışmana bildirilemedi", (
            f"{_kim(basvuru)} için danışman seçilmemiş ya da hesabı kapalı. Sonucu danışmanına sen ilet."), basvuru.id)


# --- görünüm --------------------------------------------------------------------------------


def _belge(belge: Belge | None) -> dict | None:
    return None if belge is None else {
        "id": belge.id, "ad": belge.ozgun_ad, "yukleme": belge.yukleme, "mime_turu": belge.mime_turu}


def ortak_gorunum(db: Session, basvuru: Basvuru) -> dict:
    ss, yuklenen = basvuru.staj_sonu, gecerli_belgeler(basvuru)
    son, teslimler = son_teslim(db, basvuru), ss.teslimler if ss else {}
    danisman = db.get(Kullanici, ss.danisman_id) if ss and ss.danisman_id else None
    return {
        "basvuru_id": basvuru.id, "durum": basvuru.durum, "kacinci_staj": basvuru.kacinci_staj,
        "staj_turu": basvuru.staj_turu, "baslangic": basvuru.baslangic, "bitis": basvuru.bitis,
        "gun_sayisi": basvuru.gun_sayisi,
        "son_teslim": son, "teslim_kurali": teslim_kurali(db, basvuru),
        "kalan_gun": (son - saat.bugun()).days if son else None,
        "belgeler": [{"tur": t, "ad": BELGE_ADLARI[t], "belge": _belge(yuklenen.get(t))} for t in istenen_belgeler(db, basvuru)],
        "defter_sayfa": ss.defter_sayfa if ss else None,
        "vlog_isteniyor": _acik(db, basvuru, "vlog"),
        "vlog_en_az_dakika": ayarlar.deger(db, basvuru.donem_id, "vlog_en_az_dakika"),
        "vlog_baglantisi": ss.vlog_baglantisi if ss else None,
        "danisman": danisman and {"id": danisman.id, "ad": danisman.ad_soyad or danisman.eposta},
        "elden": [{"ne": t, "ad": TESLIM_ADLARI[t], "gun": (teslimler.get(t) or {}).get("gun")}
                  for t in elden_teslimler(db, basvuru)],
        "defter_istek_notu": ss.defter_istek_notu if ss else None,
        "gonderim_zamani": ss.gonderim_zamani if ss else None,
        "duzeltme_notu": ss.duzeltme_notu if ss else None,
        "sonuc": None if ss is None or ss.sonuc_zamani is None else {
            "basarili": basvuru.durum == BasvuruDurumu.tamamlandi.value, "kabul_gun": ss.kabul_gun,
            "red_gun": basvuru.gun_sayisi - ss.kabul_gun, "notu": ss.sonuc_notu, "zaman": ss.sonuc_zamani},
    }


def ogrenciye(db: Session, basvuru: Basvuru) -> dict:
    """Sicil fişinin içeriği burada yer almaz."""
    bugun = saat.bugun()
    bekliyor = _talep_bekliyor(basvuru)
    return {
        **ortak_gorunum(db, basvuru),
        "yuklenebilir": basvuru.durum == BEKLENEN or (basvuru.durum in SUREN_DURUMLAR and bugun >= basvuru.bitis
                                                      and not (bekliyor and bugun > basvuru.bitis)),
        "gonderilebilir": basvuru.durum == BEKLENEN and not eksikler(db, basvuru),
        "eksikler": eksikler(db, basvuru), "talep_bekliyor": bekliyor,
        "en_buyuk_mb": belge_dosyasi.en_cok_mb(ayarlar.deger(db, basvuru.donem_id, "en_buyuk_defter_mb")),
        "danismanlar": [{"id": d.id, "ad": d.ad_soyad or d.eposta} for d in danismanlar(db)],
    }


def ogrencinin_stajlari(db: Session, ogrenci: Kullanici) -> list[dict]:
    """Onaylanmış stajlar, yenisi önce. Açılınca, stajı bitmiş olan teslim aşamasına geçer."""
    cikti = []
    for b in db.scalars(select(Basvuru).where(
            Basvuru.ogrenci_id == ogrenci.id, Basvuru.durum.in_((*SUREN_DURUMLAR, *STAJ_SONU_DURUMLARI)))
            .order_by(Basvuru.id.desc())):
        teslime_gecir(db, b)
        cikti.append(ogrenciye(db, b))
    return cikti


def komisyona(db: Session, basvuru: Basvuru, gizli_gorur: bool) -> dict | None:
    """İnceleme ekranındaki bölüm. gizli_gorur: komisyon; danışman ve büro sicil fişini ve notları görmez."""
    if basvuru.durum not in (*SUREN_DURUMLAR, *STAJ_SONU_DURUMLARI):
        return None
    ss = basvuru.staj_sonu
    uye = db.get(Kullanici, ss.sonuc_uye_id) if ss and ss.sonuc_uye_id else None
    veri = {**ortak_gorunum(db, basvuru), "sonuc_uyesi": uye and (uye.ad_soyad or uye.eposta), "gizli_gorur": gizli_gorur}
    if not gizli_gorur:
        if veri["sonuc"]:
            veri["sonuc"]["notu"] = None
        return {**veri, "vlog_baglantisi": None, "duzeltme_notu": None, "defter_istek_notu": None}
    notlar = ss.sicil_notlari if ss else {}
    return {
        **veri,
        "sicil_isteniyor": _acik(db, basvuru, "sicil_fisi"),
        "sicil_belgesi": _belge(gecerli_belgeler(basvuru).get(SICIL)),
        "sicil_basliklari": [{"ad": k, "metin": v, "deger": notlar.get(k)} for k, v in SICIL_BASLIKLARI.items()],
        "not_adlari": NOT_ADLARI, "ortalama": ortalama(notlar),
        "gecme_siniri": ayarlar.deger(db, basvuru.donem_id, "sicil_gecme_ortalamasi"),
        "uyarilar": uyarilar(db, basvuru), "engeller": sonuc_engelleri(db, basvuru),
        "defter_istenebilir": basvuru.durum in (BEKLENEN, DEGERLENDIRMEDE) and not (ss and ss.defter_istendi),
        "teslim_isaretlenebilir": basvuru.durum not in SONUCLANAN,
        "notlar_yazilabilir": basvuru.durum in (BEKLENEN, DEGERLENDIRMEDE),
        "karar_verilebilir": basvuru.durum == DEGERLENDIRMEDE,
        "geri_alinabilir": basvuru.durum in SONUCLANAN,
    }

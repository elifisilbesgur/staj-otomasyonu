"""Zamanlanmış hatırlatmalar (güncel_ayarlar 10. bölüm). Zamanlayıcı birkaç dakikada bir çağırır.

Öğrenciye:
- başvurusu öğrencideyse: süre bitmeden 3 gün önce ve son gün
- komisyon düzeltme istediyse ya da başvuru öğrenciye döndüyse: 2 günde bir, en çok 3 kez; sonra komisyona bildirilir
- staja 10 gün kala onay hâlâ gelmediyse: komisyona yaz
- staja 3 gün kala: SGK kaydını e-Devlet'ten kontrol et
- staj bitince: teslim edilecekler ve son gün; son güne 10, 3 ve 1 gün kala; süre geçince bir kez
Komisyona: haftalık SGK listesi (app.sgk_listesi)

Gönderilen her hatırlatma işlem kaydına anahtarıyla yazılır; aynı anahtar ikinci kez gitmez. Sunucu bir gün kapalı
kalırsa kaçan hatırlatma sonraki çalışmada gider. Saat 08.00'den önce hiçbiri gitmez.
"""

from collections.abc import Callable
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import ayarlar, bildirimler, saat, sgk_listesi, staj_sonu
from app.basvuru_islemleri import basvuru_son_gunu, islem_yaz, son_kabul_gunu
from app.modeller import KARAR_BEKLEYEN_DURUMLAR, Basvuru, BasvuruDurumu, IslemKaydi
from app.tarih import okunur_tarih
from app.veritabani import OturumYap

HATIRLATMA = "hatirlatma"
BASVURU_ESIKLERI = (3, 0)
ONAY_ESIGI, SGK_ESIGI = 10, 3
TESLIM_ESIKLERI = (3, 1)                 # ilki ayardan gelir (teslim_hatirlatma_gun)
TASLAK = (BasvuruDurumu.taslak.value, BasvuruDurumu.eksik_var.value, BasvuruDurumu.onay_bekliyor.value)


def _bir_kez(db: Session, basvuru: Basvuru, anahtar: str, baslik: str, metin: str, adres: str = "/basvurum") -> bool:
    if db.scalar(select(IslemKaydi.id).where(
            IslemKaydi.basvuru_id == basvuru.id, IslemKaydi.islem == HATIRLATMA, IslemKaydi.yeni == anahtar).limit(1)):
        return False
    bildirimler.yaz(db, basvuru.ogrenci_id, baslik, metin, basvuru.id, "hatirlatma", adres)
    islem_yaz(db, HATIRLATMA, kullanici_id=None, basvuru_id=basvuru.id, yeni=anahtar, neden=baslik)
    return True


def _esik(kalan: int, esikler: tuple[int, ...]) -> int | None:
    """Girilmiş en küçük eşik: 10, 3, 1 için 2 gün kala 3. Süre geçtiyse None."""
    return min((e for e in esikler if kalan <= e), default=None) if kalan >= 0 else None


def _basvuru_suresi(db: Session, b: Basvuru) -> int:
    """Uyarısız başvurunun ve dönemin son günlerinden yakın olanı."""
    en_az = ayarlar.deger(db, b.donem_id, "teslim_en_az_gun_once")
    son = basvuru_son_gunu(b.baslangic, en_az)
    if son_kabul_gunu(db, b.donem) is not None:
        son = min(son, b.donem.kapanis)
    esik = _esik((son - saat.bugun()).days, BASVURU_ESIKLERI)
    if b.ilk_gonderim_gunu is not None or esik is None:
        return 0
    return _bir_kez(db, b, f"basvuru:{son.isoformat()}:{esik}", "Başvurunu göndermeyi unutma", (
        f"Başvurun henüz gönderilmedi. {okunur_tarih(b.baslangic)} günü başlayacak stajın için son gün "
        f"{okunur_tarih(son)}."))


def _duzeltme(db: Session, b: Basvuru) -> int:
    if b.ilk_gonderim_gunu is None:
        return 0             # hiç gönderilmemiş taslak
    son_gecis = db.scalar(select(IslemKaydi).where(
        IslemKaydi.basvuru_id == b.id, IslemKaydi.islem == "durum", IslemKaydi.yeni == b.durum)
        .order_by(IslemKaydi.id.desc()).limit(1))
    if son_gecis is None:
        return 0
    aralik = ayarlar.deger(db, b.donem_id, "hatirlatma_araligi_gun")
    en_cok = ayarlar.deger(db, b.donem_id, "en_cok_hatirlatma")
    onceki = db.scalars(select(IslemKaydi).where(
        IslemKaydi.basvuru_id == b.id, IslemKaydi.islem == HATIRLATMA, IslemKaydi.yeni.like(f"duzeltme:{son_gecis.id}:%"))
        .order_by(IslemKaydi.id)).all()
    son_zaman = onceki[-1].zaman if onceki else son_gecis.zaman
    if len(onceki) > en_cok or (saat.simdi() - son_zaman) < timedelta(days=aralik):
        return 0
    anahtar = f"duzeltme:{son_gecis.id}:{len(onceki) + 1}"
    if len(onceki) == en_cok:
        bildirimler.komisyona(db, "Öğrenci düzeltmeyi yapmadı", (
            f"{b.ogrenci.ad_soyad} ({b.ogrenci.ogrenci_no}) {en_cok} hatırlatmaya rağmen başvurusunu düzeltip göndermedi."), b.id)
        islem_yaz(db, HATIRLATMA, kullanici_id=None, basvuru_id=b.id, yeni=anahtar, neden="Komisyona bildirildi.")
        return 1
    return _bir_kez(db, b, anahtar, "Başvurun düzeltilmeyi bekliyor",
                    "İstenen düzeltmeyi yapıp başvurunu yeniden gönder.")


def _onay_gelmedi(db: Session, b: Basvuru) -> int:
    kalan = (b.baslangic - saat.bugun()).days
    if not 0 < kalan <= ONAY_ESIGI:
        return 0
    return _bir_kez(db, b, f"onay:{b.baslangic.isoformat()}", "Başvurun henüz onaylanmadı", (
        f"Stajına {kalan} gün kaldı ama başvurun karar bekliyor. Komisyona yazıp durumunu sor. Onay gelmeden staja başlama."))


def _sgk(db: Session, b: Basvuru) -> int:
    kalan = (b.baslangic - saat.bugun()).days
    if not 0 <= kalan <= SGK_ESIGI or sgk_listesi.yurt_disi_mi(b):
        return 0
    return _bir_kez(db, b, f"sgk:{b.baslangic.isoformat()}", "SGK kaydını kontrol et", (
        f"Stajın {okunur_tarih(b.baslangic)} günü başlıyor. SGK giriş kaydının açıldığını e-Devlet'ten kontrol et. "
        "Kayıt görünmüyorsa staja başlama, staj bürosuna haber ver."))


def _teslim(db: Session, b: Basvuru) -> int:
    son = staj_sonu.son_teslim(db, b)
    kalanlar = staj_sonu.eksikler(db, b) if b.durum == staj_sonu.BEKLENEN else []
    kalanlar += [f"{staj_sonu.TESLIM_ADLARI[t]} teslim edilmedi." for t in staj_sonu.eldeki_eksikler(db, b)]
    if b.durum == staj_sonu.BEKLENEN and not staj_sonu.eksikler(db, b):
        kalanlar.insert(0, "Belgelerin henüz gönderilmedi.")
    if son is None or not kalanlar:
        return 0
    kalan = (son - saat.bugun()).days
    if kalan < 0:
        return _bir_kez(db, b, f"teslim:{son.isoformat()}:gecti", "Teslim süresi geçti", (
            f"Son gün {okunur_tarih(son)} idi. {' '.join(kalanlar)} Hemen tamamla; komisyon geç kaldığını görür."), "/staj-sonu")
    esik = _esik(kalan, (ayarlar.deger(db, b.donem_id, "teslim_hatirlatma_gun"), *TESLIM_ESIKLERI))
    if esik is None:
        return 0
    baslik = "Teslim için bugün son gün" if kalan == 0 else f"Teslim için {kalan} gün kaldı"
    return _bir_kez(db, b, f"teslim:{son.isoformat()}:{esik}", baslik,
                    f"Son gün {okunur_tarih(son)}. {' '.join(kalanlar)}", "/staj-sonu")


def calistir(db: Session) -> int:
    """Günün hatırlatmalarını yazar, stajı bitenleri teslim aşamasına alır. Yazılan bildirim sayısını döndürür."""
    db.execute(select(func.pg_advisory_xact_lock(726201)))      # iki süreç aynı hatırlatmayı iki kez yazmasın
    sayi = 0
    isler = [
        (TASLAK, _basvuru_suresi), ((BasvuruDurumu.duzeltme_istendi.value, BasvuruDurumu.eksik_var.value), _duzeltme),
        (tuple(d.value for d in KARAR_BEKLEYEN_DURUMLAR), _onay_gelmedi), (staj_sonu.SUREN_DURUMLAR, staj_sonu.teslime_gecir),
        (staj_sonu.SUREN_DURUMLAR, _sgk), ((staj_sonu.BEKLENEN, staj_sonu.DEGERLENDIRMEDE), _teslim),
    ]
    for durumlar, is_ in isler:
        for b in db.scalars(select(Basvuru).where(Basvuru.durum.in_(durumlar)).order_by(Basvuru.id)).all():
            sayi += is_(db, b)
    return sayi + sgk_listesi.hatirlat(db)


def calistir_ve_gonder(oturum_yap: Callable[[], Session] = OturumYap) -> None:
    """Zamanlayıcının çağırdığı iş (app.okuma_isi)."""
    if saat.simdi().astimezone(saat.TURKIYE).hour < sgk_listesi.HATIRLATMA_SAATI:
        return
    with oturum_yap() as db:
        yazildi = calistir(db)
        db.commit()
    if yazildi:
        bildirimler.epostalari_gonder(oturum_yap)

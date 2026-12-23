"""Haftalık SGK giriş listesi (hocanın isteği, 23 Aralık 2026).

Fakültenin SGK girişi için ayrı bir formu yoktur: giriş bilgileri EK-3 Excel'indedir. Bu yüzden liste aynı şablonla,
yalnızca o hafta başlayacak stajlarla doldurulur; dönem ayrımı yapılmaz. Liste, haftanın pazartesisinden önceki
çarşamba hazır olmalıdır. Yurt dışı stajında SGK girişi istenmediği için o stajlar listeye girmez.

Komisyon listeyi indirince "Onaylandı" başvurular "Büroda" olur. Sonradan onaylanan ya da tarihi değişen başvuru
"Onaylandı" durumunda kaldığı için haftanın listesi yeniden "iletilmedi" görünür.
"""

from collections import defaultdict
from collections.abc import Callable
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import bildirimler, saat, toplu_islem as ti
from app.basvuru_islemleri import IsKuraliHatasi, form_bilgileri, gecerli_belgeler, islem_yaz, kabul_formu
from app.ek1_bicim import eh_coz
from app.modeller import KARAR_BEKLEYEN_DURUMLAR, Basvuru, BasvuruDurumu, IslemKaydi, Kullanici
from app.tarih import okunur_tarih
from app.veritabani import OturumYap

HAZIRLIK_GUNU = 5                 # pazartesiden 5 gün önce: bir önceki çarşamba
HATIRLATMA_SAATI = 8              # Türkiye saatiyle; gece bildirim gitmez
HATIRLATMA = "sgk_hatirlatma"


def pazartesi(gun: date) -> date:
    return gun - timedelta(days=gun.weekday())


def son_hazirlik_gunu(hafta: date) -> date:
    return hafta - timedelta(days=HAZIRLIK_GUNU)


def yurt_disi_mi(basvuru: Basvuru) -> bool:
    form = form_bilgileri(basvuru)
    if form is not None and form.get("yurt_disi") is not None:
        return form["yurt_disi"] is True
    belge = gecerli_belgeler(basvuru).get(kabul_formu(basvuru.staj_turu))
    if belge is None or belge.okuma is None:
        return False
    duzeltme = (belge.okuma.duzeltmeler or {}).get("yurt_disi")
    okunan = duzeltme or ((belge.okuma.veri or {}).get("alanlar") or {}).get("yurt_disi") or {}
    return eh_coz(okunan.get("deger")) is True


def _haftadakiler(db: Session, durumlar, hafta: date | None = None) -> list[Basvuru]:
    sorgu = select(Basvuru).where(Basvuru.durum.in_(durumlar))
    if hafta is not None:
        sorgu = sorgu.where(Basvuru.baslangic >= hafta, Basvuru.baslangic < hafta + timedelta(days=7))
    return sorted(db.scalars(sorgu), key=ti.ogrenci_sirasi)


def _talep_bekliyor(basvuru: Basvuru) -> bool:
    return any(t.durum == "bekliyor" for t in basvuru.talepler)


def _hafta_ozeti(hafta: date, basvurular: list[Basvuru]) -> dict:
    listede, yurt_disi, karar_bekleyen = [], 0, 0
    for b in basvurular:
        if yurt_disi_mi(b):
            yurt_disi += b.durum in ti.LISTEDEKI_DURUMLAR
        elif b.durum in ti.LISTEDEKI_DURUMLAR:
            listede.append(b)
        else:
            karar_bekleyen += 1
    iletilmeyen = sum(b.durum == BasvuruDurumu.onaylandi.value for b in listede)
    son_gun, bugun = son_hazirlik_gunu(hafta), saat.bugun()
    return {
        "hafta": hafta, "son_gun": son_gun, "kalan_gun": (son_gun - bugun).days,
        "ogrenci": len(listede), "iletilmeyen": iletilmeyen, "karar_bekleyen": karar_bekleyen, "yurt_disi": yurt_disi,
        "talep_bekleyen": sum(_talep_bekliyor(b) for b in listede),
    }


def haftalar(db: Session) -> list[dict]:
    """SGK girişi yapılmamış başvurusu olan haftalar, yakın olan önce. Karar bekleyenler yalnızca sayılır."""
    durumlar = (*ti.LISTEDEKI_DURUMLAR, *(d.value for d in KARAR_BEKLEYEN_DURUMLAR))
    gruplar: dict[date, list[Basvuru]] = defaultdict(list)
    for b in _haftadakiler(db, durumlar):
        gruplar[pazartesi(b.baslangic)].append(b)
    return [_hafta_ozeti(h, gruplar[h]) for h in sorted(gruplar)]


def excel(db: Session, gun: date, kullanici: Kullanici) -> tuple[bytes, date]:
    hafta = pazartesi(gun)
    basvurular = [b for b in _haftadakiler(db, ti.LISTEDEKI_DURUMLAR, hafta) if not yurt_disi_mi(b)]
    if not basvurular:
        raise IsKuraliHatasi(409, "Bu hafta başlayan, SGK girişi bekleyen onaylı staj yok.")
    icerik = ti.ek3_excel(db, basvurular)
    ti.ek3_indirildi(db, basvurular, kullanici, islem="sgk_listesi_indirildi", ad="Haftalık SGK giriş listesi",
                     ayrinti={"hafta": hafta.isoformat()})
    return icerik, hafta


# --- hatırlatma ---------------------------------------------------------------------------


def _hatirlatma_gunleri(db: Session, hafta: date) -> set[str]:
    kayitlar = db.scalars(select(IslemKaydi).where(IslemKaydi.islem == HATIRLATMA, IslemKaydi.yeni == hafta.isoformat()))
    return {k.ayrinti["gun"] for k in kayitlar}


def hatirlat(db: Session) -> bool:
    """Gelecek pazartesinin listesi büroya iletilmediyse komisyona bildirim yazar.

    Hafta başında bir kez, son gün olan çarşamba bir kez. Çarşamba geçtiyse iletilmeyen öğrenci kaldığı sürece her
    gün. Aynı gün ikinci kez yazmaz."""
    bugun = saat.bugun()
    hafta = pazartesi(bugun) + timedelta(days=7)
    son_gun = son_hazirlik_gunu(hafta)
    ozet = next((h for h in haftalar(db) if h["hafta"] == hafta), None)
    if ozet is None or not (ozet["iletilmeyen"] or ozet["karar_bekleyen"]):
        return False
    gunler = _hatirlatma_gunleri(db, hafta)
    if bugun.isoformat() in gunler or (gunler and bugun < son_gun) or (bugun > son_gun and not ozet["iletilmeyen"]):
        return False
    parcalar = []
    if ozet["iletilmeyen"]:
        parcalar.append(f"{ozet['iletilmeyen']} öğrenci henüz büroya iletilmedi.")
    if ozet["karar_bekleyen"]:
        parcalar.append(f"{ozet['karar_bekleyen']} başvuru kararını bekliyor.")
    if ozet["talep_bekleyen"]:
        parcalar.append(f"{ozet['talep_bekleyen']} öğrencinin iptal ya da tarih talebi var, önce onu karara bağla.")
    if bugun < son_gun:
        baslik = "SGK giriş listesini hazırla"
    elif bugun == son_gun:
        baslik = "SGK giriş listesi için bugün son gün"
    else:
        baslik = "SGK giriş listesi gecikti"
    bildirimler.komisyona(db, baslik, (
        f"{okunur_tarih(hafta)} haftasında başlayacak stajların listesi {okunur_tarih(son_gun)} gününe kadar "
        f"hazır olmalı. {' '.join(parcalar)} Listeyi \"Toplu işlem\" sayfasından indirebilirsin."))
    islem_yaz(db, HATIRLATMA, kullanici_id=None, yeni=hafta.isoformat(), neden=baslik,
              ayrinti={"gun": bugun.isoformat()})
    return True


def hatirlat_ve_gonder(oturum_yap: Callable[[], Session] = OturumYap) -> None:
    """Zamanlayıcının çağırdığı iş (app.okuma_isi)."""
    if saat.simdi().astimezone(saat.TURKIYE).hour < HATIRLATMA_SAATI:
        return
    with oturum_yap() as db:
        yazildi = hatirlat(db)
        db.commit()
    if yazildi:
        bildirimler.epostalari_gonder(oturum_yap)

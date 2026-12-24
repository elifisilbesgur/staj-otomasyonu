"""Hoca uç noktaları: başvuru listesi, başvuru inceleme ve karar.

Ekranlar (docs/taslaklar): 5 başvurular, 6 başvuru inceleme. Sayfalar frontend/src/sayfalar/hoca.

Kim ne yapar (18 Aralık 2026 kararı):
- Komisyon başkanı ve üyesi: her şeyi görür, belgeyi açar, onaylar, düzeltme ister, reddeder.
  Burada yetkileri aynıdır; birinin kararı yeter, ilk verilen karar geçerlidir. Hesapları yalnızca başkan yönetir
  (app.hesap_api).
- Karardan önce başvuru "İncelemeye Al" ile kilitlenir; o ana kadar öğrenci geri çekip değiştirebilir.
- Süreyi esnetme yetkisi yalnızca komisyon ekranındadır: geç başvuruyu gerekçeyle onaylar, dönem
  kapandıktan sonra bir öğrencinin başvurusunu açar. Öğrenci bunu görmez.
- Danışman ve staj bürosu: listeyi ve okunan bilgileri salt okunur görür; belge açamaz, karar veremez,
  öğrencinin kişisel bilgilerini görmez (app.kisisel).
- Öğrenci: bu uçların hiçbirine giremez (403).

Her karar işlem kaydına kim, ne zaman, neden bilgisiyle yazılır.
"""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app import basvuru_islemleri as bi, bildirimler, denetim_raporu, kisisel, staj_sonu, talepler
from app.basvuru_api import _hata, basvuru_detay, gizli_ek3, tam_degerler
from app.basvuru_formu import okunur_bilgiler
from app.giris import rol_gerekli
from app.kontroller import etiket
from app.modeller import (
    KOMISYON,
    OGRENCIDE_DURUMLAR,
    Basvuru,
    BasvuruDurumu,
    Donem,
    IslemKaydi,
    KontrolSonucuKaydi,
    Kullanici,
    Rol,
)
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api/hoca")

HOCA_ROLLERI = (*KOMISYON, Rol.danisman, Rol.buro)
HOCA = rol_gerekli(*HOCA_ROLLERI)
KOMISYON_YETKISI = rol_gerekli(*KOMISYON)

ROL_METINLERI = {
    Rol.ogrenci: "Öğrenci", Rol.baskan: "Komisyon başkanı", Rol.uye: "Komisyon üyesi",
    Rol.danisman: "Danışman", Rol.buro: "Staj bürosu",
}

# Listedeki sekmeler: hangi durumlar hangi sekmede görünür
SEKMELER = {
    "bekleyen": {BasvuruDurumu.komisyonda},
    "incelenen": {BasvuruDurumu.incelemede},
    "ogrencide": set(OGRENCIDE_DURUMLAR),
    "onaylanan": {BasvuruDurumu.onaylandi, BasvuruDurumu.buroda, BasvuruDurumu.stajda,
                  BasvuruDurumu.belgeler_bekleniyor},
    "degerlendirme": {BasvuruDurumu.degerlendirmede},
    "biten": {BasvuruDurumu.tamamlandi, BasvuruDurumu.basarisiz},
    "reddedilen": {BasvuruDurumu.reddedildi, BasvuruDurumu.iptal},
}
SEKME_ADLARI = {"bekleyen": "Bekleyen", "incelenen": "İncelenen", "ogrencide": "Öğrencide", "onaylanan": "Onaylanan",
                "degerlendirme": "Değerlendirme", "biten": "Biten",
                "reddedilen": "Reddedilen"}

TALEP_SEKMESI = "talep"

IZIN_TURLERI = {"gec_basvuru": "Dönem kapandıktan sonra başvuru", "sure_esnetme": "Süre esnetildi"}

KARARLAR = {
    "onayla": (BasvuruDurumu.onaylandi, "Başvuru onaylandı."),
    "reddet": (BasvuruDurumu.reddedildi, "Başvuru reddedildi."),
}


def _hoca_basvurusu(db: Session, basvuru_id: int, kilitle: bool = False) -> Basvuru:
    """kilitle: iki üye aynı anda karar verirse ikincisi bekler ve ilk kararı görür."""
    basvuru = db.get(Basvuru, basvuru_id, with_for_update={"of": Basvuru} if kilitle else None)
    if basvuru is None:
        raise HTTPException(404, "Başvuru bulunamadı.")
    return basvuru


def _okunan(basvuru: Basvuru, tur: str, alan: str) -> str | None:
    """Belgedeki bir bilginin geçerli değeri (öğrencinin düzeltmesi varsa o); kontrol çalıştırmadan."""
    belge = bi.gecerli_belgeler(basvuru).get(tur)
    okuma = belge.okuma if belge else None
    if okuma is None:
        return None
    duzeltme = (okuma.duzeltmeler or {}).get(alan)
    if duzeltme:
        return duzeltme.get("deger")
    return ((okuma.veri or {}).get("alanlar") or {}).get(alan, {}).get("deger")


def _duzeltilen_alanlar(basvuru: Basvuru) -> list[str]:
    cikti = []
    for tur, belge in bi.gecerli_belgeler(basvuru).items():
        if belge.okuma is not None:
            cikti += [f"{tur}: {etiket(a)}" for a in (belge.okuma.duzeltmeler or {})]
    return cikti


def _inceleyen(basvuru: Basvuru) -> str | None:
    """Başvuruyu incelemeye alan komisyon üyesi; yalnızca görevlilere gösterilir."""
    if basvuru.durum != BasvuruDurumu.incelemede.value or basvuru.inceleyen is None:
        return None
    return basvuru.inceleyen.ad_soyad or basvuru.inceleyen.eposta


def _liste_satiri(db: Session, basvuru: Basvuru, kisisel_gorur: bool) -> dict:
    sonuclar = db.scalars(select(KontrolSonucuKaydi).where(
        KontrolSonucuKaydi.basvuru_id == basvuru.id, KontrolSonucuKaydi.sonuc == "hocaya_duser",
    ).order_by(KontrolSonucuKaydi.madde_no)).all()
    def mesaj(s: KontrolSonucuKaydi) -> str | None:
        # Danışman ve büroda kişisel bilgiye bakan maddenin yalnızca adı yazar
        if s.mesaj and not kisisel_gorur and kisisel.kisisel_mi(s.alanlar):
            return f"{s.madde_no}. madde: ayrıntısını komisyon görür"
        return s.mesaj

    talep = talepler.bekleyen(basvuru)
    dikkat = [f"{talepler.TURLER[talep.tur]} talebi var"] if talep else []
    dikkat += [f"{a} bilgisini öğrenci düzeltti" for a in _duzeltilen_alanlar(basvuru)]
    dikkat += [mesaj(s) for s in sonuclar if s.dikkat and s.mesaj]
    rutin = [mesaj(s) for s in sonuclar if not s.dikkat and s.mesaj]
    ogrenci = basvuru.ogrenci
    return {
        "id": basvuru.id,
        "ogrenci": {"ad_soyad": ogrenci.ad_soyad, "ogrenci_no": ogrenci.ogrenci_no},
        "donem": {"id": basvuru.donem_id, "yil": basvuru.donem.yil, "staj_turu": basvuru.donem.staj_turu.value},
        "kacinci_staj": basvuru.kacinci_staj,
        "baslangic": basvuru.baslangic, "bitis": basvuru.bitis, "cumartesi": basvuru.cumartesi,
        "isyeri": _okunan(basvuru, bi.kabul_formu(basvuru.staj_turu), "isyeri_adi"),
        "durum": basvuru.durum, "durum_metni": bi.DURUM_METINLERI[basvuru.durum],
        "gonderim_zamani": basvuru.gonderim_zamani,
        "inceleyen": _inceleyen(basvuru),
        "isaretli": bool(dikkat),
        "dikkat": dikkat,
        "rutin": rutin,
    }


@router.get("/basvurular")
def basvurular(
    sekme: str = "bekleyen", ogrenci: str = "", donem_id: int | None = None,
    kullanici: Kullanici = Depends(HOCA), db: Session = Depends(db_oturumu),
) -> dict:
    """İşaretli (dikkat isteyen) başvurular üstte. Durum sekmesine, öğrenci adına ya da numarasına
    ve döneme göre süzülür."""
    if sekme not in (*SEKMELER, TALEP_SEKMESI, "hepsi"):
        raise HTTPException(422, "Bilinmeyen sekme.")
    donemler = db.scalars(select(Donem).order_by(Donem.yil.desc(), Donem.staj_turu)).all()
    sorgu = select(Basvuru).join(Kullanici, Kullanici.id == Basvuru.ogrenci_id)
    if donem_id is not None:
        sorgu = sorgu.where(Basvuru.donem_id == donem_id)
    aranan = ogrenci.strip()
    if aranan:
        sorgu = sorgu.where(or_(Kullanici.ad_soyad.ilike(f"%{aranan}%"), Kullanici.ogrenci_no.ilike(f"%{aranan}%")))
    hepsi = db.scalars(sorgu.order_by(Basvuru.id)).all()

    sayilar = {s: sum(BasvuruDurumu(b.durum) in d for b in hepsi) for s, d in SEKMELER.items()}
    talepli = [b for b in hepsi if talepler.bekleyen(b)]
    if sekme == TALEP_SEKMESI:
        secili = talepli
    else:
        secili = hepsi if sekme == "hepsi" else [b for b in hepsi if BasvuruDurumu(b.durum) in SEKMELER[sekme]]

    satirlar = [_liste_satiri(db, b, kisisel.gorebilir(kullanici)) for b in secili]
    # İşaretliler üstte; sonra gönderim sırası (önce gönderen önce)
    satirlar.sort(key=lambda s: (
        not s["isaretli"],
        s["gonderim_zamani"].timestamp() if s["gonderim_zamani"] else float("inf"),
        s["id"],
    ))
    return {
        "sekme": sekme,
        "sekmeler": [{"ad": s, "metin": SEKME_ADLARI[s], "sayi": sayilar[s]} for s in SEKMELER],
        # Onaylananların içinden, talebi karar bekleyenler; toplam sayıya katılmaz
        "talep_sayisi": len(talepli),
        "donemler": [{"id": d.id, "yil": d.yil, "staj_turu": d.staj_turu.value, "kapanis": d.kapanis,
                      "acilis": d.acilis} for d in donemler],
        "basvurular": satirlar,
        "karar_verebilir": kullanici.rol in KOMISYON,
    }


def _gecmis(db: Session, basvuru: Basvuru) -> list[dict]:
    """Durum geçişleri ve kararlar: kim, ne zaman, neden."""
    kayitlar = db.execute(
        select(IslemKaydi, Kullanici).outerjoin(Kullanici, Kullanici.id == IslemKaydi.kullanici_id)
        .where(IslemKaydi.basvuru_id == basvuru.id, IslemKaydi.islem.in_(("durum", "izin_cevap", *bi.KOMISYON_IZINLERI)))
        .order_by(IslemKaydi.zaman, IslemKaydi.id)
    ).all()
    return [{
        "islem": k.islem,
        "eski": bi.DURUM_METINLERI.get(k.eski, k.eski) if k.islem == "durum" else k.eski,
        "yeni": bi.DURUM_METINLERI.get(k.yeni, k.yeni) if k.islem == "durum" else k.yeni,
        "baslik": "İzin cevabı" if k.islem == "izin_cevap" else IZIN_TURLERI.get(k.islem),
        "neden": k.neden, "zaman": k.zaman,
        "kim": "Sistem" if u is None else (u.ad_soyad or u.eposta),
        "rol": None if u is None else ROL_METINLERI[u.rol],
    } for k, u in kayitlar]


@router.get("/basvurular/{basvuru_id}")
def basvuru_incele(basvuru_id: int, kullanici: Kullanici = Depends(HOCA),
                   db: Session = Depends(db_oturumu)) -> dict:
    basvuru = _hoca_basvurusu(db, basvuru_id)
    detay = basvuru_detay(db, basvuru)
    durum = bi.durum_hesapla(db, basvuru)
    ogrenci = basvuru.ogrenci
    belgeler = bi.gecerli_belgeler(basvuru)
    for tur, bilgi in detay["belgeler"].items():
        if bilgi is not None:
            bilgi["mime_turu"] = belgeler[tur].mime_turu
    for okul in detay["okul_belgeleri"]:
        if okul["belge"] is not None:
            okul["belge"]["mime_turu"] = belgeler[okul["tur"]].mime_turu
    komisyon = kullanici.rol in KOMISYON
    veri = {
        **detay,
        "ogrenci": {"ad_soyad": ogrenci.ad_soyad, "ogrenci_no": ogrenci.ogrenci_no, "eposta": ogrenci.eposta,
                    "telefon": ogrenci.telefon},
        "donem": {"id": basvuru.donem_id, "yil": basvuru.donem.yil, "staj_turu": basvuru.donem.staj_turu.value},
        "ek3": gizli_ek3(bi.ek3_olustur(durum)),
        "form_bilgileri": okunur_bilgiler(basvuru.form),
        "gecmis": _gecmis(db, basvuru),
        "talepler": [talepler.gorunum(db, t, komisyona=True) for t in basvuru.talepler],
        "talebe_karar_verebilir": komisyon and talepler.bekleyen(basvuru) is not None,
        "staj_sonu": staj_sonu.komisyona(db, basvuru, kisisel.gorebilir(kullanici)),
        "denetim_raporu": denetim_raporu.basvuru_raporu(db, basvuru),
        "belge_acabilir": komisyon,
        "inceleyen": _inceleyen(basvuru),
        "incelemeye_alabilir": komisyon and basvuru.durum == BasvuruDurumu.komisyonda.value,
        "karar_verebilir": komisyon and basvuru.durum == BasvuruDurumu.incelemede.value,
        # Düzeltme isterken seçilebilecek kısımlar; öğrencideki istek de değiştirilebilir
        "duzeltme_degistirilebilir": komisyon and basvuru.durum == BasvuruDurumu.duzeltme_istendi.value,
        "kisimlar": [{"kisim": k, "ad": bi.KISIMLAR[k]} for k in bi.basvurunun_kisimlari(basvuru)],
        "donem_acilabilir": komisyon and bi.donem_acilabilir_mi(db, basvuru),
    }
    return veri if kisisel.gorebilir(kullanici) else kisisel.inceleme_gizle(veri)


@router.get("/basvurular/{basvuru_id}/gizli-bilgiler")
def gizli_bilgiler(basvuru_id: int, kullanici: Kullanici = Depends(KOMISYON_YETKISI),
                   db: Session = Depends(db_oturumu)) -> dict:
    """TC kimlik no ve IBAN'ın tamamı. Kimin, ne zaman baktığı işlem kaydına yazılır."""
    basvuru = _hoca_basvurusu(db, basvuru_id)
    degerler = tam_degerler(db, basvuru)
    bi.islem_yaz(db, "gizli_bilgi_acildi", kullanici_id=kullanici.id, basvuru_id=basvuru.id)
    db.commit()
    return degerler


@router.get("/denetim-raporu.xlsx")
def denetim_raporu_indir(donem_id: int | None = None, _: Kullanici = Depends(KOMISYON_YETKISI),
                         db: Session = Depends(db_oturumu)) -> Response:
    """Dönemdeki bütün başvurular için hocanın EK-1 maddelerine göre kararlar ve gerekçeler."""
    donem = db.get(Donem, donem_id) if donem_id is not None else \
        db.scalars(select(Donem).order_by(Donem.yil.desc(), Donem.staj_turu)).first()
    if donem is None:
        raise HTTPException(404, "Dönem bulunamadı.")
    icerik = denetim_raporu.donem_excel(db, donem)
    ad = f"denetim_raporu_{donem.yil}_{donem.staj_turu.value}.xlsx"
    return Response(icerik, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{ad}"'})


@router.post("/basvurular/{basvuru_id}/incelemeye-al")
def incelemeye_al(basvuru_id: int, arka: BackgroundTasks, kullanici: Kullanici = Depends(KOMISYON_YETKISI),
                  db: Session = Depends(db_oturumu)) -> dict:
    """Başvuruyu öğrenciye kilitler. Kim, ne zaman bastı kaydedilir; öğrenciye bildirim gider."""
    basvuru = _hoca_basvurusu(db, basvuru_id, kilitle=True)
    try:
        bi.incelemeye_al(db, basvuru, kullanici)
    except bi.IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    arka.add_task(bildirimler.epostalari_gonder)
    return basvuru_incele(basvuru_id, kullanici, db)


class KararIstegi(BaseModel):
    karar: str
    # Düzeltmede zorunlu: öğrencinin değiştirebileceği kısımlar (basvuru_islemleri.KISIMLAR)
    kisimlar: list[str] = Field(default_factory=list, max_length=10)
    gerekce: str | None = Field(default=None, max_length=2000)


@router.post("/basvurular/{basvuru_id}/karar")
def karar_ver(basvuru_id: int, istek: KararIstegi, arka: BackgroundTasks,
              kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    """Onayla, düzeltme iste ya da reddet. Yalnızca incelemeye alınmış başvuruya karar verilir.
    Düzeltme, ret ve geç başvurunun onayı için gerekçe zorunludur."""
    if istek.karar not in (*KARARLAR, "duzeltme"):
        raise HTTPException(422, "Karar onayla, duzeltme ya da reddet olmalı.")
    basvuru = _hoca_basvurusu(db, basvuru_id, kilitle=True)
    istek_degisir = istek.karar == "duzeltme" and basvuru.durum == BasvuruDurumu.duzeltme_istendi.value
    if basvuru.durum != BasvuruDurumu.incelemede.value and not istek_degisir:
        raise HTTPException(409, f"Bu başvuru şu an \"{bi.DURUM_METINLERI[basvuru.durum]}\" durumunda; "
                                 "yalnızca incelemeye alınmış başvuruya karar verilir.")
    gerekce = (istek.gerekce or "").strip()
    if istek.karar != "onayla" and not gerekce:
        raise HTTPException(422, "Düzeltme isterken ve reddederken gerekçe yazmalısın; öğrenci bunu görecek.")
    if istek.karar == "duzeltme":
        try:
            bi.duzeltme_iste(db, basvuru, kullanici, istek.kisimlar, gerekce)
        except bi.IsKuraliHatasi as e:
            db.rollback()
            raise HTTPException(e.durum_kodu, str(e))
        db.commit()
        arka.add_task(bildirimler.epostalari_gonder)
        return basvuru_incele(basvuru_id, kullanici, db)
    yeni, metin = KARARLAR[istek.karar]
    if istek.karar == "onayla" and bi.basvuru_sure_uyarisi(db, basvuru) and not bi.sure_esnetildi_mi(db, basvuru):
        if not gerekce:
            raise HTTPException(422, "Bu başvuru geç yapılmış. Onaylamak için süreyi neden esnettiğini yaz; "
                                     "öğrenci bunu görmez.")
        bi.komisyon_izni_ver(db, basvuru, kullanici, "sure_esnetme", gerekce)
        gerekce = ""            # gerekçe esnetme kaydındadır
    bi.durum_degistir(db, basvuru, yeni, kullanici.id, gerekce or metin)
    bildirimler.ekle(db, basvuru, yeni)
    db.commit()
    arka.add_task(bildirimler.epostalari_gonder)
    return basvuru_incele(basvuru_id, kullanici, db)


class DonemAcIstegi(BaseModel):
    gerekce: str = Field(max_length=1000)


@router.post("/basvurular/{basvuru_id}/donem-ac")
def donem_ac(basvuru_id: int, istek: DonemAcIstegi, kullanici: Kullanici = Depends(KOMISYON_YETKISI),
             db: Session = Depends(db_oturumu)) -> dict:
    """Dönem kapandıktan sonra yalnızca bu öğrencinin başvurusunu açar."""
    basvuru = _hoca_basvurusu(db, basvuru_id, kilitle=True)
    if not bi.donem_acilabilir_mi(db, basvuru):
        raise HTTPException(409, "Bu başvuru için dönemi açmaya gerek yok ya da başvuru buna uygun değil.")
    gerekce = istek.gerekce.strip()
    if not gerekce:
        raise HTTPException(422, "Dönemi neden açtığını yaz; öğrenci bunu görmez.")
    bi.komisyon_izni_ver(db, basvuru, kullanici, "gec_basvuru", gerekce)
    bi.yeniden_kontrol(db, basvuru, kullanici.id, "Komisyon bu başvuru için dönemi açtı.")
    db.commit()
    return basvuru_incele(basvuru_id, kullanici, db)

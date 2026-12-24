"""Veritabanındaki takvimi tarih hesabının kullandığı Takvim nesnesine çevirir; bir yılın tatillerini hazırlar."""

from datetime import date, timedelta

from sqlalchemy import extract, select
from sqlalchemy.orm import Session

from app import ayarlar
from app.modeller import AkademikTakvim, Tatil, TatilTuru
from app.tarih import Takvim

# Her yıl aynı güne gelen tatiller: (ay, gün, ad)
SABIT_TATILLER = [
    (1, 1, "Yılbaşı"),
    (4, 23, "Ulusal Egemenlik ve Çocuk Bayramı"),
    (5, 1, "Emek ve Dayanışma Günü"),
    (5, 19, "Gençlik ve Spor Bayramı"),
    (7, 15, "Demokrasi ve Milli Birlik Günü"),
    (8, 30, "Zafer Bayramı"),
    (10, 29, "Cumhuriyet Bayramı"),
]
SABIT_YARIM_GUN = (10, 28, "Cumhuriyet Bayramı arifesi")
RAMAZAN_GUN, KURBAN_GUN = 3, 4


def takvimi_yukle(db: Session, donem_id: int) -> Takvim:
    """Tatiller bütün dönemlerde ortaktır; yarım günlerin sayılıp sayılmayacağı dönemin ayarıdır."""
    tatiller = db.scalars(select(Tatil)).all()
    return Takvim(
        tam_tatiller=frozenset(t.tarih for t in tatiller if t.tur == TatilTuru.tam),
        yarim_gunler=frozenset(t.tarih for t in tatiller if t.tur == TatilTuru.yarim),
        # Yıl panelden bütün tatilleriyle birlikte eklenir; tek tek gün eklemek yılı açmaz.
        girilen_yillar=frozenset(t.tarih.year for t in tatiller),
        yarim_gun_sayilir=ayarlar.acik_mi(db, donem_id, "yarim_gun_sayilir"),
        adlar={t.tarih: t.ad for t in tatiller},
    )


def yilin_tatilleri(db: Session, yil: int) -> list[Tatil]:
    return list(db.scalars(select(Tatil).where(extract("year", Tatil.tarih) == yil).order_by(Tatil.tarih)))


def yil_tatillerini_hazirla(yil: int, ramazan: date, kurban: date) -> list[tuple[date, TatilTuru, str]]:
    """Yılın bütün tatilleri: her yıl aynı kalanlar ve verilen ilk günlerden iki dinî bayram ile arifeleri.

    Aynı güne iki tatil gelirse adları birleşir; tam gün tatil yarım günden önce gelir.
    """
    tam: dict[date, str] = {date(yil, a, g): ad for a, g, ad in SABIT_TATILLER}
    yarim: dict[date, str] = {date(yil, *SABIT_YARIM_GUN[:2]): SABIT_YARIM_GUN[2]}
    for ilk, sure, ad in ((ramazan, RAMAZAN_GUN, "Ramazan Bayramı"), (kurban, KURBAN_GUN, "Kurban Bayramı")):
        for i in range(sure):
            gun = ilk + timedelta(days=i)
            tam[gun] = f"{ad}, {tam[gun]}" if gun in tam else ad
        yarim[ilk - timedelta(days=1)] = f"{ad} arifesi"
    gunler = [(g, TatilTuru.tam, ad) for g, ad in tam.items()]
    gunler += [(g, TatilTuru.yarim, ad) for g, ad in yarim.items() if g not in tam]
    return sorted(g for g in gunler if g[0].year == yil)


def bahar_butunlemesi_son_gun(db: Session, akademik_yil: str) -> date | None:
    olay = db.scalar(
        select(AkademikTakvim).where(
            AkademikTakvim.akademik_yil == akademik_yil,
            AkademikTakvim.olay == "bahar_butunlemesi",
        )
    )
    return olay.bitis if olay else None

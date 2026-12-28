// Girişsiz açılan ana sayfa: başvuru dönemi, duyurular ve öteki genel sayfalar.
import { Sahne } from "../sahne";
import { bosFormAdresi, HOCA_ROLLERI, type Kullanici, type Portal as PortalVerisi } from "../api";
import { gunAyHafta, tamTarih } from "../bicim";
import { usePortal } from "../kancalar";
import { Kutu } from "../ortak";
import { ADRESLER, Bag } from "../yonlendirme";

const SAYFALAR = [
  { ad: "Staj rehberi", ac: "Hazırlıktan teslime 17 adım", adres: ADRESLER.rehber },
  { ad: "Belgeler", ac: "Boş formlar, el kitabı ve yönerge", adres: ADRESLER.formlar },
  { ad: "Bize ulaşın", ac: "Staj komisyonunun iletişim bilgileri", adres: ADRESLER.bizeUlasin },
];

// Ana sayfada sürümü gösterilen kabul formları
const KABUL_FORMLARI = [
  { tur: "EK-1", ad: "EK-1", ac: "Yaz stajı" },
  { tur: "EK-1A", ad: "EK-1A", ac: "Dönem içi staj" },
] as const;

function GuncelFormlar({ surumler }: { surumler: NonNullable<PortalVerisi["kurallar"]>["form_surumleri"] }) {
  return (
    <section className="kart" aria-labelledby="guncel-formlar-baslik">
      <h2 id="guncel-formlar-baslik">Geçerli form sürümleri</h2>
      <ul className="bag-listesi">
        {KABUL_FORMLARI.map((f) => {
          const s = surumler[f.tur];
          return (
            <li key={f.tur} className="surum-satiri">
              <span>
                <b>{f.ad}</b> <small className="soluk">{f.ac}</small>
                {s && (
                  <small className="surum">
                    {s.dokuman_no} · Rev. {s.revizyon_no}{s.revizyon_tarihi && ` · ${tamTarih(s.revizyon_tarihi)}`}
                  </small>
                )}
              </span>
              <a className="baglanti" href={bosFormAdresi(f.tur)} download aria-label={`${f.ad} boş formunu indir`}>İndir</a>
            </li>
          );
        })}
      </ul>
      <p className="ipucu">
        Sistemin hazırladığı dolu form her zaman bu sürümdür. Başka yerden bulduğun eski sürümle gelen form kabul edilmez.
      </p>
      <Bag href={ADRESLER.formlar}>Bütün belgeler</Bag>
    </section>
  );
}

function Dugmeler({ kullanici, bekleniyor }: { kullanici: Kullanici | null; bekleniyor?: boolean }) {
  if (kullanici) {
    const hoca = HOCA_ROLLERI.includes(kullanici.rol);
    return (
      <Bag className="dugme buyuk" href={hoca ? ADRESLER.hocaBasvurular : ADRESLER.anaSayfa}>
        {hoca ? "Başvurulara git" : "Başvuruma git"}
      </Bag>
    );
  }
  return (
    // Oturum bilgisi gelene kadar yerini tutar ama görünmez; giriş yapmış kişiye bir an "Üye ol" gösterilmez.
    <div className="dugmeler" style={bekleniyor ? { visibility: "hidden" } : undefined} aria-hidden={bekleniyor || undefined}>
      <Bag className="dugme buyuk" href={ADRESLER.uyeOl}>Üye ol</Bag>
      <Bag className="ikincil buyuk" href={ADRESLER.giris}>Giriş yap</Bag>
    </div>
  );
}

function yazDonemi(yaz: PortalVerisi["yaz"]): { deger: string; alt: string } {
  if (!yaz?.acilis || !yaz.kapanis) return { deger: "Tarih bekleniyor", alt: "Açılınca burada yazacak" };
  const aralik = `${tamTarih(yaz.acilis)} - ${tamTarih(yaz.kapanis)}`;
  if (yaz.acilacak) return { deger: "Henüz açılmadı", alt: aralik };
  if (!yaz.acik) return { deger: "Kapandı", alt: aralik };
  const deger = yaz.kalan_gun === null ? "Açık" : yaz.kalan_gun === 0 ? "Bugün son gün" : `${yaz.kalan_gun} gün kaldı`;
  return { deger, alt: `Son gün ${gunAyHafta(yaz.kapanis)}` };
}

function OzetKarti({ etiket, deger, alt }: { etiket: string; deger: string; alt: string }) {
  return (
    <div className="kart ozet-kart">
      <span className="etiket">{etiket}</span>
      <span className="deger">{deger}</span>
      <span className="alt">{alt}</span>
    </div>
  );
}

export function Portal({ kullanici, bekleniyor = false }: { kullanici: Kullanici | null; bekleniyor?: boolean }) {
  const { veri, hata } = usePortal();
  const k = veri?.kurallar;
  return (
    <>
      <div className="pano">
        <section className="kart siradaki">
          <span className="selam">Balıkesir Üniversitesi Bilgisayar Mühendisliği</span>
          <div className="siradaki-govde-sahne">
            <div className="siradaki-yazi">
              <h1>Staj başvurunu buradan yap</h1>
              <p>Bilgilerini yaz, dolu formu indirip imzalat ve yükle. Başvurunun hangi aşamada olduğunu buradan izle.</p>
              <Dugmeler kullanici={kullanici} bekleniyor={bekleniyor} />
            </div>
            <Sahne ad="canta" className="buyuk-sahne" />
          </div>
        </section>
        {veri && (
          <div className="ozet-kartlar">
            <OzetKarti etiket="Yaz stajı başvurusu" {...yazDonemi(veri.yaz)} />
            <OzetKarti etiket="Dönem içi staj başvurusu" deger="Yıl boyunca açık"
              alt={k ? `Staj başlamadan en az ${k.en_az_gun_once} gün önce` : "Staj başlamadan önce"} />
            {k && <OzetKarti etiket="Zorunlu staj" deger={`${k.staj_sayisi} staj`} alt={`Her biri ${k.is_gunu} iş günü`} />}
          </div>
        )}
      </div>
      {hata && <Kutu renk="hata" baslik="Duyurular ve tarihler yüklenemedi">{hata}</Kutu>}
      <div className="iki-sutun">
        {veri && (
          <div className="genis sutun">
          <section className="kart" aria-labelledby="duyuru-baslik">
            <h2 id="duyuru-baslik">Duyurular</h2>
            {veri.duyurular.length === 0 ? <p className="soluk">Şu an duyuru yok.</p> : (
              <ul className="bag-listesi">
                {veri.duyurular.map((d) => (
                  <li key={d.id} className="duyuru">
                    <h3>{d.baslik}</h3>
                    <time dateTime={d.zaman}>{tamTarih(d.zaman)}</time>
                    <p>{d.metin}</p>
                  </li>
                ))}
              </ul>
            )}
          </section>
          {k && <GuncelFormlar surumler={k.form_surumleri} />}
          </div>
        )}
        <div className="dar">
          <nav className="kart" aria-labelledby="sayfalar-baslik">
            <h2 id="sayfalar-baslik">Staj için gerekenler</h2>
            <ul className="bag-listesi">
              {SAYFALAR.map((s) => (
                <li key={s.adres}>
                  <Bag className="sayfa-bag" href={s.adres}><span><b>{s.ad}</b><small>{s.ac}</small></span></Bag>
                </li>
              ))}
            </ul>
          </nav>
        </div>
      </div>
    </>
  );
}

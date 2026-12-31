// Başvurunun 6. adımı, gözden geçir ve gönder: altta EK-3 onayı, kabul formundan ve EK-2'den doldurulan bilgiler. Sarı satırlar net okunamadı, öğrenci formdan bakıp yazar.
// Yanlış okunan satır yerinde düzeltilir (hocaya işaretli gider). Onay kutusu ve gönderme sunucuya sorulur.
import { useEffect, useId, useState, type FormEvent } from "react";
import { ApiHatasi, duzeltmeYap, ek3Getir, gizliBilgiler, gonder, onayVer, type Basvuru, type BasvuruFormu, type Ek3, type Ek3Hucresi } from "../api";
import { gunSaat, okunur, tamTarih } from "../bicim";
import { AdimBasi } from "../adimlar";
import { adimKilitli, basvuruAdimlari, OGRENCIDE, STAJ_ADI, STAJ_GUNLERI } from "../durum";
import { GizliDeger } from "../gizli";
import { useBasvuru } from "../kancalar";
import { ImzaKontrolu } from "./ImzaKontrolu";
import { Kutu, Rozet, SureUyarisi, Yukleniyor } from "../ortak";
import { ADRESLER, Bag, git } from "../yonlendirme";

// TC, e-posta, IBAN gibi değerler satır sonunda bölünmez.
const BOLUNMEZ = new Set(["tc_kimlik_no", "eposta", "iban", "vergi_no", "telefon", "yetkili_telefon", "ogrenci_no"]);

function deger(h: Ek3Hucresi, d: string | null): string {
  if (!d) return "";
  if (h.alan === "cumartesi") return okunur(h.alan, d) === "Evet" ? "Dahil" : okunur(h.alan, d) === "Hayır" ? "Dahil değil" : d;
  return okunur(h.alan, d);
}

function Satir({ hucre, basvuruId, koy, kilitli }: {
  hucre: Ek3Hucresi; basvuruId: number; koy: (b: Basvuru) => void; kilitli: boolean;
}) {
  const [acik, setAcik] = useState(false);
  const [yeni, setYeni] = useState("");
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);
  const girdi = useId();

  async function kaydet(d: string | null) {
    setHata("");
    setBekle(true);
    try {
      koy(await duzeltmeYap(basvuruId, hucre.belge, hucre.alan, d));
      setAcik(false);
      setYeni("");
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setBekle(false);
    }
  }
  const gonderForm = (e: FormEvent) => { e.preventDefault(); void kaydet(yeni.trim()); };

  const form = (
    <form className="satir-form" onSubmit={gonderForm}>
      <input
        id={girdi}
        type="text"
        aria-label={hucre.baslik}
        value={yeni}
        maxLength={300}
        onChange={(e) => setYeni(e.target.value)}
        required
        autoFocus={!hucre.sari}
      />
      <button type="submit" className="dugme kucuk" disabled={bekle}>Kaydet</button>
      {!hucre.sari && (
        <button type="button" className="ikincil kucuk" onClick={() => { setAcik(false); setHata(""); }}>Vazgeç</button>
      )}
    </form>
  );

  let icerik;
  if (!hucre.belge_hazir) {
    icerik = <span className="soluk">{hucre.belge} okununca dolar</span>;
  } else if (hucre.sari && !kilitli) {
    icerik = (
      <>
        <span className="sari-not">Bu alan net okunamadı, formuna bakıp yaz</span>
        {form}
      </>
    );
  } else if (acik) {
    icerik = form;
  } else {
    icerik = (
      <>
        {hucre.gizli && hucre.deger ? (
          <GizliDeger key={hucre.deger} alan={hucre.alan} etiket={hucre.baslik} gizli={hucre.deger} getir={() => gizliBilgiler(basvuruId)} />
        ) : (
          <span className={BOLUNMEZ.has(hucre.alan) ? "bolunmez" : undefined}>
            {deger(hucre, hucre.deger) || <span className="soluk">Boş</span>}
          </span>
        )}
        {hucre.duzeltildi && (
          <span className="duzeltildi-not">
            Okunan: {deger(hucre, hucre.okunan) || "boş"}. Düzelttin, hocana işaretli gider.
          </span>
        )}
      </>
    );
  }

  const islem = !hucre.belge_hazir || kilitli || hucre.sari || acik ? null : hucre.duzeltildi ? (
    <button type="button" className="baglanti" disabled={bekle} onClick={() => kaydet(null)}
      aria-label={`${hucre.baslik} düzeltmesini geri al`}>
      Geri al
    </button>
  ) : (
    <button type="button" className="ikincil kucuk" onClick={() => { setYeni(hucre.gizli ? "" : hucre.deger ?? ""); setAcik(true); }}
      aria-label={`${hucre.baslik} bilgisini düzelt`}>
      Düzelt
    </button>
  );

  return (
    <tr className={hucre.sari && !kilitli ? "sari" : undefined}>
      <th scope="row">{hucre.baslik}</th>
      <td className="deger">
        {icerik}
        {hata && <span className="hata-yazi" role="alert">{hata}</span>}
      </td>
      <td className="islem">{islem}</td>
    </tr>
  );
}

function Tablo({ baslik, hucreler, ...kalan }: { baslik: string; hucreler: Ek3Hucresi[]; basvuruId: number; koy: (b: Basvuru) => void; kilitli: boolean }) {
  const id = useId();
  return (
    <section className="kart tablo" aria-labelledby={id}>
      <h2 id={id}>{baslik}</h2>
      <table className="ek3">
        <tbody>
          {hucreler.map((h) => <Satir key={h.sutun} hucre={h} {...kalan} />)}
        </tbody>
      </table>
    </section>
  );
}

/** Yazılanların kısa özeti; her satırdan o adıma dönülür. */
function Ozet({ form, basvuru }: { form: BasvuruFormu | null; basvuru: Basvuru }) {
  const b = form?.bilgiler ?? {};
  const metin = (...parcalar: unknown[]) => parcalar.filter((p) => typeof p === "string" && p).join(", ");
  const gunler = basvuru.isaretli_gunler?.map((g) => STAJ_GUNLERI[g]).join(", ");
  const satirlar: Record<string, string> = {
    [ADRESLER.bilgiler]: metin(b.telefon, `${basvuru.kacinci_staj}. staj`),
    [ADRESLER.isyeri]: metin(b.isyeri_adi, b.sorumlu_muhendis_ad && `sorumlu mühendis ${b.sorumlu_muhendis_ad}`,
      b.ucret_alacak ? (basvuru.ek2_gerekli ? "ücretli, EK-2 var" : "ücretli") : "ücretsiz"),
    [ADRESLER.yetkili]: metin(b.yetkili_ad, b.yetkili_unvan),
    [ADRESLER.gunler]: metin(STAJ_ADI[basvuru.staj_turu], `${tamTarih(basvuru.baslangic)} – ${tamTarih(basvuru.bitis)}`,
      gunler ?? (basvuru.cumartesi ? "cumartesi dahil" : "")),
    [ADRESLER.okulBelgeleri]: metin(...basvuru.okul_belgeleri.map((x) => x.ad)),
    [ADRESLER.belgeler]: metin(basvuru.kabul_formu, basvuru.ek2_gerekli && "EK-2"),
  };
  return (
    <section className="kart" aria-labelledby="ozet-adimlar">
      <h2 id="ozet-adimlar">Başvurunun özeti</h2>
      <ul className="adimlar">
        {basvuruAdimlari(form, basvuru).slice(0, -1).map((a) => (
          <li key={a.adres}>
            <div>
              <div className="ad">{a.ad}</div>
              <div className="ac">{satirlar[a.adres] || "Henüz yazılmadı"}</div>
            </div>
            <Rozet renk={a.renk}>{a.rozet}</Rozet>
            {!adimKilitli(basvuru, a.adres) && <Bag href={a.adres} aria-label={`${a.ad}: aç ve değiştir`}>Değiştir</Bag>}
          </li>
        ))}
      </ul>
    </section>
  );
}

export function Ek3Onayi() {
  const veri = useBasvuru();
  const { form, basvuru, yukleniyor, hata, koy } = veri;
  const [ek3, setEk3] = useState<Ek3 | null>(null);
  const [ek3Hatasi, setEk3Hatasi] = useState("");
  const [islemHatasi, setIslemHatasi] = useState("");
  const [engeller, setEngeller] = useState<string[]>([]);
  const [bekle, setBekle] = useState(false);

  // Başvuru her değiştiğinde (düzeltme, onay) EK-3 yeniden alınır.
  useEffect(() => {
    if (!basvuru) return;
    let iptal = false;
    ek3Getir(basvuru.id)
      .then((e) => { if (!iptal) { setEk3(e); setEk3Hatasi(""); } })
      .catch((e: Error) => !iptal && setEk3Hatasi(e.message));
    return () => { iptal = true; };
  }, [basvuru]);

  if (yukleniyor) return <Yukleniyor />;
  if (hata) return <Kutu renk="hata" baslik="Başvurun yüklenemedi">{hata}</Kutu>;
  if (!basvuru) {
    return (
      <>
        <AdimBasi veri={veri} baslik="Gözden geçir ve gönder" kilitYazisi="bilgileri" />
        <Kutu renk="bilgi" baslik="Buraya gelmek için erken" sag={<Bag className="dugme" href={ADRESLER.form}>Kaldığın adıma git</Bag>}>
          <p>Önce staj tarihlerini kaydedip imzalı formunu yüklemelisin.</p>
        </Kutu>
      </>
    );
  }

  const kilitli = !OGRENCIDE.has(basvuru.durum);
  const satirKilitli = adimKilitli(basvuru, ADRESLER.belgeler);       // satırlar imzalı formdan okunur
  const b = basvuru;

  async function onayla(isaretli: boolean) {
    if (!isaretli || b.onay) return;
    setIslemHatasi("");
    setBekle(true);
    try {
      koy(await onayVer(b.id));
    } catch (e) {
      setIslemHatasi((e as Error).message);
    } finally {
      setBekle(false);
    }
  }

  async function gonderTikla() {
    setIslemHatasi("");
    setEngeller([]);
    setBekle(true);
    try {
      koy(await gonder(b.id));
      git(ADRESLER.sonuc);
    } catch (e) {
      setIslemHatasi((e as Error).message);
      const liste = e instanceof ApiHatasi && Array.isArray(e.ayrinti.engeller) ? (e.ayrinti.engeller as string[]) : [];
      setEngeller(liste);
    } finally {
      setBekle(false);
    }
  }

  // Onay kutusu dışındaki engeller (onay kutusunun kendi engeli kutunun yanında anlaşılıyor)
  const digerEngeller = b.engeller.filter((x) => !x.startsWith("EK-3'ü okuyup onay kutusunu"));
  const sariSayisi = ek3?.sari_alanlar.length ?? 0;
  // Hiçbir form okunmadan tablo gösterilmez; bütün satırları boş olurdu.
  const okundu = !!ek3 && [...ek3.ogrenci_bilgileri, ...ek3.isletme_bilgileri].some((h) => h.belge_hazir);
  const onaylanabilir = !kilitli && !!ek3?.tamam;

  return (
    <>
      <AdimBasi veri={veri} baslik="Gözden geçir ve gönder" kilitYazisi="bilgileri">
        Yazdıklarını ve imzalı formundan okunanları son kez kontrol et, onayla, gönder.
      </AdimBasi>
      {(form || !kilitli) && <Ozet form={form} basvuru={b} />}
      <div className="sayfa-basi">
        <h2>EK-3 bilgileri</h2>
        <p>
          SGK girişin bu bilgilerle yapılacak; imzalı formundan okuyup doldurduk. Sarı satırları net okuyamadık, formuna
          bakıp sen yaz. Yanlış okunan varsa düzelt, hocan iki halini de görür. Formun kendisi yanlışsa yenisini yükle.
        </p>
      </div>
      {ek3Hatasi && <Kutu renk="hata" baslik="EK-3 yüklenemedi">{ek3Hatasi}</Kutu>}
      {ek3 && !ek3.tamam && sariSayisi === 0 && !kilitli && (
        <Kutu renk="bilgi" baslik="EK-3 henüz hazır değil" sag={<Bag className="ikincil" href={ADRESLER.belgeler}>Belgelere git</Bag>}>
          <p>{b.kabul_formu}{b.ek2_gerekli ? " ve EK-2" : ""} okunup tamamlanınca bu bilgiler dolar ve onaylayabilirsin.</p>
        </Kutu>
      )}

      {!ek3 && !ek3Hatasi ? <Yukleniyor /> : ek3 && (
        <div className="iki-sutun">
          {okundu && <div className="esit">
            <Tablo baslik="EK-3 öğrenci bilgileri" hucreler={ek3.ogrenci_bilgileri} basvuruId={b.id} koy={koy} kilitli={satirKilitli} />
          </div>}
          <div className="esit">
            {okundu && ek3.isletme_bilgileri.length > 0 && (
              <Tablo baslik="EK-3 işletme bilgileri" hucreler={ek3.isletme_bilgileri} basvuruId={b.id} koy={koy} kilitli={satirKilitli} />
            )}
            {!kilitli && (
              <section className="kart" aria-labelledby="onay-baslik">
                <h2 id="onay-baslik">Onay ve gönderme</h2>
                {sariSayisi > 0 && (
                  <Kutu renk="uyari" baslik={`${sariSayisi} sarı alan doldurulmadı`}>
                    <p>Sarı satırları formuna bakıp doldurmadan onaylayamazsın.</p>
                  </Kutu>
                )}
                {b.onay_gerekli && (
                  <label className="onay-kutusu">
                    <input
                      type="checkbox"
                      checked={!!b.onay || bekle}
                      disabled={!onaylanabilir || !!b.onay || bekle}
                      onChange={(e) => onayla(e.target.checked)}
                    />
                    <span>
                      EK-3'ü okudum, onayladım
                      <small>
                        {b.onay
                          ? `${gunSaat(b.onay.zaman)} tarihinde onayladın. Sonradan bir bilgiyi ya da formu değiştirirsen yeniden onaylaman gerekir.`
                          : "Sonradan bir bilgiyi ya da formu değiştirirsen yeniden onaylaman gerekir."}
                      </small>
                    </span>
                  </label>
                )}
                {Object.values(b.belgeler).filter((x) => x?.imza_kontrolu?.uyari).map((x) => (
                  <ImzaKontrolu key={x!.id} sonuc={x!.imza_kontrolu} ogrenci />
                ))}
                <SureUyarisi metin={b.sure_uyarisi} />
                {b.hocaya_isaretli && !b.sure_uyarisi && (
                  <Kutu renk="bilgi" baslik="Başvurun hocana işaretli gidecek">
                    <p>Düzelttiğin bilgiler ya da hocanın bakması gereken maddeler var; hocan bunları ayrıca görür.</p>
                  </Kutu>
                )}
                {(engeller.length > 0 || digerEngeller.length > 0) && (
                  <Kutu renk="hata" baslik="Gönderebilmek için">
                    <ul>{(engeller.length ? engeller : digerEngeller).map((x) => <li key={x}>{x}</li>)}</ul>
                  </Kutu>
                )}
                {islemHatasi && engeller.length === 0 && <Kutu renk="hata">{islemHatasi}</Kutu>}
                <button type="button" className="dugme" disabled={!b.gonderilebilir || bekle} onClick={gonderTikla}>
                  {bekle ? "Gönderiliyor…" : b.sure_uyarisi ? "Geç teslim et" : "Başvuruyu gönder"}
                </button>
              </section>
            )}
          </div>
        </div>
      )}
      <div className="alt-cubuk">
        <Bag className="ikincil" href={ADRESLER.belgeler}>Geri</Bag>
      </div>
    </>
  );
}

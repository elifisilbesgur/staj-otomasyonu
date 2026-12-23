// Başvurunun 5. adımı, imzalı form: dolu form indirilir, imzalatılır, hepsi tek PDF olarak yüklenir.
// Belge yüklenince sunucu okur; ekran okuma bitene kadar kendini yeniler.
// Her alan hatasında iki yol vardır: yeni belge yüklemek ya da "yanlış okunmuş" deyip doğrusunu yazmak.
import { useId, useState, type ChangeEvent, type DragEvent, type FormEvent, type ReactNode } from "react";
import {
  belgeAdresi, belgeYukle, bosFormAdresi, dosyaIndir, doluFormAdresi, duzeltmeYap, imzaliFormYukle,
  type Basvuru, type BasvuruFormu, type BelgeBilgisi, type Kontrol,
} from "../api";
import { AdimBasi } from "../adimlar";
import { gunSaat, okunur } from "../bicim";
import { adimKilitli, basvuruAdimlari, BELGE_ADI, belgeHali, belgeSorunlari, genelSorunlar, gerekliBelgeler, type BelgeTuru } from "../durum";
import { useBasvuru } from "../kancalar";
import { ImzaKontrolu } from "./ImzaKontrolu";
import { Kutu, Rozet, Yukleniyor } from "../ortak";
import { ADRESLER, Bag } from "../yonlendirme";

const KABUL = ".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png";
export const UYGUN = /\.(pdf|jpe?g|png)$/i;

// Okunduktan sonra özet olarak gösterilen alanlar (varsa)
const KABUL_ALANLARI = ["ad_soyad", "tc_kimlik_no", "isyeri_adi", "staj_baslama", "staj_bitis", "cumartesi", "ucret_aliyor_mu"];
const OZET_ALANLAR: Record<BelgeTuru, string[]> = {
  "EK-1": KABUL_ALANLARI,
  "EK-1A": [...KABUL_ALANLARI, "isaretli_gunler"],
  "EK-2": ["firma_adi", "vergi_no", "ucret", "iban"],
};
const BOLUNMEZ = new Set(["tc_kimlik_no", "eposta", "isyeri_eposta", "yetkili_eposta", "iban", "vergi_no"]);
// Komisyonun dolduracağı yer öğrenciye gösterilmez.
const GIZLI = new Set(["komisyon_onayi"]);

export type Yukleyici = (dosya: File) => Promise<void>;

/** Dosya seçme düğmesi. Görünen düğme bir label; içindeki gizli girdi klavyeyle de seçilir. */
export function DosyaSec({ yazi, yukle, ana = false, devre = false, kabul = KABUL }: {
  yazi: string; yukle: Yukleyici; ana?: boolean; devre?: boolean; kabul?: string;
}) {
  function sec(e: ChangeEvent<HTMLInputElement>) {
    const dosya = e.target.files?.[0];
    e.target.value = "";
    if (dosya) void yukle(dosya);
  }
  return (
    <label className={`${ana ? "dugme" : "ikincil"} dosya-sec`} aria-disabled={devre || undefined}>
      {yazi}
      <input type="file" accept={kabul} onChange={sec} disabled={devre} />
    </label>
  );
}

export function Birakma({ yazi, yukle, devre, kabul, children }: {
  yazi: string; yukle: Yukleyici; devre: boolean; kabul?: string; children?: ReactNode;
}) {
  const [uzerinde, setUzerinde] = useState(false);
  function birak(e: DragEvent) {
    e.preventDefault();
    setUzerinde(false);
    const dosya = e.dataTransfer.files?.[0];
    if (dosya && !devre) void yukle(dosya);
  }
  return (
    <div
      className={`birakma${uzerinde ? " uzerinde" : ""}`}
      onDragOver={(e) => { e.preventDefault(); setUzerinde(true); }}
      onDragLeave={() => setUzerinde(false)}
      onDrop={birak}
    >
      <span className="soluk">Dosyayı buraya sürükle ya da</span>
      <DosyaSec yazi={yazi} yukle={yukle} ana devre={devre} kabul={kabul} />
      {children}
    </div>
  );
}

/** "Yanlış okunmuş": öğrenci formundaki doğru değeri yazar; imza ve kaşe için "formumda var" der. */
function YanlisOkunmus({ basvuru, tur, kontrol, koy, kapat }: {
  basvuru: Basvuru; tur: BelgeTuru; kontrol: Kontrol; koy: (b: Basvuru) => void; kapat: () => void;
}) {
  const belge = basvuru.belgeler[tur]!;
  const alanlar = kontrol.alanlar.filter((a) => a.belge === tur);
  const [degerler, setDegerler] = useState<Record<string, string>>({});
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);
  const kimlik = useId();

  async function kaydet(alan: string, deger: string) {
    setHata("");
    setBekle(true);
    try {
      koy(await duzeltmeYap(basvuru.id, tur, alan, deger));
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setBekle(false);
    }
  }

  return (
    <div className="duzeltme">
      <p>
        Formunda doğru yazıyorsa okuma hatalıdır. Doğrusunu yaz; bu bilgi <b>hocana işaretli gider</b> ve
        hocan yüklediğin belgeye bakarak kontrol eder.
      </p>
      {alanlar.map((a) => {
        const isaret = belge.isaretler?.[a.alan];
        const okunan = isaret?.okunan ?? belge.alanlar?.[a.alan]?.okunan ?? null;
        if (isaret) {
          return (
            <div key={a.alan} className="dikey">
              <div><b>{a.etiket}</b> <span className="okunan">· okunan: {okunan ? okunur(a.alan, okunan) : "yok"}</span></div>
              <div className="dugmeler">
                <button type="button" className="dugme kucuk" disabled={bekle} onClick={() => kaydet(a.alan, "var")}>
                  Formumda var
                </button>
              </div>
            </div>
          );
        }
        const girdi = `${kimlik}-${a.alan}`;
        const gonder = (e: FormEvent) => { e.preventDefault(); void kaydet(a.alan, degerler[a.alan] ?? ""); };
        return (
          <form key={a.alan} onSubmit={gonder} className="dikey">
            <label htmlFor={girdi}>
              {a.etiket}: formunda yazan
              <span className="okunan">Okunan: {okunan ? okunur(a.alan, okunan) : "boş"}</span>
            </label>
            <div className="dugmeler">
              <input
                id={girdi}
                type="text"
                className="genis-girdi"
                maxLength={300}
                autoFocus={a === alanlar[0]}
                value={degerler[a.alan] ?? ""}
                onChange={(e) => setDegerler({ ...degerler, [a.alan]: e.target.value })}
                required
              />
              <button type="submit" className="dugme kucuk" disabled={bekle}>Kaydet</button>
            </div>
          </form>
        );
      })}
      {hata && <Kutu renk="hata">{hata}</Kutu>}
      <button type="button" className="baglanti" onClick={kapat}>Vazgeç</button>
    </div>
  );
}

function Sorun({ basvuru, tur, kontrol, yukle, koy, devre }: {
  basvuru: Basvuru; tur: BelgeTuru; kontrol: Kontrol; yukle: Yukleyici; koy: (b: Basvuru) => void; devre: boolean;
}) {
  const [acik, setAcik] = useState(false);
  const alanlar = kontrol.alanlar.filter((a) => a.belge === tur);
  const baslik = alanlar.length ? alanlar.map((a) => a.etiket).join(", ") : kontrol.aciklama;
  const duzeltilebilir = kontrol.duzeltilebilir && alanlar.length > 0 && kontrol.sonuc === "ogrenci_duzeltmeli";
  return (
    <Kutu
      renk="hata"
      baslik={baslik}
      sag={!acik ? (
        <div className="dugmeler">
          <DosyaSec yazi="Yeni belge yükle" yukle={yukle} ana devre={devre} />
          {duzeltilebilir && (
            <button type="button" className="ikincil" onClick={() => setAcik(true)} disabled={devre}>
              Formumda doğru yazıyor, yanlış okunmuş
            </button>
          )}
        </div>
      ) : undefined}
    >
      <p>{kontrol.mesaj ?? kontrol.aciklama}</p>
      {alanlar.some((a) => a.alan === "staj_baslama" || a.alan === "staj_bitis") && !devre && (
        <Bag href={ADRESLER.gunler}>Staj günlerini değiştir</Bag>
      )}
      {acik && <YanlisOkunmus basvuru={basvuru} tur={tur} kontrol={kontrol} koy={koy} kapat={() => setAcik(false)} />}
    </Kutu>
  );
}

function OkunanBilgiler({ basvuru, tur, belge, koy, devre }: {
  basvuru: Basvuru; tur: BelgeTuru; belge: BelgeBilgisi; koy: (b: Basvuru) => void; devre: boolean;
}) {
  const [hata, setHata] = useState("");
  const alanlar = OZET_ALANLAR[tur].filter((k) => belge.alanlar?.[k]).map((k) => [k, belge.alanlar![k]] as const);
  const isaretler = Object.entries(belge.isaretler ?? {}).filter(([k]) => !GIZLI.has(k));
  const duzeltilen = [...Object.entries(belge.alanlar ?? {}), ...isaretler].filter(([, a]) => a.duzeltildi);
  const satir = ([k, a]: readonly [string, { etiket: string; deger: string | null; duzeltildi: boolean }]) => (
    <div key={k}>
      <dt>{a.etiket}</dt>
      <dd className={BOLUNMEZ.has(k) ? "bolunmez" : undefined}>
        {a.deger ? okunur(k, a.deger) : <span className="soluk">Boş</span>}
        {a.duzeltildi && <span className="rozet uyari kenar">Düzelttin</span>}
      </dd>
    </div>
  );
  async function geriAl(alan: string) {
    setHata("");
    try {
      koy(await duzeltmeYap(basvuru.id, tur, alan, null));
    } catch (e) {
      setHata((e as Error).message);
    }
  }
  const yarisi = Math.ceil((alanlar.length + isaretler.length) / 2);
  const hepsi = [...alanlar, ...isaretler];
  return (
    <>
      {duzeltilen.length > 0 && (
        <Kutu renk="uyari" baslik="Düzelttiğin bilgiler hocana işaretli gidecek">
          <ul>
            {duzeltilen.map(([k, a]) => (
              <li key={k}>
                {a.etiket}: okunan "{a.okunan || "boş"}", senin yazdığın "{a.deger === "var" ? "Formumda var" : a.deger}"{" "}
                {!devre && <button type="button" className="baglanti" onClick={() => geriAl(k)}>Düzeltmeyi geri al</button>}
              </li>
            ))}
          </ul>
          {hata && <p className="hata-yazi">{hata}</p>}
        </Kutu>
      )}
      {hepsi.length > 0 && (
        <div className="alanlar">
          <dl>{hepsi.slice(0, yarisi).map(satir)}</dl>
          <dl>{hepsi.slice(yarisi).map(satir)}</dl>
        </div>
      )}
    </>
  );
}

function BelgeKarti({ basvuru, tur, koy, yenile, kilitli }: {
  basvuru: Basvuru; tur: BelgeTuru; koy: (b: Basvuru) => void; yenile: () => Promise<void>; kilitli: boolean;
}) {
  const [yukleniyor, setYukleniyor] = useState(false);
  const [hata, setHata] = useState("");
  const hal = belgeHali(basvuru, tur);
  const belge = basvuru.belgeler[tur];
  const baslikId = useId();
  const devre = kilitli || yukleniyor;

  async function yukle(dosya: File) {
    setHata("");
    if (!UYGUN.test(dosya.name)) {
      setHata("Bu dosya türü yüklenemez. Yalnızca PDF, JPG ya da PNG yükleyebilirsin.");
      return;
    }
    setYukleniyor(true);
    try {
      await belgeYukle(basvuru.id, tur, dosya);
      await yenile();
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setYukleniyor(false);
    }
  }

  return (
    <section className="kart" aria-labelledby={baslikId}>
      <div className="kart-basi">
        <h2 id={baslikId}>{BELGE_ADI[tur]}</h2>
        <Rozet renk={hal.renk}>{yukleniyor ? "Yükleniyor" : hal.rozet}</Rozet>
      </div>

      {hata && <Kutu renk="hata" baslik="Dosya yüklenemedi">{hata}</Kutu>}
      {yukleniyor && <Kutu renk="bilgi">Dosyan gönderiliyor…</Kutu>}
      <ImzaKontrolu sonuc={belge?.imza_kontrolu} ogrenci />

      {hal.tur === "gerekmiyor" && <p className="soluk">{hal.aciklama}</p>}

      {hal.tur === "yok" && (
        <>
          <p className="soluk">
            {tur === "EK-2"
              ? "İşyeri ücretin bir kısmını devletten isteyeceği için bu form da gerekiyor."
              : "Formu işyerine imzalatıp yükle. PDF ya da net bir fotoğraf olabilir."}
          </p>
          {!kilitli && <Birakma yazi={`${tur} dosyası seç`} yukle={yukle} devre={devre} />}
        </>
      )}

      {hal.tur === "okunuyor" && (
        <Kutu renk="bilgi" baslik="Belgen okunuyor">
          <p>Birkaç saniye içinde sonuç burada görünecek; sayfayı yenilemene gerek yok.</p>
        </Kutu>
      )}

      {hal.tur === "bekliyor" && (
        <Kutu renk="bilgi" baslik="Okuma bekliyor">
          <p>{hal.aciklama}</p>
          {belge?.sonraki_deneme && <p className="ipucu">Sonraki deneme: {gunSaat(belge.sonraki_deneme)}</p>}
        </Kutu>
      )}

      {hal.tur === "okunamadi" && (
        <Kutu renk="hata" baslik="Belge okunamadı" sag={!kilitli ? <DosyaSec yazi="Yeni belge yükle" yukle={yukle} ana devre={devre} /> : undefined}>
          {belge?.okunamama_nedenleri?.length ? (
            <ul>{belge.okunamama_nedenleri.map((n) => <li key={n}>{n}</li>)}</ul>
          ) : (
            <p>Belge okunamadı.</p>
          )}
          <p>Formun tamamı görünecek şekilde, net ve düz bir tarama ya da fotoğraf yükle.</p>
        </Kutu>
      )}

      {hal.tur === "hatali" && belgeSorunlari(basvuru, tur).map((k) => (
        <Sorun key={k.no} basvuru={basvuru} tur={tur} kontrol={k} yukle={yukle} koy={koy} devre={devre} />
      ))}

      {belge && belge.okuma_durumu === "okundu" && belge.okunabildi && (
        <OkunanBilgiler basvuru={basvuru} tur={tur} belge={belge} koy={koy} devre={kilitli} />
      )}

      {belge && (
        <div className="belge-alti">
          <span>{belge.ad ?? tur}, {gunSaat(belge.yukleme)}</span>
          <a href={belgeAdresi(belge.id)} target="_blank" rel="noopener">Yüklediğin belgeyi aç</a>
        </div>
      )}

      {belge && hal.tur === "tamam" && !kilitli && (
        <div className="dugmeler">
          <DosyaSec yazi="Başka bir dosya yükle" yukle={yukle} devre={devre} />
        </div>
      )}
    </section>
  );
}

/** Dolu resmî formların indirilmesi. İlk dört adım tamamlanmadan form dolmaz. */
function DoluForm({ basvuru, form }: { basvuru: Basvuru; form: BasvuruFormu | null }) {
  const [hata, setHata] = useState("");
  const [iniyor, setIniyor] = useState(false);
  const turler: BelgeTuru[] = basvuru.ek2_gerekli ? [basvuru.kabul_formu, "EK-2"] : [basvuru.kabul_formu];
  const eksik = basvuruAdimlari(form, basvuru).slice(0, 3).filter((a) => a.hal !== "bitti");

  async function indir(tur: BelgeTuru) {
    if (!form) return;
    setHata("");
    setIniyor(true);
    try {
      await dosyaIndir(doluFormAdresi(form.id, tur), `${tur}.docx`);
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setIniyor(false);
    }
  }

  return (
    <section className="kart" aria-labelledby="dolu-form-baslik">
      <h2 id="dolu-form-baslik">1. Dolu formu indir ve imzalat</h2>
      {eksik.length > 0 ? (
        <Kutu renk="uyari" baslik="Form henüz indirilemez"
          sag={<Bag className="dugme" href={eksik[0].adres}>{eksik[0].ad} adımına git</Bag>}>
          <p>Resmî form yazdıklarınla dolar. Önce şu adımları tamamla: {eksik.map((a) => a.ad).join(", ")}.</p>
        </Kutu>
      ) : (
        <div className="dugmeler">
          {turler.map((tur) => (
            <button key={tur} type="button" className="dugme" disabled={iniyor} onClick={() => indir(tur)}>
              Dolu {tur} formunu indir
            </button>
          ))}
        </div>
      )}
      {hata && <Kutu renk="hata" baslik="Form indirilemedi">{hata}</Kutu>}
      <ol className="yapilacaklar">
        <li>Formu Word'de aç, bilgileri kontrol et ve 2 nüsha yazdır.</li>
        <li>Sen ıslak imzanı at ve tarihi yaz. İşyeri yetkilisi ıslak imza atıp kaşe bassın.</li>
        <li>
          {basvuru.ek2_gerekli
            ? `Hepsini tek PDF olarak tara: ilk sayfa ${basvuru.kabul_formu}, arkasından EK-2.`
            : "Formu PDF olarak tara."}
        </li>
      </ol>
      <p className="ipucu">Komisyon bölümünü boş bırak. Boş form: {turler.map((tur, i) => (
        <span key={tur}>{i > 0 && ", "}<a href={bosFormAdresi(tur)} download>{tur}</a></span>
      ))}</p>
    </section>
  );
}

function TekPdf({ basvuru, koy }: { basvuru: Basvuru; koy: (b: Basvuru) => void }) {
  const [hata, setHata] = useState("");
  const [yukleniyor, setYukleniyor] = useState(false);

  async function yukle(dosya: File) {
    setHata("");
    if (!/\.pdf$/i.test(dosya.name)) {
      setHata("İmzalı formu tek PDF dosyası olarak tarayıp yükle.");
      return;
    }
    setYukleniyor(true);
    try {
      koy(await imzaliFormYukle(basvuru.id, dosya));
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setYukleniyor(false);
    }
  }

  return (
    <section className="kart" aria-labelledby="tek-pdf-baslik">
      <h2 id="tek-pdf-baslik">2. İmzalı formu yükle</h2>
      <p className="soluk">
        {basvuru.ek2_gerekli
          ? `Tek PDF: ilk sayfa ${basvuru.kabul_formu}, sonraki sayfalar EK-2. Sistem sayfaları kendisi ayırır.`
          : `İmzalı ve kaşeli ${basvuru.kabul_formu}, tek PDF olarak.`}
      </p>
      {hata && <Kutu renk="hata" baslik="Dosya yüklenemedi">{hata}</Kutu>}
      {yukleniyor && <Kutu renk="bilgi">Dosyan gönderiliyor…</Kutu>}
      <Birakma yazi="İmzalı PDF'i seç" yukle={yukle} devre={yukleniyor} kabul=".pdf,application/pdf" />
    </section>
  );
}

export function Belgeler() {
  const veri = useBasvuru();
  const { form, basvuru, yukleniyor, hata, yenile, koy } = veri;
  if (yukleniyor) return <Yukleniyor />;
  if (hata) return <Kutu renk="hata" baslik="Başvurun yüklenemedi">{hata}</Kutu>;
  if (!basvuru) {
    return (
      <>
        <AdimBasi veri={veri} baslik="İmzalı form" kilitYazisi="belgeleri" />
        <Kutu renk="bilgi" baslik="Önce staj tarihlerini kaydet" sag={<Bag className="dugme" href={ADRESLER.gunler}>Staj tarihlerini seç</Bag>}>
          <p>Resmî formda staj günlerin de yazar. Tarihleri kaydedince form dolu olarak iner.</p>
        </Kutu>
      </>
    );
  }
  const kilitli = adimKilitli(basvuru, ADRESLER.belgeler);
  const genel = genelSorunlar(basvuru);
  const yuklendi = Object.values(basvuru.belgeler).some(Boolean);

  return (
    <>
      <AdimBasi veri={veri} baslik="İmzalı form" kilitYazisi="belgeleri">
        Resmî formu yazdıklarınla doldurduk. İndir, imzalat, tarayıp yükle; eksik varsa burada görürsün.
      </AdimBasi>
      {genel.map((k) => (
        <Kutu key={k.no} renk="uyari" baslik="Başvurun şu an gönderilemez">
          <p>{k.mesaj ?? k.aciklama}</p>
        </Kutu>
      ))}
      {!kilitli && <DoluForm basvuru={basvuru} form={form} />}
      {!kilitli && !yuklendi && <TekPdf basvuru={basvuru} koy={koy} />}
      {yuklendi && gerekliBelgeler(basvuru).map((tur) => (
        <BelgeKarti key={tur} basvuru={basvuru} tur={tur} koy={koy} yenile={yenile} kilitli={kilitli} />
      ))}
      <div className="alt-cubuk">
        <Bag className="ikincil" href={ADRESLER.gunler}>Geri</Bag>
        <Bag className={yuklendi ? "dugme" : "ikincil"} href={ADRESLER.ek3}>Gözden geçirmeye geç</Bag>
      </div>
    </>
  );
}

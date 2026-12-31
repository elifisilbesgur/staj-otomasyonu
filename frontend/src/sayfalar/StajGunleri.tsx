// Başvurunun 4. adımı, staj tarihleri. Başlangıcı ve gün sayısını öğrenci yazar; bitişi, takvimi ve sayılmayan
// günlerin nedenlerini sunucu hesaplar. Pazartesi önerilir, başka gün için aynı yerde gerekçe istenir.
import { useEffect, useState } from "react";
import { ApiHatasi, stajGunleri, tarihleriKaydet, type DersDurumu, type StajGunleri as Gunler, type StajTuru } from "../api";
import { AdimBasi, AdimSayfasi, type AdimVerisi } from "../adimlar";
import { gunAy, gunAyHafta, gunOku, KISA_GUNLER, kisaGunAy, tamTarih } from "../bicim";
import { STAJ_ADI, STAJ_GUNLERI } from "../durum";
import { Kutu, SureUyarisi } from "../ortak";
import { ADRESLER, Bag, git } from "../yonlendirme";
import { Sohbet } from "./Sohbet";

type Onizleme = { gunler: Gunler | null; hata: string; uygunIlkGun: string | null };

function Takvim({ gunler }: { gunler: Gunler }) {
  const haftalar: Gunler["gunler"][] = [];
  for (let i = 0; i < gunler.gunler.length; i += 7) haftalar.push(gunler.gunler.slice(i, i + 7));
  let oncekiAy = -1;
  return (
    <div className="takvim" role="table" aria-label="Staj takvimi">
      <div className="hafta" role="row">
        {KISA_GUNLER.map((g) => <span key={g} className="gun-adi" role="columnheader">{g}</span>)}
      </div>
      {haftalar.map((hafta) => (
        <div className="hafta" role="row" key={hafta[0].tarih}>
          {hafta.map((g) => {
            const { gun, ay } = kisaGunAy(g.tarih);
            const ayNo = gunOku(g.tarih).getMonth();
            const ilk = oncekiAy !== ayNo;
            oncekiAy = ayNo;
            const sinif = g.neden === "tatil" || g.neden === "yarim_gun" ? "tatil"
              : g.tarih === gunler.bitis ? "son" : g.sayilir ? "sayilir" : "";
            const etiket = `${gunAyHafta(g.tarih)}${g.sira ? `, ${g.sira}. iş günü` : g.tatil ? `, ${g.tatil}, sayılmaz` : ", sayılmaz"}`;
            return (
              <div key={g.tarih} className={`gun ${sinif}`} role="cell" aria-label={etiket}>
                <span className="tarih" aria-hidden="true">{gun} <span className={`ay${ilk ? " ilk" : ""}`}>{ay}</span></span>
                <span className="sira" aria-hidden="true">{g.sira ?? (g.neden === "tatil" ? "Tatil" : g.neden === "yarim_gun" ? "Yarım" : "")}</span>
              </div>
            );
          })}
        </div>
      ))}
    </div>
  );
}

/** Başlangıç ile bitiş arasında hangi günlerin neden sayılmadığı. */
function Sayilmayanlar({ gunler }: { gunler: Gunler }) {
  if (gunler.sayilmayanlar.length === 0) return <p className="ipucu">Bu aralıkta sayılmayan gün yok.</p>;
  const toplam = gunler.sayilmayanlar.reduce((t, s) => t + s.gunler.length, 0);
  return (
    <div className="sayilmayanlar">
      <h2>Sayılmayan {toplam} gün ve nedenleri</h2>
      <dl>
        {gunler.sayilmayanlar.map((s) => (
          <div key={s.neden}>
            <dt>{s.baslik}</dt>
            <dd>
              {s.neden === "tatil" || s.neden === "yarim_gun"
                ? s.gunler.map((g) => `${gunAyHafta(g.tarih)} (${g.ad})`).join(", ")
                : s.gunler.map((g) => gunAy(g.tarih)).join(", ")}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

const CUMARTESI = 5;
const HAFTA_ICI = [0, 1, 2, 3, 4];
const DERS_DURUMLARI: [DersDurumu, string][] = [
  ["devam", "Derslerim devam ediyor"], ["mezun", "Derslerimi bitirdim, mezun durumdayım"],
];

function GunSecenekleri({ secili, degis }: { secili: number[]; degis: (g: number[]) => void }) {
  return (
    <div className="gun-secenekleri gunler">
      {STAJ_GUNLERI.map((ad, i) => (
        <button key={ad} type="button" aria-pressed={secili.includes(i)}
          onClick={() => degis(secili.includes(i) ? secili.filter((x) => x !== i) : [...secili, i].sort((x, y) => x - y))}>{ad}</button>
      ))}
    </div>
  );
}

export function StajGunleri() {
  return <AdimSayfasi>{(veri) => <Tarihler veri={veri} />}</AdimSayfasi>;
}

function Tarihler({ veri }: { veri: AdimVerisi }) {
  const { form, basvuru, donem, donemHatasi, kilitli } = veri;
  const pazartesiler = donem?.baslangic_secenekleri ?? [];
  // Var olan başvurunun seçimleri gelir; yoksa ilk uygun pazartesi seçilidir.
  const [tur, setTur] = useState<StajTuru>(basvuru?.staj_turu ?? "yaz");
  const [baslangic, setBaslangic] = useState(basvuru?.baslangic ?? pazartesiler[0] ?? "");
  const [cumartesiYaz, setCumartesiYaz] = useState(basvuru?.cumartesi ?? false);
  const [baskaGun, setBaskaGun] = useState(basvuru !== null && !pazartesiler.includes(basvuru.baslangic));
  const [isaretli, setIsaretli] = useState<number[]>(basvuru?.isaretli_gunler ?? []);
  const [dersBeyani, setDersBeyani] = useState(form.bilgiler.ders_beyani === true);
  const [dersDurumu, setDersDurumu] = useState((form.bilgiler.ders_durumu ?? null) as DersDurumu | null);
  const [dersGunleri, setDersGunleri] = useState((form.bilgiler.ders_gunleri ?? []) as number[]);
  const [gerekce, setGerekce] = useState(basvuru?.baslangic_gerekcesi ?? "");
  const [gunSayisi, setGunSayisi] = useState(String(basvuru?.gun_sayisi ?? donem?.gun_sayisi ?? 20));
  const [onizleme, setOnizleme] = useState<Onizleme>({ gunler: null, hata: "", uygunIlkGun: null });
  const [kayitHatasi, setKayitHatasi] = useState("");
  const [kaydediliyor, setKaydediliyor] = useState(false);

  const donemIci = tur === "donem_ici";
  const cumartesi = donemIci ? isaretli.includes(CUMARTESI) : cumartesiYaz;
  const enAz = donem?.donem_ici_en_az_gun ?? 3;
  const gunSayisiYazildi = /^\d{1,2}$/.test(gunSayisi) && Number(gunSayisi) > 0;
  const secimTamam = baslangic !== "" && gunSayisiYazildi && (!donemIci || isaretli.length >= enAz);
  const secili = isaretli.join(",");

  // Seçim değişince bitiş ve takvim sunucudan yeniden alınır.
  useEffect(() => {
    setOnizleme({ gunler: null, hata: "", uygunIlkGun: null });
    if (!secimTamam) return;
    let iptal = false;
    stajGunleri({ staj_turu: tur, baslangic, cumartesi, isaretli_gunler: donemIci ? secili.split(",").map(Number) : null, gun_sayisi: Number(gunSayisi) })
      .then((g) => !iptal && setOnizleme({ gunler: g, hata: "", uygunIlkGun: null }))
      .catch((e: ApiHatasi) => {
        if (iptal) return;
        const uygun = typeof e.ayrinti?.uygun_ilk_gun === "string" ? e.ayrinti.uygun_ilk_gun : null;
        setOnizleme({ gunler: null, hata: e.message, uygunIlkGun: uygun });
      });
    return () => { iptal = true; };
  }, [tur, donemIci, baslangic, cumartesi, secili, gunSayisi, secimTamam]);

  const gerekceGerekli = onizleme.gunler?.gerekce_gerekli ?? false;
  const gunSorunu = onizleme.gunler?.gun_sayisi_sorunu ?? null;
  const tamamlama = onizleme.gunler?.tamamlanacak_gunler ?? [];
  const ilkGun = isaretli.length ? STAJ_GUNLERI[isaretli[0]].toLocaleLowerCase("tr") : "";

  function turSec(yeni: StajTuru) {
    setTur(yeni);
    setKayitHatasi("");
    if (yeni === basvuru?.staj_turu) {
      setBaslangic(basvuru.baslangic);
      setBaskaGun(!pazartesiler.includes(basvuru.baslangic));
    } else {
      setBaslangic(yeni === "yaz" ? pazartesiler[0] ?? "" : "");
      setBaskaGun(false);
    }
  }

  const dersVar = dersDurumu === "devam";
  const cakisan = dersVar ? isaretli.filter((g) => dersGunleri.includes(g)).map((g) => STAJ_GUNLERI[g]) : [];
  const dersBilgisiTamam = !donemIci || dersDurumu === "mezun" || (dersVar && dersGunleri.length > 0 && dersBeyani);

  function dersDurumuSec(yeni: DersDurumu) {
    setDersDurumu(yeni);
    // Dersi kalmayan öğrenci hafta içi her gün çalışabilir; istemediği günü kaldırır.
    if (yeni === "mezun" && isaretli.length === 0) setIsaretli(HAFTA_ICI);
  }

  async function kaydet() {
    setKayitHatasi("");
    setKaydediliyor(true);
    try {
      veri.cevabiKoy(await tarihleriKaydet(form.id, {
        staj_turu: tur, baslangic, cumartesi, isaretli_gunler: donemIci ? isaretli : null,
        gun_sayisi: Number(gunSayisi), baslangic_gerekcesi: gerekceGerekli ? gerekce.trim() || null : null,
        ders_durumu: donemIci ? dersDurumu : null, ders_gunleri: donemIci && dersVar ? dersGunleri : null, ders_beyani: donemIci && dersVar && dersBeyani,
      }));
      git(donemIci ? ADRESLER.okulBelgeleri : ADRESLER.belgeler);
    } catch (e) {
      setKayitHatasi((e as Error).message);
    } finally {
      setKaydediliyor(false);
    }
  }

  const gerekceBolumu = gerekceGerekli && (
    <label>
      Neden {donemIci ? ilkGun : "pazartesi"} başlamıyorsun?
      <textarea value={gerekce} maxLength={500} required aria-describedby="gerekce-ipucu" onChange={(e) => setGerekce(e.target.value)} />
      <span id="gerekce-ipucu" className="ipucu">
        Bu gün için gerekçe zorunlu (ör. işyeri o hafta salı günü açılıyor). İzin beklemezsin; hocan gerekçeni başvurunla birlikte görür.
      </span>
    </label>
  );

  const gunSayisiGirdisi = (
    <label>
      Staj gün sayısı (iş günü)
      <input type="text" inputMode="numeric" maxLength={2} value={gunSayisi} disabled={kilitli} aria-invalid={gunSorunu !== null || !gunSayisiYazildi}
        aria-describedby="gun-sayisi-ipucu" onChange={(e) => setGunSayisi(e.target.value.replace(/\D/g, ""))} />
      <span id="gun-sayisi-ipucu" className={gunSorunu ? "hata-yazi" : "ipucu"}>
        {gunSorunu ?? `Bölümde bir staj ${donem?.gun_sayisi ?? 20} iş günüdür.${tamamlama.length
          ? ` Kabul edilmeyen günlerini tamamlıyorsan ${tamamlama.join(" ya da ")} gün yazabilirsin.` : ""}`}
      </span>
    </label>
  );

  return (
    <>
      <AdimBasi veri={veri} baslik="Staj tarihleri" kilitYazisi="staj günlerini">
        Başlangıcı ve gün sayısını sen yaz; bitiş gününü sistem hesaplar. Pazar günleri ve resmî tatiller sayılmaz.
      </AdimBasi>
      {donemHatasi && <Kutu renk="uyari" baslik="Başvuru dönemi bilgisi alınamadı">{donemHatasi}</Kutu>}

      <div className="iki-sutun">
        <section className="kart esit" aria-label="Staj günlerinin seçimi">
          <fieldset disabled={kilitli}>
            <legend>Staj türü</legend>
            <div className="evet-hayir">
              {(donem?.staj_turleri ?? [{ tur: "yaz" }, { tur: "donem_ici" }] as { tur: StajTuru }[]).map((t) => (
                <label key={t.tur}>
                  <input type="radio" name="staj-turu" checked={tur === t.tur} onChange={() => turSec(t.tur)} />
                  {STAJ_ADI[t.tur]}
                </label>
              ))}
            </div>
            <p className="ipucu">
              {form.bilgiler.onceki_staj_var ? 2 : 1}. stajın olarak kaydedilir. {donemIci ? "Formun EK-1A olur." : "Formun EK-1 olur."}
            </p>
          </fieldset>

          {donemIci ? (
            <>
              <fieldset disabled={kilitli}>
                <legend>Derslerinin durumu ne?</legend>
                <div className="evet-hayir">
                  {DERS_DURUMLARI.map(([d, ad]) => (
                    <label key={d}>
                      <input type="radio" name="ders-durumu" checked={dersDurumu === d} onChange={() => dersDurumuSec(d)} />
                      {ad}
                    </label>
                  ))}
                </div>
                <p className="ipucu">
                  {dersDurumu === "mezun" ? "Sonraki adımda transkriptini yükleyeceksin. FF'li dersin varsa sınav günlerinde staj yapamazsın."
                    : dersVar ? "Sonraki adımda ders programını ve transkriptini yükleyeceksin." : "Yükleyeceğin belgeler buna göre değişir."}
                </p>
              </fieldset>
              {dersVar && (
                <fieldset disabled={kilitli}>
                  <legend>Hangi günler dersin var?</legend>
                  <GunSecenekleri secili={dersGunleri} degis={setDersGunleri} />
                  <p className="ipucu">Ders programına bakıp dersin olan bütün günleri işaretle.</p>
                </fieldset>
              )}
              <fieldset disabled={kilitli}>
                <legend>Haftanın hangi günleri staj yapacaksın?</legend>
                <GunSecenekleri secili={isaretli} degis={setIsaretli} />
                <p className="ipucu">En az {enAz} gün işaretle. Yalnızca bu günler staj günü sayılır.</p>
                {cakisan.length > 0 && (
                  <Kutu renk="uyari" baslik={`Ders gününle çakışıyor: ${cakisan.join(", ")}`}>
                    <p>
                      Dersin devam zorunluluğu varsa o gün staj yapamazsın, başka gün seç. Devam zorunluluğu yoksa
                      devam edebilirsin; hocan bu çakışmayı görür.
                    </p>
                  </Kutu>
                )}
              </fieldset>
              <fieldset disabled={kilitli}>
                <legend className="gorunmez">Başlangıç günü</legend>
                <label>
                  Başlangıç günü
                  <input type="date" value={baslangic} min={donem?.bugun} onChange={(e) => setBaslangic(e.target.value)} />
                </label>
                <p className="ipucu">
                  {ilkGun ? `İşaretlediğin ilk gün olan ${ilkGun} başlaman önerilir. Başka gün seçersen gerekçeni yazarsın.` : "İşaretlediğin ilk gün başlaman önerilir."}
                </p>
                {gerekceBolumu}
              </fieldset>
              {gunSayisiGirdisi}
              {dersVar && (
                <label className="onay-kutusu">
                  <input type="checkbox" checked={dersBeyani} disabled={kilitli} onChange={(e) => setDersBeyani(e.target.checked)} />
                  <span>
                    Staj günlerimde devam zorunluluğu olan dersim yok
                    <small>Dönem içi staj için bunu beyan etmen gerekir.</small>
                  </span>
                </label>
              )}
            </>
          ) : (
            <>
              <fieldset disabled={kilitli}>
                <legend>Başlangıç günü</legend>
                {pazartesiler.length > 0 ? (
                  <div className="gun-secenekleri">
                    {pazartesiler.map((g) => (
                      <button key={g} type="button" aria-pressed={!baskaGun && baslangic === g} onClick={() => { setBaskaGun(false); setBaslangic(g); }}>
                        {gunAy(g)}
                      </button>
                    ))}
                  </div>
                ) : (
                  <p className="ipucu">Bu dönem için seçilebilecek pazartesi bulunamadı.</p>
                )}
                <p className="ipucu">Pazartesi başlaman önerilir. Başka gün de seçebilirsin; o zaman gerekçeni yazarsın.</p>
                {!baskaGun ? (
                  <button type="button" className="ikincil" onClick={() => setBaskaGun(true)}>Başka bir gün seç</button>
                ) : (
                  <div className="dikey">
                    <label>
                      İstediğin başlangıç günü
                      <input
                        type="date"
                        value={baslangic}
                        min={donem?.en_erken_baslangic ?? undefined}
                        onChange={(e) => e.target.value && setBaslangic(e.target.value)}
                      />
                    </label>
                    {gerekceBolumu}
                    {pazartesiler.length > 0 && (
                      <button type="button" className="baglanti" onClick={() => { setBaskaGun(false); setBaslangic(pazartesiler[0]); }}>
                        Vazgeç, pazartesi seç
                      </button>
                    )}
                  </div>
                )}
              </fieldset>
              {gunSayisiGirdisi}

              <label className="onay-kutusu">
                <input type="checkbox" checked={cumartesiYaz} disabled={kilitli} onChange={(e) => setCumartesiYaz(e.target.checked)} />
                <span>
                  İşyerim cumartesi de çalışıyor
                  <small>İşaretlersen cumartesiler de iş günü sayılır. Onay gerekmez, senin beyanın yeterli.</small>
                </span>
              </label>
            </>
          )}
        </section>

        <section className="kart esit" aria-labelledby="son-gun-baslik" aria-live="polite">
          {onizleme.hata ? (
            <Kutu
              renk="hata"
              baslik="Bu gün seçilemez"
              sag={onizleme.uygunIlkGun && !kilitli ? (
                <button type="button" className="ikincil" onClick={() => { setBaskaGun(!pazartesiler.includes(onizleme.uygunIlkGun!)); setBaslangic(onizleme.uygunIlkGun!); }}>
                  {gunAy(onizleme.uygunIlkGun)} seç
                </button>
              ) : undefined}
            >
              <p>{onizleme.hata}</p>
            </Kutu>
          ) : onizleme.gunler ? (
            <>
              <div>
                <div id="son-gun-baslik" className="son-gun-baslik">Stajın son günü</div>
                <div className="son-gun">{gunAyHafta(onizleme.gunler.bitis)}</div>
                <div className="soluk">{tamTarih(onizleme.gunler.baslangic)} başlangıç</div>
              </div>
              {/* Bir kez gönderilen başvuruda süre ilk gönderime göre hesaplanır */}
              {!basvuru?.gonderim_zamani && <SureUyarisi metin={onizleme.gunler.sure_uyarisi} />}
              <Takvim gunler={onizleme.gunler} />
              <p className="ipucu">Büyük sayılar stajın kaçıncı iş günü olduğunu gösterir.</p>
              <Sayilmayanlar gunler={onizleme.gunler} />
            </>
          ) : (
            <h2 id="son-gun-baslik" className="son-gun-baslik">{donemIci ? "Günleri işaretleyip başlangıcı seçince bitiş burada görünür." : "Başlangıç günü seçince bitiş burada görünür."}</h2>
          )}
          {kayitHatasi && <Kutu renk="hata" baslik="Kaydedilemedi">{kayitHatasi}</Kutu>}
          <div className="dugmeler">
            <Bag className="ikincil" href={ADRESLER.yetkili}>Geri</Bag>
            {!kilitli && (
              <button type="button" className="dugme" disabled={!onizleme.gunler || gunSorunu !== null || (gerekceGerekli && !gerekce.trim()) || kaydediliyor || !dersBilgisiTamam} onClick={kaydet}>
                {kaydediliyor ? "Kaydediliyor…" : "Kaydet ve devam et"}
              </button>
            )}
          </div>
        </section>
      </div>
      <Sohbet kullanici="ogrenci" baslik="Tarihlerle ilgili sorun mu var?" baglam={tarihBaglami(tur, onizleme)} />
    </>
  );
}

/** Sohbete verilen ekran bilgisi: seçilen tür, başlangıç, bitiş ve sayılmayan günler. Kişisel bilgi yok. */
function tarihBaglami(tur: StajTuru, o: Onizleme): string {
  const parca = [`Staj türü: ${STAJ_ADI[tur]}`];
  if (o.gunler) {
    parca.push(`Başlangıç: ${tamTarih(o.gunler.baslangic)}`, `Bitiş: ${tamTarih(o.gunler.bitis)}`);
    for (const s of o.gunler.sayilmayanlar) {
      parca.push(`${s.baslik}: ${s.gunler.map((g) => `${tamTarih(g.tarih)}${g.ad ? ` (${g.ad})` : ""}`).join(", ")}`);
    }
    if (o.gunler.sure_uyarisi) parca.push(`Uyarı: ${o.gunler.sure_uyarisi}`);
  } else if (o.hata) {
    parca.push(`Ekrandaki hata: ${o.hata}`);
  }
  return parca.join("\n").slice(0, 2500);
}

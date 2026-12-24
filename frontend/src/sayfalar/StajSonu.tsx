// Staj bittikten sonra: defterin taraması (tek PDF), vlog bağlantısı, EK-2'li stajda dekont, danışman seçimi ve
// gönderim. Elden teslim edilenler (ıslak imzalı başvuru belgesi, sicil fişinin zarfı) ve sonuç da burada görünür.
// Sicil fişinin içeriği öğrenciye gelmez.
import { useEffect, useId, useState } from "react";
import {
  belgeAdresi, bosFormAdresi, stajSonlarim, stajSonuBelgesiYukle, stajSonuBilgisi, stajSonuGonder,
  type StajSonu as StajSonuVerisi, type StajSonuBelgesi,
} from "../api";
import { gunSaat, tamTarih, tamTarihGun } from "../bicim";
import { STAJ_ADI, type Renk } from "../durum";
import { Kutu, Rozet, SayfaBasi, Yukleniyor } from "../ortak";
import { ADRESLER, Bag } from "../yonlendirme";
import { Birakma, DosyaSec, UYGUN } from "./Belgeler";

const DURUM: Record<string, [string, Renk]> = {
  onaylandi: ["Staj sürüyor", "bilgi"], buroda: ["Staj sürüyor", "bilgi"], stajda: ["Staj sürüyor", "bilgi"],
  belgeler_bekleniyor: ["Belgelerin bekleniyor", "uyari"], degerlendirmede: ["Komisyon değerlendiriyor", "bilgi"],
  tamamlandi: ["Kabul edildi", "tamam"], basarisiz: ["Kabul edilmedi", "hata"],
};

const BELGE_ACIKLAMASI: Record<StajSonuBelgesi["tur"], string> = {
  DEFTER: "Defterin bütün sayfalarını imza ve kaşeleriyle birlikte okunaklı biçimde tara, tek PDF dosyası yap.",
  DEKONT: "İşyerinin sana yaptığı staj ücreti ödemesinin banka dekontu.",
};

function SureKutusu({ s }: { s: StajSonuVerisi }) {
  if (s.sonuc) return null;
  if (!s.son_teslim) {
    return <Kutu renk="bilgi" baslik="Son teslim günü henüz belli değil"><p>{s.teslim_kurali} Güz yarıyılının başlangıcı girilince son gün burada yazar.</p></Kutu>;
  }
  const kalan = s.kalan_gun ?? 0;
  const gonderildi = s.durum === "degerlendirmede";
  const renk = gonderildi ? "tamam" : kalan < 0 ? "hata" : kalan <= 3 ? "uyari" : "bilgi";
  return (
    <Kutu renk={renk} baslik={`Son teslim günü: ${tamTarihGun(s.son_teslim)}`}>
      <p>
        {s.teslim_kurali}{" "}
        {gonderildi ? "Belgelerini gönderdin."
          : kalan < 0 ? `Süre ${-kalan} gün önce doldu. Yine de gönderebilirsin ama komisyon geç teslimi görür ve kabul etmeyebilir.`
          : kalan === 0 ? "Bugün son gün." : `${kalan} gün kaldı.`}
      </p>
    </Kutu>
  );
}

function BelgeKarti({ s, b, degisti }: { s: StajSonuVerisi; b: StajSonuBelgesi; degisti: (s: StajSonuVerisi) => void }) {
  const [yukleniyor, setYukleniyor] = useState(false);
  const [hata, setHata] = useState("");
  const id = useId();
  const defter = b.tur === "DEFTER";

  async function yukle(dosya: File) {
    setHata("");
    if (defter ? !/\.pdf$/i.test(dosya.name) : !UYGUN.test(dosya.name)) {
      setHata(defter ? "Defteri tek PDF dosyası olarak yükle." : "Yalnızca PDF, JPG ya da PNG yükleyebilirsin.");
      return;
    }
    if (dosya.size > s.en_buyuk_mb * 1024 * 1024) {
      setHata(`Dosya en çok ${s.en_buyuk_mb} MB olabilir. Daha düşük çözünürlükte tarayıp yeniden dene.`);
      return;
    }
    setYukleniyor(true);
    try {
      degisti(await stajSonuBelgesiYukle(s.basvuru_id, b.tur, dosya));
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setYukleniyor(false);
    }
  }

  return (
    <section className="kart" aria-labelledby={id}>
      <div className="kart-basi">
        <h2 id={id}>{b.ad}</h2>
        <Rozet renk={b.belge ? "tamam" : "uyari"}>{yukleniyor ? "Yükleniyor" : b.belge ? "Yüklendi" : "Yüklenmedi"}</Rozet>
      </div>
      <p className="soluk">{BELGE_ACIKLAMASI[b.tur]}</p>
      {defter && !b.belge && (
        <p className="ipucu">
          Şablonlar: <a href={bosFormAdresi("DEFTER-KAPAGI")} download>defter kapağı</a> ve{" "}
          <a href={bosFormAdresi("DEFTER-SAYFASI")} download>defter sayfası</a> (Word). Her staj günü için en az bir sayfa olmalı.
        </p>
      )}
      {hata && <Kutu renk="hata" baslik="Dosya yüklenemedi">{hata}</Kutu>}
      {b.belge ? (
        <>
          <div className="belge-alti">
            <span>{b.belge.ad ?? b.ad}, {gunSaat(b.belge.yukleme)}{defter && s.defter_sayfa !== null && `, ${s.defter_sayfa} sayfa`}</span>
            <a href={belgeAdresi(b.belge.id)} target="_blank" rel="noopener">Yüklediğini aç</a>
          </div>
          {defter && s.defter_sayfa !== null && s.defter_sayfa < s.gun_sayisi && (
            <Kutu renk="uyari">Defterin {s.defter_sayfa} sayfa; {s.gun_sayisi} iş günü için her güne en az bir sayfa olmalı.</Kutu>
          )}
          {s.yuklenebilir && <div className="dugmeler"><DosyaSec yazi="Başka dosya yükle" yukle={yukle} devre={yukleniyor} kabul={defter ? ".pdf,application/pdf" : undefined} /></div>}
        </>
      ) : s.yuklenebilir && (
        <Birakma yazi={`${b.ad} dosyası seç`} yukle={yukle} devre={yukleniyor} kabul={defter ? ".pdf,application/pdf" : undefined} />
      )}
    </section>
  );
}

function Bilgiler({ s, degisti }: { s: StajSonuVerisi; degisti: (s: StajSonuVerisi) => void }) {
  const [vlog, setVlog] = useState(s.vlog_baglantisi ?? "");
  const [danisman, setDanisman] = useState(s.danisman ? String(s.danisman.id) : "");
  const [hata, setHata] = useState("");
  const [kaydedildi, setKaydedildi] = useState(false);
  const [bekle, setBekle] = useState(false);
  const degismis = vlog.trim() !== (s.vlog_baglantisi ?? "") || danisman !== (s.danisman ? String(s.danisman.id) : "");

  async function kaydet() {
    setBekle(true);
    setHata("");
    setKaydedildi(false);
    try {
      degisti(await stajSonuBilgisi(s.basvuru_id, vlog.trim() || null, danisman ? Number(danisman) : null));
      setKaydedildi(true);
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setBekle(false);
    }
  }

  if (!s.vlog_isteniyor && s.danismanlar.length === 0) return null;
  return (
    <section className="kart" aria-labelledby="ss-bilgi">
      <h2 id="ss-bilgi">Vlog ve danışman</h2>
      {s.vlog_isteniyor && (
        <label>
          Vlog bağlantısı
          <input type="url" inputMode="url" placeholder="https://" value={vlog} disabled={!s.yuklenebilir}
            onChange={(e) => { setVlog(e.target.value); setKaydedildi(false); }} />
          <small className="ipucu">
            En az {s.vlog_en_az_dakika} dakikalık video; stajın ilk, orta ve son gününden bölümler olsun. YouTube gibi bir
            yere yükleyip bağlantısını yaz. Bağlantıyı ve karekodunu defterin son sayfasına da ekle.
          </small>
        </label>
      )}
      {s.danismanlar.length > 0 && (
        <label>
          Danışmanın
          <select value={danisman} disabled={!s.yuklenebilir} onChange={(e) => { setDanisman(e.target.value); setKaydedildi(false); }}>
            <option value="">Seç</option>
            {s.danismanlar.map((d) => <option key={d.id} value={d.id}>{d.ad}</option>)}
          </select>
          <small className="ipucu">Stajın kabul edilince sonucu danışmanın görür ve OBS'ye o işler.</small>
        </label>
      )}
      {hata && <Kutu renk="hata">{hata}</Kutu>}
      {kaydedildi && <Kutu renk="tamam">Kaydedildi.</Kutu>}
      {s.yuklenebilir && (
        <div className="dugmeler">
          <button type="button" className="ikincil" disabled={bekle || !degismis} onClick={kaydet}>Kaydet</button>
        </div>
      )}
    </section>
  );
}

function Elden({ s }: { s: StajSonuVerisi }) {
  return (
    <section className="kart" aria-labelledby="ss-elden">
      <h2 id="ss-elden">Elden teslim edeceklerin</h2>
      <p className="soluk">
        Bunları komisyona elden ver. Senin yerine bir arkadaşın da getirebilir, kargo kabul edilmez. Sicil fişinin
        zarfını açma; defterini yüklemeden sicil fişi teslim alınmaz.
      </p>
      {s.defter_istek_notu && <Kutu renk="uyari" baslik="Komisyon defterinin kendisini istedi"><p>{s.defter_istek_notu}</p></Kutu>}
      <ul className="adimlar">
        {s.elden.map((e) => (
          <li key={e.ne}>
            <div><div className="ad">{e.ad}</div>{e.gun && <div className="ac">{tamTarih(e.gun)} tarihinde teslim alındı</div>}</div>
            <Rozet renk={e.gun ? "tamam" : "sade"}>{e.gun ? "Teslim alındı" : "Bekleniyor"}</Rozet>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Gonder({ s, degisti }: { s: StajSonuVerisi; degisti: (s: StajSonuVerisi) => void }) {
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);
  if (s.durum === "degerlendirmede") {
    return <Kutu renk="tamam" baslik="Belgelerini gönderdin">{s.gonderim_zamani && <p>{gunSaat(s.gonderim_zamani)} tarihinde gönderdin. Komisyon değerlendirince sana bildirilecek.</p>}</Kutu>;
  }
  if (s.durum !== "belgeler_bekleniyor") return null;
  async function gonder() {
    setBekle(true);
    setHata("");
    try {
      degisti(await stajSonuGonder(s.basvuru_id));
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setBekle(false);
    }
  }
  return (
    <section className="kart" aria-labelledby="ss-gonder">
      <h2 id="ss-gonder">Komisyona gönder</h2>
      {s.eksikler.length > 0 ? (
        <Kutu renk="uyari" baslik="Göndermeden önce tamamla"><ul>{s.eksikler.map((e) => <li key={e}>{e}</li>)}</ul></Kutu>
      ) : <p className="soluk">Gönderdikten sonra komisyon düzeltme istemedikçe değiştiremezsin.</p>}
      {hata && <Kutu renk="hata">{hata}</Kutu>}
      <div className="dugmeler">
        <button type="button" className="dugme" disabled={bekle || !s.gonderilebilir} onClick={gonder}>Belgelerimi gönder</button>
      </div>
    </section>
  );
}

function Staj({ s, degisti }: { s: StajSonuVerisi; degisti: (s: StajSonuVerisi) => void }) {
  const [ad, renk] = DURUM[s.durum] ?? [s.durum, "sade"];
  const suruyor = ["onaylandi", "buroda", "stajda"].includes(s.durum);
  return (
    <>
      <section className="kart" aria-labelledby={`ss-${s.basvuru_id}`}>
        <div className="kart-basi">
          <h2 id={`ss-${s.basvuru_id}`}>{s.kacinci_staj}. staj, {STAJ_ADI[s.staj_turu].toLocaleLowerCase("tr")}</h2>
          <Rozet renk={renk}>{ad}</Rozet>
        </div>
        <p className="soluk">{tamTarih(s.baslangic)} – {tamTarih(s.bitis)}, {s.gun_sayisi} iş günü.</p>
        {suruyor && !s.yuklenebilir && (
          <p>{s.talep_bekliyor ? "İptal ya da tarih talebin karar bekliyor; sonuçlanınca belgelerini yükleyebilirsin."
            : `Belgelerini stajın son gününden (${tamTarih(s.bitis)}) itibaren yükleyebilirsin.`}</p>
        )}
      </section>
      {s.sonuc && (
        <Kutu renk={s.sonuc.basarili ? "tamam" : "hata"} baslik={s.sonuc.basarili ? "Stajın kabul edildi" : "Stajın kabul edilmedi"}>
          <p>{s.sonuc.kabul_gun} iş günü kabul{s.sonuc.red_gun > 0 && `, ${s.sonuc.red_gun} iş günü red`}. {gunSaat(s.sonuc.zaman)}.</p>
          {s.sonuc.notu && <p>Komisyonun notu: {s.sonuc.notu}</p>}
          {s.sonuc.basarili && <p>Stajını OBS'ye danışmanın işleyecek.</p>}
        </Kutu>
      )}
      {s.duzeltme_notu && s.durum === "belgeler_bekleniyor" && (
        <Kutu renk="uyari" baslik="Komisyon düzeltme istedi"><p>{s.duzeltme_notu}</p><p>Düzeltip yeniden gönder.</p></Kutu>
      )}
      <SureKutusu s={s} />
      {s.belgeler.map((b) => <BelgeKarti key={b.tur} s={s} b={b} degisti={degisti} />)}
      <Bilgiler s={s} degisti={degisti} />
      <Gonder s={s} degisti={degisti} />
      <Elden s={s} />
    </>
  );
}

export function StajSonu() {
  const [liste, setListe] = useState<StajSonuVerisi[] | null>(null);
  const [hata, setHata] = useState("");
  useEffect(() => {
    stajSonlarim().then(setListe).catch((e: Error) => setHata(e.message));
  }, []);
  if (hata) return <Kutu renk="hata" baslik="Sayfa yüklenemedi">{hata}</Kutu>;
  if (!liste) return <Yukleniyor />;
  const degisti = (yeni: StajSonuVerisi) => setListe((l) => l?.map((x) => (x.basvuru_id === yeni.basvuru_id ? yeni : x)) ?? null);
  return (
    <>
      <SayfaBasi baslik="Staj sonu">Stajın bitince defterini, vlogunu ve gerekiyorsa dekontunu buradan teslim edersin.</SayfaBasi>
      {liste.length === 0 && (
        <Kutu renk="bilgi" sag={<Bag className="dugme" href={ADRESLER.anaSayfa}>Başvuruma git</Bag>}>
          <p>Onaylanmış bir stajın olunca bu sayfa açılır.</p>
        </Kutu>
      )}
      {liste.map((s) => <Staj key={s.basvuru_id} s={s} degisti={degisti} />)}
    </>
  );
}

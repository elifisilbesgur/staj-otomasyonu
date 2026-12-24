// Giriş (öğrenci numarası ya da e-posta ve gelen kodla) ve ilk girişte profil doldurma ekranları.
import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import {
  ApiHatasi, ben, girisSecenekleri, kodGir, kodIste, MICROSOFT_ADRESI, profilDoldur, type Kullanici,
} from "../api";
import { OGRENCI_ALAN_ADI, ORNEK_EPOSTA } from "../bilgiler";
import { Kutu } from "../ortak";
import { ADRESLER, Bag } from "../yonlendirme";
import { Vitrin } from "./Vitrin";

const mesajOf = (e: unknown) => (e instanceof ApiHatasi || e instanceof Error ? e.message : "Bir hata oluştu.");

function OrtadaKart({ children }: { children: ReactNode }) {
  return (
    <div className="ortala">
      {children}
    </div>
  );
}

/** Microsoft'tan dönüşte adrese yazılan hata adlarının açıklaması */
const MICROSOFT_HATASI: Record<string, string> = {
  microsoft: "Microsoft ile giriş tamamlanamadı. Yeniden dene ya da e-posta koduyla gir.",
  microsoft_vazgecildi: "Microsoft girişinden vazgeçtin. İstersen e-posta koduyla girebilirsin.",
  microsoft_izin: "Okul, Microsoft ile girişe henüz izin vermemiş. E-posta koduyla girebilirsin.",
  microsoft_hesap: "Bu Microsoft hesabıyla girilemiyor. Okul hesabını seç ya da e-posta koduyla gir.",
};

export function KodKutusu({ kod, setKod }: { kod: string; setKod: (k: string) => void }) {
  return (
    <label>
      6 haneli kod
      <input
        className="kod-girdi"
        type="text"
        inputMode="numeric"
        autoComplete="one-time-code"
        pattern="[0-9]{6}"
        maxLength={6}
        value={kod}
        onChange={(e) => setKod(e.target.value.replace(/\D/g, ""))}
        required
        autoFocus
      />
    </label>
  );
}

function MicrosoftDugmesi() {
  return (
    <a className="ikincil microsoft" href={MICROSOFT_ADRESI}>
      <svg viewBox="0 0 21 21" width="18" height="18" aria-hidden="true">
        <path fill="#f25022" d="M0 0h10v10H0z" /><path fill="#7fba00" d="M11 0h10v10H11z" />
        <path fill="#00a4ef" d="M0 11h10v10H0z" /><path fill="#ffb900" d="M11 11h10v10H11z" />
      </svg>
      Microsoft ile giriş yap
    </a>
  );
}

export function Giris({ girdi, uyari }: { girdi: (k: Kullanici) => void; uyari?: string }) {
  // Yalnızca görünüşü değiştirir; rolü sunucu e-postadan belirler, bu seçim API'ye gitmez.
  const [rol, setRol] = useState<"ogrenci" | "ogretmen">("ogrenci");
  const [eposta, setEposta] = useState("");
  const [kod, setKod] = useState("");
  const [asama, setAsama] = useState<"eposta" | "kod">("eposta");
  const [mesaj, setMesaj] = useState("");
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);
  const [microsoft, setMicrosoft] = useState(false);
  const donusHatasi = MICROSOFT_HATASI[new URLSearchParams(window.location.search).get("hata") ?? ""];

  // Ayar okunamazsa düğme görünmez; kodla giriş bundan etkilenmez.
  useEffect(() => { girisSecenekleri().then((s) => setMicrosoft(s.microsoft)).catch(() => {}); }, []);

  async function gonder(e: FormEvent) {
    e.preventDefault();
    setHata("");
    setBekle(true);
    try {
      if (asama === "eposta") {
        const c = await kodIste(eposta);
        setMesaj(c.mesaj);
        setAsama("kod");
      } else {
        await kodGir(eposta, kod);
        girdi(await ben());
      }
    } catch (err) {
      setHata(mesajOf(err));
    } finally {
      setBekle(false);
    }
  }

  return (
    <div className="giris-sahne">
      <div className="giris-sol">
      <form className="giris-kart" onSubmit={gonder}>
        <div className="sayfa-basi">
          <h1>Hoş geldin</h1>
          <p>{rol === "ogrenci" ? "Öğrenci numaranı" : "Okul e-postanı"} yaz, e-postana 6 haneli bir giriş kodu gönderelim. Şifre gerekmez.</p>
        </div>
        {donusHatasi && asama === "eposta" && !hata && <Kutu renk="uyari">{donusHatasi}</Kutu>}
        {uyari && asama === "eposta" && <Kutu renk="uyari">{uyari}</Kutu>}
        <fieldset className="rol-secim" data-secim={rol} disabled={asama === "kod"}>
          <legend className="gorunmez">Giriş türü</legend>
          <span className="gosterge" aria-hidden="true" />
          <label>
            <input type="radio" name="rol" value="ogrenci" checked={rol === "ogrenci"} onChange={() => setRol("ogrenci")} />
            Öğrenci
          </label>
          <label>
            <input type="radio" name="rol" value="ogretmen" checked={rol === "ogretmen"} onChange={() => setRol("ogretmen")} />
            Öğretmen
          </label>
        </fieldset>
        <label>
          {rol === "ogrenci" ? "Öğrenci numarası ya da e-posta" : "Öğretmen e-postası"}
          <input
            type={rol === "ogrenci" ? "text" : "email"}
            placeholder={ORNEK_EPOSTA[rol]}
            value={eposta}
            onChange={(e) => setEposta(e.target.value)}
            disabled={asama === "kod"}
            autoComplete="username"
            autoCapitalize="none"
            required
            autoFocus
          />
        </label>
        {asama === "kod" && (
          <>
            <Kutu renk="bilgi">{mesaj}</Kutu>
            <KodKutusu kod={kod} setKod={setKod} />
          </>
        )}
        {hata && <Kutu renk="hata">{hata}</Kutu>}
        <button type="submit" className="dugme" disabled={bekle}>
          {asama === "eposta" ? "Kod gönder" : "Giriş yap"}
        </button>
        {asama === "kod" && (
          <button
            type="button"
            className="ikincil"
            onClick={() => { setAsama("eposta"); setKod(""); setMesaj(""); setHata(""); }}
          >
            {rol === "ogrenci" ? "Numarayı ya da e-postayı değiştir" : "E-postayı değiştir"}
          </button>
        )}
        {asama === "eposta" && microsoft && <MicrosoftDugmesi />}
        {asama === "eposta" && rol === "ogrenci" && (
          <p className="giris-alt">Hesabın yok mu? <Bag href={ADRESLER.uyeOl}>Üye ol</Bag></p>
        )}
      </form>
      </div>
      <Vitrin />
    </div>
  );
}

export function IlkGiris({ eposta, kaydedildi }: { eposta: string; kaydedildi: (k: Kullanici) => void }) {
  const [adSoyad, setAdSoyad] = useState("");
  const [ogrenciNo, setOgrenciNo] = useState(eposta.endsWith(`@${OGRENCI_ALAN_ADI}`) ? eposta.split("@")[0] : "");
  const [telefon, setTelefon] = useState("");
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);

  async function gonder(e: FormEvent) {
    e.preventDefault();
    setHata("");
    setBekle(true);
    try {
      kaydedildi(await profilDoldur({ ad_soyad: adSoyad, ogrenci_no: ogrenciNo, telefon }));
    } catch (err) {
      setHata(mesajOf(err));
    } finally {
      setBekle(false);
    }
  }

  return (
    <OrtadaKart>
      <form className="kart" onSubmit={gonder}>
        <div className="sayfa-basi">
          <h1>İlk giriş</h1>
          <p className="ipucu">
            Başvurularında kullanılacak bilgilerini gir. Ad soyad ve öğrenci numarası sonradan değiştirilemez.
          </p>
        </div>
        <label>
          Ad soyad
          <input type="text" value={adSoyad} onChange={(e) => setAdSoyad(e.target.value)} autoComplete="name" required autoFocus />
        </label>
        <label>
          Öğrenci numarası
          <input type="text" inputMode="numeric" value={ogrenciNo} onChange={(e) => setOgrenciNo(e.target.value)} required />
        </label>
        <label>
          Cep telefonu
          <input type="tel" value={telefon} onChange={(e) => setTelefon(e.target.value)} autoComplete="tel" required />
          <span className="ipucu">Örnek: 0555 000 00 00</span>
        </label>
        {hata && <Kutu renk="hata">{hata}</Kutu>}
        <button type="submit" className="dugme" disabled={bekle}>Kaydet ve devam et</button>
      </form>
    </OrtadaKart>
  );
}

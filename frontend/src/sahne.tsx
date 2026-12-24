// Sayfa başlıklarının yanındaki küçük hareketli çizimler. Her sayfa kendi konusuna uygun bir sahne gösterir.
// Yalnızca görünüştür (aria-hidden); "hareketi azalt" seçiliyse durur. Renkler sahne.css'teki değişkenlerden gelir.
import type { ReactNode } from "react";
import { ADRESLER, useAdres } from "./yonlendirme";

export type SahneAdi =
  | "takvim" | "defter" | "belge" | "zil" | "sohbet" | "yol" | "zarf" | "kimlik" | "bina" | "kisi"
  | "imza" | "kep" | "onay" | "liste" | "yigin" | "cark" | "kalkan" | "megafon" | "canta";

/** Adrese göre sahne; SayfaBasi kendisi seçer. */
const ADRES_SAHNESI: Record<string, SahneAdi> = {
  [ADRESLER.rehber]: "yol",
  [ADRESLER.formlar]: "belge",
  [ADRESLER.soruCevap]: "sohbet",
  [ADRESLER.bizeUlasin]: "zarf",
  [ADRESLER.bildirimler]: "zil",
  [ADRESLER.stajSonu]: "defter",
  [ADRESLER.bilgiler]: "kimlik",
  [ADRESLER.isyeri]: "bina",
  [ADRESLER.yetkili]: "kisi",
  [ADRESLER.gunler]: "takvim",
  [ADRESLER.okulBelgeleri]: "kep",
  [ADRESLER.belgeler]: "imza",
  [ADRESLER.ek3]: "onay",
  [ADRESLER.hesaplar]: "kalkan",
  [ADRESLER.duyurular]: "megafon",
  [ADRESLER.hocaSorular]: "sohbet",
};

export function useAdresSahnesi(): SahneAdi | undefined {
  return ADRES_SAHNESI[useAdres()];
}

const Svg = ({ children }: { children: ReactNode }) => (
  <svg viewBox="0 0 220 180" role="presentation">{children}</svg>
);

/** Yaprakları sırayla yukarı dönen renkli takvim. Sayfalar HTML'dir; 3B dönüş SVG'de her tarayıcıda çalışmaz. */
function Takvim() {
  const yapraklar = [
    { gun: "5", ay: "TEMMUZ", ad: "Pazartesi" },
    { gun: "12", ay: "TEMMUZ", ad: "Pazartesi" },
    { gun: "19", ay: "TEMMUZ", ad: "Pazartesi" },
    { gun: "2", ay: "AĞUSTOS", ad: "Pazartesi" },
  ];
  return (
    <div className="takvim">
      <div className="takvim-halkalar"><i /><i /><i /><i /></div>
      <div className="takvim-govde">
        {yapraklar.map((y, i) => (
          <div key={i} className={`yaprak y${i}`}>
            <div className="yaprak-ust">{y.ay}</div>
            <div className="yaprak-gun">{y.gun}</div>
            <div className="yaprak-ad">{y.ad}</div>
          </div>
        ))}
      </div>
      <span className="kivilcim k0" /><span className="kivilcim k1" /><span className="kivilcim k2" /><span className="kivilcim k3" />
    </div>
  );
}

function Defter() {
  return (
    <Svg>
      <ellipse className="golge-zemin" cx="110" cy="160" rx="80" ry="8" />
      <path className="r1-dolgu" d="M30 40 Q70 30 110 42 L110 150 Q70 138 30 148 Z" />
      <path className="r2-dolgu" d="M190 40 Q150 30 110 42 L110 150 Q150 138 190 148 Z" />
      <g className="cizgiler">
        {[62, 78, 94, 110, 126].map((y) => <line key={y} x1="42" y1={y} x2="100" y2={y - 2} />)}
      </g>
      <path className="defter-yaprak" d="M110 42 Q150 30 186 40 L186 146 Q150 136 110 150 Z" />
      <path className="yazi-izi" d="M124 66 q8 -8 14 0 t14 0 t14 0 M124 86 q8 -8 14 0 t14 0 M124 106 q8 -8 14 0 t14 0 t14 0" />
      <g className="kalem">
        <rect x="-4" y="-38" width="8" height="34" rx="2" className="r4-dolgu" />
        <path d="M-4 -4 L0 6 L4 -4 Z" className="r3-dolgu" />
      </g>
    </Svg>
  );
}

function Belge() {
  return (
    <Svg>
      <ellipse className="golge-zemin" cx="110" cy="162" rx="70" ry="7" />
      <g className="kagit k-sol"><rect x="56" y="34" width="80" height="104" rx="8" className="r5-dolgu" /></g>
      <g className="kagit k-sag"><rect x="84" y="34" width="80" height="104" rx="8" className="r3-dolgu" /></g>
      <g className="kagit k-orta">
        <rect x="70" y="26" width="80" height="112" rx="8" className="kagit-yuz" />
        <rect x="82" y="42" width="40" height="7" rx="3" className="r1-dolgu" />
        {[60, 72, 84, 96].map((y) => <rect key={y} x="82" y={y} width="56" height="5" rx="2.5" className="satir" />)}
        <circle cx="128" cy="118" r="13" className="r5-dolgu" />
        <path className="tik" d="M121 118 l5 5 l9 -10" />
      </g>
    </Svg>
  );
}

function Zil() {
  return (
    <Svg>
      <circle className="dalga d0" cx="110" cy="84" r="40" />
      <circle className="dalga d1" cx="110" cy="84" r="40" />
      <g className="zil">
        <path className="r1-dolgu" d="M80 112 Q80 60 110 52 Q140 60 140 112 L148 122 L72 122 Z" />
        <circle cx="110" cy="48" r="6" className="r2-dolgu" />
        <circle className="zil-dil r4-dolgu" cx="110" cy="130" r="8" />
      </g>
      <g className="rozet-sayi"><circle cx="146" cy="56" r="14" className="r3-dolgu" /><text x="146" y="61" textAnchor="middle">3</text></g>
      <circle className="nokta n0 r5-dolgu" cx="44" cy="60" r="5" />
      <circle className="nokta n1 r4-dolgu" cx="180" cy="110" r="4" />
      <circle className="nokta n2 r6-dolgu" cx="56" cy="136" r="4" />
    </Svg>
  );
}

function Sohbet() {
  return (
    <Svg>
      <g className="balon b0">
        <path className="r1-dolgu" d="M22 34 h110 a14 14 0 0 1 14 14 v30 a14 14 0 0 1 -14 14 h-80 l-16 14 v-14 h-14 a14 14 0 0 1 -14 -14 v-30 a14 14 0 0 1 14 -14 z" />
        <rect x="34" y="52" width="70" height="7" rx="3.5" className="balon-yazi" />
        <rect x="34" y="66" width="46" height="7" rx="3.5" className="balon-yazi" />
      </g>
      <g className="balon b1">
        <path className="r3-dolgu" d="M88 100 h96 a14 14 0 0 1 14 14 v22 a14 14 0 0 1 -14 14 h-14 v14 l-16 -14 h-66 a14 14 0 0 1 -14 -14 v-22 a14 14 0 0 1 14 -14 z" />
        <circle className="yaziyor y0" cx="118" cy="125" r="5" />
        <circle className="yaziyor y1" cx="136" cy="125" r="5" />
        <circle className="yaziyor y2" cx="154" cy="125" r="5" />
      </g>
      <text className="soru-isareti r4-yazi" x="176" y="56">?</text>
    </Svg>
  );
}

function Yol() {
  const noktalar: [number, number][] = [[30, 140], [78, 104], [130, 120], [168, 76], [196, 36]];
  return (
    <Svg>
      <path className="patika" d="M30 140 C60 90 100 150 130 120 S150 60 196 36" />
      <path className="patika-dolu" d="M30 140 C60 90 100 150 130 120 S150 60 196 36" />
      {noktalar.map(([x, y], i) => <circle key={i} className={`durak s${i}`} cx={x} cy={y} r="8" />)}
      <g className="bayrak"><line x1="196" y1="36" x2="196" y2="8" /><path d="M196 8 l20 7 l-20 7 z" className="r3-dolgu" /></g>
    </Svg>
  );
}

function Zarf() {
  return (
    <Svg>
      <ellipse className="golge-zemin" cx="110" cy="160" rx="70" ry="7" />
      <g className="mektup">
        <rect x="62" y="40" width="96" height="80" rx="6" className="kagit-yuz" />
        <rect x="74" y="54" width="50" height="6" rx="3" className="r1-dolgu" />
        <rect x="74" y="68" width="70" height="5" rx="2.5" className="satir" />
        <path d="M128 90 c0 -8 12 -8 12 0 c0 -8 12 -8 12 0 c0 10 -12 16 -12 18 c0 -2 -12 -8 -12 -18 z" className="r3-dolgu" />
      </g>
      <path className="r2-dolgu" d="M50 80 L110 124 L170 80 L170 148 L50 148 Z" />
      <path className="r1-dolgu" d="M50 148 L104 110 L116 110 L170 148 Z" />
      <path className="zarf-kapak r6-dolgu" d="M50 80 L110 124 L170 80 Z" />
    </Svg>
  );
}

function Kimlik() {
  return (
    <Svg>
      <g className="kart-sallan">
        <rect x="34" y="40" width="152" height="100" rx="12" className="kagit-yuz" />
        <rect x="34" y="40" width="152" height="24" rx="12" className="r1-dolgu" />
        <rect x="34" y="52" width="152" height="12" className="r1-dolgu" />
        <circle cx="72" cy="98" r="20" className="r6-dolgu" />
        <circle cx="72" cy="92" r="7" className="kagit-yuz" />
        <path d="M58 112 q14 -16 28 0" className="kagit-yuz" />
        <rect className="dolan d0" x="104" y="84" width="64" height="7" rx="3.5" />
        <rect className="dolan d1" x="104" y="98" width="48" height="7" rx="3.5" />
        <rect className="dolan d2" x="104" y="112" width="56" height="7" rx="3.5" />
        <rect className="parilti" x="34" y="40" width="30" height="100" />
      </g>
    </Svg>
  );
}

function Bina() {
  const pencereler = [];
  for (let k = 0; k < 4; k++) for (let s = 0; s < 3; s++) pencereler.push([82 + s * 22, 52 + k * 24, k * 3 + s]);
  return (
    <Svg>
      <ellipse className="golge-zemin" cx="110" cy="162" rx="80" ry="7" />
      <rect x="70" y="36" width="80" height="124" rx="6" className="r1-dolgu" />
      <rect x="150" y="80" width="44" height="80" rx="4" className="r2-dolgu" />
      <rect x="26" y="96" width="44" height="64" rx="4" className="r5-dolgu" />
      {pencereler.map(([x, y, i]) => <rect key={i} className={`pencere p${i % 6}`} x={x} y={y} width="12" height="14" rx="2" />)}
      <rect x="100" y="136" width="20" height="24" rx="3" className="r4-dolgu" />
      <g className="bulut"><ellipse cx="40" cy="44" rx="18" ry="9" /><ellipse cx="54" cy="40" rx="14" ry="10" /></g>
    </Svg>
  );
}

function Kisi() {
  return (
    <Svg>
      <circle className="dalga d0" cx="110" cy="86" r="50" />
      <g className="kisi-sallan">
        <circle cx="110" cy="66" r="24" className="r6-dolgu" />
        <path d="M66 150 q0 -48 44 -48 q44 0 44 48 z" className="r1-dolgu" />
        <path d="M104 104 l6 22 l6 -22 z" className="r3-dolgu" />
      </g>
      <g className="yildiz-don"><path className="r4-dolgu" d="M170 40 l5 10 l11 2 l-8 8 l2 11 l-10 -5 l-10 5 l2 -11 l-8 -8 l11 -2 z" /></g>
    </Svg>
  );
}

function Imza() {
  return (
    <Svg>
      <rect x="30" y="30" width="160" height="120" rx="10" className="kagit-yuz" />
      <rect x="44" y="44" width="70" height="7" rx="3.5" className="r1-dolgu" />
      <rect x="44" y="58" width="120" height="5" rx="2.5" className="satir" />
      <rect x="44" y="70" width="100" height="5" rx="2.5" className="satir" />
      <line x1="44" y1="130" x2="120" y2="130" className="imza-cizgi" />
      <path className="imza-izi" d="M48 124 c6 -22 14 -22 12 -4 c-2 14 8 -10 14 -10 c6 0 2 14 8 14 c6 0 8 -16 16 -12 c6 3 4 12 14 6" />
      <g className="kase"><circle cx="158" cy="116" r="22" className="kase-halka" /><text x="158" y="121" textAnchor="middle">KAŞE</text></g>
    </Svg>
  );
}

function Kep() {
  return (
    <Svg>
      <g className="kep-zipla">
        <path className="r1-dolgu" d="M110 40 L190 72 L110 104 L30 72 Z" />
        <path className="r2-dolgu" d="M70 88 L70 118 Q110 140 150 118 L150 88 L110 104 Z" />
        <g className="puskul"><line x1="176" y1="78" x2="176" y2="118" /><circle cx="176" cy="122" r="6" className="r4-dolgu" /></g>
      </g>
      <circle className="nokta n0 r3-dolgu" cx="40" cy="130" r="5" />
      <circle className="nokta n1 r5-dolgu" cx="196" cy="34" r="4" />
      <circle className="nokta n2 r6-dolgu" cx="30" cy="40" r="4" />
    </Svg>
  );
}

function Konfeti() {
  return (
    <g className="konfeti">
      {[...Array(12)].map((_, i) => (
        <rect key={i} className={`parca c${i % 6}`} x={40 + ((i * 37) % 140)} y={20} width="7" height="11" rx="2"
          style={{ animationDelay: `${(i % 6) * 0.35}s` }} />
      ))}
    </g>
  );
}

function Onay() {
  return (
    <Svg>
      <Konfeti />
      <circle cx="110" cy="96" r="46" className="r1-dolgu buyu" />
      <path className="tik buyuk" d="M88 96 l15 15 l28 -30" />
    </Svg>
  );
}

function Liste() {
  return (
    <Svg>
      <rect x="50" y="26" width="120" height="140" rx="12" className="r1-dolgu" />
      <rect x="60" y="40" width="100" height="118" rx="6" className="kagit-yuz" />
      <rect x="88" y="18" width="44" height="18" rx="6" className="r4-dolgu" />
      {[0, 1, 2, 3].map((i) => (
        <g key={i} className={`madde m${i}`}>
          <rect x="70" y={52 + i * 26} width="14" height="14" rx="4" className="kutu-cerceve" />
          <path className="tik kucuk" d={`M73 ${59 + i * 26} l3 3 l6 -7`} />
          <rect x="92" y={56 + i * 26} width={52 - (i % 2) * 14} height="6" rx="3" className="satir" />
        </g>
      ))}
    </Svg>
  );
}

function Yigin() {
  return (
    <Svg>
      <ellipse className="golge-zemin" cx="110" cy="162" rx="70" ry="7" />
      {[0, 1, 2, 3].map((i) => (
        <g key={i} className={`dusen u${i}`}>
          <rect x="62" y={128 - i * 20} width="96" height="18" rx="4" className={`r${[5, 3, 4, 6][i]}-dolgu`} />
          <rect x="70" y={134 - i * 20} width="40" height="5" rx="2.5" className="kagit-yuz" />
        </g>
      ))}
      <g className="excel"><rect x="150" y="26" width="46" height="46" rx="10" className="r5-dolgu" /><text x="173" y="56" textAnchor="middle">X</text></g>
    </Svg>
  );
}

function Cark() {
  /** Dişli: dış çemberde n diş. Noktalar hesaplanır; dönüş merkezi CSS'te kutunun ortasıdır. */
  const disli = (r: number, n: number, d = 9) => {
    const n2 = n * 4, nokta: string[] = [];
    for (let i = 0; i < n2; i++) {
      const a = (i / n2) * Math.PI * 2, rr = i % 4 < 2 ? r + d : r;
      nokta.push(`${(Math.cos(a) * rr).toFixed(1)},${(Math.sin(a) * rr).toFixed(1)}`);
    }
    return <polygon points={nokta.join(" ")} />;
  };
  return (
    <Svg>
      <g transform="translate(86 92)"><g className="cark c-buyuk r1-dolgu">{disli(34, 10)}<circle r="12" className="kagit-yuz" /></g></g>
      <g transform="translate(152 58)"><g className="cark c-kucuk r3-dolgu">{disli(20, 8, 7)}<circle r="8" className="kagit-yuz" /></g></g>
      <g transform="translate(160 130)"><g className="cark c-kucuk2 r4-dolgu">{disli(14, 7, 6)}<circle r="6" className="kagit-yuz" /></g></g>
    </Svg>
  );
}

function Kalkan() {
  return (
    <Svg>
      <circle className="dalga d0" cx="110" cy="90" r="50" />
      <circle className="dalga d1" cx="110" cy="90" r="50" />
      <g className="kalkan-nabiz">
        <path className="r1-dolgu" d="M110 26 L160 44 V88 Q160 132 110 156 Q60 132 60 88 V44 Z" />
        <path className="r2-dolgu" d="M110 26 L160 44 V88 Q160 132 110 156 Z" />
        <path className="tik buyuk" d="M90 90 l13 13 l24 -26" />
      </g>
    </Svg>
  );
}

function Megafon() {
  return (
    <Svg>
      <g className="megafon">
        <path className="r1-dolgu" d="M50 78 L120 44 L120 136 L50 102 Z" />
        <rect x="34" y="76" width="22" height="28" rx="6" className="r2-dolgu" />
        <path className="r4-dolgu" d="M62 104 L76 140 L90 136 L80 108 Z" />
      </g>
      <path className="ses s0" d="M136 72 q12 18 0 36" />
      <path className="ses s1" d="M150 60 q22 30 0 60" />
      <path className="ses s2" d="M164 48 q32 42 0 84" />
    </Svg>
  );
}

function Canta() {
  return (
    <Svg>
      <ellipse className="golge-zemin zipla-golge" cx="110" cy="162" rx="60" ry="7" />
      <g className="canta-zipla">
        <path d="M90 58 v-12 a8 8 0 0 1 8 -8 h24 a8 8 0 0 1 8 8 v12" className="sap" />
        <rect x="46" y="58" width="128" height="88" rx="14" className="r1-dolgu" />
        <rect x="46" y="58" width="128" height="34" rx="14" className="r2-dolgu" />
        <rect x="100" y="84" width="20" height="16" rx="4" className="r4-dolgu" />
      </g>
      <g className="uydu u0"><rect x="10" y="30" width="34" height="30" rx="6" className="r3-dolgu" /><rect x="16" y="40" width="22" height="4" rx="2" className="kagit-yuz" /><rect x="16" y="48" width="14" height="4" rx="2" className="kagit-yuz" /></g>
      <g className="uydu u1"><rect x="176" y="22" width="34" height="34" rx="8" className="r5-dolgu" /><path className="tik kucuk" d="M184 39 l6 6 l12 -12" /></g>
      <g className="uydu u2"><rect x="182" y="110" width="30" height="30" rx="6" className="r6-dolgu" /><text x="197" y="131" textAnchor="middle" className="takvim-yazi">20</text></g>
    </Svg>
  );
}

const SAHNELER: Record<SahneAdi, () => ReactNode> = {
  takvim: Takvim, defter: Defter, belge: Belge, zil: Zil, sohbet: Sohbet, yol: Yol, zarf: Zarf, kimlik: Kimlik,
  bina: Bina, kisi: Kisi, imza: Imza, kep: Kep, onay: Onay, liste: Liste, yigin: Yigin, cark: Cark, kalkan: Kalkan,
  megafon: Megafon, canta: Canta,
};

export function Sahne({ ad, className = "" }: { ad: SahneAdi; className?: string }) {
  const Cizim = SAHNELER[ad];
  return <div className={`sahne sahne-${ad} ${className}`} aria-hidden="true"><Cizim /></div>;
}

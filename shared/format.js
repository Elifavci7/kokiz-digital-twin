/* Kökikiz — biçimlendirme ve renk yardımcıları (DOM yok). */

export function lerp(a, b, t) { return a + (b - a) * Math.max(0, Math.min(1, t)); }

export function yilEtiketi(y) {
  return Number(y) === 0 ? "Bugün" : `${y}. yıl`;
}

const SAYI = new Map();
// tr-TR sayı: 1.350 · 19,7 · 0,038
export function sayi(n, basamak = 0) {
  if (n === null || n === undefined || Number.isNaN(Number(n))) return "—";
  if (!SAYI.has(basamak)) {
    SAYI.set(basamak, new Intl.NumberFormat("tr-TR", { minimumFractionDigits: basamak, maximumFractionDigits: basamak }));
  }
  return SAYI.get(basamak).format(n);
}

export function tl(n) {
  return `${sayi(Math.round(n))} ₺`;
}

const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
// "2026-11-11" → "11 Kasım 2026"
export function tarih(iso) {
  if (!iso) return "—";
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  return `${d} ${AYLAR[m - 1]} ${y}`;
}
export function ayEtiketi(ym) {
  const [y, m] = ym.split("-").map(Number);
  return `${AYLAR[m - 1].slice(0, 3)} ${String(y).slice(2)}`;
}

export function koordinat(lat, lng) {
  return `${sayi(lat, 4)} K, ${sayi(lng, 4)} D`;
}

// Risk sınıfı renkleri (t/ha/yıl sınıfları + doğal bozkır)
const SINIF_RENK = { kritik: "#ef4444", yuksek: "#f97316", orta: "#eab308", stabil: "#22c55e", step: "#6d8fa8" };
export function sinifRengi(sinif) {
  return SINIF_RENK[sinif] || "#34d399";
}

// 0..100 skor: yeşil → sarı → turuncu → kırmızı
export function skorRGB(skor) {
  const t = Math.max(0, Math.min(1, (skor - 8) / 80));
  if (t < 0.3) {
    const k = t / 0.3;
    return [lerp(34, 234, k), lerp(197, 179, k), lerp(94, 8, k)];
  } else if (t < 0.62) {
    const k = (t - 0.3) / 0.32;
    return [lerp(234, 249, k), lerp(179, 115, k), lerp(8, 22, k)];
  }
  const k = (t - 0.62) / 0.38;
  return [lerp(249, 239, k), lerp(115, 68, k), lerp(22, 68, k)];
}

// Kullanıcı girdisini innerHTML şablonlarına güvenle yerleştirmek için.
// Veriler sunucuda tüm cihazlarla paylaşıldığı için (ağaç adı, not…) zorunlu.
export function esc(deger) {
  return String(deger ?? "").replace(/[&<>"']/g, ch => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[ch]);
}

// NDVI mini eğrisi (SVG)
export function ndviEgrisi(degerler, { kurak = false, genislik = 260, yukseklik = 48 } = {}) {
  if (!degerler.length) return "";
  // Dikey ölçek veriye göre (en az 0,15 NDVI aralığı) — küçük değişimler görünür olsun
  const w = genislik, h = yukseklik;
  let minV = Math.min(...degerler), maxV = Math.max(...degerler);
  const bosluk = Math.max(0, 0.15 - (maxV - minV)) / 2;
  minV = Math.max(0, minV - bosluk - 0.01);
  maxV = Math.min(1, maxV + bosluk + 0.01);
  const sx = i => 6 + (i / Math.max(1, degerler.length - 1)) * (w - 12);
  const sy = v => h - 6 - ((Math.max(minV, Math.min(maxV, v)) - minV) / (maxV - minV)) * (h - 12);
  const d = degerler.map((v, i) => `${i ? "L" : "M"}${sx(i).toFixed(1)},${sy(v).toFixed(1)}`).join(" ");
  const alan = `${d} L${sx(degerler.length - 1).toFixed(1)},${h - 3} L${sx(0).toFixed(1)},${h - 3} Z`;
  const cizgi = kurak ? "#fb923c" : "#34d399";
  const dolgu = kurak ? "rgba(251,146,60,0.16)" : "rgba(52,211,153,0.16)";
  const son = degerler[degerler.length - 1];
  return `<svg viewBox="0 0 ${w} ${h}" style="width:100%;height:${h}px;display:block;" role="img" aria-label="NDVI eğrisi">
    <path d="${alan}" fill="${dolgu}"/>
    <path d="${d}" fill="none" stroke="${cizgi}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="${sx(degerler.length - 1).toFixed(1)}" cy="${sy(son).toFixed(1)}" r="3.2" fill="${cizgi}" stroke="#07100c" stroke-width="1.5"/>
  </svg>`;
}

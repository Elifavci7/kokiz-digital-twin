/* Uygulama durumu: sunucudan gelen veri (store) + arayüz durumu (ui).
   Toprak kaybı, büyüme ve veto hesapları backend'de yapılır; burada yalnızca
   sunucunun verdiği 0–20 yıl projeksiyonlarından seçili yıl okunur. */
import { api } from "/shared/client.js";

export const store = {
  meta: null,
  kpi: null,
  kurumlar: [],
  turler: [],
  parseller: [],
  agaclar: [],
  dogrulamalar: [],
  iller: [],        // 81 ilin öncelik listesi (risk sırasına göre)
  hava: {}          // parsel_id → hava özeti
};

export const ui = {
  sekme: "harita",
  yil: 5,
  senaryo: "normal",   // "normal" | "kurak"
  katman: "erozyon",   // erozyon | egim | akis | ndvi | kontur
  seciliParselId: "P1",
  seciliTurId: "karacam",
  ilFiltre: { arama: "", bolge: "Tümü" },
  uzerindekiParselId: null,
  veto: null,          // son /api/veto/kontrol sonucu (önizleme dahil)
  agacKonumu: null,    // haritada seçilen fidan yeri: { parsel_id, lat, lng }
  sonEklenenAgac: null, // haritada vurgulanacak son sahiplenilen ağacın kodu
  // 3B kamera
  yaw: -0.64,
  pitch: 0.72,
  zoom: 1.0
};

export const parselBul = id => store.parseller.find(p => p.id === id) || store.parseller[0];
export const turBul = id => store.turler.find(t => t.id === id) || store.turler[0];
export const kurumAdi = id => (store.kurumlar.find(k => k.id === id) || {}).ad || "—";
export const ilBul = ad => store.iller.find(i => i.ad === ad);

/** 3B ikizde çizilen parseller: seçili parselle aynı havzadakiler
    (Isparta–Burdur pilot havzası ya da seçili ilin havzası). */
export function sahneParselleri() {
  const secili = parselBul(ui.seciliParselId);
  if (!secili) return [];
  const havza = secili.havza || "pilot";
  return store.parseller.filter(p => (p.havza || "pilot") === havza);
}

// Parselin seçili yıl ve senaryodaki risk durumu
export function parselRiski(p, yil = ui.yil, senaryo = ui.senaryo) {
  return p.projeksiyon[senaryo][yil];
}

// 3B harita ve kesit için birleşik görünüm
export function parselMetrigi(p, yil = ui.yil, senaryo = ui.senaryo) {
  const r = parselRiski(p, yil, senaryo);
  return {
    A: r.A,
    skor: r.skor,
    ndvi: r.ndvi,
    akis: r.akis,
    sinif: p.step ? "step" : r.sinif,
    sinifAd: p.step ? "Doğal bozkır · koruma" : r.sinif_ad
  };
}

export function agacDurumu(t, yil = ui.yil, senaryo = ui.senaryo) {
  return t.projeksiyon[senaryo][yil];
}

/* ---- Yeniden çizim kaydı ---- */
const cizimler = [];
export function cizimEkle(fn) { cizimler.push(fn); }
export function hepsiniCiz() { cizimler.forEach(fn => fn()); }

/* ---- Veri yükleme ---- */
export async function durumuYukle() {
  const veri = await api.get("/api/durum");
  Object.assign(store, {
    meta: veri.meta,
    kpi: veri.kpi,
    kurumlar: veri.kurumlar,
    turler: veri.turler,
    parseller: veri.parseller,
    agaclar: veri.agaclar,
    dogrulamalar: veri.dogrulamalar,
    iller: veri.iller || []
  });
  if (!store.parseller.some(p => p.id === ui.seciliParselId)) ui.seciliParselId = store.parseller[0]?.id;
}

export async function havayiYukle() {
  try {
    const liste = await api.get("/api/hava");
    store.hava = Object.fromEntries(liste.map(h => [h.parsel_id, h]));
  } catch {
    store.hava = {};
  }
}

/* ---- Seçimler ---- */
let vetoSirasi = 0;
export async function vetoyuGuncelle() {
  const sira = ++vetoSirasi;
  try {
    const sonuc = await api.post("/api/veto/kontrol", { parsel_id: ui.seciliParselId, tur_id: ui.seciliTurId });
    if (sira === vetoSirasi) ui.veto = sonuc;
  } catch {
    if (sira === vetoSirasi) ui.veto = null;
  }
  if (sira === vetoSirasi) hepsiniCiz();
}

/** Parselin şematik kare ayak izi (backend sunum.parsel_kutusu ile aynı). */
export function parselKutusu(p) {
  const yari = Math.sqrt(p.alan_ha * 10000) / 2;
  const dLat = yari / 111320;
  const dLng = yari / (111320 * Math.cos(p.lat * Math.PI / 180));
  return { lat0: p.lat - dLat, lat1: p.lat + dLat, lng0: p.lng - dLng, lng1: p.lng + dLng };
}

/** GPS ↔ 3B ikiz (u, v): backend routers/genel.agac_yeri ile aynı eşleme
    (batı→doğu u, kuzey→güney v, kenarlardan %3 içeride). */
export function konumdanUV(p, lat, lng) {
  const k = parselKutusu(p), b = p.bounds;
  const gx = Math.min(Math.max((lng - k.lng0) / (k.lng1 - k.lng0), 0), 1);
  const gy = Math.min(Math.max((k.lat1 - lat) / (k.lat1 - k.lat0), 0), 1);
  return { u: b.u0 + 0.03 + gx * (b.u1 - b.u0 - 0.06), v: b.v0 + 0.03 + gy * (b.v1 - b.v0 - 0.06) };
}

export function uvdenKonum(p, u, v) {
  const k = parselKutusu(p), b = p.bounds;
  const gx = Math.min(Math.max((u - b.u0 - 0.03) / (b.u1 - b.u0 - 0.06), 0), 1);
  const gy = Math.min(Math.max((v - b.v0 - 0.03) / (b.v1 - b.v0 - 0.06), 0), 1);
  return { lat: k.lat1 - gy * (k.lat1 - k.lat0), lng: k.lng0 + gx * (k.lng1 - k.lng0) };
}

/** Noktayı içeren parsel (yoksa undefined). */
export function noktadakiParsel(lat, lng) {
  return store.parseller.find(p => {
    const k = parselKutusu(p);
    return lat >= k.lat0 && lat <= k.lat1 && lng >= k.lng0 && lng <= k.lng1;
  });
}

/** Haritada tıklanan noktayı fidan yeri olarak seçer (gerekirse parseli de seçer). */
let adresSirasi = 0;
export function agacKonumuSec(parselId, lat, lng) {
  if (parselId !== ui.seciliParselId) parselSec(parselId);
  // adres: undefined = aranıyor, null = bulunamadı, {kisa, tam, ...} = bulundu
  const k = { parsel_id: parselId, lat: +lat.toFixed(6), lng: +lng.toFixed(6), adres: undefined };
  ui.agacKonumu = k;
  hepsiniCiz();
  adresiGetir(k);
}

/** Seçilen noktanın mahalle/köy, ilçe, il bilgisini sunucudan (OSM ters kodlama) alır. */
async function adresiGetir(k) {
  const sira = ++adresSirasi;
  let adres = null;
  try {
    const r = await api.get(`/api/konum/adres?lat=${k.lat}&lng=${k.lng}&parsel_id=${encodeURIComponent(k.parsel_id)}`);
    adres = r.adres;
  } catch { /* çevrimdışı: parselin il/ilçesi gösterilir */ }
  if (sira !== adresSirasi || ui.agacKonumu !== k) return;   // bu arada başka nokta seçildi
  k.adres = adres;
  hepsiniCiz();
}

export function agacKonumunuTemizle() {
  ui.agacKonumu = null;
  adresSirasi++;
  hepsiniCiz();
}

export function parselSec(id) {
  if (ui.agacKonumu && ui.agacKonumu.parsel_id !== id) ui.agacKonumu = null;
  ui.seciliParselId = id;
  const p = parselBul(id);
  if (!p.step && p.izinli_turler.length && !p.izinli_turler.includes(ui.seciliTurId)) {
    ui.seciliTurId = p.izinli_turler[0];
  }
  ui.veto = null;
  hepsiniCiz();
  vetoyuGuncelle();
}

/** Bir il seçildiğinde o ilin en riskli (öncelikli) parseline geçer. */
export function ilSec(ad) {
  const il = ilBul(ad);
  if (il?.oncelikli_parsel) parselSec(il.oncelikli_parsel);
}

export function turSec(id) {
  ui.seciliTurId = id;
  ui.veto = null;
  hepsiniCiz();
  vetoyuGuncelle();
}

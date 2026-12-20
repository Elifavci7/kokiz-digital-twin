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
  hava: {}          // parsel_id → hava özeti
};

export const ui = {
  sekme: "harita",
  yil: 5,
  senaryo: "normal",   // "normal" | "kurak"
  katman: "erozyon",   // erozyon | egim | akis | ndvi | kontur
  seciliParselId: "P1",
  seciliTurId: "karacam",
  uzerindekiParselId: null,
  veto: null,          // son /api/veto/kontrol sonucu (önizleme dahil)
  // 3B kamera
  yaw: -0.64,
  pitch: 0.72,
  zoom: 1.0
};

export const parselBul = id => store.parseller.find(p => p.id === id) || store.parseller[0];
export const turBul = id => store.turler.find(t => t.id === id) || store.turler[0];
export const kurumAdi = id => (store.kurumlar.find(k => k.id === id) || {}).ad || "—";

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
    dogrulamalar: veri.dogrulamalar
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

export function parselSec(id) {
  ui.seciliParselId = id;
  const p = parselBul(id);
  if (!p.step && p.izinli_turler.length && !p.izinli_turler.includes(ui.seciliTurId)) {
    ui.seciliTurId = p.izinli_turler[0];
  }
  ui.veto = null;
  hepsiniCiz();
  vetoyuGuncelle();
}

export function turSec(id) {
  ui.seciliTurId = id;
  ui.veto = null;
  hepsiniCiz();
  vetoyuGuncelle();
}

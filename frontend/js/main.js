/* Kökikiz vatandaş uygulaması — giriş noktası. */
import { bildir } from "/shared/client.js";
import { yilEtiketi } from "/shared/format.js";
import {
  cizimEkle, durumuYukle, havayiYukle, hepsiniCiz, parselSec, turSec, ui, vetoyuGuncelle
} from "./state.js";
import { buildTerrain, renderTerrainFrame } from "./views/terrain.js";
import { haritaOlaylariniBagla, renderInspector, renderMapHUD } from "./views/harita.js";
import { agaclarOlaylariniBagla, renderAgaclar } from "./views/agaclar.js";
import { agacModaliniAc, agacModaliniYenile, modalOlaylariniBagla } from "./views/agacModal.js";
import { juriOlaylariniBagla, renderJuri, zinciriDenetle } from "./views/juri.js";
import { konumHaritasiniBagla } from "./views/konumHaritasi.js";
import { ilSeciciOlaylariniBagla, renderIlSecici } from "./views/ilSecici.js";

const ESITLEME_SN = 30;

/* ---- Sekmeler (adres çubuğundaki # ile) ---- */
function sekmeyiUygula() {
  const hash = location.hash.replace("#", "") || "harita";
  const sekme = hash.startsWith("j-") ? "juri" : (["harita", "agaclarim", "juri"].includes(hash) ? hash : "harita");
  ui.sekme = sekme;
  document.querySelectorAll(".nav-tab[data-tab]").forEach(a => a.classList.toggle("active", a.dataset.tab === sekme));
  document.querySelectorAll(".view").forEach(v => v.classList.toggle("active", v.id === `view-${sekme}`));
  if (hash.startsWith("j-")) document.getElementById(hash)?.scrollIntoView({ behavior: "smooth" });
  else window.scrollTo({ top: 0 });
}

/* ---- Zaman ve senaryo ---- */
function yilAyarla(y) {
  ui.yil = Number(y);
  document.getElementById("yilKaydirici").value = ui.yil;
  document.getElementById("yilGostergesi").textContent = yilEtiketi(ui.yil);
  document.querySelectorAll(".chip-mini[data-yil]").forEach(c => c.classList.toggle("active", Number(c.dataset.yil) === ui.yil));
  hepsiniCiz();
}

function senaryoAyarla(s) {
  ui.senaryo = s;
  document.getElementById("btnNormal").className = `climate-btn ${s === "normal" ? "active-normal" : ""}`;
  document.getElementById("btnKurak").className = `climate-btn ${s === "kurak" ? "active-drought" : ""}`;
  hepsiniCiz();
}

function olaylariBagla() {
  window.addEventListener("hashchange", sekmeyiUygula);
  document.getElementById("yilKaydirici").addEventListener("input", e => yilAyarla(e.target.value));
  document.querySelectorAll(".chip-mini[data-yil]").forEach(b => b.addEventListener("click", () => yilAyarla(b.dataset.yil)));
  document.querySelectorAll(".climate-btn").forEach(b => b.addEventListener("click", () => senaryoAyarla(b.dataset.senaryo)));

  document.querySelectorAll(".layer-btn[data-katman]").forEach(b => b.addEventListener("click", () => {
    ui.katman = b.dataset.katman;
    document.querySelectorAll(".layer-btn[data-katman]").forEach(x => x.classList.toggle("active", x === b));
    renderMapHUD();
  }));

  document.getElementById("btnYakin").onclick = () => { ui.zoom = Math.min(1.65, ui.zoom + 0.14); };
  document.getElementById("btnUzak").onclick = () => { ui.zoom = Math.max(0.72, ui.zoom - 0.14); };
  document.getElementById("btnDondur").onclick = () => { ui.yaw += 0.45; };
  document.getElementById("btnKameraSifirla").onclick = () => { ui.yaw = -0.64; ui.pitch = 0.72; ui.zoom = 1.0; };

  haritaOlaylariniBagla();
  konumHaritasiniBagla();
  agaclarOlaylariniBagla(parselSec);
  modalOlaylariniBagla();
  juriOlaylariniBagla({
    demoVeto: () => { location.hash = "#harita"; parselSec("P1"); turSec("okaliptus"); },
    demoZaman: () => { location.hash = "#harita"; parselSec("P1"); yilAyarla(20); setTimeout(() => senaryoAyarla("kurak"), 1600); },
    demoKart: () => agacModaliniAc("ISP-P1-05881")
  });
}

/* ---- Bulut eşitlemesi: diğer cihazlardaki değişiklikleri al ---- */
async function esitle() {
  const rozet = document.getElementById("syncBadge");
  try {
    await durumuYukle();
    rozet.classList.remove("kopuk");
    rozet.textContent = "Bulut eşitlemesi açık · ağaçlar tüm cihazlarda";
    hepsiniCiz();
  } catch {
    rozet.classList.add("kopuk");
    rozet.textContent = "Sunucuya ulaşılamıyor · yeniden deneniyor";
  }
}

async function baslat() {
  cizimEkle(renderMapHUD);
  cizimEkle(renderIlSecici);
  cizimEkle(renderInspector);
  cizimEkle(renderAgaclar);
  cizimEkle(renderJuri);
  cizimEkle(agacModaliniYenile);

  olaylariBagla();
  sekmeyiUygula();

  try {
    await durumuYukle();
  } catch (hata) {
    document.getElementById("syncBadge").classList.add("kopuk");
    bildir(`Veri yüklenemedi: ${hata.message}`, "hata");
    return;
  }

  // ?parsel=P3 · ?yil=20 · ?gorunum=ikiz ile doğrudan açılış (sunum ve kurum bağlantıları)
  const q = new URLSearchParams(location.search);
  if (q.get("parsel")) { ui.seciliParselId = q.get("parsel"); ui.acilisParseli = true; }
  ilSeciciOlaylariniBagla();

  buildTerrain();
  const istenenYil = Number(q.get("yil"));
  if (q.get("yil") !== null && istenenYil >= 0 && istenenYil <= 20) yilAyarla(Math.round(istenenYil));
  else hepsiniCiz();
  requestAnimationFrame(renderTerrainFrame);
  // Varsayılan açılış Türkiye haritası; ?gorunum=ikiz ile 3B dijital ikiz
  if (q.get("gorunum") !== "ikiz") document.querySelector('[data-gorunum="konum"]')?.click();
  vetoyuGuncelle();
  havayiYukle().then(hepsiniCiz);
  zinciriDenetle();
  if (q.get("agac")) agacModaliniAc(q.get("agac"));

  setInterval(esitle, ESITLEME_SN * 1000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) esitle(); });
}

baslat();

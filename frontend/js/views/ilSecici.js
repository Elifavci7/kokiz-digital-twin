/* Türkiye il seçici: 81 il, bugünkü toprak kaybına göre öncelik sırasında.
   Arama, bölge süzgeci; bir ile tıklayınca o ilin en riskli parseli seçilir. */
import { esc, sayi, sinifRengi } from "/shared/format.js";
import { ilBul, ilSec, parselBul, store, ui } from "../state.js";

const BOLGELER = ["Tümü", "Marmara", "Ege", "Akdeniz", "İç Anadolu", "Karadeniz", "Doğu Anadolu", "Güneydoğu Anadolu"];
const $ = id => document.getElementById(id);

const sade = m => m.toLocaleLowerCase("tr-TR")
  .replace(/ç/g, "c").replace(/ğ/g, "g").replace(/ı/g, "i").replace(/ö/g, "o").replace(/ş/g, "s").replace(/ü/g, "u");

function suzulmus() {
  const q = sade(ui.ilFiltre.arama.trim());
  return store.iller.filter(i =>
    (ui.ilFiltre.bolge === "Tümü" || i.bolge === ui.ilFiltre.bolge) && (!q || sade(i.ad).includes(q)));
}

export function renderIlSecici() {
  if (!store.iller.length) return;
  const seciliIl = parselBul(ui.seciliParselId)?.il;
  $("bolgeFiltre").innerHTML = BOLGELER.map(b =>
    `<button type="button" class="chip-mini ${ui.ilFiltre.bolge === b ? "active" : ""}" data-bolge="${b}">${b === "Tümü" ? "Tüm Türkiye" : b}</button>`).join("");

  const liste = suzulmus();
  const kritikSayi = store.iller.filter(i => i.sinif === "kritik").length;
  $("ilSayaci").textContent = `${kritikSayi} kritik il`;
  $("ilListesi").innerHTML = liste.length ? liste.map(i => `
    <li><button type="button" class="il-satir ${i.ad === seciliIl ? "secili" : ""}" data-il="${esc(i.ad)}">
      <span class="il-sira mono">${i.oncelik}</span>
      <span class="il-ad">${esc(i.ad)}${i.pilot ? ` <span class="il-pilot">pilot</span>` : ""}<small>${esc(i.bolge)} · ${i.parsel_sayisi} parsel · ${sayi(i.kalan)} fidan yeri</small></span>
      <span class="il-risk" style="--r:${sinifRengi(i.sinif)}"><b>${sayi(i.A, 1)}</b><small>t/ha/yıl</small></span>
    </button></li>`).join("")
    : `<li class="bos-durum">“${esc(ui.ilFiltre.arama)}” ile eşleşen il yok.</li>`;
  const ilk = store.iller[0];
  $("ilNot").innerHTML = ilk
    ? `Öncelik: ildeki en riskli ağaçlandırma yamacının bugünkü kaybı. Ön tarama verisi: Copernicus DEM eğimi + ERA5 yağışı; ayrıntı Jüri dosyası → Varsayımlar.`
    : "";
}

export function ilSeciciOlaylariniBagla() {
  $("ilListesiAdlar").innerHTML = store.iller.map(i => `<option value="${esc(i.ad)}"></option>`).join("");
  $("ilArama").addEventListener("input", e => {
    ui.ilFiltre.arama = e.target.value;
    renderIlSecici();
    const tam = ilBul(store.iller.find(i => sade(i.ad) === sade(e.target.value.trim()))?.ad);
    if (tam) ilSec(tam.ad);
  });
  $("ilArama").addEventListener("keydown", e => {
    if (e.key !== "Enter") return;
    const ilk = suzulmus()[0];
    if (ilk) ilSec(ilk.ad);
  });
  $("bolgeFiltre").addEventListener("click", e => {
    const b = e.target.closest("[data-bolge]");
    if (!b) return;
    ui.ilFiltre.bolge = b.dataset.bolge;
    renderIlSecici();
  });
  $("ilListesi").addEventListener("click", e => {
    const b = e.target.closest("[data-il]");
    if (b) ilSec(b.dataset.il);
  });
}

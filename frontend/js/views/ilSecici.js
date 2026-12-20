/* Türkiye il seçici: 81 il, bugünkü toprak kaybına göre öncelik sırasında.
   Arama, bölge süzgeci; bir ile tıklayınca il genelindeki aday alanlar açılır
   ve en riskli olanı seçilir. */
import { esc, sayi, sinifRengi } from "/shared/format.js";
import { ilBul, ilSec, parselBul, parselRiski, parselSec, store, ui } from "../state.js";

const BOLGELER = ["Tümü", "Marmara", "Ege", "Akdeniz", "İç Anadolu", "Karadeniz", "Doğu Anadolu", "Güneydoğu Anadolu"];
const $ = id => document.getElementById(id);
let sonIl = null;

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
    </button>${i.ad === seciliIl ? ilAlanlari(i.ad) : ""}</li>`).join("")
    : `<li class="bos-durum">“${esc(ui.ilFiltre.arama)}” ile eşleşen il yok.</li>`;
  const ilk = store.iller[0];
  $("ilNot").innerHTML = ilk
    ? `Bir ile tıkla: o ilin geneline yayılmış aday alanlar ilçe adlarıyla açılır, en riskli olan önce. Sıra, ildeki en riskli yamacın bugünkü kaybıdır. Ön tarama: SRTM 30 m eğimi + ERA5 yağışı; ayrıntı Jüri dosyası → Varsayımlar.`
    : "";
  if (seciliIl !== sonIl) {
    sonIl = seciliIl;
    const kutu = $("ilListesi"), satir = kutu.querySelector(".il-satir.secili");
    if (satir) kutu.scrollTo({ top: satir.offsetTop - kutu.offsetTop - 6, behavior: "smooth" });
  }
}

/** Seçili ilin aday alanları: ilçe adlarıyla, bugünkü kayba göre sıralı. */
function ilAlanlari(ad) {
  const secili = ui.seciliParselId;
  const parseller = store.parseller.filter(p => p.il === ad)
    .map(p => ({ p, r: parselRiski(p, 0, "normal") }))
    .sort((a, b) => (a.p.step - b.p.step) || b.r.A - a.r.A);
  return `<div class="il-alanlar">
    <div class="il-alanlar-baslik">${esc(ad)} genelinde ${parseller.length} alan · birini seç</div>
    ${parseller.map(({ p, r }) => `
      <button type="button" class="il-alan ${p.id === secili ? "secili" : ""}" data-parsel="${p.id}">
        <span class="dot-risk" style="background:${p.step ? "#60a5fa" : sinifRengi(r.sinif)}"></span>
        <span class="il-alan-ad">${esc(p.ilce)}<small>${esc(p.ad)} · %${sayi(p.egim)} eğim · ${sayi(p.rakim)} m</small></span>
        <span class="il-alan-a">${p.step ? "bozkır" : `${sayi(r.A, 1)} t/ha`}<small>${p.step ? "veto" : `${sayi(p.kalan)} yer`}</small></span>
      </button>`).join("")}
  </div>`;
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
    const alan = e.target.closest("[data-parsel]");
    if (alan) return parselSec(alan.dataset.parsel);
    const b = e.target.closest("[data-il]");
    if (b) ilSec(b.dataset.il);
  });
}

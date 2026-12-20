/* Kökikiz kurum paneli (management). */
import { api, bildir, oturum } from "/shared/client.js";
import { esc, sayi, sinifRengi, tarih, yilEtiketi } from "/shared/format.js";

const DURUMLAR = ["planlandı", "dikildi", "yaşıyor", "yenilendi"];
const DOGRULAMA_TIPI = { ndvi: "Uydu NDVI", sayim: "Yaşama sayımı", foto: "GPS'li fotoğraf", durum: "Durum kaydı", parsel_onay: "Parsel onayı", ndvi_seri: "Uydu NDVI serisi (CSV)" };

const veri = { kurum: null, durum: null, gunluk: [], zincir: null };
const ui = { yil: 20, senaryo: "normal" };

const $ = id => document.getElementById(id);
const benimMi = p => veri.kurum && p.kurum_id === veri.kurum.id;
const turAdi = id => (veri.durum.turler.find(t => t.id === id) || {}).ad || id;
const kurumAdi = id => (veri.durum.kurumlar.find(k => k.id === id) || {}).ad || id;
const rozet = (sinif, metin) => `<span class="sinif-badge sinif-${sinif}">${esc(metin)}</span>`;

/* ---------------- Oturum ---------------- */
async function girisEkraniGoster() {
  $("panel").hidden = true;
  $("btnCikis").hidden = true;
  $("girisEkrani").hidden = false;
  if (!veri.durum) veri.durum = await api.get("/api/durum");
  if (!veri.mod) veri.mod = await api.get("/api/kurum/mod");
  $("girisKurum").innerHTML = veri.durum.kurumlar
    .map(k => `<option value="${k.id}">${esc(k.ad)} · ${esc(k.tur)}</option>`).join("");
  demoKodunuGoster();
}

function demoKodunuGoster() {
  const kod = veri.mod?.demo ? veri.mod.demo_kodlari[$("girisKurum").value] : null;
  $("demoNotu").hidden = !kod;
  $("demoKod").textContent = kod || "";
}

async function panelGoster() {
  $("girisEkrani").hidden = true;
  $("panel").hidden = false;
  $("btnCikis").hidden = false;
  const alan = veri.kurum.yetki_alani;
  $("aktifKurumAdi").textContent = `${veri.kurum.ad} (${alan.length > 4 ? `${veri.kurum.bolge || "bölge"}: ${alan.length} il` : alan.join(", ")})`;
  $("aktifKurumAdi").title = alan.join(", ");
  $("kurumAltBaslik").textContent = `${veri.kurum.ad} · ${veri.kurum.tur}`;
  $("npKurum").value = veri.kurum.ad;
  if (!veri.mod) veri.mod = await api.get("/api/kurum/mod");
  $("btnSifirla").hidden = !veri.mod.demo;
  $("npIl").innerHTML = veri.kurum.yetki_alani.map(il => `<option>${esc(il)}</option>`).join("");
  await yenile();
}

async function yenile() {
  const [durum, gunluk, zincir] = await Promise.all([
    api.get("/api/durum"), api.get("/api/dogrulama?limit=40"), api.get("/api/dogrulama/zincir")
  ]);
  Object.assign(veri, { durum, gunluk, zincir });
  ciz();
}

/* ---------------- Çizim ---------------- */
function ciz() {
  const d = veri.durum;
  const k = d.kpi;
  const yalnizKendi = $("yalnizKendi").checked;
  const parseller = d.parseller.filter(p => !yalnizKendi || benimMi(p));
  const kritikProj = d.parseller.filter(p => !p.step && p.projeksiyon[ui.senaryo][ui.yil].sinif === "kritik").length;

  $("yilGostergesi").textContent = yilEtiketi(ui.yil);
  $("projeksiyonEtiketi").textContent = `${yilEtiketi(ui.yil)} (${ui.senaryo === "kurak" ? "kurak +2°C" : "normal"})`;

  $("kurumKpi").innerHTML = `
    <div class="kpi-card"><div class="kpi-card-label">Sahiplenilen fidan</div><div class="kpi-card-val">${sayi(k.sahiplenilen)}</div><div class="kpi-card-delta">/ ${sayi(k.kota)} toplam kota</div></div>
    <div class="kpi-card"><div class="kpi-card-label">Kritik sınıfta parsel</div><div class="kpi-card-val" style="color:#fca5a5">${k.kritik_parsel}</div><div class="kpi-card-delta">bugün · ${yilEtiketi(ui.yil)}: ${kritikProj}</div></div>
    <div class="kpi-card"><div class="kpi-card-label">Önlenen kayıp</div><div class="kpi-card-val" style="color:#6ee7b7">${sayi(k.onlenen_20y_t_yil)} t/yıl</div><div class="kpi-card-delta">20. yıl (tahmini)</div></div>
    <div class="kpi-card"><div class="kpi-card-label">İsimli ağaç</div><div class="kpi-card-val">${sayi(k.isimli_agac)}</div><div class="kpi-card-delta">QR'lı yaşam kartı</div></div>`;

  // Parsel tablosu
  $("parselTablosu").innerHTML = `
    <thead><tr><th>Parsel</th><th>Tip</th><th>Eğim</th><th>Risk (bugün)</th><th>${esc(yilEtiketi(ui.yil))}</th><th>Kalan / kota</th><th>İzinli türler</th><th>Kalan kota</th></tr></thead>
    <tbody>${parseller.map(p => {
      const b = p.bugun, r = p.projeksiyon[ui.senaryo][ui.yil];
      const doluluk = p.kota ? Math.round(p.sahiplenilen / p.kota * 100) : 0;
      return `<tr class="${benimMi(p) ? "benim" : ""}">
        <td><a class="view-link" href="/?parsel=${p.id}#harita" target="_blank" rel="noopener"><strong>${esc(p.ad)}</strong></a>
          <div class="muted" style="font-size:10.5px;">${p.id} · ${esc(p.il)} · ${esc(p.ilce)} · ${esc(p.kurum_ad)}</div></td>
        <td>${esc(p.tip)}</td>
        <td class="mono">%${sayi(p.egim)}</td>
        <td>${p.step ? rozet("step", `Stabilize ${sayi(b.A, 1)}`) : rozet(b.sinif, `${b.sinif_ad} ${sayi(b.A, 1)}`)}</td>
        <td>${p.step ? `<span class="muted">—</span>` : rozet(r.sinif, `${r.sinif_ad} ${sayi(r.A, 1)}`)}</td>
        <td class="mono">${sayi(p.kalan)} / ${sayi(p.kota)}</td>
        <td style="font-size:11.5px;">${p.step ? "<em>Ağaçlandırma yasak</em>" : p.izinli_turler.map(turAdi).map(esc).join(", ")}</td>
        <td style="min-width:90px;">${p.step ? "" : `<div class="progress"><div class="progress-bar" style="width:${doluluk}%"></div></div><div class="muted" style="font-size:10px;">%${doluluk} dolu</div>`}</td>
      </tr>`;
    }).join("")}</tbody>`;

  // Yeni parsel: izinli tür kutuları (bir kez)
  const kutular = $("npTurler");
  if (!kutular.dataset.hazir) {
    kutular.innerHTML = d.turler.filter(t => t.yerli).map(t => `
      <label class="check-pill"><input type="checkbox" name="npTur" value="${t.id}" ${["karacam", "boylu_ardic"].includes(t.id) ? "checked" : ""} />
      <span>${esc(t.ad)}</span></label>`).join("");
    kutular.dataset.hazir = "1";
  }

  // Doğrulama: yalnızca kendi ağaçlandırma parselleri
  const dgSecili = $("dgParsel").value;
  const kendi = d.parseller.filter(p => benimMi(p) && !p.step);
  $("dgParsel").innerHTML = kendi.length
    ? kendi.map(p => `<option value="${p.id}" ${p.id === dgSecili ? "selected" : ""}>${p.id} · ${esc(p.ad)} (son NDVI ${sayi(p.ndvi, 2)})</option>`).join("")
    : `<option value="">Kurumunuza ait ağaçlandırma parseli yok</option>`;
  const csvSecili = $("csvParsel").value;
  const kendiTum = d.parseller.filter(benimMi);
  $("csvParsel").innerHTML = kendiTum.length
    ? kendiTum.map(p => `<option value="${p.id}" ${p.id === csvSecili ? "selected" : ""}>${p.id} · ${esc(p.ad)}</option>`).join("")
    : `<option value="">Kurumunuza ait parsel yok</option>`;

  // Tür grafiği
  $("turGrafigi").innerHTML = d.turler.map(t => `
    <div class="tur-satir">
      <div class="tur-ust"><span class="${t.yerli ? "" : "tur-veto"}">${esc(t.ad)}${t.yerli ? "" : (t.istilaci ? " (istilacı)" : " (egzotik)")}</span>
        <span class="mono">%${Math.round(t.yasama5.normal * 100)} · +2°C %${Math.round(t.yasama5.kurak * 100)}</span></div>
      <div class="tur-cubuk"><div style="width:${t.yasama5.normal * 100}%;background:${t.yerli ? "#34d399" : "#9ca3af"}"></div></div>
      <div class="tur-cubuk ince"><div style="width:${t.yasama5.kurak * 100}%;background:${t.yerli ? "#f59e0b" : "#ef4444"}"></div></div>
    </div>`).join("") + `<div class="muted" style="font-size:10px;margin-top:6px;">Üst çubuk: normal yıl · alt çubuk: kurak +2°C · rakım kuşakları veto motorunda denetlenir</div>`;

  // Ağaç tablosu
  $("agacTablosu").innerHTML = `
    <thead><tr><th>Kod</th><th>Ağaç</th><th>Parsel</th><th>Sahiplenme</th><th>Durum</th><th></th></tr></thead>
    <tbody>${d.agaclar.map(a => {
      const yetkili = d.parseller.some(p => p.id === a.parsel_id && benimMi(p));
      return `<tr>
        <td class="mono"><a class="view-link" href="/a/${esc(a.kod)}" target="_blank" rel="noopener">${esc(a.kod)}</a></td>
        <td><strong>${esc(a.isim)}</strong><div class="muted" style="font-size:10.5px;">${esc(a.tur.ad)}</div></td>
        <td style="font-size:11.5px;">${esc(a.parsel.ad)}</td>
        <td style="font-size:11.5px;">${tarih(a.olusturma)}${a.dikim_tarihi ? `<div class="muted">dikim ${tarih(a.dikim_tarihi)}</div>` : ""}</td>
        <td>${yetkili
          ? `<select class="select durum-sec" data-kod="${esc(a.kod)}">${DURUMLAR.map(s => `<option ${s === a.durum ? "selected" : ""}>${s}</option>`).join("")}</select>`
          : `<span class="muted">${esc(a.durum)}</span>`}</td>
        <td>${yetkili ? `<button class="btn btn-secondary btn-sm" data-durum-kaydet="${esc(a.kod)}">Kaydet</button>` : `<span class="muted" style="font-size:10.5px;">${esc(kurumAdi(a.parsel.kurum_id))}</span>`}</td>
      </tr>`;
    }).join("")}</tbody>`;

  // Günlük + zincir
  const z = veri.zincir;
  const zr = $("zincirRozeti");
  zr.className = `sinif-badge ${z.gecerli ? "sinif-stabil" : "sinif-kritik"}`;
  zr.textContent = z.gecerli ? `Zincir doğrulandı ✓ · ${z.kayit_sayisi} kayıt` : `Zincir bozuk: ${z.bozuk_kayit}`;
  $("gunluk").innerHTML = veri.gunluk.map(g => `
    <div class="audit-item">
      <span class="audit-dot" style="background:${g.tip === "sayim" ? "#f59e0b" : g.tip === "durum" ? "#38bdf8" : "var(--accent)"}"></span>
      <div style="flex:1;">
        <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;">
          <strong>${esc(DOGRULAMA_TIPI[g.tip] || g.tip)} · ${esc(g.hedef_id)} — <span style="color:#6ee7b7;">${esc(kurumAdi(g.kurum_id))}</span></strong>
          <span class="mono muted" style="font-size:11px;">${tarih(g.zaman)} · ${esc(formatDeger(g))}</span>
        </div>
        <div class="soft" style="font-size:11.5px;margin-top:2px;">${esc(g.not)}</div>
        <div class="mono muted" style="font-size:10px;margin-top:2px;" title="önceki: ${esc(g.onceki_ozet)}">${esc(g.id)} · özet ${esc(g.ozet.slice(0, 16))}… ← ${esc(g.onceki_ozet.slice(0, 8))}… · ${esc(g.kaynak)}</div>
      </div>
    </div>`).join("");
}

function formatDeger(g) {
  if (g.tip === "ndvi" || g.tip === "ndvi_seri") return `NDVI ${sayi(g.deger, 2)}`;
  if (g.tip === "sayim") return `yaşayan %${g.deger}`;
  if (g.tip === "parsel_onay") return `kota ${sayi(g.deger)}`;
  return String(g.deger);
}

/* ---------------- Olaylar ---------------- */
async function islem(fn, basariMesaji) {
  try {
    const sonuc = await fn();
    await yenile();
    if (basariMesaji) bildir(typeof basariMesaji === "function" ? basariMesaji(sonuc) : basariMesaji, "basari");
    return sonuc;
  } catch (hata) {
    if (hata.durum === 401) {
      oturum.sil();
      veri.kurum = null;
      bildir("Oturum süresi doldu; yeniden giriş yapın.", "hata");
      return girisEkraniGoster();
    }
    bildir(hata.message, "hata");
  }
}

function olaylariBagla() {
  $("girisKurum").addEventListener("change", demoKodunuGoster);
  $("btnDemoDoldur").addEventListener("click", () => { $("girisKod").value = $("demoKod").textContent; $("girisKod").focus(); });
  $("girisFormu").addEventListener("submit", async e => {
    e.preventDefault();
    try {
      const s = await api.post("/api/kurum/giris", { kurum_id: $("girisKurum").value, erisim_kodu: $("girisKod").value });
      oturum.kaydet(s.belirtec);
      veri.kurum = s.kurum;
      $("girisKod").value = "";
      await panelGoster();
      bildir(`${s.kurum.ad} olarak giriş yapıldı.`, "basari");
    } catch (hata) {
      bildir(hata.message, "hata");
    }
  });

  $("btnCikis").addEventListener("click", () => {
    oturum.sil();
    veri.kurum = null;
    girisEkraniGoster();
  });

  $("yilKaydirici").addEventListener("input", e => { ui.yil = Number(e.target.value); if (veri.kurum) ciz(); });
  document.querySelectorAll(".climate-btn").forEach(b => b.addEventListener("click", () => {
    ui.senaryo = b.dataset.senaryo;
    document.querySelectorAll(".climate-btn").forEach(x =>
      x.className = `climate-btn ${x === b ? (ui.senaryo === "kurak" ? "active-drought" : "active-normal") : ""}`);
    if (veri.kurum) ciz();
  }));
  $("yalnizKendi").addEventListener("change", ciz);

  $("parselFormu").addEventListener("submit", e => {
    e.preventDefault();
    const govde = {
      ad: $("npAd").value.trim(), il: $("npIl").value, ilce: $("npIlce").value.trim(), tip: $("npTip").value,
      egim: Number($("npEgim").value), K: Number($("npK").value), rakim: Number($("npRakim").value),
      kota: Number($("npKota").value), lat: Number($("npLat").value), lng: Number($("npLng").value),
      alan_ha: Number($("npAlan").value), toprak: $("npToprak").value.trim(),
      izinli_turler: [...document.querySelectorAll('input[name="npTur"]:checked')].map(c => c.value)
    };
    islem(() => api.post("/api/kurum/parseller", govde), p => {
      e.target.reset();
      return `${p.id} · ${p.ad} yayınlandı: bugün ${sayi(p.bugun.A, 1)} t/ha/yıl (${p.bugun.sinif_ad}).`;
    });
  });

  $("dogrulamaFormu").addEventListener("submit", e => {
    e.preventDefault();
    if (!$("dgParsel").value) return bildir("Kurumunuza ait ağaçlandırma parseli yok.", "hata");
    const govde = {
      parsel_id: $("dgParsel").value, ndvi: Number($("dgNdvi").value),
      yasayan_oran: Number($("dgOran").value), kaynak: $("dgKaynak").value, not: $("dgNot").value.trim()
    };
    islem(() => api.post("/api/kurum/dogrulama", govde), s => {
      $("dgNot").value = "";
      return `${s.parsel.id} doğrulaması zincire eklendi; yeni risk ${sayi(s.parsel.bugun.A, 1)} t/ha/yıl.`;
    });
  });

  $("csvDosya").addEventListener("change", async e => {
    const dosya = e.target.files[0];
    if (!dosya) return;
    if (dosya.size > 300_000) return bildir("CSV en fazla 300 KB olabilir.", "hata");
    $("csvMetin").value = await dosya.text();
  });
  $("csvFormu").addEventListener("submit", e => {
    e.preventDefault();
    const csv = $("csvMetin").value.trim();
    if (!$("csvParsel").value) return bildir("Kurumunuza ait parsel yok.", "hata");
    if (!csv) return bildir("Bir CSV dosyası seçin ya da içeriği yapıştırın.", "hata");
    islem(() => api.post("/api/kurum/ndvi-ice-aktar", { parsel_id: $("csvParsel").value, csv }), s => {
      $("csvMetin").value = "";
      $("csvDosya").value = "";
      const a = s.aktarilan;
      return `${s.parsel.id}: ${a.length} aylık NDVI aktarıldı (${a[0].ay} – ${a[a.length - 1].ay}); güncel NDVI ${sayi(s.parsel.ndvi, 2)}, risk ${sayi(s.parsel.bugun.A, 1)} t/ha/yıl.`;
    });
  });

  $("agacTablosu").addEventListener("click", e => {
    const b = e.target.closest("[data-durum-kaydet]");
    if (!b) return;
    const kod = b.dataset.durumKaydet;
    const durum = document.querySelector(`.durum-sec[data-kod="${CSS.escape(kod)}"]`).value;
    islem(() => api.post(`/api/kurum/agaclar/${encodeURIComponent(kod)}/durum`, { durum }), `${kod} durumu “${durum}” olarak kaydedildi.`);
  });

  $("btnSifirla").addEventListener("click", () => {
    if (!confirm("Tüm demo verisi (eklenen parseller, ağaçlar, doğrulamalar) başlangıç durumuna dönecek. Devam edilsin mi?")) return;
    islem(() => api.post("/api/kurum/demo-sifirla"), "Demo verisi başlangıç durumuna (pilot havza + 81 il ön taraması) sıfırlandı.");
  });
}

async function baslat() {
  olaylariBagla();
  try {
    if (oturum.al()) {
      veri.kurum = await api.get("/api/kurum/ben");
      return await panelGoster();
    }
  } catch {
    oturum.sil();
  }
  try {
    await girisEkraniGoster();
  } catch (hata) {
    bildir(`Sunucuya ulaşılamadı: ${hata.message}`, "hata");
  }
}

baslat();

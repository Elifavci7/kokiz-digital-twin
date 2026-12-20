/* Gerçek konum haritası: parseller ve isimli ağaçlar OpenStreetMap altlığında.
   MapLibre GL ilk açılışta CDN'den yüklenir; 3B ikizle aynı yıl/senaryo
   durumunu kullanır. Parsel ayak izi, alanı kadar kare olarak yaklaşıktır
   (gerçek kurulumda PostGIS'teki sınır geometrisi gelir). */
import { esc, sayi, sinifRengi } from "/shared/format.js";
import { bildir } from "/shared/client.js";
import { agacKonumuSec, cizimEkle, ilSec, noktadakiParsel, parselBul, parselKutusu, parselRiski, parselSec,
  sahneParselleri, store, ui } from "../state.js";

const MAPLIBRE = "https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl";
let harita = null;
let yukleniyor = null;
let etiketler = [];
let sonSecili = null;
let sonHavza = null;
let fidanIsareti = null;   // haritada seçilen fidan yeri (sürüklenebilir)
let sonVurgulanan = null;  // son eklenen ağaca bir kez uçmak için
let hazir = false; // katmanlar eklendi mi (isStyleLoaded karo yüklenirken false döner, ona güvenilmez)

function kaynakYukle() {
  if (window.maplibregl) return Promise.resolve();
  yukleniyor ??= new Promise((coz, reddet) => {
    const css = document.createElement("link");
    css.rel = "stylesheet";
    css.href = `${MAPLIBRE}.css`;
    document.head.appendChild(css);
    const js = document.createElement("script");
    js.src = `${MAPLIBRE}.js`;
    js.onload = coz;
    js.onerror = () => { yukleniyor = null; reddet(new Error("Harita kütüphanesi yüklenemedi (internet bağlantısı gerekir).")); };
    document.head.appendChild(js);
  });
  return yukleniyor;
}

function parselKaresi(p) {
  const k = parselKutusu(p);
  return [[[k.lng0, k.lat0], [k.lng1, k.lat0], [k.lng1, k.lat1], [k.lng0, k.lat1], [k.lng0, k.lat0]]];
}

const uzaklikKm = (a, b) => {
  const dy = (a.lat - b.lat) * 111.32, dx = (a.lng - b.lng) * 111.32 * Math.cos(a.lat * Math.PI / 180);
  return Math.hypot(dx, dy);
};

/** Harita tıklaması: alanın içine tıklanırsa fidan yeri seçilir. */
function haritaTiklandi(e) {
  const katmanlar = ["agac-nokta", "il-daire", "parsel-nokta"].filter(k => harita.getLayer(k));
  const ustte = harita.queryRenderedFeatures(e.point, { layers: katmanlar });
  if (ustte.some(f => f.layer.id === "agac-nokta")) return;      // ağaç açılır kutusu
  const { lat, lng } = e.lngLat;
  const p = noktadakiParsel(lat, lng);
  if (p) {
    if (p.step) {
      parselSec(p.id);
      return bildir(`${p.ad} doğal bozkırdır; ekolojik veto nedeniyle buraya ağaç dikilmez. Erozyonlu bir alan seç.`, "hata");
    }
    agacKonumuSec(p.id, lat, lng);
    konumaUc();   // seçilen noktaya yönlendir
    return bildir(`Fidan yeri seçildi: ${p.id} · ${p.ad}. Adresi haritanın altında.`, "basari");
  }
  if (ustte.some(f => f.layer.id === "il-daire")) return;        // il seçimi kendi olayında
  const nokta = ustte.find(f => f.layer.id === "parsel-nokta");
  if (nokta) {                                                    // uzaktan alan noktası: alana yaklaş
    const q = parselBul(nokta.properties.id);
    parselSec(q.id);
    harita.flyTo({ center: [q.lng, q.lat], zoom: 15, duration: 1200 });
    return bildir(`${q.ad} seçildi. Fidanın yerini belirlemek için karenin içine tıkla.`, "bilgi");
  }
  if (harita.getZoom() < 8) return;                               // Türkiye ölçeğinde boş tıklama
  const yakin = store.parseller.filter(x => !x.step)
    .map(x => ({ x, km: uzaklikKm({ lat, lng }, x) })).sort((a, b) => a.km - b.km)[0];
  bildir(`Bu nokta onaylı bir ağaçlandırma alanının içinde değil, buraya ağaç eklenemez.` +
    (yakin ? ` En yakın alan: ${yakin.x.ad} (${sayi(yakin.km, 1)} km) — renkli karenin içine tıkla.` : ""), "hata");
}

function pinOgesi() {
  const el = document.createElement("div");
  el.className = "fidan-pin";
  el.title = "Fidan yeri · sürükleyerek değiştirebilirsin";
  el.innerHTML = `<svg viewBox="0 0 26 34" width="26" height="34" aria-hidden="true">
    <path d="M13 33C13 33 2 20.5 2 12.5a11 11 0 0 1 22 0C24 20.5 13 33 13 33z" fill="#34d399" stroke="#052e1c" stroke-width="2"/>
    <path d="M13 18v-6m0 0c0-3 2.5-4.5 5-4.5 0 3-2.5 4.5-5 4.5zm0 0c0-3-2.5-4.5-5-4.5 0 3 2.5 4.5 5 4.5z" fill="#052e1c"/></svg>`;
  return el;
}

/** Seçilen fidan yerini işaretle (ui.agacKonumu ile eşzamanlı). */
function isaretiGuncelle() {
  const k = ui.agacKonumu;
  if (!k) { fidanIsareti?.remove(); fidanIsareti = null; return; }
  if (!fidanIsareti) {
    fidanIsareti = new window.maplibregl.Marker({ element: pinOgesi(), anchor: "bottom", draggable: true });
    fidanIsareti.on("dragend", () => {
      const { lat, lng } = fidanIsareti.getLngLat();
      const p = noktadakiParsel(lat, lng);
      if (p && p.id === ui.agacKonumu?.parsel_id) {
        agacKonumuSec(p.id, lat, lng);
      } else {
        fidanIsareti.setLngLat([ui.agacKonumu.lng, ui.agacKonumu.lat]);
        bildir("Fidan yeri seçili alanın dışına taşınamaz.", "hata");
      }
    });
  }
  fidanIsareti.setLngLat([k.lng, k.lat]).addTo(harita);
}

function parselGeoJSON() {
  return {
    type: "FeatureCollection",
    features: store.parseller.map(p => {
      const r = parselRiski(p);
      return {
        type: "Feature",
        id: Number(p.id.slice(1)) || 0,
        properties: { id: p.id, renk: p.step ? "#60a5fa" : sinifRengi(r.sinif), secili: p.id === ui.seciliParselId ? 1 : 0 },
        geometry: { type: "Polygon", coordinates: parselKaresi(p) }
      };
    })
  };
}

function parselMerkezGeoJSON() {
  return {
    type: "FeatureCollection",
    features: store.parseller.map(p => ({
      type: "Feature",
      properties: { id: p.id, renk: p.step ? "#60a5fa" : sinifRengi(parselRiski(p).sinif), secili: p.id === ui.seciliParselId ? 1 : 0 },
      geometry: { type: "Point", coordinates: [p.lng, p.lat] }
    }))
  };
}

function ilGeoJSON() {
  return {
    type: "FeatureCollection",
    features: store.iller.filter(i => i.lat != null).map(i => ({
      type: "Feature",
      properties: { ad: i.ad, oncelik: i.oncelik, A: i.A, renk: sinifRengi(i.sinif), sinif_ad: i.sinif_ad, bolge: i.bolge },
      geometry: { type: "Point", coordinates: [i.lng, i.lat] }
    }))
  };
}

function agacGeoJSON() {
  return {
    type: "FeatureCollection",
    features: store.agaclar.filter(a => a.gps).map(a => ({
      type: "Feature",
      properties: { kod: a.kod, isim: a.isim, yeni: a.kod === ui.sonEklenenAgac ? 1 : 0 },
      geometry: { type: "Point", coordinates: [a.gps.lng, a.gps.lat] }
    }))
  };
}

function etiketleriCiz() {
  etiketler.forEach(m => m.remove());
  etiketler = sahneParselleri().map(p => {
    const r = parselRiski(p);
    const el = document.createElement("button");
    el.className = `konum-etiket${p.id === ui.seciliParselId ? " secili" : ""}`;
    el.innerHTML = p.step
      ? `${esc(p.id)} · Bozkır (veto)`
      : `${esc(p.id)} · ${sayi(r.A, 1)} t/ha`;
    el.title = `${p.ad} — ${p.il}/${p.ilce}`;
    el.addEventListener("click", e => { e.stopPropagation(); parselSec(p.id); });
    return new window.maplibregl.Marker({ element: el, anchor: "bottom", offset: [0, -6] })
      .setLngLat([p.lng, p.lat]).addTo(harita);
  });
}

function guncelle() {
  if (!harita || !hazir) return;
  harita.getSource("parseller").setData(parselGeoJSON());
  harita.getSource("agaclar").setData(agacGeoJSON());
  harita.getSource("iller").setData(ilGeoJSON());
  harita.getSource("parsel-merkez").setData(parselMerkezGeoJSON());
  etiketleriCiz();
  isaretiGuncelle();
  // Yeni sahiplenilen ağaç: oraya uç ve kısa bir not göster
  if (ui.sonEklenenAgac && ui.sonEklenenAgac !== sonVurgulanan) {
    const a = store.agaclar.find(x => x.kod === ui.sonEklenenAgac);
    if (a?.gps) {
      sonVurgulanan = a.kod;
      sonSecili = ui.seciliParselId;
      harita.flyTo({ center: [a.gps.lng, a.gps.lat], zoom: Math.max(harita.getZoom(), 15), duration: 1200 });
      new window.maplibregl.Popup({ offset: 12, closeOnClick: true }).setLngLat([a.gps.lng, a.gps.lat])
        .setHTML(`<strong>🌱 ${esc(a.isim)}</strong> buraya eklendi<br><a href="/a/${encodeURIComponent(a.kod)}" target="_blank" rel="noopener">${esc(a.kod)} kartı ↗</a>`)
        .addTo(harita);
    }
  }
  if (sonSecili !== ui.seciliParselId) {
    sonSecili = ui.seciliParselId;
    const p = store.parseller.find(x => x.id === sonSecili);
    const havza = p?.havza || "pilot";
    if (p && havza !== sonHavza) {
      // Yeni il: ildeki tüm alanları birlikte göster
      sonHavza = havza;
      const sinir = new window.maplibregl.LngLatBounds();
      sahneParselleri().forEach(x => sinir.extend([x.lng, x.lat]));
      harita.fitBounds(sinir, { padding: { top: 190, bottom: 60, left: 60, right: 60 }, maxZoom: 11.5, duration: 1600 });
    } else if (p) {
      harita.flyTo({ center: [p.lng, p.lat], zoom: Math.max(harita.getZoom(), 12.5), duration: 1200 });
    }
  }
}

async function kur() {
  const kap = document.getElementById("konumHaritasi");
  try {
    await kaynakYukle();
  } catch (hata) {
    kap.innerHTML = `<div class="bos-durum konum-hata">${esc(hata.message)}</div>`;
    return;
  }
  harita = new window.maplibregl.Map({
    container: kap,
    style: {
      version: 8,
      sources: {
        osm: {
          type: "raster", tileSize: 256,
          tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
          attribution: "© <a href=\"https://www.openstreetmap.org/copyright\">OpenStreetMap</a> katkıcıları"
        },
        topo: {
          type: "raster", tileSize: 256, maxzoom: 17,
          tiles: ["https://a.tile.opentopomap.org/{z}/{x}/{y}.png", "https://b.tile.opentopomap.org/{z}/{x}/{y}.png"],
          attribution: "Topoğrafya: © <a href=\"https://opentopomap.org\">OpenTopoMap</a> (CC-BY-SA)"
        }
      },
      layers: [
        { id: "osm", type: "raster", source: "osm" },
        { id: "topo", type: "raster", source: "topo", layout: { visibility: "none" } }
      ]
    },
    center: [35.2, 39.0],
    zoom: 5,
    attributionControl: { compact: true }
  });
  harita.addControl(new window.maplibregl.NavigationControl({ visualizePitch: true }), "bottom-right");
  harita.addControl(new window.maplibregl.ScaleControl({ unit: "metric" }), "bottom-left");

  // Türkiye ölçeğinde parsel etiketleri gizlenir; il daireleri öne çıkar
  const yakinlikSinifi = () => kap.classList.toggle("uzak", harita.getZoom() < 7.5);
  harita.on("zoom", yakinlikSinifi);

  harita.on("load", () => {
    yakinlikSinifi();
    harita.addSource("parseller", { type: "geojson", data: parselGeoJSON() });
    harita.addSource("agaclar", { type: "geojson", data: agacGeoJSON() });
    harita.addSource("iller", { type: "geojson", data: ilGeoJSON() });
    harita.addSource("parsel-merkez", { type: "geojson", data: parselMerkezGeoJSON() });
    // Türkiye görünümü: il başına öncelik dairesi (risk rengi, öncelik büyüklüğü); yakınlaşınca söner
    harita.addLayer({ id: "il-daire", type: "circle", source: "iller", maxzoom: 8,
      paint: {
        "circle-color": ["get", "renk"],
        "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, ["interpolate", ["linear"], ["get", "oncelik"], 1, 13, 81, 5],
                          8, ["interpolate", ["linear"], ["get", "oncelik"], 1, 22, 81, 9]],
        "circle-opacity": ["interpolate", ["linear"], ["zoom"], 6.5, 0.85, 7.8, 0],
        "circle-stroke-color": "#04110b", "circle-stroke-width": 1.5,
        "circle-stroke-opacity": ["interpolate", ["linear"], ["zoom"], 6.5, 1, 7.8, 0]
      } });
    harita.addLayer({ id: "parsel-dolgu", type: "fill", source: "parseller",
      paint: { "fill-color": ["get", "renk"], "fill-opacity": ["case", ["==", ["get", "secili"], 1], 0.6, 0.38] } });
    harita.addLayer({ id: "parsel-cizgi", type: "line", source: "parseller",
      paint: { "line-color": ["case", ["==", ["get", "secili"], 1], "#ffffff", ["get", "renk"]],
               "line-width": ["case", ["==", ["get", "secili"], 1], 3, 1.5] } });
    harita.addLayer({ id: "parsel-nokta", type: "circle", source: "parsel-merkez", minzoom: 6.5,
      paint: { "circle-color": ["get", "renk"], "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 5, 11, 9, 13, 4],
               "circle-stroke-color": ["case", ["==", ["get", "secili"], 1], "#ffffff", "#04110b"],
               "circle-stroke-width": ["case", ["==", ["get", "secili"], 1], 3, 1.5],
               "circle-opacity": ["interpolate", ["linear"], ["zoom"], 12, 1, 13.5, 0] } });
    harita.addLayer({ id: "agac-nokta", type: "circle", source: "agaclar",
      paint: { "circle-radius": ["case", ["==", ["get", "yeni"], 1], 9, 6],
               "circle-color": ["case", ["==", ["get", "yeni"], 1], "#fde047", "#34d399"],
               "circle-stroke-color": "#052e1c", "circle-stroke-width": 2 } });

    harita.on("click", haritaTiklandi);
    harita.on("click", "il-daire", e => ilSec(e.features[0].properties.ad));
    const ipucu = new window.maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 12 });
    harita.on("mousemove", "il-daire", e => {
      const f = e.features[0].properties;
      ipucu.setLngLat(e.lngLat).setHTML(`<strong>${f.oncelik}. ${esc(f.ad)}</strong><br>${esc(f.bolge)} · ${esc(f.sinif_ad)} · ${sayi(f.A, 1)} t/ha/yıl<br><span style="color:#4b6358">Tıkla: bu ilde ağaç sahiplen</span>`).addTo(harita);
    });
    harita.on("mouseleave", "il-daire", () => ipucu.remove());
    harita.on("click", "agac-nokta", e => {
      const f = e.features[0];
      new window.maplibregl.Popup({ offset: 10 }).setLngLat(f.geometry.coordinates)
        .setHTML(`<strong>${esc(f.properties.isim)}</strong><br><a href="/a/${encodeURIComponent(f.properties.kod)}" target="_blank" rel="noopener">${esc(f.properties.kod)} kartı ↗</a>`)
        .addTo(harita);
    });
    ["parsel-dolgu", "parsel-nokta", "agac-nokta", "il-daire"].forEach(k => {
      harita.on("mouseenter", k, () => { harita.getCanvas().style.cursor = "pointer"; });
      harita.on("mouseleave", k, () => { harita.getCanvas().style.cursor = ""; });
    });

    // Açılış: Türkiye'nin tamamı
    harita.fitBounds([[25.7, 35.8], [44.8, 42.1]], { padding: { top: 150, bottom: 30, left: 20, right: 20 }, duration: 0 });
    // Bağlantıyla belirli bir parsel istendiyse oraya uç; yoksa Türkiye görünümünde kal
    sonSecili = ui.acilisParseli ? null : ui.seciliParselId;
    sonHavza = ui.acilisParseli ? null : (store.parseller.find(x => x.id === ui.seciliParselId)?.havza || "pilot");
    hazir = true;
    guncelle();
    etiketleriCiz();
  });
}

function altlikDegistir(topo) {
  if (!harita) return;
  harita.setLayoutProperty("topo", "visibility", topo ? "visible" : "none");
  harita.setLayoutProperty("osm", "visibility", topo ? "none" : "visible");
}

function gorunumSec(gorunum) {
  const sahne = document.querySelector(".map-stage");
  sahne.classList.toggle("konum-modu", gorunum === "konum");
  document.querySelectorAll(".gorunum-btn").forEach(b => b.classList.toggle("active", b.dataset.gorunum === gorunum));
  if (gorunum === "konum") {
    if (!harita) kur();
    else { harita.resize(); guncelle(); }
  } else {
    window.dispatchEvent(new Event("resize"));
  }
}

/** Seçilen fidan yerine yönlendir: gerekirse gerçek konum görünümüne geçip noktaya yaklaşır. */
export function konumaUc() {
  const k = ui.agacKonumu;
  if (!k) return;
  if (!document.querySelector(".map-stage.konum-modu")) gorunumSec("konum");
  const uc = () => harita?.flyTo({ center: [k.lng, k.lat], zoom: Math.max(harita.getZoom(), 16.5), duration: 1300 });
  hazir ? uc() : setTimeout(uc, 1500);
}

/** Formdaki "Haritada seç": gerçek konum görünümüne geç, seçili alana yaklaş. */
export function haritadaKonumSec() {
  gorunumSec("konum");
  document.querySelector(".map-stage")?.scrollIntoView({ behavior: "smooth", block: "start" });
  const p = parselBul(ui.seciliParselId);
  const uc = () => harita?.flyTo({ center: [p.lng, p.lat], zoom: 15.5, duration: 1200 });
  hazir ? uc() : setTimeout(uc, 1500);
}

export function konumHaritasiniBagla() {
  document.querySelectorAll(".gorunum-btn").forEach(b =>
    b.addEventListener("click", () => gorunumSec(b.dataset.gorunum)));
  document.getElementById("konumHaritasi").insertAdjacentHTML("afterend", `
    <label class="konum-altlik"><input type="checkbox" id="topoAltlik" /> Topoğrafik altlık</label>`);
  document.getElementById("topoAltlik").addEventListener("change", e => altlikDegistir(e.target.checked));
  cizimEkle(() => { if (document.querySelector(".map-stage.konum-modu")) guncelle(); });
}

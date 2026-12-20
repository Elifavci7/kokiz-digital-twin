/* Gerçek konum haritası: parseller ve isimli ağaçlar OpenStreetMap altlığında.
   MapLibre GL ilk açılışta CDN'den yüklenir; 3B ikizle aynı yıl/senaryo
   durumunu kullanır. Parsel ayak izi, alanı kadar kare olarak yaklaşıktır
   (gerçek kurulumda PostGIS'teki sınır geometrisi gelir). */
import { esc, sayi, sinifRengi } from "/shared/format.js";
import { cizimEkle, parselRiski, parselSec, store, ui } from "../state.js";

const MAPLIBRE = "https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl";
let harita = null;
let yukleniyor = null;
let etiketler = [];
let sonSecili = null;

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
  const yari = Math.sqrt(p.alan_ha * 10000) / 2;           // metre
  const dLat = yari / 111320;
  const dLng = yari / (111320 * Math.cos(p.lat * Math.PI / 180));
  return [[
    [p.lng - dLng, p.lat - dLat], [p.lng + dLng, p.lat - dLat],
    [p.lng + dLng, p.lat + dLat], [p.lng - dLng, p.lat + dLat], [p.lng - dLng, p.lat - dLat]
  ]];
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

function agacGeoJSON() {
  return {
    type: "FeatureCollection",
    features: store.agaclar.filter(a => a.gps).map(a => ({
      type: "Feature",
      properties: { kod: a.kod, isim: a.isim },
      geometry: { type: "Point", coordinates: [a.gps.lng, a.gps.lat] }
    }))
  };
}

function etiketleriCiz() {
  etiketler.forEach(m => m.remove());
  etiketler = store.parseller.map(p => {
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
  if (!harita || !harita.isStyleLoaded() || !harita.getSource("parseller")) return;
  harita.getSource("parseller").setData(parselGeoJSON());
  harita.getSource("agaclar").setData(agacGeoJSON());
  etiketleriCiz();
  if (sonSecili !== ui.seciliParselId) {
    sonSecili = ui.seciliParselId;
    const p = store.parseller.find(x => x.id === sonSecili);
    if (p) harita.flyTo({ center: [p.lng, p.lat], zoom: 14.2, duration: 1200 });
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
    center: [30.6, 37.75],
    zoom: 9,
    attributionControl: { compact: true }
  });
  harita.addControl(new window.maplibregl.NavigationControl({ visualizePitch: true }), "bottom-right");
  harita.addControl(new window.maplibregl.ScaleControl({ unit: "metric" }), "bottom-left");

  harita.on("load", () => {
    harita.addSource("parseller", { type: "geojson", data: parselGeoJSON() });
    harita.addSource("agaclar", { type: "geojson", data: agacGeoJSON() });
    harita.addLayer({ id: "parsel-dolgu", type: "fill", source: "parseller",
      paint: { "fill-color": ["get", "renk"], "fill-opacity": ["case", ["==", ["get", "secili"], 1], 0.6, 0.38] } });
    harita.addLayer({ id: "parsel-cizgi", type: "line", source: "parseller",
      paint: { "line-color": ["case", ["==", ["get", "secili"], 1], "#ffffff", ["get", "renk"]],
               "line-width": ["case", ["==", ["get", "secili"], 1], 3, 1.5] } });
    harita.addLayer({ id: "agac-nokta", type: "circle", source: "agaclar",
      paint: { "circle-radius": 6, "circle-color": "#34d399", "circle-stroke-color": "#052e1c", "circle-stroke-width": 2 } });

    harita.on("click", "parsel-dolgu", e => parselSec(e.features[0].properties.id));
    harita.on("click", "agac-nokta", e => {
      const f = e.features[0];
      new window.maplibregl.Popup({ offset: 10 }).setLngLat(f.geometry.coordinates)
        .setHTML(`<strong>${esc(f.properties.isim)}</strong><br><a href="/a/${encodeURIComponent(f.properties.kod)}" target="_blank" rel="noopener">${esc(f.properties.kod)} kartı ↗</a>`)
        .addTo(harita);
    });
    ["parsel-dolgu", "agac-nokta"].forEach(k => {
      harita.on("mouseenter", k, () => { harita.getCanvas().style.cursor = "pointer"; });
      harita.on("mouseleave", k, () => { harita.getCanvas().style.cursor = ""; });
    });

    const sinir = new window.maplibregl.LngLatBounds();
    store.parseller.forEach(p => parselKaresi(p)[0].forEach(k => sinir.extend(k)));
    harita.fitBounds(sinir, { padding: { top: 120, bottom: 150, left: 40, right: 40 }, duration: 0 });
    sonSecili = ui.seciliParselId;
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

export function konumHaritasiniBagla() {
  document.querySelectorAll(".gorunum-btn").forEach(b =>
    b.addEventListener("click", () => gorunumSec(b.dataset.gorunum)));
  document.getElementById("konumHaritasi").insertAdjacentHTML("afterend", `
    <label class="konum-altlik"><input type="checkbox" id="topoAltlik" /> Topoğrafik altlık</label>`);
  document.getElementById("topoAltlik").addEventListener("change", e => altlikDegistir(e.target.checked));
  cizimEkle(() => { if (document.querySelector(".map-stage.konum-modu")) guncelle(); });
}

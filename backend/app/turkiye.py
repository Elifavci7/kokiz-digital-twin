"""Türkiye geneli: 81 il ön taraması, bölge kurumları ve aday parseller.

`app/data/turkiye.json` dosyası `tools/turkiye_taramasi.py` ile gerçek açık
veriden üretilir (Copernicus DEM eğimi, ERA5 yağışı). Bu modül her il için
bir aday ağaçlandırma yamacını RUSLE parametrelerine çevirir:

* R: Renard & Freimund (1994) yıllık yağış ilişkisi, Isparta pilot
  parselinin R değerine (621) kalibre edilir.
* LS: taranan yamacın eğimi (%55 tavanlı), 60 m eğim uzunluğu.
* K: 0,030 (Avrupa LUCAS ortalaması civarı; kurum toprak analiziyle değişir).
* NDVI: yıllık yağıştan kaba tahmin (Sentinel-2 ölçümü gelince değişir).
* P: 0,30 (ağaçlandırma tekniği gereği planlanan teras).

Pilot havza (Isparta, Burdur) elle kalibre edilmiş ayrıntılı parsellerini korur.
"""
import json
from functools import lru_cache
from pathlib import Path

VERI = Path(__file__).resolve().parent / "data" / "turkiye.json"
PILOT_ILLER = ("Isparta", "Burdur")
PILOT_R = 621
# Wischmeier–Smith LS denklemi çok dik yamaçlarda kaybı abartır; model eğimi bu değerle sınırlanır
MODEL_EGIM_TAVANI = 55.0

BOLGELER = ["Marmara", "Ege", "Akdeniz", "İç Anadolu", "Karadeniz", "Doğu Anadolu", "Güneydoğu Anadolu"]

BOLGE_KURUMLARI = [
    ("K5", "Marmara", "Marmara bölge ağaçlandırma birimi"),
    ("K6", "Ege", "Ege bölge ağaçlandırma birimi"),
    ("K7", "Akdeniz", "Akdeniz bölge ağaçlandırma birimi"),
    ("K8", "İç Anadolu", "İç Anadolu bölge ağaçlandırma birimi"),
    ("K9", "Karadeniz", "Karadeniz bölge ağaçlandırma birimi"),
    ("K10", "Doğu Anadolu", "Doğu Anadolu bölge ağaçlandırma birimi"),
    ("K11", "Güneydoğu Anadolu", "Güneydoğu Anadolu bölge ağaçlandırma birimi"),
]

# Bölgenin doğal yayılışına uygun yerli türler (rakım süzgeci ayrıca uygulanır)
BOLGE_TURLERI = {
    "Marmara": ["karacam", "sacli_mese", "kizilcam", "dogu_kayini", "erguvan", "alic"],
    "Ege": ["kizilcam", "karacam", "sacli_mese", "kermes_mesesi", "erguvan", "alic"],
    "Akdeniz": ["kizilcam", "karacam", "sedir", "boylu_ardic", "kermes_mesesi", "erguvan", "alic"],
    "İç Anadolu": ["karacam", "boylu_ardic", "ahlat", "alic", "badem_yerel", "sacli_mese", "saricam"],
    "Karadeniz": ["saricam", "dogu_kayini", "karacam", "sacli_mese", "alic"],
    "Doğu Anadolu": ["saricam", "ahlat", "alic", "boylu_ardic", "palamut_mesesi"],
    "Güneydoğu Anadolu": ["palamut_mesesi", "badem_yerel", "alic", "ahlat"],
}

# Palamut meşesi Doğu Anadolu'nun güney yarısında doğaldır; kuzeydoğunun yüksek, soğuk illerinde değil
PALAMUT_DISI = {"Erzurum", "Kars", "Ardahan", "Ağrı", "Iğdır", "Erzincan"}

YON_ADI = {0: "kuzeyinde", 45: "kuzeydoğusunda", 90: "doğusunda", 135: "güneydoğusunda", 180: "güneyinde",
           225: "güneybatısında", 270: "batısında", 315: "kuzeybatısında"}

# Tek parselli il havzasında aday yamaç ortada; kurumun ekleyeceği yeni parseller köşelere
IL_HAVZA_ADAY = {"u0": 0.32, "v0": 0.30, "u1": 0.66, "v1": 0.68}
IL_HAVZA_BOS_ALANLAR = [
    {"u0": 0.06, "v0": 0.08, "u1": 0.26, "v1": 0.28},
    {"u0": 0.72, "v0": 0.70, "u1": 0.92, "v1": 0.90},
    {"u0": 0.72, "v0": 0.08, "u1": 0.92, "v1": 0.28},
    {"u0": 0.06, "v0": 0.70, "u1": 0.26, "v1": 0.90},
]


@lru_cache(maxsize=1)
def veri() -> dict:
    if not VERI.exists():
        return {"kaynak": {}, "iller": []}
    return json.loads(VERI.read_text(encoding="utf-8"))


def iller() -> list[dict]:
    return veri()["iller"]


def il_bilgisi(ad: str) -> dict | None:
    return next((i for i in iller() if i["ad"] == ad), None)


def _renard_freimund(p_mm: float) -> float:
    if p_mm < 850:
        return 0.04830 * p_mm ** 1.610
    return 587.8 - 1.219 * p_mm + 0.004105 * p_mm ** 2


@lru_cache(maxsize=1)
def _r_katsayisi() -> float:
    isparta = il_bilgisi("Isparta")
    if not isparta:
        return 0.55
    return PILOT_R / _renard_freimund(isparta["yamac"]["yagis_yillik_mm"])


def r_faktoru(yagis_mm: float) -> int:
    return int(round(min(4500, max(250, _renard_freimund(yagis_mm) * _r_katsayisi())), -1))


def ndvi_tahmini(yagis_mm: float) -> float:
    return round(min(0.50, max(0.12, 0.10 + 0.00022 * yagis_mm)), 2)


def izinli_turler(bolge: str, rakim: float, turler: list[dict], il: str = "") -> list[str]:
    tur = {t["id"]: t for t in turler}
    liste = [t for t in BOLGE_TURLERI.get(bolge, []) if t in tur and tur[t]["rakim_min"] <= rakim <= tur[t]["rakim_max"]
             and not (t == "palamut_mesesi" and il in PALAMUT_DISI)]
    for yedek in ("alic", "boylu_ardic", "karacam"):
        if len(liste) >= 2:
            break
        if yedek not in liste and tur[yedek]["rakim_min"] <= rakim <= tur[yedek]["rakim_max"]:
            liste.append(yedek)
    return liste


def bolge_kurumlari() -> list[dict]:
    out = []
    for kid, bolge, ad in BOLGE_KURUMLARI:
        alan = [i["ad"] for i in iller() if i["bolge"] == bolge]
        if alan:
            out.append({"id": kid, "ad": ad, "tur": "OGM birimi", "yetki_alani": alan, "bolge": bolge})
    return out


def kurum_id(bolge: str) -> str:
    return next(k for k, b, _ in BOLGE_KURUMLARI if b == bolge)


def aday_parseller(baslangic_no: int, turler: list[dict]) -> list[dict]:
    out = []
    no = baslangic_no
    for il in iller():
        if il["ad"] in PILOT_ILLER:
            continue
        y = il["yamac"]
        plaka = il["plaka"]
        alan = 6 + (plaka * 13) % 10
        kota = int(round(alan * 700, -2))
        sahiplenilen = int(kota * ((plaka * 37) % 30 + 5) / 100)
        ndvi = ndvi_tahmini(y["yagis_yillik_mm"])
        egim = min(y["egim"], MODEL_EGIM_TAVANI)
        egim_notu = (f"ölçülen eğim %{y['egim']:g}, model %{egim:g} ile sınırlı" if y["egim"] > egim
                     else f"%{y['egim']:g} eğimli yamaç")
        out.append({
            "id": f"P{no}", "ad": f"{il['ad']} öncelikli erozyon yamacı", "il": il["ad"],
            "ilce": "Merkez çevresi", "kurum_id": kurum_id(il["bolge"]), "tip": "Erozyon önleme sahası (aday)",
            "egim": egim, "egim_uzunlugu_m": 60.0, "K": 0.030, "toprak": "Belirtilmedi (varsayılan K)",
            "R": r_faktoru(y["yagis_yillik_mm"]), "P": 0.30, "koruma": "Planlanan teras", "c_sabit": None,
            "rakim": y["rakim"], "lat": y["lat"], "lng": y["lng"], "alan_ha": float(alan),
            "kota": kota, "kalan": kota - sahiplenilen,
            "ndvi": ndvi, "ndvi_hedef": round(min(0.75, ndvi + 0.35), 2),
            "akis": round(min(0.80, 0.40 + egim / 200), 2), "step": False,
            "izinli_turler": izinli_turler(il["bolge"], y["rakim"], turler, il["ad"]),
            "aciklama": (f"{il['ad']} merkezinin {y['uzaklik_km']} km {YON_ADI[y['yon']]}, Copernicus DEM'e göre "
                         f"{egim_notu}; yıllık yağış {y['yagis_yillik_mm']} mm (ERA5 2023–2024). "
                         f"Ön tarama adayıdır, sınırları kurum saha çalışmasıyla kesinleşir."),
            "havza": f"il-{plaka:02d}", "bounds": dict(IL_HAVZA_ADAY),
            "ndvi_seri": [],
            "hava_ornek": {"yagis_30g_mm": y["aralik_yagis_mm"], "tmax_7g": y["aralik_tmax"]},
            "veri_kaynagi": "on_tarama",
        })
        no += 1
    return out


def havza_kimligi(il_adi: str) -> str:
    if il_adi in PILOT_ILLER:
        return "pilot"
    il = il_bilgisi(il_adi)
    return f"il-{il['plaka']:02d}" if il else f"il-{il_adi}"

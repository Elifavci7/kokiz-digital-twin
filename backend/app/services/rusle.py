"""RUSLE toprak kaybı modeli: A = R · K · LS · C · P  (t/ha/yıl)

- R  : yağış erozivitesi (MJ·mm/ha·h·yıl) — ESDAC R haritası + MGM istasyonu
- K  : toprak aşınabilirliği (t·ha·h/ha·MJ·mm) — ESDAC/LUCAS + kurum toprak analizi
- LS : eğim-uzunluk faktörü — Copernicus DEM GLO-30'dan (Wischmeier & Smith 1978)
- C  : örtü faktörü — Sentinel-2 NDVI'dan (van der Knijff vd. 2000)
- P  : koruma önlemi faktörü — teras, seki, kontur dikimi

MVP'de parametreler gömülü örnek veridir; formüller gerçek veriye hazırdır.
"""
from math import atan, exp, sin

SENARYOLAR = ("normal", "kurak")
YILLAR = range(0, 21)

# Risk sınıfları (t/ha/yıl)
SINIFLAR = [
    (30.0, "kritik", "Kritik"),
    (15.0, "yuksek", "Yüksek"),
    (8.0, "orta", "Orta"),
    (0.0, "stabil", "Stabilize"),
]

# 0–100 risk skorunun tavanı: 46 t/ha/yıl ve üzeri = 100
SKOR_TAVAN = 46.0


def ls_faktoru(egim_yuzde: float, uzunluk_m: float) -> float:
    """Wischmeier & Smith (1978) LS faktörü."""
    s = sin(atan(egim_yuzde / 100.0))
    if egim_yuzde >= 5:
        m = 0.5
    elif egim_yuzde >= 3.5:
        m = 0.4
    elif egim_yuzde >= 1:
        m = 0.3
    else:
        m = 0.2
    return (uzunluk_m / 22.13) ** m * (65.41 * s * s + 4.56 * s + 0.065)


def c_faktoru(ndvi: float, alpha: float = 2.0, beta: float = 1.0) -> float:
    """Sentinel-2 NDVI'dan RUSLE C faktörü (van der Knijff yaklaşımı)."""
    ndvi = max(-0.99, min(0.99, ndvi))
    return max(0.001, min(1.0, exp(-alpha * ndvi / (beta - ndvi))))


def sinif(a: float) -> tuple[str, str]:
    for esik, anahtar, ad in SINIFLAR:
        if a >= esik:
            return anahtar, ad
    return "stabil", "Stabilize"


def skor(a: float) -> int:
    return int(round(min(100.0, a / SKOR_TAVAN * 100.0)))


def ndvi_projeksiyon(parsel: dict, yil: int, senaryo: str) -> float:
    """Onaylı dikim programı sürdükçe parsel NDVI'ının hedef örtüye yaklaşması.

    Normal yılda örtü ~5 yıllık zaman sabitiyle kapanır; kurak (+2°C) senaryoda
    hedef örtü 0,10 düşer ve kapanma 8 yıla uzar (yeşillenme gecikir).
    """
    kurak = senaryo == "kurak"
    if parsel["step"]:
        return round(parsel["ndvi"] - (0.04 if kurak else 0.0), 3)
    n0 = parsel["ndvi"] - (0.03 if kurak else 0.0)
    hedef = parsel["ndvi_hedef"] - (0.10 if kurak else 0.0)
    tau = 8.0 if kurak else 5.0
    return n0 + max(0.0, hedef - n0) * (1 - exp(-yil / tau))


def c_projeksiyon(parsel: dict, yil: int, senaryo: str) -> float:
    # Doğal bozkırda NDVI seyrek ot örtüsünü olduğundan kötü gösterir;
    # C saha ölçümünden sabit alınır.
    if parsel.get("c_sabit") is not None:
        return parsel["c_sabit"] * (1.15 if senaryo == "kurak" else 1.0)
    return c_faktoru(ndvi_projeksiyon(parsel, yil, senaryo))


def ls_parsel(parsel: dict) -> float:
    return ls_faktoru(parsel["egim"], parsel["egim_uzunlugu_m"])


def toprak_kaybi(parsel: dict, yil: int = 0, senaryo: str = "normal") -> dict:
    ls = ls_parsel(parsel)
    c = c_projeksiyon(parsel, yil, senaryo)
    a = parsel["R"] * parsel["K"] * ls * c * parsel["P"]
    c0 = c_projeksiyon(parsel, 0, "normal")
    akis = parsel["akis"] * (0.55 + 0.45 * c / c0) + (0.04 if senaryo == "kurak" else 0.0)
    anahtar, ad = sinif(a)
    return {
        "yil": yil,
        "senaryo": senaryo,
        "A": round(a, 1),
        "skor": skor(a),
        "sinif": anahtar,
        "sinif_ad": ad,
        "ndvi": round(ndvi_projeksiyon(parsel, yil, senaryo), 3),
        "C": round(c, 3),
        "akis": round(max(0.05, min(0.95, akis)), 2),
    }


def projeksiyon(parsel: dict) -> dict:
    return {s: [toprak_kaybi(parsel, y, s) for y in YILLAR] for s in SENARYOLAR}


def onlenen_kayip_t_yil(parsel: dict, yil: int = 20, senaryo: str = "normal") -> float:
    """Bugüne göre önlenen yıllık toprak kaybı (t/yıl), parsel alanıyla çarpılmış."""
    a0 = toprak_kaybi(parsel, 0, "normal")["A"]
    a = toprak_kaybi(parsel, yil, senaryo)["A"]
    return max(0.0, a0 - a) * parsel["alan_ha"]

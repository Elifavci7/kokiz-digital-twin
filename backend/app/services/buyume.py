"""Tür büyüme ve yaşama eğrileri + ağaç başına tutulan toprak.

- Boy: Chapman–Richards eğrisi  H(t) = H0 + (Hmax − H0)·(1 − e^(−k·t))^1,5
- Taç yarıçapı ve kök derinliği: doygunluk eğrileri
- Yaşama: ilk 5 yılda türün 5. yıl yaşama oranına iner, sonra yıllık %0,8
  (kurakta %1,8) kayıpla devam eder
- Tutulan toprak: parselin RUSLE ile hesaplanan önlenen kaybı (t/ha) fidan
  yoğunluğuna (kota / alan) bölünür ve yaşama olasılığıyla ağırlıklanır.
  Önlenen kaybın %70'i dikilen fidanlara, %30'u teras ve doğal otlanmaya
  atfedilir (AGAC_PAYI).
"""
from math import exp, pi

from . import rusle

FIDAN_BOYU_M = 0.3
AGAC_PAYI = 0.70


def boy(tur: dict, yil: int, senaryo: str) -> float:
    k = tur["buyume_k"] * (0.75 if senaryo == "kurak" else 1.0)
    return FIDAN_BOYU_M + (tur["boy_max"] - FIDAN_BOYU_M) * (1 - exp(-k * yil)) ** 1.5


def tac_yaricap(tur: dict, yil: int, senaryo: str) -> float:
    k = tur["buyume_k"] * 1.4 * (0.75 if senaryo == "kurak" else 1.0)
    return 0.1 + tur["tac_max"] * (1 - exp(-k * yil)) ** 1.2


def kok_derinlik(tur: dict, yil: int, senaryo: str) -> float:
    k = 0.12 * (0.85 if senaryo == "kurak" else 1.0)
    return 0.25 + tur["kok_max"] * (1 - exp(-k * yil))


def yasama(tur: dict, yil: int, senaryo: str) -> float:
    s5 = tur["yasama5"][senaryo]
    if yil <= 5:
        return 1 - (1 - s5) * (yil / 5) ** 0.6
    return s5 * (0.982 if senaryo == "kurak" else 0.992) ** (yil - 5)


def fidan_yogunlugu(parsel: dict) -> float:
    if parsel["kota"] > 0 and parsel["alan_ha"] > 0:
        return parsel["kota"] / parsel["alan_ha"]
    return 600.0  # fidan/ha, tipik erozyon kontrol dikimi


def toprak_kumulatif_kg(parsel: dict, tur: dict, yil: int, senaryo: str) -> float:
    if parsel["step"]:
        return 0.0
    a0 = rusle.toprak_kaybi(parsel, 0, "normal")["A"]
    yog = fidan_yogunlugu(parsel)
    toplam = 0.0
    for y in range(1, yil + 1):
        onlenen_t_ha = max(0.0, a0 - rusle.toprak_kaybi(parsel, y, senaryo)["A"])
        toplam += onlenen_t_ha * AGAC_PAYI * 1000.0 / yog * yasama(tur, y, senaryo)
    return toplam


def agac_projeksiyon(parsel: dict, tur: dict) -> dict:
    out = {}
    for s in rusle.SENARYOLAR:
        seri = []
        for y in rusle.YILLAR:
            r = tac_yaricap(tur, y, s)
            seri.append({
                "yil": y,
                "boy": round(boy(tur, y, s), 1),
                "kok": round(kok_derinlik(tur, y, s), 1),
                "tac_r": round(r, 2),
                "golge": round(pi * r * r, 1),
                "yasama": round(yasama(tur, y, s) * 100),
                "toprak_kum": round(toprak_kumulatif_kg(parsel, tur, y, s)),
            })
        out[s] = seri
    return out

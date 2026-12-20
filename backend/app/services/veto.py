"""Ekolojik veto motoru: her dikim isteği dört kurala göre denetlenir.

1. Alan doğal bozkır (step) mı?
2. Tür yerli mi (istilacı/egzotik değil mi)?
3. Tür, kurumun bu parsel için onayladığı listede mi?
4. Parsel rakımı türün doğal yayılış kuşağında mı?

Ek olarak parselde kalan fidan kotası kontrol edilir. Engellendiğinde
gerekçeler yazılır ve uygun tür ya da parsel önerilir.
"""
from math import asin, cos, radians, sin, sqrt

from . import rusle


def kontrol(parsel: dict, tur: dict, db: dict) -> dict:
    gerekceler = []

    if parsel["step"]:
        gerekceler.append({
            "kural": "bozkir",
            "mesaj": "Doğal bozkır bozulmuş arazi değil, kendi ekosistemidir. Ağaç dikmek su "
                     "bütçesini bozar, endemik ot ve geven florasını yok eder.",
        })
    if not tur["yerli"]:
        mesaj = tur.get("veto_gerekce") or f"{tur['ad']} yerli bir tür değil."
        gerekceler.append({"kural": "yerli", "mesaj": mesaj})
    if not parsel["step"] and tur["id"] not in parsel["izinli_turler"]:
        kurum = _kurum_ad(db, parsel["kurum_id"])
        gerekceler.append({
            "kural": "liste",
            "mesaj": f"{kurum}, {parsel['ad']} için {tur['ad']} türüne izin vermiyor.",
        })
    if not (tur["rakim_min"] <= parsel["rakim"] <= tur["rakim_max"]):
        gerekceler.append({
            "kural": "rakim",
            "mesaj": f"Parsel rakımı {parsel['rakim']:,} m; {tur['ad']} doğal kuşağı "
                     f"{tur['rakim_min']:,}–{tur['rakim_max']:,} m.".replace(",", "."),
        })
    if not parsel["step"] and parsel["kalan"] <= 0:
        gerekceler.append({"kural": "kota", "mesaj": "Parselin onaylı fidan kotası doldu."})

    izin = not gerekceler
    alternatifler = {"turler": [], "parseller": []}
    if not izin:
        if parsel["step"] or parsel["kalan"] <= 0:
            alternatifler["parseller"] = _alternatif_parseller(db, haric=parsel["id"])
        else:
            alternatifler["turler"] = uygun_turler(parsel, db)
        if not alternatifler["turler"] and not parsel["step"]:
            alternatifler["parseller"] = _alternatif_parseller(db, haric=parsel["id"], tur=tur)

    return {
        "izin": izin,
        "parsel_id": parsel["id"],
        "tur_id": tur["id"],
        "gerekceler": gerekceler,
        "alternatifler": alternatifler,
        "yerel_tohum_onerisi": parsel["step"],
    }


def uygun_turler(parsel: dict, db: dict) -> list[dict]:
    """Parselde dikilebilecek türler, kurak senaryodaki yaşama oranına göre sıralı."""
    turler = [
        t for t in db["turler"]
        if t["yerli"] and t["id"] in parsel["izinli_turler"]
        and t["rakim_min"] <= parsel["rakim"] <= t["rakim_max"]
    ]
    turler.sort(key=lambda t: t["yasama5"]["kurak"], reverse=True)
    return [{"id": t["id"], "ad": t["ad"], "yasama5_kurak": round(t["yasama5"]["kurak"] * 100)} for t in turler]


def _alternatif_parseller(db: dict, haric: str, tur: dict | None = None) -> list[dict]:
    merkez = next((p for p in db["parseller"] if p["id"] == haric), None)
    adaylar = []
    for p in db["parseller"]:
        if p["id"] == haric or p["step"] or p["kalan"] <= 0:
            continue
        if tur is not None and not (
            tur["yerli"] and tur["id"] in p["izinli_turler"]
            and tur["rakim_min"] <= p["rakim"] <= tur["rakim_max"]
        ):
            continue
        risk = rusle.toprak_kaybi(p, 0, "normal")
        adaylar.append({"id": p["id"], "ad": p["ad"], "il": p["il"], "A": risk["A"], "sinif_ad": risk["sinif_ad"],
                        "kalan": p["kalan"], "_uzaklik": _uzaklik_km(merkez, p) if merkez else 0})
    # Türkiye genelinde en yakın 3 uygun parsel, kendi içinde riske göre sıralı
    adaylar.sort(key=lambda x: x["_uzaklik"])
    yakin = sorted(adaylar[:3], key=lambda x: x["A"], reverse=True)
    for x in yakin:
        x["uzaklik_km"] = round(x.pop("_uzaklik"))
    return yakin


def _uzaklik_km(a: dict, b: dict) -> float:
    dlat = radians(b["lat"] - a["lat"])
    dlng = radians(b["lng"] - a["lng"])
    h = sin(dlat / 2) ** 2 + cos(radians(a["lat"])) * cos(radians(b["lat"])) * sin(dlng / 2) ** 2
    return 6371 * 2 * asin(sqrt(h))


def _kurum_ad(db: dict, kurum_id: str) -> str:
    return next((k["ad"] for k in db["kurumlar"] if k["id"] == kurum_id), "Kurum")

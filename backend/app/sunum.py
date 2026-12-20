"""Depodaki kayıtları API yanıtlarına dönüştüren yardımcılar."""
import base64
import json
from datetime import datetime, timedelta, timezone
from math import cos, radians, sqrt

from fastapi import HTTPException

from .services import buyume, rusle

TR_SAAT = timezone(timedelta(hours=3))


def simdi() -> datetime:
    return datetime.now(TR_SAAT)


def bul(liste: list, deger: str, alan: str = "id", ad: str = "Kayıt") -> dict:
    for x in liste:
        if x.get(alan) == deger:
            return x
    raise HTTPException(404, f"{ad} bulunamadı: {deger}")


def kurum_ad(db: dict, kurum_id: str) -> str:
    return next((k["ad"] for k in db["kurumlar"] if k["id"] == kurum_id), "—")


def kurum_genel(k: dict) -> dict:
    return {key: v for key, v in k.items() if key != "erisim_ozet"}


def parsel_gorunumu(p: dict, db: dict, projeksiyonlu: bool = True) -> dict:
    out = dict(p)
    out["LS"] = round(rusle.ls_parsel(p), 1)
    out["kurum_ad"] = kurum_ad(db, p["kurum_id"])
    out["sahiplenilen"] = p["kota"] - p["kalan"]
    out["isimli_agac"] = sum(1 for t in db["agaclar"] if t["parsel_id"] == p["id"])
    out["bugun"] = rusle.toprak_kaybi(p, 0, "normal")
    if projeksiyonlu:
        out["projeksiyon"] = rusle.projeksiyon(p)
    return out


def tur_ozet(tur: dict) -> dict:
    return {k: tur[k] for k in ("id", "ad", "bilimsel_ad", "sekil", "renk")}


def snapshot(t: dict, p: dict, tur: dict) -> str:
    """QR bağlantısının # kısmına gömülen kısa kayıt (sunucuya gitmez)."""
    veri = {
        "k": t["kod"], "i": t["isim"], "ta": tur["ad"], "tb": tur["bilimsel_ad"],
        "pa": p["ad"], "y": f"{p['il']} · {p['ilce']}", "g": [p["lat"], p["lng"], p["rakim"]],
        "d": t.get("dikim_tarihi") or "", "v": t["vesile"], "f": t["kimden"][:30],
        "m": t["kime"][:30], "n": t["not"][:90],
    }
    metin = json.dumps(veri, ensure_ascii=False, separators=(",", ":"))
    return base64.urlsafe_b64encode(metin.encode("utf-8")).rstrip(b"=").decode()


def qr_url(t: dict, p: dict, tur: dict, taban: str) -> str:
    return f"{taban}/a/{t['kod']}#k={snapshot(t, p, tur)}"


def agac_gorunumu(t: dict, db: dict, taban: str | None = None, detayli: bool = False) -> dict:
    p = bul(db["parseller"], t["parsel_id"], ad="Parsel")
    tur = bul(db["turler"], t["tur_id"], ad="Tür")
    out = dict(t)
    out["tur"] = tur_ozet(tur)
    out["parsel"] = {
        k: p[k] for k in ("id", "ad", "il", "ilce", "lat", "lng", "rakim", "tip", "kurum_id", "alan_ha")
    }
    out["parsel"]["kurum_ad"] = kurum_ad(db, p["kurum_id"])
    out["projeksiyon"] = buyume.agac_projeksiyon(p, tur)
    out["parsel_risk"] = rusle.projeksiyon(p)
    if taban is not None:
        out["qr_url"] = qr_url(t, p, tur, taban)
    if detayli:
        out["ndvi_seri"] = p["ndvi_seri"]
        out["dogrulamalar"] = [
            d for d in reversed(db["dogrulamalar"])
            if (d["hedef_tip"] == "agac" and d["hedef_id"] == t["kod"])
            or (d["hedef_tip"] == "parsel" and d["hedef_id"] == p["id"])
        ][:8]
    return out


def kpi(db: dict) -> dict:
    parseller = db["parseller"]
    return {
        "sahiplenilen": sum(p["kota"] - p["kalan"] for p in parseller),
        "kota": sum(p["kota"] for p in parseller),
        "kritik_parsel": sum(1 for p in parseller if rusle.toprak_kaybi(p, 0)["sinif"] == "kritik"),
        "onlenen_20y_t_yil": round(sum(rusle.onlenen_kayip_t_yil(p, 20) for p in parseller)),
        "isimli_agac": len(db["agaclar"]),
        "parsel_sayisi": len(parseller),
    }


def parsel_kutusu(p: dict) -> tuple[float, float, float, float]:
    """Parselin şematik kare ayak izi: alanı kadar, merkez koordinat etrafında.
    (lat_min, lat_max, lng_min, lng_max). Harita (frontend) aynı kareyi çizer."""
    yari_m = sqrt(p["alan_ha"] * 10_000) / 2
    dlat = yari_m / 111_320
    dlng = yari_m / (111_320 * cos(radians(p["lat"])))
    return p["lat"] - dlat, p["lat"] + dlat, p["lng"] - dlng, p["lng"] + dlng


def geojson_ozellik(p: dict, db: dict) -> dict:
    la0, la1, lo0, lo1 = parsel_kutusu(p)
    dlat, dlng = (la1 - la0) / 2, (lo1 - lo0) / 2
    halka = [
        [p["lng"] - dlng, p["lat"] - dlat], [p["lng"] + dlng, p["lat"] - dlat],
        [p["lng"] + dlng, p["lat"] + dlat], [p["lng"] - dlng, p["lat"] + dlat],
        [p["lng"] - dlng, p["lat"] - dlat],
    ]
    risk = rusle.toprak_kaybi(p, 0)
    return {
        "type": "Feature",
        "id": p["id"],
        "geometry": {"type": "Polygon", "coordinates": [[[round(x, 6), round(y, 6)] for x, y in halka]]},
        "properties": {
            "id": p["id"], "ad": p["ad"], "il": p["il"], "ilce": p["ilce"], "tip": p["tip"],
            "kurum": kurum_ad(db, p["kurum_id"]), "egim": p["egim"], "rakim": p["rakim"],
            "A": risk["A"], "sinif": risk["sinif"], "sinif_ad": risk["sinif_ad"],
            "kota": p["kota"], "kalan": p["kalan"], "step": p["step"],
        },
    }


def il_ozetleri(db: dict) -> list[dict]:
    """81 ilin öncelik listesi: ildeki en riskli ağaçlandırma parselinin bugünkü kaybına göre sıralı."""
    from . import turkiye  # döngüsel içe aktarmayı önlemek için
    gruplar: dict[str, list[dict]] = {}
    for p in db["parseller"]:
        gruplar.setdefault(p["il"], []).append(p)
    satirlar = []
    bilinen = {i["ad"]: i for i in turkiye.iller()}
    for ad in sorted(set(bilinen) | set(gruplar)):
        parseller = gruplar.get(ad, [])
        agac_parselleri = [p for p in parseller if not p["step"]]
        riskler = [(rusle.toprak_kaybi(p, 0), p) for p in agac_parselleri]
        en = max(riskler, key=lambda x: x[0]["A"], default=None)
        il = bilinen.get(ad, {})
        satirlar.append({
            "ad": ad, "plaka": il.get("plaka"), "bolge": il.get("bolge", "—"),
            "lat": il.get("lat", parseller[0]["lat"] if parseller else None),
            "lng": il.get("lng", parseller[0]["lng"] if parseller else None),
            "parsel_sayisi": len(parseller),
            "oncelikli_parsel": en[1]["id"] if en else None,
            "A": en[0]["A"] if en else 0.0, "skor": en[0]["skor"] if en else 0,
            "sinif": en[0]["sinif"] if en else "stabil", "sinif_ad": en[0]["sinif_ad"] if en else "Stabilize",
            "kalan": sum(p["kalan"] for p in agac_parselleri),
            "kota": sum(p["kota"] for p in agac_parselleri),
            "pilot": ad in turkiye.PILOT_ILLER,
        })
    satirlar.sort(key=lambda x: x["A"], reverse=True)
    for i, x in enumerate(satirlar, 1):
        x["oncelik"] = i
    return satirlar

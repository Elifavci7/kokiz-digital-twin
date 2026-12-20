"""Herkese açık API: harita, türler, veto, ağaç sahiplenme, yaşam kartı, raporlar."""
import random

from fastapi import APIRouter, HTTPException, Query, Request

from ..config import FIDAN_BAKIM_TL, PLATFORM_TL
from ..deps import depo, taban_adres
from ..schemas import AgacIstegi, VetoIstegi
from .. import turkiye
from ..services import adres as adres_servisi, buyume, defter, hava, kod, rusle, veto
from ..sunum import (parsel_kutusu, kurum_ad, agac_gorunumu, bul, geojson_ozellik, il_ozetleri, kpi, kurum_genel,
                     parsel_gorunumu, simdi)

router = APIRouter(prefix="/api", tags=["genel"])


@router.get("/durum")
def durum(request: Request):
    """Uygulamanın açılışta ihtiyaç duyduğu her şey tek yanıtta."""
    db = depo.oku()
    taban = taban_adres(request)
    return {
        "meta": {
            "fiyat": {"fidan_bakim_tl": FIDAN_BAKIM_TL, "platform_tl": PLATFORM_TL},
            "siniflar": [{"esik": e, "sinif": s, "ad": a} for e, s, a in rusle.SINIFLAR],
            "skor_tavan": rusle.SKOR_TAVAN,
            "sunucu_zamani": simdi().isoformat(timespec="seconds"),
            "turkiye_kaynak": turkiye.veri()["kaynak"],
        },
        "kpi": kpi(db),
        "iller": il_ozetleri(db),
        "kurumlar": [kurum_genel(k) for k in db["kurumlar"]],
        "turler": db["turler"],
        "parseller": [parsel_gorunumu(p, db) for p in db["parseller"]],
        "agaclar": [agac_gorunumu(t, db, taban) for t in reversed(db["agaclar"])],
        "dogrulamalar": list(reversed(db["dogrulamalar"]))[:12],
    }


@router.get("/parseller")
def parseller(bbox: str | None = Query(default=None, description="minLng,minLat,maxLng,maxLat")):
    """Parseller GeoJSON olarak (risk sınıfıyla)."""
    db = depo.oku()
    secili = db["parseller"]
    if bbox:
        try:
            x0, y0, x1, y1 = (float(v) for v in bbox.split(","))
        except ValueError:
            raise HTTPException(422, "bbox biçimi: minBoylam,minEnlem,maxBoylam,maxEnlem")
        secili = [p for p in secili if x0 <= p["lng"] <= x1 and y0 <= p["lat"] <= y1]
    return {"type": "FeatureCollection", "features": [geojson_ozellik(p, db) for p in secili]}


@router.get("/parseller/{parsel_id}")
def parsel(parsel_id: str):
    db = depo.oku()
    return parsel_gorunumu(bul(db["parseller"], parsel_id, ad="Parsel"), db)


@router.get("/parseller/{parsel_id}/risk")
def parsel_risk(parsel_id: str, yil: int = Query(0, ge=0, le=20),
                senaryo: str = Query("normal", pattern="^(normal|kurak)$")):
    db = depo.oku()
    p = bul(db["parseller"], parsel_id, ad="Parsel")
    risk = rusle.toprak_kaybi(p, yil, senaryo)
    return {
        "parsel_id": p["id"], **risk,
        "faktorler": {"R": p["R"], "K": p["K"], "LS": round(rusle.ls_parsel(p), 2), "C": risk["C"], "P": p["P"]},
    }


@router.get("/turler")
def turler():
    return depo.oku()["turler"]


@router.post("/veto/kontrol")
def veto_kontrol(istek: VetoIstegi):
    """Dikim öncesi ekolojik veto + seçilen tür için 20 yıllık önizleme."""
    db = depo.oku()
    p = bul(db["parseller"], istek.parsel_id, ad="Parsel")
    tur = bul(db["turler"], istek.tur_id, ad="Tür")
    sonuc = veto.kontrol(p, tur, db)
    sonuc["onizleme"] = buyume.agac_projeksiyon(p, tur)
    return sonuc


@router.get("/agaclar")
def agaclar(request: Request, q: str = "", parsel_id: str = ""):
    db = depo.oku()
    taban = taban_adres(request)
    q = q.strip().casefold()
    out = []
    for t in reversed(db["agaclar"]):
        if parsel_id and t["parsel_id"] != parsel_id:
            continue
        if q and q not in f"{t['kod']} {t['isim']} {t['parsel_id']} {t['kimden']} {t['kime']}".casefold():
            continue
        out.append(agac_gorunumu(t, db, taban))
    return out


def agac_yeri(p: dict, konum) -> tuple[dict, float, float]:
    """Ağacın GPS'i ve 3B ikizdeki (u, v) yeri.

    Haritada nokta seçildiyse o nokta parselin ayak izi içinde olmalıdır; değilse
    422 döner. Seçilmediyse kurum parsel içinde rastgele bir dikim noktası atar.
    3B ikizdeki yer, noktanın parsel karesindeki göreli konumundan türetilir.
    """
    la0, la1, lo0, lo1 = parsel_kutusu(p)
    if konum is None:
        lat = random.uniform(la0 + (la1 - la0) * 0.1, la1 - (la1 - la0) * 0.1)
        lng = random.uniform(lo0 + (lo1 - lo0) * 0.1, lo1 - (lo1 - lo0) * 0.1)
    else:
        lat, lng = konum.lat, konum.lng
        if not (la0 <= lat <= la1 and lo0 <= lng <= lo1):
            raise HTTPException(422, {
                "hata": f"Seçtiğin nokta {p['id']} · {p['ad']} alanının dışında. "
                        f"Haritada bu alanın karesinin içine tıklayıp tekrar dene.",
                "alanlar": ["konum"]})
    b = p["bounds"]
    # Batı→doğu u ekseni, kuzey→güney v ekseni; kenarlardan %3 içeride kalır
    gx = min(max((lng - lo0) / (lo1 - lo0), 0.0), 1.0)
    gy = min(max((la1 - lat) / (la1 - la0), 0.0), 1.0)
    u = b["u0"] + 0.03 + gx * (b["u1"] - b["u0"] - 0.06)
    v = b["v0"] + 0.03 + gy * (b["v1"] - b["v0"] - 0.06)
    return {"lat": round(lat, 6), "lng": round(lng, 6)}, round(u, 3), round(v, 3)


@router.get("/konum/adres")
def konum_adresi(lat: float = Query(ge=35.5, le=42.5), lng: float = Query(ge=25.5, le=45.0),
                 parsel_id: str = ""):
    """Seçilen noktanın mahalle/köy, ilçe, il bilgisi ve (verildiyse) parselin içinde olup olmadığı."""
    sonuc = {"lat": lat, "lng": lng, "adres": adres_servisi.adres(lat, lng)}
    if parsel_id:
        p = bul(depo.oku()["parseller"], parsel_id, ad="Parsel")
        la0, la1, lo0, lo1 = parsel_kutusu(p)
        sonuc["parsel"] = {"id": p["id"], "ad": p["ad"], "il": p["il"], "ilce": p["ilce"],
                           "icinde": la0 <= lat <= la1 and lo0 <= lng <= lo1}
    return sonuc


@router.post("/agaclar", status_code=201)
def agac_olustur(istek: AgacIstegi, request: Request):
    """İsimli ağaç sahiplen: veto + kota kontrolü, kod üretimi, QR bağlantısı."""
    isim = " ".join(istek.isim.split())
    if not isim:
        raise HTTPException(422, "Ağaca bir ad verin.")
    with depo.yaz() as db:
        p = bul(db["parseller"], istek.parsel_id, ad="Parsel")
        tur = bul(db["turler"], istek.tur_id, ad="Tür")
        sonuc = veto.kontrol(p, tur, db)
        if not sonuc["izin"]:
            raise HTTPException(422, {"hata": sonuc["gerekceler"][0]["mesaj"], "veto": sonuc})

        kodlar = {t["kod"] for t in db["agaclar"]}
        sira = p["kota"] - p["kalan"] + 1
        while kod.agac_kodu(p, sira) in kodlar:
            sira += 1
        gps, u, v = agac_yeri(p, istek.konum)
        zaman = simdi()
        agac = {
            "kod": kod.agac_kodu(p, sira),
            "parsel_id": p["id"], "tur_id": tur["id"], "isim": isim,
            "vesile": istek.vesile, "kimden": istek.kimden.strip(), "kime": istek.kime.strip(),
            "not": istek.not_.strip(),
            "dikim_tarihi": None, "olusturma": zaman.isoformat(timespec="seconds"),
            "durum": "planlandı",
            "gps": gps, "konum_kaynagi": "harita" if istek.konum else "kurum",
            "konum_adresi": " ".join(istek.adres.split()) if istek.konum and istek.adres.strip() else None,
            "u": u, "v": v,
            "ornek": False,
        }
        db["agaclar"].append(agac)
        p["kalan"] -= 1
        siparis = {
            "id": f"S-{len(db['siparisler']) + 1:05d}", "kanal": "B2C",
            "zaman": agac["olusturma"], "tutar": FIDAN_BAKIM_TL + PLATFORM_TL,
            "kurum_payi": FIDAN_BAKIM_TL, "platform_payi": PLATFORM_TL,
            "agac_kodlari": [agac["kod"]], "adet": 1, "parsel_id": p["id"],
            "odeme": "Demo — ödeme alınmadı",
        }
        db["siparisler"].append(siparis)
        gorunum = agac_gorunumu(agac, db, taban_adres(request))
        makbuz = {**siparis, "kurum_ad": kurum_ad(db, p["kurum_id"]), "parsel_ad": p["ad"]}
    return {"kod": gorunum["kod"], "qr_url": gorunum["qr_url"], "agac": gorunum, "siparis": makbuz}


@router.get("/agaclar/{agac_kodu}")
def agac(agac_kodu: str, request: Request):
    db = depo.oku()
    t = bul(db["agaclar"], agac_kodu, alan="kod", ad="Ağaç")
    return agac_gorunumu(t, db, taban_adres(request), detayli=True)


@router.get("/hava")
def parsel_havasi():
    """Parsel başına son 30 gün yağış ve hava tetikleyicili durum."""
    return hava.parsel_havasi(depo.oku()["parseller"])


@router.get("/dogrulama")
def dogrulamalar(limit: int = Query(20, ge=1, le=500), parsel_id: str = ""):
    db = depo.oku()
    kayitlar = list(reversed(db["dogrulamalar"]))
    if parsel_id:
        agac_kodlari = {t["kod"] for t in db["agaclar"] if t["parsel_id"] == parsel_id}
        kayitlar = [d for d in kayitlar if d["hedef_id"] == parsel_id or d["hedef_id"] in agac_kodlari]
    return kayitlar[:limit]


@router.get("/dogrulama/zincir")
def zincir():
    """Doğrulama günlüğünün özet zincirini baştan sona denetler."""
    return defter.dogrula(depo.oku()["dogrulamalar"])


@router.get("/rapor/esg/{firma_id}")
def esg_raporu(firma_id: str, donem: int = Query(default=2026, ge=2020, le=2100)):
    """Firma için yaşama oranı + önlenen toprak kaybı raporu (karbon iddiası içermez)."""
    db = depo.oku()
    firma = bul(db["firmalar"], firma_id, ad="Firma")
    siparisler = [s for s in db["siparisler"]
                  if s.get("firma_id") == firma_id and s["zaman"].startswith(str(donem))]
    satirlar, toplam_adet, toplam_20y_t, yasama_agirlik = [], 0, 0.0, 0.0
    for s in siparisler:
        p = bul(db["parseller"], s["parsel_id"], ad="Parsel")
        turler = [t for t in db["turler"] if t["id"] in p["izinli_turler"]] or db["turler"][:1]
        yasama5 = sum(t["yasama5"]["normal"] for t in turler) / len(turler)
        kg_20y = sum(buyume.toprak_kumulatif_kg(p, t, 20, "normal") for t in turler) / len(turler)
        satirlar.append({
            "siparis_id": s["id"], "parsel_id": p["id"], "parsel_ad": p["ad"], "adet": s["adet"],
            "tur_karisimi": [t["ad"] for t in turler],
            "yasama5_tahmini": round(yasama5 * 100),
            "onlenen_kayip_20y_t": round(kg_20y * s["adet"] / 1000, 1),
        })
        toplam_adet += s["adet"]
        toplam_20y_t += kg_20y * s["adet"] / 1000
        yasama_agirlik += yasama5 * s["adet"]
    parsel_idler = {s["parsel_id"] for s in siparisler}
    return {
        "firma": firma, "donem": donem, "fidan_adedi": toplam_adet,
        "yasama5_tahmini": round(yasama_agirlik / toplam_adet * 100) if toplam_adet else None,
        "onlenen_kayip_20y_t": round(toplam_20y_t, 1),
        "dogrulama_kaydi": sum(1 for d in db["dogrulamalar"] if d["hedef_id"] in parsel_idler),
        "satirlar": satirlar,
        "yontem": "RUSLE (A = R·K·LS·C·P), C faktörü Sentinel-2 NDVI'dan; tahmini değerlerdir.",
        "not": "Bu rapor karbon kredisi ya da karbon iddiası içermez.",
    }

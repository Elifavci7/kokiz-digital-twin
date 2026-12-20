"""Kurum (management) API'si: giriş, parsel ekleme, saha/uydu doğrulaması."""
import hmac

from fastapi import APIRouter, Depends, HTTPException

from .. import seed
from ..auth import aktif_kurum, belirtec_uret
from ..deps import depo
from ..schemas import AgacDurumIstegi, DogrulamaIstegi, GirisIstegi, ParselIstegi
from ..services import defter
from ..sunum import bul, kurum_genel, parsel_gorunumu, simdi

router = APIRouter(prefix="/api/kurum", tags=["kurum"])


@router.post("/giris")
def giris(istek: GirisIstegi):
    db = depo.oku()
    kurum = next((k for k in db["kurumlar"] if k["id"] == istek.kurum_id), None)
    if not kurum or not hmac.compare_digest(seed.erisim_ozeti(istek.erisim_kodu), kurum["erisim_ozet"]):
        raise HTTPException(401, "Kurum ya da erişim kodu hatalı.")
    belirtec, bitis = belirtec_uret(kurum["id"])
    return {"belirtec": belirtec, "bitis": bitis, "kurum": kurum_genel(kurum)}


@router.get("/ben")
def ben(kurum_id: str = Depends(aktif_kurum)):
    db = depo.oku()
    return kurum_genel(bul(db["kurumlar"], kurum_id, ad="Kurum"))


def _kendi_parseli(db: dict, parsel_id: str, kurum_id: str) -> dict:
    p = bul(db["parseller"], parsel_id, ad="Parsel")
    if p["kurum_id"] != kurum_id:
        raise HTTPException(403, "Bu parsel başka bir kurumun yetkisinde; yalnızca kendi parsellerinizi güncelleyebilirsiniz.")
    return p


@router.post("/parseller", status_code=201)
def parsel_ekle(istek: ParselIstegi, kurum_id: str = Depends(aktif_kurum)):
    with depo.yaz() as db:
        kurum = bul(db["kurumlar"], kurum_id, ad="Kurum")
        if istek.il not in kurum["yetki_alani"]:
            raise HTTPException(403, f"{istek.il} kurumunuzun yetki alanında değil ({', '.join(kurum['yetki_alani'])}).")
        step = istek.tip == "Doğal bozkır (step)"
        gecerli_turler = {t["id"] for t in db["turler"] if t["yerli"]}
        izinli = [] if step else [t for t in dict.fromkeys(istek.izinli_turler) if t in gecerli_turler]
        if not step and not izinli:
            raise HTTPException(422, "En az bir izinli yerel tür seçin.")
        if not step and istek.kota <= 0:
            raise HTTPException(422, "Ağaçlandırma parselinde fidan kotası 0'dan büyük olmalı.")

        no = max(int(p["id"][1:]) for p in db["parseller"] if p["id"][1:].isdigit()) + 1
        varsayilan = seed.TIP_VARSAYILAN[istek.tip]
        ek_sira = max(0, len(db["parseller"]) - len(seed.PARSELLER))
        zaman = simdi()
        p = {
            "id": f"P{no}", "ad": istek.ad.strip(), "il": istek.il.strip(), "ilce": istek.ilce.strip(),
            "kurum_id": kurum_id, "tip": istek.tip,
            "egim": istek.egim, "egim_uzunlugu_m": 80.0 if step else 60.0, "K": istek.K,
            "toprak": istek.toprak.strip() or "Belirtilmedi",
            "R": seed.IL_R_DEGERI.get(istek.il, 600), "P": varsayilan["P"],
            "koruma": varsayilan["koruma"], "c_sabit": 0.06 if step else None,
            "rakim": istek.rakim, "lat": round(istek.lat, 5), "lng": round(istek.lng, 5),
            "alan_ha": istek.alan_ha, "kota": 0 if step else istek.kota, "kalan": 0 if step else istek.kota,
            "ndvi": varsayilan["ndvi"], "ndvi_hedef": varsayilan["ndvi_hedef"], "akis": varsayilan["akis"],
            "step": step, "izinli_turler": izinli,
            "aciklama": f"{kurum['ad']} tarafından {zaman:%d.%m.%Y} tarihinde öncelikli parsel olarak eklendi."
                        + (" Ağaçlandırma yasak; koruma alanı." if step else ""),
            "bounds": seed.YENI_PARSEL_ALANLARI[ek_sira % len(seed.YENI_PARSEL_ALANLARI)],
            "ndvi_seri": [{"ay": f"{zaman:%Y-%m}", "ndvi": varsayilan["ndvi"]}],
            "hava_ornek": {"yagis_30g_mm": 30.0, "tmax_7g": 12.0},
        }
        db["parseller"].append(p)
        defter.ekle(db["dogrulamalar"], {
            "zaman": zaman.isoformat(timespec="seconds"), "kurum_id": kurum_id,
            "hedef_tip": "parsel", "hedef_id": p["id"], "tip": "parsel_onay", "deger": p["kota"],
            "kaynak": "Kurum paneli",
            "not": f"{p['ad']} ({p['tip']}, eğim %{p['egim']:g}) dijital ikizde yayınlandı.",
        })
        return parsel_gorunumu(p, db)


@router.post("/dogrulama", status_code=201)
def dogrulama_ekle(istek: DogrulamaIstegi, kurum_id: str = Depends(aktif_kurum)):
    """Saha sayımı + uydu NDVI ölçümü: parsel ve tüm yaşam kartları güncellenir."""
    with depo.yaz() as db:
        p = _kendi_parseli(db, istek.parsel_id, kurum_id)
        if p["step"]:
            raise HTTPException(422, "Doğal bozkırda fidan sayımı yapılmaz; yalnızca izleme kaydı tutulur.")
        zaman = simdi()
        ay = f"{zaman:%Y-%m}"
        p["ndvi"] = round(istek.ndvi, 3)
        if p["ndvi_seri"] and p["ndvi_seri"][-1]["ay"] == ay:
            p["ndvi_seri"][-1]["ndvi"] = p["ndvi"]
        else:
            p["ndvi_seri"].append({"ay": ay, "ndvi": p["ndvi"]})
        p["ndvi_seri"] = p["ndvi_seri"][-12:]
        ortak = {"zaman": zaman.isoformat(timespec="seconds"), "kurum_id": kurum_id,
                 "hedef_tip": "parsel", "hedef_id": p["id"], "kaynak": istek.kaynak.strip()}
        kayitlar = [
            defter.ekle(db["dogrulamalar"], {**ortak, "tip": "ndvi", "deger": p["ndvi"], "not": istek.not_.strip()}),
            defter.ekle(db["dogrulamalar"], {**ortak, "tip": "sayim", "deger": istek.yasayan_oran,
                                             "not": f"Yaşayan fidan oranı %{istek.yasayan_oran}."}),
        ]
        return {"kayitlar": kayitlar, "parsel": parsel_gorunumu(p, db)}


@router.post("/agaclar/{agac_kodu}/durum")
def agac_durumu(agac_kodu: str, istek: AgacDurumIstegi, kurum_id: str = Depends(aktif_kurum)):
    """Ağacın yaşam döngüsü: planlandı → dikildi → yaşıyor / yenilendi."""
    with depo.yaz() as db:
        t = bul(db["agaclar"], agac_kodu, alan="kod", ad="Ağaç")
        _kendi_parseli(db, t["parsel_id"], kurum_id)
        zaman = simdi()
        t["durum"] = istek.durum
        if istek.durum in ("dikildi", "yenilendi") and not t.get("dikim_tarihi"):
            t["dikim_tarihi"] = f"{zaman:%Y-%m-%d}"
        if istek.durum == "yenilendi":
            t["yenileme_tarihi"] = f"{zaman:%Y-%m-%d}"
        kayit = defter.ekle(db["dogrulamalar"], {
            "zaman": zaman.isoformat(timespec="seconds"), "kurum_id": kurum_id,
            "hedef_tip": "agac", "hedef_id": t["kod"], "tip": "durum", "deger": istek.durum,
            "kaynak": "Kurum saha kaydı",
            "not": istek.not_.strip() or f"{t['isim']} durumu: {istek.durum}.",
        })
        return {"agac": t, "kayit": kayit}


@router.post("/demo-sifirla")
def demo_sifirla(kurum_id: str = Depends(aktif_kurum)):
    depo.sifirla()
    return {"tamam": True, "mesaj": "Demo verisi Isparta–Burdur pilot havzasına sıfırlandı."}

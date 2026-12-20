"""Yalnız eklenen doğrulama günlüğü.

Her kayıt, bir önceki kaydın SHA-256 özetini taşır; bir kayıt sonradan
değiştirilir ya da silinirse zincir doğrulaması bozulur.
"""
import hashlib
import json

BASLANGIC_OZETI = "0" * 64
_OZET_ALANLARI = ("id", "zaman", "kurum_id", "hedef_tip", "hedef_id", "tip", "deger", "kaynak", "not", "onceki_ozet")


def ozet_hesapla(kayit: dict) -> str:
    govde = {k: kayit.get(k) for k in _OZET_ALANLARI}
    metin = json.dumps(govde, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(metin.encode("utf-8")).hexdigest()


def ekle(defter: list, kayit: dict) -> dict:
    """Kaydı zincire ekler (id, onceki_ozet ve ozet alanlarını doldurur)."""
    onceki = defter[-1]["ozet"] if defter else BASLANGIC_OZETI
    kayit = dict(kayit)
    kayit["id"] = f"D-{len(defter) + 1:05d}"
    kayit["onceki_ozet"] = onceki
    kayit["ozet"] = ozet_hesapla(kayit)
    defter.append(kayit)
    return kayit


def dogrula(defter: list) -> dict:
    onceki = BASLANGIC_OZETI
    for i, kayit in enumerate(defter):
        if kayit.get("onceki_ozet") != onceki or ozet_hesapla(kayit) != kayit.get("ozet"):
            return {"gecerli": False, "kayit_sayisi": len(defter), "bozuk_kayit": kayit.get("id", i)}
        onceki = kayit["ozet"]
    return {"gecerli": True, "kayit_sayisi": len(defter), "son_ozet": onceki}

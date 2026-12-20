"""Ağaç kodu: <İL>-<PARSEL>-<SIRA>  örn. ISP-P1-05881

Sıra numarası, parselde sahiplenilen fidanın sırasıdır (kota − kalan).
"""
IL_KODLARI = {
    "Isparta": "ISP",
    "Burdur": "BRD",
    "Antalya": "ANT",
    "Afyonkarahisar": "AFY",
    "Denizli": "DNZ",
    "Konya": "KON",
    "Muğla": "MUG",
}

_TR = str.maketrans("ÇĞİÖŞÜçğıöşü", "CGIOSUcgiosu")


def il_kodu(il: str) -> str:
    if il in IL_KODLARI:
        return IL_KODLARI[il]
    harfler = [c for c in il.translate(_TR).upper() if c.isalpha()]
    return "".join(harfler[:3]).ljust(3, "X")


def agac_kodu(parsel: dict, sira: int) -> str:
    return f"{il_kodu(parsel['il'])}-{parsel['id']}-{sira:05d}"

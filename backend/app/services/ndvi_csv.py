"""Uydu NDVI zaman serisini CSV'den içe aktarma.

Desteklenen biçimler:

* Basit: `ay,ndvi` ya da `tarih;ndvi` (ondalık virgül kabul edilir).
* Copernicus Browser / Sentinel Hub "Statistical API" dışa aktarımı:
  `interval_from, ..., C0/mean, ..., C0/median` sütunları.
* Google Earth Engine dışa aktarımı: `system:time_start` / `date` ve `NDVI`.

Günlük ya da sahne bazlı değerler aylık medyana indirgenir. -1..1 dışı,
boş ya da `NaN` değerler atlanır.
"""
import csv
import io
import re
import statistics
from datetime import datetime, timezone

_TARIH_ADLARI = ("ay", "month", "tarih", "date", "interval_from", "system:time_start", "time", "zaman")
_NDVI_ADLARI = ("ndvi", "c0/median", "median", "c0/mean", "mean", "deger", "değer", "value")


class CsvHatasi(ValueError):
    pass


def _sutun(basliklar: list[str], adaylar: tuple[str, ...]) -> int | None:
    kucuk = [b.strip().lower() for b in basliklar]
    for aday in adaylar:
        for i, b in enumerate(kucuk):
            if b == aday:
                return i
    for aday in adaylar:
        for i, b in enumerate(kucuk):
            if aday in b:
                return i
    return None


def _ay(deger: str) -> str | None:
    deger = deger.strip().strip('"')
    if re.fullmatch(r"\d{12,13}", deger):  # Earth Engine: milisaniye
        return datetime.fromtimestamp(int(deger) / 1000, tz=timezone.utc).strftime("%Y-%m")
    m = re.match(r"(\d{4})[-/.](\d{1,2})", deger)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}"
    m = re.match(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})", deger)  # 15.03.2026
    if m:
        return f"{int(m.group(3)):04d}-{int(m.group(2)):02d}"
    return None


def _sayi(deger: str, ondalik_virgul: bool) -> float | None:
    deger = deger.strip().strip('"')
    if ondalik_virgul:
        deger = deger.replace(",", ".")
    try:
        x = float(deger)
    except ValueError:
        return None
    if x != x or not -1 <= x <= 1:  # NaN ya da aralık dışı
        return None
    return x


def ayristir(metin: str) -> list[dict]:
    """CSV metnini aylık NDVI medyanlarına çevirir: [{"ay": "2026-03", "ndvi": 0.31}, ...]."""
    metin = metin.lstrip("\ufeff").strip()
    if not metin:
        raise CsvHatasi("CSV boş.")
    ilk_satir = metin.splitlines()[0]
    ayirici = ";" if ilk_satir.count(";") > ilk_satir.count(",") else ("\t" if "\t" in ilk_satir else ",")
    satirlar = list(csv.reader(io.StringIO(metin), delimiter=ayirici))
    basliklar = satirlar[0]
    ti, ni = _sutun(basliklar, _TARIH_ADLARI), _sutun(basliklar, _NDVI_ADLARI)
    if ti is None or ni is None or ti == ni:
        raise CsvHatasi("Tarih/ay ve NDVI sütunları bulunamadı. Başlık örneği: ay,ndvi")

    aylik: dict[str, list[float]] = {}
    for satir in satirlar[1:]:
        if len(satir) <= max(ti, ni):
            continue
        ay, x = _ay(satir[ti]), _sayi(satir[ni], ayirici == ";")
        if ay and x is not None:
            aylik.setdefault(ay, []).append(x)
    if not aylik:
        raise CsvHatasi("CSV'de geçerli NDVI değeri bulunamadı (değerler -1 ile 1 arasında olmalı).")
    return [{"ay": ay, "ndvi": round(statistics.median(d), 3)} for ay, d in sorted(aylik.items())]

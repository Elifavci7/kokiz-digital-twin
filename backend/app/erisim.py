"""Kurum erişim kodları ve giriş denemesi sınırı.

İki çalışma modu vardır:

* **Demo modu** (`KOKIZ_DEMO=1`, varsayılan): her kurumun kendine ait,
  herkesçe bilinen bir demo kodu vardır; giriş ekranı bu kodları gösterir ve
  demo verisi sıfırlanabilir. Jüri ve yerel deneme içindir.
* **Üretim modu** (`KOKIZ_DEMO=0`): kodlar `KOKIZ_ERISIM_KODLARI` ortam
  değişkeninden (JSON: {"K1": "...", ...}) okunur. Tanımlı olmayan kurumlar
  için ilk çalıştırmada rastgele kod üretilip sunucudaki
  `data/erisim_kodlari.json` dosyasına yazılır (depoya girmez). Demo kodları
  ve sıfırlama kapalıdır.

Kodlar hiçbir zaman açık metin olarak veritabanına yazılmaz; giriş sırasında
SHA-256 özetleri sabit sürede karşılaştırılır.
"""
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException

from .config import ayarlar

DEMO_KODLARI = {
    "K1": "orman-isparta-26",
    "K2": "vakif-gonullu-26",
    "K3": "belediye-park-26",
    "K4": "universite-orman-26",
    "K5": "marmara-agac-26",
    "K6": "ege-agac-26",
    "K7": "akdeniz-agac-26",
    "K8": "icanadolu-agac-26",
    "K9": "karadeniz-agac-26",
    "K10": "doguanadolu-agac-26",
    "K11": "guneydogu-agac-26",
}

_kodlar_onbellek: dict[str, str] | None = None
_kilit = threading.Lock()


def ozet(kod: str) -> str:
    return hashlib.sha256(f"kokiz:{kod}".encode("utf-8")).hexdigest()


def _uretim_kodlari(kurum_idleri: list[str]) -> dict[str, str]:
    kodlar: dict[str, str] = {}
    ortam = os.getenv("KOKIZ_ERISIM_KODLARI", "").strip()
    if ortam:
        try:
            kodlar.update({str(k): str(v) for k, v in json.loads(ortam).items() if v})
        except (json.JSONDecodeError, AttributeError) as e:
            raise RuntimeError("KOKIZ_ERISIM_KODLARI geçerli bir JSON nesnesi olmalı.") from e

    dosya = ayarlar.veri_dosyasi.parent / "erisim_kodlari.json"
    kayitli = json.loads(dosya.read_text(encoding="utf-8")) if dosya.exists() else {}
    eksik = [k for k in kurum_idleri if k not in kodlar and k not in kayitli]
    if eksik:
        for k in eksik:
            kayitli[k] = secrets.token_urlsafe(12)
        dosya.parent.mkdir(parents=True, exist_ok=True)
        dosya.write_text(json.dumps(kayitli, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[kokiz] Yeni kurum erişim kodları üretildi: {dosya}")
    return {**kayitli, **kodlar}


def beklenen_kod(kurum_id: str, kurum_idleri: list[str]) -> str | None:
    global _kodlar_onbellek
    if ayarlar.demo_modu:
        return DEMO_KODLARI.get(kurum_id)
    with _kilit:
        if _kodlar_onbellek is None or kurum_id not in _kodlar_onbellek:
            _kodlar_onbellek = _uretim_kodlari(kurum_idleri)
    return _kodlar_onbellek.get(kurum_id)


def kod_dogru_mu(kurum_id: str, kod: str, kurum_idleri: list[str]) -> bool:
    beklenen = beklenen_kod(kurum_id, kurum_idleri)
    # Kurum yoksa da aynı işlemi yap: yanıt süresi kurumun varlığını ele vermesin.
    return hmac.compare_digest(ozet(kod), ozet(beklenen or secrets.token_hex(8))) and beklenen is not None


# ---- Giriş denemesi sınırı (bellek içi; tek sunucu süreci için yeterli) ----
AZAMI_HATALI = 5
PENCERE_SN = 10 * 60
_hatalar: dict[str, deque] = defaultdict(deque)


def _temizle(anahtar: str, simdi: float) -> deque:
    q = _hatalar[anahtar]
    while q and simdi - q[0] > PENCERE_SN:
        q.popleft()
    return q


def deneme_kontrol(anahtar: str) -> None:
    q = _temizle(anahtar, time.time())
    if len(q) >= AZAMI_HATALI:
        kalan = int(PENCERE_SN - (time.time() - q[0])) // 60 + 1
        raise HTTPException(429, f"Çok fazla hatalı deneme. Lütfen {kalan} dakika sonra yeniden deneyin.")


def hatali_deneme(anahtar: str) -> None:
    _temizle(anahtar, time.time()).append(time.time())


def basarili_giris(anahtar: str) -> None:
    _hatalar.pop(anahtar, None)


def sinirlari_sifirla() -> None:
    _hatalar.clear()

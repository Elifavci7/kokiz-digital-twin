"""Kurum yetkilendirmesi: imzalı, süreli erişim belirteci (HMAC-SHA256).

Kurum yetkilisi kurum + erişim koduyla giriş yapar; dönen belirteç
`Authorization: Bearer <belirteç>` başlığıyla gönderilir. Kurum yalnızca
kendi parsellerini yönetebilir.
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time

from fastapi import Header, HTTPException

from .config import ayarlar


def _gizli_anahtar() -> bytes:
    # 1) Ortam değişkeni (üretim ve çok örnekli sunucusuz kurulumlar için önerilen)
    ortam = os.getenv("KOKIZ_GIZLI_ANAHTAR")
    if ortam:
        return hashlib.sha256(ortam.encode()).digest()
    # 2) Vercel gibi sunucusuz ortamda her örnek ayrı dosya üretirdi; demo modunda
    #    (erişim kodları zaten herkese açıkken) örnekler arası ortak, projeye bağlı anahtar
    if ayarlar.demo_modu and os.getenv("VERCEL"):
        tohum = os.getenv("VERCEL_PROJECT_ID", "") + os.getenv("VERCEL_PROJECT_PRODUCTION_URL", "")
        return hashlib.sha256(f"kokiz-demo:{tohum}".encode()).digest()
    # 3) Kalıcı dosya (tek sunucu / Docker birimi)
    dosya = ayarlar.veri_dosyasi.parent / ".gizli_anahtar"
    try:
        return dosya.read_bytes()
    except FileNotFoundError:
        dosya.parent.mkdir(parents=True, exist_ok=True)
        anahtar = secrets.token_bytes(32)
        dosya.write_bytes(anahtar)
        return anahtar


_ANAHTAR = _gizli_anahtar()


def _b64(veri: bytes) -> str:
    return base64.urlsafe_b64encode(veri).rstrip(b"=").decode()


def _b64_coz(metin: str) -> bytes:
    return base64.urlsafe_b64decode(metin + "=" * (-len(metin) % 4))


def belirtec_uret(kurum_id: str) -> tuple[str, int]:
    bitis = int(time.time()) + ayarlar.token_suresi_sn
    govde = _b64(json.dumps({"k": kurum_id, "b": bitis}, separators=(",", ":")).encode())
    imza = _b64(hmac.new(_ANAHTAR, govde.encode(), hashlib.sha256).digest())
    return f"{govde}.{imza}", bitis


def belirtec_coz(belirtec: str) -> str | None:
    try:
        govde, imza = belirtec.split(".", 1)
        beklenen = _b64(hmac.new(_ANAHTAR, govde.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(imza, beklenen):
            return None
        veri = json.loads(_b64_coz(govde))
        if veri["b"] < time.time():
            return None
        return veri["k"]
    except (ValueError, KeyError, json.JSONDecodeError):
        return None


def aktif_kurum(authorization: str = Header(default="")) -> str:
    """FastAPI bağımlılığı: geçerli belirteçteki kurum kimliğini döndürür."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Kurum girişi gerekli.")
    kurum_id = belirtec_coz(authorization[7:].strip())
    if not kurum_id:
        raise HTTPException(401, "Oturum geçersiz ya da süresi doldu; yeniden giriş yapın.")
    return kurum_id

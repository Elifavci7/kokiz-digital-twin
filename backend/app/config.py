"""Ortam değişkenleriyle ayarlanabilen uygulama ayarları."""
import os
from dataclasses import dataclass
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]  # depo kökü


def _genel_adres() -> str:
    """QR'ların gösterdiği kalıcı https adresi: elle verilen > Vercel üretim alanı > Render."""
    elle = os.getenv("KOKIZ_GENEL_ADRES", "").strip()
    if elle:
        return elle.rstrip("/")
    vercel = os.getenv("VERCEL_PROJECT_PRODUCTION_URL", "").strip()
    if vercel:
        return f"https://{vercel}".rstrip("/")
    return os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/")


def _veri_dosyasi() -> Path:
    if os.getenv("KOKIZ_VERI_DOSYASI"):
        return Path(os.environ["KOKIZ_VERI_DOSYASI"])
    if os.getenv("VERCEL"):  # sunucusuz: yalnız /tmp yazılabilir
        return Path("/tmp/kokiz/kokiz.json")
    return KOK / "backend" / "data" / "kokiz.json"


@dataclass(frozen=True)
class Ayarlar:
    veri_dosyasi: Path = _veri_dosyasi()
    # QR'ların açacağı herkese açık adres (ör. https://kokiz.example.org).
    # Boşsa isteğin geldiği adres kullanılır; telefonla test için sunucuyu
    # yerel ağ IP'siyle açın (uvicorn --host 0.0.0.0).
    genel_adres: str = _genel_adres()
    canli_hava: bool = os.getenv("KOKIZ_CANLI_HAVA", "1") != "0"
    # Demo modu: kuruma özel herkesçe bilinen demo kodları, veri sıfırlama açık.
    demo_modu: bool = os.getenv("KOKIZ_DEMO", "1") != "0"
    token_suresi_sn: int = int(os.getenv("KOKIZ_TOKEN_SURESI_SN", str(8 * 60 * 60)))
    frontend: Path = KOK / "frontend"
    management: Path = KOK / "management"
    shared: Path = KOK / "shared"


ayarlar = Ayarlar()

# Örnek fiyatlar (demo ödeme almaz)
FIDAN_BAKIM_TL = 180   # fidan + 3 yıl bakım → kuruma
PLATFORM_TL = 35       # platform hizmet bedeli

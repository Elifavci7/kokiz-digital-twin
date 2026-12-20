"""Testler gerçek veri dosyasına dokunmaz: geçici dosya ve çevrimdışı hava kullanılır."""
import os
import sys
import tempfile
from pathlib import Path

_GECICI = Path(tempfile.mkdtemp(prefix="kokiz-test-"))
os.environ["KOKIZ_VERI_DOSYASI"] = str(_GECICI / "kokiz.json")
os.environ["KOKIZ_CANLI_HAVA"] = "0"
os.environ["KOKIZ_CANLI_ADRES"] = "0"
os.environ.pop("KOKIZ_GENEL_ADRES", None)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import erisim  # noqa: E402
from app.deps import depo  # noqa: E402
from app.main import app  # noqa: E402
from app.store import seed_durumu  # noqa: E402


@pytest.fixture
def db():
    return seed_durumu()


@pytest.fixture
def istemci():
    depo.sifirla()
    erisim.sinirlari_sifirla()
    with TestClient(app) as c:
        yield c
    depo.sifirla()


@pytest.fixture
def kurum_basligi(istemci):
    def _al(kurum_id: str = "K1") -> dict:
        r = istemci.post("/api/kurum/giris", json={"kurum_id": kurum_id, "erisim_kodu": erisim.DEMO_KODLARI[kurum_id]})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['belirtec']}"}
    return _al

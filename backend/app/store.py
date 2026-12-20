"""JSON dosya deposu (MVP).

Gerçek dağıtımda bu katman PostgreSQL + PostGIS ile değiştirilir; servisler
yalnızca `depo.oku()` / `depo.yaz()` üzerinden veriye eriştiği için geçiş
tek dosyada kalır.
"""
import copy
import json
import os
import threading
from contextlib import contextmanager
from pathlib import Path

from . import seed, turkiye
from .services import defter


# Veri biçimi değişince artar; eski sürümlü dosya başlangıç verisiyle yeniden kurulur.
SURUM = 2


def veri_imzasi() -> str:
    """Biçim sürümü + Türkiye taramasının üretimi: tarama yenilenince veri yeniden kurulur."""
    k = turkiye.veri()
    alan = sum(len(i.get("alanlar") or []) for i in k["iller"])
    return f"{SURUM}:{k['kaynak'].get('uretim', '-')}:{len(k['iller'])}:{alan}"


def seed_durumu() -> dict:
    turler = copy.deepcopy(seed.TURLER)
    pilot = copy.deepcopy(seed.PARSELLER)
    for p in pilot:
        p["havza"] = "pilot"
    db = {
        "surum": SURUM,
        "imza": veri_imzasi(),
        "kurumlar": copy.deepcopy(seed.KURUMLAR) + turkiye.bolge_kurumlari(),
        "turler": turler,
        "parseller": pilot + turkiye.aday_parseller(len(pilot) + 1, turler),
        "agaclar": copy.deepcopy(seed.AGACLAR),
        "firmalar": copy.deepcopy(seed.FIRMALAR),
        "siparisler": copy.deepcopy(seed.SIPARISLER),
        "dogrulamalar": [],
    }
    for kayit in seed.DOGRULAMALAR:
        defter.ekle(db["dogrulamalar"], kayit)
    return db


class Depo:
    def __init__(self, dosya: Path):
        self.dosya = Path(dosya)
        self._kilit = threading.RLock()
        self._db = self._yukle()

    def _yukle(self) -> dict:
        try:
            with open(self.dosya, encoding="utf-8") as f:
                db = json.load(f)
            if isinstance(db, dict) and db.get("imza") == veri_imzasi() and "parseller" in db:
                return db
        except FileNotFoundError:
            pass
        except (OSError, json.JSONDecodeError) as e:
            print(f"[depo] {self.dosya} okunamadı ({e}); seed verisiyle yeniden oluşturuluyor.")
        db = seed_durumu()
        self._kaydet(db)
        return db

    def _kaydet(self, db: dict) -> None:
        self.dosya.parent.mkdir(parents=True, exist_ok=True)
        gecici = self.dosya.with_suffix(".tmp")
        with open(gecici, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)
        os.replace(gecici, self.dosya)  # atomik değiştirme

    def oku(self) -> dict:
        """Salt okunur anlık görüntü (kopya)."""
        with self._kilit:
            return copy.deepcopy(self._db)

    @contextmanager
    def yaz(self):
        """Kilit altında değişiklik; blok hatasız biterse diske yazılır."""
        with self._kilit:
            calisma = copy.deepcopy(self._db)
            yield calisma
            self._kaydet(calisma)
            self._db = calisma

    def sifirla(self) -> None:
        with self._kilit:
            self._db = seed_durumu()
            self._kaydet(self._db)

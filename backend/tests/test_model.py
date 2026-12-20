"""RUSLE, büyüme, veto ve doğrulama zinciri: şartnamedeki kalibrasyon değerleri."""
import pytest

from app.services import buyume, defter, rusle, veto
from app.services.kod import agac_kodu
from app.sunum import bul, kpi


def test_p1_bugun_ve_besinci_yil(db):
    p1 = bul(db["parseller"], "P1")
    bugun = rusle.toprak_kaybi(p1, 0)
    besinci = rusle.toprak_kaybi(p1, 5)
    assert bugun["A"] == pytest.approx(64.6, abs=0.15)
    assert bugun["sinif"] == "kritik"
    assert besinci["A"] == pytest.approx(19.7, abs=0.15)
    assert besinci["skor"] == 43
    assert besinci["sinif"] == "yuksek"
    assert rusle.ls_parsel(p1) == pytest.approx(18.4, abs=0.1)


def test_p2_en_riskli_parsel(db):
    a = {p["id"]: rusle.toprak_kaybi(p, 0)["A"] for p in _pilot(db)["parseller"]}
    assert a["P2"] == pytest.approx(104.9, abs=0.3)
    assert max(a, key=a.get) == "P2"


def test_kurak_senaryo_daha_kotu(db):
    for p in db["parseller"]:
        if p.get("c_sabit"):
            continue
        for yil in (5, 10, 20):
            assert rusle.toprak_kaybi(p, yil, "kurak")["A"] > rusle.toprak_kaybi(p, yil, "normal")["A"]


def test_bozkir_sabit_kalir(db):
    p5 = bul(db["parseller"], "P5")
    assert rusle.toprak_kaybi(p5, 0)["A"] == rusle.toprak_kaybi(p5, 20)["A"]
    assert rusle.toprak_kaybi(p5, 0)["sinif"] == "stabil"


@pytest.mark.parametrize("a, beklenen", [(30, "kritik"), (29.9, "yuksek"), (15, "yuksek"), (8, "orta"), (7.9, "stabil")])
def test_sinif_sinirlari(a, beklenen):
    assert rusle.sinif(a)[0] == beklenen


def test_skor_ust_siniri():
    assert rusle.skor(500) == 100


def _pilot(db):
    return {**db, "parseller": [p for p in db["parseller"] if p.get("havza") == "pilot"]}


def test_kpi_degerleri(db):
    k = kpi(_pilot(db))
    assert k["sahiplenilen"] == 18451
    assert k["kota"] == 33000
    assert k["kritik_parsel"] == 2
    assert k["onlenen_20y_t_yil"] == pytest.approx(2018, rel=0.01)


def test_umut_bes_yilda_toprak(db):
    p1 = bul(db["parseller"], "P1")
    karacam = bul(db["turler"], "karacam")
    proj = buyume.agac_projeksiyon(p1, karacam)["normal"]
    besinci = next(x for x in proj if x["yil"] == 5) if isinstance(proj, list) else proj[5]
    assert besinci["toprak_kum"] == pytest.approx(128, abs=3)
    assert 60 <= besinci["yasama"] <= 90  # yüzde


def test_buyume_monoton(db):
    p1 = bul(db["parseller"], "P1")
    tur = bul(db["turler"], "sedir")
    boylar = [buyume.boy(tur, y, "normal") for y in range(0, 21)]
    assert boylar == sorted(boylar)
    assert buyume.boy(tur, 20, "kurak") < buyume.boy(tur, 20, "normal")


def _kurallar(sonuc):
    return {g["kural"] for g in sonuc["gerekceler"]}


def test_veto_izinli_yerli_tur(db):
    s = veto.kontrol(bul(db["parseller"], "P1"), bul(db["turler"], "karacam"), db)
    assert s["izin"] is True
    assert s["gerekceler"] == []


def test_veto_okaliptus(db):
    s = veto.kontrol(bul(db["parseller"], "P1"), bul(db["turler"], "okaliptus"), db)
    assert s["izin"] is False
    assert "yerli" in _kurallar(s)
    assert s["alternatifler"]["turler"], "yerli alternatif önerilmeli"


def test_veto_kizilcam_rakim(db):
    s = veto.kontrol(bul(db["parseller"], "P1"), bul(db["turler"], "kizilcam"), db)
    assert s["izin"] is False
    assert {"liste", "rakim"} <= _kurallar(s)


def test_veto_bozkir(db):
    s = veto.kontrol(bul(db["parseller"], "P5"), bul(db["turler"], "karacam"), db)
    assert s["izin"] is False
    assert "bozkir" in _kurallar(s)
    alternatif = [p["id"] for p in s["alternatifler"]["parseller"]]
    assert alternatif and "P5" not in alternatif
    # Türkiye genelinde en yakın uygun parseller önerilir (Davraz'dan yüzlerce km öteye değil)
    assert all(p["uzaklik_km"] < 150 for p in s["alternatifler"]["parseller"])
    assert s["yerel_tohum_onerisi"]


def test_zincir_gecerli_ve_bozulma_yakalanir(db):
    g = db["dogrulamalar"]
    assert defter.dogrula(g)["gecerli"] is True
    yeni = defter.ekle(g, {"zaman": "2026-12-20T10:00:00+03:00", "kurum_id": "K1", "hedef_tip": "parsel",
                            "hedef_id": "P1", "tip": "ndvi", "deger": 0.3, "kaynak": "test", "not": "deneme"})
    assert yeni["onceki_ozet"] == g[-2]["ozet"]
    assert defter.dogrula(g)["gecerli"] is True
    g[1]["deger"] = "değiştirildi"
    assert defter.dogrula(g)["gecerli"] is False


def test_agac_kodu(db):
    p1 = bul(db["parseller"], "P1")
    assert agac_kodu(p1, 5881) == "ISP-P1-05881"


def test_ndvi_csv_copernicus_bicimi():
    from pathlib import Path
    from app.services import ndvi_csv
    metin = (Path(__file__).resolve().parents[2] / "docs" / "ornek-ndvi-copernicus.csv").read_text(encoding="utf-8")
    seri = ndvi_csv.ayristir(metin)
    aylar = [x["ay"] for x in seri]
    # Kasım sahnesi bulutlu (median NaN) olduğu için atlanır
    assert aylar == ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-12"]
    assert seri[0]["ndvi"] == 0.265          # aynı ayın iki sahnesinin medyanı


def test_ndvi_csv_basit_ve_hatali():
    from app.services import ndvi_csv
    assert ndvi_csv.ayristir("ay;ndvi\n2026-01;0,21\n2026-02;0,23\n") == [
        {"ay": "2026-01", "ndvi": 0.21}, {"ay": "2026-02", "ndvi": 0.23}]
    with pytest.raises(ndvi_csv.CsvHatasi):
        ndvi_csv.ayristir("isim,boy\nUmut,1.6\n")
    with pytest.raises(ndvi_csv.CsvHatasi):
        ndvi_csv.ayristir("ay,ndvi\n2026-01,5\n")

"""HTTP uçları: vatandaş akışı, QR kartı ve kurum yetkilendirmesi."""
import base64
import json


def test_saglik_ve_durum(istemci):
    assert istemci.get("/api/saglik").status_code == 200
    d = istemci.get("/api/durum").json()
    assert d["kpi"]["sahiplenilen"] == 18451
    assert len(d["parseller"]) == 6
    p1 = next(p for p in d["parseller"] if p["id"] == "P1")
    assert p1["bugun"]["A"] == 64.6
    assert {a["kod"] for a in d["agaclar"]} == {"ISP-P1-05881", "ISP-P6-00790"}


def test_parsel_geojson_ve_risk(istemci):
    fc = istemci.get("/api/parseller").json()
    assert fc["type"] == "FeatureCollection" and len(fc["features"]) == 6
    r = istemci.get("/api/parseller/P1/risk", params={"yil": 5, "senaryo": "kurak"}).json()
    assert r["senaryo"] == "kurak" and r["A"] > 19.7
    assert istemci.get("/api/parseller/P99").status_code == 404


def test_veto_ucu(istemci):
    r = istemci.post("/api/veto/kontrol", json={"parsel_id": "P5", "tur_id": "karacam"}).json()
    assert r["izin"] is False


def test_sahiplenme_akisi(istemci):
    once = next(p for p in istemci.get("/api/durum").json()["parseller"] if p["id"] == "P1")["kalan"]
    r = istemci.post("/api/agaclar", json={"parsel_id": "P1", "tur_id": "karacam", "isim": "Deneme",
                                           "vesile": "Mezuniyet", "not": "<b>x</b>"})
    assert r.status_code == 201, r.text
    agac = r.json()
    assert agac["kod"] == "ISP-P1-05882"
    assert agac["agac"]["durum"] == "planlandı"
    sonra = next(p for p in istemci.get("/api/durum").json()["parseller"] if p["id"] == "P1")["kalan"]
    assert sonra == once - 1

    # QR adresi kaydı # kısmında taşır (sunucuya gitmez)
    assert "/a/ISP-P1-05882#k=" in agac["qr_url"]
    gomulu = agac["qr_url"].split("#k=", 1)[1]
    kayit = json.loads(base64.urlsafe_b64decode(gomulu + "=" * (-len(gomulu) % 4)))
    assert "Deneme" in json.dumps(kayit, ensure_ascii=False)

    detay = istemci.get("/api/agaclar/ISP-P1-05882").json()
    assert detay["isim"] == "Deneme"
    kart = istemci.get("/a/ISP-P1-05882")
    assert kart.status_code == 200 and "text/html" in kart.headers["content-type"]
    qr = istemci.get("/a/ISP-P1-05882/qr.svg")
    assert qr.status_code == 200 and qr.text.lstrip().startswith(("<?xml", "<svg"))


def test_vetolu_sahiplenme_reddedilir(istemci):
    r = istemci.post("/api/agaclar", json={"parsel_id": "P1", "tur_id": "okaliptus", "isim": "Olmaz"})
    assert r.status_code == 422
    assert r.json()["veto"]["izin"] is False


def test_dogrulama_hatasi_turkce(istemci):
    r = istemci.post("/api/agaclar", json={"parsel_id": "P1", "tur_id": "karacam", "isim": ""})
    assert r.status_code == 422
    assert "kontrol edin" in r.json()["hata"]


def test_kurum_girisi(istemci):
    r = istemci.post("/api/kurum/giris", json={"kurum_id": "K1", "erisim_kodu": "yanlis"})
    assert r.status_code == 401
    assert istemci.get("/api/kurum/ben").status_code == 401
    assert istemci.get("/api/kurum/ben", headers={"Authorization": "Bearer sahte.belirtec"}).status_code == 401


def test_kurum_parsel_ekler(istemci, kurum_basligi):
    h = kurum_basligi("K1")
    govde = {"ad": "Test yamacı", "il": "Isparta", "ilce": "Eğirdir", "tip": "Kritik erozyon yamacı",
             "egim": 35, "K": 0.032, "rakim": 1250, "kota": 4000, "lat": 37.9, "lng": 30.85,
             "izinli_turler": ["karacam", "okaliptus"]}
    r = istemci.post("/api/kurum/parseller", json=govde, headers=h)
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["id"] == "P7"
    assert "okaliptus" not in p["izinli_turler"], "veto edilen tür kurum listesine giremez"
    zincir = istemci.get("/api/dogrulama/zincir").json()
    assert zincir["gecerli"] is True

    r = istemci.post("/api/kurum/parseller", json={**govde, "il": "Ankara", "lat": 39.9, "lng": 32.8}, headers=h)
    assert r.status_code == 403


def test_kurum_yalniz_kendi_parselini_dogrular(istemci, kurum_basligi):
    h = kurum_basligi("K1")
    r = istemci.post("/api/kurum/dogrulama", json={"parsel_id": "P1", "ndvi": 0.31, "yasayan_oran": 82,
                                                   "not": "Saha sayımı"}, headers=h)
    assert r.status_code in (200, 201), r.text
    p1 = istemci.get("/api/parseller/P1").json()
    assert p1["ndvi"] == 0.31
    assert istemci.get("/api/dogrulama/zincir").json()["gecerli"] is True

    r = istemci.post("/api/kurum/dogrulama", json={"parsel_id": "P2", "ndvi": 0.3, "yasayan_oran": 80,
                                                   "not": "yetki testi"}, headers=h)
    assert r.status_code == 403


def test_agac_durumu_ve_sifirlama(istemci, kurum_basligi):
    h = kurum_basligi("K1")
    r = istemci.post("/api/kurum/agaclar/ISP-P1-05881/durum", json={"durum": "yaşıyor"}, headers=h)
    assert r.status_code == 200, r.text
    assert istemci.get("/api/agaclar/ISP-P1-05881").json()["durum"] == "yaşıyor"
    assert istemci.post("/api/kurum/demo-sifirla", headers=h).status_code == 200
    assert istemci.get("/api/agaclar/ISP-P1-05881").json()["durum"] == "dikildi"


def test_esg_raporu(istemci):
    r = istemci.get("/api/rapor/esg/F1")
    assert r.status_code == 200

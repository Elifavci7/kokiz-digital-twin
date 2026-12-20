"""HTTP uçları: vatandaş akışı, QR kartı ve kurum yetkilendirmesi."""
import base64
import json


def test_saglik_ve_durum(istemci):
    assert istemci.get("/api/saglik").status_code == 200
    d = istemci.get("/api/durum").json()
    pilot = [p for p in d["parseller"] if p["havza"] == "pilot"]
    assert sum(p["sahiplenilen"] for p in pilot) == 18451
    assert len(pilot) == 6
    assert len(d["iller"]) == 81 and len(d["parseller"]) >= 6 + 79
    p1 = next(p for p in d["parseller"] if p["id"] == "P1")
    assert p1["bugun"]["A"] == 64.6
    assert {a["kod"] for a in d["agaclar"]} == {"ISP-P1-05881", "ISP-P6-00790"}


def test_parsel_geojson_ve_risk(istemci):
    fc = istemci.get("/api/parseller").json()
    assert fc["type"] == "FeatureCollection" and len(fc["features"]) >= 85  # 6 pilot + il başına ≥1
    kutu = istemci.get("/api/parseller", params={"bbox": "30.1,37.5,31.0,38.0"}).json()
    assert {f["id"] for f in kutu["features"]} >= {"P1", "P2", "P3"}
    r = istemci.get("/api/parseller/P1/risk", params={"yil": 5, "senaryo": "kurak"}).json()
    assert r["senaryo"] == "kurak" and r["A"] > 19.7
    assert istemci.get("/api/parseller/P9999").status_code == 404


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
    assert p["havza"] == "pilot" and int(p["id"][1:]) > 85  # hazır parsellerden sonra numaralanır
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


def test_her_kurumun_kendi_kodu_var(istemci):
    from app import erisim
    assert len(set(erisim.DEMO_KODLARI.values())) == len(erisim.DEMO_KODLARI)
    r = istemci.post("/api/kurum/giris", json={"kurum_id": "K1", "erisim_kodu": erisim.DEMO_KODLARI["K2"]})
    assert r.status_code == 401
    mod = istemci.get("/api/kurum/mod").json()
    assert mod["demo"] is True and mod["demo_kodlari"]["K1"] == erisim.DEMO_KODLARI["K1"]


def test_giris_deneme_siniri(istemci):
    for _ in range(5):
        assert istemci.post("/api/kurum/giris", json={"kurum_id": "K1", "erisim_kodu": "yanlis"}).status_code == 401
    r = istemci.post("/api/kurum/giris", json={"kurum_id": "K1", "erisim_kodu": "yanlis"})
    assert r.status_code == 429 and "dakika" in r.json()["hata"]


def test_uretim_modu(istemci, monkeypatch):
    from app import erisim
    from app.config import ayarlar
    object.__setattr__(ayarlar, "demo_modu", False)
    monkeypatch.setenv("KOKIZ_ERISIM_KODLARI", '{"K1": "gercek-gizli-kod"}')
    monkeypatch.setattr(erisim, "_kodlar_onbellek", None)
    try:
        assert istemci.get("/api/kurum/mod").json() == {"demo": False}
        demo = istemci.post("/api/kurum/giris", json={"kurum_id": "K1", "erisim_kodu": erisim.DEMO_KODLARI["K1"]})
        assert demo.status_code == 401
        r = istemci.post("/api/kurum/giris", json={"kurum_id": "K1", "erisim_kodu": "gercek-gizli-kod"})
        assert r.status_code == 200
        h = {"Authorization": f"Bearer {r.json()['belirtec']}"}
        assert istemci.post("/api/kurum/demo-sifirla", headers=h).status_code == 403
        # Ortamda kodu olmayan kurum için sunucu tarafında rastgele kod üretilir
        assert (ayarlar.veri_dosyasi.parent / "erisim_kodlari.json").exists()
    finally:
        object.__setattr__(ayarlar, "demo_modu", True)


def test_ndvi_csv_ice_aktarma(istemci, kurum_basligi):
    h = kurum_basligi("K1")
    csv = "ay,ndvi\n2026-10,0.27\n2026-11,0.28\n2026-12,0.30\n"
    r = istemci.post("/api/kurum/ndvi-ice-aktar", json={"parsel_id": "P1", "csv": csv}, headers=h)
    assert r.status_code == 201, r.text
    p1 = istemci.get("/api/parseller/P1").json()
    assert p1["ndvi"] == 0.30 and len(p1["ndvi_seri"]) == 12 and p1["ndvi_seri"][-1]["ay"] == "2026-12"
    assert r.json()["kayit"]["tip"] == "ndvi_seri"
    assert istemci.get("/api/dogrulama/zincir").json()["gecerli"] is True
    assert istemci.post("/api/kurum/ndvi-ice-aktar", json={"parsel_id": "P2", "csv": csv}, headers=h).status_code == 403
    bozuk = istemci.post("/api/kurum/ndvi-ice-aktar", json={"parsel_id": "P1", "csv": "a,b\n1,2\n"}, headers=h)
    assert bozuk.status_code == 422 and "sütun" in bozuk.json()["hata"]


def test_sahiplenme_makbuzu(istemci):
    r = istemci.post("/api/agaclar", json={"parsel_id": "P1", "tur_id": "karacam", "isim": "Makbuz"}).json()
    s = r["siparis"]
    assert s["tutar"] == s["kurum_payi"] + s["platform_payi"]
    assert s["kurum_ad"] and s["agac_kodlari"] == [r["kod"]] and "ödeme alınmadı" in s["odeme"]


def test_onbellek_basliklari(istemci):
    assert istemci.get("/js/main.js").headers["cache-control"] == "no-cache"
    assert istemci.get("/api/durum").headers["cache-control"] == "no-store"


def test_turkiye_geneli_sahiplenme_ve_kurum(istemci, kurum_basligi):
    d = istemci.get("/api/durum").json()
    erzurum = next(i for i in d["iller"] if i["ad"] == "Erzurum")
    p = next(x for x in d["parseller"] if x["id"] == erzurum["oncelikli_parsel"])
    assert p["havza"] == "il-25" and p["kurum_id"] == "K10" and p["izinli_turler"]
    r = istemci.post("/api/agaclar", json={"parsel_id": p["id"], "tur_id": p["izinli_turler"][0], "isim": "Palandöken"})
    assert r.status_code == 201, r.text
    assert r.json()["kod"].startswith(f"ERZ-{p['id']}-")

    # Karadeniz bölge kurumu Trabzon'a parsel ekler (il havzasına), Isparta'ya ekleyemez
    h = kurum_basligi("K9")
    govde = {"ad": "Maçka heyelan yamacı", "il": "Trabzon", "ilce": "Maçka", "tip": "Kritik erozyon yamacı",
             "egim": 48, "K": 0.028, "rakim": 900, "kota": 3000, "lat": 40.81, "lng": 39.61,
             "izinli_turler": ["dogu_kayini", "saricam"]}
    yeni = istemci.post("/api/kurum/parseller", json=govde, headers=h)
    assert yeni.status_code == 201, yeni.text
    assert yeni.json()["havza"] == "il-61" and yeni.json()["R"] > 600  # yağışlı Karadeniz
    assert istemci.post("/api/kurum/parseller", json={**govde, "il": "Isparta", "lat": 37.8, "lng": 30.5},
                        headers=h).status_code == 403


def test_site_qr_ve_saglik_adresi(istemci):
    r = istemci.get("/qr/site.svg")
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/svg")
    s = istemci.get("/api/saglik").json()
    assert s["genel_adres"] == "http://testserver" and s["telefondan_acilir"] is True


def test_vercel_ortami_kalici_https_adresi_ve_tmp(monkeypatch):
    from app import config
    monkeypatch.delenv("KOKIZ_GENEL_ADRES", raising=False)
    monkeypatch.delenv("KOKIZ_VERI_DOSYASI", raising=False)
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_PROJECT_PRODUCTION_URL", "kokiz.vercel.app")
    assert config._genel_adres() == "https://kokiz.vercel.app"
    assert str(config._veri_dosyasi()).replace("\\", "/").startswith("/tmp/")

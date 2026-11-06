"""G2: "Bu kareyi neden önerdim?" paneli (servisler/aktif_ogrenme/neden.py, GET /api/oneri_neden/<kare>).

Sentetik ozet.json + vektorler.npz ile: bileşen katkıları, en yakın etiketli komşular (test / model etiketli / kendisi
dışarıda), vektör yokken dürüst boş durum, metin kuralı ("bakarak karar verdi" hiçbir yerde yok, başlık birebir) ve
yetki (panel yalnız yönetici). Hiçbir etiket dosyası yazılmamalı.
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
import app as A  # noqa: E402
from backend.cekirdek import durum as st  # noqa: E402
from backend.depolama.etiketler import etiket_degisti  # noqa: E402
from backend.servisler.aktif_ogrenme import neden as N  # noqa: E402
from backend.servisler.ekip import etiketci as E  # noqa: E402

BASLIK = "Modelin gözünde en çok benzeyen etiketli kareler"
YASAK = "bakarak karar"
ADLAR = [f"k{i:02d}.png" for i in range(12)]   # k00 aday, k01-k08 etiketli, k09 test, k10 model etiketli, k11 etiketsiz


def _vektorler():
    rng = np.random.default_rng(3)
    x = rng.normal(size=(len(ADLAR), 16)).astype(np.float32)
    x[9] = x[0] + 0.01            # test karesi adaya en yakın: listede OLMAMALI
    x[10] = x[0] + 0.02           # model etiketli kare: listede OLMAMALI
    return x / np.linalg.norm(x, axis=1, keepdims=True)


@pytest.fixture
def ortam(tmp_path, monkeypatch, yama):
    img, lab, work, tah = (tmp_path / n for n in ("images", "labels", "work", "tahmin"))
    for p in (img, lab, work, tah):
        p.mkdir()
    for ad in ADLAR:
        Image.new("RGB", (32, 24), "gray").save(img / ad)
    for i in list(range(1, 9)) + [9, 10]:
        (lab / f"k{i:02d}.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    import json
    (tah / "ozet.json").write_text(json.dumps({"tur": 2, "kareler": {
        "k00.png": {"u": 0.9, "e": 0.6, "t": 0.1, "kopya": 0.3, "y": 0.2, "kn": 0.1, "sinif": {"0": 3}},
        "k11.png": {"u": 0.1, "e": 0.1}}}), encoding="utf-8")
    depo = E.Depo(work / "etiketci.json", work / "tutarlilik")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, configured=True, images=img, labels=lab,
                                        calisma=work, classes=lab / "classes.txt", etiketci=depo))
    monkeypatch.setattr(st, "DURUM", {"test_onay": True, "turlar": [], "model_etiket": ["k10.png"], "test": ["k09.png"],
                                      "tahmin": {"tur": 2, "dizin": str(tah), "model": "x"},
                                      "kuyruk": ["k00.png", "k11.png"]})
    monkeypatch.setattr(st, "ROL", {"test": {"k09.png"}, "tampon": set()})
    yama("read_classes", lambda: ["nesne"])
    etiket_degisti()
    return A.app.test_client(), depo, lab, tah


def _npz(tah, x=None):
    np.savez_compressed(tah / "vektorler.npz", adlar=np.asarray(ADLAR), vektorler=_vektorler() if x is None else x,
                        katman="model.9 (SPPF)", model_sha256="abc123")


def _ozet(klasor):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(klasor.iterdir())}


def test_bilesenler_ve_en_yakin_etiketli_kareler(ortam):
    client, _, lab, tah = ortam
    _npz(tah)
    once = _ozet(lab)
    r = client.get("/api/oneri_neden/k00.png")
    assert r.status_code == 200
    j = r.json
    assert set(j) >= {"bilesenler", "olculmeyen", "secim", "baslik", "benzerler", "vektor", "bos"}
    katki = [b["katki"] for b in j["bilesenler"]]
    assert katki and abs(sum(katki) - 1) < 1e-6 and katki == sorted(katki, reverse=True)
    assert all({"ad", "baslik", "katki", "deger", "kaynak"} <= set(b) for b in j["bilesenler"])
    assert j["baslik"] == BASLIK and j["bos"] is None
    assert j["vektor"]["katman"] == "model.9 (SPPF)" and j["vektor"]["model_sha256"] == "abc123"
    # en yakın komşular: yalnız kullanıcı etiketli kareler (k01-k08), en fazla 6, azalan; test/model/kendisi yok
    adlar = [b["ad"] for b in j["benzerler"]]
    assert len(adlar) == 6 and set(adlar) <= {f"k{i:02d}.png" for i in range(1, 9)}
    x = _vektorler()
    beklenen = sorted(range(1, 9), key=lambda i: -float(x[i] @ x[0]))[:6]
    assert adlar == [ADLAR[i] for i in beklenen]
    s = [b["benzerlik"] for b in j["benzerler"]]
    assert s == sorted(s, reverse=True) and abs(s[0] - float(x[beklenen[0]] @ x[0])) < 1e-3
    assert _ozet(lab) == once   # hiçbir etiket dosyası yazılmadı


def test_secim_gerekcesi_kuyruktan_okunur(ortam):
    client, _, _, tah = ortam
    _npz(tah)
    st.DURUM["kuyruk_secim"] = {"yontem": "tipik", "ayar": {},
                                "neden": {"k00.png": {"tur": "tipik", "metin": "Yoğun bir kümenin merkezine en yakın kare.",
                                                      "deger": {}}}}
    j = client.get("/api/oneri_neden/k00.png").json
    assert j["secim"]["metin"].startswith("Yoğun") and "TypiClust" in j["secim"]["yontem"]
    assert client.get("/api/oneri_neden/k11.png").json["secim"] is None


def test_vektor_yoksa_durust_bos_durum(ortam):
    client, _, _, _ = ortam
    j = client.get("/api/oneri_neden/k00.png").json
    assert j["benzerler"] == [] and j["vektor"] is None
    assert j["bos"] == "Bu tur için vektör kaydı yok; bir sonraki tahmin turunda oluşur."
    assert j["bilesenler"]   # bileşen bölümü vektörden bağımsız çalışır


def test_kare_vektor_kaydinda_yoksa(ortam):
    client, _, _, tah = ortam
    x = _vektorler()
    np.savez_compressed(tah / "vektorler.npz", adlar=np.asarray(ADLAR[1:]), vektorler=x[1:], katman="k", model_sha256="s")
    j = client.get("/api/oneri_neden/k00.png").json
    assert j["benzerler"] == [] and j["bos"] == N.KARE_YOK


def test_metin_kurali_baslik_birebir_ve_yasak_ifade_yok(ortam):
    client, _, _, tah = ortam
    _npz(tah)
    yanit = client.get("/api/oneri_neden/k00.png").get_data(as_text=True)
    assert YASAK not in yanit.lower()
    dosyalar = [KOK / "frontend/sayfalar/neden-panel.js", KOK / "frontend/sayfalar/isi-haritasi.js",
                KOK / "backend/servisler/aktif_ogrenme/neden.py", KOK / "frontend/index.html"]
    for p in dosyalar:
        assert YASAK not in p.read_text(encoding="utf-8").lower(), p
    assert N.BASLIK == BASLIK
    js = (KOK / "frontend/sayfalar/neden-panel.js").read_text(encoding="utf-8")
    assert "r.baslik" in js            # başlık sunucudan birebir gelir, istemcide yeniden yazılmaz
    assert "style=" not in js and ".style." not in js   # satır içi stil yok


def test_panel_yalniz_yonetici(ortam):
    client, depo, _, tah = ortam
    _npz(tah)
    anahtar = depo.ekle("Ayşe", "dogrudan")
    misafir = A.app.test_client()
    misafir.set_cookie("etiketci", anahtar)
    assert misafir.get("/api/oneri_neden/k00.png").status_code == 403
    from backend.cekirdek.yetki import ETIKETCI_UCLARI
    assert "aktif_ogrenme.oneri_neden" not in ETIKETCI_UCLARI
    assert client.get("/api/oneri_neden/k00.png").status_code == 200


def test_index_yalniz_yukleme_ve_tetikleyici():
    html = (KOK / "frontend/index.html").read_text(encoding="utf-8")
    assert '<script src="/static/sayfalar/neden-panel.js" defer></script>' in html
    assert '<link rel="stylesheet" href="/static/tasarim.css">' in html
    assert 'id="nedenAc"' in html and 'id="neden-panel"' not in html   # panel JS ile eklenir
    assert ".neden-panel" in (KOK / "frontend/tasarim.css").read_text(encoding="utf-8")
    js = (KOK / "frontend/sayfalar/neden-panel.js").read_text(encoding="utf-8")
    assert "b.benzerlik.toFixed(2)" in js and "Ham değer:" in js

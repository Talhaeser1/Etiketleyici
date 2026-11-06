"""Gece B: Kare Çıkarma sayfası. Salt okunur demo uçları, eşit pencere sırası, sekme/panel yapısı (statik)."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
import app as A
from backend.api import kare_demo as API
from backend.cekirdek import durum as st
from backend.servisler.video import kare_demo as D
from backend.servisler.video import kare_secim as S


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    """6 sentetik kare (giderek bulanık) + YOLO etiketleri; aktif model yok."""
    veri = tmp_path / "veri"
    veri.mkdir()
    rng = np.random.default_rng(0)
    taban = (rng.random((360, 640, 3)) * 255).astype(np.uint8)
    for i in range(6):
        img = cv2.GaussianBlur(taban, (0, 0), 0.5 + i) if i else taban
        cv2.imwrite(str(veri / f"ucus_{i:06d}.jpg"), img)
        (veri / f"ucus_{i:06d}.txt").write_text("0 0.5 0.5 0.1 0.1\n1 0.2 0.3 0.05 0.08\n", encoding="utf-8")
    monkeypatch.setattr(st, "CFG", dict(st.CFG, configured=True, images=veri, labels=veri, etiketci=None))
    monkeypatch.setattr(st, "_ONB", {"zaman": 0, "adlar": []})
    monkeypatch.setattr(API.AKTIF, "agirlik", lambda: None)
    monkeypatch.setattr(API, "gpu_mesgul", lambda: None)
    D.olcumler.cache_clear()
    yield A.app.test_client(), veri
    D.olcumler.cache_clear()


def _durum(klasor):
    return sorted((p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in klasor.iterdir())


def test_demo_uclari_salt_okunur_ve_tutarli(ortam):
    c, veri = ortam
    once = _durum(veri)
    v = c.get("/api/kare_demo/veri").get_json()
    assert v["var"] and len(v["ornekler"]) == 6 and v["model"] is None
    assert all(o["kutu"] == 2 for o in v["ornekler"])
    # Keskinlik: bulanıklık arttıkça Laplace varyansı düşer
    ilk = v["ornekler"][0]["ad"]
    sv = [x["varyans"] for x in c.get(f"/api/kare_demo/keskinlik/{ilk}").get_json()["seviyeler"]]
    assert sv == sorted(sv, reverse=True) and sv[0] > sv[-1]
    # dHash: 64 bit, aynı kare 0 fark; 9x8 gri ızgara
    d = c.get(f"/api/kare_demo/dhash?a={ilk}&b={ilk}").get_json()
    assert len(d["a"]["bitler"]) == 64 and d["fark"] == 0
    assert len(d["a"]["gri"]) == 8 and len(d["a"]["gri"][0]) == 9
    # Eşit pencere: her bütçede pencere sayısı kadar kare
    p = c.get("/api/kare_demo/pencere").get_json()
    for n, s in p["secimler"].items():
        assert len(s["secilen"]) == len(s["pencereler"]) == int(n)
    # Model yok: renk histogramı, dürüstçe belirtilir
    vk = c.get("/api/kare_demo/vektor").get_json()
    assert vk["tur"] == "renk" and len(vk["noktalar"]) == 6 and all(n["u"] is None for n in vk["noktalar"])
    # Çelişki: gizlenen kutu kendi karesini ve ±1 komşuyu çelişkili yapar, ±2 tutarlı kalır
    cs = c.get("/api/kare_demo/celiski").get_json()
    assert cs["puanlar"] == [0, 0, 0, 0, 0]
    cs = c.get("/api/kare_demo/celiski?gizli=2-0").get_json()
    assert cs["ornek_canlandirma"] is True
    assert cs["puanlar"][2] > 0 and cs["puanlar"][1] > 0 and cs["puanlar"][3] > 0
    assert cs["puanlar"][0] == 0 and cs["puanlar"][4] == 0
    # SAHI aktif model ister
    r = c.get(f"/api/kare_demo/sahi?ad={ilk}&parca=640")
    assert r.status_code == 400 and r.get_json()["bos"]
    assert _durum(veri) == once, "demo uçları veri klasörüne yazmamalı"


def test_kucuk_resim_en_fazla_320_ve_yabanci_ad_reddedilir(ortam):
    c, _ = ortam
    ad = c.get("/api/kare_demo/veri").get_json()["ornekler"][0]["ad"]
    r = c.get(f"/api/kare_demo/kucuk/{ad}")
    assert r.status_code == 200 and r.mimetype == "image/jpeg"
    img = cv2.imdecode(np.frombuffer(r.data, np.uint8), cv2.IMREAD_COLOR)
    assert img.shape[1] <= 320
    assert c.get("/api/kare_demo/kucuk/../app.py").status_code == 404
    assert c.get("/api/kare_demo/dhash?a=yok.jpg&b=yok.jpg").status_code == 404
    assert c.get(f"/api/kare_demo/celiski?gizli=x").status_code == 400


def test_veri_seti_yoksa_bos_durum(ortam, monkeypatch):
    c, _ = ortam
    monkeypatch.setattr(st, "CFG", dict(st.CFG, configured=False))
    v = c.get("/api/kare_demo/veri").get_json()
    assert v["var"] is False and "veri seti" in v["mesaj"]
    r = c.get("/api/kare_demo/pencere")
    assert r.status_code == 404 and r.get_json()["bos"]


def test_sahi_parca_boyutu_dogrulanir():
    with pytest.raises(ValueError):
        D.sahi_karsilastir({}, np.zeros((10, 10, 3), np.uint8), 333)


def test_sahi_demo_etiketle_karsilastirma_ve_model_adi(ortam, monkeypatch):
    c, veri = ortam
    import backend.depolama.siniflar as siniflar
    monkeypatch.setattr(siniflar, "read_classes", lambda: ["insan", "tasit"])
    monkeypatch.setattr(API.AKTIF, "agirlik", lambda: {"ad": "kendi.pt", "kaynak": "kutuphane",
                                                      "sinif_adlari": ["insan", "tasit"],
                                                      "sinif_uyumu": {"uyumlu": True, "eslesmeyen": []}})
    k = {"cls": 0, "score": .9, "x1": 288, "y1": 162, "x2": 352, "y2": 198}
    monkeypatch.setattr(D, "sahi_sonucu", lambda *_: {"W": 640, "H": 360, "parca": 640,
                       "normal": [[.45, .45, .55, .55]], "sahi": [],
                       "normal_detay": [k], "sahi_detay": [], "izgara": []})
    ad = c.get("/api/kare_demo/veri").get_json()["ornekler"][0]["ad"]
    r = c.get(f"/api/kare_demo/sahi?ad={ad}&parca=640")
    assert r.status_code == 200
    j = r.get_json()
    assert j["model"] == "kendi.pt" and j["etiket_var"]
    assert j["normal_olcu"] == {"dogru": 1, "yanlis": 0, "kacirilan": 1}
    assert j["sahi_olcu"] == {"dogru": 0, "yanlis": 0, "kacirilan": 2}
    assert len(j["sahi_kacirilan"]) == 2


def test_pca_ve_ornek_secimi():
    assert D.ornek_adlari([str(i) for i in range(100)], 5) == ["0", "25", "50", "74", "99"]
    p = D.pca2(np.eye(4))
    assert p.shape == (4, 2) and p.min() >= 0 and p.max() <= 1


def test_esit_pencere_yakinlikta_ayni_pencereden_yedek_alir():
    # 3 pencere: 0-3, 4-7, 8-11. 1. pencerenin en keskini 3, 2.'ninki 4 (yan yana). Pay 1 ile 4 düşer;
    # yerine 2. pencerenin sıradaki en keskini (6) gelir, 1. pencereden ikinci kare gelmez.
    k = [1, 1, 1, 9, 9, 1, 5, 1, 1, 7, 1, 1]
    sira = S.esit_pencere_sirasi(list(range(12)), k, 3, pay=1)
    assert sira[:3] == [3, 6, 9]
    assert S.yakinlik_uygula(sira, 3, pay=1) == [3, 6, 9]
    assert S.esit_pencere_sirasi([], [], 3) == []


def _bolum(html, bas, son):
    return html.split(f'id="{bas}"')[1].split(f'id="{son}"')[0]


def test_sekme_panel_ve_tasinan_bolum_statik():
    html = (KOK / "frontend/index.html").read_text(encoding="utf-8")
    ortak = (KOK / "frontend/ortak.js").read_text(encoding="utf-8")
    assert 'data-sekme="kare"' in html.split('id="anaSekmeler"')[1].split("</nav>")[0]
    assert re.search(r"SEKME_ADLARI = \[[^\]]*'kare'", html)
    assert "['kare', 'Kare Çıkarma']" in ortak
    kare = _bolum(html, "panel-kare", "panel-model")
    video = _bolum(html, "panel-video", "panel-kare")
    for id_ in ("kareSecimPanel", "ksAyarlar", "ksButce", "ksPay", "ksSahi", "ksTarama", "ksGenislik", "ksVektor",
                "ksKume", "ksTemsilci", "ksBulanik", "ksAralik", "ksHash", "ksAday", "ksKomsu", "ksIou", "ksAlfa",
                "ksSeed", "ksBatch", "ksModelBilgi", "ksSahiUyari", "ksDurum", "ksIlerleme", "ksIptal",
                "kcUst", "kcTezgah", "kcKaynaklar"):
        assert html.count(f'id="{id_}"') == 1 and f'id="{id_}"' in kare, id_
    assert 'id="vmKareGit"' in video and 'data-sekme-git="kare"' in video and "Kare Çıkarma sayfasına git" in video
    assert "kareSecimPanel" not in video
    assert 'style="' not in kare, "yeni inline stil yok"
    assert '/static/sayfalar/kare-cikarma.js' in html and '/static/sayfalar/kare-cikarma.css' in html


def test_kaynaklar_yalniz_dogrulanmis_baglantilar():
    js = (KOK / "frontend/sayfalar/kare-cikarma.js").read_text(encoding="utf-8")
    izinli = {"https://produccioncientifica.ugr.es/documentos/640d45344531f424f8822f22",
              "https://www.hackerfactor.com/blog/index.php?/archives/529-Kind-of-Like-That.html"} | {
        f"https://arxiv.org/abs/{n}" for n in ("2304.07193", "2103.00020", "1708.00489", "1906.03671", "2211.11612",
                                              "1908.11757", "2508.17849", "2202.06934", "1911.09168")}
    assert set(re.findall(r"https?://[^'\"\s]+", js)) == izinli
    assert "doi" not in js.lower()
    assert "blog yazısı" in js
    # Demo düğmeleri eylem bildirir ve ortak geri bildirime bağlanmak üzere işaretlidir
    assert "Bulanıklığı artır" in js and "data-geri-bildirim" in js


def test_geri_bildirimli_ogeler_dugmeIsle_ile_bagli():
    """B sayfasındaki dört `data-geri-bildirim` öğesi de A3 ortak geri bildirimine bağlanır (dugmeIsle)."""
    js = (KOK / "frontend/sayfalar/kare-cikarma.js").read_text(encoding="utf-8")
    assert "window.dugmeIsle(d, is, sec)" in js
    assert js.count(" data-geri-bildirim>") == 4


def test_sahi_aciklamasi_model_egitimine_bagli_ve_olculu():
    js = (KOK / "frontend/sayfalar/kare-cikarma.js").read_text(encoding="utf-8")
    html = (KOK / "frontend/index.html").read_text(encoding="utf-8")
    assert "Model de parçalarla veya büyük girdi boyutuyla eğitildiyse" in js
    assert "doğru / yanlış / kaçırılan sayılarına bak" in js
    assert "4K bir karede bir insan 30 piksel" not in js
    assert "Tam kareyle eğitilmiş model" in html


def test_akilli_sec_benzer_kareyi_sonra_secmez():
    if not shutil.which("node"):
        pytest.skip("Node.js yok")
    js = (KOK / "frontend/sayfalar/kare-cikarma.js").read_text(encoding="utf-8")
    fonksiyon = js[js.index("  function akilliSira("):js.index("  /* --- Çelişenler */")]
    komut = fonksiyon + "\nconsole.log(JSON.stringify(akilliSira([{x:0,y:0,u:.9},{x:.01,y:0,u:.85},{x:1,y:0,u:.7}],1,1,3)))"
    sonuc = subprocess.run(["node", "-e", komut], capture_output=True, text=True, check=True)
    assert sonuc.stdout.strip() == "[0,2]"
    for baglanti in ("bagla(alt.querySelector('.kc-demo-ac')", "gecBagla($('kcVideoGit')",
                     "gecBagla(sahne.querySelector('a[data-geri-bildirim]')", "bagla($('kcSeritSifirla')"):
        assert baglanti in js, baglanti
    # Eski panel dinleyicisi kalmadı: demo düğmesi iki kez çalışmaz
    assert "e.target.closest('.kc-demo-ac')" not in js
    # Bağlanan öğe ikinci kez bağlanmaz
    assert "d.dataset.geriBagli" in js

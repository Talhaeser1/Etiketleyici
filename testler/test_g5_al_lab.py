"""G5: Aktif Öğrenme Laboratuvarı sayfası (/al-lab).

Rota ve menü bağlantıları, satır içi stil yasağı, kaynak bağlantılarının yalnız doğrulanmış listeden
(docs/literatur/00-liste.md) gelmesi, kartlarda anılan dosya/fonksiyonların kodda gerçekten var olması ve
deney sonucu JSON'unun (boş / dolu / bozuk) işlenmesi. JS'teki saf fonksiyonlar Node ile çalıştırılır (Node yoksa atlanır).
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
FE = KOK / "frontend"
SAYFA = FE / "sayfalar"
HTML = (SAYFA / "al-lab.html").read_text(encoding="utf-8")
JS = SAYFA / "al-lab.js"


@pytest.fixture
def istemci(monkeypatch):
    from backend import create_app
    from backend.cekirdek import durum as st
    monkeypatch.setitem(st.CFG, "etiketci", None)   # yerel yönetici
    return create_app().test_client()


def test_rota_ve_dosyalar_servis_ediliyor(istemci):
    r = istemci.get("/al-lab")
    assert r.status_code == 200
    assert "5 dakikada aktif öğrenme" in r.get_data(as_text=True)
    for yol in ("/static/sayfalar/al-lab.js", "/static/sayfalar/al-lab.css"):
        assert istemci.get(yol).status_code == 200, yol
    for yol in ("/static/sayfalar/al-lab.js", "/static/sayfalar/al-lab.css", "/static/ortak.js",
                "/static/tasarim.css", "/static/ortak-dugme.js"):
        assert f'"{yol}"' in HTML, yol


def test_etiketci_sayfaya_giremez():
    from backend.cekirdek.yetki import ETIKETCI_UCLARI
    assert "sayfalar.al_lab_sayfasi" not in ETIKETCI_UCLARI


def test_satir_ici_stil_yok():
    assert not re.search(r"\sstyle\s*=", HTML)
    assert "<style" not in HTML
    # JS de element.style.xxx = ... ile stil yazmaz; yalnız CSS değişkeni (setProperty) kullanır
    assert not re.search(r"\.style\.(?!setProperty)\w+\s*=", JS.read_text(encoding="utf-8"))


def test_menu_baglantilari():
    ortak = (FE / "ortak.js").read_text(encoding="utf-8")
    assert "['al-lab', 'AL Laboratuvarı', '/al-lab']" in ortak
    assert "'/al-lab': 'al-lab'" in ortak
    index = (FE / "index.html").read_text(encoding="utf-8")
    sekmeler = re.search(r'<nav class="ana-sekmeler" id="anaSekmeler".*?</nav>', index, re.S).group(0)
    assert re.search(r'<a class="sekme[^"]*" data-sekme="al-lab" href="/al-lab">AL Laboratuvarı</a>', sekmeler)
    # index.html sekme işleyicisi bağlantıyı Etiketleme'ye çevirmesin: tasarim.js a[href] sekmelerin onclick'ini siler
    assert "a.sekme[href]" in (FE / "tasarim.js").read_text(encoding="utf-8")


def test_kaynak_baglantilari_dogrulanmis_listede():
    liste = (KOK / "docs" / "literatur" / "00-liste.md").read_text(encoding="utf-8")
    dogru = set(re.findall(r"https?://[^\s)>]+", liste))
    dis = set(re.findall(r'href="(https?://[^"]+)"', HTML))
    assert dis, "sayfada kaynak bağlantısı yok"
    assert dis <= dogru, dis - dogru
    # Her karttaki kaynak çapası Kaynaklar bölümünde var
    capalar = set(re.findall(r'href="#(k-[a-z]+)"', HTML))
    assert capalar and all(f'id="{c}"' in HTML for c in capalar)


def test_anilan_dosya_ve_fonksiyonlar_var():
    ciftler = re.findall(r'data-dosya="([^"]+)" data-fonk="([^"]+)"', HTML)
    assert len(ciftler) >= 7
    for dosya, fonk in ciftler:
        yol = KOK / dosya
        assert yol.is_file(), dosya
        assert re.search(rf"^def {re.escape(fonk)}\(", yol.read_text(encoding="utf-8"), re.M), f"{dosya} -> {fonk}"
    # Ayar adları gerçekten ayarlar.py'de
    ayarlar = (KOK / "backend" / "servisler" / "ayarlar.py").read_text(encoding="utf-8")
    for deger in ("tipik", "kapsama", "ppal", "rastgele", "aktif"):
        assert f"secim: {deger}" in HTML and f'"{deger}"' in ayarlar
    for ad in ("kapsama_derece", "ppal_havuz"):
        assert ad in HTML and f'"{ad}"' in ayarlar
    assert "scripts/al_deney_calistir.py" in HTML and (KOK / "scripts" / "al_deney_calistir.py").is_file()


def test_statik_sonuc_dosyasi_yoksa_404(istemci):
    """Dosya yoksa 404 döner; sayfa bunu sessizce geçip /api/deney/durum'a düşer (al-lab.js deneyYukle)."""
    if (SAYFA / "al-lab-sonuc.json").exists():
        pytest.skip("Yönetici gerçek bir sonuç dosyası koymuş; dokunulmaz.")
    assert istemci.get("/static/sayfalar/al-lab-sonuc.json").status_code == 404
    js = JS.read_text(encoding="utf-8")
    assert "'/static/sayfalar/al-lab-sonuc.json'" in js and "'/api/deney/durum'" in js and "/sonuc'" in js


NODE = shutil.which("node")


def _node(ifade):
    kod = f"const L = require({json.dumps(str(JS))});\nconsole.log(JSON.stringify({ifade}));"
    r = subprocess.run([NODE, "-e", kod], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.skipif(not NODE, reason="Node yok")
def test_deney_sonucu_bos_ve_bozuk_json():
    assert _node("[L.sonucOzetle(null), L.sonucOzetle({durum:'bekliyor'}), L.sonucOzetle({satirlar:[]}),"
                 " L.sonucOzetle({satirlar:[{kol:'rastgele', map5095:'x'}]}), L.sonucOzetle([1,2])]") == [None] * 5


@pytest.mark.skipif(not NODE, reason="Node yok")
def test_deney_sonucu_dolu_json_gercek_ozetle_ile():
    from backend.servisler.aktif_ogrenme.deney import ozetle
    deger = {"rastgele": [.54, .55, .53], "tipik": [.55, .54, .56], "ppal": [.60, .61, .605]}
    satir = [{"kol": k, "tekrar": r, "map50": x, "map5095": x} for k, xs in deger.items() for r, x in enumerate(xs)]
    sonuc = {"durum": "tamam", "satirlar": satir, "ozet": ozetle(satir)}
    oz = _node(f"(() => {{ const o = L.sonucOzetle({json.dumps(sonuc)}); return {{o, metin: L.durustlukMetni(o),"
               f" svg: L.grafikSvg(o, 720), tablo: L.tabloSatirlari(o)}}; }})()")
    assert [k["kol"] for k in oz["o"]["kollar"]] == ["rastgele", "tipik", "ppal"]
    assert oz["o"]["tekrar"] == 3
    yorumlar = {k: v["esli_fark"]["yorum"] for k, v in sonuc["ozet"].items()}
    assert yorumlar["tipik"] == "ayırt edilemedi" and yorumlar["ppal"] == "rastgeleden yüksek"
    # Yorum metni ozetle()'nin yazdığıyla aynen tabloda
    assert "ayırt edilemedi" in oz["tablo"] and "rastgeleden yüksek" in oz["tablo"]
    assert "PPAL-DCUS (ppal)" in oz["metin"] and "geçemedi" not in oz["metin"]
    assert oz["svg"].startswith("<svg") and oz["svg"].count('class="dg-nokta') == 9
    assert "rastgele ortalaması" in oz["svg"]


@pytest.mark.skipif(not NODE, reason="Node yok")
def test_hicbir_yontem_gecemediyse_acikca_yazilir():
    satir = [{"kol": k, "tekrar": r, "map5095": .5 + .01 * r} for k in ("rastgele", "tipik", "kapsama") for r in range(3)]
    metin = _node(f"L.durustlukMetni(L.sonucOzetle({json.dumps({'durum': 'tamam', 'satirlar': satir})}))")
    assert "hiçbir yöntem rastgele seçimi açıkça geçemedi" in metin
    yarim = _node("L.durustlukMetni(L.sonucOzetle({durum:'calisiyor', satirlar:[{kol:'rastgele', tekrar:0, map5095:.5}]}))")
    assert "Deney bitmedi" in yarim and "3'ten az" in yarim


@pytest.mark.skipif(not NODE, reason="Node yok")
def test_demo_yontemleri_tohumla_tekrarlanir():
    ifade = ("(() => { const a = L.veriUret(7), b = L.veriUret(7); const s = v => [L.secRastgele(v,20,7),"
             " L.secTypiClust(v,20,40,7).secilen, L.secProbCover(v,20,.07).secilen, L.secPpal(v,20,4,7).secilen,"
             " L.secCoreSet(v,20,true,7).map(x=>x.i), L.secBelirsizlik(v,20)];"
             " return {ayni: JSON.stringify(s(a)) === JSON.stringify(s(b)), sec: s(a), et: [...a.etiketli]}; })()")
    r = _node(ifade)
    assert r["ayni"]
    etiketli = set(r["et"])
    for liste in r["sec"]:
        assert len(liste) == 20 and len(set(liste)) == 20 and not set(liste) & etiketli

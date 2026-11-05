"""video_etiket.py testleri: sentetik kare dizisi, Ultralytics gerekmez.

Çalıştırma:  python testler/test_video_etiket.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.isciler import video_etiket as V  # noqa: E402

W, H, N = 320, 240, 60
RNG = np.random.default_rng(7)
ZEMIN = (RNG.random((H + 40, W + 120)) * 120 + 40).astype(np.uint8)   # dokulu zemin (kamera kayınca kayar)
DESEN = (RNG.random((40, 30)) * 255).astype(np.uint8)                  # nesnenin kendi dokusu
DESEN2 = (RNG.random((30, 30)) * 255).astype(np.uint8)


def nesne_kutusu(i):
    """Nesne her karede sağa 2 px, aşağı 1 px gider (görüntü koordinatında)."""
    x, y = 60 + 2 * i, 80 + i
    return [x, y, x + 30, y + 40]


def kareler(gorunur=lambda i: True, ikinci=(), gurultu=4.0):
    """Kamera her karede 1 px kayar; nesne zeminin üstünde. Her karede biraz sensör gürültüsü."""
    def kaynak():
        g = np.random.default_rng(1)
        for i in range(N):
            img = ZEMIN[20:20 + H, 60 - i // 2:60 - i // 2 + W].astype(np.float64).copy()
            if gorunur(i):
                x1, y1, x2, y2 = nesne_kutusu(i)
                img[y1:y2, x1:x2] = DESEN
            if i in ikinci:
                img[150:180, 250:280] = DESEN2
            img = np.clip(img + g.normal(0, gurultu, img.shape), 0, 255).astype(np.uint8)
            yield i, np.dstack([img] * 3)
    return kaynak


def tespitci(eksik=(), baslangic=0, ikinci_tespit=()):
    def tespit(img, i):
        d = []
        if i >= baslangic and i not in eksik:
            d.append((1, 0, 0.9, nesne_kutusu(i)))
        if i in ikinci_tespit:
            d.append((2, 0, 0.9, [250, 150, 280, 180]))
        return d
    return tespit


def calistir(ayar=None, kaynak=None, tespit=None, yeniden=None):
    kaydedilen = {}

    def kaydet(no, img, kutular):
        kaydedilen[no] = kutular
        return True

    a = {"kayit_araligi": 1, "benzer_atla": False, "olcek_genislik": W, **(ayar or {})}
    ozet = V.isle(kaynak or kareler(), tespit or tespitci(), yeniden, {**a, "takip": True}, kaydet=kaydet, toplam=N)
    return ozet, kaydedilen


def doldurulanlar(kaydedilen, iz=1):
    return {no for no, ks in kaydedilen.items() for k in ks if k["kaynak"] != V.KAYNAK_MODEL and k.get("iz") == iz}


EKSIK = set(range(10, 15)) | set(range(30, 34))


def test_bosluklar_doldurulur_ve_kutular_dogru_yerde():
    ozet, kay = calistir(tespit=tespitci(eksik=EKSIK))
    dol = doldurulanlar(kay)
    assert dol == EKSIK, sorted(dol ^ EKSIK)
    for no in EKSIK:   # doldurulan kutu gerçek konumla örtüşmeli
        k = next(k for k in kay[no] if k["kaynak"] != V.KAYNAK_MODEL)
        assert V.iou(k["kutu"], nesne_kutusu(no)) >= 0.7, (no, k)
    assert ozet["serit"][12] == V.SERIT_DOLDU and ozet["serit"][5] == V.SERIT_MODEL


def test_kisa_iz_doldurulmaz():
    """İkinci nesne yalnızca 45. ve 48. karede tespit edildi (2 tespit < en kısa iz 3): 46-47 doldurulmamalı."""
    ozet, kay = calistir(kaynak=kareler(ikinci=range(45, 49)), tespit=tespitci(eksik=EKSIK, ikinci_tespit=(45, 48)))
    assert doldurulanlar(kay, iz=2) == set()
    assert ozet["sayac"]["kisa_iz"] == 1


def test_esik_yukselince_doldurma_azalir():
    """Gerçek videoda nesnenin görünüşü kareden kareye biraz değişir; sensör gürültüsü (8) bunu taklit eder.
    Bu gürültüde kutu bölgesinin benzerliği ~0,987: %90 eşiğini geçer, %99'u geçemez."""
    gurultulu = kareler(gurultu=8.0)
    _, k90 = calistir(kaynak=gurultulu, tespit=tespitci(eksik=EKSIK))
    _, k99 = calistir({"benzerlik_esik": 0.99}, kaynak=gurultulu, tespit=tespitci(eksik=EKSIK))
    assert doldurulanlar(k90) == EKSIK
    assert len(doldurulanlar(k99)) < len(doldurulanlar(k90)), (len(doldurulanlar(k99)), len(doldurulanlar(k90)))


def test_bosluk_doldurma_kapaliysa_doldurmaz():
    _, kay = calistir({"bosluk_doldur": False, "geri_bakis": False}, tespit=tespitci(eksik=EKSIK))
    assert doldurulanlar(kay) == set()


def test_geri_bakis_kadraja_girdigi_karede_durur():
    """Nesne 15. karede görünür oldu, model ancak 20. karede buldu: 15-19 doldurulur, 14'te durulur."""
    ozet, kay = calistir(kaynak=kareler(gorunur=lambda i: i >= 15), tespit=tespitci(baslangic=20))
    dol = doldurulanlar(kay)
    assert set(range(15, 20)) <= dol and 14 not in dol, sorted(dol)


def test_ileri_bakis_kadrajdan_ciktigi_karede_durur():
    """Nesne 50. karede kayboldu, model 45'ten sonra bulamadı: 46-49 doldurulur, 50 ve sonrası doldurulmaz."""
    kaynak = kareler(gorunur=lambda i: i < 50)
    tespit = tespitci(eksik=set(range(46, 60)))
    _, kay = calistir(kaynak=kaynak, tespit=tespit)
    dol = doldurulanlar(kay)
    assert set(range(46, 50)) <= dol and not (dol & set(range(50, 60))), sorted(dol)


def test_yeniden_tespit_once_denenir():
    """(b) Düşük güvenli yeniden tespit IoU >= 0,5 kutu verirse benzerlikten önce o kullanılır."""
    def yeniden(img, no):
        return [(0, 0.12, nesne_kutusu(no))] if no == 12 else []
    _, kay = calistir(tespit=tespitci(eksik=EKSIK), yeniden=yeniden)
    k12 = [k for k in kay[12] if k["kaynak"] != V.KAYNAK_MODEL]
    assert k12 and k12[0]["kaynak"] == V.KAYNAK_YENIDEN


def test_benzer_kareyi_atla_yalniz_kaydi_etkiler():
    sabit = kareler(gorunur=lambda i: True, gurultu=0.5)
    ozet, kay = calistir({"benzer_atla": True, "atla_esik": 0.5}, kaynak=sabit, tespit=tespitci(eksik=EKSIK))
    assert ozet["sayac"]["atlanan"] > 0 and len(kay) < N
    assert ozet["serit"][12] == V.SERIT_DOLDU   # takip ve doldurma etkilenmedi


def test_test_komsulari_kaydedilmez():
    """Aynı videonun test karesi 20 ise, ±test_pay (3) içindeki 17-23. kareler kaydedilmez."""
    kaydedilen = {}

    def kaydet(no, img, kutular):
        kaydedilen[no] = kutular
        return True
    ozet = V.isle(kareler(), tespitci(), None, {"kayit_araligi": 1, "benzer_atla": False, "olcek_genislik": W,
                                                 "test_pay": 3, "takip": True}, kaydet=kaydet, toplam=N, yasak=[20])
    assert not (set(kaydedilen) & set(range(17, 24))) and 16 in kaydedilen and 24 in kaydedilen
    assert ozet["sayac"]["test_komsusu"] == 7


def test_basit_izci_kimlik_verir():
    iz = V.BasitIzci()
    a = iz.ata(0, [(0, 0.9, [0, 0, 10, 10])])
    b = iz.ata(1, [(0, 0.9, [1, 1, 11, 11]), (0, 0.9, [50, 50, 60, 60])])
    assert a[0][0] == b[0][0] and b[1][0] != a[0][0]


def test_ssim_ayni_yama_bir():
    y = (RNG.random((30, 30)) * 255).astype(np.uint8)
    assert V.ssim(y, y) > 0.999 and V.ssim(y, 255 - y) < 0.2


# ------------------------------------------------------------------ v4.6.2: sadece videoda göster (hiçbir şey kaydedilmez)
def test_goster_her_kareyi_sirayla_verir_kaydet_hic_cagrilmaz():
    gosterilen = []

    def goster(no, img, kutular, olcek):
        gosterilen.append((no, [dict(k) for k in kutular], img.shape))
    ozet = V.isle(kareler(), tespitci(eksik=EKSIK), None, {"olcek_genislik": W, "takip": True}, kaydet=None, toplam=N, goster=goster)
    assert [g[0] for g in gosterilen] == list(range(N)), "her kare bir kez ve sırayla çizilmeli"
    assert ozet["sayac"]["kaydedilen"] == 0
    dolgu = {no for no, ks, _ in gosterilen for k in ks if k["kaynak"] != V.KAYNAK_MODEL}
    assert EKSIK <= dolgu, sorted(EKSIK - dolgu)          # model kaçırdığı karelerde kutu yine videoda görünür
    for no, ks, _ in gosterilen:
        if no in EKSIK:
            assert V.iou(ks[0]["kutu"], nesne_kutusu(no)) >= 0.6, (no, ks)


def test_video_modu_uctan_uca_veri_setine_hicbir_sey_yazmaz():
    import hashlib
    import json
    import tempfile
    import types

    import cv2

    def ozet_al(kok):
        return {str(p.relative_to(kok)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(kok).rglob("*")) if p.is_file()}

    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        video, images, labels, isd = t / "drone.mp4", t / "images", t / "labels", t / "is"
        for k in (images, labels, isd):
            k.mkdir()
        (images / "eski.jpg").write_bytes(b"x")
        (labels / "eski.txt").write_text("0 0.5 0.5 0.1 0.1\n", encoding="utf-8")
        w = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"), 30, (W, H))
        for _, img in kareler()():
            w.write(img)
        w.release()
        once_img, once_lbl = ozet_al(images), ozet_al(labels)
        sahte = tespitci(eksik=EKSIK)

        def yolo(agirlik, ayar, siniflar, cihaz):
            yeniden = lambda img, no: []   # noqa: E731
            yeniden.W = 0
            return (lambda img, no: sahte(img, no)), yeniden
        eski_yolo, V.yolo_fonksiyonlari = V.yolo_fonksiyonlari, yolo
        eski_torch = sys.modules.get("torch")
        if eski_torch is None:
            sys.modules["torch"] = types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda: False))
        try:
            model = t / "best.pt"
            model.write_bytes(b"mock-model")
            job = {"cikti": str(isd), "video": str(video), "agirlik": str(model), "siniflar": ["insan", "tasit"], "mod": "video",
                   "ayar": {"olcek_genislik": W, "kayit_araligi": 1, "takip": True}}
            assert V.video_goster_main(job, isd) == 0, (isd / "sonuc.json").read_text(encoding="utf-8")
        finally:
            V.yolo_fonksiyonlari = eski_yolo
            if eski_torch is None:
                sys.modules.pop("torch", None)
        s = json.loads((isd / "sonuc.json").read_text(encoding="utf-8"))
        assert s["durum"] == "tamam" and s["mod"] == "video" and s["video_var"], s
        assert s["sayac"]["kaydedilen"] == 0 and s["gosterim"]["kare"] == N and s["gosterim"]["dolgu_kutu"] >= len(EKSIK)
        cap = cv2.VideoCapture(str(isd / "output" / "etiketli_video.mp4"))
        assert int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) == N
        cap.release()
        assert (isd / "output" / "analiz" / "rapor.txt").exists()
        satirlar = (isd / "output" / "analiz" / "kutular.jsonl").read_text(encoding="utf-8").splitlines()
        assert len(satirlar) == N and json.loads(satirlar[0])["kutular"][0]["sinif"] == "insan"
        assert not (isd / "sahne").exists() and not (isd / "kaydedilenler.jsonl").exists()   # veri setine giden yol hiç kurulmadı
        assert ozet_al(images) == once_img and ozet_al(labels) == once_lbl


def test_takip_kapali_her_karede_model_calisir_etiket_okumaz(tmp_path):
    """Yalnız tespit modu eski TXT etiketlerini okumaz ve her karede modeli çalıştırır."""
    (tmp_path / "vid_f000003.txt").write_text("0 0.5 0.5 0.2 0.2\n5 0.5 0.5 0.1 0.1\n", encoding="utf-8")
    gosterilen = {}
    cagrilar = []
    def tespit(img, no):
        cagrilar.append(no)
        return [(None, 0, 0.73, [0.4 * W, 0.4 * H, 0.6 * W, 0.6 * H])] if no == 3 else []
    ozet = V.isle(kareler(), tespit, None, {"takip": False, "labels": str(tmp_path), "onek": "vid",
                                          "siniflar": ["insan", "tasit"], "olcek_genislik": W},
                  goster=lambda no, img, kutular, olcek: gosterilen.__setitem__(no, kutular), toplam=N)
    assert len(gosterilen) == N and ozet is not None
    assert cagrilar == list(range(N))
    assert [k["cls"] for k in gosterilen[3]] == [0]          # sınıf 5 listede yok: çizilmez
    assert gosterilen[3][0]["kutu"] == [0.4 * W, 0.4 * H, 0.6 * W, 0.6 * H]
    assert gosterilen[3][0]["skor"] == 0.73
    assert all(not k for no, k in gosterilen.items() if no != 3)


if __name__ == "__main__":
    testler = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    hata = 0
    for t in testler:
        try:
            t()
            print("  ✓", t.__name__)
        except Exception as e:  # noqa: BLE001
            hata += 1
            print("  ✗", t.__name__, "->", repr(e))
    print(f"{len(testler) - hata}/{len(testler)} test geçti")
    sys.exit(1 if hata else 0)

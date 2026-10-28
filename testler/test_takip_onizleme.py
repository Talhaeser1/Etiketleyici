"""takip_onizleme.py testleri: sentetik kare dizisi, YOLO/Ultralytics gerekmez.

Çalıştırma:  python testler/test_takip_onizleme.py
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from backend.isciler import takip_onizleme as T  # noqa: E402

W, H, N = 320, 240, 60
RNG = np.random.default_rng(7)
ZEMIN = (RNG.random((H + 40, W + 120)) * 120 + 40).astype(np.uint8)
ZEMIN2 = (RNG.random((H + 40, W + 120)) * 120 + 40).astype(np.uint8)   # sahne değişikliği için başka sahne
DESEN = (RNG.random((40, 30)) * 255).astype(np.uint8)


def nesne_kutusu(i):
    """Nesne her karede sağa 2 px, aşağı 1 px gider (görüntü koordinatında)."""
    x, y = 60 + 2 * i, 80 + i
    return [x, y, x + 30, y + 40]


def kareler(gorunur=lambda i: True, sahne2=lambda i: False, gurultu=4.0, statik=False):
    """Kamera 2 karede 1 px kayar. statik=True: nesne dünyada sabit (zeminle birlikte kayar)."""
    def kaynak():
        g = np.random.default_rng(1)
        for i in range(N):
            z = ZEMIN2 if sahne2(i) else ZEMIN
            img = z[20:20 + H, 60 - i // 2:60 - i // 2 + W].astype(np.float64).copy()
            if gorunur(i):
                x1, y1, x2, y2 = statik_kutu(i) if statik else nesne_kutusu(i)
                img[y1:y2, x1:x2] = DESEN
            img = np.clip(img + g.normal(0, gurultu, img.shape), 0, 255).astype(np.uint8)
            yield i, np.dstack([img] * 3)
    return kaynak


def statik_kutu(i):
    x = 120 + i // 2
    return [x, 90, x + 30, 130]


def norm(k):
    return [k[0] / W, k[1] / H, k[2] / W, k[3] / H]


def etiket(kareler_, kutu=nesne_kutusu, bos=()):
    e = {i: [{"cls": 0, "kutu": norm(kutu(i))}] for i in kareler_}
    for i in bos:
        e[i] = []
    return e


def calistir(etiketler, ayar=None, kaynak=None):
    cizilen = {}

    def yaz(no, img, cizimler, metin):
        cizilen[no] = (cizimler, metin)
    r = T.isle(kaynak or kareler(), etiketler, {"olcek_genislik": W, **(ayar or {})}, yaz=yaz, toplam=N, siniflar=["insan", "tasit"])
    return r, cizilen


def devam(r):
    return {k["kare"]: [x for x in k["kutular"] if x["karar"] == T.KARAR_DEVAM] for k in r["benzer"]}


def cizili(cizilen):
    return {no for no, (c, _) in cizilen.items() if any(x["tur"] == "takip" for x in c)}


# ------------------------------------------------------------------ testler
def test_etiketli_kareden_ileri_devam_eder_optik_akis():
    """Yalnızca 10. karede etiket var: sonraki kareler etiketsiz, kutu optik akışla taşınır (detection yok)."""
    r, cizilen = calistir(etiket([10]))
    dev = devam(r)
    for no in range(11, 41):
        assert no in dev and len(dev[no]) == 1, no
        assert T.iou(dev[no][0]["kutu_px"], nesne_kutusu(no)) >= 0.7, (no, dev[no][0]["kutu_px"], nesne_kutusu(no))
        assert dev[no][0]["yontem"] == "optik_akis" and dev[no][0]["referans_kare"] == 10
    assert cizilen[10][0][0]["tur"] == "etiket" and cizilen[11][0][0]["tur"] == "takip"
    assert not cizili(cizilen) & set(range(0, 11))   # referanstan ÖNCE kutu gösterilmez
    assert r["sayac"]["toplam_kare"] == N and len(cizilen) == N


def test_kalman_yontemi_de_izler():
    r, _ = calistir(etiket([10]), {"yontem": "kalman"})
    dev = devam(r)
    for no in range(11, 31):
        assert no in dev, no
        assert T.iou(dev[no][0]["kutu_px"], nesne_kutusu(no)) >= 0.6, (no, dev[no][0]["kutu_px"])
        assert dev[no][0]["yontem"] == "kalman"


def test_basit_yontem_kamera_kaymasiyla_tasir():
    """Nesne dünyada sabit, kamera kayıyor: basit yöntem kamera kaymasıyla taşır."""
    r, _ = calistir(etiket([10], statik_kutu), {"yontem": "basit"}, kaynak=kareler(statik=True))
    dev = devam(r)
    for no in range(11, 31):
        assert no in dev, no
        assert T.iou(dev[no][0]["kutu_px"], statik_kutu(no)) >= 0.6, (no, dev[no][0]["kutu_px"], statik_kutu(no))


def test_yeni_etiketli_kare_yeni_referans_olur():
    r, cizilen = calistir(etiket([10, 20]))
    k = {x["kare"]: x for x in r["benzer"]}
    assert k[15]["onceki_etiketli_kare"] == 10 and k[15]["sonraki_etiketli_kare"] == 20
    assert k[25]["onceki_etiketli_kare"] == 20 and k[25]["sonraki_etiketli_kare"] is None
    assert cizilen[20][0][0]["tur"] == "etiket" and cizilen[20][1] == "ETIKETLI"   # etiketli karede gerçek etiket çizilir
    assert 20 not in k and r["sayac"]["etiketli_kare"] == 2


def test_nesne_kaybolunca_kutu_gosterilmez_ve_iz_biter():
    """Nesne 14. karede kayboldu. Kutu 11-13'te gösterilir; sonra benzerlik düşer, 4 kare sonra iz biter."""
    r, cizilen = calistir(etiket([10]), kaynak=kareler(gorunur=lambda i: i < 14))
    assert {11, 12, 13} <= cizili(cizilen) and not cizili(cizilen) & set(range(14, N)), sorted(cizili(cizilen))
    assert r["sayac"]["iz_kayboldu"] == 1
    atl = {k["kare"]: k for k in r["atlanan"]}
    assert "benzerliği" in atl[14]["neden"] and "iz bitti" in atl[17]["neden"], (atl[14]["neden"], atl[17]["neden"])
    assert 18 not in atl   # iz bittikten sonra kayıt yok


def test_sahne_degisikligi_izleri_bitirir():
    r, cizilen = calistir(etiket([10]), kaynak=kareler(sahne2=lambda i: i >= 15))
    assert not cizili(cizilen) & set(range(15, N)) and {11, 14} <= cizili(cizilen)
    assert r["sayac"]["sahne_degisikligi"] == 1 and any("sahne değişikliği" in k["neden"] for k in r["atlanan"])


def test_maks_devam_sinirlar():
    r, cizilen = calistir(etiket([10]), {"maks_devam": 5})
    assert cizili(cizilen) == set(range(11, 16)), sorted(cizili(cizilen))
    assert r["sayac"]["iz_maks_devam"] == 1


def test_bos_etiket_dosyasi_nesne_yok_demektir():
    r, cizilen = calistir(etiket([10], bos=[20]))
    assert cizili(cizilen) == set(range(11, 20)), sorted(cizili(cizilen))


def test_benzerlik_esigi_yukselince_devam_azalir():
    gurultulu = kareler(gurultu=8.0)
    r90, _ = calistir(etiket([10]), kaynak=gurultulu)
    r999, _ = calistir(etiket([10]), {"benzerlik_esik": 0.999}, kaynak=gurultulu)
    assert r999["sayac"]["kutu_devam"] < r90["sayac"]["kutu_devam"], (r999["sayac"]["kutu_devam"], r90["sayac"]["kutu_devam"])


def test_bilinmeyen_yontem_hata_verir():
    try:
        calistir(etiket([10]), {"yontem": "yolo"})
    except ValueError as e:
        assert "yolo" in str(e)
    else:
        raise AssertionError("ValueError bekleniyordu")


def test_otomatik_etiketleme_ve_yolo_koduyla_bagi_yok():
    """Ayrılık: bu modül video_etiket / egitim / ultralytics / torch içe aktarmaz."""
    kod = ("import sys, backend.isciler.takip_onizleme; yasak = [m for m in ('backend.isciler.video_etiket', 'backend.isciler.egitim', 'backend.servisler.aktif_ogrenme.oncelik', 'backend.servisler.aktif_ogrenme.kalibrasyon', 'ultralytics', 'torch') "
           "if m in sys.modules]; assert not yasak, yasak; print('temiz')")
    r = subprocess.run([sys.executable, "-c", kod], cwd=str(KOK), capture_output=True, text=True)
    assert r.returncode == 0 and "temiz" in r.stdout, r.stdout + r.stderr
    kaynak = (KOK / "backend" / "isciler" / "takip_onizleme.py").read_text(encoding="utf-8")
    assert "import video_etiket" not in kaynak and "import egitim" not in kaynak and "from ultralytics" not in kaynak


def test_rapor_ve_json_icerigi():
    r, _ = calistir(etiket([10]))
    with tempfile.TemporaryDirectory() as d:
        bilgi = {"video": "x.mp4", "etiket_klasoru": "lbl", "onek": "x", "ayar": {**T.VARSAYILAN}, "cikti_video": None, "haric_sayisi": 3}
        T.analiz_yaz(Path(d) / "analiz", r, bilgi)
        metin = (Path(d) / "analiz" / "takip_raporu.txt").read_text(encoding="utf-8")
        for parca in ("Frame 11:", "önceki etiketli kare (referans): 10", "benzerlik: %", "karar: etiketi devam ettirildi",
                      "3 kare referans alınmadı", "YOLO çalıştırılmadı"):
            assert parca in metin, parca
        j = json.loads((Path(d) / "analiz" / "benzer_kareler.json").read_text(encoding="utf-8"))
        assert j["kareler"][0]["kare"] == 11 and j["kareler"][0]["kutular"][0]["kutu_norm"]
        assert j["model_etiketi_olarak_referans_alinmayan"] == 3
        assert (Path(d) / "analiz" / "atlanan_kareler.json").exists()


def test_etiket_oku_ve_tara():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "vid_f000010.txt").write_text("0 0.5 0.5 0.2 0.2\n1 0.1 0.1 0.1 0.1 0.9\nbozuk satir\n0 0.1 0.1 0.3 0.1 0.3 0.4 0.1 0.4\n", encoding="utf-8")
        (d / "vid_000012.txt").write_text("", encoding="utf-8")
        (d / "baska_f000003.txt").write_text("0 0.5 0.5 0.1 0.1\n", encoding="utf-8")
        (d / "classes.txt").write_text("insan\ntasit\n", encoding="utf-8")
        tara = T.etiketleri_tara(d)
        assert sorted(tara) == ["baska", "vid"] and sorted(tara["vid"]) == [10, 12]
        kutular, bozuk = T.etiket_oku(tara["vid"][10])
        assert len(kutular) == 3 and bozuk == 1
        assert np.allclose(kutular[2]["kutu"], [0.1, 0.1, 0.3, 0.4])   # çokgen -> çevreleyen kutu
        ozet = {o["onek"]: o for o in T.tarama_ozeti(tara, haric={"vid_f000010"})}
        assert ozet["vid"]["adet"] == 2 and ozet["vid"]["bos"] == 1 and ozet["vid"]["haric"] == 1
        assert T.onek_temizle("C:/x/Benim Video (1).MP4") == "Benim_Video_1_"


def _mp4_yaz(yol, kareler_, fps=30):
    import cv2

    w = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
    for _, img in kareler_():
        w.write(img)
    w.release()


def _klasor_ozeti(d):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).rglob("*")) if p.is_file()}


def _calistir_is(d, job):
    (d / "is").mkdir(exist_ok=True)
    job = {"is_dizini": str(d / "is"), **job}
    (d / "is" / "is.json").write_text(json.dumps(job), encoding="utf-8")
    return subprocess.run([sys.executable, "-m", "backend.isciler.takip_onizleme", "--is", str(d / "is" / "is.json")],
                          cwd=str(KOK), capture_output=True, text=True)


def _etiket_yaz(lbl, onek, kareler_):
    for i in kareler_:
        x1, y1, x2, y2 = nesne_kutusu(i)
        (lbl / f"{onek}_f{i:06d}.txt").write_text(f"0 {(x1 + x2) / 2 / W:.6f} {(y1 + y2) / 2 / H:.6f} {(x2 - x1) / W:.6f} {(y2 - y1) / H:.6f}\n", encoding="utf-8")


def test_uctan_uca_mp4_etiket_klasorune_dokunmaz_ve_model_etiketi_referans_olmaz():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        video, lbl, imgs = d / "Test Video.mp4", d / "labels", d / "images"
        lbl.mkdir()
        imgs.mkdir()
        _mp4_yaz(video, kareler())
        (imgs / "dummy.jpg").write_bytes(b"x")
        _etiket_yaz(lbl, "Test_Video", [10, 20, 30])
        (lbl / "classes.txt").write_text("insan\ntasit\n", encoding="utf-8")
        once_lbl, once_img = _klasor_ozeti(lbl), _klasor_ozeti(imgs)
        cikti = d / "output"
        rc = _calistir_is(d, {"cikti": str(cikti), "video": str(video), "etiket_klasoru": str(lbl), "siniflar": ["insan", "tasit"],
                              "haric_stemler": ["Test_Video_f000020"], "ayar": {"olcek_genislik": W}})
        assert rc.returncode == 0, rc.stdout + rc.stderr
        assert (cikti / "etiketli_video.mp4").stat().st_size > 1000
        for ad in ("benzer_kareler.json", "atlanan_kareler.json", "takip_raporu.txt", "kamera_hareketi.json", "bbox_hareketleri.json"):
            assert (cikti / "analiz" / ad).exists(), ad
        j = json.loads((cikti / "analiz" / "benzer_kareler.json").read_text(encoding="utf-8"))
        kareler_ = {k["kare"]: k for k in j["kareler"]}
        assert 20 in kareler_ and kareler_[20]["onceki_etiketli_kare"] == 10   # model etiketi (20) referans alınmadı, 10'dan sürdü
        assert 30 not in kareler_ and 25 in kareler_ and kareler_[25]["onceki_etiketli_kare"] == 10
        assert _klasor_ozeti(lbl) == once_lbl and _klasor_ozeti(imgs) == once_img   # hiçbir şey eklenmedi/değişmedi
        assert not list(lbl.glob("*.json")) and len(list(lbl.glob("*.txt"))) == len(once_lbl)
        import cv2
        cap = cv2.VideoCapture(str(cikti / "etiketli_video.mp4"))
        assert int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) == N
        cap.release()
        ozet = json.loads((d / "is" / "ozet.json").read_text(encoding="utf-8"))
        assert ozet["durum"] == "tamam" and ozet["sayac"]["model_etiketi_atlanan"] == 1


def test_cikti_etiket_klasoru_icinde_olamaz():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        video, lbl = d / "v.mp4", d / "labels"
        lbl.mkdir()
        _mp4_yaz(video, kareler())
        (lbl / "v_f000010.txt").write_text("0 0.5 0.5 0.1 0.1\n", encoding="utf-8")
        rc = _calistir_is(d, {"cikti": str(lbl / "output"), "video": str(video), "etiket_klasoru": str(lbl), "ayar": {}})
        assert rc.returncode == 1
        assert "içinde olamaz" in json.loads((d / "is" / "sonuc.json").read_text(encoding="utf-8"))["mesaj"]
        assert not (lbl / "output").exists()


def test_yanlis_onek_acik_hata_verir():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        video, lbl = d / "v.mp4", d / "labels"
        lbl.mkdir()
        _mp4_yaz(video, kareler())
        (lbl / "a_f000010.txt").write_text("0 0.5 0.5 0.1 0.1\n", encoding="utf-8")
        (lbl / "b_f000010.txt").write_text("0 0.5 0.5 0.1 0.1\n", encoding="utf-8")
        _calistir_is(d, {"cikti": str(d / "o"), "video": str(video), "etiket_klasoru": str(lbl), "ayar": {}})
        s = json.loads((d / "is" / "sonuc.json").read_text(encoding="utf-8"))
        assert s["durum"] == "hata" and "'a'" in s["mesaj"] and "'b'" in s["mesaj"], s


# ------------------------------------------------------------------ kamera hareket telafisi (v4.6.1)
import cv2  # noqa: E402

DW, DH, DN = 640, 360, 36
_DRNG = np.random.default_rng(3)
_DZ = (_DRNG.random((700, 3200)) * 255).astype(np.uint8)
_DZ = cv2.addWeighted(cv2.GaussianBlur(_DZ, (5, 5), 1.2), 0.6,
                      cv2.GaussianBlur((_DRNG.random(_DZ.shape) * 255).astype(np.uint8), (31, 31), 8), 0.6, 0)
_INSAN = (_DRNG.random((24, 12)) * 255).astype(np.uint8)
_ARAC = np.full((18, 36), 40, np.uint8)
_ARAC[:, :4] = 200   # az desenli araç


def drone_kareleri(pan):
    """Drone kamerası her karede 'pan' px sağa, 3 px yukarı gider (sahne görüntüde sola/aşağı kayar).
    İnsan dünyada +2, +1 px/kare yürür; araç dünyada sabittir. Döner: (kaynak, insan_kutusu(i), arac_kutusu(i))."""
    kam = lambda i: (pan * i, -3 * i)   # noqa: E731
    def kutu(dx, dy, d, i):
        x, y = dx - kam(i)[0], dy - kam(i)[1]
        return [x, y, x + d.shape[1], y + d.shape[0]]
    insan = lambda i: kutu(560 + pan * 20 + 2 * (i - 20), 250 + i, _INSAN, i)   # noqa: E731
    arac = lambda i: kutu(600 + pan * 20, 330, _ARAC, i)   # noqa: E731

    def kaynak():
        g = np.random.default_rng(1)
        for i in range(DN):
            cx, cy = kam(i)
            img = _DZ[200 + cy:200 + cy + DH, 100 + cx:100 + cx + DW].astype(np.float64).copy()
            for f, d in ((insan, _INSAN), (arac, _ARAC)):
                x1, y1, x2, y2 = f(i)
                x1, y1, x2, y2 = x1 - 100, y1 - 200, x2 - 100, y2 - 200
                if x1 >= 0 and y1 >= 0 and x2 <= DW and y2 <= DH:
                    img[y1:y2, x1:x2] = d
            yield i, np.dstack([np.clip(img + g.normal(0, 3, img.shape), 0, 255).astype(np.uint8)] * 3)
    kay = lambda f: (lambda i: [a - b for a, b in zip(f(i), (100, 200, 100, 200))])   # noqa: E731
    return kaynak, kay(insan), kay(arac)


def _drone_calistir(pan, ayar):
    kaynak, insan, arac = drone_kareleri(pan)
    et = {20: [{"cls": 0, "kutu": [v / d for v, d in zip(insan(20), (DW, DH, DW, DH))]},
               {"cls": 1, "kutu": [v / d for v, d in zip(arac(20), (DW, DH, DW, DH))]}]}
    r = T.isle(kaynak, et, {"olcek_genislik": DW, "maks_devam": 40, **ayar}, toplam=DN, siniflar=["insan", "tasit"])
    iou = {0: [], 1: []}
    for k in r["benzer"]:
        for x in k["kutular"]:
            if x["karar"] == T.KARAR_DEVAM:
                iou[x["sinif"]].append(T.iou(x["kutu_px"], (insan if x["sinif"] == 0 else arac)(k["kare"])))
    return r, iou


def test_kamera_hareketi_dogru_bulunur():
    r, _ = _drone_calistir(30, {})
    assert r["kamera"], "kamera hareketi kaydı yok"
    for k in r["kamera"]:
        assert k["yontem"] == "orb_afin" and k["guvenilir"], k
        assert abs(k["dx"] - (-30)) < 0.6 and abs(k["dy"] - 3) < 0.6, (k["kare"], k["dx"], k["dy"])
        assert abs(k["olcek"] - 1) < 0.01 and abs(k["aci_derece"]) < 0.3


def test_nesne_hareketi_kamera_hareketinden_ayrilir():
    """İnsan dünyada +2, +1 yürür; kamera -30, +3 kaydırır. Raporda ikisi ayrı görünmeli."""
    r, iou = _drone_calistir(30, {})
    satir = [x["hareket_detay"] for k in r["benzer"] for x in k["kutular"] if x["sinif"] == 0 and x["karar"] == T.KARAR_DEVAM]
    assert len(satir) >= 8
    for hd in satir:
        assert abs(hd["kamera_dx"] + 30) < 0.8 and abs(hd["kamera_dy"] - 3) < 0.8, hd
        assert abs(hd["nesne_dx"] - 2) < 0.6 and abs(hd["nesne_dy"] - 1) < 0.6, hd
        assert hd["bbox_karari"].startswith("bbox güncellendi (kamera + nesne")
    arac = [x["hareket_detay"] for k in r["benzer"] for x in k["kutular"] if x["sinif"] == 1 and x["karar"] == T.KARAR_DEVAM]
    assert arac and all(abs(hd["nesne_dx"]) < 0.6 and abs(hd["nesne_dy"]) < 0.6 for hd in arac)   # duran araç: nesne hareketi ~0
    assert min(iou[0]) >= 0.75 and min(iou[1]) >= 0.75, (min(iou[0]), min(iou[1]))


def test_hizli_panda_telafi_izi_korur_telafisiz_kaybeder():
    _, acik = _drone_calistir(60, {"kamera_telafisi": True})
    _, kapali = _drone_calistir(60, {"kamera_telafisi": False})
    assert len(acik[0]) >= 6 and len(acik[1]) >= 6 and np.mean(acik[0] + acik[1]) >= 0.85, acik
    assert len(kapali[0]) + len(kapali[1]) < len(acik[0]) + len(acik[1]), kapali


def test_kalman_kamera_telafisiyle_calisir():
    _, acik = _drone_calistir(30, {"yontem": "kalman"})
    _, kapali = _drone_calistir(30, {"yontem": "kalman", "kamera_telafisi": False})
    assert len(acik[1]) >= 8 and np.mean(acik[1]) >= 0.85, acik[1]
    assert len(kapali[1]) < len(acik[1])


def test_telafi_kapaliyken_kamera_kaydi_yok_ve_eski_davranis():
    r, _ = calistir(etiket([10]), {"kamera_telafisi": False})
    assert r["kamera"] == [] and r["kamera_telafisi"] is False
    hd = r["benzer"][0]["kutular"][0]["hareket_detay"]
    assert hd["kamera_dx"] is None and hd["nesne_dx"] is None and hd["toplam_dx"] is not None
    assert r["benzer"][0]["kamera_hareketi"] is None


def test_hareketli_nesne_kamera_tahminine_karismaz():
    """İzlenen kutuların içindeki ORB noktaları kamera hesabına girmez."""
    a = {"pts": np.float32([[10, 10], [50, 50], [100, 100]]), "desc": np.zeros((3, 32), np.uint8), "olcek": 1.0}
    k = T.kamera_hareketi(a, a, (200, 200), [[40, 40, 60, 60]], np.zeros((50, 50), np.uint8), np.zeros((50, 50), np.uint8),
                          {**T.VARSAYILAN})
    assert k["eslesme"] <= 2   # (50,50) noktası dışarıda bırakıldı


def test_kamera_analiz_dosyalari_ve_rapor():
    r, _ = _drone_calistir(30, {})
    with tempfile.TemporaryDirectory() as d:
        bilgi = {"video": "x.mp4", "etiket_klasoru": "lbl", "onek": "x", "ayar": {**T.VARSAYILAN}, "cikti_video": None}
        T.analiz_yaz(Path(d) / "analiz", r, bilgi)
        kam = json.loads((Path(d) / "analiz" / "kamera_hareketi.json").read_text(encoding="utf-8"))
        assert kam["kamera_telafisi"] is True and kam["kareler"][0]["kare"] == 21 and kam["kareler"][0]["matris"]
        bb = json.loads((Path(d) / "analiz" / "bbox_hareketleri.json").read_text(encoding="utf-8"))
        s0 = bb["satirlar"][0]
        assert {"kamera_hareketi", "nesne_hareketi", "toplam_hareket", "karar", "gosterildi"} <= set(s0)
        metin = (Path(d) / "analiz" / "takip_raporu.txt").read_text(encoding="utf-8")
        for parca in ("KAMERA HAREKET TELAFİSİ: AÇIK", "Frame 21:", "kamera hareketi: dx: -", "nesne hareketi: dx: +",
                      "bbox güncellendi", "ORB + afin"):
            assert parca in metin, parca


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

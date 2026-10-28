"""v4.7 testleri: video araçları (bölme, kareye bölme) ve model kütüphanesi (results.csv / args.yaml okuma).

Çalıştırma:  python testler/test_v47.py
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from backend.servisler.model import model_kutuphane as MK  # noqa: E402
from backend.isciler import video_araclari as VA  # noqa: E402

W, H, FPS, N = 160, 120, 30, 90


def _video(yol, n=N):
    import cv2

    w = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    for i in range(n):
        img = np.full((H, W, 3), (i * 2) % 256, np.uint8)
        cv2.putText(img, str(i), (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
        w.write(img)
    w.release()


def test_video_bilgisi_ve_onek():
    with tempfile.TemporaryDirectory() as d:
        v = Path(d) / "Benim Video (1).mp4"
        _video(v)
        b = VA.video_bilgisi(v)
        assert b["kare"] == N and b["W"] == W and abs(b["fps"] - FPS) < 0.01 and abs(b["sure_sn"] - 3.0) < 0.05
        assert VA.onek_yap(v.name) == "Benim_Video_1_"


def test_kareye_bol_aralik_ve_zaman():
    with tempfile.TemporaryDirectory() as d:
        v, c = Path(d) / "v.mp4", Path(d) / "kareler ğüş"   # Türkçe karakterli klasör
        _video(v)
        r = VA.kareye_bol(v, c, baslangic=1.0, bitis=2.0, aralik=5, onek="ucus")
        adlar = sorted(p.name for p in c.iterdir())
        assert adlar == [f"ucus_{i:06d}.jpg" for i in range(30, 60, 5)], adlar   # 1. saniye = kare 30
        assert r["yazilan"] == 6 and r["ilk_kare"] == 30 and r["son_kare"] == 59
        import cv2
        img = cv2.imdecode(np.fromfile(str(c / "ucus_000035.jpg"), np.uint8), cv2.IMREAD_COLOR)
        assert img is not None and img.shape[:2] == (H, W)


def test_kareye_bol_her_kare_png():
    with tempfile.TemporaryDirectory() as d:
        v, c = Path(d) / "v.mp4", Path(d) / "k"
        _video(v, 12)
        r = VA.kareye_bol(v, c, bicim="png")
        assert r["yazilan"] == 12 and len(list(c.glob("*.png"))) == 12


def test_video_bol_ffmpeg_ve_opencv():
    import cv2

    with tempfile.TemporaryDirectory() as d:
        v = Path(d) / "v.mp4"
        _video(v)
        hedefler = []
        if shutil.which("ffmpeg"):
            r = VA.video_bol(v, Path(d) / "hassas.mp4", 1.0, 2.0, hassas=True)
            assert "yeniden kodlama" in r["yontem"]
            hedefler.append((Path(d) / "hassas.mp4", 30))
        eski = shutil.which
        VA.shutil.which = lambda *_: None          # ffmpeg yokmuş gibi: OpenCV yolu
        try:
            r = VA.video_bol(v, Path(d) / "cv.mp4", 1.0, 2.0)
        finally:
            VA.shutil.which = eski
        assert "OpenCV" in r["yontem"]
        hedefler.append((Path(d) / "cv.mp4", 30))
        for yol, beklenen in hedefler:
            cap = cv2.VideoCapture(str(yol))
            n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.release()
            assert abs(n - beklenen) <= 1, (yol.name, n)


def test_video_bol_gecersiz_aralik():
    with tempfile.TemporaryDirectory() as d:
        v = Path(d) / "v.mp4"
        _video(v)
        try:
            VA.video_bol(v, Path(d) / "x.mp4", 2.0, 1.0)
        except ValueError as e:
            assert "Bitiş" in str(e)
        else:
            raise AssertionError("ValueError bekleniyordu")


def _kosu(d):
    k = Path(d) / "runs" / "detect" / "train7"
    (k / "weights").mkdir(parents=True)
    (k / "weights" / "best.pt").write_bytes(b"sahte model")
    (k / "results.csv").write_text(
        "                  epoch,      train/box_loss,  metrics/precision(B),     metrics/recall(B),      metrics/mAP50(B),   metrics/mAP50-95(B)\n"
        "                      1,             1.5,                 0.50,                  0.40,                  0.45,                  0.20\n"
        "                      2,             1.2,                 0.90,                  0.88,                  0.93,                  0.61\n"
        "                      3,             1.1,                 0.91,                  0.86,                  0.92,                  0.58\n", encoding="utf-8")
    (k / "args.yaml").write_text("task: detect\nmodel: yolov8s.pt\ndata: C:/veri/hyz.yaml\nepochs: 100\nimgsz: 1280\nbatch: 8\n", encoding="utf-8")
    return k


def test_results_csv_en_iyi_epoch_ultralytics_olcusuyle():
    with tempfile.TemporaryDirectory() as d:
        k = _kosu(d)
        r = MK.sonuclari_oku(k / "results.csv")
        assert r["epoch_sayisi"] == 3 and r["en_iyi"]["epoch"] == 2 and abs(r["en_iyi"]["mAP50"] - 0.93) < 1e-9
        assert r["son"]["epoch"] == 3 and len(r["egri"]) == 3
        a = MK.argumanlari_oku(k / "args.yaml")
        assert a["imgsz"] == "1280" and a["epochs"] == "100" and a["data"] == "C:/veri/hyz.yaml"


def test_model_ekle_kosuyu_bulur_kopyalar_listeler_siler():
    with tempfile.TemporaryDirectory() as d:
        k = _kosu(d)
        kutup = Path(d) / "modeller"
        MK.sinif_adlari, eski = (lambda *_a, **_k: ["insan", "arac"]), MK.sinif_adlari
        try:
            m = MK.ekle(kutup, f'"{k / "weights" / "best.pt"}"', uygulama_siniflari=["insan", "tasit"])
        finally:
            MK.sinif_adlari = eski
        assert m["egitim"]["en_iyi"]["mAP50"] == 0.93 and m["imgsz"] == 1280 and m["ad"] == "train7/best.pt"
        assert m["sinif_uyumu"]["eslesmeyen"] == ["arac"]
        (k / "weights" / "best.pt").unlink()                 # asıl dosya silinse de kopya çalışır
        liste = MK.listele(kutup)
        assert len(liste) == 1 and Path(liste[0]["agirlik"]).read_bytes() == b"sahte model"
        MK.sil(kutup, liste[0]["kimlik"])
        assert MK.listele(kutup) == []


def test_model_ekle_hatalar():
    with tempfile.TemporaryDirectory() as d:
        for yol, parca in ((Path(d) / "yok.pt", "bulunamadı"), (Path(d) / "a.txt", ".pt")):
            if parca == ".pt":
                yol.write_text("x")
            try:
                MK.ekle(Path(d) / "m", yol)
            except ValueError as e:
                assert parca in str(e), e
            else:
                raise AssertionError("ValueError bekleniyordu")


def test_araclar_etiket_ve_yolo_koduna_bagli_degil():
    import subprocess
    kod = ("import sys; from backend.isciler import video_araclari; from backend.servisler.model import model_kutuphane; yasak=[m for m in ('ultralytics','torch','backend.isciler.video_etiket','backend.isciler.egitim') if m in sys.modules];"
           "assert not yasak, yasak; print('temiz')")
    r = subprocess.run([sys.executable, "-c", kod], cwd=str(KOK), capture_output=True, text=True)
    assert r.returncode == 0 and "temiz" in r.stdout, r.stdout + r.stderr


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

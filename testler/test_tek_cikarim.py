"""Ortak çıkarım, ad eşleme, HTTP reddi ve pipeline kütüphane kaydı."""
import json
from pathlib import Path

import numpy as np
import pytest

from backend.utils.cikarim import cikarim_ayari, sinif_eslemesi


def test_esleme_indekse_dusmez():
    assert sinif_eslemesi({0: "person", 1: "tasit", 2: "INSAN"}, ["insan", "tasit"]) == {0: None, 1: 1, 2: 0}
    assert sinif_eslemesi(["person", "bicycle"], ["insan", "tasit"]) == {0: None, 1: None}


def test_karar_meta_ve_acik_ayar():
    assert cikarim_ayari({}) == dict(tam_kare=True, imgsz=640, on_genislik=0, parca=None, conf=.25, iou=.7)
    k = cikarim_ayari(dict(tam_kare=False, imgsz=960, genislik=1280))
    assert k["parca"] == 960 and k["on_genislik"] == 1280
    assert cikarim_ayari(dict(genislik=1280), dict(on_genislik=0))["on_genislik"] == 0


@pytest.mark.parametrize("meta", [dict(tam_kare=True, imgsz=640, genislik=0),
                                   dict(tam_kare=True, imgsz=640, genislik=480),
                                   dict(tam_kare=False, imgsz=640, genislik=0)])
def test_gercek_model_dort_yol_ayni(meta):
    ultra = pytest.importorskip("ultralytics")
    root = Path(__file__).resolve().parents[1]
    agirlik = next((root / n for n in ("yolov8n.pt", "yolo11n.pt") if (root / n).is_file()), None)
    if agirlik is None:
        pytest.skip("Yerel küçük model yok; indirme yapılmaz.")
    resim = Path(ultra.__file__).parent / "assets/bus.jpg"
    if not resim.is_file():
        pytest.skip("Paketin bus.jpg örneği yok.")
    from backend.isciler.kare_secim import kare_tahmin
    from backend.isciler.video_etiket import yolo_fonksiyonlari
    from backend.servisler.model.sahi_engine import goruntu_oku, normal_tahmin
    from scripts.cikarim_karsilastir import oneri_modeli, oneri_kutular, sozluk_kutular
    model = ultra.YOLO(str(agirlik))
    import torch
    cihaz = "cuda:0" if torch.cuda.is_available() else "cpu"
    model.to(cihaz)
    siniflar = list(model.names.values())
    img = goruntu_oku(resim)
    isci = oneri_modeli(siniflar, meta)
    isci.cihaz = cihaz
    beklenen = oneri_kutular(isci, model, img)
    video, _ = yolo_fonksiyonlari(str(agirlik), {"model_meta": meta, "takip": False,
                                               "guven": .25, "nms_iou": .7}, siniflar, cihaz)
    yollar = [[(c, g, *b) for _, c, g, b in video(img, 0)],
              sozluk_kutular(kare_tahmin(model, img, meta)),
              sozluk_kutular(normal_tahmin(model, img, meta=meta))]
    assert beklenen
    for kutular in yollar:
        np.testing.assert_allclose(kutular, beklenen, atol=1e-5)


def test_video_eslesmeyen_model_400(tmp_path, yama):
    import app
    from backend.api import video_etiket as api
    video, agirlik = tmp_path / "video.mp4", tmp_path / "best.pt"
    video.write_bytes(b"video")
    agirlik.write_bytes(b"model")
    (tmp_path / "meta.json").write_text(json.dumps({"yol": str(video)}))
    yama("gpu_mesgul", lambda: None, kaynak="backend.api.egitim_pipeline")
    yama("video_dizini", lambda *a: tmp_path)
    yama("_video_id", lambda x: x)
    yama("read_classes", lambda: ["insan", "tasit"])
    yama("agirlik", lambda: {"kaynak": "hazir", "yol": str(agirlik), "ad": "yolov8n.pt",
                             "sinif_adlari": ["person", "bicycle"]}, kaynak="backend.servisler.model.aktif")
    r = app.app.test_client().post("/api/video_etiket/baslat", json={"vid": "ornek"})
    assert r.status_code == 400
    assert "hazır COCO" in r.get_json()["error"]
    assert "insan, tasit" in r.get_json()["error"]


def test_pipeline_kutuphaneye_kaydeder(tmp_path, yama):
    from backend.servisler.egitim import egitim_pipeline as ep
    from backend.servisler.model import model_kutuphane as mk
    agirlik = tmp_path / "best.pt"
    agirlik.write_bytes(b"taklit egitim agirligi")
    class HafifPipeline(ep.EgitimPipeline):
        def _veri_hazirla(self): return {"yaml_yolu": "test.yaml"}
        def _egit(self, yol): return agirlik
        def _test_ve_metrikler(self, *a): return {}
        def _rapor_olustur(self, *a): return "deneme"
    yama("EgitimPipeline", HafifPipeline, kaynak="backend.servisler.egitim.egitim_pipeline")
    yama("sinif_adlari", lambda *a: ["insan", "tasit"], kaynak="backend.servisler.model.model_kutuphane")
    result = ep.EgitimPipeline(dict(model="yolov8n.pt", imgsz=960, genislik=1280,
                                   siniflar=["insan", "tasit"], cikti_klasoru=str(tmp_path))).calistir()
    assert result["basarili"], result
    kayit, = mk.listele(tmp_path / "modeller")
    assert kayit["tam_kare"] is True and kayit["imgsz"] == 960 and kayit["genislik"] == 1280
    assert "Pipeline" in kayit["ad"] and kayit["kimlik"] == result["kutuphane_kimlik"]


def test_pt_sinif_adlari_torch_yuklemeden_okur(tmp_path):
    from backend.utils.cikarim import pt_sinif_adlari
    root = Path(__file__).resolve().parents[1]
    agirlik = next((root / n for n in ("yolov8n.pt", "yolo11n.pt") if (root / n).is_file()), None)
    if agirlik is None:
        pytest.skip("küçük YOLO ağırlığı yok")
    adlar = pt_sinif_adlari(agirlik)
    assert len(adlar) == 80 and adlar[:2] == ["person", "bicycle"]
    sahte = tmp_path / "sahte.pt"
    sahte.write_bytes(b"pt degil")
    assert pt_sinif_adlari(sahte) is None   # zip değil: alt süreç açılmadan None


def test_vektor_kancasi_gercek_modelde_tetiklenir():
    # Ultralytics 8.4: ilk predict ağı AutoBackend içinde ayrı nesneye taşır; kanca eski `model.model`e bağlanınca
    # hiç tetiklenmiyordu ("YOLO omurga vektörü alınamadı"; Akıllı seç ve 100→100 deneyi gerçek modelde düşüyordu).
    ultra = pytest.importorskip("ultralytics")
    from backend.servisler.video.kare_vektor import YoloVektorHook
    from backend.utils.cikarim import tahmin_et
    root = Path(__file__).resolve().parents[1]
    agirlik = next((root / n for n in ("yolov8n.pt", "yolo11n.pt") if (root / n).is_file()), None)
    if agirlik is None:
        pytest.skip("küçük YOLO ağırlığı yok")
    model = ultra.YOLO(str(agirlik))
    img = np.zeros((320, 480, 3), dtype=np.uint8)
    karar = cikarim_ayari({"tam_kare": True, "imgsz": 320})
    tahmin_et(model, img, karar, device="cpu")
    with YoloVektorHook(model) as h:
        h.sifirla()
        tahmin_et(model, img, karar, device="cpu")
        v = h.al()
    assert v.ndim == 1 and abs(float(np.linalg.norm(v)) - 1) < 1e-4

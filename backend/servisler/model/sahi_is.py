"""SAHI (dilimli çıkarım) karşılaştırma işi: arka planda çalıştırma ve önizleme resmi.
Refactor Adım 4'te app.py'den taşındı."""
import json

from backend.cekirdek import durum as st
from backend.cekirdek.config import AGIRLIK_KLASORU
from backend.utils import ortak as O


def _sahi_onizleme(model_obj, yol, sahi):
    import base64
    import cv2
    kare = cv2.imread(str(yol))
    if kare is None:
        return None
    adlar = getattr(model_obj, "names", {})
    for kutu in sahi.get("kutular", []):
        x1, y1, x2, y2 = (int(v) for v in (kutu["x1"], kutu["y1"], kutu["x2"], kutu["y2"]))
        cv2.rectangle(kare, (x1, y1), (x2, y2), (40, 210, 110), 2)
        sinif = adlar.get(kutu["cls"], str(kutu["cls"])) if isinstance(adlar, dict) else str(kutu["cls"])
        cv2.putText(kare, f"{sinif} {kutu['score']:.2f}", (x1, max(18, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (40, 210, 110), 2)
    h, w = kare.shape[:2]
    if w > 1400:
        kare = cv2.resize(kare, (1400, int(h * 1400 / w)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", kare, [cv2.IMWRITE_JPEG_QUALITY, 86])
    return "data:image/jpeg;base64," + base64.b64encode(buf).decode("ascii") if ok else None


def _sahi_calistir(model_yolu, girdi, goruntuler, tile, overlap, conf, imgsz, log):
    """SAHI karşılaştırmasını arka planda çalıştırır. log: route'un verdiği app.logger."""
    try:
        from ultralytics import YOLO
        from backend.servisler.model.sahi_engine import sahi_vs_normal
        model_obj = YOLO(O.yerel_model(model_yolu, AGIRLIK_KLASORU))   # düz ad önce weights/ altında aranır
        detaylar, ilk_sahi = [], None
        for k, yol in enumerate(goruntuler):
            with st.SAHI_KILIT:
                if st.SAHI_IS["iptal"]:
                    break
                st.SAHI_IS.update(i=k, ad=yol.name)
            rapor, sahi = sahi_vs_normal(model_yolu, str(yol), tile, overlap, conf, imgsz, model_obj=model_obj)
            detaylar.append({"ad": yol.name, **rapor})
            if ilk_sahi is None:
                ilk_sahi = (yol, sahi)
        iptal = st.SAHI_IS["iptal"]
        rapor = {
            "goruntu_sayisi": len(detaylar),
            "normal_kutu": sum(x["normal_kutu"] for x in detaylar),
            "sahi_kutu": sum(x["sahi_kutu"] for x in detaylar),
            "tile_sayisi": sum(x["tile_sayisi"] for x in detaylar),
            "tile": tile, "overlap": overlap, "iptal_edildi": iptal,
        }
        sonuc_dosyasi = (girdi if girdi.is_dir() else goruntuler[0].parent) / "sahi_rapor.json"
        try:
            sonuc_dosyasi.write_text(json.dumps({"rapor": rapor, "gorseller": detaylar}, ensure_ascii=False, indent=2), encoding="utf-8")
            rapor_yolu = str(sonuc_dosyasi)
        except OSError:
            log.warning("SAHI raporu diske yazilamadi: %s", sonuc_dosyasi)
            rapor_yolu = "Rapor dosyası yazılamadı; sonuçlar ekranda gösteriliyor."
        onizleme = _sahi_onizleme(model_obj, *ilk_sahi) if ilk_sahi else None
        sonuc = {"ok": True, "rapor": rapor, "gorseller": detaylar, "onizleme": onizleme, "rapor_yolu": rapor_yolu}
        with st.SAHI_KILIT:
            st.SAHI_IS.update(calisiyor=False, i=len(detaylar), sonuc=sonuc)
    except Exception as e:  # noqa: BLE001
        log.exception("SAHI analizi başarısız")
        with st.SAHI_KILIT:
            st.SAHI_IS.update(calisiyor=False, hata=str(e))

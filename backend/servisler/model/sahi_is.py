"""SAHI (dilimli çıkarım) karşılaştırma işi: arka planda çalıştırma ve önizleme resmi.
Refactor Adım 4'te app.py'den taşındı.

v5.15 opsiyonel eklentiler (`ayar` sözlüğü; hepsi kapalıyken v5.14 çıktısının aynısı üretilir):
  secenek        : sahi_engine seçenekleri (tam_kare, birlestirme, metrik, sinif_bazli, esik)
  dogruluk       : etiket varsa normal/SAHI için TP/FP/FN, precision, recall, F1
  etiket_klasoru : etiketlerin ayrı bir klasörde olduğu durumlar için (boşsa otomatik aranır)
  iou_esik       : doğruluk eşleştirmesinde IoU eşiği
  onizleme       : her görüntünün kutuları <çalışma>/sahi_onizleme/*.jsonl'e yazılır (bellekte yalnızca satır
                   ofsetleri), /api/sahi/onizleme istenen satırı okuyup görüntüyü çizer
  detayli        : sınıf ve boyut dağılımı, model adı, süre bilgisi ve sahi_rapor.csv
"""
import csv
import io
import json
import time
from datetime import datetime
from pathlib import Path

from backend.cekirdek import durum as st
from backend.cekirdek.config import AGIRLIK_KLASORU
from backend.depolama.calisma import calisma
from backend.utils import ortak as O

VARSAYILAN_AYAR = {"secenek": None, "dogruluk": False, "etiket_klasoru": None, "iou_esik": 0.5,
                   "onizleme": False, "detayli": False}

RENK = {"normal": (235, 150, 40), "sahi": (40, 210, 110), "etiket": (0, 215, 255), "izgara": (180, 180, 180)}


def _oku(yol):
    """Türkçe karakterli yollarda da çalışan okuma (sahi_engine.goruntu_oku ile aynı; testlerde motor sahte olabilir)."""
    import cv2
    import numpy as np
    try:
        veri = np.fromfile(str(yol), dtype=np.uint8)
    except OSError:
        return None
    return cv2.imdecode(veri, cv2.IMREAD_COLOR) if veri.size else None


def _ad(adlar, cls):
    if isinstance(adlar, dict):
        return str(adlar.get(cls, cls))
    if isinstance(adlar, (list, tuple)) and 0 <= cls < len(adlar):
        return str(adlar[cls])
    return str(cls)


def _jpeg_data_url(kare, genislik=1400):
    import base64
    import cv2
    h, w = kare.shape[:2]
    if genislik and w > genislik:
        kare = cv2.resize(kare, (genislik, int(h * genislik / w)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", kare, [cv2.IMWRITE_JPEG_QUALITY, 86])
    return "data:image/jpeg;base64," + base64.b64encode(buf).decode("ascii") if ok else None


def _kutulari_ciz(kare, kutular, renk, adlar=None, kalinlik=2, yazi=True):
    import cv2
    for kutu in kutular:
        x1, y1, x2, y2 = (int(round(v)) for v in (kutu["x1"], kutu["y1"], kutu["x2"], kutu["y2"]))
        cv2.rectangle(kare, (x1, y1), (x2, y2), renk, kalinlik)
        if yazi:
            metin = _ad(adlar, kutu["cls"]) + (f" {kutu['score']:.2f}" if kutu.get("score", 1.0) < 1.0 else "")
            cv2.putText(kare, metin, (x1, max(18, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, renk, 2)


def _sahi_onizleme(model_obj, yol, sahi):
    """v5.14 önizlemesi: ilk görüntü, yalnızca SAHI kutuları (yeşil)."""
    kare = _oku(yol)
    if kare is None:
        return None
    _kutulari_ciz(kare, sahi.get("kutular", []), RENK["sahi"], getattr(model_obj, "names", {}))
    return _jpeg_data_url(kare)


def onizleme_ciz(kayit, katmanlar, adlar=None, tile=1024, overlap=0.2, genislik=1400):
    """Saklanan kutularla bir görüntüyü çizer. katmanlar: {'normal','sahi','etiket','izgara'} alt kümesi.

    Renkler: normal tahmin mavi, SAHI yeşil, etiket (gerçek) sarı; ızgara gri ince çizgi.
    """
    import cv2
    kare = _oku(kayit["yol"])
    if kare is None:
        return None
    H, W = kare.shape[:2]
    kal = max(2, int(round(W / 1400)) + 1)   # 4K'da küçültülünce çizgiler kaybolmasın
    if "izgara" in katmanlar:
        from backend.servisler.model.sahi_engine import parca_baslangiclari
        for y in parca_baslangiclari(H, tile, overlap):
            for x in parca_baslangiclari(W, tile, overlap):
                cv2.rectangle(kare, (x, y), (min(W, x + tile) - 1, min(H, y + tile) - 1), RENK["izgara"], 1)
    # çizim sırası: etiket en kalın/altta, SAHI ortada, normal en ince/üstte → üst üste binen kutular ayırt edilir
    if "etiket" in katmanlar and kayit.get("gercek"):
        _kutulari_ciz(kare, kayit["gercek"], RENK["etiket"], adlar, kal + 3, yazi=False)
    if "sahi" in katmanlar:
        _kutulari_ciz(kare, kayit.get("sahi") or [], RENK["sahi"], adlar, kal + 1)
    if "normal" in katmanlar:
        _kutulari_ciz(kare, kayit.get("normal") or [], RENK["normal"], adlar, max(1, kal - 1))
    return _jpeg_data_url(kare, genislik)


CSV_ALANLAR = ["ad", "normal_kutu", "sahi_kutu", "tile_sayisi", "etiket", "normal_tp", "normal_fp", "normal_fn",
               "sahi_tp", "sahi_fp", "sahi_fn", "sure_ms"]


def csv_metni(detaylar):
    """Görüntü bazında CSV. Ayraç ';' (Türkçe Excel ondalık virgül kullandığı için), UTF-8 BOM ile."""
    tampon = io.StringIO()
    alanlar = [a for a in CSV_ALANLAR if any(a in d for d in detaylar)] or CSV_ALANLAR[:4]
    yaz = csv.DictWriter(tampon, fieldnames=alanlar, delimiter=";", extrasaction="ignore", lineterminator="\r\n")
    yaz.writeheader()
    for d in detaylar:
        yaz.writerow({a: d.get(a, "") for a in alanlar})
    return "﻿" + tampon.getvalue()


def _dagilim_ekle(dagilim, kutular, alan, adlar):
    from backend.servisler.model.sahi_degerlendirme import boyut_grubu
    for k in kutular:
        dagilim["sinif"].setdefault(_ad(adlar, k["cls"]), {"normal": 0, "sahi": 0})[alan] += 1
        dagilim["boyut"][alan][boyut_grubu(k)] += 1


def _onizleme_ac():
    """Önizleme kutuları için yeni bir JSONL dosyası açar; önceki analizin dosyaları silinir.

    Kutular eskiden st.SAHI_IS["kutular"]'da bütün analiz boyunca birikip bir sonraki analize kadar bellekte
    kalıyordu: binlerce görüntülük klasörde sunucu belleği gereksiz yere doluyordu. Artık her görüntü yazılır
    yazılmaz diske gider; bellekte görüntü başına bir sayı (satırın başladığı yer) kalır."""
    klasor = calisma("sahi_onizleme")
    klasor.mkdir(parents=True, exist_ok=True)
    for eski in klasor.glob("*.jsonl"):
        try:
            eski.unlink()
        except OSError:
            pass   # o an okunuyorsa (Windows) bir sonraki analizde silinir
    yol = klasor / f"{time.time_ns()}.jsonl"
    return {"dosya": str(yol), "f": open(yol, "wb"), "ofsetler": []}


def _onizleme_yaz(on, kayit):
    on["ofsetler"].append(on["f"].tell())
    on["f"].write((json.dumps(kayit, ensure_ascii=False) + "\n").encode("utf-8"))


def onizleme_kaydi(k, i):
    """Önizleme kaydı i'yi diskten okur (k: st.SAHI_IS["kutular"]). Dosya gitmiş ya da bozuksa None."""
    try:
        with open(k["dosya"], "rb") as f:
            f.seek(k["ofsetler"][i])
            return json.loads(f.readline())
    except (OSError, ValueError, IndexError, KeyError):
        return None


def _sahi_calistir(model_yolu, girdi, goruntuler, tile, overlap, conf, imgsz, log, ayar=None):
    """SAHI karşılaştırmasını arka planda çalıştırır. log: route'un verdiği app.logger."""
    a = {**VARSAYILAN_AYAR, **(ayar or {})}
    on = None
    try:
        from ultralytics import YOLO
        from backend.servisler.model.sahi_engine import sahi_vs_normal
        from backend.servisler.model import sahi_degerlendirme as D
        bas = time.time()
        model_obj = YOLO(O.yerel_model(model_yolu, AGIRLIK_KLASORU))   # düz ad önce weights/ altında aranır
        adlar = getattr(model_obj, "names", {})
        ek = {"secenek": a["secenek"]} if a["secenek"] else {}   # seçenek yoksa çağrı v5.14'teki gibi kalır
        from backend.servisler.model import model_kutuphane as MK
        yol = Path(O.yerel_model(model_yolu, AGIRLIK_KLASORU)).resolve()
        meta = O.json_oku(yol.parent / "meta.json")
        if not meta:
            meta = next((m for m in MK.listele(calisma("modeller"))
                         if any(Path(m[k]).resolve() == yol for k in ("agirlik", "kaynak") if m.get(k))), None)
        if meta:
            ek["meta"] = meta
        etiket_klasoru = Path(a["etiket_klasoru"]).expanduser() if a["etiket_klasoru"] else None
        detaylar, ilk_sahi = [], None
        on = _onizleme_ac() if a["onizleme"] else None
        toplam = {"normal": D.bos_sayac(), "sahi": D.bos_sayac()}
        etiketli = etiketsiz = 0
        dagilim = {"sinif": {}, "boyut": {"normal": {b: 0 for b in D.BOYUTLAR}, "sahi": {b: 0 for b in D.BOYUTLAR}}}
        for k, yol in enumerate(goruntuler):
            with st.SAHI_KILIT:
                if st.SAHI_IS["iptal"]:
                    break
                st.SAHI_IS.update(i=k, ad=yol.name)
            t0 = time.time()
            rapor, sahi = sahi_vs_normal(model_yolu, str(yol), tile, overlap, conf, imgsz, model_obj=model_obj, **ek)
            satir = {"ad": yol.name, **rapor}
            normal_k = sahi.get("normal_kutular") or []
            sahi_k = sahi.get("kutular") or []
            gercek = None
            if a["dogruluk"]:
                etiket = D.etiket_yolu_bul(yol, etiket_klasoru)
                if etiket is None:
                    etiketsiz += 1
                else:
                    boyut = sahi.get("boyut")
                    if not boyut:
                        img = _oku(yol)
                        boyut = [img.shape[1], img.shape[0]] if img is not None else None
                    if boyut:
                        etiketli += 1
                        gercek = D.etiket_oku(etiket, boyut[0], boyut[1])
                        sn = D.eslestir(normal_k, gercek, a["iou_esik"])
                        ss = D.eslestir(sahi_k, gercek, a["iou_esik"])
                        D.topla(toplam["normal"], sn)
                        D.topla(toplam["sahi"], ss)
                        satir.update(etiket=len(gercek), normal_tp=sn["tp"], normal_fp=sn["fp"], normal_fn=sn["fn"],
                                     sahi_tp=ss["tp"], sahi_fp=ss["fp"], sahi_fn=ss["fn"])
            if a["detayli"]:
                _dagilim_ekle(dagilim, normal_k, "normal", adlar)
                _dagilim_ekle(dagilim, sahi_k, "sahi", adlar)
                satir["sure_ms"] = round((time.time() - t0) * 1000)
            if on:
                _onizleme_yaz(on, {"yol": str(yol), "normal": normal_k, "sahi": sahi_k, "gercek": gercek})
            detaylar.append(satir)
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
        if a["secenek"]:
            rapor["secenek"] = a["secenek"]
        if a["dogruluk"]:
            rapor["dogruluk"] = {"etiketli_goruntu": etiketli, "etiketsiz_goruntu": etiketsiz,
                                 "iou_esik": a["iou_esik"],
                                 "normal": D.ozetle(toplam["normal"]), "sahi": D.ozetle(toplam["sahi"])}
        if a["detayli"]:
            sure = time.time() - bas
            rapor["detay"] = {
                "model": Path(str(model_yolu)).name, "model_yolu": str(model_yolu),
                "tarih": datetime.now().isoformat(timespec="seconds"),
                "sure_sn": round(sure, 1), "goruntu_basi_sn": round(sure / len(detaylar), 2) if detaylar else None,
                "conf": conf, "imgsz": imgsz,
                "sinif": dict(sorted(dagilim["sinif"].items(), key=lambda kv: -kv[1]["sahi"])),
                "boyut": dagilim["boyut"],
            }
        klasor = girdi if girdi.is_dir() else goruntuler[0].parent
        sonuc_dosyasi = klasor / "sahi_rapor.json"
        try:
            sonuc_dosyasi.write_text(json.dumps({"rapor": rapor, "gorseller": detaylar}, ensure_ascii=False, indent=2), encoding="utf-8")
            rapor_yolu = str(sonuc_dosyasi)
        except OSError:
            log.warning("SAHI raporu diske yazilamadi: %s", sonuc_dosyasi)
            rapor_yolu = "Rapor dosyası yazılamadı; sonuçlar ekranda gösteriliyor."
        csv_yolu = None
        if a["detayli"]:
            try:
                (klasor / "sahi_rapor.csv").write_text(csv_metni(detaylar), encoding="utf-8")
                csv_yolu = str(klasor / "sahi_rapor.csv")
            except OSError:
                log.warning("SAHI CSV raporu diske yazilamadi: %s", klasor)
        onizleme = _sahi_onizleme(model_obj, *ilk_sahi) if ilk_sahi else None
        sonuc = {"ok": True, "rapor": rapor, "gorseller": detaylar, "onizleme": onizleme, "rapor_yolu": rapor_yolu}
        if csv_yolu:
            sonuc["csv_yolu"] = csv_yolu
        if a["onizleme"]:
            sonuc["onizleme_var"] = True
        if on:
            on["f"].close()   # okuyucular tamamlanmış dosyayı görsün
        with st.SAHI_KILIT:
            st.SAHI_IS.update(calisiyor=False, i=len(detaylar), sonuc=sonuc,
                              kutular={"dosya": on["dosya"], "ofsetler": on["ofsetler"], "adlar": adlar,
                                       "tile": tile, "overlap": overlap} if on else None)
    except Exception as e:  # noqa: BLE001
        log.exception("SAHI analizi başarısız")
        with st.SAHI_KILIT:
            st.SAHI_IS.update(calisiyor=False, hata=str(e))
    finally:
        if on and not on["f"].closed:
            on["f"].close()

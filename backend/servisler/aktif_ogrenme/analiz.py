"""Kılavuz analizi: test tahmini sürecinin durumu, bitişinin izlenmesi ve sonuçların hesabı.
Refactor Adım 4'te app.py'den taşındı."""
import time

import numpy as np

from backend.cekirdek import durum as st
from backend.depolama.calisma import _tur_dizini, calisma
from backend.depolama.etiketler import label_path
from backend.servisler.aktif_ogrenme import kalibrasyon as K
from backend.utils import ortak as O


def analiz_durumu():
    """Kılavuz için test tahmini işinin durumu (sunucu kilidi tutulurken çağrılır)."""
    if st.ANALIZ["proc"] is not None:
        d = O.json_oku(calisma("analiz_durumu.json"), {}) or {}
        return {"calisiyor": True, "tur": st.ANALIZ["tur"], "ilerleme": d.get("ilerleme"), "mesaj": d.get("mesaj", "Başlatılıyor"),
                "gecen_sn": round(time.time() - st.ANALIZ["baslangic"])}
    return {"calisiyor": False, "hata": st.ANALIZ["hata"]}


def analiz_kontrol():
    p = st.ANALIZ["proc"]
    if p is None or p.poll() is None:
        return
    try:
        st.ANALIZ["log"].close()
    except Exception:  # noqa: BLE001
        pass
    sonuc = O.json_oku(_tur_dizini(st.ANALIZ["tur"]) / "analiz_sonuc.json", {}) or {}
    st.ANALIZ["hata"] = None if sonuc.get("durum") == "tamam" else (sonuc.get("mesaj") or f"Analiz süreci kapandı (kod {p.returncode}).")
    print(f"[Kılavuz] Tur {st.ANALIZ['tur']} test tahmini: {sonuc.get('durum', 'hata')}")
    st.ANALIZ.update(proc=None, log=None)


def _analiz_hesapla(tur, temiz, ayar, siniflar):
    """test_tahmin.json + güncel test etiketlerinden ayrıntılı ölçüm. Etiket ya da ayar değişmedikçe önbellekten."""
    yol = _tur_dizini(tur) / "test_tahmin.json"
    try:
        dosya_bilgi = yol.stat()
    except OSError:
        return None
    veri = O.json_oku(yol, {}) or {}
    kareler = veri.get("kareler", {})
    imza = []
    for ad in kareler:
        try:
            imza.append(label_path(ad).stat().st_mtime_ns)
        except OSError:
            imza.append(0)
    nc = len(siniflar)
    conf = float(ayar["conf_on_etiket"])
    kal_veri = O.json_oku(_tur_dizini(tur) / "kalibrasyon.json", {}) or {}
    kal = K.SinifKalibratoru.sozlukten(kal_veri.get("kalibrator")) if kal_veri.get("uygulandi") else None
    anahtar = (tur, temiz, dosya_bilgi.st_mtime_ns, tuple(imza), nc, float(ayar["oneri_nms"]), bool(ayar["grup_filtre"]), conf)
    if anahtar in st._ANALIZ_ONB:
        return st._ANALIZ_ONB[anahtar]
    tahmin, gercek = {}, {}
    for ad, k in kareler.items():
        lp = label_path(ad)
        if not lp.exists():
            continue
        gercek[ad] = O.etiket_piksel(lp, k["w"], k["h"], nc)
        a = np.asarray(k.get("k") or np.zeros((0, 6)), dtype=np.float64).reshape(-1, 6)
        b, sk, c = a[:, :4], a[:, 5], a[:, 4].astype(np.int64)
        if temiz:
            b, sk, c = O.oneri_temizle(b, sk, c, nms_iou=float(ayar["oneri_nms"]), grup=bool(ayar["grup_filtre"]))
            if kal is not None:   # öneriler bu ölçekte gösteriliyor; Kılavuz'daki eşik de aynı ölçekte olmalı
                sk = kal.donustur(sk, c)
        tahmin[ad] = (b, sk, c)
    if not gercek:
        return None
    es = O.sinif_eslesmeleri(tahmin, gercek, nc)
    m = O.olcutler(es, conf, ayrinti=True)
    if m:
        m["conf"] = conf
        m["kalibre_olcek"] = kal is not None and temiz
        m["karisiklik"] = O.karisiklik(tahmin, gercek, nc, conf=conf)
        m["karisiklik_esik"] = {f"{t:.2f}": O.karisiklik(tahmin, gercek, nc, conf=t) for t in O.ESIKLER}
        m["test_kare"] = len(gercek)
        m["kutu_ortalama"] = round(sum(len(v[1]) for v in gercek.values()) / len(gercek), 2)
    if len(st._ANALIZ_ONB) > 16:
        st._ANALIZ_ONB.clear()
    st._ANALIZ_ONB[anahtar] = m
    return m

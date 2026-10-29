"""Veri seti uçları: durum, seçim, klasör seçici, yollar, dataset sağlığı ve rapor.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import os
from pathlib import Path

from flask import Blueprint, jsonify, request

from backend.api.egitim_pipeline import WEB_ISLER, gpu_mesgul
from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.depolama.siniflar import read_classes
from backend.depolama.veri_klasoru import veri_klasoru_kaydet
from backend.servisler.aktif_ogrenme.test_seti import basarili_turlar, sayimlar
from backend.servisler.ayarlar import ayarlar_oku
from backend.servisler.egitim import egitim_gecmisi as EGECMISI
from backend.servisler.egitim.tur import egitim_kayitlari, veri_bolumu
from backend.servisler.veri.veri_seti import _veri_goruntuleri_kontrol, veri_seti_yukle
from backend.utils import ortak as O
from backend.utils.pencere import _klasor_penceresi

bp = Blueprint("veri_seti", __name__)


@bp.get("/api/yollar")
def yollar():
    """Kılavuz'daki komutlar kopyala-yapıştır hazır olsun diye bu bilgisayardaki gerçek yollar (yalnızca yönetici)."""
    if not st.CFG.get("images"):
        return jsonify(uygulama=str(BASE), images="", labels="", calisma="", port=st.CFG.get("port", 5000),
                       son_tur=None, model="")
    with st.KILIT:
        son = (basarili_turlar() or [{}])[-1].get("tur") or (st.DURUM.get("turlar") or [{}])[-1].get("tur")
        return jsonify(uygulama=str(BASE), images=str(st.CFG["images"]), labels=str(st.CFG["labels"]),
                       calisma=str(st.CFG["calisma"]), port=st.CFG.get("port", 5000), son_tur=son,
                       model=ayarlar_oku()["model"])


@bp.get("/api/rapor")
def rapor():
    with st.KILIT:
        return jsonify(turlar=st.DURUM.get("turlar", []), egitim_ozeti=EGECMISI.ozet(egitim_kayitlari()), siniflar=read_classes(), bolum=veri_bolumu(ayarlar_oku()),
                       ayarlar={k: ayarlar_oku()[k] for k in ("conf_on_etiket", "model", "tur_epoch", "ilk_epoch")})


@bp.get("/api/veri_seti/durum")
def api_veri_seti_durum():
    if not st.CFG.get("configured") or not st.CFG.get("images"):
        return jsonify(configured=False)
    try:
        s = sayimlar()
    except Exception:
        s = {}
    return jsonify(configured=True, images=str(st.CFG["images"]), labels=str(st.CFG["labels"]),
                   classes=str(st.CFG["classes"]), calisma=str(st.CFG["calisma"]),
                   mod=st.CFG.get("veri_modu", "ayni"), toplam=s.get("toplam", 0))


@bp.post("/api/klasor_sec")
def api_klasor_sec():
    """Genel klasör seçici (PAKET 1): veri klasörü ayarında kullanılır."""
    veri = request.get_json(silent=True) or {}
    baslik = str(veri.get("baslik") or "Klasör seç")[:120]
    try:
        yol = _klasor_penceresi(baslik)
    except Exception as e:  # noqa: BLE001
        return jsonify(error=str(e)), 500
    if not yol:
        return jsonify(ok=False, iptal=True)
    return jsonify(ok=True, yol=str(Path(yol).resolve()))


@bp.post("/api/veri_seti/sec")
def api_veri_seti_sec():
    """Veri klasörü seçimi (PAKET 1). Üç düzen:
    yolo  → seçilen klasörde images/ + labels/ alt klasörleri vardır
    ayri  → görüntü ve etiket klasörleri ayrı seçilir (images + labels alanları)
    ayni  → görüntüler ve etiketler aynı klasördedir
    mod verilmezse eski davranış korunur: tek yol verilirse otomatik algılanır,
    hiçbir şey verilmezse dosya penceresi açılır."""
    if gpu_mesgul() or (globals().get("WEB_ISLER") and WEB_ISLER.active("dataset")):
        return jsonify(error="İş sürerken veri kaynağı değiştirilemez. Önce işi bitir veya iptal et."), 409
    veri = request.get_json(silent=True) or {}
    mod = (veri.get("mod") or "").strip().lower()
    yol = (veri.get("yol") or "").strip()
    images_yol = (veri.get("images") or "").strip()
    labels_yol = (veri.get("labels") or "").strip()

    try:
        if mod == "yolo":
            kok = yol or images_yol
            if not kok:
                return jsonify(error="Önce klasör seç."), 400
            kok_p = Path(kok).expanduser()
            if not kok_p.is_dir():
                return jsonify(error=f"Klasör bulunamadı: {kok}"), 400
            img_dir = kok_p / "images"
            if not img_dir.is_dir():
                return jsonify(error="Seçilen klasörde 'images' alt klasörü yok "
                                     "(YOLO düzeni: klasör içinde images/ ve labels/ olmalı)."), 400
            _veri_goruntuleri_kontrol(img_dir)
            labels_dir = kok_p / "labels" if (kok_p / "labels").is_dir() else img_dir
            info = veri_seti_yukle(str(img_dir), str(labels_dir), mesgul=gpu_mesgul)
        elif mod == "ayni":
            kok = yol or images_yol
            if not kok:
                return jsonify(error="Önce klasör seç."), 400
            kok_p = Path(kok).expanduser()
            if not kok_p.is_dir():
                return jsonify(error=f"Klasör bulunamadı: {kok}"), 400
            _veri_goruntuleri_kontrol(kok_p)
            info = veri_seti_yukle(str(kok_p), str(kok_p), mesgul=gpu_mesgul)
        elif mod == "ayri":
            if not images_yol or not labels_yol:
                return jsonify(error="Görüntü ve etiket klasörlerinin ikisini de seç."), 400
            img_p, lbl_p = Path(images_yol).expanduser(), Path(labels_yol).expanduser()
            if not img_p.is_dir():
                return jsonify(error=f"Görüntü klasörü bulunamadı: {images_yol}"), 400
            if not lbl_p.is_dir():
                return jsonify(error=f"Etiket klasörü bulunamadı: {labels_yol}"), 400
            _veri_goruntuleri_kontrol(img_p)
            info = veri_seti_yukle(str(img_p), str(lbl_p), mesgul=gpu_mesgul)
        else:
            # eski davranış (geriye uyumluluk): otomatik algıla / pencere aç
            if not yol:
                try:
                    yol = _klasor_penceresi("Veri seti klasörü seç")
                except Exception as e:  # noqa: BLE001
                    return jsonify(error=str(e)), 500
            if not yol:
                return jsonify(error="Klasör seçilmedi"), 400
            info = veri_seti_yukle(yol, veri.get("labels"), veri.get("classes"),
                                  veri.get("calisma"), veri.get("device"), veri.get("kullanici"), mesgul=gpu_mesgul)
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except Exception as e:  # noqa: BLE001
        return jsonify(error=str(e)), 400

    # PAKET 1: seçim kalıcı olarak kaydedilir (program kapansa da kalır)
    veri_klasoru_kaydet(st.CFG["images"], st.CFG["labels"], mod or None)
    return jsonify(ok=True, configured=True, mod=st.CFG.get("veri_modu", "ayni"), **info)


@bp.get("/api/dataset/saglik")
def api_dataset_saglik():
    if not st.CFG.get("configured") or not st.CFG.get("images"):
        return jsonify(ok=False, error="Veri kümesi seçilmemiş."), 400
    images_dir = Path(st.CFG["images"])
    labels_dir = Path(st.CFG["labels"]) if st.CFG.get("labels") else images_dir
    classes = read_classes()
    exts = O.IMG_EXTS if hasattr(O, "IMG_EXTS") else {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
    img_files = []
    try:
        for e in os.scandir(images_dir):
            if e.is_file() and Path(e.name).suffix.lower() in exts:
                img_files.append(e.name)
    except OSError:
        img_files = []
    img_stems = {Path(n).stem for n in img_files}
    txt_files = []
    try:
        for e in os.scandir(labels_dir):
            if e.is_file() and e.name.lower().endswith(".txt") and e.name != "classes.txt":
                txt_files.append(e.name)
    except OSError:
        txt_files = []
    txt_stems = {Path(n).stem for n in txt_files}

    eksik_label = sorted(img_stems - txt_stems)
    yetim_txt = sorted(txt_stems - img_stems)
    bozuk_txt = []
    fazla_sinif = 0
    kutu_toplam = 0
    for name in txt_files:
        stem = Path(name).stem
        if stem not in img_stems:
            continue
        try:
            with open(labels_dir / name, encoding="utf-8", errors="replace") as f:
                for satir in f:
                    satir = satir.strip()
                    if not satir:
                        continue
                    parca = satir.split()
                    if len(parca) != 5:
                        bozuk_txt.append(name)
                        break
                    try:
                        c = int(parca[0])
                        vals = [float(x) for x in parca[1:]]
                    except ValueError:
                        bozuk_txt.append(name)
                        break
                    if any(v < 0 or v > 1 for v in vals) or c < 0 or c >= len(classes):
                        if c >= len(classes):
                            fazla_sinif += 1
                        bozuk_txt.append(name)
                        break
                    kutu_toplam += 1
        except OSError:
            bozuk_txt.append(name)

    # bozuk resim kontrolü (PIL ile)
    bozuk_resim = []
    try:
        from PIL import Image as _PILImage
        for name in img_files:
            try:
                with _PILImage.open(images_dir / name) as im:
                    im.verify()
            except Exception:  # noqa: BLE001
                bozuk_resim.append(name)
    except Exception:  # noqa: BLE001
        bozuk_resim = []

    # YAML kontrolü
    yaml_var = False
    for cand in (labels_dir / "data.yaml", images_dir.parent / "data.yaml", labels_dir.parent / "data.yaml"):
        if cand.exists():
            yaml_var = True
            break

    # Sağlık puanı
    toplam = len(img_files)
    sorun_sayisi = len(eksik_label) + len(yetim_txt) + len(set(bozuk_txt)) + len(bozuk_resim) + fazla_sinif
    if toplam == 0:
        puan = 0
        renk = "kirmizi"
    else:
        oran = sorun_sayisi / max(1, toplam)
        if oran == 0 and yaml_var:
            puan = 100
            renk = "yesil"
        elif oran < 0.1:
            puan = 80
            renk = "sari"
        else:
            puan = max(0, 100 - int(oran * 100))
            renk = "kirmizi"

    oneriler = []
    if eksik_label:
        oneriler.append(f"{len(eksik_label)} görüntüde etiket (.txt) eksik.")
    if yetim_txt:
        oneriler.append(f"{len(yetim_txt)} etiket dosyası görüntüyle eşleşmiyor (yetim).")
    if bozuk_txt:
        oneriler.append(f"{len(set(bozuk_txt))} etiket dosyası bozuk/geçersiz.")
    if bozuk_resim:
        oneriler.append(f"{len(bozuk_resim)} görüntü dosyası bozuk.")
    if fazla_sinif:
        oneriler.append(f"{fazla_sinif} kutu geçersiz sınıf indeksi içeriyor.")
    if not yaml_var:
        oneriler.append("data.yaml bulunamadı.")
    if not oneriler:
        oneriler.append("Dataset sağlıklı görünüyor.")

    return jsonify(ok=True, toplam_goruntu=toplam, toplam_etiket=len(txt_files), kutu_toplam=kutu_toplam,
                   eksik_label=eksik_label[:50], yetim_txt=yetim_txt[:50], bozuk_txt=sorted(set(bozuk_txt))[:50],
                   bozuk_resim=bozuk_resim[:50], fazla_sinif=fazla_sinif, yaml_var=yaml_var,
                   puan=puan, renk=renk, oneriler=oneriler)

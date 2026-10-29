"""Dataset sağlık analizi (salt okunur): eksik / yetim / bozuk etiketler, bozuk resimler, data.yaml, sağlık puanı.
Refactor Adım 6'da /api/dataset/saglik route'unun içinden taşındı (hesap aynı; route yalnızca HTTP yanıtını kurar)."""
import os
from pathlib import Path

from backend.utils import ortak as O


def dataset_saglik(images_dir, labels_dir, classes):
    """images_dir / labels_dir klasörlerini ve sınıf listesini denetler. Döner: /api/dataset/saglik yanıtının alanları
    (ok hariç). Dosyalara yazmaz."""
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

    return dict(toplam_goruntu=toplam, toplam_etiket=len(txt_files), kutu_toplam=kutu_toplam,
                eksik_label=eksik_label[:50], yetim_txt=yetim_txt[:50], bozuk_txt=sorted(set(bozuk_txt))[:50],
                bozuk_resim=bozuk_resim[:50], fazla_sinif=fazla_sinif, yaml_var=yaml_var,
                puan=puan, renk=renk, oneriler=oneriler)

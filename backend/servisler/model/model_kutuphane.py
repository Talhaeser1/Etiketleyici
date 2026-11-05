"""
Model kütüphanesi (v4.7): kendi eğittiğin best.pt dosyalarını ekle, eğitimin kendi ölçümlerini (mAP) gör, Videoda göster'de kullan.

Ekleme EĞİTİM TURU BAŞLATMAZ, etiketsiz kareleri tahmin etmez, etiket klasörüne ve veri setine dokunmaz.
best.pt <çalışma>/modeller/<kimlik>/best.pt olarak kopyalanır (asıl dosya taşınsa da çalışır).

Eğitim ölçümleri: Ultralytics best.pt'yi <koşu>/weights/best.pt'ye yazar; aynı koşunun results.csv (her epoch'un
mAP50, mAP50-95, precision, recall değerleri) ve args.yaml (imgsz, epochs, data ...) dosyaları <koşu>/ altındadır.
Bulunursa okunur; bulunmazsa koşu klasörü elle verilebilir. "En iyi epoch", Ultralytics'in best.pt'yi seçerken kullandığı
ölçüyle (0,1 x mAP50 + 0,9 x mAP50-95) seçilir; best.pt o epoch'un ağırlıklarıdır.
"""
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
import zipfile
from functools import lru_cache
from pathlib import Path

from backend.utils.cikarim import pt_sinif_adlari

ALANLAR = {"mAP50": "metrics/mAP50(B)", "mAP50_95": "metrics/mAP50-95(B)", "precision": "metrics/precision(B)", "recall": "metrics/recall(B)"}


def _sayi(x):
    try:
        return float(str(x).strip())
    except (TypeError, ValueError):
        return None


def sonuclari_oku(csv_yolu):
    """results.csv -> {"en_iyi": {...}, "son": {...}, "epoch_sayisi", "egri": [[epoch, mAP50, mAP50_95], ...]} ya da None."""
    try:
        satirlar = list(csv.DictReader(Path(csv_yolu).read_text(encoding="utf-8", errors="replace").splitlines()))
    except OSError:
        return None
    temiz = []
    for r in satirlar:
        r = {k.strip(): v for k, v in r.items() if k}
        d = {ad: _sayi(r.get(sutun)) for ad, sutun in ALANLAR.items()}
        if d["mAP50"] is None:
            continue
        d["epoch"] = int(_sayi(r.get("epoch")) or len(temiz) + 1)
        temiz.append(d)
    if not temiz:
        return None
    uygunluk = lambda d: 0.1 * (d["mAP50"] or 0) + 0.9 * (d["mAP50_95"] or 0)   # noqa: E731  (Ultralytics fitness)
    return {"en_iyi": max(temiz, key=uygunluk), "son": temiz[-1], "epoch_sayisi": len(temiz),
            "egri": [[d["epoch"], round(d["mAP50"], 4), round(d["mAP50_95"] or 0, 4)] for d in temiz]}


def argumanlari_oku(yaml_yolu):
    """args.yaml'dan yalnızca düz 'anahtar: değer' satırları (PyYAML gerekmez)."""
    try:
        metin = Path(yaml_yolu).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    a = {}
    for satir in metin.splitlines():
        m = re.match(r"^([A-Za-z_][\w]*):\s*(.*?)\s*$", satir)
        if m and m.group(2) not in ("", "|", ">"):
            a[m.group(1)] = m.group(2).strip("'\"")
    return {k: a[k] for k in ("imgsz", "epochs", "batch", "data", "model", "rect", "single_cls", "fraction") if k in a}


def kosu_klasoru(pt_yolu, verilen=None):
    """results.csv'nin bulunduğu koşu klasörü: verilen klasör, ya da best.pt'nin iki üstü (<koşu>/weights/best.pt), ya da bir üstü."""
    adaylar = [Path(verilen)] if verilen else []
    p = Path(pt_yolu).resolve()
    adaylar += [p.parent.parent, p.parent]
    for k in adaylar:
        if (k / "results.csv").is_file():
            return k
    return None


def sinif_adlari(pt_yolu, zaman_asimi=120):
    """Dosya değişince geçersizleşen sınırlı sınıf adı önbelleği."""
    try:
        p = Path(pt_yolu).resolve()
        stat = p.stat()
    except OSError:
        return None
    return _sinif_adlari(str(p), stat.st_mtime_ns, stat.st_size, zaman_asimi)



@lru_cache(maxsize=128)
def _sinif_adlari(pt_yolu, mtime, boyut, zaman_asimi):
    """Modelin sınıf adları. Önce torch'suz okuyucu (ms); okuyamazsa ayrı süreçte Ultralytics (Ultralytics/torch
    sunucu sürecine yüklenmesin). .pt (zip) olmayan dosyada alt süreç hiç açılmaz. Okunamazsa None."""
    adlar = pt_sinif_adlari(pt_yolu)
    if adlar is not None or not zipfile.is_zipfile(pt_yolu):
        return adlar
    kod = ("import json,sys\n"
           "try:\n"
           " from ultralytics import YOLO\n n=YOLO(sys.argv[1]).names\n"
           "except Exception:\n"
           " import torch\n c=torch.load(sys.argv[1],map_location='cpu',weights_only=False)\n m=c.get('model') if isinstance(c,dict) else c\n n=getattr(m,'names',None)\n"
           "n=list(n.values()) if isinstance(n,dict) else list(n or [])\n"
           "print('ADLAR'+json.dumps(n,ensure_ascii=False))\n")
    try:
        r = subprocess.run([sys.executable, "-c", kod, str(pt_yolu)], capture_output=True, text=True, timeout=zaman_asimi,
                           encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"ADLAR(\[.*\])", r.stdout or "")
    return json.loads(m.group(1)) if m else None


def _ozet_sha(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for parca in iter(lambda: f.read(1 << 20), b""):
            h.update(parca)
    return h.hexdigest()[:16]


def ekle(kok, pt_yolu, ad=None, kosu=None, imgsz=None, genislik=None, uygulama_siniflari=None, tam_kare=True):
    """best.pt'yi kütüphaneye kopyalar, meta.json yazar. Aynı dosya (içerik özeti) zaten varsa onu günceller."""
    pt = Path(str(pt_yolu).strip().strip('"').strip("'"))
    if not pt.is_file():
        raise ValueError(f"Dosya bulunamadı: {pt}")
    if pt.suffix.lower() != ".pt":
        raise ValueError("YOLO model dosyası (.pt) bekleniyordu.")
    kok = Path(kok)
    ozet = _ozet_sha(pt)
    d = kok / ozet
    d.mkdir(parents=True, exist_ok=True)
    if not (d / "best.pt").exists():
        shutil.copy2(pt, d / "best.pt")
    k = kosu_klasoru(pt, kosu)
    egitim = sonuclari_oku(k / "results.csv") if k else None
    arg = argumanlari_oku(k / "args.yaml") if k else {}
    adlar = sinif_adlari(d / "best.pt")
    egitim_imgsz = int(_sayi(arg.get("imgsz")) or 0) or None
    meta = {"kimlik": ozet, "ad": (ad or "").strip() or f"{pt.parent.parent.name}/{pt.name}" if pt.parent.name == "weights" else (ad or pt.name),
            "kaynak": str(pt), "eklenme": time.strftime("%Y-%m-%d %H:%M"), "kosu": str(k) if k else None,
            "egitim": egitim, "argumanlar": arg, "sinif_adlari": adlar,
            # Açıkça verilen imgsz önce gelir; verilmezse eğitimin kendi args.yaml'ı, o da yoksa 640. Eskiden
            # öncelik ters çevrilmişti (args.yaml önce), çünkü scripts/aktif_model_sec.py her zaman 640 gönderip gerçek
            # 1280'i eziyordu; bu da API'ye bilerek verilen değeri sessizce yok sayıyordu. Betik artık değer
            # göndermiyor; çelişki olursa meta'ya not düşülür, sessiz geçilmez.
            "imgsz": int(imgsz or egitim_imgsz or 640), "genislik": int(genislik or 0), "tam_kare": bool(tam_kare)}
    if imgsz and egitim_imgsz and int(imgsz) != egitim_imgsz:
        meta["imgsz_uyari"] = (f"Model {egitim_imgsz} px ile eğitilmiş (args.yaml), ama {int(imgsz)} px istendi; "
                               "istenen değer kullanılıyor.")
    if adlar is not None and uygulama_siniflari:
        uy = [str(x).lower() for x in uygulama_siniflari]
        meta["sinif_uyumu"] = {"model": adlar, "uygulama": list(uygulama_siniflari),
                               "eslesmeyen": [a for a in adlar if str(a).lower() not in uy],
                               "sira_farkli": [str(a).lower() for a in adlar[:len(uy)]] != uy[:len(adlar)]}
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return meta


def listele(kok):
    cikti = []
    for d in sorted(Path(kok).glob("*/meta.json")):
        try:
            m = json.loads(d.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if (d.parent / "best.pt").exists():
            m["agirlik"] = str(d.parent / "best.pt")
            cikti.append(m)
    return sorted(cikti, key=lambda m: m.get("eklenme", ""), reverse=True)


def sil(kok, kimlik):
    if not re.fullmatch(r"[0-9a-f]{16}", str(kimlik or "")):
        raise ValueError("Geçersiz model kimliği.")
    d = Path(kok) / kimlik
    if d.is_dir():
        shutil.rmtree(d)

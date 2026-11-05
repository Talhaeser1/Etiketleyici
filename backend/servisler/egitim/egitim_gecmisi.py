"""Ortak eğitim geçmişi. Test sonuçları ve epoch doğrulaması ayrı tutulur.
Ağırlık dosyaları çalıştırılmaz; eski kayıtlar diskten yeniden keşfedilir.
"""
import csv
import hashlib
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path


def oku(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {} if default is None else default


ADLAR_DOSYASI = "egitim_adlari.json"
AD_SINIRI = 60


def _json_yaz(dest, veri):
    """JSON'u atomik yazar (önce .tmp, sonra replace): yarım dosya kalmaz."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(dest)


def adlar(calisma_klasoru):
    """Kullanıcının eğitim kayıtlarına verdiği adlar: {egitim_id: ad}.

    Adlar eğitimin kendi sonuc.json'una değil çalışma klasöründeki tek haritaya yazılır: dışarıdan
    bağlanan klasörler de adlandırılabilir ve hiçbir eğitim çıktısı değişmez.
    """
    kayit = oku(Path(calisma_klasoru) / ADLAR_DOSYASI, {})
    if not isinstance(kayit, dict):
        return {}
    return {str(k): str(v).strip() for k, v in kayit.items() if str(v).strip()}


def ad_yaz(calisma_klasoru, egitim_id, ad):
    """Kayda ad verir, boş ad kaydı siler. Eğitim yoksa ValueError. Yeni adı (ya da None) döner."""
    if not any(r["id"] == egitim_id for r in egitimleri_listele(calisma_klasoru)):
        raise ValueError("Eğitim bulunamadı.")
    temiz = " ".join(str(ad or "").split())[:AD_SINIRI]
    kayit = adlar(calisma_klasoru)
    if temiz:
        kayit[egitim_id] = temiz
    else:
        kayit.pop(egitim_id, None)
    _json_yaz(Path(calisma_klasoru) / ADLAR_DOSYASI, kayit)
    return temiz or None


def sayi(value):
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (TypeError, ValueError):
        return None


def csv_satirlari(path):
    try:
        with Path(path).open(encoding="utf-8-sig", newline="") as f:
            return [{str(k).strip(): sayi(v) for k, v in r.items() if k is not None}
                    for r in csv.DictReader(f)]
    except (OSError, ValueError):
        return []


def _metrik(m):
    def al(*keys):
        return next((sayi(m[k]) for k in keys if sayi(m.get(k)) is not None), None)
    return {"map50": al("mAP50", "map50", "ap50", "metrics/mAP50(B)"),
            "map95": al("mAP50_95", "mAP50-95", "map5095", "map95", "metrics/mAP50-95(B)"),
            "precision": al("precision", "p", "metrics/precision(B)"),
            "recall": al("recall", "r", "metrics/recall(B)")}


def _tarih(value, path):
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, timezone.utc).isoformat()
    if value:
        return str(value)
    try:
        return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()
    except OSError:
        return ""


def _rapor_metrik(text):
    import re
    genel = text.split("GENEL METRİKLER:")[-1].split("SINIF BAZLI")[0] if "GENEL METRİKLER:" in text else ""
    return {k: sayi(m.group(1)) for k, label in (("map50", "mAP50"), ("map5095", "mAP50-95"), ("p", "Precision"), ("r", "Recall"))
            if (m := re.search(r"^\s*" + re.escape(label) + r":\s*([\d.]+)", genel, re.M))}


def _tasinmis_yol(yol, root):
    """Kayıttaki mutlak yol, çalışma klasörü taşındıysa eski yeri gösterir; aynı kuyruğu bugünkü kökte arar.

    Örn. kayıtta .../Downloads/testt3_calisma/turlar/tur_006/egitim_dis/weights/best.pt yazar, klasör
    .../Projeler/.../testt3_calisma'ya taşınmıştır: 'tur_006'dan sonrası bugünkü tur klasörüne eklenir.
    Bulunamazsa kayıttaki yol aynen döner (dosya yok sayılır, uydurma eşleşme yapılmaz)."""
    if not yol or Path(yol).is_file():
        return yol
    parcalar = Path(yol).parts
    if root.name in parcalar:
        kuyruk = parcalar[len(parcalar) - parcalar[::-1].index(root.name):]
        aday = root.joinpath(*kuyruk)
        if kuyruk and aday.is_file():
            return str(aday)
    return yol


def _kutuphane_kopyalari(calisma_klasoru):
    """Model kütüphanesindeki kopyalar: {kaynak yolu (normcase): (kopyanın best.pt'si, meta)}.

    Kütüphane bir best.pt'yi eklerken asıl dosyanın tam yolunu meta.json'a `kaynak` olarak yazar. Asıl eğitim
    klasörü sonradan taşınırsa (ör. Downloads\\testt1 -> Projeler\\...\\testt1) kayıttaki yol boşa düşer ama
    birebir kopya kütüphanede durur; eşleşme bu yolla kesindir, tahmin yapılmaz."""
    out = {}
    for meta_yolu in (Path(calisma_klasoru) / "modeller").glob("*/meta.json"):
        meta = oku(meta_yolu)
        kopya = meta_yolu.parent / "best.pt"
        if meta.get("kaynak") and kopya.is_file():
            out[os.path.normcase(str(meta["kaynak"]))] = (str(kopya), meta)
    return out


def _egri_satirlari(meta):
    """Kütüphane meta'sındaki epoch eğrisi ([[epoch, mAP50, mAP50-95], ...]) -> results.csv satır biçimi."""
    return [{"epoch": sayi(e), "metrics/mAP50(B)": sayi(m50), "metrics/mAP50-95(B)": sayi(m95)}
            for e, m50, m95 in ((meta.get("egitim") or {}).get("egri") or []) if sayi(e) is not None]


KAYIT_KLASORU = "kayit"   # web_isler/pipeline_*/kayit: eğitimin küçük kayıtlarının çalışma klasöründeki kopyası
KAYIT_DOSYALARI = ("results.csv", "grafik_verisi.json", "args.yaml", "egitim_ayarlari.json", "egitim_sonucu.json")
TASIMALAR_DOSYASI = "egitim_tasimalari.json"   # {kayıt kimliği: taşınan best.pt'nin yeni yolu}


def _kayit_gorseli(ad):
    """Eğitim geçmişinde gösterilen (ve kayıtlara kopyalanan) YOLO grafik dosyaları."""
    return (ad in {"results.png", "confusion_matrix.png", "confusion_matrix_normalized.png"}
            or ad.endswith(("PR_curve.png", "F1_curve.png", "P_curve.png", "R_curve.png")))


def kayitlari_kopyala(model_klasoru, hedef, rapor=None):
    """Bir eğitimin küçük kayıtlarını (results.csv, grafik verisi, ayarlar, rapor, grafikler) hedefe kopyalar.

    Eğitim çıktı klasörü çalışma klasörünün dışında durduğu için taşınınca ya da silinince geçmiş grafiklerini
    kaybediyordu; kopya çalışma klasöründe kalır. best.pt kopyalanmaz (büyük; model kütüphanesi ayrıca tutar).
    Döner: kopyalanan dosya sayısı. Kaynak yoksa 0."""
    import shutil
    model_klasoru, hedef = Path(model_klasoru), Path(hedef)
    if not model_klasoru.is_dir():
        return 0
    adlar = [model_klasoru / a for a in KAYIT_DOSYALARI] + [p for p in model_klasoru.glob("*.png") if _kayit_gorseli(p.name)]
    if rapor:
        adlar.append(Path(rapor))
    say = 0
    for kaynak in adlar:
        if kaynak.is_file():
            hedef.mkdir(parents=True, exist_ok=True)
            shutil.copy2(kaynak, hedef / kaynak.name)
            say += 1
    return say


def _kayit(root, kind, state=None, kopyalar=None, tasimalar=None):
    state = state or {}
    kopya = None
    job = oku(root / "is.json")
    cfg = oku(root / "config.json") or oku(root / "egitim_ayarlari.json") or job.get("ayarlar", {})
    result = oku(root / "sonuc.json") or oku(root / "egitim_sonucu.json")
    if kind == "aktif":
        result = {**result, **state}
        metrics = _metrik(result.get("metrik") or result)
        weight = _tasinmis_yol(result.get("agirlik"), root)
        paths = sorted(root.glob("egitim*/weights/best.pt"))
        if not weight and paths:
            weight = str(paths[0])
        modeldir = Path(weight).parent.parent if weight else root
    else:
        metrics = _metrik(result.get("metrikler", {}))
        weight = result.get("model_yolu") or (str(root / "best.pt") if (root / "best.pt").exists() else None)
        if kind == "aktarim" and (root / "best.pt").exists():
            weight = str(root / "best.pt")
        kayitli_yol = weight
        # Taşınan eğitim "Geçmiş eğitimi bul" ile yeniden bağlandıysa asıl dosya yeni yerindedir; değilse
        # kütüphanedeki birebir kopyaya bakılır.
        if weight and not Path(weight).is_file() and tasimalar and Path(tasimalar.get(root.name) or "").is_file():
            weight = tasimalar[root.name]
        if weight and not Path(weight).is_file() and kopyalar:
            kopya = kopyalar.get(os.path.normcase(str(weight)))
            if kopya:
                weight = kopya[0]
        modeldir = Path(weight).parent if weight else root
        # "Hep kayıt tutulsun": çıktı klasöründe kayıt yoksa çalışma klasöründeki kopyası kullanılır
        if not (modeldir / "results.csv").exists() and (root / KAYIT_KLASORU / "results.csv").exists():
            modeldir = root / KAYIT_KLASORU
    csvpath = modeldir / "results.csv"
    if not csvpath.exists():
        candidates = list(root.glob("egitim*/results.csv")) if kind == "aktif" else []
        csvpath = candidates[0] if candidates else csvpath
    rows = csv_satirlari(csvpath)
    egri_yedek = _egri_satirlari(kopya[1]) if kopya and not rows else []
    rows = rows or egri_yedek
    report = result.get("rapor") if isinstance(result.get("rapor"), str) else ""
    if not report and (root / KAYIT_KLASORU / "egitim_raporu.txt").is_file():
        report = (root / KAYIT_KLASORU / "egitim_raporu.txt").read_text(encoding="utf-8-sig", errors="replace")
    if not report and kind == "aktarim":
        output = root.parent.parent if root.parent.name == "models" else root
        if len(list((output / "models").glob("*/best.pt"))) == 1:
            try:
                report = (output / "egitim_raporu.txt").read_text(encoding="utf-8-sig")
            except OSError:
                pass
            metrics = _metrik(_rapor_metrik(report)) if report else metrics
            if report:
                import ast
                import re
                timestamp = re.search(r"^Tarih:\s*(.+)$", report, re.M)
                if timestamp:
                    result["tarih"] = timestamp.group(1)
                split = re.search(r"Train/Val/Test:\s*(\{[^\n]+\})", report)
                if split:
                    try:
                        result["veri_ozeti"] = {"bolumler": ast.literal_eval(split.group(1))}
                    except (ValueError, SyntaxError):
                        pass
                section = report.split("SINIF BAZLI METRİKLER:")[-1].split("ANALİZ:")[0] if "SINIF BAZLI METRİKLER:" in report else ""
                recovered = {}
                for name, body in re.findall(r"^  ([^\n:]+):\s*\n((?:    [^\n]*\n?)+)", section, re.M):
                    recovered[name] = _rapor_metrik("GENEL METRİKLER:\n" + body)
                result["sinif"] = recovered
    test = any(v is not None for v in metrics.values())
    if not test and rows:
        metrics = _metrik(rows[-1])
    completed = result.get("epoch_yapilan")
    if rows:
        completed = int(rows[-1]["epoch"]) if rows[-1].get("epoch") is not None else len(rows)
        if rows[0].get("epoch") == 0:
            completed += 1
    requested = result.get("epochs") or cfg.get("epochs") or job.get("epochs") or cfg.get("tur_epoch")
    model = result.get("model") or cfg.get("model")
    if isinstance(model, str) and model.startswith("dış: "):   # v5.13 öncesi ölçüm turlarının adı; yalnızca görüntü
        model = "Eğitimsiz ölçüm: " + model[len("dış: "):]
    status = result.get("durum") or ("tamam" if result.get("basarili") else "hata" if result.get("hata") else "bilinmiyor")
    if kind == "aktarim" and weight and (rows or test) and status == "bilinmiyor":
        status = "tamam"
    if not (cfg or rows or weight or state.get("baslangic")):
        return None
    identifier = root.name if kind != "aktarim" else "aktarim_" + hashlib.sha256(str(root.resolve()).encode()).hexdigest()[:16]
    classes = result.get("metrikler", {}).get("sinif_bazli") or result.get("sinif") or (result.get("metrik") or {}).get("sinif") or {}
    names = cfg.get("siniflar") or []
    normalized = {}
    for name, values in classes.items():
        if isinstance(values, dict):
            label = name
            if isinstance(names, dict):
                label = names.get(str(name), names.get(int(name), name) if str(name).isdigit() else name)
            elif str(name).isdigit() and int(name) < len(names):
                label = names[int(name)]
            normalized[str(label)] = _metrik(values)
    return {"id": identifier, "tur": root.name, "tur_no": state.get("tur"),
            "tur_tipi": "Aktif öğrenme" if kind == "aktif" else "Tam kare eğitim",
            "kaynak": kind, "model": model, "model_yolu": weight,
            "model_mevcut": bool(weight and Path(weight).is_file()),
            "epochs": requested, "epoch_yapilan": completed, "metrics": metrics,
            "olcum_kaynagi": "test" if test else "dogrulama" if rows else "yok",
            "olcum_grubu": ("aktif:" + str(state.get("test_surum", "sabit"))) if kind == "aktif" else identifier,
            "eski_test": bool(state.get("eski_test")), "sinif_bazli": normalized, "ayarlar": cfg,
            "tarih": _tarih(result.get("bitis") or result.get("tarih"), root / "sonuc.json" if (root / "sonuc.json").exists() else csvpath),
            "tarih_tahmini": not bool(result.get("bitis") or result.get("tarih")),
            "sure_sn": result.get("sure_sn"), "durum": status,
            "csv_yolu": str(csvpath) if csvpath.exists() else None,
            "grafik_klasoru": str(modeldir), "kok": str(root), "rapor": report,
            "veri_ozeti": result.get("veri_ozeti") or {}, "hata": result.get("hata") or result.get("mesaj"),
            # "Eğitmeden etiket öner" / dışarıdan model ekleme: eğitim yapılmadı, var olan model yalnızca ölçüldü
            # Tur kaydı (durum.json) da bakılır: is.json sonradan başka bir işle ezilmiş olabiliyor (tur 6'da
            # olduğu gibi); o zaman ölçüm "son eğitim" sayılıp özet kartında gerçek eğitimin yerine geçiyordu.
            "olcum": bool(job.get("dis_model") or state.get("dis")),
            # Asıl best.pt taşınmış, kütüphanedeki birebir kopya kullanılıyor: silinemez (kütüphanenin dosyası),
            # epoch grafiği results.csv yerine kütüphanenin sakladığı mAP eğrisinden gelir.
            "kutuphane_kopyasi": bool(kopya), "egri_yedek": egri_yedek,
            "kayitli_model_yolu": kayitli_yol if kind != "aktif" else weight}


def egitimleri_listele(calisma_klasoru):
    base = Path(calisma_klasoru)
    state = oku(base / "durum.json")
    states = {f"tur_{int(t['tur']):03d}": t for t in state.get("turlar", []) if str(t.get("tur", "")).isdigit()}
    records = []
    candidates = [(p, "aktif") for p in sorted((base / "turlar").glob("tur_*")) if p.is_dir()]
    candidates += [(p, "pipeline") for p in sorted((base / "web_isler").glob("pipeline_*")) if p.is_dir()]
    candidates += [(Path(v["yol"]), v["tip"]) for v in oku(base / "egitim_kaynaklari.json", []) if isinstance(v, dict) and v.get("yol")]
    seen = set()
    kopyalar = _kutuphane_kopyalari(base)
    tasimalar = oku(base / TASIMALAR_DOSYASI, {})
    for root, kind in candidates:
        r = _kayit(root, kind, states.get(root.name), kopyalar, tasimalar)
        if not r:
            continue
        key = str(Path(r["model_yolu"]).resolve()) if r["model_yolu"] else str(root.resolve())
        if key in seen:
            continue
        seen.add(key)
        records.append(r)
    verilen = adlar(base)
    for r in records:
        r["ad"] = verilen.get(r["id"])
    return sorted(records, key=lambda r: (r["tarih"], r["id"]))


def egitim_detay(calisma_klasoru, egitim_id):
    for e in egitimleri_listele(calisma_klasoru):
        if e["id"] != egitim_id:
            continue
        rows = csv_satirlari(e["csv_yolu"]) if e["csv_yolu"] else []
        if not rows:
            rows = oku(Path(e["grafik_klasoru"]) / "grafik_verisi.json", [])
            rows = [{k: sayi(v) for k, v in r.items()} for r in rows if isinstance(r, dict)]
        rows = rows or e.get("egri_yedek") or []
        e["grafik_verisi"] = rows
        e["csv_satirlari"] = rows
        e["gorseller"] = [p.name for p in Path(e["grafik_klasoru"]).glob("*.png") if _kayit_gorseli(p.name)]
        if not rows:
            e["grafik_mesaji"] = "Epoch kayıt dosyası bulunamadı. Eğitimin results.csv dosyasını best.pt ile aynı klasörde tut."
        elif e.get("egri_yedek") and rows is e["egri_yedek"]:
            e["grafik_mesaji"] = ("Eğitim klasörü taşınmış: yalnızca model kütüphanesinin sakladığı mAP eğrisi gösteriliyor. "
                                  "Kayıp ve öğrenme hızı grafikleri için taşınan klasörü \"Geçmiş eğitimi bul\" ile bağla.")
        return e
    return None


def ozet(liste):
    # Eğitimsiz ölçüm turları (epoch 0, yalnızca var olan modeli ölçer) "tamamlanan eğitim" sayılmaz ve
    # "son eğitilen model" olamaz; yoksa üst özet gerçek eğitimin yerine bir ölçüm kopyasını gösteriyordu.
    tamam = [r for r in liste if r["durum"] == "tamam" and not r.get("olcum")]
    return {"toplam": len(liste), "tamamlanan": len(tamam), "son": tamam[-1] if tamam else None}


def agirlik_sil(calisma_klasoru, egitim_id, korunan=None):
    """Bir eğitim kaydının ürettiği ağırlık dosyasını (best.pt) siler ve yolunu döner.

    Kayıt, grafikler, results.csv ve rapor yerinde kalır: kayıt listede "model dosyası yok" olarak görünmeye
    devam eder. Neden gerekiyor: egitim_baslangici() diskte bulduğu her uyumlu best.pt'yi başlangıç ağırlığı
    olarak seçebiliyor, bu yüzden kullanıcının seçtiği model yerine eski bir ağırlık devreye girebiliyordu.
    Karıştıran ağırlığı silmek o aramayı susturur.

    korunan: silinmemesi gereken ağırlık yolu (aktif seçili model). Eşleşirse PermissionError.
    Kayıt ya da dosya yoksa ValueError.
    """
    kayit = egitim_detay(calisma_klasoru, egitim_id)
    if kayit is None:
        raise ValueError("Eğitim bulunamadı.")
    if not kayit.get("model_yolu"):
        raise ValueError("Bu eğitim kaydında model dosyası yolu yok; silinecek ağırlık bulunamadı.")
    if kayit.get("kutuphane_kopyasi"):
        raise ValueError("Bu kaydın dosyası model kütüphanesindeki kopya (asıl dosya taşınmış). "
                         "Kütüphanedeki modeller Model sayfasından yönetilir; buradan silinmez.")
    yol = Path(kayit["model_yolu"])
    if not yol.is_file():
        raise ValueError(f"Model dosyası bu konumda zaten yok: {yol}")
    if korunan and _ayni_dosya(yol, korunan):
        raise PermissionError(yol)
    try:
        yol.unlink()
    except PermissionError as e:
        # Windows'ta dosyayı açık tutan başka bir süreç varken unlink PermissionError atar. Bu, "aktif model"
        # korumasıyla aynı türdü: API onu "bu aktif seçili model" diye raporluyor, aktif yoksa None['ad'] ile
        # 500 veriyordu. Kilit ayrı bir OSError olarak döner.
        raise OSError(f"Dosya şu an başka bir program tarafından kullanılıyor: {yol}. "
                      "Onu kapatıp (ya da süren işi bitirip) tekrar dene.") from e
    return str(yol)


def _ayni_dosya(a, b):
    try:
        return Path(a).resolve() == Path(b).resolve()
    except OSError:
        return str(a) == str(b)


def kaynak_ekle(calisma_klasoru, yol):
    root = Path(str(yol).strip().strip('"')).expanduser().resolve()
    if not root.is_dir():
        raise ValueError("Eğitim çıktı klasörü bulunamadı.")
    sources = []
    if (root / "config.json").exists() and (root / "sonuc.json").exists():
        sources.append({"yol": str(root), "tip": "pipeline"})
    sources += [{"yol": str(p), "tip": "pipeline"} for p in (root / "web_isler").glob("pipeline_*") if (p / "sonuc.json").exists()]
    models = [root] if (root / "best.pt").exists() else [p.parent for p in (root / "models").glob("*/best.pt")]
    baglanan = _tasinan_egitimleri_bagla(calisma_klasoru, models)
    models = [p for p in models if p not in baglanan]
    for p in models:
        output = p.parent.parent if p.parent.name == "models" else p
        report_only = ((output / "egitim_raporu.txt").is_file()
                       and len(list((output / "models").glob("*/best.pt"))) == 1)
        if (p / "results.csv").exists() or (p / "egitim_sonucu.json").exists() or report_only:
            sources.append({"yol": str(p), "tip": "aktarim"})
    if not sources and not baglanan:
        raise ValueError("Bu klasörde eğitim bulunamadı. Çıktı kökünü veya best.pt ve results.csv içeren model klasörünü seç.")
    if sources:
        dest = Path(calisma_klasoru) / "egitim_kaynaklari.json"
        merged = {v["yol"]: v for v in oku(dest, []) + sources}
        _json_yaz(dest, list(merged.values()))
    return len(sources) + len(baglanan)


def _tasinan_egitimleri_bagla(calisma_klasoru, model_klasorleri):
    """Bağlanan klasördeki modeller, dosyası kayıtlı yerinde olmayan bir pipeline kaydının taşınmış hâliyse o kayda
    bağlanır (yeni bir 'aktarım' kaydı açılmaz) ve kayıtları çalışma klasörüne kopyalanır. Bağlananları döner.

    Eşleşme: koşu klasörünün adı (ör. yolo11m_1793171688, zaman damgalı) aynı olmalı. Kayıt kütüphane kopyasıyla
    görünüyorsa ayrıca dosyanın içerik özeti kütüphane kimliğiyle tutmalı. Kütüphane kopyası yoksa
    karşılaştırılacak dosya da yoktur; o zaman zaman damgalı ad tek başına yeterli sayılır."""
    base = Path(calisma_klasoru)
    kayiplar = [r for r in egitimleri_listele(base)
                if r["kaynak"] == "pipeline" and r.get("kayitli_model_yolu")
                and (not r["model_mevcut"] or r.get("kutuphane_kopyasi"))]
    if not kayiplar:
        return []
    tasimalar = oku(base / TASIMALAR_DOSYASI, {})
    baglanan = []
    for p in model_klasorleri:
        for r in kayiplar:
            if Path(r["kayitli_model_yolu"]).parent.name != p.name:
                continue
            if r.get("kutuphane_kopyasi"):
                from backend.servisler.model.model_kutuphane import _ozet_sha
                if _ozet_sha(p / "best.pt") != Path(r["model_yolu"]).parent.name:
                    continue
            cikti = p.parent.parent if p.parent.name == "models" else p
            kayitlari_kopyala(p, Path(r["kok"]) / KAYIT_KLASORU, cikti / "egitim_raporu.txt")
            tasimalar[r["id"]] = str(p / "best.pt")
            baglanan.append(p)
            break
    if baglanan:
        _json_yaz(base / TASIMALAR_DOSYASI, tasimalar)
    return baglanan


def egitimleri_karsilastir(calisma_klasoru, id1, id2):
    a, b = egitim_detay(calisma_klasoru, id1), egitim_detay(calisma_klasoru, id2)
    if not a or not b:
        return {"hata": "Eğitim bulunamadı"}
    comparable = (a["olcum_grubu"] == b["olcum_grubu"] and a["olcum_kaynagi"] == b["olcum_kaynagi"]
                  and not a["eski_test"] and not b["eski_test"])
    return {"id1": id1, "id2": id2, "metrics1": a["metrics"], "metrics2": b["metrics"],
            "karsilastirilabilir": comparable,
            "uyari": None if comparable else "Ölçümlerin aynı test setine ait olduğu doğrulanamadığı için başarı sıralaması yapılmaz."}

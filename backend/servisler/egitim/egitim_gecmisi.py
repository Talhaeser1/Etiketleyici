"""Ortak eğitim geçmişi. Test sonuçları ve epoch doğrulaması ayrı tutulur.
Ağırlık dosyaları çalıştırılmaz; eski kayıtlar diskten yeniden keşfedilir.
"""
import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path


def oku(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {} if default is None else default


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


def _kayit(root, kind, state=None):
    state = state or {}
    job = oku(root / "is.json")
    cfg = oku(root / "config.json") or oku(root / "egitim_ayarlari.json") or job.get("ayarlar", {})
    result = oku(root / "sonuc.json") or oku(root / "egitim_sonucu.json")
    if kind == "aktif":
        result = {**result, **state}
        metrics = _metrik(result.get("metrik") or result)
        weight = result.get("agirlik")
        paths = sorted(root.glob("egitim*/weights/best.pt"))
        if not weight and paths:
            weight = str(paths[0])
        modeldir = Path(weight).parent.parent if weight else root
    else:
        metrics = _metrik(result.get("metrikler", {}))
        weight = result.get("model_yolu") or (str(root / "best.pt") if (root / "best.pt").exists() else None)
        if kind == "aktarim" and (root / "best.pt").exists():
            weight = str(root / "best.pt")
        modeldir = Path(weight).parent if weight else root
    csvpath = modeldir / "results.csv"
    if not csvpath.exists():
        candidates = list(root.glob("egitim*/results.csv")) if kind == "aktif" else []
        csvpath = candidates[0] if candidates else csvpath
    rows = csv_satirlari(csvpath)
    report = result.get("rapor") if isinstance(result.get("rapor"), str) else ""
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
            "veri_ozeti": result.get("veri_ozeti") or {}, "hata": result.get("hata") or result.get("mesaj")}


def egitimleri_listele(calisma_klasoru):
    base = Path(calisma_klasoru)
    state = oku(base / "durum.json")
    states = {f"tur_{int(t['tur']):03d}": t for t in state.get("turlar", []) if str(t.get("tur", "")).isdigit()}
    records = []
    candidates = [(p, "aktif") for p in sorted((base / "turlar").glob("tur_*")) if p.is_dir()]
    candidates += [(p, "pipeline") for p in sorted((base / "web_isler").glob("pipeline_*")) if p.is_dir()]
    candidates += [(Path(v["yol"]), v["tip"]) for v in oku(base / "egitim_kaynaklari.json", []) if isinstance(v, dict) and v.get("yol")]
    seen = set()
    for root, kind in candidates:
        r = _kayit(root, kind, states.get(root.name))
        if not r:
            continue
        key = str(Path(r["model_yolu"]).resolve()) if r["model_yolu"] else str(root.resolve())
        if key in seen:
            continue
        seen.add(key)
        records.append(r)
    return sorted(records, key=lambda r: (r["tarih"], r["id"]))


def egitim_detay(calisma_klasoru, egitim_id):
    for e in egitimleri_listele(calisma_klasoru):
        if e["id"] != egitim_id:
            continue
        rows = csv_satirlari(e["csv_yolu"]) if e["csv_yolu"] else []
        if not rows:
            rows = oku(Path(e["grafik_klasoru"]) / "grafik_verisi.json", [])
            rows = [{k: sayi(v) for k, v in r.items()} for r in rows if isinstance(r, dict)]
        e["grafik_verisi"] = rows
        e["csv_satirlari"] = rows
        e["gorseller"] = [p.name for p in Path(e["grafik_klasoru"]).glob("*.png")
                          if p.name in {"results.png", "confusion_matrix.png", "confusion_matrix_normalized.png"}
                          or p.name.endswith(("PR_curve.png", "F1_curve.png", "P_curve.png", "R_curve.png"))]
        if not rows:
            e["grafik_mesaji"] = "Epoch kayıt dosyası bulunamadı. Eğitimin results.csv dosyasını best.pt ile aynı klasörde tut."
        return e
    return None


def ozet(liste):
    tamam = [r for r in liste if r["durum"] == "tamam"]
    return {"toplam": len(liste), "tamamlanan": len(tamam), "son": tamam[-1] if tamam else None}


def kaynak_ekle(calisma_klasoru, yol):
    root = Path(str(yol).strip().strip('"')).expanduser().resolve()
    if not root.is_dir():
        raise ValueError("Eğitim çıktı klasörü bulunamadı.")
    sources = []
    if (root / "config.json").exists() and (root / "sonuc.json").exists():
        sources.append({"yol": str(root), "tip": "pipeline"})
    sources += [{"yol": str(p), "tip": "pipeline"} for p in (root / "web_isler").glob("pipeline_*") if (p / "sonuc.json").exists()]
    models = [root] if (root / "best.pt").exists() else [p.parent for p in (root / "models").glob("*/best.pt")]
    for p in models:
        output = p.parent.parent if p.parent.name == "models" else p
        report_only = ((output / "egitim_raporu.txt").is_file()
                       and len(list((output / "models").glob("*/best.pt"))) == 1)
        if (p / "results.csv").exists() or (p / "egitim_sonucu.json").exists() or report_only:
            sources.append({"yol": str(p), "tip": "aktarim"})
    if not sources:
        raise ValueError("Bu klasörde eğitim bulunamadı. Çıktı kökünü veya best.pt ve results.csv içeren model klasörünü seç.")
    dest = Path(calisma_klasoru) / "egitim_kaynaklari.json"
    merged = {v["yol"]: v for v in oku(dest, []) + sources}
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(json.dumps(list(merged.values()), ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(dest)
    return len(sources)


def egitimleri_karsilastir(calisma_klasoru, id1, id2):
    a, b = egitim_detay(calisma_klasoru, id1), egitim_detay(calisma_klasoru, id2)
    if not a or not b:
        return {"hata": "Eğitim bulunamadı"}
    comparable = (a["olcum_grubu"] == b["olcum_grubu"] and a["olcum_kaynagi"] == b["olcum_kaynagi"]
                  and not a["eski_test"] and not b["eski_test"])
    return {"id1": id1, "id2": id2, "metrics1": a["metrics"], "metrics2": b["metrics"],
            "karsilastirilabilir": comparable,
            "uyari": None if comparable else "Ölçümlerin aynı test setine ait olduğu doğrulanamadığı için başarı sıralaması yapılmaz."}

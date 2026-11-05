"""
YOLO Eğitim Pipeline Modülü (v5.1)
==================================
Tam eğitim akışını yönetir: veri hazırlama, eğitim, test, metrikler, rapor.
Web arayüzünden çağrılacak API fonksiyonları sağlar.

Kullanım:
    from egitim_pipeline import EgitimPipeline
    pipeline = EgitimPipeline(config)
    sonuc = pipeline.calistir()
"""

import json
import shutil
import sys
import time
import traceback
from pathlib import Path
from typing import Dict, Optional, Any, Callable

from backend.utils import ortak as O
from backend.cekirdek.config import AGIRLIK_KLASORU


class EgitimPipeline:
    """YOLO eğitim pipeline'ı - web arayüzünden çağrılır."""
    
    DESTEKLENEN_MODELLER = [
        "yolo11n.pt", "yolo11s.pt", "yolo11m.pt", "yolo11l.pt", "yolo11x.pt",
        "yolov8n.pt", "yolov8s.pt", "yolov8m.pt", "yolov8l.pt", "yolov8x.pt",
        "yolov9c.pt", "yolov9e.pt",
        "yolov10n.pt", "yolov10s.pt", "yolov10m.pt", "yolov10l.pt", "yolov10x.pt",
    ]
    
    DESTEKLENEN_IMGSZ = [640, 960, 1280]
    
    def __init__(self, config: Dict[str, Any], durum_callback: Optional[Callable] = None):
        """
        Args:
            config: Eğitim konfigürasyonu
            durum_callback: İlerleme bildirimi için callback(faz, yuzde, mesaj, detay)
        """
        self.config = config
        self.durum_callback = durum_callback
        self.iptal_edildi = False
        self.sonuc = {}
        self.baslangic_zamani = None
        
    def durum_bildir(self, faz: str, yuzde: float, mesaj: str, detay: Dict = None):
        if self.durum_callback:
            self.durum_callback(faz, yuzde, mesaj, detay or {})
    
    def iptal_et(self):
        self.iptal_edildi = True
    
    def _iptal_kontrol(self):
        if self.iptal_edildi:
            raise KeyboardInterrupt("Eğitim kullanıcı tarafından iptal edildi")
    
    def calistir(self) -> Dict[str, Any]:
        """Ana eğitim akışını çalıştırır."""
        self.baslangic_zamani = time.time()
        self.sonuc = {
            "basarili": False,
            "hata": None,
            "model_yolu": None,
            "metrikler": {},
            "rapor": "",
            "sure_sn": 0,
            "baslangic": self.baslangic_zamani,
            "model": self.config.get("model"),
            "epochs": self.config.get("epochs"),
        }
        
        try:
            # 1. Veri hazırlama
            self.durum_bildir("veri_hazirlama", 5, "Veri seti hazırlanıyor...")
            veri_raporu = self._veri_hazirla()
            self.sonuc["veri_ozeti"] = veri_raporu.get("ozet", {})
            
            # 2. Eğitim
            self.durum_bildir("egitim", 20, "Model eğitiliyor...")
            model_yolu = self._egit(veri_raporu["yaml_yolu"])
            self.sonuc["model_yolu"] = str(model_yolu)
            
            # 3. Test ve metrikler
            self.durum_bildir("test", 80, "Test setinde ölçülüyor...")
            metrikler = self._test_ve_metrikler(model_yolu, veri_raporu)
            self.sonuc["metrikler"] = metrikler
            if metrikler.get("uyari"):
                raise RuntimeError("Model kaydedildi ancak test ölçümü tamamlanamadı: " + metrikler["uyari"])
            
            # 4. Rapor
            self.durum_bildir("rapor", 95, "Rapor oluşturuluyor...")
            rapor = self._rapor_olustur(metrikler, veri_raporu)
            self.sonuc["rapor"] = rapor
            
            from backend.servisler.model import model_kutuphane as MK
            kayit = MK.ekle(self.config.get("model_kutuphane") or Path(self.config["cikti_klasoru"]) / "modeller",
                           model_yolu,
                           ad=f"{Path(self.config.get('model', 'YOLO')).stem} · {time.strftime('%Y-%m-%d %H:%M')} · Pipeline",
                           imgsz=self.config.get("imgsz", 640), genislik=self.config.get("genislik", 0),
                           tam_kare=True, uygulama_siniflari=self.config.get("siniflar"))
            self.sonuc["kutuphane_kimlik"] = kayit["kimlik"]
            self.sonuc["basarili"] = True
            self.sonuc["sure_sn"] = round(time.time() - self.baslangic_zamani, 1)
            self.durum_bildir("tamam", 100, "Eğitim tamamlandı!", {"sure_sn": self.sonuc["sure_sn"]})
            
        except KeyboardInterrupt:
            self.sonuc["hata"] = "Eğitim iptal edildi"
            self.sonuc["sure_sn"] = round(time.time() - self.baslangic_zamani, 1)
        except Exception as e:
            self.sonuc["hata"] = f"{type(e).__name__}: {str(e)}"
            self.sonuc["sure_sn"] = round(time.time() - self.baslangic_zamani, 1)
            traceback.print_exc()
        
        self.sonuc["bitis"] = time.time()
        if self.sonuc.get("model_yolu"):
            from backend.servisler.egitim.web_egitim import atomik_yaz
            atomik_yaz(Path(self.sonuc["model_yolu"]).parent / "egitim_sonucu.json", self.sonuc)
        return self.sonuc
    
    def _veri_hazirla(self) -> Dict:
        """Veriyi YOLO formatına dönüştürür."""
        from backend.servisler.veri.veri_hazirla import veri_hazirla
        
        images = self.config["images"]
        labels = self.config.get("labels", images)
        cikti = self.config["cikti_klasoru"]
        oranlar = tuple(self.config.get("oranlar", [0.7, 0.2, 0.1]))
        seed = self.config.get("seed", 42)
        siniflar = self.config.get("siniflar")
        
        rapor = veri_hazirla(images, labels, cikti, oranlar, seed, siniflar)
        return rapor
    
    def _egit(self, yaml_yolu: str) -> Path:
        """YOLO modelini eğitir."""
        import torch
        from ultralytics import YOLO
        
        # Windows yolunu POSIX formatına çevir (forward slash) - Ultralytics uyumluluğu için
        yaml_path = Path(yaml_yolu).resolve().as_posix()
        
        model_adi = self.config.get("model", "yolo11n.pt")
        epochs = self.config.get("epochs", 100)
        batch = self.config.get("batch", -1)
        imgsz = self.config.get("imgsz", 640)
        patience = self.config.get("patience", 10)
        workers = self.config.get("workers", 0)
        cihaz = self.config.get("cihaz", "auto")
        optimizer = self.config.get("optimizer", "auto")
        lr0 = self.config.get("lr0", 0.01)
        freeze = self.config.get("freeze", 0)
        augmentation = self.config.get("augmentation", {})
        
        if cihaz == "auto":
            cihaz = 0 if torch.cuda.is_available() else "cpu"
        
        # Model seçimi
        if model_adi in self.DESTEKLENEN_MODELLER:
            model_yolu = O.yerel_model(model_adi, AGIRLIK_KLASORU)  # önce weights/; yoksa Ultralytics indirir
        else:
            model_yolu = model_adi  # Kullanıcı dosya yolu verdi
        
        model = YOLO(model_yolu)
        
        # Callback'ler
        def on_epoch_start(trainer):
            self._iptal_kontrol()
            ep = trainer.epoch + 1
            self.durum_bildir("egitim", 20 + 50 * ep / epochs, 
                            f"Epoch {ep}/{epochs}", {"epoch": ep, "epochs": epochs})
        
        def on_train_end(trainer):
            pass
        
        model.add_callback("on_train_epoch_start", on_epoch_start)
        
        # Eğitim parametreleri
        train_args = {
            "data": yaml_path,
            "epochs": epochs,
            "patience": patience,
            "imgsz": imgsz,
            "batch": batch,
            "workers": workers,
            "device": cihaz,
            "project": str(self.config["cikti_klasoru"]) + "/runs",
            "name": f"train_{int(time.time())}",
            "exist_ok": True,
            "plots": True,
            "verbose": True,
            "seed": self.config.get("seed", 42),
            "deterministic": True,
        }
        
        if optimizer != "auto":
            train_args["optimizer"] = optimizer
        if lr0 != 0.01:
            train_args["lr0"] = lr0
        if freeze > 0:
            train_args["freeze"] = freeze
        
        # Augmentation ayarları
        aug_defaults = {
            "hsv_h": 0.015, "hsv_s": 0.7, "hsv_v": 0.4,
            "degrees": 0.0, "translate": 0.1, "scale": 0.5, "shear": 0.0,
            "perspective": 0.0, "flipud": 0.0, "fliplr": 0.5,
            "mosaic": 1.0, "mixup": 0.0, "copy_paste": 0.0,
        }
        aug_defaults.update(augmentation)
        train_args.update(aug_defaults)
        
        model.train(**train_args)
        
        # En iyi modeli bul
        trainer = model.trainer
        self.sonuc["epoch_yapilan"] = int(trainer.epoch) + 1 if getattr(trainer, "epoch", None) is not None else None
        self.sonuc["cihaz"] = str(getattr(trainer, "device", cihaz))
        save_dir = Path(trainer.save_dir)
        best_pt = save_dir / "weights" / "best.pt"
        last_pt = save_dir / "weights" / "last.pt"
        
        if not best_pt.exists():
            best_pt = last_pt
        
        # Sonuçları kopyala
        cikti_dir = Path(self.config["cikti_klasoru"])
        model_dir = cikti_dir / "models" / f"{Path(model_adi).stem}_{int(time.time())}"
        model_dir.mkdir(parents=True, exist_ok=True)

        if best_pt.exists():
            shutil.copy2(best_pt, model_dir / "best.pt")
        if last_pt.exists():
            shutil.copy2(last_pt, model_dir / "last.pt")

        # Tüm sonuç dosyaları (spec 10)
        dosyalar = ["results.csv", "results.png", "confusion_matrix.png", "confusion_matrix_normalized.png",
                    "PR_curve.png", "P_curve.png", "R_curve.png", "F1_curve.png",
                    "labels.jpg", "opt.yaml", "args.yaml"]
        for dosya in dosyalar:
            src = save_dir / dosya
            if src.exists():
                shutil.copy2(src, model_dir / dosya)
        # train_batch*.jpg
        for src in save_dir.glob("train_batch*.jpg"):
            shutil.copy2(src, model_dir / src.name)
        for src in save_dir.glob("*curve.png"):
            shutil.copy2(src, model_dir / src.name)

        # Eğitim geçmişi: ayarları kaydet
        try:
            with open(model_dir / "egitim_ayarlari.json", "w", encoding="utf-8") as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

        # results.csv -> grafik verisi (json)
        csv_yol = model_dir / "results.csv"
        if csv_yol.exists():
            try:
                import csv as _csv
                with open(csv_yol, newline="", encoding="utf-8") as f:
                    reader = _csv.DictReader(f)
                    rows = list(reader)
                grafik = []
                for r in rows:
                    grafik.append({k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in r.items()})
                (model_dir / "grafik_verisi.json").write_text(
                    json.dumps(grafik, ensure_ascii=False, indent=1), encoding="utf-8")
            except Exception:
                pass

        return model_dir / "best.pt"
    
    def _test_ve_metrikler(self, model_yolu: Path, veri_raporu: Dict) -> Dict:
        """Test setinde modeli değerlendirir."""
        import torch
        from ultralytics import YOLO
        
        model = YOLO(str(model_yolu))
        yaml_yolu = veri_raporu.get("yaml_yolu") or veri_raporu.get("data_yaml")
        base = Path(yaml_yolu).parent if yaml_yolu else None
        test_dir = (base / "images" / "test") if base else None

        if not yaml_yolu or not Path(yaml_yolu).exists():
            return {"uyari": "data.yaml yok, ölçüm atlandı"}
        if test_dir is None or not test_dir.exists():
            return {"uyari": "Test seti yok, ölçüm atlandı"}

        # Val/test değerlendirmesi
        try:
            metrics = model.val(data=str(yaml_yolu), split="test", imgsz=self.config.get("imgsz", 640), verbose=False)
        except Exception as e:
            return {"uyari": f"Ölçüm hatası: {e}"}

        _map5095 = float(getattr(metrics.box, "map", 0.0))
        sonuc = {
            "mAP50": float(getattr(metrics.box, "map50", 0.0)),
            "mAP50-95": _map5095,
            "mAP50_95": _map5095,
            "precision": float(getattr(metrics.box, "mp", 0.0)),
            "recall": float(getattr(metrics.box, "mr", 0.0)),
            "sinif_bazli": {},
        }
        
        # Metric vectors follow evaluated class indices, not necessarily 0..N.
        for pos, cls in enumerate(getattr(metrics.box, "ap_class_index", [])):
            name = metrics.names[int(cls)]
            sonuc["sinif_bazli"][name] = {
                "mAP50": float(metrics.box.ap50[pos]),
                "precision": float(metrics.box.p[pos]),
                "recall": float(metrics.box.r[pos]),
            }

        return sonuc
    
    def _rapor_olustur(self, metrikler: Dict, veri_raporu: Dict) -> str:
        """İnsan okunabilir rapor oluşturur."""
        satirlar = []
        satirlar.append("=" * 60)
        satirlar.append("YOLO EĞİTİM RAPORU")
        satirlar.append("=" * 60)
        satirlar.append(f"Tarih: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        satirlar.append(f"Model: {self.config.get('model', 'yolo11n.pt')}")
        satirlar.append(f"Hedef epoch: {self.config.get('epochs', 100)}")
        satirlar.append(f"Tamamlanan epoch: {self.sonuc.get('epoch_yapilan', 'Kayıt yok')}")
        satirlar.append(f"imgsz: {self.config.get('imgsz', 640)}")
        satirlar.append(f"Batch: {self.config.get('batch', -1)}")
        satirlar.append("")
        
        satirlar.append("VERİ SETİ:")
        satirlar.append(f"  Kaynak: {veri_raporu.get('ozet', {}).get('kaynak_images', '?')}")
        satirlar.append(f"  Toplam geçerli: {veri_raporu.get('ozet', {}).get('toplam_gecerli', '?')}")
        satirlar.append(f"  Train/Val/Test: {veri_raporu.get('ozet', {}).get('bolumler', {})}")
        satirlar.append("")
        
        satirlar.append("GENEL METRİKLER:")
        satirlar.append(f"  mAP50:    {metrikler.get('mAP50', 0):.4f}")
        satirlar.append(f"  mAP50-95: {metrikler.get('mAP50-95', 0):.4f}")
        satirlar.append(f"  Precision: {metrikler.get('precision', 0):.4f}")
        satirlar.append(f"  Recall:   {metrikler.get('recall', 0):.4f}")
        satirlar.append("")
        
        satirlar.append("SINIF BAZLI METRİKLER:")
        for sinif, m in metrikler.get("sinif_bazli", {}).items():
            satirlar.append(f"  {sinif}:")
            satirlar.append(f"    mAP50: {m.get('mAP50', 0):.4f}")
            satirlar.append(f"    Precision: {m.get('precision', 0):.4f}")
            satirlar.append(f"    Recall: {m.get('recall', 0):.4f}")
        satirlar.append("")
        
        # Sorun analizi
        satirlar.append("ANALİZ:")
        sb = metrikler.get("sinif_bazli", {})
        for sinif, m in sb.items():
            if m.get("mAP50", 0) < 0.7:
                satirlar.append(f"  ⚠ {sinif}: mAP50 düşük ({m.get('mAP50', 0):.2f})")
                satirlar.append(f"     - Sınıf dengesizliği olabilir, veri artırma önerilir")
            if m.get("recall", 0) < 0.7:
                satirlar.append(f"  ⚠ {sinif}: Recall düşük ({m.get('recall', 0):.2f})")
                satirlar.append(f"     - Kaçırılan nesneler var, confidence eşiği düşürülmeli")
            if m.get("precision", 0) < 0.7:
                satirlar.append(f"  ⚠ {sinif}: Precision düşük ({m.get('precision', 0):.2f})")
                satirlar.append(f"     - Yanlış pozitifler var, NMS eşiği artırılmalı")
        
        satirlar.append("")
        satirlar.append("=" * 60)
        
        rapor = "\n".join(satirlar)
        
        # Raporu dosyaya kaydet
        cikti_dir = Path(self.config["cikti_klasoru"])
        rapor_yolu = cikti_dir / "egitim_raporu.txt"
        with open(rapor_yolu, "w", encoding="utf-8") as f:
            f.write(rapor)
        
        return rapor


def egitim_baslat(config: Dict, durum_callback: Optional[Callable] = None) -> Dict:
    """Eğitimi başlatan wrapper fonksiyon."""
    pipeline = EgitimPipeline(config, durum_callback)
    return pipeline.calistir()


def main():
    """CLI giriş noktası."""
    import argparse
    ap = argparse.ArgumentParser(description="YOLO Eğitim Pipeline")
    ap.add_argument("--config", required=True, help="Konfigürasyon JSON dosyası")
    args = ap.parse_args()
    
    with open(args.config, "r", encoding="utf-8") as f:
        config = json.load(f)
    
    def durum_cb(faz, yuzde, mesaj, detay):
        print(f"[{faz}] %{yuzde:.0f} - {mesaj}")
    
    sonuc = egitim_baslat(config, durum_cb)
    
    print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    
    if not sonuc["basarili"]:
        sys.exit(1)


if __name__ == "__main__":
    main()

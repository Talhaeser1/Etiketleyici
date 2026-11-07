"""
Eğitim işçisi. Sunucu (app.py) bunu AYRI bir süreç olarak başlatır; böylece eğitim çökse bile
etiketleme arayüzü çalışmaya devam eder ve iptal edilebilir.

Bir tur şu adımlardan oluşur:
  1) hazırlık : etiketli 4K kareler parçalara (tile) bölünür, YOLO veri dosyaları yazılır
  2) eğitim   : uyumlu tamamlanmış eğitim varsa best.pt ağırlıklarından devam edilir; yoksa seçili başlangıç modeli kullanılır
  3) test     : dondurulmuş test setinde tam görüntü üzerinde mAP, precision, recall ölçülür
  4) tahmin   : etiketsiz kareler için ön etiket ve aday kutular üretilir, kararsızlık ve titreme hesaplanır

Elle çalıştırmak gerekmez; sunucu kendisi çağırır:
    python egitim.py --is "<calisma>/turlar/tur_001/is.json"
    python egitim.py --analiz "<calisma>/analiz_is.json"   (yalnızca test tahmini: Kılavuz sayfası için)

v3.6: test tahminleri test_tahmin.json olarak saklanır (Kılavuz sayfası bunlardan karışıklık tablosu ve
PR eğrisi çizer); öneriler kaydedilmeden önce temizlenir (grup kutusu + sınıf başına NMS).
v3.7 (Faz 2): her kare için öncelik puanının HAM ÖLÇÜLERİ de aynı çıkarım çıktısından hesaplanıp ozet.json'a
yazılır (entropi, kopya, yoğunluk, küçük nesne oranı, sınıf sayımı). Ağırlıklı birleştirme sunucuda yapılır,
böylece ağırlık değişince yeniden çıkarım gerekmez (bkz. oncelik.py).

v3.8 (Faz 3): öğretmen-öğrenci karşılaştırması ve pseudo label kalitesi.
  - Öğretmen = bir ÖNCEKİ turun modeli. Ek çıkarım yapılmaz: o turun tahminleri zaten diskte durur, iki liste
    karşılaştırılır. Böylece Deep Ensemble'ın faydası 6 GB ekran kartında bedava elde edilir.
  - Her kutu bir kalite puanı (PQ) alır: güven, öğretmenle uyuşma, kutu kararlılığı (IoU), çakışma şüphesi ve
    boyut makullüğü. Kutular kareler/*.json içinde 7. değer olarak bu puanla saklanır.
  - Self Check: anlaşmazlığın turlar boyunca hareketli ortalaması (oynak) tutulur.

v3.9 (Faz 4): güven kalibrasyonu.
  - Eğitimden sonra doğrulama kareleri tahmin edilir; her kutu gerçek etiketle eşleştirilip "doğru mu" bilgisi
    çıkarılır ve sınıf başına bir kalibratör öğrenilir (varsayılan: sıcaklık ölçekleme). Test seti bu işte
    KULLANILMAZ, yalnızca kalibrasyonun ne kadar işe yaradığını (ECE, MCE) ölçmek için kullanılır.
  - Etiketsiz karelerdeki bütün kararlar (eşik, kararsızlık, entropi, pseudo label kalitesi) kalibre güvenle
    verilir. Kutularda 6. değer kalibre güven, 8. değer ham güvendir.
  - Öğrenme eğrisi (mAP) ham çıktıyla ölçülmeye devam eder; sıcaklık ölçekleme sınıf içinde sırayı değiştirmediği
    için mAP zaten aynı kalır.
"""
import argparse
import itertools
import json
import os
import random
import sys
import time
import traceback
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from backend.servisler.aktif_ogrenme import kalibrasyon as K
from backend.servisler.aktif_ogrenme import oncelik as P
from backend.utils import ortak as O
from backend.utils.cikarim import cikarim_ayari, tahmin_et, sinif_eslemesi, sinif_hatasi


class Iptal(Exception):
    """Kullanıcı 'İptal' dedi."""


def bellek_hatasi(e):
    m = str(e).lower()
    return "out of memory" in m or "cuda error: out of memory" in m or type(e).__name__ == "OutOfMemoryError"


def hata_ozeti(e):
    m = str(e)
    ml = m.lower()
    if bellek_hatasi(e):
        return "Ekran kartı belleği yetmedi. Ayarlardan batch değerini küçült (örn. 4) ya da daha küçük model seç."
    if "not a loadable checkpoint" in ml or "unpickling" in ml or "corrupt" in ml or "truncated" in ml:
        return ("Model dosyası bozuk; büyük ihtimalle indirme yarıda kaldı. Uygulama klasöründeki .pt dosyasını silip "
                "yeniden indir (bağlantı: github.com/ultralytics/assets/releases/download/v8.4.0/yolo11n.pt). Ayrıntı: "
                + m[:160])
    if (".pt" in ml and ("no such file" in ml or "not found" in ml or "does not exist" in ml)) or "download" in ml \
            or isinstance(e, ConnectionError):
        return ("Model ağırlığı bulunamadı ya da indirilemedi. Seçtiğin ağırlık dosyasını (örn. yolo11n.pt) "
                "tarayıcıdan indirip uygulama klasörüne koy. Ayrıntı: " + m[:200])
    if "no module named" in ml:
        return "Eksik Python paketi: " + m[:200] + " (pip install ultralytics)"
    return f"{type(e).__name__}: {m[:400]}"


def yari_hassasiyet(cihaz):
    """Ekran kartında tahmini FP16 ile yap (2 kat hızlı). Ultralytics 8.4 'half' yerine 'quantize' kullanıyor;
    eski sürümlerde 'half' geçerli. Hangisi varsa o seçilir. İşlemcide FP32 kalır."""
    if cihaz == "cpu":
        return {}
    try:
        from ultralytics.cfg import DEFAULT_CFG_DICT

        if "quantize" in DEFAULT_CFG_DICT:
            return {"quantize": 16}
    except Exception:  # noqa: BLE001
        pass
    return {"half": True}


def ultralytics_ayarla():
    """Ultralytics her eğitimin başında yazı tipi (Arial.ttf) indirmeye çalışır; internet yarıda koparsa
    eğitimin tamamı hata verir. Yazı tipi sadece grafik çizimi için gerekli, bu yüzden indirme hatası yok sayılır."""
    try:
        import ultralytics.data.utils as du

        asil = du.check_font

        def guvenli(*a, **k):
            try:
                return asil(*a, **k)
            except Exception as e:  # noqa: BLE001
                print(f"[Bilgi] Yazı tipi indirilemedi, atlanıyor: {e}", flush=True)
                return None

        du.check_font = guvenli
    except Exception:  # noqa: BLE001
        pass


class Isci:
    def __init__(self, is_yolu):
        self.job = O.json_oku(is_yolu)
        if not self.job:
            raise SystemExit(f"İş dosyası okunamadı: {is_yolu}")
        j = self.job
        self.ayar = j["ayarlar"]
        self.cikti = Path(j["cikti"])
        self.durum_yolu = Path(j["durum_dosyasi"])
        self.iptal_yolu = Path(j["iptal_dosyasi"])
        self.images = Path(j["images"])
        self.labels = Path(j["labels"])
        self.siniflar = j["siniflar"]
        self.nc = len(self.siniflar)
        self.P = int(self.ayar["parca"])
        self.ov = float(self.ayar["ortusme"])
        self.son_yazma = 0.0
        self.t0 = time.time()
        self.bilgi = {"tur": j["tur"], "cihaz": None, "batch": None}
        self._parti = 0

    # -------------------------------------------------------------- durum / iptal
    def durum(self, asama, ilerleme=None, mesaj="", zorla=False, iptal_kontrol=True, **ek):
        if iptal_kontrol and self.iptal_yolu.exists():
            raise Iptal()
        simdi = time.time()
        if not zorla and simdi - self.son_yazma < 1.0:
            return
        self.son_yazma = simdi
        veri = {"tur": self.job["tur"], "asama": asama, "ilerleme": ilerleme, "mesaj": mesaj,
                "gecen_sn": round(simdi - self.t0), "zaman": simdi, **self.bilgi, **ek}
        try:
            O.json_yaz(self.durum_yolu, veri)
        except OSError:
            pass

    def log(self, *a):
        print(time.strftime("%H:%M:%S"), *a, flush=True)

    def etiket_yolu(self, ad):
        return self.labels / (Path(ad).stem + ".txt")

    # -------------------------------------------------------------- 1) hazırlık
    def parcala(self, ad, img_dir, lab_dir):
        """Bir etiketli kareyi parçalar. Nesne içeren tüm parçalar + boş parçaların bir kısmı kullanılır.
        Parça görüntüleri önbellekte saklanır; etiketleri her turda yeniden yazılır (etiket değişmiş olabilir)."""
        img_yol = self.images / ad
        W, H = O.goruntu_boyutu(img_yol)
        kutular, siniflar = O.etiket_piksel(self.etiket_yolu(ad), W, H, self.nc)
        alan = (kutular[:, 2] - kutular[:, 0]) * (kutular[:, 3] - kutular[:, 1])
        ad_kok = O.guvenli_ad(ad, img_yol.stat().st_size)
        rng = random.Random(ad_kok)
        bos_oran = float(self.ayar["bos_parca_orani"])
        secilen = []
        for (tx, ty, tw, th) in O.parcalar(W, H, self.P, self.ov):
            r = rng.random()  # her parça için çekilir: boş parça seçimi turlar arasında sabit kalsın
            satirlar = []
            if len(kutular):
                ix1 = np.maximum(kutular[:, 0], tx)
                iy1 = np.maximum(kutular[:, 1], ty)
                ix2 = np.minimum(kutular[:, 2], tx + tw)
                iy2 = np.minimum(kutular[:, 3], ty + th)
                gw, gh = ix2 - ix1, iy2 - iy1
                gorunen = np.clip(gw, 0, None) * np.clip(gh, 0, None) / np.maximum(alan, 1e-9)
                for m in np.nonzero((gw >= 2) & (gh >= 2) & (gorunen >= 0.25))[0]:
                    cx = ((ix1[m] + ix2[m]) / 2 - tx) / tw
                    cy = ((iy1[m] + iy2[m]) / 2 - ty) / th
                    satirlar.append(f"{int(siniflar[m])} {cx:.6f} {cy:.6f} {gw[m] / tw:.6f} {gh[m] / th:.6f}")
            if satirlar or r < bos_oran:
                secilen.append((tx, ty, tw, th, satirlar))

        eksik = [p for p in secilen if not (img_dir / f"{ad_kok}__{p[0]}_{p[1]}.jpg").exists()]
        if eksik:
            img = O.goruntu_oku(img_yol)
            if img is None:
                self.log(f"UYARI: okunamadı, atlandı: {ad}")
                return []
            if img.shape[1] != W or img.shape[0] != H:
                self.log(f"UYARI: boyut uyuşmazlığı, atlandı: {ad}")
                return []
            for (tx, ty, tw, th, _) in eksik:
                O.goruntu_yaz(img_dir / f"{ad_kok}__{tx}_{ty}.jpg", img[ty:ty + th, tx:tx + tw])
        yollar = []
        for (tx, ty, tw, th, satirlar) in secilen:
            ad_p = f"{ad_kok}__{tx}_{ty}"
            (lab_dir / f"{ad_p}.txt").write_text("\n".join(satirlar) + ("\n" if satirlar else ""), encoding="utf-8")
            yollar.append(str(img_dir / f"{ad_p}.jpg"))
        return yollar

    def veri_hazirla(self):
        kok = Path(self.job["parca_kok"])
        img_dir, lab_dir = kok / "images", kok / "labels"
        img_dir.mkdir(parents=True, exist_ok=True)
        lab_dir.mkdir(parents=True, exist_ok=True)
        for f in kok.rglob("*.cache"):  # Ultralytics etiket önbelleği: etiketler değişmiş olabilir, sil
            f.unlink(missing_ok=True)
        adlar = [("egitim", a) for a in self.job["egitim"]] + [("dogrulama", a) for a in self.job["dogrulama"]]
        listeler = {"egitim": [], "dogrulama": []}
        for i, (bolum, ad) in enumerate(adlar):
            self.durum("hazirlik", i / max(1, len(adlar)), f"Kareler parçalanıyor ({i + 1}/{len(adlar)})")
            listeler[bolum] += self.parcala(ad, img_dir, lab_dir)
        if not listeler["egitim"]:
            raise RuntimeError("Eğitim için hiç parça oluşmadı. Etiketli karelerde kutu var mı?")
        if not listeler["dogrulama"]:  # çok az veri: doğrulamayı eğitimden ödünç al
            listeler["dogrulama"] = listeler["egitim"][: max(1, len(listeler["egitim"]) // 10)]
        for bolum, yollar in listeler.items():
            (self.cikti / f"{bolum}.txt").write_text("\n".join(yollar) + "\n", encoding="utf-8")
        veri = {"path": str(kok), "train": str(self.cikti / "egitim.txt"), "val": str(self.cikti / "dogrulama.txt"),
                "names": self.siniflar}
        yaml_yol = self.cikti / "veri.yaml"
        O.json_yaz(yaml_yol, veri)  # JSON geçerli bir YAML'dır
        self.bilgi.update(egitim_parca=len(listeler["egitim"]), dogrulama_parca=len(listeler["dogrulama"]))
        self.log(f"Parçalar: eğitim {len(listeler['egitim'])}, doğrulama {len(listeler['dogrulama'])}")
        return yaml_yol

    # -------------------------------------------------------------- 2) eğitim
    def _cb_epoch_basi(self, tr):
        self._parti = 0

    def _cb_parti(self, tr):
        self._parti += 1
        nb = max(1, len(tr.train_loader))
        ep = (tr.epoch + min(self._parti, nb) / nb) / max(1, tr.epochs)
        self.durum("egitim", ep, f"Epoch {tr.epoch + 1}/{tr.epochs}", epoch=tr.epoch + 1, epochs=tr.epochs)

    def _cb_epoch_sonu(self, tr):
        if self.ayar.get("etki_tahmini") or self.job.get("save_period") is not None:
            yol = self.cikti / "checkpoint_lr.json"
            kayit = O.json_oku(yol, {}) or {}
            kayit[str(tr.epoch + 1)] = [float(g["lr"]) for g in tr.optimizer.param_groups]
            O.json_yaz(yol, kayit)
        m = getattr(tr, "metrics", None) or {}
        v = m.get("metrics/mAP50(B)")
        if v is not None:
            self.bilgi["val_map50"] = round(float(v), 4)
        self.durum("egitim", (tr.epoch + 1) / max(1, tr.epochs), f"Epoch {tr.epoch + 1}/{tr.epochs} bitti",
                   zorla=True, epoch=tr.epoch + 1, epochs=tr.epochs)

    def egit(self, yaml_yol):
        import torch
        from ultralytics import YOLO

        a = self.ayar
        E = int(self.job["epochs"])
        batch = int(a["batch"])
        if self.cihaz == "cpu" and batch == -1:
            batch = 8
        workers, amp = int(a["workers"]), True
        if a.get("guvenli_mod"):
            # Önceki tur Windows'ta çöktü: en sık sebepler veri yükleyici işçileri, otomatik batch ve AMP denetimi.
            workers, amp = 0, False
            batch = 4 if batch == -1 else max(2, batch // 2)
            self.log(f"Güvenli mod: workers 0, batch {batch}, AMP kapalı (önceki çökmeye karşı; Ayarlar'dan kapatılabilir).")
        deneme = 0
        while True:
            try:
                self.bilgi["batch"] = "otomatik" if batch == -1 else batch
                model = YOLO(self.job["baslangic_agirlik"])
                if self.job.get("sicak"):
                    names = model.names
                    names = [names[k] for k in sorted(names)] if isinstance(names, dict) else list(names)
                    if [str(n).lower() for n in names] != [str(n).lower() for n in self.siniflar]:
                        raise RuntimeError("Devam modeli ile veri setinin sınıfları veya sınıf sırası uyuşmuyor. Modeli kontrol et.")
                model.add_callback("on_train_epoch_start", self._cb_epoch_basi)
                model.add_callback("on_train_batch_end", self._cb_parti)
                model.add_callback("on_fit_epoch_end", self._cb_epoch_sonu)
                model.train(
                    data=str(yaml_yol), epochs=E, patience=int(a["patience"]), imgsz=self.P, batch=batch,
                    workers=workers, device=self.cihaz, project=str(self.cikti), name=f"egitim{deneme}",
                    exist_ok=True, plots=False, verbose=False, seed=int(self.job.get("seed", 42)), deterministic=False, amp=amp,
                    **({"save_period": int(self.job.get("save_period", max(1, E // 5)))}
                       if self.job.get("save_period") is not None or a.get("etki_tahmini") else {}),
                    flipud=float(a["dikey_cevirme"]), close_mosaic=max(0, min(10, E // 2)),
                )
                break
            except Iptal:
                raise
            except Exception as e:  # noqa: BLE001
                if bellek_hatasi(e) and deneme < 3 and batch != 1:
                    deneme += 1
                    batch = 8 if batch == -1 else max(1, batch // 2)
                    self.log(f"Bellek yetmedi, batch={batch} ile yeniden deneniyor.")
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                    continue
                raise
        tr = model.trainer
        kayit = Path(tr.save_dir) / "weights"
        en_iyi = kayit / "best.pt" if (kayit / "best.pt").exists() else kayit / "last.pt"
        if not en_iyi.exists():
            raise RuntimeError("Eğitim bitti ama ağırlık dosyası bulunamadı.")
        self.bilgi["epoch_yapilan"] = int(tr.epoch) + 1
        del model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        return en_iyi

    # -------------------------------------------------------------- 3-4) parçalı tahmin
    def goruntuler(self, adlar):
        """Kareleri arka planda önceden okur (4K jpeg çözmek yavaş; ekran kartı beklemesin)."""
        with ThreadPoolExecutor(2) as ex:
            it = iter(adlar)
            kuyruk = deque((a, ex.submit(O.goruntu_oku, self.images / a)) for a in itertools.islice(it, 3))
            while kuyruk:
                ad, f = kuyruk.popleft()
                sonraki = next(it, None)
                if sonraki is not None:
                    kuyruk.append((sonraki, ex.submit(O.goruntu_oku, self.images / sonraki)))
                img = f.result()
                if img is None:
                    self.log(f"UYARI: okunamadı, atlandı: {ad}")
                    continue
                yield ad, img

    def parcali_tahmin(self, model, img, conf, max_det):
        return self._ortak_tahmin(model, img, {"tam_kare": False, "imgsz": self.P,
                                            "genislik": self.job.get("tam_genislik", 0)}, conf, max_det)

    def _ortak_tahmin(self, model, img, meta, conf, max_det):
        esle = sinif_eslemesi(model.names, self.siniflar)
        if not any(v is not None for v in esle.values()):
            raise ValueError(sinif_hatasi(self.siniflar))
        kutular = tahmin_et(model, img, cikarim_ayari(meta, {"conf": conf}), esle,
                           max_det=max_det, batch=getattr(self, "tahmin_batch", 1),
                           ortusme=getattr(self, "ov", .2), device=getattr(self, "cihaz", None))
        a = np.asarray(kutular, dtype=float).reshape(-1, 6)
        return a[:, 2:], a[:, 1], a[:, 0].astype(np.int64)

    def temizle(self, b, s, c):
        """Önerileri temizler: grup kutusu + sınıf başına NMS (Ayarlar: oneri_nms, grup_filtre)."""
        return O.oneri_temizle(b, s, c, nms_iou=float(self.ayar.get("oneri_nms", 0.5)),
                               grup=bool(self.ayar.get("grup_filtre", True)))

    def kalibre_et(self, model):
        """Doğrulama karelerinden sınıf başına kalibratör öğrenir. Döner: (kalibratör, doğrulama ölçüleri).
        Doğrulama kareleri eğitimde gradyan için kullanılmadı; kalibrasyon için doğru yerdir (Guo vd. 2017)."""
        yontem = str(self.ayar.get("kalibrasyon", K.VARSAYILAN_YONTEM))
        if yontem == "kapali":
            self.log("Kalibrasyon kapalı (Ayarlar). Ham güven kullanılacak.")
            return K.SinifKalibratoru("kimlik"), None
        kareler = list(self.job.get("dogrulama") or [])[:int(self.ayar.get("kalibrasyon_kare", 80))]
        if len(kareler) < 5:
            self.log(f"Kalibrasyon için yeterli doğrulama karesi yok ({len(kareler)}); ham güven kullanılacak.")
            return K.SinifKalibratoru("kimlik"), None
        conf_aday = float(self.ayar.get("conf_aday", 0.05))
        tahmin, gercek = {}, {}
        for i, (ad, img) in enumerate(self.goruntuler(kareler)):
            self.durum("kalibrasyon", i / len(kareler), f"Güven kalibrasyonu ({i + 1}/{len(kareler)})")
            H, W = img.shape[:2]
            gercek[ad] = O.etiket_piksel(self.etiket_yolu(ad), W, H, self.nc)
            tahmin[ad] = self.temizle(*self.kare_tahmin(model, img, conf=conf_aday, max_det=100))
        zorluk = {c: [] for c in range(self.nc)}
        for ad, (b, s, c) in tahmin.items():
            gb, gc = gercek[ad]
            for cls in range(self.nc):
                idx = np.flatnonzero(c == cls)
                for i, _, iou in P.eslesme_ciftleri(b[idx], gb[gc == cls]):
                    zorluk[cls].append(1 - float(s[idx[i]])**.6 * float(iou)**.4)
        self.zorluk_agirlik = {str(c): P.zorluk_katsayisi(float(np.mean(v)) if len(v) >= 30 else 1)
                              for c, v in zorluk.items()}
        O.json_yaz(self.cikti / "zorluk.json", {"agirlik": self.zorluk_agirlik,
                   "ornek": {str(c): len(v) for c, v in zorluk.items()}, "uyarlama": "doğrulama eşleşmesi; en az 30 kutu"})
        skor, dogru, sinif = K.ornekler(tahmin, gercek, self.nc, min_skor=conf_aday)
        if len(skor) < K.SINIF_MIN_ORNEK or dogru.sum() == 0 or dogru.sum() == len(dogru):
            self.log(f"Kalibrasyon için örnek yetersiz ({len(skor)} kutu); ham güven kullanılacak.")
            return K.SinifKalibratoru("kimlik"), None
        kal = K.SinifKalibratoru(yontem).ogren(skor, dogru, sinif)
        once, sonra = K.ece_mce(skor, dogru), K.ece_mce(kal.donustur(skor, sinif), dogru)
        T = {c: round(k.T, 3) for c, k in kal.sinif.items() if hasattr(k, "T")}
        self.log(f"Kalibrasyon ({yontem}, {len(kareler)} doğrulama karesi, {len(skor)} kutu): "
                 f"ECE {once['ece']:.3f} -> {sonra['ece']:.3f}" + (f" | sınıf başına T: {T}" if T else ""))
        return kal, {"kare": len(kareler), "once": once, "sonra": sonra}

    def kalibrasyon_kaydet(self, kal, dogrulama, test_teshis, uygulandi):
        """kalibrasyon.json: kalibratörün kendisi + doğrulama ve testteki ECE/MCE + güvenilirlik diyagramı."""
        veri = {"tur": self.job["tur"], "uygulandi": bool(uygulandi), "kalibrator": kal.sozluk(),
                "dogrulama": dogrulama, "test": test_teshis}
        O.json_yaz(self.cikti / "kalibrasyon.json", veri)
        return veri

    def kalibrasyon_teshis(self, kal, tahmin, gercek):
        """Testte kalibrasyonun etkisi: temizlenmiş önerilerde (kullanıcının gördüğü kutular) önce/sonra ECE,
        MCE ve güvenilirlik diyagramı. Test kalibrasyonu öğrenmek için değil, yalnızca ölçmek için kullanılır."""
        conf_aday = float(self.ayar.get("conf_aday", 0.05))
        temiz = {a: self.temizle(*v) for a, v in tahmin.items()}
        skor, dogru, sinif = K.ornekler(temiz, gercek, self.nc, min_skor=conf_aday)
        if not len(skor):
            return None
        ks = kal.donustur(skor, sinif)
        return {"once": K.ece_mce(skor, dogru), "sonra": K.ece_mce(ks, dogru),
                "guvenilirlik_once": K.guvenilirlik(skor, dogru), "guvenilirlik_sonra": K.guvenilirlik(ks, dogru),
                "sinif": {str(c): {"once": K.ece_mce(skor[sinif == c], dogru[sinif == c]),
                                   "sonra": K.ece_mce(ks[sinif == c], dogru[sinif == c])}
                          for c in np.unique(sinif)}}

    def test_tahmin_et(self, model):
        """Test karelerini tahmin eder; ham tahminleri test_tahmin.json'a yazar (Kılavuz sayfası bunu kullanır)."""
        test = self.job["test"]
        tahmin, gercek, kayit = {}, {}, {}
        for i, (ad, img) in enumerate(self.goruntuler(test)):
            self.durum("test", i / len(test), f"Test setinde ölçülüyor ({i + 1}/{len(test)})")
            H, W = img.shape[:2]
            gercek[ad] = O.etiket_piksel(self.etiket_yolu(ad), W, H, self.nc)
            b, sk, c = self.kare_tahmin(model, img, conf=0.01, max_det=100)
            tahmin[ad] = (b, sk, c)
            kayit[ad] = {"w": W, "h": H, "k": [[round(float(x1), 1), round(float(y1), 1), round(float(x2), 1),
                                                round(float(y2), 1), int(cc), round(float(ss), 4)]
                                               for (x1, y1, x2, y2), ss, cc in zip(b, sk, c)]}
        O.json_yaz(self.cikti / "test_tahmin.json", {"tur": self.job["tur"], "kareler": kayit})
        return tahmin, gercek

    def test_degerlendir(self, model, kal=None, dogrulama=None, uygulandi=False):
        test = self.job["test"]
        if not test:
            self.log("Test setinde etiketli kare yok, ölçüm atlandı.")
            return None
        kal = kal or K.SinifKalibratoru("kimlik")
        tahmin, gercek = self.test_tahmin_et(model)
        conf = float(self.ayar["conf_on_etiket"])
        m = O.degerlendir(tahmin, gercek, self.nc, conf_pr=conf)
        if m:
            m["test_kare"] = len(gercek)
            self.log(f"Test: mAP50={m['map50']:.4f} mAP50-95={m['map5095']:.4f} P={m['p']:.3f} R={m['r']:.3f}")
            # Öğrenme eğrisi ham tahminle ölçülür (eski turlarla karşılaştırılabilsin). Kullanıcının gördüğü
            # kutuların (temizlenmiş ve kalibre edilmiş) P/R değeri ayrıca kaydedilir: eşik bu ölçekte uygulanır.
            def gorunen(v):
                b_, s_, c_ = self.temizle(*v)
                return b_, kal.donustur(s_, c_), c_
            mt = O.degerlendir({a: gorunen(v) for a, v in tahmin.items()}, gercek, self.nc, conf_pr=conf, ayrinti=True)
            if mt:
                m["temiz"] = {"p": mt["p"], "r": mt["r"], "map50": mt["map50"],
                              "sinif": {k: {"p": v["p"], "r": v["r"]} for k, v in mt["sinif"].items()}}
                # Tur raporu (v4.2): sınıf başına TP/FP/FN, P, R, F1, AP ve karışıklık tablosu, ön etiket eşiğinde
                m["rapor"] = {"conf": conf, "map50": mt["map50"], "map5095": mt["map5095"],
                              "karisiklik": mt.get("karisiklik"),
                              "sinif": {k: {a: v.get(a) for a in ("p", "r", "f1", "tp", "fp", "fn", "ap50", "ap5095", "nesne")}
                                        for k, v in mt["sinif"].items()}}
                self.log(f"Kullanıcının gördüğü öneriler (temiz + kalibre): P={mt['p']:.3f} R={mt['r']:.3f}")
            teshis = self.kalibrasyon_teshis(kal, tahmin, gercek)
            if teshis:
                self.kalibrasyon_kaydet(kal, dogrulama, teshis, uygulandi=uygulandi)
            if teshis and kal.yontem != "kimlik":
                m["kalibrasyon"] = {"yontem": kal.yontem, "ece_once": teshis["once"]["ece"],
                                    "ece_sonra": teshis["sonra"]["ece"], "mce_once": teshis["once"]["mce"],
                                    "mce_sonra": teshis["sonra"]["mce"],
                                    "T": {c: round(k.T, 3) for c, k in kal.sinif.items() if hasattr(k, "T")}}
                self.log(f"Testte kalibrasyon: ECE {teshis['once']['ece']:.3f} -> {teshis['sonra']['ece']:.3f}, "
                         f"MCE {teshis['once']['mce']:.3f} -> {teshis['sonra']['mce']:.3f}")
        return m

    def sinif_boyutlari(self):
        """Etiketli karelerdeki kutuların sınıf başına ortanca kenar uzunluğu (piksel).
        Pseudo label kalitesindeki 'boyut makullüğü' bunu ölçüt alır: bir sınıfın nesneleri hep benzer
        büyüklükteyse, çok sapan bir kutu büyük olasılıkla hatalıdır (anormal boyut)."""
        from collections import defaultdict

        kenar = defaultdict(list)
        for ad in self.job.get("etiketli_havuz", [])[:300]:   # 300 kare yeterli; hepsi okunmaz
            try:
                W, H = O.goruntu_boyutu(self.images / ad)
            except OSError:
                continue
            for c, _cx, _cy, w, h in O.etiket_oku(self.etiket_yolu(ad)):
                if 0 <= c < self.nc and w > 0 and h > 0:
                    kenar[int(c)].append((w * W * h * H) ** 0.5)
        return {c: float(np.median(v)) for c, v in kenar.items() if v}

    def ogretmen_oku(self, ad):
        """Bir önceki turun bu kare için ürettiği kutular (varsa). Ek çıkarım yok, dosyadan okunur."""
        kok = self.job.get("onceki_tahmin")
        if not kok:
            return None
        veri = O.json_oku(Path(kok) / (Path(ad).stem + ".json"))
        if not veri or not veri.get("k"):
            return (np.zeros((0, 4)), np.zeros(0, dtype=np.int64)) if veri else None
        a = np.asarray(veri["k"], dtype=np.float64)
        return a[:, :4], a[:, 4].astype(np.int64)

    def tahmin_et(self, model, kal=None):
        kal = kal or K.SinifKalibratoru("kimlik")
        a = self.ayar
        adlar = self.job["tahmin"]
        kat = self.cikti / "tahmin" / "kareler"
        kat.mkdir(parents=True, exist_ok=True)
        conf_on = float(a["conf_on_etiket"])
        boyut = self.sinif_boyutlari()
        eski_ozet = (O.json_oku(Path(self.job["onceki_tahmin"]).parent / "ozet.json", {}) or {}).get("kareler", {}) \
            if self.job.get("onceki_tahmin") else {}
        ogretmen_var = 0
        varlik, kareler = {}, {}
        for i, (ad, img) in enumerate(self.goruntuler(adlar)):
            self.durum("tahmin", i / max(1, len(adlar)), f"Ön etiketler hazırlanıyor ({i + 1}/{len(adlar)})")
            H, W = img.shape[:2]
            b, s, c = self.kare_tahmin(model, img, conf=float(a["conf_aday"]), max_det=100)
            b, s, c = self.temizle(b, s, c)  # v3.6: grup kutusu ve kopya kutular atılır
            b, s, c = b[:500], s[:500], c[:500]  # birleştirme skor sırasıyla döner
            # Faz 4: bundan sonraki bütün kararlar kalibre güvenle (ham güven yalnızca kayıt için saklanır)
            s_ham = s.copy()
            s = kal.donustur(s_ham, c)
            on = s >= conf_on
            varlik[ad] = (b[on], c[on])
            # Öncelik bileşenlerinin ham ölçüleri: ek çıkarım yok, hepsi yukarıdaki tek geçişin çıktısından türetilir.
            olcu = P.ham_olculer(b, s, c, W, H, conf_on)
            # Faz 3: öğretmen (bir önceki turun modeli) ile karşılaştırma ve kutu başına kalite puanı.
            ogr = self.ogretmen_oku(ad)
            kk = sinif_cevrilen = None
            if ogr is not None:
                ogretmen_var += 1
                n_es, iou_es, _ = P.eslestir(b[on], c[on], ogr[0], ogr[1])
                ts = P.anlasmazlik(n_es, int(on.sum()), len(ogr[0]))
                if n_es:   # kutu kararlılığı: eşleşen kutuların kenarı ne kadar oynadı
                    kk = 1.0 - float(iou_es[iou_es > 0].mean())
                cift = P.eslesme_ciftleri(b[on], ogr[0])
                if cift:   # aynı nesneye önceki model başka sınıf demiş mi
                    cg = c[on]
                    sinif_cevrilen = sum(1 for i, j, _ in cift if cg[i] != ogr[1][j]) / len(cift)
            else:
                n_es, iou_es, ts = 0, np.zeros(int(on.sum())), None
            pq_kutu, gorunen_sira = self.kutu_kaliteleri(b, s, c, on, iou_es, ogr is not None, boyut, conf_on, W, H)
            kutular = [[round(float(x1)), round(float(y1)), round(float(x2)), round(float(y2)), int(cc),
                        round(float(ss), 3), round(float(pq), 3), round(float(sh), 3)]
                       for (x1, y1, x2, y2), ss, cc, pq, sh in zip(b, s, c, pq_kutu, s_ham)]
            O.json_yaz(kat / (Path(ad).stem + ".json"),
                       {"w": W, "h": H, "k": kutular, "temiz": True, "pq": True, "kal": kal.yontem})
            pq_kare = P.kare_pq([pq_kutu[i] for i in gorunen_sira])
            oynak = eski_ozet.get(ad, {}).get("oynak", 0.0)
            kareler[ad] = {"U": P.dcus_puani(s, c, getattr(self, "zorluk_agirlik", {})), "u": round(O.kararsizlik(s), 4), "t": 0.0,
                           **{k2: (round(v, 4) if isinstance(v, float) else v) for k2, v in olcu.items()},
                           "pq": round(float(pq_kare), 4), "seviye": P.seviye(pq_kare, *self.pq_sinirlari())}
            if kk is not None:
                kareler[ad]["kk"] = round(kk, 4)
            if sinif_cevrilen is not None:
                kareler[ad]["sinif_bel"] = round(max(kareler[ad].get("sinif_bel", 0.0), sinif_cevrilen), 4)
            if ts is not None:
                kareler[ad]["ts"] = round(float(ts), 4)
                kareler[ad]["oynak"] = round(0.5 * float(oynak) + 0.5 * float(ts), 4)
            elif oynak:
                kareler[ad]["oynak"] = round(float(oynak), 4)
        if a.get("titreme", True):
            sira = self.job["tum_sira"]
            konum = {x: i for i, x in enumerate(sira)}
            etiketli = set(self.job["etiketli_havuz"])
            gerekli = {sira[j] for ad in kareler for j in (konum[ad] - 1, konum[ad] + 1)
                       if 0 <= j < len(sira) and sira[j] in etiketli}
            for ad in gerekli:
                try:
                    W, H = O.goruntu_boyutu(self.images / ad)
                except OSError:
                    continue
                varlik[ad] = O.etiket_piksel(self.etiket_yolu(ad), W, H, self.nc)
            for ad, t in O.titreme_skorlari(sira, varlik, list(kareler)).items():
                kareler[ad]["t"] = round(t, 4)
        sev = {1: 0, 2: 0, 3: 0}
        for v in kareler.values():
            sev[v.get("seviye", 2)] += 1
        O.json_yaz(self.cikti / "tahmin" / "ozet.json",
                   {"tur": self.job["tur"], "kareler": kareler, "seviye_sayim": sev, "ogretmen_kare": ogretmen_var})
        self.log(f"Pseudo label seviyeleri: {sev[1]} çok emin, {sev[2]} orta, {sev[3]} emin değil"
                 + (f" (öğretmen karşılaştırması {ogretmen_var} karede yapıldı)" if ogretmen_var else
                    " (ilk tur: öğretmen yok, karşılaştırma sonraki turda başlar)"))
        self.bilgi["seviye_sayim"] = sev
        return len(kareler)

    def vektor_kaydet(self, model, agirlik):
        from backend.depolama.kare_secim import icerik_ozeti
        from backend.servisler.video.kare_vektor import YoloVektorHook

        adlar = list(dict.fromkeys(self.job.get("etiketli_havuz", []) + self.job.get("tahmin", [])
                                  + self.job.get("test", [])))
        if not adlar:
            return
        xs, isimler = [], []
        # Tahmin aşaması predictor'ı ısıttı; boş havuzda da fuse hook'tan önce olmalı.
        ilk = O.goruntu_oku(self.images / adlar[0])
        self.tam_tahmin(model, ilk, .05, imgsz=640)
        with YoloVektorHook(model) as hook:
            for ad, img in self.goruntuler(adlar):
                self.durum("vektor", len(xs) / len(adlar), "SPPF-GAP vektörleri çıkarılıyor")
                hook.sifirla()
                self.tam_tahmin(model, img, .05, imgsz=640)
                xs.append(hook.al())
                isimler.append(ad)
            katman = hook.katman
        np.savez_compressed(self.cikti / "tahmin" / "vektorler.npz", adlar=np.asarray(isimler),
                            vektorler=np.asarray(xs, dtype=np.float32), katman=katman,
                            model_sha256=icerik_ozeti(agirlik))

    def pq_sinirlari(self):
        return float(self.ayar.get("pq_yuksek", P.PQ_YUKSEK)), float(self.ayar.get("pq_dusuk", P.PQ_DUSUK))

    def kutu_kaliteleri(self, b, s, c, on, iou_es, ogretmen_var, boyut, conf_on, W, H):
        """Her kutu için pseudo label kalitesi (PQ). Eşiğin altındaki kutular da puanlanır (kullanıcı eşiği
        düşürürse hazır olsun), ama kare puanı yalnızca gösterilen kutulardan hesaplanır."""
        from backend.utils import ortak as O2

        n = len(b)
        pq = [0.0] * n
        gorunen = [i for i in range(n) if on[i]]
        cakisan = set()
        if len(gorunen) > 1:
            bg = b[gorunen]
            M = O2.iou_matrisi(bg, bg)
            np.fill_diagonal(M, 0.0)
            ayni = c[gorunen][:, None] == c[gorunen][None, :]
            for yerel, genel in enumerate(gorunen):
                if (ayni[yerel] & (M[yerel] >= 0.3) & (M[yerel] < 0.8)).any():
                    cakisan.add(genel)
        for yerel, i in enumerate(gorunen):
            kenar = float(((b[i, 2] - b[i, 0]) * (b[i, 3] - b[i, 1])) ** 0.5)
            ort = boyut.get(int(c[i]))
            pq[i] = P.kutu_pq(float(s[i]), conf_on,
                              ogretmen=(bool(iou_es[yerel] > 0) if ogretmen_var else None),
                              kararlilik=(float(iou_es[yerel]) if ogretmen_var and iou_es[yerel] > 0 else None),
                              cakisma=i in cakisan,
                              boyut_orani=(kenar / ort if ort else None))
        for i in range(n):
            if not on[i]:
                pq[i] = round(P.kutu_pq(float(s[i]), conf_on), 3)   # gösterilmeyen kutu: yalnızca güvenden
        return pq, gorunen

    # -------------------------------------------------------------- ana akış
    def cihaz_hazirla(self):
        import torch

        istek = str(self.ayar.get("cihaz") or "").strip()
        self.cihaz = istek if istek else ("0" if torch.cuda.is_available() else "cpu")
        self.bilgi["cihaz"] = (torch.cuda.get_device_name(0) if self.cihaz != "cpu" and torch.cuda.is_available()
                               else "işlemci (CPU)")
        self.tahmin_batch = 16 if self.cihaz != "cpu" else 4
        self.hassasiyet = yari_hassasiyet(self.cihaz)
        ultralytics_ayarla()

    def analiz(self):
        """Yalnızca test tahmini: mevcut bir modelle test karelerini tahmin edip test_tahmin.json yazar."""
        from ultralytics import YOLO

        self.cihaz_hazirla()
        self.log(f"Analiz | cihaz: {self.bilgi['cihaz']} | model: {self.job['agirlik']} | test: {len(self.job['test'])} kare")
        self.durum("test", 0, "Model yükleniyor", zorla=True)
        model = YOLO(self.job["agirlik"])
        kal, dogrulama = self.kalibre_et(model)
        tahmin, gercek = self.test_tahmin_et(model)
        teshis = self.kalibrasyon_teshis(kal, tahmin, gercek)
        if teshis:
            # Bu turun önerileri ham güvenle üretilmişti: kalibrasyon yalnızca ölçülür, uygulanmaz (uygulandi=False).
            self.kalibrasyon_kaydet(kal, dogrulama, teshis, uygulandi=False)
        return {"test_kare": len(self.job["test"])}

    def kare_tahmin(self, model, img, conf, max_det):
        """Bir karenin tahmini. Bu uygulamada eğitilen modeller 640 px parçalarla eğitildiği için parçalı tahmin
        edilir. Dışarıda, kareler küçültülerek eğitilmiş bir model (ör. 1280 px resim, imgsz 640) eklendiyse tam kare
        tahmin edilir: nesneler modele eğitimde gördüğü boyutta görünür. Parçalı tahmin o modelde nesneleri ~6 kat
        büyük gösterirdi (v4.5)."""
        if self.job.get("tam_kare"):
            return self.tam_tahmin(model, img, conf=conf, imgsz=int(self.job.get("tam_imgsz", 640)), max_det=300,
                                   on_genislik=int(self.job.get("tam_genislik") or 0))
        return self.parcali_tahmin(model, img, conf=conf, max_det=max_det)

    def tam_tahmin(self, model, img, conf, imgsz=1280, max_det=300, on_genislik=0):
        return self._ortak_tahmin(model, img, {"tam_kare": True, "imgsz": imgsz,
                                            "genislik": on_genislik}, conf, max_det)

    def video(self):
        """Video testi (v4.3): seçilen turun modeliyle bir videoyu kare kare tahmin eder.

        Sonuçlar tespit.jsonl dosyasına satır satır yazılır (her işlenen kare bir satır; koordinatlar 0-1 arası).
        Tarayıcı orijinal videoyu oynatırken kutuları üstüne çizer. Kutular düşük bir alt eşikle (esik_alt) saklandığı
        için güven eşiği, sınıf filtresi gibi görünüm ayarları videoyu yeniden işlemeden değiştirilebilir.
        Uygulamadaki gibi: parçalı çıkarım, öneri temizleme (grup + kopya kutu) ve o turun güven kalibrasyonu."""
        import cv2
        from ultralytics import YOLO

        j = self.job
        self.cihaz_hazirla()
        cap = cv2.VideoCapture(j["video"])
        if not cap.isOpened():
            raise RuntimeError("Video açılamadı. Codec desteklenmiyor olabilir; ffmpeg ile H.264 MP4'e çevirip dene.")
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        bas = int(float(j.get("bas") or 0) * fps)
        bit = min(toplam, int(float(j["bit"]) * fps)) if j.get("bit") else toplam
        adim = max(1, int(j.get("adim", 3)))
        if bas:
            cap.set(cv2.CAP_PROP_POS_FRAMES, bas)
        islenecek = max(1, len(range(bas, bit, adim)))
        parcali = bool(j.get("parcali", True))
        esik_alt = float(j.get("esik_alt", 0.1))
        kal = K.SinifKalibratoru.sozlukten(j["kalibrator"]) if j.get("kalibrator") else K.SinifKalibratoru("kimlik")
        self.log(f"Video testi | {W}x{H}, {fps:.2f} fps, {toplam} kare | işlenecek {islenecek} kare (her {adim} karede bir) | "
                 f"{'parçalı' if parcali else 'tam kare'} | model: {j['agirlik']} | kalibrasyon: {kal.yontem}")
        self.durum("video", 0, "Model yükleniyor", zorla=True, islenen=0, islenecek=islenecek)
        model = YOLO(j["agirlik"])
        t0, islenen, no = time.time(), 0, bas
        with open(self.cikti / "tespit.jsonl", "w", encoding="utf-8") as out:
            while no < bit:
                if not cap.grab():          # atlanan kareler çözülmez (hızlı)
                    break
                if (no - bas) % adim == 0:
                    ok, img = cap.retrieve()
                    if not ok:
                        break
                    b, sk, c = (self.parcali_tahmin(model, img, conf=esik_alt, max_det=100) if parcali
                                else self.tam_tahmin(model, img, conf=esik_alt))
                    b, sk, c = self.temizle(b, sk, c)
                    sk = kal.donustur(sk, c)
                    m = sk >= esik_alt
                    kutular = [[round(float(x1) / W, 4), round(float(y1) / H, 4), round(float(x2) / W, 4),
                                round(float(y2) / H, 4), int(cc), round(float(ss), 3)]
                               for (x1, y1, x2, y2), ss, cc in zip(b[m], sk[m], c[m])]
                    out.write(json.dumps({"k": no, "t": round(no / fps, 3), "b": kutular}, separators=(",", ":")) + "\n")
                    out.flush()
                    islenen += 1
                    hiz = islenen / max(1e-6, time.time() - t0)
                    self.durum("video", islenen / islenecek, f"{islenen}/{islenecek} kare", islenen=islenen,
                               islenecek=islenecek, hiz=round(hiz, 2), kalan_sn=round((islenecek - islenen) / hiz))
                no += 1
        cap.release()
        self.log(f"Video testi bitti: {islenen} kare, {time.time() - t0:.0f} sn")
        return {"islenen": islenen, "fps": fps, "W": W, "H": H, "toplam": toplam, "adim": adim, "parcali": parcali}

    def calis(self):
        self.cihaz_hazirla()
        self.log(f"Tur {self.job['tur']} | cihaz: {self.bilgi['cihaz']} | başlangıç: {self.job['baslangic_agirlik']}"
                 f" | epoch: {self.job['epochs']} | eğitim kare: {len(self.job['egitim'])}"
                 f" | doğrulama: {len(self.job['dogrulama'])} | test: {len(self.job['test'])}")
        from ultralytics import YOLO

        if self.job.get("dis_model"):
            # v4.5: dışarıdan eklenen model. Eğitim yapılmaz; model test setinde ölçülür, güveni kalibre edilir ve
            # etiketsiz kareleri tahmin eder. Sınıfları veri setininkiyle aynı sırada olmalı.
            en_iyi = Path(self.job["baslangic_agirlik"])
            self.log(f"Dışarıdan eklenen model: {en_iyi} | eğitim yapılmayacak | "
                     f"tahmin: {'tam kare, imgsz ' + str(self.job.get('tam_imgsz', 640)) if self.job.get('tam_kare') else 'parçalı'}"
                     + (f" | kare önce {self.job['tam_genislik']} px'e alan ortalamasıyla küçültülür (eğitimdeki gibi)"
                        if self.job.get("tam_kare") and self.job.get("tam_genislik") else ""))
            model = YOLO(str(en_iyi))
            adlar = model.names if isinstance(model.names, dict) else dict(enumerate(model.names))
            model_siniflari = [str(adlar[i]) for i in sorted(adlar)]
            if [c.lower() for c in model_siniflari] != [c.lower() for c in self.siniflar]:
                raise RuntimeError(f"Modelin sınıfları {model_siniflari}, veri setininkiler {self.siniflar}. "
                                   "Aynı adlarla ve aynı sırada olmalı (ör. 0 insan, 1 tasit).")
        else:
            self.durum("hazirlik", 0, "Hazırlanıyor", zorla=True)
            yaml_yol = self.veri_hazirla()
            self.durum("egitim", 0, "Eğitim başlıyor", zorla=True)
            en_iyi = self.egit(yaml_yol)
            self.log(f"Eğitim bitti: {en_iyi}")
            model = YOLO(str(en_iyi))
        kal, dogrulama = self.kalibre_et(model)
        metrik = self.test_degerlendir(model, kal, dogrulama, uygulandi=True)
        n = self.tahmin_et(model, kal)
        if self.job.get("vektor_kaydet", True):
            self.vektor_kaydet(model, en_iyi)
        self.log(f"{n} kare için ön etiket hazır.")
        return {"agirlik": str(en_iyi), "metrik": metrik, "tahmin_kare": n,
                "seviye_sayim": self.bilgi.get("seviye_sayim")}


def cokme_korumasi():
    """Windows'ta yerel çökmelere (ör. 0xC0000005 erişim ihlali) karşı üç önlem (v4.2):
      1) faulthandler: süreç yerel bir hatayla ölürse o anki Python yığını log.txt'ye yazılır; hatanın
         hangi satırda (eğitim, veri yükleme, tahmin) olduğu böylece görülür.
      2) SetErrorMode: Windows'un "python.exe - Uygulama Hatası" penceresi açılmaz. O pencere açıkken süreç
         'Tamam'a basılana kadar asılı kalıyordu ve sunucu eğitimin hâlâ sürdüğünü sanıyordu.
      3) OpenCV'nin kendi iş parçacıkları kapatılır: PyTorch'un OpenMP'siyle aynı süreçte çakışması Windows'ta
         bilinen bir çökme sebebidir; kare okuma zaten ayrı iş parçacığında yapılıyor."""
    import faulthandler

    faulthandler.enable(all_threads=True)          # stderr -> log.txt
    if os.name == "nt":
        try:
            import ctypes

            ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002 | 0x8000)   # kritik hata / GP hatası / dosya kutusu yok
        except Exception:  # noqa: BLE001
            pass
    try:
        import cv2

        cv2.setNumThreads(0)
    except Exception:  # noqa: BLE001
        pass


def main():
    cokme_korumasi()
    ap = argparse.ArgumentParser()
    ap.add_argument("--is", dest="is_yolu")
    ap.add_argument("--analiz", dest="analiz_yolu")
    ap.add_argument("--video", dest="video_yolu")
    args = ap.parse_args()
    if not args.is_yolu and not args.analiz_yolu and not args.video_yolu:
        ap.error("--is, --analiz ya da --video gerekli")
    isci = Isci(args.is_yolu or args.analiz_yolu or args.video_yolu)
    sonuc = {}
    try:
        sonuc = (isci.video() if args.video_yolu else isci.analiz() if args.analiz_yolu else isci.calis())
        sonuc["durum"] = "tamam"
    except Iptal:
        sonuc = {"durum": "iptal", "mesaj": "Kullanıcı iptal etti."}
        isci.log("İptal edildi.")
    except BaseException as e:  # noqa: BLE001
        traceback.print_exc()
        sonuc = {"durum": "hata", "mesaj": hata_ozeti(e)}
    sonuc.update(isci.bilgi)
    sonuc["sure_sn"] = round(time.time() - isci.t0)
    O.json_yaz(isci.cikti / ("video_sonuc.json" if args.video_yolu else "analiz_sonuc.json" if args.analiz_yolu
                             else "sonuc.json"), sonuc)
    isci.durum("bitti", 1, sonuc.get("mesaj", "Tamamlandı"), zorla=True, iptal_kontrol=False)
    sys.exit(0 if sonuc["durum"] == "tamam" else 1)


if __name__ == "__main__":
    main()

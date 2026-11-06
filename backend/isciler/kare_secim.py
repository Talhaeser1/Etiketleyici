"""Seçim işçisi: video tarar, saf seçicileri çağırır, mevcut kaydediciye verir.

Sunucu durumu/Flask yüklemez. python -m backend.isciler.kare_secim --is is.json
"""
import argparse
import importlib.metadata
import json
import platform
import time
import traceback
from pathlib import Path

import numpy as np

from backend.depolama.kare_secim import VektorOnbellek, gunluk_yaz, icerik_ozeti
from backend.isciler.video_etiket import Iptal, _durum_yazici, kare_kaydedici
from backend.servisler.aktif_ogrenme import oncelik as P
from backend.servisler.aktif_ogrenme.kalibrasyon import SinifKalibratoru
from backend.servisler.model.sahi_engine import normal_tahmin, on_kucult, sahi_tahmin
from backend.servisler.video import kare_secim as S
from backend.servisler.video.kare_ayikla import olc, esit_azalt
from backend.servisler.video.kare_secim_is import MODELLI, mevcut_kare_numaralari
from backend.servisler.video.kare_vektor import GoruntuVektoru, YoloVektorHook, uyarlanan_batch, bellek_hatasi
from backend.utils import ortak as O


def kare_tahmin(model, img, meta=None, conf=.25):
    return normal_tahmin(model, img, conf=conf, meta=meta)


def _paket_surumu():
    sonuc = {"python": platform.python_version(), "platform": platform.platform()}
    for paket in ("numpy", "opencv-python", "torch", "ultralytics", "transformers", "open_clip_torch", "scikit-learn", "faiss-cpu"):
        try:
            sonuc[paket] = importlib.metadata.version(paket)
        except importlib.metadata.PackageNotFoundError:
            pass
    return sonuc


def secim_isini_calistir(job, *, model_yukle=None, vektor_yukle=None, ilerleme=None, iptal=None):
    import cv2

    d, a = Path(job["cikti"]), job["ayar"]
    d.mkdir(parents=True, exist_ok=True)
    baslangic = time.monotonic()
    yaz = ilerleme or _durum_yazici(d / "durum.json")
    iptal_fn = iptal or (d / "iptal.bayrak").exists
    yontem, secilen, kaydedilen, puanlar = job["yontem"], [], [], {}
    yeni = yontem in ("tipik", "kapsama", "ppal")
    yolo_vektor = yontem in ("tipik", "kapsama") or (yontem == "cesitli" and a["vektor_model"] == "yolo")
    hook = None
    kayit = {"zaman": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "id": d.name, "video": job["video"],
             "yontem": yontem, "ayar": a, "seed": a["seed"], "surumler": _paket_surumu(),
             "model": job.get("model"), "egitim_bilgisi": job.get("egitim_bilgisi"),
             "sahi": job["sahi"], "sinif_sayim": job.get("sinif_sayim", {}),
             "oncelik_agirlik": job.get("oncelik_agirlik"), "kalibrasyon": job.get("kalibrator"),
             "test_kareleri": job.get("yasak", []), "test_pay": job["test_pay"],
             "mevcut_kareler": job.get("mevcut", []), "conf_on_etiket": job["guven"], "kod_surumu": 1}
    sonuc = {"durum": "hata"}
    son_oran = 0.0

    def kontrol():
        if iptal_fn():
            raise Iptal()

    def bildir(asama, oran):
        nonlocal son_oran
        son_oran = max(son_oran, oran)
        oran = son_oran
        gecen = time.monotonic() - baslangic
        yaz({"asama": asama, "yuzde": round(oran * 100, 1), "gecen_sn": round(gecen, 1),
             "kalan_sn": round(gecen * (1 - oran) / oran) if oran > .01 else None})

    def kareler():
        cap = cv2.VideoCapture(job["video"])
        try:
            if not cap.isOpened():
                raise ValueError("Video açılamadı.")
            no = 0
            while True:
                kontrol()
                ok, img = cap.read()
                if not ok:
                    break
                yield no, img
                no += 1
        finally:
            cap.release()

    model, cihaz, esle = None, "cpu", {}
    kal = SinifKalibratoru.sozlukten(job.get("kalibrator"))
    imgsz = int((job.get("egitim_bilgisi") or {}).get("imgsz") or 640)
    sahi_batch = min(4, a["batch"])

    def modeli_al():
        nonlocal model, cihaz, esle
        if model is not None:
            return model
        kontrol()
        bildir("Aktif model yükleniyor", .05)
        if model_yukle:
            model = model_yukle(job["model"]["yol"])
        else:
            import torch
            from ultralytics import YOLO
            cihaz = "cuda:0" if torch.cuda.is_available() else "cpu"
            torch.manual_seed(a["seed"])
            torch.backends.cudnn.benchmark = False
            model = YOLO(job["model"]["yol"])
            model.to(cihaz)
        adlar = model.names if isinstance(model.names, dict) else dict(enumerate(model.names))
        from backend.utils.cikarim import sinif_eslemesi, sinif_hatasi
        esle = sinif_eslemesi(adlar, job["siniflar"])
        if not any(v is not None for v in esle.values()):
            raise ValueError(sinif_hatasi(job["siniflar"]))
        return model

    def tahmin(img, parcali=False):
        nonlocal sahi_batch
        m = modeli_al()
        if parcali:
            while True:
                kontrol()
                try:
                    ham = sahi_tahmin(None, None, tile=640, overlap=.2, conf=min(.05, job["guven"]), imgsz=640,
                                      model_obj=m, img=img, batch=sahi_batch,
                                      secenek={"sinif_bazli": True})["kutular"]
                    break
                except RuntimeError as e:
                    if not bellek_hatasi(e) or sahi_batch == 1:
                        raise
                    sahi_batch = max(1, sahi_batch // 2)
                    import torch
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
        else:
            ham = kare_tahmin(m, img, meta=job["model"], conf=min(.05, job["guven"]))
        t = [{**k, "cls": esle[k["cls"]]} for k in ham if esle.get(k["cls"]) is not None]
        if t:
            scores = kal.donustur([k["score"] for k in t], [k["cls"] for k in t])
            for k, score in zip(t, scores):
                k["score_ham"], k["score"] = k["score"], float(score)
        return t

    try:
        bildir("Video kimliği hesaplanıyor", 0)
        kayit["video_sha256"] = icerik_ozeti(job["video"], kontrol)
        if job.get("model"):
            kayit["model_sha256"] = icerik_ozeti(job["model"]["yol"], kontrol)
        kayit["kod_sha256"] = {p.name: icerik_ozeti(p) for p in (Path(__file__), Path(S.__file__))}
        no_liste, keskinlik, hashler, tespitler, vektorler = [], [], [], [], []
        toplam = max(1, int(job.get("kare", 0)))
        embed, cache, batch, grup, grup_no = None, None, a["batch"], [], []
        if yontem == "cesitli" and not yolo_vektor:
            bildir("Görüntü modeli yükleniyor (ilk kullanımda ağırlık indirilir)", .01)
            if not vektor_yukle:
                import torch
                cihaz = "cuda:0" if torch.cuda.is_available() else "cpu"
                torch.manual_seed(a["seed"])
            embed = (vektor_yukle or GoruntuVektoru)(a["vektor_model"], cihaz)
            kayit["vektor_model"] = embed.bilgi
            cache = VektorOnbellek(job["onbellek"], kayit["video_sha256"], {**embed.bilgi, "paketler": kayit["surumler"]})
            kayit["vektor_onbellek"] = str(cache.kok)
        elif yontem in MODELLI:
            modeli_al()

        def vektor_grubu():
            nonlocal batch
            if not grup:
                return
            x, batch = uyarlanan_batch(grup, embed, batch=batch, iptal=kontrol, bellek_bosalt=embed.bellek_bosalt)
            for no, v in zip(grup_no, x):
                cache.yaz(no, v)
                vektorler[no] = v
            grup.clear()
            grup_no.clear()

        for no, img in kareler():
            no_liste.append(no)
            k, h = olc(img, genislik=640)
            keskinlik.append(k)
            hashler.append(h)
            if embed is not None:
                v = cache.oku(no)
                vektorler.append(v)
                if v is None:
                    grup.append(cv2.resize(img, (224, 224), interpolation=cv2.INTER_AREA))
                    grup_no.append(no)
                    if len(grup) >= batch:
                        vektor_grubu()
            elif yolo_vektor:
                if hook is None:
                    tahmin(img, False)
                    hook = YoloVektorHook(modeli_al())
                    hook.__enter__()
                hook.sifirla()
                tahmin(img, False)
                vektorler.append(hook.al())
            elif yontem in MODELLI:
                t = tahmin(img, a["tarama"] == "tam" and job["sahi"]["acik"])
                tespitler.append(t)
                if yontem == "ppal":
                    puanlar[no] = P.dcus_puani([z["score"] for z in t], [z["cls"] for z in t])
                if yontem == "akilli":
                    b = [[z[c] for c in ("x1", "y1", "x2", "y2")] for z in t]
                    scores, cls = [z["score"] for z in t], [z["cls"] for z in t]
                    olcu = P.ham_olculer(b, scores, cls, img.shape[1], img.shape[0], job["guven"])
                    olcu["u"] = O.kararsizlik(scores)
                    olcu["pq"] = P.kare_pq([P.kutu_pq(z["score"], job["guven"]) for z in t if z["score"] >= job["guven"]])
                    puanlar[no] = P.hesapla(olcu, {"siniflar": job["siniflar"], "sinif_sayim": job["sinif_sayim"]},
                                            job["oncelik_agirlik"])["oncelik"]
            bildir("Video taranıyor", .05 + .60 * min(1, (no + 1) / toplam))
        vektor_grubu()
        if not no_liste:
            raise ValueError("Videodan okunabilir kare alınamadı.")
        if embed is not None:
            del embed
            embed = None
            import gc
            gc.collect()
            # Embedding modeli serbest kaldı; ön etiket için YOLO daha sonra yüklenir.
            if vektor_yukle is None:
                import torch
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
        kontrol()
        uygun = S.yakinlik_uygula(no_liste, len(no_liste), pay=0, test_kareleri=job.get("yasak", []),
                                  test_pay=job["test_pay"], mevcut_kareler=job.get("mevcut", []))
        butce = a["butce"]
        if yeni or (yontem == "cesitli" and a["kumeleme"] in ("tipik", "kapsama")):
            from backend.servisler.aktif_ogrenme.toplu_secim import sec
            uygun = S.tekrar_at(uygun, np.asarray(hashler)[uygun], a["min_aralik"], a["hamming_esik"])
            xs = np.asarray(vektorler)
            et = [n for n in job.get("mevcut", []) if 0 <= n < len(xs)]
            sira, neden = sec(yontem if yeni else a["kumeleme"], uygun,
                              xs[uygun] if len(xs) else None, xs[et] if len(xs) else None,
                              puanlar, butce, a["seed"], a)
            kayit["neden"] = neden
            sira += [n for n in uygun if n not in set(sira)]
        elif yontem == "cesitli":
            x = np.asarray(vektorler)[uygun]
            if a["kumeleme"] == "kmeans":
                motor = S.kume_motoru()
                kayit["kume_motoru"] = motor
                sira = S.kume_sec(uygun, x, np.asarray(keskinlik)[uygun], butce,
                                  temsilci=a["temsilci"], seed=a["seed"], motor=motor)
            else:
                sira = S.k_merkez_sec(uygun, x, butce, seed=a["seed"])
            puanlar = {n: float(keskinlik[n]) for n in uygun}
            kayit["puan_turu"] = "laplacian_varyansi"
        elif yontem == "bulanik":
            tut = set(S.bulanik_ele(no_liste, keskinlik, a["bulanik_yuzde"]))
            aday = [n for n in uygun if n in tut]
            # Önce videoya yay; yakınlıkla düşenlerin yerine kalan adaylar sırayla denenir.
            ilk = esit_azalt(aday, min(butce, len(aday))) if aday else []
            sira = ilk + [n for n in aday if n not in set(ilk)]
            puanlar = {n: float(keskinlik[n]) for n in uygun}
        elif yontem == "tekrar":
            sira = S.tekrar_at(uygun, np.asarray(hashler)[uygun], a["min_aralik"], a["hamming_esik"])
            ilk = esit_azalt(sira, min(butce, len(sira))) if sira else []
            sira = ilk + [n for n in sira if n not in set(ilk)]
            puanlar = {n: float(keskinlik[n]) for n in uygun}
        elif yontem == "esit":
            # Eşit pencere: süre bütçe kadar pencereye bölünür, her pencereden kuralları geçen en keskin kare.
            sira = S.esit_pencere_sirasi(uygun, [keskinlik[n] for n in uygun], butce, pay=a["pay"],
                                         test_kareleri=job.get("yasak", []), test_pay=job["test_pay"],
                                         mevcut_kareler=job.get("mevcut", []))
            puanlar = {n: float(keskinlik[n]) for n in uygun}
            kayit["puan_turu"] = "laplacian_varyansi"
        elif yontem == "akilli":
            aday = sorted(uygun, key=lambda n: (-puanlar[n], n))[:a["aday_carpani"] * butce]
            hedef, xs, numaralar = set(aday), [], []
            # Tarama predictor'ı ısıttı; fuse/warmup hook takılmadan önce gerçekleşti.
            if aday:
                with YoloVektorHook(model) as hook:
                    kayit["yolo_katman"] = hook.katman
                    for no, img in kareler():
                        if no not in hedef:
                            continue
                        hook.sifirla()
                        tahmin(img, False)
                        xs.append(hook.al())
                        numaralar.append(no)
                        bildir("Adayların YOLO vektörleri çıkarılıyor", .65 + .15 * len(xs) / len(aday))
                np.savez(d / "aday_vektorleri.npz", kareler=numaralar, vektorler=xs)
            sira = S.akilli_sec(numaralar, xs, [puanlar[n] for n in numaralar], butce, seed=a["seed"])
        else:
            if yontem == "celisen":
                p = S.celiski_puanlari(no_liste, tespitler, komsu=a["komsu"], iou_esik=a["iou_esik"], guven_esik=job["guven"])
            else:
                p = S.az_sinif_puanlari(tespitler, job["sinif_sayim"], alfa=a["alfa"])
            puanlar = dict(zip(no_liste, map(float, p)))
            sira = sorted(uygun, key=lambda n: (-puanlar[n], n))
        kontrol()
        secilen = S.yakinlik_uygula(sira, butce, pay=a["pay"], test_kareleri=job.get("yasak", []),
                                   test_pay=job["test_pay"], mevcut_kareler=job.get("mevcut", []))
        kayit["sirali_adaylar"] = sira
        hedef = set(secilen)
        mevcut = set(mevcut_kare_numaralari(job["onek"], job["images"], job["labels"]))
        kaydet = kare_kaydedici(d / "sahne", job["images"], job["onek"], job["siniflar"], model_var=bool(job.get("model")))
        for no, img in kareler():
            if no not in hedef or no in mevcut:
                continue
            t = tahmin(img, job["sahi"]["acik"]) if job.get("model") else []
            h, w = img.shape[:2]
            img = on_kucult(img, a["on_genislik"])
            sx, sy = img.shape[1] / w, img.shape[0] / h
            t = [{**k, "x1": k["x1"]*sx, "x2": k["x2"]*sx,
                  "y1": k["y1"]*sy, "y2": k["y2"]*sy} for k in t]
            kutular = [{"cls": k["cls"], "kutu": [k[c] for c in ("x1", "y1", "x2", "y2")],
                        "kaynak": "model", "skor": k["score"]} for k in t if k["score"] >= job["guven"]]
            kontrol()
            if kaydet(no, img, kutular):
                kaydedilen.append(no)
            bildir("Seçilen kareler kaydediliyor", .8 + .19 * len(kaydedilen) / max(1, len(secilen)))
        sonuc = {"durum": "tamam", "mesaj": f"{len(kaydedilen)}/{butce} kare hazırlandı. Yakınlık ve tekrar kuralları korunur."}
    except Iptal:
        sonuc = {"durum": "iptal", "mesaj": "İptal edildi. Tamamlanmış kare kayıtları korunur."}
    except Exception as e:
        traceback.print_exc()
        sonuc = {"durum": "hata", "mesaj": f"{type(e).__name__}: {e}"}
    finally:
        if hook is not None:
            hook.__exit__()
        sonuc.update(secilen=secilen, kaydedilen=kaydedilen, sure_sn=round(time.monotonic() - baslangic, 2))
        kayit.update(sonuc=sonuc, secilen=[{"kare": n, "puan": puanlar.get(n)} for n in secilen],
                     puanlar=[{"kare": n, "puan": v} for n, v in sorted(puanlar.items())],
                     sahi_batch=sahi_batch, sahi_tile=640, sahi_imgsz=640, tam_imgsz=imgsz, cihaz=cihaz,
                     atlanan_kayitlar=sorted(set(secilen) - set(kaydedilen)))
        # Günlük yazılamazsa başarı raporlanmaz: bilimsel kaydı olmayan bir çalışma gizlenmez.
        try:
            gunluk_yaz(d / "secim.jsonl", kayit)
            gunluk_yaz(job["gunluk"], kayit)
        except OSError as e:
            sonuc.update(durum="hata", mesaj=f"Seçim günlüğü yazılamadı: {e}")
        O.json_yaz(d / "sonuc.json", sonuc)
        O.json_yaz(d / "ozet.json", {**sonuc, "yontem": yontem, "ayar": a})
        yaz({"asama": "bitti", "yuzde": 100 if sonuc["durum"] == "tamam" else None, "kalan_sn": 0,
             "durum": sonuc["durum"]})
    return sonuc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--is", dest="is_yolu", required=True)
    args = ap.parse_args()
    job = json.loads(Path(args.is_yolu).read_text(encoding="utf-8"))
    return 0 if secim_isini_calistir(job)["durum"] != "hata" else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""python -m backend.isciler.al_deney --is is.json. Eğitim ayrı alt süreçte."""
import argparse
import csv
import os
import random
import subprocess
import sys
import time
import traceback
from pathlib import Path

import numpy as np

from backend.depolama.deney import kopyala, etiket_ac
from backend.depolama.kare_secim import icerik_ozeti
from backend.servisler.aktif_ogrenme import oncelik as P
from backend.servisler.aktif_ogrenme.deney import ozetle, grafik_yaz
from backend.servisler.aktif_ogrenme.toplu_secim import sec
from backend.utils import ortak as O
from backend.servisler.aktif_ogrenme.ozgun_secim import kutu_farki


class Iptal(Exception):
    pass


def ozgun_tahminler(agirlik, images, tohum, havuz, kahin, ayar, kontrol):
    """Başlangıç modelinden DKS vekil hatası ve ÖTS çift ölçek tahmini."""
    from ultralytics import YOLO
    model = YOLO(agirlik)
    imgsz = int(ayar["imgsz"])
    conf = float(ayar.get("conf_aday", .05))
    def tahmin(ad, boyut):
        r = model.predict(str(images / ad), imgsz=boyut, conf=conf,
                          max_det=int(ayar.get("en_fazla_kutu", 100)), verbose=False)[0]
        return r.boxes.xyxy.cpu().numpy(), r.boxes.cls.cpu().numpy().astype(int)

    fark, cift, sayim = {}, {}, {}
    for ad in tohum:
        kontrol()
        b, c = tahmin(ad, imgsz)
        w, h = O.goruntu_boyutu(images / ad)
        etiket = O.etiket_oku(kahin / (Path(ad).stem + ".txt"))
        gercek = (np.asarray([[(x-y/2)*w, (z-t/2)*h, (x+y/2)*w, (z+t/2)*h]
                             for _, x, z, y, t in etiket], dtype=float).reshape(-1, 4),
                  np.asarray([int(k) for k, *_ in etiket], dtype=int))
        fark[ad] = kutu_farki((b, c), gercek)
    ikinci = imgsz * 2
    for ad in havuz:
        kontrol()
        ilk = tahmin(ad, imgsz)
        try:
            diger = tahmin(ad, ikinci)
        except Exception as e:
            import torch
            if not isinstance(e, torch.cuda.OutOfMemoryError):
                raise
            torch.cuda.empty_cache()
            ikinci = int(imgsz * 1.5 // 32 * 32)
            diger = tahmin(ad, ikinci)
        cift[ad] = (ilk, diger)
        sayim[ad] = len(ilk[0])
    return fark, cift, sayim, ikinci


def egitim_calistir(job, kontrol):
    d = Path(job["cikti"])
    O.json_yaz(d / "is.json", job)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    with (d / "log.txt").open("w", encoding="utf-8") as log:
        p = subprocess.Popen([sys.executable, "-u", "-m", "backend.isciler.egitim", "--is", str(d / "is.json")],
                             cwd=str(Path(__file__).resolve().parents[2]), env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            while p.poll() is None:
                kontrol()
                time.sleep(.5)
        except BaseException:
            Path(job["iptal_dosyasi"]).touch()
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.terminate()
                p.wait(timeout=10)
            raise
    sonuc = O.json_oku(d / "sonuc.json", {})
    if p.returncode or sonuc.get("durum") != "tamam":
        raise RuntimeError(sonuc.get("mesaj", f"Eğitim süreci kapandı ({p.returncode}); {d / 'log.txt'}"))
    return sonuc


def dino_vektorleri(images, adlar, kontrol):
    """Deney kopyasındaki kareler için DINOv2 CLS vektörleri."""
    import cv2
    import torch
    from backend.servisler.video.kare_vektor import GoruntuVektoru, uyarlanan_batch

    model = GoruntuVektoru("dinov2", "cuda" if torch.cuda.is_available() else "cpu")
    sonuc = {}
    for i in range(0, len(adlar), 4):
        kontrol()
        parca = adlar[i:i + 4]
        kareler = [cv2.imread(str(images / ad)) for ad in parca]
        if any(k is None for k in kareler):
            raise ValueError("DINOv2 için bir kare okunamadı.")
        vektorler, _ = uyarlanan_batch(kareler, model, batch=4, iptal=kontrol,
                                      bellek_bosalt=model.bellek_bosalt)
        sonuc.update(zip(parca, vektorler))
    return sonuc


def calistir(job):
    d, a = Path(job["cikti"]), job["ayar"]
    bas = time.monotonic()
    satirlar, tekrarlar = [], []
    sonuc = {"durum": "calisiyor", "ayar": a, "test": job["test"], "tampon": job["tampon"],
             "satirlar": satirlar, "tekrarlar": tekrarlar}
    asama, alt_is = "kopyalama", None

    def kaydet():
        sonuc.update(ozet=ozetle(satirlar), sure_sn=round(time.monotonic()-bas, 2))
        O.json_yaz(d / "sonuc.json", sonuc)
        with (d / "sonuc.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["kol", "tekrar", "seed", "map50", "map5095", "sure_sn"], extrasaction="ignore")
            w.writeheader()
            w.writerows(satirlar)

    def kontrol():
        if (d / "iptal.bayrak").exists():
            raise Iptal("Kullanıcı iptal etti.")
        if a.get("sure_siniri_sn") and time.monotonic()-bas >= a["sure_siniri_sn"]:
            raise Iptal("Deney süre sınırına ulaştı.")
        alt = O.json_oku(alt_is / "durum.json", {}) if alt_is else {}
        O.json_yaz(d / "durum.json", {"durum": "calisiyor", "asama": asama, "alt_is": alt,
                                      "tamamlanan": len(satirlar), "toplam": a["tekrar"]*len(a["kollar"]),
                                      "gecen_sn": round(time.monotonic()-bas, 1)})

    def egit(adlar, hedef, seed, tahmin, model):
        nonlocal alt_is
        alt_is = hedef
        hedef.mkdir(parents=True)
        # Her kol yalnız açılmış etiketleri ve sabit test etiketlerini görebilir.
        etiket_ac(d / "kopya", list(dict.fromkeys(adlar + job["test"])), hedef / "labels")
        nval = max(1, len(adlar)//10)
        ayar = {"parca": a["imgsz"], "ortusme": .2, "bos_parca_orani": .05, "batch": 4,
                "workers": 0, "patience": 0, "dikey_cevirme": .5, "conf_on_etiket": .25,
                "conf_aday": a.get("conf_aday", .05), "kalibrasyon": "otomatik", "titreme": True}
        j = {"cikti": str(hedef), "durum_dosyasi": str(hedef / "durum.json"),
             "iptal_dosyasi": str(d / "iptal.bayrak"), "images": str(d / "kopya" / "images"),
             "labels": str(hedef / "labels"), "siniflar": job["siniflar"], "tur": 1,
             "ayarlar": ayar, "epochs": a["epoch"], "seed": seed, "baslangic_agirlik": model,
             "egitim": adlar[nval:], "dogrulama": adlar[:nval], "test": job["test"], "tahmin": tahmin,
             "tum_sira": job["adlar"], "etiketli_havuz": adlar,
             "parca_kok": str(hedef / "parcalar"), "vektor_kaydet": bool(tahmin)}
        return egitim_calistir(j, kontrol)

    try:
        sonuc["kod_sha256"] = {str(p.name): icerik_ozeti(p) for p in (Path(__file__), Path(P.__file__))}
        if Path(a["model"]).is_file():
            sonuc["model_sha256"] = icerik_ozeti(a["model"])
        sonuc["kaynak_sha256"] = kopyala(Path(job["images"]), Path(job["labels"]), job["adlar"], d / "kopya", kontrol)
        for r in range(a["tekrar"]):
            seed = int(a["seed"])+r
            tohum = random.Random(seed).sample(job["havuz"], a["tohum"])
            havuz = [ad for ad in job["havuz"] if ad not in set(tohum)]
            tekrarlar.append({"tekrar": r, "seed": seed, "tohum": tohum, "test": job["test"]})
            asama = f"Tekrar {r+1}: başlangıç eğitimi"
            kok = d / f"tekrar_{r}" / "baslangic"
            ilk = egit(tohum, kok, seed, havuz, a["model"])
            ham = O.json_oku(kok / "tahmin" / "ozet.json")["kareler"]
            with np.load(kok / "tahmin" / "vektorler.npz", allow_pickle=False) as z:
                v = dict(zip(z["adlar"].tolist(), z["vektorler"]))
            dino = None
            if "tipik_dino" in a["kollar"]:
                try:
                    import transformers  # noqa: F401 - eksik pakette yalnız bu kol atlanır
                except ImportError:
                    sonuc.setdefault("atlanan", {})["tipik_dino"] = "DINOv2 için transformers kurulu değil."
                else:
                    asama = f"Tekrar {r+1}: DINOv2 vektörleri"
                    dino = dino_vektorleri(d / "kopya" / "images", tohum + havuz, kontrol)
            baglam = {"siniflar": job["siniflar"], "sinif_sayim": {}}
            for ad in tohum:
                for cls, *_ in O.etiket_oku(d / "kopya" / "kahin" / (Path(ad).stem + ".txt")):
                    k = str(int(cls))
                    baglam["sinif_sayim"][k] = baglam["sinif_sayim"].get(k, 0)+1
            agirlik = a.get("oncelik_agirlik") or {k: b["varsayilan"] for k, b in P.BILESENLER.items()}
            ozgun = {}
            if "dks" in a["kollar"] or "ots" in a["kollar"]:
                asama = f"Tekrar {r+1}: iki ölçekli tahmin"
                t_olcek = time.monotonic()
                ozgun["fark"], ozgun["cift"], ozgun["sayim"], ozgun["ikinci"] = ozgun_tahminler(
                    ilk["agirlik"], d / "kopya" / "images", tohum, havuz, d / "kopya" / "kahin", a, kontrol)
                ozgun["sure_sn"] = round(time.monotonic()-t_olcek, 2)
            if "oss" in a["kollar"] and not ozgun:
                ozgun["sayim"] = {ad: len((O.json_oku(kok / "tahmin" / "kareler" /
                                      (Path(ad).stem + ".json"), {}) or {}).get("k", [])) for ad in havuz}
            for kol in a["kollar"]:
                if kol == "tipik_dino" and dino is None:
                    continue
                kontrol()
                asama = f"Tekrar {r+1}: {kol}"
                puan = {ad: P.hesapla(ham[ad], baglam, agirlik)["oncelik"] if kol == "aktif" else ham[ad]["U"] for ad in havuz}
                sec_ayar = a
                if kol in ("dks", "ots", "oss"):
                    sec_ayar = {**a, "dks_referans": {ad: v[ad] for ad in tohum},
                                "dks_puan": ozgun.get("fark", {}), "ots_tahmin": ozgun.get("cift", {}),
                                "oss_sayim": ozgun.get("sayim")}
                temsil = dino if kol == "tipik_dino" else v
                secilen, neden = sec(kol, havuz, np.asarray([temsil[ad] for ad in havuz]),
                                     np.asarray([temsil[ad] for ad in tohum]), puan, a["butce"], seed, sec_ayar)
                t = time.monotonic()
                # Her kol aynı başlangıç ağırlığıyla devam eder.
                son = egit(tohum + secilen, d / f"tekrar_{r}" / kol, seed, [], ilk["agirlik"])
                m = son["metrik"]
                satirlar.append({"kol": kol, "tekrar": r, "seed": seed, "tohum": tohum, "secilen": secilen,
                                 "neden": neden, "test": job["test"], "map50": m["map50"], "map5095": m["map5095"],
                                 "sinif": m.get("sinif"), "sure_sn": round(time.monotonic()-t, 2)})
                if kol == "ots":
                    satirlar[-1].update(olcek_tahmin_sn=ozgun["sure_sn"], ikinci_imgsz=ozgun["ikinci"])
                kaydet()
        sonuc["durum"] = "tamam"
    except Iptal as e:
        sonuc.update(durum="iptal", mesaj=str(e))
    except Exception as e:
        traceback.print_exc()
        sonuc.update(durum="hata", mesaj=str(e))
    finally:
        kaydet()
        try:
            grafik_yaz(satirlar, d / "grafik.png")
        except (ImportError, OSError) as e:
            sonuc["grafik_uyari"] = str(e)
            kaydet()
        O.json_yaz(d / "durum.json", {"durum": sonuc["durum"], "asama": asama, "gecen_sn": sonuc["sure_sn"],
                                      "mesaj": sonuc.get("mesaj"), "tamamlanan": len(satirlar)})
    return sonuc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--is", dest="is_yolu", required=True)
    args = ap.parse_args()
    return 0 if calistir(O.json_oku(args.is_yolu))["durum"] == "tamam" else 1


if __name__ == "__main__":
    raise SystemExit(main())

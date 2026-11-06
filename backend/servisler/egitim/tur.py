"""Aktif öğrenme eğitim turları: başlangıç ağırlığı, turu başlatma, sonucunu işleme, eğitim sürecinin izlenmesi,
otomatik tetikleme, arka plan izleyici döngüsü, eğitim kayıtları ve veri bölümü.
Refactor Adım 4'te app.py'den taşındı."""
import math
import os
import random
import shutil
import subprocess
import sys
import time
import traceback
import zlib
from pathlib import Path

from backend.cekirdek import durum as st
from backend.cekirdek.config import AGIRLIK_KLASORU, BASE, COKME_KODLARI, MIN_ETIKETLI
from backend.depolama.calisma import calisma
from backend.depolama.etiketler import etiketli_kume, label_path
from backend.depolama.goruntuler import goruntu_adlari
from backend.depolama.siniflar import read_classes
from backend.servisler.aktif_ogrenme.analiz import analiz_kontrol
from backend.servisler.aktif_ogrenme.kuyruk import kuyruk_kur, model_etiket_kokleri, rol
from backend.servisler.aktif_ogrenme.model_etiket import m_etiketlerini_yenile
from backend.servisler.aktif_ogrenme.test_seti import (basarili_turlar, dogrulama_ayir, sayimlar, test_onayli,
                                                       test_seti_kontrol)
from backend.servisler.ayarlar import ayar_yaz_tek, ayarlar_oku, durum_yaz
from backend.servisler.egitim import egitim_gecmisi as EGECMISI
from backend.servisler.model import aktif as AKTIF
from backend.servisler.model import model_kutuphane as MK
from backend.servisler.veri.ice_aktar import xml_iceri_aktar
from backend.servisler.video.etiketle_is import video_etiket_kontrol
from backend.servisler.video.video_is import video_kontrol
from backend.utils import ortak as O


def sinif_say_liste(adlar):
    """Karelerdeki kutuların sınıf başına sayısı: {"0": 120, "1": 35}."""
    say = {}
    for a in adlar:
        for c, *_ in O.etiket_oku(label_path(a)):
            say[str(int(c))] = say.get(str(int(c)), 0) + 1
    return say


def egitim_baslangici(ayar, siniflar):
    """Turun başlangıç ağırlığı: önce kullanıcının seçtiği aktif model, yoksa uyumlu son eğitilmiş ağırlık.

    v5.12: kullanıcı aktif model olarak eğitilmiş bir model (tur ya da dışarıdan eklenen) seçtiyse tur
    koşulsuz ondan devam eder; aşağıdaki uyumluluk araması yalnızca HİÇ seçim yapılmamışken çalışır.
    Hazır ağırlıklar ayarlar.model üzerinden geldiği için o yol değişmez."""
    okunan = AKTIF.oku()   # /api/durum her saniye buradan geçer: model listesi bir kez çıkarılır
    _, aktif_uyari = okunan
    if aktif_uyari:
        return {'agirlik': None, 'egitilmis': False, 'kaynak': 'Aktif model', 'neden': aktif_uyari}
    aktif, _ = okunan
    if aktif and AKTIF.acik_secim() and aktif['kaynak'] == 'hazir':
        return {'agirlik': aktif['yol'], 'egitilmis': False, 'kaynak': f"Aktif model: {aktif['ad']}",
                'ad': aktif['ad'], 'tam_kare': True, 'imgsz': aktif.get('imgsz') or 640,
                'genislik': aktif.get('genislik') or 0, 'neden': 'Seçilen hazır ağırlıkla başlanacak.'}
    secili = AKTIF.egitim_agirligi(siniflar, okunan)
    if secili:
        # Tam kare/parçalı bilgisi modelin kendi kaydından gelir. Eskiden genişlikten çıkarılıyordu
        # (tam_kare = genislik > 0); ön küçültmesiz tam kare modeller (Eğitim Pipeline'ın best.pt'si) bu yüzden
        # 640 px parçalarla ölçülüyor ve etiket öneriyordu: nesneler eğitimdekinden ~6 kat büyük görünüyor,
        # çim insan sanılıyor, gerçek insanlar kaçıyordu (mAP50 0,95 -> 0,51).
        tam = bool(secili.get('tam_kare', secili.get('genislik')))
        return {'agirlik': secili['yol'], 'egitilmis': True, 'kaynak': f"Aktif model: {secili['ad']}", 'ad': secili['ad'],
                'tam_kare': tam, 'imgsz': int(secili.get('imgsz') or (640 if tam else ayar['parca'])),
                'genislik': int(secili.get('genislik') or 0) if tam else 0, 'sinif_uyari': secili.get('sinif_uyari')}

    def uyumlu(model, names):
        if isinstance(names, dict):
            try:
                names = [names[k] for k in sorted(names, key=lambda k: int(k))]
            except (ValueError, TypeError):
                return False
        return (str(model) == str(ayar['model']) and isinstance(names, list)
                and [str(n).lower() for n in names] == [str(n).lower() for n in siniflar])

    for r in reversed(egitim_kayitlari()):
        cfg = r.get('ayarlar') or {}
        if r['durum'] != 'tamam' or not r.get('model_mevcut') or not Path(r.get('model_yolu') or '').is_file():
            continue
        names = cfg.get('siniflar')
        job = EGECMISI.oku(Path(r['kok']) / 'is.json')
        names = names or job.get('siniflar')
        if not uyumlu(cfg.get('model') or r.get('model'), names):
            continue
        return {'agirlik': r['model_yolu'], 'egitilmis': True, 'kaynak': r['id'],
                'tam_kare': bool(job.get('tam_kare', r['kaynak'] != 'aktif')),
                'imgsz': int(job.get('tam_imgsz') or cfg.get('imgsz') or cfg.get('parca') or ayar['parca']),
                'genislik': int(job.get('tam_genislik') or 0)}
    sb = st.DURUM.get('son_basarili') or {}
    if uyumlu(sb.get('model'), sb.get('siniflar')) and Path(sb.get('agirlik') or '').is_file():
        return {'agirlik': sb['agirlik'], 'egitilmis': True, 'kaynak': 'Önceki aktif öğrenme turu',
                'tam_kare': False, 'imgsz': ayar['parca'], 'genislik': 0}
    return {'agirlik': ayar['model'], 'egitilmis': False, 'kaynak': 'Başlangıç modeli',
            'neden': 'Seçili model ve sınıf sırasıyla uyumlu, dosyası mevcut bir tamamlanmış eğitim bulunamadı.'}


OLCUM_SURUMU = 2   # ölçüm turu kaydı düzeltilmiş (v5.13+) tam kare/parçalı kararıyla açıldı; bkz. gecersiz_olcumleri_isaretle
GECERSIZ_MESAJ = ("Geçersiz ölçüm: tam kare eğitilmiş model 640 px parçalarla ölçüldü (v5.12 hatası, v5.13'te "
                  "düzeltildi). Bu sayılar modelin gerçek başarısı değil. 'Eğitmeden etiket öner'i yeniden çalıştır.")


def gecersiz_olcumleri_isaretle():
    """v5.13 göçü: v5.12 hatasıyla PARÇALI ölçülmüş tam kare modellerin ölçüm turlarını 'gecersiz' yapar.

    Ölçüt tahmine dayanmaz: turun içine kopyalanan ağırlığın (egitim_dis/weights/best.pt) içerik özeti, model
    kütüphanesindeki bir modelin kimliğiyle aynıysa ve o model tam kareyse, tur ise parçalı ölçülmüşse ölçüm
    yanlış modla yapılmıştır. Dosyalar silinmez; yalnızca durum 'tamam' -> 'gecersiz' olur, böylece
    "son model", öğrenme eğrisi, iyileştirme analizi ve "tamamlanan eğitim" sayısı bu turları kullanmaz.
    Döner: işaretlenen tur sayısı."""
    # Damgalı (OLCUM_SURUMU) turlar düzeltilmiş kodla açıldı: parçalıysa kullanıcı bunu bilerek seçmiştir
    # (Model › Dışarıdan model ekle › "Parçalı"). Eskiden onlar da her açılışta yeniden geçersiz sayılıyordu.
    adaylar = [t for t in st.DURUM.get("turlar", [])
               if t.get("dis") and not t["dis"].get("tam_kare") and t.get("durum") == "tamam"
               and "olcum_surumu" not in t["dis"]]
    if not adaylar:
        return 0
    kutup = {m["kimlik"]: m for m in MK.listele(calisma("modeller"))}
    say = 0
    for t in adaylar:
        try:
            pt = calisma("turlar", f"tur_{int(t['tur']):03d}", "egitim_dis", "weights", "best.pt")
            m = kutup.get(MK._ozet_sha(pt)) if pt.is_file() else None
        except (OSError, ValueError, TypeError):
            continue
        if m and m.get("tam_kare", True):
            t["durum"], t["mesaj"] = "gecersiz", GECERSIZ_MESAJ
            say += 1
    return say


def tur_baslat(manuel, dis=None):
    """Yeni bir eğitim turu başlatır. (başarılı mı, mesaj) döner.
    dis: dışarıdan eklenen model (v4.5) {"agirlik", "ad", "tam_kare", "imgsz"}: eğitim yapılmaz, model ölçülür,
    kalibre edilir ve etiketsiz kareleri tahmin eder."""
    if st.IS["proc"] is not None:
        return False, "Zaten bir eğitim sürüyor."
    if st.ANALIZ["proc"] is not None:
        return False, "Kılavuz için test tahmini sürüyor; bir dakika içinde biter, sonra tekrar dene."
    if st.VIDEO["proc"] is not None:
        return False, "Video testi sürüyor (ekran kartı onda). Bitmesini bekle ya da Video testi sayfasından iptal et."
    if st.VE["proc"] is not None:
        return False, "Videoyu etiketle işi sürüyor (ekran kartı onda). Bitmesini bekle ya da o sayfadan iptal et."
    if not test_onayli():
        return False, "Önce test setini onayla (Model sekmesi > Test setini seç)."
    ayar = ayarlar_oku()
    siniflar = read_classes()
    adlar = goruntu_adlari()
    kume = etiketli_kume() - model_etiket_kokleri()   # kontrol edilmemiş model etiketleri eğitime girmez
    havuz = [a for a in adlar if rol(a) == "havuz"]
    etiketli = [a for a in havuz if Path(a).stem in kume]
    if len(etiketli) < MIN_ETIKETLI and not dis:
        return False, f"Eğitim için en az {MIN_ETIKETLI} etiketli kare gerekli (şu an {len(etiketli)})."
    kutu = sum(len(O.etiket_oku(st.CFG["labels"] / (Path(a).stem + ".txt"))) for a in etiketli)
    if kutu == 0 and not dis:
        return False, "Etiketli karelerde hiç kutu yok."

    dogrulama, egitim = dogrulama_ayir(etiketli, ayar["dogrulama_orani"])
    test = [a for a in st.DURUM.get("test", []) if Path(a).stem in kume]
    tahmin = [a for a in havuz if Path(a).stem not in kume]

    baslangic = egitim_baslangici(ayar, siniflar)
    # Eğitimsiz ölçümde başlangıç ağırlığı kullanılmaz (aşağıda ölçülecek modelle değiştirilir); bayat bir seçim
    # kaydı (silinmiş model) yeni modeli ölçmeyi engellememeli: kullanıcıya tekrar seçecek geçerli model veren iş bu.
    if baslangic['agirlik'] is None and not dis:
        return False, baslangic['neden']
    sicak = baslangic['egitilmis']
    # düz "yolo11n.pt" -> weights/ altındaki dosya (varsa)
    agirlik = O.yerel_model(baslangic['agirlik'], AGIRLIK_KLASORU) if baslangic['agirlik'] else None
    epochs = ayar["tur_epoch"] if sicak else ayar["ilk_epoch"]

    tur = int(st.DURUM.get("sonraki_tur", 1))
    st.DURUM["sonraki_tur"] = tur + 1
    tdir = calisma("turlar", f"tur_{tur:03d}")
    tdir.mkdir(parents=True, exist_ok=True)
    if dis:
        # Model dosyası turun içine kopyalanır (egitim_dis/weights/best.pt): model listeleri onu da bulur; asıl dosya
        # silinse ya da taşınsa da tur çalışmaya devam eder.
        hedef = tdir / "egitim_dis" / "weights" / "best.pt"
        hedef.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dis["agirlik"], hedef)
        agirlik, epochs, sicak = str(hedef), 0, False
    for f in (calisma("iptal.bayrak"), calisma("is_durumu.json")):
        f.unlink(missing_ok=True)
    job = {
        "tur": tur, "cikti": str(tdir), "durum_dosyasi": str(calisma("is_durumu.json")),
        "iptal_dosyasi": str(calisma("iptal.bayrak")), "images": str(st.CFG["images"]), "labels": str(st.CFG["labels"]),
        "siniflar": siniflar, "ayarlar": ayar, "seed": 42,
        "parca_kok": str(calisma("parcalar", f"{ayar['parca']}_{ayar['ortusme']:.2f}")),
        "egitim": egitim, "dogrulama": dogrulama, "test": test, "tahmin": tahmin,
        "tum_sira": adlar, "etiketli_havuz": etiketli, "baslangic_agirlik": agirlik, "epochs": epochs,
        "sicak": sicak, "baslangic_kaynagi": baslangic['kaynak'],
        # Faz 3: öğretmen = bir önceki turun tahminleri (dosyadan okunur, yeniden çıkarım yapılmaz)
        "onceki_tahmin": str(Path(st.DURUM["tahmin"]["dizin"]) / "kareler") if st.DURUM.get("tahmin") else None,
    }
    if dis:
        job.update(dis_model=True, tam_kare=bool(dis.get("tam_kare", True)), tam_imgsz=int(dis.get("imgsz", 640)),
                   tam_genislik=int(dis.get("genislik") or 0))
    O.json_yaz(tdir / "is.json", job)
    log = open(tdir / "log.txt", "w", encoding="utf-8")
    env = os.environ.copy()
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    try:
        proc = subprocess.Popen([sys.executable, "-u", "-m", "backend.isciler.egitim", "--is", str(tdir / "is.json")],
                                cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
    except OSError as e:
        log.close()
        return False, f"Eğitim süreci başlatılamadı: {e}"
    st.IS.update(proc=proc, tur=tur, log=log, baslangic=time.time(), iptal_zamani=None, guvenli=bool(ayar["guvenli_mod"]))
    mset = set(st.DURUM.get("model_etiket", []))
    veri = {   # Tur raporu: bu tur hangi veriyle eğitildi (sonraki turla karşılaştırmak için)
        "egitim": {"kare": len(egitim), "nesne": sinif_say_liste(egitim)},
        "dogrulama": {"kare": len(dogrulama), "nesne": sinif_say_liste(dogrulama)},
        "test": {"kare": len(test), "nesne": sinif_say_liste(test),
                 "imza": format(zlib.crc32("|".join(sorted(test)).encode("utf-8")), "08x")},
        "model_bekleyen": sum(1 for a in adlar if a in mset and Path(a).stem in etiketli_kume()),
        "etiketsiz": len([a for a in tahmin if a not in mset]), "tampon": len(st.DURUM.get("tampon", [])),
        "toplam": len(adlar), "hedef": [ayar["bolum_egitim"], ayar["bolum_dogrulama"], ayar["bolum_test"]],
        "guvenli": bool(ayar["guvenli_mod"]),
    }
    st.DURUM.setdefault("turlar", []).append({
        "veri": veri,
        "tur": tur, "durum": "calisiyor", "baslangic": time.time(), "etiketli": len(etiketli),
        "egitim_kare": len(egitim), "dogrulama_kare": len(dogrulama), "test_kare": len(test), "kutu": kutu,
        "epochs": epochs, "model": f"Eğitimsiz ölçüm: {dis['ad']}" if dis else ayar["model"], "sicak": sicak, "secim": ayar["secim"],
        "baslangic_agirlik": agirlik, "baslangic_kaynagi": baslangic['kaynak'],
        "aktif_secim": AKTIF.acik_secim(),
        "tam_kare": bool(dis.get("tam_kare", True)) if dis else False,
        "imgsz": int(dis.get("imgsz", 640)) if dis else ayar["parca"],
        "genislik": int(dis.get("genislik") or 0) if dis else 0,
        "parca": ayar["parca"], "tetik": "eğitimsiz ölçüm" if dis else ("elle" if manuel else "otomatik"),
        **({"dis": {"ad": dis["ad"], "tam_kare": bool(dis.get("tam_kare", True)), "imgsz": int(dis.get("imgsz", 640)),
                    "genislik": int(dis.get("genislik") or 0), "olcum_surumu": OLCUM_SURUMU}} if dis else {}),
    })
    st.DURUM["son_baslangic_etiketli"] = len(etiketli)
    st.DURUM["aktif_is"] = {"tur": tur}
    if manuel:
        st.DURUM["oto_beklet"] = None
    durum_yaz()
    print(f"[Eğitim] Tur {tur} başladı ({'sıcak başlangıç' if sicak else agirlik}, {epochs} epoch, "
          f"{len(egitim)} eğitim + {len(dogrulama)} doğrulama karesi).")
    return True, f"Tur {tur} başladı."


def tur_sonucunu_isle(tur, sonuc):
    ayar = ayarlar_oku()
    kayit = next((t for t in st.DURUM.get("turlar", []) if t["tur"] == tur), None)
    if kayit is None:
        kayit = {"tur": tur}
        st.DURUM.setdefault("turlar", []).append(kayit)
    m = sonuc.get("metrik") or {}
    kayit.update({
        "durum": sonuc.get("durum", "hata"), "bitis": time.time(), "mesaj": sonuc.get("mesaj"),
        "sure_sn": sonuc.get("sure_sn"), "epoch_yapilan": sonuc.get("epoch_yapilan"), "cihaz": sonuc.get("cihaz"),
        "batch": sonuc.get("batch"), "val_map50": sonuc.get("val_map50"),
        "map50": m.get("map50"), "map5095": m.get("map5095"), "p": m.get("p"), "r": m.get("r"),
        "sinif": m.get("sinif"), "olculen_test": m.get("test_kare"), "temiz": m.get("temiz"), "surum": "4.2",
        "kalibrasyon": m.get("kalibrasyon"), "rapor": m.get("rapor"), "tahmin_kare": sonuc.get("tahmin_kare"),
        "seviye": sonuc.get("seviye_sayim"), "log_son": sonuc.get("log_son"),
    })
    tdir = calisma("turlar", f"tur_{tur:03d}")
    if kayit["durum"] == "tamam":
        st.DURUM["son_basarili"] = {"tur": tur, "agirlik": sonuc["agirlik"], "model": kayit.get("model"),
                                 "siniflar": read_classes(), "parca": kayit.get("parca")}
        model = {"kimlik": f"tur:{tur}", "ad": (kayit.get("dis") or {}).get("ad") or f"Tur {tur}",
                 "sha": O.dosya_ozeti(sonuc["agirlik"])}
        O.json_yaz(tdir / "tahmin" / "model.json", model)
        st.DURUM["tahmin"] = {"tur": tur, "dizin": str(tdir / "tahmin"), "model": model}
        _aktif_modeli_ilerlet(tur, kayit)   # m_etiketlerini_yenile() aktif modele bakar: önce bu
        kareler = (O.json_oku(tdir / "tahmin" / "ozet.json", {}) or {}).get("kareler", {})
        k = math.ceil(ayar["denetim_orani"] * ayar["tur_buyuklugu"]) if ayar["denetim_orani"] > 0 else 0
        aday = O.dogal_sirala(kareler)
        st.DURUM["denetim"] = random.Random(tur).sample(aday, min(k, len(aday)))
        kuyruk_kur(ayar)
        st.DURUM["son_hata"] = None
        yenilenen = m_etiketlerini_yenile()  # kontrol bekleyen M kareler yeni modelin önerileriyle güncellenir
        if yenilenen:
            print(f"[Eğitim] {yenilenen} M etiketi yeni modelle güncellendi.")
        # Yer kazanmak için önceki tamamlanmış turların last.pt dosyalarını sil (best.pt kalır).
        for f in calisma("turlar").glob("tur_*/egitim*/weights/last.pt"):
            if not str(f).startswith(str(tdir)):
                f.unlink(missing_ok=True)
        # Durma kuralı
        olcum = [t["map50"] for t in basarili_turlar() if t.get("map50") is not None and not t.get("eski_test")]
        n = int(ayar["plato_tur"])
        if len(olcum) > n and all(olcum[-i] - olcum[-i - 1] < ayar["plato_esik"] for i in range(1, n + 1)):
            st.DURUM["oto_beklet"] = "plato"
        print(f"[Eğitim] Tur {tur} bitti. mAP50={kayit['map50']}")
    else:
        st.DURUM["oto_beklet"] = "iptal" if kayit["durum"] == "iptal" else "hata"
        # "Sonraki eğitime N kare kaldı" tur BAŞLARKEN sıfırlanıyordu; iptal/hata olan tur model üretmediği hâlde
        # sayacı kendi başlangıcına çekiyordu (ör. tur 6: 841 kare, iptal edilen tur 7: 898 -> "53 kaldı", oysa
        # eşik çoktan dolmuştu). Sayaç son başarılı turun başladığı yerden sayar. Otomatik eğitim zaten
        # oto_beklet ile beklediği için bu kendiliğinden yeni tur başlatmaz.
        onceki = basarili_turlar()
        st.DURUM["son_baslangic_etiketli"] = onceki[-1].get("etiketli", 0) if onceki else 0
        son = []
        try:
            son = (tdir / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()[-25:]
        except OSError:
            pass
        st.DURUM["son_hata"] = {"tur": tur, "mesaj": kayit.get("mesaj"), "log": son} if kayit["durum"] == "hata" else None
        print(f"[Eğitim] Tur {tur}: {kayit['durum']} - {kayit.get('mesaj')}")
    st.DURUM["aktif_is"] = None
    durum_yaz()


def _aktif_modeli_ilerlet(tur, kayit):
    """Eğitim turu bitince, açık bir model seçimi varsa aktif model o turun best.pt'sine geçer.

    Tur aktif modelden devam ederek eğitildi ve yeni öneriler (tahmin/) bu turun ağırlığından çıktı. Seçim eski
    ağırlıkta kalınca tahmin_aktif_modele_ait() hep False dönüyor, model ön-etiketlemesi ve M etiketlerinin
    yenilenmesi sessizce duruyor, sonraki tur da yeni modelden değil yine eskisinden başlıyordu. Seçim kaydı
    yoksa oku() zaten en yeni tura düşer; ona dokunulmaz. Eğitimsiz ölçüm turu yeni model üretmez: seçim kalır."""
    if kayit.get("dis") or not AKTIF.acik_secim():
        return
    if "aktif_secim" in kayit and kayit["aktif_secim"] != AKTIF.acik_secim():
        return   # İş sürerken kullanıcı başka model seçti; bu seçim korunur.
    try:
        AKTIF.sec("tur", tur)
        print(f"[Eğitim] Aktif model tur {tur}'e geçti.")
    except ValueError as e:
        print(f"[Eğitim] Aktif model tur {tur}'e geçirilemedi: {e}")


def log_son_satirlar(tur, n=15):
    try:
        return calisma("turlar", f"tur_{tur:03d}", "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()[-n:]
    except OSError:
        return []


def is_kontrol():
    p = st.IS["proc"]
    if p is None:
        return
    if p.poll() is None:
        if st.IS["iptal_zamani"] and time.time() - st.IS["iptal_zamani"] > 30:
            p.kill()  # nazik iptal 30 sn içinde olmadıysa zorla kapat
        return
    tur = st.IS["tur"]
    try:
        st.IS["log"].close()
    except Exception:  # noqa: BLE001
        pass
    guvenliydi = st.IS.get("guvenli")
    st.IS.update(proc=None, tur=None, log=None, iptal_zamani=None, guvenli=False)
    sonuc = O.json_oku(calisma("turlar", f"tur_{tur:03d}", "sonuc.json"))
    kod = p.returncode or 0
    kod = kod if kod < 0 else kod & 0xFFFFFFFF     # Linux/Mac: negatif = sinyal (ör. -11 SIGSEGV)
    cokme = kod in COKME_KODLARI
    if not sonuc:
        son = log_son_satirlar(tur, 15)
        if cokme:
            kod_metni = f"0x{kod:08X}" if kod >= 0 else f"sinyal {-kod}"
            mesaj = (f"Eğitim süreci çöktü: {COKME_KODLARI[kod]} ({kod_metni}). Bu genellikle programdaki "
                     "bir hatadan değil; ekran kartı sürücüsü, bellek ya da veri yükleyici işçilerinden kaynaklanır.")
        else:
            mesaj = f"Eğitim süreci beklenmedik şekilde kapandı (kod {p.returncode}). Ayrıntı için turun log.txt dosyasına bak."
        sonuc = {"durum": "hata", "mesaj": mesaj, "log_son": son}
    tur_sonucunu_isle(tur, sonuc)
    if cokme and not guvenliydi:
        # Bir kez, güvenli modda (workers 0, küçük batch, AMP kapalı) kendiliğinden yeniden dene. Güvenli mod açık
        # kalır; sonraki turlar da öyle çalışır. Kullanıcı Ayarlar'dan kapatabilir.
        ayar_yaz_tek("guvenli_mod", True)
        st.DURUM["oto_beklet"] = None
        ok, msg = tur_baslat(manuel=False)
        st.DURUM["guvenli_not"] = (f"Tur {tur} çöktü. Güvenli mod açıldı ve eğitim kendiliğinden yeniden başlatıldı."
                                if ok else f"Tur {tur} çöktü; güvenli modda yeniden başlatılamadı: {msg}")
        print("[Eğitim] " + st.DURUM["guvenli_not"])
        durum_yaz()


def oto_tetik(mesgul):
    """mesgul: ekran kartını kullanan işin adını (ya da None) döndüren fonksiyon (app.py'deki gpu_mesgul)."""
    if mesgul() or st.DURUM.get("oto_beklet"):
        return
    ayar = ayarlar_oku()
    if not ayar["oto_egitim"]:
        return
    s = sayimlar(ayar)
    if not test_onayli() or s["test_eksik"] or s["havuz_etiketli"] < MIN_ETIKETLI:
        return
    if s["sonraki_kalan"] == 0:
        ok, mesaj = tur_baslat(manuel=False)
        if not ok:
            st.DURUM["oto_beklet"] = "hata"
            st.DURUM["son_hata"] = {"tur": None, "mesaj": mesaj, "log": []}
            durum_yaz()


def izleyici(mesgul):
    """Arka plan döngüsü: içe aktarma, test seti, eğitim / analiz / video işleri ve otomatik eğitim (2 sn'de bir).
    mesgul: oto_tetik'e verilir (app.py'deki gpu_mesgul)."""
    while True:
        try:
            with st.KILIT:
                xml_iceri_aktar()
                test_seti_kontrol()
                is_kontrol()
                analiz_kontrol()
                video_kontrol()
                video_etiket_kontrol()
                oto_tetik(mesgul)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        time.sleep(2)


def egitim_kayitlari(yenile=False):
    """Sık durum sorgularında aynı CSV'leri yeniden okumayı sınırla."""
    yol = str(st.CFG.get("calisma") or (BASE / "calisma"))
    with st.KILIT:
        if yenile or st._EGITIM_ONB["yol"] != yol or time.monotonic() - st._EGITIM_ONB["zaman"] > 3:
            liste = EGECMISI.egitimleri_listele(yol)
            st._EGITIM_ONB.update(yol=yol, zaman=time.monotonic(), liste=liste)
        return st._EGITIM_ONB["liste"]


def veri_bolumu(ayar):
    """Etiketli karelerin şu anki bölümü: eğitim / doğrulama / test / tampon + model bekleyen ve etiketsiz.
    Yüzdeler ETİKETLİ karelere göredir (yaygın 80/10/10 anlatımı gibi). Sunucu kilidi tutulurken çağrılır."""
    kume_hepsi = etiketli_kume()
    kume = kume_hepsi - model_etiket_kokleri()
    adlar = goruntu_adlari()
    havuz_et = [a for a in adlar if rol(a) == "havuz" and Path(a).stem in kume]
    dogrulama, egitim = dogrulama_ayir(havuz_et, ayar["dogrulama_orani"]) if havuz_et else ([], [])
    test = st.DURUM.get("test", [])
    tampon = st.DURUM.get("tampon", [])
    test_et = sum(1 for a in test if Path(a).stem in kume)
    tampon_et = sum(1 for a in tampon if Path(a).stem in kume)
    mset = set(st.DURUM.get("model_etiket", []))
    return {
        "egitim": len(egitim), "dogrulama": len(dogrulama), "test": len(test), "test_etiketli": test_et,
        "tampon": len(tampon), "tampon_etiketli": tampon_et, "etiketli": len(havuz_et) + test_et + tampon_et,
        "model_bekleyen": sum(1 for a in adlar if a in mset and Path(a).stem in kume_hepsi),
        "etiketsiz": sum(1 for a in adlar if rol(a) == "havuz" and Path(a).stem not in kume_hepsi),
        "toplam": len(adlar), "hedef": [ayar["bolum_egitim"], ayar["bolum_dogrulama"], ayar["bolum_test"]],
        "tampon_ayar": (st.DURUM.get("test_secim") or {}).get("tampon", ayar["test_tampon"]),
        "test_secim": st.DURUM.get("test_secim"), "kilitli": bool(basarili_turlar()),
    }

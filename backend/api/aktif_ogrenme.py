"""Aktif öğrenme uçları: öncelik, model etiketleme, otomatik kabul ve geri alma, test seti, otomatik devam, Kılavuz analizi, eğri.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import csv
import hashlib
import io
import os
import subprocess
import sys
import time
from pathlib import Path

from flask import Blueprint, Response, jsonify, request

from backend.api.egitim_pipeline import gpu_mesgul
from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.depolama.calisma import _tur_dizini, calisma
from backend.depolama.etiketler import etiket_degisti, etiketli_kume, label_path
from backend.depolama.siniflar import read_classes
from backend.servisler.aktif_ogrenme import oncelik as P
from backend.servisler.aktif_ogrenme.analiz import _analiz_hesapla, analiz_durumu
from backend.servisler.aktif_ogrenme.kuyruk import kuyruk_kur, model_etiket_kokleri, oncelik_agirlik, sinif_sayim
from backend.servisler.aktif_ogrenme.neden import neden_paneli
from backend.servisler.aktif_ogrenme.etki import checkpointler, onbellek_anahtari
from backend.servisler.aktif_ogrenme.model_etiket import (kare_seviyeleri, m_etiketlerini_yenile, model_etiketi_yaz,
                                                          model_etiketlenebilir)
from backend.servisler.aktif_ogrenme.test_seti import basarili_turlar, test_seti_uygula
from backend.servisler.ayarlar import ayarlar_oku, durum_yaz
from backend.servisler.egitim.tur import egitim_kayitlari
from backend.utils import ortak as O

bp = Blueprint("aktif_ogrenme", __name__)


@bp.post("/api/analiz_hazirla")
def analiz_hazirla():
    """Eski (v3.5) turlarda test tahminleri saklanmıyordu: son modelle test karelerini bir kez tahmin eder.
    Kısa sürer (40 karede yaklaşık 1-2 dakika); eğitim sürerken çalışmaz."""
    with st.KILIT:
        if st.IS["proc"] is not None:
            return jsonify(error="Eğitim sürerken yapılamaz; tur bitince tekrar dene."), 409
        if st.ANALIZ["proc"] is not None:
            return jsonify(ok=True, mesaj="Zaten hazırlanıyor.")
        if st.VIDEO["proc"] is not None or st.VE["proc"] is not None:
            return jsonify(error=f"{gpu_mesgul()} sürüyor; ekran kartı onda. Bitince tekrar dene."), 409
        sb = st.DURUM.get("son_basarili")
        if not sb or not Path(sb.get("agirlik", "")).exists():
            return jsonify(error="Eğitilmiş model bulunamadı. Önce bir tur eğit."), 400
        kume = etiketli_kume() - model_etiket_kokleri()
        test = [a for a in st.DURUM.get("test", []) if Path(a).stem in kume]
        if not test:
            return jsonify(error="Test setinde etiketli kare yok."), 400
        tur = int(sb["tur"])
        tdir = _tur_dizini(tur)
        tdir.mkdir(parents=True, exist_ok=True)
        for f in (calisma("analiz_durumu.json"), calisma("analiz_iptal.bayrak"), tdir / "analiz_sonuc.json"):
            f.unlink(missing_ok=True)
        ayar = ayarlar_oku()
        eski_is = O.json_oku(tdir / "is.json", {}) or {}
        job = {"tur": tur, "cikti": str(tdir), "durum_dosyasi": str(calisma("analiz_durumu.json")),
               "dogrulama": [a for a in eski_is.get("dogrulama", []) if Path(a).stem in kume],
               "iptal_dosyasi": str(calisma("analiz_iptal.bayrak")), "images": str(st.CFG["images"]),
               "labels": str(st.CFG["labels"]), "siniflar": read_classes(), "ayarlar": {**ayar, "parca": sb.get("parca", ayar["parca"])},
               "test": test, "agirlik": sb["agirlik"]}
        O.json_yaz(calisma("analiz_is.json"), job)
        log = open(tdir / "analiz_log.txt", "w", encoding="utf-8")
        env = os.environ.copy()
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        try:
            proc = subprocess.Popen([sys.executable, "-u", "-m", "backend.isciler.egitim", "--analiz", str(calisma("analiz_is.json"))],
                                    cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            log.close()
            return jsonify(error=f"Süreç başlatılamadı: {e}"), 500
        st.ANALIZ.update(proc=proc, tur=tur, log=log, baslangic=time.time(), hata=None)
    return jsonify(ok=True, mesaj=f"Tur {tur} modeliyle test kareleri tahmin ediliyor.")


@bp.get("/api/analiz")
def analiz():
    """Kılavuz sayfası için canlı ölçümler: sınıf başına TP/FP/FN, P, R, F1, AP, PR eğrisi, eşik eğrisi ve
    her eşik için karışıklık tablosu. Ham (temiz=0) ya da temizlenmiş öneriler (temiz=1, varsayılan)."""
    with st.KILIT:
        if not st.CFG.get("images"):
            return jsonify(hazir=False, siniflar=[], conf=0.25, oneri_nms=False, grup_filtre=False,
                           analiz={"calisiyor": False}, temiz=True, son_tur=None,
                           mesaj="Veri klasörü seçilmemiş.")
        ayar = ayarlar_oku()
        siniflar = read_classes()
        turlar = [t for t in basarili_turlar() if not t.get("eski_test")] or basarili_turlar()
        durum_ = analiz_durumu()
    temiz = request.args.get("temiz", "1") != "0"
    istek = request.args.get("tur", type=int)
    sirali = [t for t in turlar if istek is None or t["tur"] == istek]
    hedef = next((t for t in reversed(sirali) if (_tur_dizini(t["tur"]) / "test_tahmin.json").exists()), None)
    temel = {"siniflar": siniflar, "conf": ayar["conf_on_etiket"], "oneri_nms": ayar["oneri_nms"],
             "grup_filtre": ayar["grup_filtre"], "analiz": durum_, "temiz": temiz,
             "son_tur": turlar[-1]["tur"] if turlar else None}
    if hedef is None:
        return jsonify(hazir=False, **temel)
    m = _analiz_hesapla(hedef["tur"], temiz, ayar, siniflar)
    if not m:
        return jsonify(hazir=False, **temel)
    bilgi = {k: hedef.get(k) for k in ("tur", "etiketli", "map50", "map5095", "p", "r", "model", "temiz", "surum")}
    kalib = O.json_oku(_tur_dizini(hedef["tur"]) / "kalibrasyon.json", {}) or None
    return jsonify(hazir=True, tur=hedef["tur"], tur_bilgi=bilgi, metrik=m, kalibrasyon=kalib, **temel)


@bp.get("/api/oncelik")
def oncelik_bilgi():
    """Öncelik bileşenlerinin listesi, ağırlıkları ve açıklamaları (Ayarlar penceresi ve rapor için)."""
    with st.KILIT:
        a = oncelik_agirlik()
        bilesenler = [{"ad": ad, "baslik": t["baslik"], "aciklama": t["aciklama"], "kaynak": t["kaynak"],
                       "faz": t["faz"], "aktif": t["aktif"], "guven": t["guven"],
                       "agirlik": a.get(ad, 0.0), "varsayilan": t["varsayilan"]}
                      for ad in P.SIRA for t in [P.BILESENLER[ad]]]
        return jsonify(bilesenler=bilesenler, sinif_sayim=sinif_sayim(), siniflar=read_classes())


@bp.get("/api/oneri_neden/<path:name>")
def oneri_neden(name):
    """'Bu kareyi neden önerdim?' paneli: ağır basan öncelik bileşenleri ve modelin öznitelik uzayında en çok benzeyen
    6 etiketli kare (vektorler.npz, kosinüs). Yalnız yönetici (ETIKETCI_UCLARI'nda yok). Hiçbir dosya yazmaz."""
    try:
        k = min(6, max(1, int(request.args.get("k", 6))))
    except ValueError:
        return jsonify(error="k sayı olmalı."), 400
    with st.KILIT:
        return jsonify(neden_paneli(name, k))


@bp.get("/api/oneri_etki/<path:name>")
def oneri_etki(name):
    """Etki işi yalnız istek üzerine başlar; hazır değilse iş durumunu döndürür."""
    with st.KILIT:
        tur = (st.DURUM.get("tahmin") or {}).get("tur")
    if tur is None:
        return jsonify(durum="yok", mesaj="Bu tur için checkpoint kaydı yok"), 202
    tdir = _tur_dizini(tur)
    job_yolu = tdir / "is.json"
    job = O.json_oku(job_yolu, {}) or {}
    if not job.get("ayarlar", {}).get("etki_tahmini"):
        return jsonify(durum="kapali", mesaj="Bu tur için checkpoint kaydı yok"), 202
    if name not in job.get("tahmin", []):
        return jsonify(error="Kare bu turun öneri listesinde yok."), 404
    cp = checkpointler(tdir, job["epochs"])
    if len(cp) < 2:
        return jsonify(durum="yok", mesaj="Bu tur için yeterli ara checkpoint kaydı yok"), 202
    kod = hashlib.sha256(name.encode()).hexdigest()[:16]
    is_dizini = tdir / "etki"
    is_dizini.mkdir(exist_ok=True)
    sonuc_yolu, durum_yolu = is_dizini / f"{kod}.json", is_dizini / f"{kod}.durum.json"
    etiketler = [Path(job["labels"]) / (Path(a).stem + ".txt") for a in job.get("egitim", [])
                 if (Path(job["labels"]) / (Path(a).stem + ".txt")).exists()]
    anahtar = onbellek_anahtari(cp, etiketler)
    sonuc = O.json_oku(sonuc_yolu, {}) or {}
    if sonuc.get("anahtar") == anahtar:
        return jsonify(sonuc)
    durum = O.json_oku(durum_yolu, {}) or {}
    if durum.get("durum") in ("basladi", "hazirlaniyor"):
        return jsonify(durum), 202
    for diger in is_dizini.glob("*.durum.json"):
        if diger != durum_yolu and (O.json_oku(diger, {}) or {}).get("durum") in ("basladi", "hazirlaniyor"):
            return jsonify(durum="bekliyor", mesaj="Başka bir etki hesabı sürüyor"), 202
    mesgul = gpu_mesgul()
    if mesgul:
        return jsonify(durum="bekliyor", mesaj=f"Ekran kartı meşgul: {mesgul}"), 202
    is_yolu = is_dizini / f"{kod}.is.json"
    O.json_yaz(is_yolu, {"tur_is": str(job_yolu), "ad": name, "sonuc": str(sonuc_yolu), "durum": str(durum_yolu)})
    O.json_yaz(durum_yolu, {"durum": "basladi", "mesaj": "Etki hesabı başladı"})
    try:
        with (is_dizini / f"{kod}.log").open("w", encoding="utf-8") as log:
            subprocess.Popen([sys.executable, "-m", "backend.isciler.etki", "--is", str(is_yolu)],
                             cwd=str(BASE), stdout=log, stderr=subprocess.STDOUT,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as e:
        O.json_yaz(durum_yolu, {"durum": "hata", "mesaj": str(e)})
        return jsonify(durum="hata", mesaj=str(e)), 500
    return jsonify(durum="basladi", mesaj="Etki hesabı başladı"), 202


@bp.post("/api/oncelik")
def oncelik_kaydet():
    """Bileşen ağırlıklarını değiştirir: {"belirsizlik": 0.5, ...}. Sıfır = bileşeni kapat."""
    veri = request.get_json(force=True) or {}
    with st.KILIT:
        agirlik, _ = P.agirlik_oku(calisma("oncelik.json"))
        hata = []
        for k, v in veri.items():
            if k not in P.BILESENLER:
                hata.append(f"Bilinmeyen bileşen: {k}")
            elif not P.BILESENLER[k]["aktif"]:
                hata.append(f"{k} bu sürümde kapalı (Faz {P.BILESENLER[k]['faz']}).")
            else:
                try:
                    f = float(v)
                except (TypeError, ValueError):
                    hata.append(f"{k} sayı olmalı.")
                    continue
                if not 0 <= f <= 1:
                    hata.append(f"{k} 0 ile 1 arasında olmalı.")
                else:
                    agirlik[k] = f
        if hata:
            return jsonify(error=" ".join(hata)), 400
        if sum(agirlik.values()) <= 0:
            return jsonify(error="En az bir bileşenin ağırlığı sıfırdan büyük olmalı."), 400
        P.agirlik_yaz(calisma("oncelik.json"), agirlik)
        st._GOSTERIM["anahtar"] = None
        kuyruk_kur(ayarlar_oku())
        durum_yaz()
    return jsonify(ok=True, agirlik=oncelik_agirlik())


@bp.post("/api/model_etiketle")
def model_etiketle():
    """'Etiketleyeyim mi?' sorusuna evet: son modelin önerilerini etiket dosyası olarak yazar. Bu kareler
    'M' (kontrol edilmedi) olarak işaretlenir; kullanıcı açıp D ile onaylayana kadar eğitimde kullanılmaz."""
    with st.KILIT:
        t = st.DURUM.get("tahmin")
        if not t:
            return jsonify(error="Önce bir modelin eğitilmesi gerekiyor."), 400
        ayar = ayarlar_oku()
        nc = len(read_classes())
        if (request.get_json(silent=True) or {}).get("yenile"):
            sayi = m_etiketlerini_yenile()
            return jsonify(ok=True, sayi=sayi, yenilendi=True)
        sev = kare_seviyeleri()
        istek_seviye = (request.get_json(silent=True) or {}).get("seviye")   # ör. [1, 2]: yalnızca bu seviyeler
        hedef = [a for a in model_etiketlenebilir()
                 if not istek_seviye or sev.get(a, 2) in istek_seviye]
        yazilan = [ad for ad in hedef
                   if model_etiketi_yaz(ad, t["dizin"], ayar["conf_on_etiket"], nc, ayar["pq_kutu_esigi"])]
        st.DURUM["model_etiket"] = list(dict.fromkeys(st.DURUM.get("model_etiket", []) + yazilan))
        durum_yaz()
    return jsonify(ok=True, sayi=len(yazilan))


@bp.post("/api/oto_kabul")
def oto_kabul():
    """Modül 3, seviye 1: 'AI çok emin' kareleri doğrudan kabul eder (M işareti konmaz, eğitime girerler).

    Güvenlik önlemleri:
      - yalnızca seviye 1 kareler (pseudo label kalitesi 'AI çok emin' sınırının üstünde),
      - zayıf kutular yazılmaz (Smart Validation: PQ eşiği),
      - denetim ve test kareleri hariç (zaten model_etiketlenebilir dışında),
      - en az iki başarılı tur gerekir (ilk modelin önerileri bu kadar güvenilir değildir),
      - kabul edilen kareler 'oto_kabul_kareler' listesinde tutulur; geri alınabilir.
    """
    with st.KILIT:
        t = st.DURUM.get("tahmin")
        if not t:
            return jsonify(error="Önce bir modelin eğitilmesi gerekiyor."), 400
        if len(basarili_turlar()) < 2:
            return jsonify(error="Otomatik kabul için en az iki başarılı tur gerekiyor; "
                                 "ilk modelin önerileri bu kadar güvenilir değil."), 400
        ayar, nc, sev = ayarlar_oku(), len(read_classes()), kare_seviyeleri()
        if not sev:
            return jsonify(error="Bu turun tahminlerinde kalite puanı yok. Bir tur daha eğitince hazır olur."), 400
        hedef = [a for a in model_etiketlenebilir() if sev.get(a) == 1]
        yazilan = [a for a in hedef
                   if model_etiketi_yaz(a, t["dizin"], ayar["conf_on_etiket"], nc, ayar["pq_kutu_esigi"])]
        st.DURUM["oto_kabul_kareler"] = list(dict.fromkeys(st.DURUM.get("oto_kabul_kareler", []) + yazilan))
        st.DURUM.setdefault("oto_kabul_gecmis", []).append(
            {"tur": t["tur"], "zaman": time.time(), "sayi": len(yazilan)})
        durum_yaz()
    return jsonify(ok=True, sayi=len(yazilan))


@bp.post("/api/oto_kabul_geri")
def oto_kabul_geri():
    """Otomatik kabul edilen karelerin etiketlerini siler (kullanıcı sonucu beğenmezse)."""
    with st.KILIT:
        silinen = 0
        for ad in st.DURUM.get("oto_kabul_kareler", []):
            try:
                label_path(ad).unlink(missing_ok=True)
                silinen += 1
            except OSError:
                pass
        st.DURUM["oto_kabul_kareler"] = []
        etiket_degisti()
        durum_yaz()
    return jsonify(ok=True, sayi=silinen)


@bp.post("/api/test_seti")
def test_seti_sec():
    """Kullanıcı test setinin kaç kare olacağını ve nereden seçileceğini belirler; onaylanınca sabitlenir."""
    veri = request.get_json(force=True) or {}
    with st.KILIT:
        if basarili_turlar() and not veri.get("sifirla"):
            return jsonify(error="Test seti kilitli. Değiştirmek için 'öğrenme eğrisini sıfırla' kutusunu işaretle."), 400
        kaynak = "tum" if veri.get("kaynak") == "son" else veri.get("kaynak")
        yerlesim = veri.get("yerlesim", "son")
        if kaynak not in ("etiketli", "tum") or yerlesim not in ("son", "bas", "bloklu"):
            return jsonify(error="Geçersiz seçim."), 400
        try:
            tampon = int(veri.get("tampon", ayarlar_oku()["test_tampon"]))
        except (TypeError, ValueError):
            return jsonify(error="Tampon bir sayı olmalı."), 400
        if not 0 <= tampon <= 1000:
            return jsonify(error="Tampon 0 ile 1000 arasında olmalı."), 400
        try:
            sayi = int(veri.get("sayi"))
        except (TypeError, ValueError):
            return jsonify(error="Kare sayısı bir sayı olmalı."), 400
        hata = test_seti_uygula(kaynak, yerlesim, sayi, tampon)
        if hata:
            return jsonify(error=hata), 400
        return jsonify(ok=True, test=len(st.DURUM["test"]), tampon=len(st.DURUM["tampon"]))


@bp.post("/api/oto_devam")
def oto_devam():
    with st.KILIT:
        st.DURUM["oto_beklet"] = None
        st.DURUM["son_hata"] = None
        durum_yaz()
    return jsonify(ok=True)


@bp.get("/api/egri.csv")
def egri_csv():
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["egitim_id", "tur_tipi", "durum", "model", "tarih", "hedef_epoch", "tamamlanan_epoch",
                "olcum_kaynagi", "olcum_grubu", "mAP50", "mAP50_95", "precision", "recall", "sure_sn"])
    for t in egitim_kayitlari(True):
        m = t["metrics"]
        values = [t[k] for k in ("id", "tur_tipi", "durum", "model", "tarih", "epochs", "epoch_yapilan", "olcum_kaynagi", "olcum_grubu")]
        values += [m[k] for k in ("map50", "map95", "precision", "recall")] + [t["sure_sn"]]
        w.writerow([f"{v:.4f}".replace(".", ",") if isinstance(v, float) else ("" if v is None else v) for v in values])
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=ogrenme_egrisi.csv"})

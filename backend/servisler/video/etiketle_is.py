"""Videoyu etiketle işi: ayar temizliği, test kareleri, sonuçların veri setine alınması ve işçinin izlenmesi.
Refactor Adım 4'te app.py'den taşındı."""
import json
import re
import shutil
from pathlib import Path

from backend.cekirdek import durum as st
from backend.cekirdek.config import COKME_KODLARI
from backend.depolama.calisma import calisma, ve_dizini
from backend.depolama.etiketler import etiket_degisti, label_path
from backend.servisler.ayarlar import AYAR_SINIR, durum_yaz
from backend.utils import ortak as O


def ve_ayar_temizle(ham):
    cikti = {}
    for k, (tur, alt, ust) in AYAR_SINIR.items():
        if k not in (ham or {}):
            continue
        v = ham[k]
        if tur is bool:
            cikti[k] = bool(v)
            continue
        try:
            v = tur(v)
        except (TypeError, ValueError):
            raise ValueError(f"'{k}' sayı olmalı.")
        if not alt <= v <= ust:
            raise ValueError(f"'{k}' {alt} ile {ust} arasında olmalı.")
        cikti[k] = v
    if "imgsz" in cikti:
        cikti["imgsz"] = int(round(cikti["imgsz"] / 32)) * 32
    return cikti


def test_kare_numaralari(onek):
    """Bu videodan gelen test karelerinin video kare numaraları: test komşularını kaydetmemek için.
    Ad biçimleri: <video>_004530.jpg (kare_ayikla) ve <video>_f004530.jpg (videoyu etiketle)."""
    numara = []
    for a in st.DURUM.get("test", []):
        m = re.match(r"^(.*?)_f?(\d+)$", Path(a).stem)
        if m and m.group(1) == onek:
            numara.append(int(m.group(2)))
    return sorted(numara)


def video_etiket_kayit_al(d):
    """İşçinin ara klasöre (sahne/) yazdığı kareleri veri setine alır. SIRA ÖNEMLİ: kare önce 'model etiketi'
    (M, onaylanmadı) olarak işaretlenir, SONRA dosyası veri setine taşınır. Böylece kare
    hiçbir an insan onaylı görünmez ve eğitime giremez. Sunucu kilidi tutulurken çağrılır."""
    job = O.json_oku(d / "is.json", {}) or {}
    if st.VE.get("mod", "veri_seti") != "veri_seti" or job.get("mod") != "veri_seti":
        return 0          # v4.6.2: "videoda göster" işi veri setine ASLA kare vermez (eski işler de mod alanı olmadan alınmaz)
    mevcut, test = set(), []
    secim = job.get("is_turu") == "kare_secim"
    if secim:
        from backend.servisler.video.kare_secim_is import mevcut_kare_numaralari
        # Çıktı yanlışlıkla sonradan açılan başka projeye alınmasın.
        if any(Path(job[k]).resolve() != Path(st.CFG[k]).resolve() for k in ("images", "labels")):
            return 0
        mevcut = set(mevcut_kare_numaralari(job["onek"], st.CFG["images"], st.CFG["labels"]))
        test = test_kare_numaralari(job["onek"])
    yol = d / "kaydedilenler.jsonl"
    if not yol.exists():
        return 0
    satirlar = yol.read_text(encoding="utf-8").splitlines(keepends=True)
    yeni = [x for x in satirlar[st.VE["okunan"]:] if x.endswith("\n")]   # yarım yazılmış son satırı atla
    if not yeni:
        return 0
    sahne, yan = d / "sahne", calisma("video_etiket", "kutular")
    yan.mkdir(parents=True, exist_ok=True)
    m, vk = list(st.DURUM.get("model_etiket", [])), list(st.DURUM.get("video_kareleri", []))
    tasinacak = []
    aktarilan_no, atlanan = [], []
    for satir in yeni:
        k = json.loads(satir)
        ad = k["ad"]
        if secim and (k["kare"] in mevcut or any(abs(k["kare"] - n) <= job["test_pay"] for n in test)):
            atlanan.append(k["kare"])
            continue
        if (st.CFG["images"] / ad).exists() or label_path(ad).exists() or not (sahne / "images" / ad).exists():
            continue
        if k.get("model_var", True):
            m.append(ad)
        vk.append(ad)
        tasinacak.append(ad)
        aktarilan_no.append(k.get("kare"))
        if secim:
            mevcut.add(k["kare"])
    st.DURUM["model_etiket"], st.DURUM["video_kareleri"] = list(dict.fromkeys(m)), list(dict.fromkeys(vk))
    durum_yaz()
    for ad in tasinacak:
        stem = Path(ad).stem
        if (sahne / "labels" / (stem + ".txt")).exists():
            shutil.move(str(sahne / "labels" / (stem + ".txt")), str(label_path(ad)))
        if (sahne / "kutular" / (stem + ".json")).exists():
            shutil.move(str(sahne / "kutular" / (stem + ".json")), str(yan / (stem + ".json")))
        shutil.move(str(sahne / "images" / ad), str(st.CFG["images"] / ad))   # resim en son: liste onu görünce her şey hazır
    st.VE["okunan"] += len(yeni)
    st.VE["tasinan"] += len(tasinacak)
    if tasinacak:
        etiket_degisti()
        st._ONB["zaman"] = 0.0
    if secim:
        from backend.depolama.kare_secim import gunluk_yaz
        gunluk_yaz(d / "aktarim.jsonl", {"alinan_kareler": aktarilan_no, "atlanan_kareler": atlanan})
    return len(tasinacak)


def video_etiket_kontrol():
    if st.VE["id"] is None:
        return
    d = ve_dizini(st.VE["id"])
    video_etiket_kayit_al(d)
    p = st.VE["proc"]
    if p is None or p.poll() is None:
        return
    video_etiket_kayit_al(d)   # son satırlar
    try:
        st.VE["log"].close()
    except Exception:  # noqa: BLE001
        pass
    if not (d / "sonuc.json").exists():   # süreç sonuç yazamadan öldü (ör. yerel çökme)
        kod = p.returncode or 0
        kod = kod if kod < 0 else kod & 0xFFFFFFFF
        son = []
        try:
            son = (d / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
        except OSError:
            pass
        O.json_yaz(d / "sonuc.json", {"durum": "hata", "mesaj": f"Süreç kapandı ({COKME_KODLARI.get(kod, f'kod {kod}')}).",
                                      "log_son": son})
    O.json_yaz(d / "alinan.json", {"alinan": st.VE["tasinan"]})   # sayfa, iş bittikten sonra da kesin sayıyı göstersin
    if st.VE.get("mod") == "video":
        print(f"[Videoda göster] {st.VE['id']} bitti; video: {d / 'output' / 'etiketli_video.mp4'} (veri setine hiçbir şey yazılmadı)")
    else:
        print(f"[Videoyu etiketle] {st.VE['id']} bitti; {st.VE['tasinan']} kare veri setine alındı.")
    st.VE.update(proc=None, id=None, log=None, is_turu=None)


def video_kareleri_onaysiz():
    """Daha önce "Videoyu etiketle" (veri setine ekle) ile gelen ve kullanıcının henüz ONAYLAMADIĞI kareler
    (hâlâ model etiketi listesinde). Onaylananlar bu listeye girmez, geri almada dokunulmaz."""
    m = set(st.DURUM.get("model_etiket", []))
    korunan = set(st.DURUM.get("test", [])) | set(st.DURUM.get("tampon", []))
    return [a for a in st.DURUM.get("video_kareleri", []) if a in m and a not in korunan]

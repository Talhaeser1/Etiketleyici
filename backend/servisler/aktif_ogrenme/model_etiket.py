"""Modelin toplu ön etiketleri: hangi karelerin etiketlenebileceği, etiket dosyasına yazma, güven seviyeleri.
Refactor Adım 4'te app.py'den taşındı."""
import os
from pathlib import Path

from backend.cekirdek import durum as st
from backend.depolama.etiketler import etiket_degisti, etiketli_kume, label_path
from backend.depolama.goruntuler import goruntu_adlari
from backend.depolama.siniflar import read_classes
from backend.servisler.aktif_ogrenme.kuyruk import ham_olculer, oneri_kutulari, rol
from backend.servisler.ayarlar import ayarlar_oku
from backend.utils import ortak as O


def tahmin_aktif_modele_ait():
    """Eski turun tahminlerini farklı aktif modele öneri olarak gösterme."""
    from backend.servisler.model import aktif as AKTIF
    t = st.DURUM.get("tahmin")
    if not t:
        return False
    return not tahmin_model_durumu()["eski"]


def tahmin_model_durumu():
    """Öneri kaynağı ve aktif modelle içerik eşleşmesi; eski kayıtlar da okunur."""
    from backend.servisler.model import aktif as AKTIF
    t = st.DURUM.get("tahmin")
    if not t:
        return {"model": None, "eski": False}
    model = t.get("model") or O.json_oku(Path(t["dizin"]) / "model.json", {}) or {}
    aktif, _ = AKTIF.oku()
    eski = (st.DURUM.get("son_basarili") or {}).get("agirlik")
    model = dict(model)
    model.setdefault("ad", f"Tur {t.get('tur', '?')}")
    try:
        if not model.get("sha") and eski:
            model["sha"] = O.dosya_ozeti(eski)
        ayni = bool(aktif and model.get("sha") and O.dosya_ozeti(aktif["yol"]) == model["sha"])
    except OSError:
        ayni = False
    return {"model": model, "eski": not ayni}


def model_etiketlenebilir():
    """Modelin önerisi olan, henüz etiketi olmayan havuz kareleri (test, tampon ve denetim kareleri hariç)."""
    t = st.DURUM.get("tahmin")
    if not t or not tahmin_aktif_modele_ait():
        return []
    kume, adlar = etiketli_kume(), goruntu_adlari()
    anahtar = (t["tur"], t["dizin"], id(kume), id(adlar), st.DURUM.get("test_surum"), tuple(st.DURUM.get("denetim", [])))
    if anahtar == st._MEO["anahtar"]:
        return st._MEO["sonuc"]
    try:  # v3.5'te her resim için ayrı ayrı dosya var mı diye bakılıyordu; klasörü bir kez listelemek yeter
        mevcut = {e.name[:-5] for e in os.scandir(Path(t["dizin"]) / "kareler") if e.name.endswith(".json")}
    except OSError:
        mevcut = set()
    den = set(st.DURUM.get("denetim", []))
    sonuc = [a for a in adlar if rol(a) == "havuz" and a not in den
             and Path(a).stem not in kume and Path(a).stem in mevcut]
    st._MEO.update(anahtar=anahtar, sonuc=sonuc)
    return sonuc


def model_etiketi_yaz(ad, dizin, esik, nc, pq_esik=None):
    """Bir kare için son modelin önerilerini etiket dosyası olarak yazar. Öneri yoksa False döner.

    Faz 3 (Smart Validation): kutunun kalite puanı (PQ) varsa ve pq_esik'in altındaysa o kutu yazılmaz.
    Model kendi etiketini sorgular: güvenmediği kutuyu kendi etiketine koymaz, böylece o kutu eğitime de
    girmez ve kullanıcının silmesi gerekmez.

    Tahminlerin aktif modele ait olduğunu ÇAĞIRAN bir kez kontrol eder (model_etiketlenebilir() ya da
    tahmin_aktif_modele_ait()): eskiden her karede yeniden kontrol ediliyordu; yüzlerce karelik toplu
    yazmada model listesi, kilit altında yüzlerce kez diskten çıkarılıyordu."""
    veri = O.json_oku(Path(dizin) / "kareler" / (Path(ad).stem + ".json"))
    if not veri or not veri.get("w"):
        return False
    W, H = veri["w"], veri["h"]
    satir = [f"{int(k[4])} {(k[0] + k[2]) / 2 / W:.6f} {(k[1] + k[3]) / 2 / H:.6f} {(k[2] - k[0]) / W:.6f} "
             f"{(k[3] - k[1]) / H:.6f}" for k in oneri_kutulari(veri, ayarlar_oku())
             if k[5] >= esik and 0 <= k[4] < nc and k[2] > k[0] and k[3] > k[1]
             and (pq_esik is None or len(k) < 7 or k[6] >= pq_esik)]
    O.metin_yaz(label_path(ad), "\n".join(satir) + ("\n" if satir else ""))
    etiket_degisti()
    return True


def kare_seviyeleri():
    """Kare adı -> pseudo label seviyesi (1 çok emin, 2 orta, 3 emin değil). Faz 3 öncesi turlarda boş."""
    t = st.DURUM.get("tahmin")
    if not t:
        return {}
    return {a: k["seviye"] for a, k in ham_olculer(t).items() if "seviye" in k}


def seviye_sayimlari():
    """Etiketlenmeyi bekleyen kareler seviyelere göre: {1: n, 2: n, 3: n}."""
    sev = kare_seviyeleri()
    say = {1: 0, 2: 0, 3: 0}
    for a in model_etiketlenebilir():
        s_ = sev.get(a)
        if s_:
            say[s_] += 1
    return say


def m_etiketlerini_yenile():
    """Kontrol edilmemiş M karelerini son modelin önerileri ve güncel eşikle yeniden yazar."""
    t = st.DURUM.get("tahmin")
    if not t or not tahmin_aktif_modele_ait():
        return 0
    ayar = ayarlar_oku()
    esik, nc, kume = ayar["conf_on_etiket"], len(read_classes()), etiketli_kume()
    vset = set(st.DURUM.get("video_kareleri", []))   # v4.4: videodan doldurulan kutular yeni modelin önerisiyle ezilmesin
    return sum(1 for ad in st.DURUM.get("model_etiket", [])
               if ad not in vset and Path(ad).stem in kume
               and model_etiketi_yaz(ad, t["dizin"], esik, nc, ayar["pq_kutu_esigi"]))

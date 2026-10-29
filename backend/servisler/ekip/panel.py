"""Ekip (etiketçi) paneli: etiketçi istatistikleri, davet bağlantısı ve panel verisi.
Refactor Adım 4'te app.py'den taşındı."""
import statistics

from backend.cekirdek import durum as st
from backend.depolama.calisma import calisma
from backend.depolama.etiketler import label_path
from backend.servisler import tunel as TN
from backend.servisler.aktif_ogrenme.emek import emek_kayitlari
from backend.servisler.ekip import etiketci as E
from backend.utils import ortak as O


def etiketci_istatistik():
    """emek.jsonl'dan kişi başına: kare sayısı, kare başına ortanca süre, model önerisini değiştirme oranı.
    Değiştirme oranı = (silinen + düzeltilen + sınıfı değişen) / modelin önerdiği kutu; yalnızca model önerili
    karelerde. Bir kişinin oranı diğerlerinden çok farklıysa o kişi ya modelin hatasını çok iyi yakalıyor ya
    da kuralları farklı uyguluyor: tutarlılık raporuyla birlikte okunmalı."""
    try:
        dosya_bilgi = calisma("emek.jsonl").stat()
        anahtar = (dosya_bilgi.st_mtime_ns, dosya_bilgi.st_size)
    except OSError:
        return {}
    if st._EKIP["anahtar"] == anahtar:
        return st._EKIP["sonuc"]
    kisi = {}
    for kayit in emek_kayitlari():
        kim = kayit.get("kim") or E.YONETICI
        k = kisi.setdefault(kim, {"kare": 0, "sure": [], "degisen": 0, "onerilen": 0})
        k["kare"] += 1
        if isinstance(kayit.get("sure_sn"), (int, float)):
            k["sure"].append(kayit["sure_sn"])
        if kayit.get("kaynak") in ("model", "oneri") and kayit.get("ilk_kutu"):
            k["onerilen"] += int(kayit["ilk_kutu"])
            k["degisen"] += sum(int(kayit.get(a) or 0) for a in ("silinen", "duzeltilen", "sinif_degisen"))
    sonuc = {kim: {"kare": v["kare"], "sure_sn": round(statistics.median(v["sure"]), 1) if v["sure"] else None,
                   "degistirme": round(v["degisen"] / v["onerilen"], 3) if v["onerilen"] else None}
             for kim, v in kisi.items()}
    st._EKIP.update(anahtar=anahtar, sonuc=sonuc)
    return sonuc


def _asil_kutular(kare):
    lp = label_path(kare)
    if not lp.exists():
        return []
    return [{"cls": c, "cx": cx, "cy": cy, "w": w, "h": h} for c, cx, cy, w, h in O.etiket_oku(lp)]


def etiket_linki(anahtar):
    kok = TN.DURUM.get("adres") or st.CFG.get("public_url") or f"http://127.0.0.1:{st.CFG.get('port', 5000)}"
    return f"{kok}/?anahtar={anahtar}"


def etiketci_paneli():
    """Yönetici panelindeki 'Etiketçiler' bölümünün verisi (sunucu kilidi tutulurken çağrılır)."""
    depo = st.CFG.get("etiketci")
    if not depo:
        return None
    ist = etiketci_istatistik()
    satir = []
    for anahtar, e in (depo.veri.get("etiketciler") or {}).items():
        ad = str((e or {}).get("ad") or anahtar)
        acik = []
        for k, v in (depo.rez.items() if hasattr(depo, "rez") else []):
            if isinstance(v, (tuple, list)) and len(v) >= 1 and v[0] == anahtar:
                acik.append(k)
        satir.append({"anahtar": anahtar, "ad": ad, "aktif": (e or {}).get("aktif", False),
                      "yetki": depo.yetki(anahtar),
                      "bekleyen": sum(v["kim"] == anahtar for v in depo.veri["inceleme"].values()),
                      "link": etiket_linki(anahtar),
                      "son_gorulme": (e or {}).get("son_gorulme"),
                      "acik_kare": acik[0] if acik else None,
                      **ist.get(anahtar, {"kare": 0, "sure_sn": None, "degistirme": None})})
    try:
        satir.sort(key=lambda r: str(r.get("ad", "")).lower())
    except Exception:  # noqa: BLE001
        pass
    try:
        tutarlilik = depo.tutarlilik(_asil_kutular)
    except Exception:  # noqa: BLE001
        tutarlilik = None
    return {"tunel": dict(TN.DURUM), "public_url": st.CFG.get("public_url"),
            "inceleme": [{"ad": ad, "kim": depo.ad(v["kim"]), "zaman": v["zaman"]}
                         for ad, v in sorted(depo.veri["inceleme"].items())],
            "etiketciler": satir, "yonetici": ist.get(E.YONETICI),
            "tutarlilik": tutarlilik, "ikili_oran": E.IKILI_ORAN}

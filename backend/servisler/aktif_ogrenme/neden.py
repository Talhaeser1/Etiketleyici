"""'Bu kareyi neden önerdim?' paneli (G2): önerilen bir kare için iki örnek temelli açıklama.

  A) Ağır basan öncelik bileşenleri: oncelik.hesapla() çıktısındaki katkılar (toplam 1), büyükten küçüğe.
     Veri olmayan bileşenler ayrı listede ("bu turda ölçülmedi"). Kare yeni bir toplu seçim yöntemiyle
     (tipik / kapsama / ppal) seçildiyse yöntemin kendi gerekçesi (kuyruk_secim.neden) de eklenir.
  B) Modelin öznitelik uzayında en çok benzeyen etiketli kareler: eğitim işçisinin tahmin aşamasında yazdığı
     <tahmin>/vektorler.npz (SPPF katmanının kare ortalaması, L2 normlu) içinde kosinüs benzerliği.

Sunucuda model çalışmaz; yalnız diskteki ozet.json ve vektorler.npz okunur. Hiçbir etiket dosyası yazılmaz.
Benzerlik listesi modelin karar gerekçesi DEĞİLDİR; metinler bunu açıkça söyler (testle kilitli).
Kaynak: docs/literatur/99-karar.md bölüm 3.4.
"""
from functools import lru_cache
from pathlib import Path

import numpy as np

from backend.cekirdek import durum as st
from backend.depolama.etiketler import etiketli_kume
from backend.servisler.aktif_ogrenme import oncelik as P
from backend.servisler.aktif_ogrenme.kuyruk import (ham_olculer, model_etiket_kokleri, oncelik_agirlik,
                                                    oncelik_baglam, rol)

BASLIK = "Modelin gözünde en çok benzeyen etiketli kareler"
BENZERLIK_NOTU = ("Benzerlik, modelin son özellik katmanının (SPPF) kare ortalamasıyla ölçülür. Küçük nesneler bu "
                  "ortalamada kaybolabilir. Bu liste modelin karar gerekçesi değildir.")
VEKTOR_YOK = "Bu tur için vektör kaydı yok; bir sonraki tahmin turunda oluşur."
KARE_YOK = "Bu kare bu turun vektör kaydında yok; bir sonraki tahmin turunda eklenir."
ETIKETLI_YOK = "Vektör kaydında henüz etiketli kare yok."
YONTEM_ADI = {"tipik": "Tipik seçim (TypiClust)", "kapsama": "Kapsama seçimi (ProbCover)",
              "ppal": "Belirsizlik toplamı + havuz (PPAL-DCUS)"}


@lru_cache(maxsize=2)
def _vektorler(yol, _mtime):
    """vektorler.npz bir kez okunur; dosya değişince (yeni tur, mtime) anahtar değişir ve yeniden okunur."""
    with np.load(yol, allow_pickle=False) as z:
        adlar = [str(a) for a in z["adlar"].tolist()]
        x = np.asarray(z["vektorler"], dtype=np.float32)
        katman = str(z["katman"]) if "katman" in z.files else ""
        sha = str(z["model_sha256"]) if "model_sha256" in z.files else ""
    norm = np.linalg.norm(x, axis=1, keepdims=True)
    x = x / np.maximum(norm, 1e-12)    # yazarken normlu; eski/elle üretilmiş dosyaya karşı yeniden normlanır
    return adlar, {a: i for i, a in enumerate(adlar)}, x, katman, sha


def benzer_kareler(ad, vektor_yolu, etiketli, k=6):
    """(benzerler, vektör bilgisi, boş durum metni ya da None). benzerler: [{ad, benzerlik}] (0-1, azalan).
    etiketli: aday olabilecek kare adları kümesi (kullanıcı etiketli, test değil)."""
    yol = Path(vektor_yolu)
    if not yol.is_file():
        return [], None, VEKTOR_YOK
    try:
        adlar, sira, x, katman, sha = _vektorler(str(yol), yol.stat().st_mtime_ns)
    except (OSError, KeyError, ValueError) as e:
        return [], None, f"Vektör kaydı okunamadı ({e}); bir sonraki tahmin turunda yeniden oluşur."
    bilgi = {"katman": katman, "model_sha256": sha, "not": BENZERLIK_NOTU}
    if ad not in sira:
        return [], bilgi, KARE_YOK
    aday = np.array([i for i, a in enumerate(adlar) if a in etiketli and a != ad], dtype=int)
    if not len(aday):
        return [], bilgi, ETIKETLI_YOK
    s = x[aday] @ x[sira[ad]]
    en = np.argsort(-s, kind="stable")[:k]
    return [{"ad": adlar[aday[i]], "benzerlik": round(float(s[i]), 4)} for i in en], bilgi, None


def neden_paneli(ad, k=6):
    """GET /api/oneri_neden yanıtı. Şema:
    {ad, bilesenler: [{ad, baslik, katki, deger, kaynak}], olculmeyen: [baslik], secim: {yontem, metin} | null,
     baslik, benzerler: [{ad, benzerlik}], vektor: {katman, model_sha256, not} | null, bos: str | null, tur}"""
    with st.KILIT:
        t = st.DURUM.get("tahmin")
        kuyruk_secim = st.DURUM.get("kuyruk_secim") or {}
    cikti = {"ad": ad, "bilesenler": [], "olculmeyen": [], "secim": None, "baslik": BASLIK, "benzerler": [],
             "vektor": None, "bos": VEKTOR_YOK, "tur": t["tur"] if t else None}
    if not t:
        return cikti
    kayit = ham_olculer(t).get(ad)
    if kayit is not None:
        agirlik = oncelik_agirlik()
        s = P.hesapla(kayit, oncelik_baglam(), agirlik)
        # hesapla()'nın katkıları toplamı öncelik puanıdır; panelde puanın PAYI gösterilir (toplam 1)
        toplam = sum(s["katki"].values())
        cikti["oncelik"] = round(s["oncelik"], 4)
        cikti["bilesenler"] = [{"ad": a, "baslik": P.BILESENLER[a]["baslik"], "katki": v / toplam if toplam else 0.0,
                                "deger": round(s["deger"][a], 4), "kaynak": P.BILESENLER[a].get("kaynak")}
                               for a, v in sorted(s["katki"].items(), key=lambda x: -x[1])]
        cikti["olculmeyen"] = [P.BILESENLER[a]["baslik"] for a in P.SIRA
                               if P.BILESENLER[a]["aktif"] and float(agirlik.get(a, 0)) > 0 and a not in s["deger"]]
    gerekce = (kuyruk_secim.get("neden") or {}).get(ad)
    if gerekce:
        yontem = gerekce.get("tur") or kuyruk_secim.get("yontem")
        cikti["secim"] = {"yontem": YONTEM_ADI.get(yontem, yontem), "metin": gerekce.get("metin", "")}
    etiketli = etiketli_kume() - model_etiket_kokleri()
    uygun = {a for a in _vektor_adlari(t) if Path(a).stem in etiketli and rol(a) != "test"}
    cikti["benzerler"], cikti["vektor"], cikti["bos"] = benzer_kareler(ad, Path(t["dizin"]) / "vektorler.npz", uygun, k)
    return cikti


def _vektor_adlari(t):
    """Vektör kaydındaki kare adları (dosya yoksa boş). Etiketli kümesi bunlarla kesiştirilir."""
    yol = Path(t["dizin"]) / "vektorler.npz"
    try:
        return _vektorler(str(yol), yol.stat().st_mtime_ns)[0]
    except (OSError, KeyError, ValueError):
        return []

"""Kuyruk, video ve deneyin ortak seçicisi. Sunucu durumu yüklemez."""
import random

import numpy as np

from backend.servisler.video import kare_secim as S


def sec(yontem, adlar, vektorler=None, etiketli_vektorler=None, U=None, butce=100, seed=42, ayar=None):
    a, neden = ayar or {}, {}
    no = list(range(len(adlar)))
    butce = min(max(0, int(butce)), len(no))
    if yontem == "rastgele":
        random.Random(seed).shuffle(no)
        sira = no[:butce]
    elif yontem in ("aktif", "ppal"):
        puan = U or {}
        no.sort(key=lambda i: -float(puan.get(adlar[i], 0)))
        if yontem == "ppal":
            no = no[:int(a.get("ppal_havuz", 4))*butce]
            random.Random(seed).shuffle(no)
        sira = no[:butce]
        for i in sira:
            neden[i] = {"tur": yontem, "metin": ("Entropi toplamı yüksek aday havuzundan tohumlu rastgele seçildi."
                          if yontem == "ppal" else "Mevcut öncelik puanına göre seçildi."),
                        "deger": {"puan": float(puan.get(adlar[i], 0))}}
    elif yontem == "tipik":
        sira = S.kume_sec(no, vektorler, np.zeros(len(no)), butce, temsilci="tipik", seed=seed,
                         etiketli_vektorler=etiketli_vektorler, neden=neden)
    elif yontem == "kapsama":
        sira = S.kapsama_sec(no, vektorler, butce, hedef_derece=a.get("kapsama_derece", 20),
                            delta=a.get("delta"), etiketli=etiketli_vektorler if etiketli_vektorler is not None else (), neden=neden)
    else:
        raise ValueError("Bilinmeyen seçim yöntemi.")
    return [adlar[i] for i in sira], {adlar[i]: neden.get(i, {"tur": yontem, "metin": "Tohumlu rastgele seçim.", "deger": {}}) for i in sira}

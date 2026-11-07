"""Deney ve API için özgün seçim puanları; model yüklemez."""
import numpy as np

from backend.servisler.aktif_ogrenme.oncelik import eslestir


def kutu_farki(ilk, ikinci):
    """(xyxy, sınıf) çiftlerinde eşleşmeyen kutu ve IoU kaybı."""
    b1, c1 = ilk
    b2, c2 = ikinci
    n1, n2 = len(b1), len(b2)
    if not n1 + n2:
        return 0.0
    n, iou, _ = eslestir(b1, c1, b2, c2)
    kayip = 1 - float(iou[iou > 0].mean()) if n else 1.0
    return kayip + (n1 + n2 - 2*n) / (n1 + n2 + 1)


def kosinus(a, b):
    payda = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / payda) if payda else 0.0


def dks(adlar, x, referans, puan, butce):
    """En çok hatalı referansların yakınları; aynı aday yalnız bir kez."""
    sirali = sorted((a for a in referans if puan.get(a, 0) > 0), key=lambda a: (-puan[a], a))
    if not sirali:
        sirali = sorted(referans)
        puan = {a: 1.0 for a in sirali}
    kalan, secilen, skor = set(range(len(adlar))), [], {}
    for ad in sirali:
        for i in sorted(kalan, key=lambda j: (-kosinus(x[j], referans[ad]), j)):
            if len(secilen) >= butce:
                break
            # Her referans önce kendi en yakın, henüz alınmamış komşusunu önerir.
            secilen.append(i)
            skor[i] = kosinus(x[i], referans[ad])
            kalan.remove(i)
            break
        if len(secilen) >= butce:
            break
    agirlikli = sum((puan[a] * referans[a] for a in sirali), np.zeros(x.shape[1]))
    secilen += sorted(kalan, key=lambda i: (-kosinus(x[i], agirlikli), i))[:butce-len(secilen)]
    for i in secilen:
        skor.setdefault(i, kosinus(x[i], agirlikli))
    return secilen, skor


def ots(adlar, tahminler, butce):
    puan = {a: kutu_farki(*tahminler[a]) for a in adlar}
    return sorted(range(len(adlar)), key=lambda i: (-puan[adlar[i]], i))[:butce], puan


def oss(adlar, x, sayim, butce):
    """Sıralı karelerde geçişleri, sonra durağan kesit temsilcilerini seçer."""
    puan = [0.0] * len(adlar)
    def grup(ad):
        return ad.rsplit('_', 1)[0] if '_' in ad else ''
    for i in range(1, len(adlar)):
        if grup(adlar[i]) != grup(adlar[i-1]):
            continue
        g = 1 - kosinus(x[i], x[i-1])
        if sayim is None:
            puan[i] = g
        else:
            a, b = sayim.get(adlar[i-1], 0), sayim.get(adlar[i], 0)
            o = abs(a-b) / max(1, a, b)
            puan[i] = .6*g + .4*o
    tepe = [i for i in range(1, len(adlar)) if puan[i] > .2 and
            puan[i] > puan[i-1] and (i+1 == len(adlar) or puan[i] > puan[i+1])]
    secilen = sorted(tepe, key=lambda i: (-puan[i], i))[:butce]
    # Durağan bölümden en çok bir temsilci: kalan bütçe için uzak aralıklara öncelik.
    kalan = set(range(len(adlar))) - set(secilen)
    while len(secilen) < butce and kalan:
        i = max(kalan, key=lambda j: (min((abs(j-k) for k in secilen), default=len(adlar)), puan[j], -j))
        secilen.append(i)
        kalan.remove(i)
    return secilen, {adlar[i]: puan[i] for i in secilen}

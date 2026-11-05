"""YOLO etiket dosyalarının (.txt) yolu ve etiketli kare kümesi. Refactor Adım 4'te app.py'den taşındı."""
import os
import time
from pathlib import Path

from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.utils import ortak as O


def label_path(img_path):
    labels = Path(st.CFG.get("labels") or BASE / "labels")
    return labels / (Path(img_path).stem + ".txt")


def etiketli_kume():
    """Etiket dosyası olan karelerin kök adları (uzantısız).

    v3.6: Sonuç 2 saniye önbellekte tutulur. v3.5'te /api/durum her 2 saniyede bu klasörü yüzlerce kez baştan
    tarıyordu (bir liste kurarken her resim için bir kez) ve bu sırada kilidi tuttuğu için kaydetme ve kare
    geçişi bekliyordu. Program kendisi etiket yazınca etiket_degisti() önbelleği hemen geçersiz kılar; klasöre
    dışarıdan eklenen dosyalar en geç 2 saniyede görülür. Dönen küme değiştirilemez (frozenset)."""
    simdi = time.time()
    labels = st.CFG.get("labels")
    # Önbellek klasöre bağlı (bkz. goruntuler.goruntu_adlari): klasör değişince eski küme dönmez.
    if simdi - st._ETK["zaman"] > 2.0 or st._ETK.get("yol") != labels:
        if not labels:
            st._ETK.update(zaman=simdi, kume=frozenset(), yol=labels)
            return st._ETK["kume"]
        try:
            kume = frozenset(e.name[:-4] for e in os.scandir(labels)
                             if e.name.endswith(".txt") and e.name != "classes.txt" and e.is_file())
        except OSError:
            kume = frozenset()
        if kume != st._ETK["kume"]:
            st._ETK["surum"] += 1
        st._ETK.update(zaman=simdi, kume=kume, yol=labels)
    return st._ETK["kume"]


def etiket_degisti():
    """Program bir etiket dosyası yazdı ya da sildi: sonraki etiketli_kume() klasörü yeniden tarasın."""
    st._ETK["zaman"] = 0.0


def etiket_yaz(resim, satirlar):
    """Karenin YOLO etiket dosyasını (satırlar: "sınıf cx cy w h") yazar ve etiketli_kume() önbelleğini geçersiz kılar.
    Boş dosya da yazılır: "bu görüntüde nesne yok" anlamına gelir. Refactor Adım 6'da save_labels route'undan taşındı."""
    O.metin_yaz(label_path(resim), "\n".join(satirlar) + ("\n" if satirlar else ""))
    etiket_degisti()

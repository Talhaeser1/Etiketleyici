"""Veri setindeki görüntü dosyalarının listesi ve bulunması. Refactor Adım 4'te app.py'den taşındı."""
import os
import time
from pathlib import Path

from flask import abort

from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.utils import ortak as O


def goruntu_adlari():
    """Görüntü klasöründeki resim adları (doğal sıralı). 3 sn önbellekte; önbellek KLASÖRE bağlıdır.

    Eskiden önbellek yalnızca zamana bakıyordu. Arka plan izleyicisi (2 sn'de bir) listeyi eski klasörle
    tazeledikten hemen sonra veri klasörü değişirse, 3 sn boyunca yeni klasör için eski klasörün listesi
    dönüyordu (testlerde arada bir düşen test_veri_klasoru_bosluk_ve_turkce_karakterle_secilir de buydu)."""
    simdi = time.time()
    images = Path(st.CFG.get("images") or BASE / "images")
    onb = st._ONB
    if simdi - onb["zaman"] > 3 or onb.get("yol") != images:
        try:
            adlar = [e.name for e in os.scandir(images)
                     if os.path.splitext(e.name)[1].lower() in O.IMG_EXTS and e.is_file()]
        except OSError:
            adlar = []
        onb.update(adlar=O.dogal_sirala(adlar), zaman=simdi, yol=images)
    return onb["adlar"]


def find_image(name):
    images = st.CFG.get("images")
    if not images:
        abort(404)
    images = Path(images)
    p = images / name
    if p.parent != images or p.suffix.lower() not in O.IMG_EXTS or not p.exists():
        abort(404)
    # Kare adı diskteki dosya adıyla HARFİ HARFİNE aynı olmalı. Windows'ta "A.PNG" ve "a.png" aynı dosyayı açar
    # (kısa 8.3 adlar da öyle); ama sahiplik, test/tampon rolü ve inceleme kayıtları adı düz metin olarak karşılaştırır.
    # Eskiden etiketçi adın harfini değiştirerek bu korumaları atlıyor, başkasının ve test setinin etiketini
    # ezebiliyordu (2026-11-25). Bir karenin tek geçerli adı vardır: klasör listesindeki ad.
    if name not in goruntu_adlari() and not _diskte_tam_adla_var(images, name):
        abort(404)
    return p


def _diskte_tam_adla_var(images, name):
    """Önbellekteki liste bayat olabilir (yeni yüklenen kare 3 sn listede görünmez): klasöre doğrudan bakılır."""
    try:
        return any(e.name == name for e in os.scandir(images))
    except OSError:
        return False

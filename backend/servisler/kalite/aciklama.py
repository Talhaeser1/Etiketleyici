"""Açıklama (XAI) ekranının yardımcıları: kutu boyutu dizini ve bir karenin kutuları.
Refactor Adım 4'te app.py'den taşındı. /api/acikla ve /api/kirpinti route'larının içindeki hesaplama
Adım 6'da buraya çekilecek."""
import time
from pathlib import Path

from backend.cekirdek import durum as st
from backend.cekirdek.config import BOYUT_ORNEK_KARE
from backend.depolama.etiketler import etiketli_kume, label_path
from backend.depolama.goruntuler import find_image, goruntu_adlari
from backend.servisler.aktif_ogrenme.kuyruk import model_etiket_kokleri, oneri_kutulari, rol
from backend.servisler.ayarlar import ayarlar_oku
from backend.utils import ortak as O


def boyut_dizini():
    """Etiketli (kullanıcı onaylı) kutuların sınıf başına boyutları: {"1": [(kare, x1, y1, x2, y2), ...]}.
    'Bu kutu neden taşıt?' açıklamasında boyut kanıtı ve benzer örnekler için. Bir dakika önbellekte tutulur."""
    if time.time() - st._BOYUT["zaman"] < 60:
        return st._BOYUT["dizin"]
    kume = etiketli_kume() - model_etiket_kokleri()
    adlar = [a for a in goruntu_adlari() if Path(a).stem in kume and rol(a) != "test"][-BOYUT_ORNEK_KARE:]
    dizin, boyut_onb = {}, {}
    for a in adlar:
        try:
            W, H = boyut_onb.get("son") or O.goruntu_boyutu(find_image(a))
        except Exception:  # noqa: BLE001
            continue
        boyut_onb["son"] = (W, H)   # aynı videodan gelen kareler aynı boyuttadır
        for c, cx, cy, w, h in O.etiket_oku(label_path(a)):
            dizin.setdefault(str(int(c)), []).append((a, (cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H))
    st._BOYUT.update(zaman=time.time(), dizin=dizin)
    return dizin


def _kare_kutulari(ad, esik):
    """Bir karenin kutuları ve kaynağı: kullanıcının etiketi varsa o (gerçek), yoksa modelin önerisi."""
    kume = etiketli_kume() - model_etiket_kokleri()
    if Path(ad).stem in kume:
        try:
            W, H = O.goruntu_boyutu(find_image(ad))
        except Exception:  # noqa: BLE001
            return [], None
        return [((cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H, int(c), None)
                for c, cx, cy, w, h in O.etiket_oku(label_path(ad))], "etiket"
    t = st.DURUM.get("tahmin")
    veri = O.json_oku(Path(t["dizin"]) / "kareler" / (Path(ad).stem + ".json")) if t else None
    if not veri:
        return [], None
    return [(k[0], k[1], k[2], k[3], int(k[4]), k[5]) for k in oneri_kutulari(veri, ayarlar_oku()) if k[5] >= esik], "model"

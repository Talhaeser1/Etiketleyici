"""
Etiketleyici - sürüm 4.5: model destekli etiketleme + aktif öğrenme

Akış:
  1) Dondurulmuş test seti (son %10 kare) elle etiketlenir. Eğitime hiç girmez, sadece ölçüm içindir.
  2) Tohum kareler (seyrek seçilmiş ~100 kare) elle etiketlenir.
  3) Eşik dolunca model arka planda eğitilir (ayrı süreç; arayüz donmaz).
  4) Model etiketsiz karelere ön etiket koyar; en kararsız kareler önce gösterilir. Kullanıcı düzeltir.
  5) Her "tur büyüklüğü" kadar yeni karede model yeniden eğitilir; test setinde mAP ölçülür, eğri çizilir.
  6) Durma kuralı: art arda N turda mAP artışı eşikten küçükse otomatik eğitim durur.

Çalıştırma:
    python app.py --images "C:/veri/images"
Etiketler (.txt) varsayılan olarak resimlerle AYNI klasörde durur (kare_1.jpg + kare_1.txt).
Tarayıcı: http://127.0.0.1:5000
"""
import argparse
import csv
import io
import json
import shutil
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

from flask import Response, abort, g, jsonify, redirect, request, send_file, send_from_directory

from backend.servisler.aktif_ogrenme import davranis as D
from backend.servisler.ekip import etiketci as E
from backend.servisler.aktif_ogrenme import oncelik as P
from backend.utils import ortak as O
from backend.servisler import tunel as TN
from backend.isciler import takip_onizleme as TP
from backend.servisler.model import model_kutuphane as MK
from backend.servisler.egitim import egitim_gecmisi as EGECMISI
from backend.isciler import video_araclari as VA
from backend.isciler import video_etiket as VET
from backend import create_app
from backend.cekirdek import durum as st
from backend.cekirdek.yetki import CEREZ, CEREZ_OMRU, etiketci_mi
from backend.api.egitim_pipeline import gpu_mesgul, WEB_ISLER
# MIN_ETIKETLI ve sinif_say_liste bu dosyada kullanılmıyor; testler onları app üzerinden yamalar (testler/conftest.py: yama).
from backend.cekirdek.config import AGIRLIK_KLASORU, BASE, GIZLI_ALT_ORAN, MIN_ETIKETLI, RESIM_UZANTILAR, VIDEO_UZANTI
from backend.utils.bbox import _iou
from backend.utils.gpu import _gpu_sayi
from backend.utils.pencere import _dosya_penceresi, _klasor_penceresi
from backend.depolama.calisma import _tur_dizini, arac_dizini, calisma, takip_dizini, ve_dizini, video_dizini
from backend.depolama.etiketler import etiket_degisti, etiketli_kume, label_path
from backend.depolama.goruntuler import find_image, goruntu_adlari
from backend.depolama.siniflar import read_classes, sinif_dosyasi_yaz, sinif_renkleri
from backend.depolama.veri_klasoru import veri_klasoru_kaydet, veri_klasoru_oku
from backend.servisler.ayarlar import (ayar_dogrula, AYAR_TANIM, ayar_yaz_tek, ayarlar_oku, dinamik_varsayilan,
                                       durum_yaz, model_secenekleri)
from backend.servisler.aktif_ogrenme.analiz import _analiz_hesapla, analiz_durumu
from backend.servisler.aktif_ogrenme.emek import davranis_kaydet, emek_kayitlari, emek_ozeti
from backend.servisler.aktif_ogrenme.kuyruk import (kuyruk_gosterim, kuyruk_kur, model_etiket_kokleri, oncelik_agirlik,
                                                    oneri_kutulari, rol, sinif_sayim, tohum_listesi)
from backend.servisler.aktif_ogrenme.model_etiket import (kare_seviyeleri, m_etiketlerini_yenile, model_etiketi_yaz,
                                                          model_etiketlenebilir, seviye_sayimlari)
from backend.servisler.aktif_ogrenme.test_seti import (basarili_turlar, sayimlar, test_onayli, test_seti_kontrol,
                                                       test_seti_kur, test_seti_uygula)
from backend.servisler.etiketleme import etiketci_kare_kontrol, guven_ekle, onizleme
from backend.servisler.veri.ice_aktar import etiket_taramasi
from backend.servisler.video.arac_is import _yasak_yol_mu, arac_kontrol
from backend.servisler.video.etiketle_is import (test_kare_numaralari, ve_ayar_temizle, video_etiket_kontrol,
                                                 video_kareleri_onaysiz)
from backend.servisler.video.takip_is import (_kiyas_satirlari, _video_karesi, takip_ayar_temizle, takip_kontrol,
                                              takip_model_etiketleri, takip_yol)
from backend.servisler.video.video_is import _video_id, video_meta_olustur
from backend.servisler.egitim.tur import egitim_baslangici, egitim_kayitlari, sinif_say_liste, tur_baslat, veri_bolumu
from backend.servisler.model.indirme import _model_indir_calistir, _model_var_mi, DESTEKLENEN_MODELLER
from backend.servisler.model.listeler import model_listesi
from backend.servisler.model.sahi_is import _sahi_calistir
from backend.servisler.ekip.panel import etiket_linki, etiketci_paneli
from backend.servisler.kalite.aciklama import _kare_kutulari, boyut_dizini
from backend.servisler.veri.veri_seti import _veri_goruntuleri_kontrol, veri_seti_yukle

# Flask nesnesi, yetki kapısı ve 404/500 işleyicileri backend.create_app()'te (Adım 5). Route'lar aşağıda.
app = create_app()


# ================================================================ yardımcılar
# ================================================================ ayarlar ve durum
# ================================================================ kuyruk (öneri sırası)
# ================================================================ eğitim işi
# ================================================================ sayfalar
# ================================================================ Eğitim Sonuçları Dashboard (v4.7)


# ================================================================ veri bölümü (v4.2)
# ================================================================ video testi (v4.3)
# ================================================================ dışarıdan model ekle (v4.5)
# ================================================================ videoyu etiketle (v4.4)
# ================================================================ etiketli video takip önizleme (v4.6)
# ================================================================ v4.7: modeller (kendi best.pt'n + mAP)
# ================================================================ v4.7: video araçları (bölme, kareye bölme)
# Etiket klasörüne ve veri setine (images) yazmaz: çıktı yolu oralardaysa reddedilir. CPU ile çalışır.


# ================================================================ v4.7: takip önizleme, kıyaslanan kareler


# ================================================================ tur raporu (v4.2)
# ================================================================ açıklanabilirlik (v4.2)
# ================================================================ etiketçi uçları (v4.0)


# ================================================================ kılavuz ve analiz (v3.6)
# ---------------------------------------------------------------- sınıf yönetimi
# ================================================================ resim yükleme


# ================================================================ başlatma


def main():
    ap = argparse.ArgumentParser(description="Model destekli YOLO etiketleyici (sürüm 4.5)")
    ap.add_argument("--images", help="Görüntülerin bulunduğu klasör (verilmezse web arayüzünden seçilir)")
    ap.add_argument("--labels", help="Etiket klasörü (varsayılan: resimlerle aynı klasör)")
    ap.add_argument("--classes", help="Sınıf listesi dosyası (varsayılan: etiket klasöründeki classes.txt)")
    ap.add_argument("--calisma", help="Modellerin ve tahminlerin tutulacağı klasör (varsayılan: <labels>_calisma)")
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--device", help="Örn. 0 (ekran kartı) veya cpu. Boş = otomatik")
    ap.add_argument("--kullanici", help="Davranış kaydındaki kullanıcı adı (varsayılan: bilgisayardaki oturum adı)")
    ap.add_argument("--theme", choices=["default", "glass", "neo", "cyber", "material"], default="default",
                    help="Arayüz teması (varsayılan: default)")
    ap.add_argument("--tunel", action="store_true",
                    help="Arkadaşların internetten bağlanabilsin diye Cloudflare hızlı tüneli aç (cloudflared gerekir)")
    ap.add_argument("--public-url", help="Ayrı çalışan kalıcı Cloudflare tünelinin HTTPS adresi (davet linklerinde kullanılır)")
    ap.add_argument("--sam", help=argparse.SUPPRESS)   # eski komutlar bozulmasın diye kabul edilir
    ap.add_argument("--crop", help=argparse.SUPPRESS)
    a = ap.parse_args()

    if a.public_url:
        from urllib.parse import urlsplit
        u = urlsplit(a.public_url)
        if a.tunel or u.scheme != "https" or not u.hostname or u.path not in ("", "/") or u.query or u.fragment:
            ap.error("--public-url tam bir HTTPS alan adı olmalı ve --tunel ile birlikte kullanılamaz.")
        st.CFG["public_url"] = a.public_url.rstrip("/")

    st.CFG["port"] = a.port
    st.CFG["theme"] = a.theme or "default"
    if a.images:
        veri_seti_yukle(a.images, a.labels, a.classes, a.calisma, a.device, a.kullanici, mesgul=gpu_mesgul)
        # PAKET 1: komut satırıyla başlatılan seçim de kaydedilir; program yeniden
        # açılınca aynı veri klasörü --images olmadan otomatik yüklenir.
        veri_klasoru_kaydet(st.CFG["images"], st.CFG["labels"])
    else:
        kayitli = veri_klasoru_oku()
        if kayitli and Path(kayitli["images"]).is_dir():
            try:
                veri_seti_yukle(kayitli["images"], kayitli["labels"], mesgul=gpu_mesgul)
                print(f"[Bilgi] Kayıtlı veri klasörü yüklendi: {st.CFG['images']}")
            except Exception as e:  # noqa: BLE001
                print(f"[Uyarı] Kayıtlı veri klasörü açılamadı ({e}); web arayüzünden yeniden seçilecek.")
        else:
            print("[Bilgi] --images verilmedi; veri seti web arayüzünden seçilecek.")
    if a.sam or a.crop:
        print("[Bilgi] SAM kaldırıldı; --sam ve --crop yok sayılıyor.")
    if a.tunel:
        TN.baslat(BASE, a.port)
    print(f"Kod klasörü: {BASE}  (video/takip sürümü {VET.KOD_SURUMU})")
    print(f"\nTarayıcıda aç: http://127.0.0.1:{a.port}\n")
    app.run(host="127.0.0.1", port=a.port, debug=False, threaded=True)


# ================================================================ Paket 3: desteklenen YOLO modelleri (Model Yönetimi)
# ================================================================ sağlık kontrolü (404/500 işleyicileri backend/__init__.py'de)
# ================================================================ Dataset sağlık analizi (salt okunur)
if __name__ == "__main__":
    main()

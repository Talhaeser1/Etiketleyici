"""
Etiketleyici - sürüm 4.5: model destekli etiketleme + aktif öğrenme

Akış:
  1) Dondurulmuş test seti (son %10 kare) elle etiketlenir. Eğitime hiç girmez, sadece ölçüm içindir.
  2) Tohum kareler (seyrek seçilmiş ~100 kare) elle etiketlenir.
  3) Eşik dolunca model arka planda eğitilir (ayrı süreç; arayüz donmaz).
  4) Model etiketsiz karelere ön etiket koyar; en kararsız kareler önce gösterilir. Kullanıcı düzeltir.
  5) Her "tur büyüklüğü" kadar yeni karede model yeniden eğitilir; test setinde mAP ölçülür, eğri çizilir.
  6) Durma kuralı: art arda N turda mAP artışı eşikten küçükse otomatik eğitim durur.

Çalıştırma (proje kökünden):
    python run.py --images "C:/veri/images"
    (python app.py ... da aynı şekilde çalışır; app.py bu dosyayı çağırır.)
Etiketler (.txt) varsayılan olarak resimlerle AYNI klasörde durur (kare_1.jpg + kare_1.txt).
Tarayıcı: http://127.0.0.1:5000
"""
# Refactor Adım 6: app.py'deki main() (argparse) buraya taşındı; seçenekler ve davranış aynı.
import argparse
from pathlib import Path

from backend import create_app
from backend.api.egitim_pipeline import gpu_mesgul
from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.depolama.veri_klasoru import veri_klasoru_kaydet, veri_klasoru_oku
from backend.isciler import video_etiket as VET
from backend.servisler import tunel as TN
from backend.servisler.veri.veri_seti import veri_seti_yukle

# Flask uygulaması (blueprint'ler, yetki kapısı, 404/500): backend.create_app(). app.py de bu nesneyi dışa verir.
app = create_app()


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


if __name__ == "__main__":
    main()

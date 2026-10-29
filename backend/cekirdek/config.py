"""Sabit yollar ve sabit sayılar (refactor Adım 2'de app.py'den aynen taşındı). Hiçbir proje modülünü import etmez."""
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]   # proje kökü (backend/cekirdek/config.py'nin 3 üst klasörü)
AGIRLIK_KLASORU = BASE / "weights"           # hazır model ağırlıkları (yolo11n.pt vb.); Git'e alınmaz

KUYRUK_SURUM = 2   # öncelik hesabının sürümü; eskiyle kurulmuş kuyruk açılışta yeniden kurulur
MIN_ETIKETLI = 10
MODELLER = ["yolo11n.pt", "yolo11s.pt", "yolo11m.pt", "yolov8n.pt", "yolov8s.pt", "yolov8m.pt"]
ONIZLEME_KALITE = 80
ONIZLEME_KENAR = 640        # uzun kenar en çok bu kadar piksel
GIZLI_ALT_ORAN = 0.5   # "gizli aday" = güveni eşiğin yarısı ile eşik arasında; daha düşükler çoğunlukla gürültüdür
VIDEO_UZANTI = {".mp4", ".mov", ".avi", ".mkv", ".m4v", ".webm", ".mts", ".wmv"}
BOYUT_ORNEK_KARE = 600        # boyut dağılımı için en çok bu kadar etiketli kare okunur
RESIM_UZANTILAR = {".jpg", ".jpeg", ".png", ".webp"}
VERI_KLASORU_DOSYASI = BASE / "veri_klasoru.json"
VERI_UZANTILAR = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}

# Alt süreç (eğitim, video) beklenmedik kapanınca dönüş kodunun açıklaması. Refactor Adım 4'te app.py'den taşındı.
COKME_KODLARI = {0xC0000005: "erişim ihlali", 0xC0000409: "yığın bozulması", 0xC00000FD: "yığın taşması",
                 0xC0000374: "bellek yığını bozulması", 0xC000001D: "geçersiz işlemci komutu",
                 -11: "bellek erişim hatası (SIGSEGV)", -6: "işlem durduruldu (SIGABRT)"}   # son ikisi Linux/Mac

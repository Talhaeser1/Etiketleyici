"""Etiketleyici'yi başlatır. Asıl giriş noktası run.py; bu dosya geriye uyumluluk için duruyor:
    python app.py --images "C:/veri/images"   ==   python run.py --images "C:/veri/images"
Seçenekler aynıdır (--images, --labels, --classes, --calisma, --port, --device, --kullanici, --theme, --tunel,
--public-url). `app` da dışa verilir: `import app` ile app.app kullanan araçlar ve testler çalışmaya devam eder;
import edilince sunucu başlamaz (yalnızca doğrudan çalıştırılınca)."""
from run import app, main  # noqa: F401

if __name__ == "__main__":
    main()

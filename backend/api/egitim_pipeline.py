"""Web eğitim pipeline'ı ve YOLO dataset uçları (WebIsler, 6 URL) ile ekran kartı meşguliyet bağlaması (gpu_mesgul).
Refactor Adım 6'da app.py'den taşındı (Tuzak 3). url_prefix yok: adresler aynı. Bu uçlar yönetici uçlarıdır;
ETIKETCI_UCLARI'nda yoktur (karar 8)."""
from flask import Blueprint

from backend.cekirdek import durum as st
from backend.depolama.siniflar import read_classes  # noqa: F401 — WebIslerBaglami globals() üzerinden okur
from backend.servisler.egitim.web_egitim import WebIsler
from backend.utils import gpu as G

bp = Blueprint("egitim_pipeline", __name__)


def gpu_mesgul():
    """Ekran kartını kullanan bir iş var mı? (utils.gpu.gpu_mesgul'u bu sunucunun işleriyle çağırır.)
    Bağlama burada çünkü WEB_ISLER burada kurulur. Route'lar, izleyici (veri_seti_yukle(..., mesgul=gpu_mesgul)) ve
    WebIsler kullanır. Döner: işin adı ya da None."""
    if any(s.calisiyor() for s in st.DENEY.values()):
        return "Aktif öğrenme deneyi"
    web = globals().get("WEB_ISLER")
    return G.gpu_mesgul(web.active if web else None, st.IS, st.ANALIZ, st.VIDEO, st.VE)


class WebIslerBaglami:
    """WebIsler'a verilen açık bağlam (Tuzak 3). WebIsler eskiden app.py'nin bütün globals()'ını alıyordu; kullandığı
    adlar yalnızca bunlar (web_egitim.py'de self.c[...]): CFG, KILIT (cekirdek.durum'dan) ve read_classes, gpu_mesgul
    (bu modülden). Ad her okunduğunda çözülür: testler st.CFG'yi ve yama() ile fonksiyonları değiştirebilir."""
    DURUM_ADLARI = ("CFG", "KILIT")
    FONKSIYON_ADLARI = ("read_classes", "gpu_mesgul")

    def __getitem__(self, ad):
        if ad in self.DURUM_ADLARI:
            return getattr(st, ad)
        if ad in self.FONKSIYON_ADLARI:
            return globals()[ad]
        raise KeyError(ad)


# Uçları bu blueprint'e kaydeder: /api/yolo_dataset_olustur, /api/egitim_pipeline ve ikisinin /durum, /iptal'i.
WEB_ISLER = WebIsler(bp, WebIslerBaglami())

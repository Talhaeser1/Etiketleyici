"""Web sunucusunun paylaşılan bütün global durumu (refactor Adım 2'de app.py'den aynen taşındı).
KURAL: `from backend.cekirdek import durum as st` ve `st.CFG`, `st.DURUM` ... ASLA `from ...durum import DURUM`.
İşçiler (ayrı süreç) bu modülü import etmez: sunucunun belleğini görmezler."""
import threading

from backend.cekirdek.config import BASE

# Veri kümesi seçilmeden açılış desteklenir. veri_seti_yukle() gerçek
# yollarla bu güvenli başlangıç değerlerinin üstüne yazar.
CFG = {"images": None, "labels": None, "classes": None, "etiketci": None,
       "calisma": BASE / "calisma", "configured": False, "theme": "default"}
KILIT = threading.RLock()
DURUM = {}
DENEY = {}  # çalışma kökü -> DeneyIsleri; GPU kilidi arka plan izleyicisinde de görünür
ROL = {"test": set(), "tampon": set()}
IS = {"proc": None, "tur": None, "log": None, "baslangic": 0.0, "iptal_zamani": None}
ANALIZ = {"proc": None, "tur": None, "log": None, "baslangic": 0.0, "hata": None}   # Kılavuz için test tahmini işi
VIDEO = {"proc": None, "id": None, "log": None, "baslangic": 0.0}                   # video testi işi (v4.3)
VE = {"proc": None, "id": None, "log": None, "baslangic": 0.0, "okunan": 0, "tasinan": 0}   # videoyu etiketle işi (v4.4)
ARAC = {"proc": None, "id": None, "log": None}
# SAHI analizi arka planda çalışır (v5.7). Eskiden bütün klasör tek bir istek içinde işleniyordu; istek
# dakikalarca açık kaldığı için arayüz donmuş görünüyordu ve ilerleme/iptal yoktu.
SAHI_IS = {"calisiyor": False, "i": 0, "n": 0, "ad": None, "iptal": False, "sonuc": None, "hata": None, "baslangic": 0.0,
           "kutular": None}   # v5.15: önizleme açıksa görüntü bazında kutular (durum yanıtına konmaz)
SAHI_KILIT = threading.Lock()
MODEL_INDIRME = {}   # id -> {"durum": "indiriliyor" | "hazir" | "hata", "mesaj": str}
MODEL_INDIRME_KILIT = threading.Lock()
IZLEYICI_BASLATILDI = {"v": False}
_XML_HATALI = set()

# ---- önbellekler
_ETK = {"zaman": 0.0, "kume": frozenset(), "surum": 0}   # etiket dosyası önbelleği (v3.6: donma düzeltmesi)
_MEO = {"anahtar": None, "sonuc": []}                    # model_etiketlenebilir önbelleği
_EMEK = {"anahtar": None, "sonuc": None}                  # emek özeti önbelleği
_SINIF = {"surum": -1, "sayim": {}}                        # etiketli kutuların sınıf histogramı (Faz 2)
_GOSTERIM = {"anahtar": None, "sonuc": {}}                 # kare başına yıldız ve sebep önbelleği
_ANALIZ_ONB = {}                                           # /api/analiz sonuç önbelleği
_ONB = {"zaman": 0.0, "adlar": []}
_TARAMA = {"zaman": 0.0, "sonuc": None}
_DETAY = {"anahtar": None, "sonuc": {}}
_GIZLI = {"anahtar": None, "sonuc": {}}
_EGITIM_ONB = {"yol": None, "zaman": 0, "liste": []}
_BOYUT = {"zaman": 0.0, "dizin": {}}
_EKIP = {"anahtar": None, "sonuc": {}}

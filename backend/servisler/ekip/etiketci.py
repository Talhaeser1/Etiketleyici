"""
Etiketçi modu: arkadaşların yalnızca etiketler, eğitimi yönetici yapar.

Roller
  yönetici : programı çalıştıran kişi. Yalnızca kendi bilgisayarından (127.0.0.1, vekil başlığı olmadan)
             gelen istekler yönetici sayılır. Tünelden gelen istekler hiçbir zaman yönetici olamaz,
             çünkü Cloudflare her isteğe Cf-Connecting-Ip başlığını ekler.
  etiketçi : kişiye özel gizli anahtarla gelen kişi. Yalnızca kare görür, etiket kaydeder.
             Eğitim, ayar, test seti ve dışa aktarma uçları ona kapalıdır (sunucu reddeder).

Kare ayırma
  Bir etiketçi bir kareyi açınca o kare ona ayrılır (REZERVASYON_SN, varsayılan 10 dakika).
  Aynı anda başka biri o kareyi açamaz. Etiketçi başka kareye geçerse ya da kaydederse ayrılık kalkar.

Sahiplik
  Her etiket dosyasını son kimin kaydettiği tutulur. Etiketçinin kareleri listede "Z" rozetiyle görünür.

Tutarlılık (inter-annotator agreement)
  Karelerin IKILI_ORAN kadarı (varsayılan %5, kare adından belirlenir: herkes için aynı kareler) iki kişiye
  verilir. İkinci kişi birincinin kutularını GÖRMEDEN çizer (kör etiketleme; görürse onları kopyalar ve ölçüm
  anlamsızlaşır). İkinci etiket asıl etiketin yerine geçmez, ayrı saklanır ve karşılaştırılır.
  Kaynak: Artstein ve Poesio, Inter-Coder Agreement for Computational Linguistics, 2008 (genel fikir);
  algılamada kutu eşleştirmesiyle F1 ve ortalama IoU kullanılır.
"""
import json
import hashlib
import re
import secrets
import threading
import time
import zlib
from pathlib import Path

REZERVASYON_SN = 600          # açılan kare bu kadar süre o kişiye ayrılır
IKILI_ORAN = 5                # karelerin yüzde kaçı tutarlılık için iki kişiye verilir
UYUM_IOU = 0.5                # iki kişinin kutusu bu IoU ile örtüşürse "aynı nesne" sayılır
YONETICI = "yonetici"
VEKIL_BASLIKLARI = ("Cf-Connecting-Ip", "Cf-Ray", "X-Forwarded-For", "Forwarded", "X-Real-Ip")


def _sade(ad):
    """Linkte görünecek kısa ad: 'Ahmet Yılmaz' -> 'ahmet-yilmaz'."""
    tablo = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    s = re.sub(r"[^a-z0-9]+", "-", ad.translate(tablo).lower()).strip("-")
    return s[:20] or "etiketci"


def ikili_mi(kare, oran=IKILI_ORAN):
    """Kare tutarlılık için iki kişiye verilecek mi? Kare adından belirlenir; her açılışta aynı sonuç."""
    return zlib.crc32(kare.encode("utf-8")) % 100 < oran


class Depo:
    """Etiketçiler, sahiplik ve tutarlılık kayıtları: <calisma>/etiketci.json. Ayırmalar bellekte tutulur
    (program kapanınca hepsi zaten serbest kalmalıdır)."""

    def __init__(self, yol, tutarlilik_klasoru):
        self.yol = Path(yol)
        self.tklasor = Path(tutarlilik_klasoru)
        self.kilit = threading.RLock()
        self.rez = {}   # kare -> (anahtar, bitiş zamanı)
        self.veri = {"etiketciler": {}, "sahip": {}, "inceleme": {}}
        try:
            v = json.loads(self.yol.read_text(encoding="utf-8"))
            self.veri["etiketciler"] = v.get("etiketciler", {}) or {}
            self.veri["sahip"] = v.get("sahip", {}) or {}
            self.veri["inceleme"] = v.get("inceleme", {}) or {}
        except (OSError, ValueError):
            pass

    # ---------------------------------------------------------------- kayıt
    def _kaydet(self):
        gecici = self.yol.with_suffix(".tmp")
        gecici.write_text(json.dumps(self.veri, ensure_ascii=False, indent=1), encoding="utf-8")
        gecici.replace(self.yol)

    # ---------------------------------------------------------------- etiketçiler
    def ekle(self, ad, yetki="inceleme"):
        ad = (ad or "").strip()[:40]
        if not ad:
            raise ValueError("İsim boş olamaz.")
        if yetki not in ("inceleme", "dogrudan"):
            raise ValueError("Geçersiz kayıt yetkisi.")
        with self.kilit:
            if any(e["ad"].lower() == ad.lower() for e in self.veri["etiketciler"].values()):
                raise ValueError(f"'{ad}' adında bir etiketçi zaten var.")
            anahtar = f"{_sade(ad)}-{secrets.token_urlsafe(9)}"
            self.veri["etiketciler"][anahtar] = {"ad": ad, "yetki": yetki, "aktif": True, "olusturma": round(time.time()),
                                                 "son_gorulme": None}
            self._kaydet()
        return anahtar

    def aktiflik(self, anahtar, aktif):
        with self.kilit:
            e = self.veri["etiketciler"].get(anahtar)
            if not e:
                raise KeyError(anahtar)
            e["aktif"] = bool(aktif)
            if not aktif:
                self.birak(anahtar)
            self._kaydet()

    def yetki(self, anahtar):
        """Eski davetlerin kayıt davranışı korunur."""
        return self.veri["etiketciler"].get(anahtar, {}).get("yetki", "dogrudan")

    def inceleme_yolu(self, kare):
        """Güvenli dosya adı, görüntünün tam adı üzerinden türetilir."""
        return self.yol.parent / "inceleme" / (hashlib.sha256(kare.encode("utf-8")).hexdigest() + ".txt")

    def inceleme_yaz(self, kare, kim, metin, temel=None):
        with self.kilit:
            eski = self.veri["inceleme"].get(kare)
            if eski and eski["kim"] != kim:
                raise ValueError("Bu kare bir başka arkadaşın inceleme sırasında.")
            yol = self.inceleme_yolu(kare)
            yol.parent.mkdir(parents=True, exist_ok=True)
            gecici = yol.with_suffix(".tmp")
            gecici.write_text(metin, encoding="utf-8")
            gecici.replace(yol)
            self.veri["inceleme"][kare] = {"kim": kim, "zaman": round(time.time()),
                                          "temel": eski.get("temel") if eski else temel}
            self._kaydet()

    def inceleme_sil(self, kare):
        with self.kilit:
            self.veri["inceleme"].pop(kare, None)
            self._kaydet()
            self.inceleme_yolu(kare).unlink(missing_ok=True)

    def bul(self, anahtar):
        """Geçerli ve erişimi açık etiketçi; yoksa None."""
        e = self.veri["etiketciler"].get(anahtar or "")
        return e if e and e.get("aktif") else None

    def ad(self, kim):
        if kim == YONETICI:
            return "Yönetici"
        e = self.veri["etiketciler"].get(kim)
        return e["ad"] if e else "?"

    def gorundu(self, anahtar):
        e = self.veri["etiketciler"].get(anahtar)
        if e:
            e["son_gorulme"] = round(time.time())   # diske her istekte yazılmaz; sahiplik kaydıyla birlikte yazılır

    # ---------------------------------------------------------------- kare ayırma
    def _temizle(self):
        simdi = time.time()
        for k in [k for k, (_, bitis) in self.rez.items() if bitis < simdi]:
            del self.rez[k]

    def rezerve(self, kare, kim):
        """Kareyi kim'e ayırır. Başkasında ise (False, onun anahtarı) döner. Aynı kişinin önceki ayırması
        kalkar: bir kişi aynı anda tek kare tutar."""
        with self.kilit:
            self._temizle()
            sahibi = self.rez.get(kare)
            if sahibi and sahibi[0] != kim:
                return False, sahibi[0]
            for k in [k for k, (a, _) in self.rez.items() if a == kim and k != kare]:
                del self.rez[k]
            self.rez[kare] = (kim, time.time() + REZERVASYON_SN)
            return True, kim

    def kimde(self, kare):
        """Kare şu an kimde (anahtar, kalan saniye) ya da None."""
        with self.kilit:
            self._temizle()
            r = self.rez.get(kare)
            return (r[0], int(r[1] - time.time())) if r else None

    def birak(self, kim, kare=None):
        with self.kilit:
            for k in [k for k, (a, _) in self.rez.items() if a == kim and (kare is None or k == kare)]:
                del self.rez[k]

    def baskasinda(self, kim):
        """kim dışındaki kişilere ayrılmış kareler."""
        with self.kilit:
            self._temizle()
            return {k for k, (a, _) in self.rez.items() if a != kim}

    # ---------------------------------------------------------------- sahiplik
    def sahip(self, kare):
        s = self.veri["sahip"].get(kare)
        return s["kim"] if s else None

    def sahip_yaz(self, kare, kim):
        with self.kilit:
            self.veri["sahip"][kare] = {"kim": kim, "zaman": round(time.time())}
            self._kaydet()

    def sahip_sil(self, kare):
        with self.kilit:
            if self.veri["sahip"].pop(kare, None) is not None:
                self._kaydet()

    # ---------------------------------------------------------------- tutarlılık
    def _tyol(self, kare):
        return self.tklasor / (Path(kare).stem + ".json")

    def ikinci(self, kare):
        """Bu karenin ikinci (kör) etiketi: {"kim", "kutular", "zaman"} ya da None."""
        try:
            return json.loads(self._tyol(kare).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def ikinciler(self):
        """{kare kök adı: ikinci etiketi veren}: klasör bir kez taranır, değişmedikçe yeniden okunmaz.
        v4.1'de ziyaretçi listesi her karede ayrı dosya açıyordu; tünelden bağlanınca yavaşlıyordu."""
        try:
            imza = self.tklasor.stat().st_mtime_ns
        except OSError:
            return {}
        if getattr(self, "_iki_imza", None) == imza:
            return self._iki
        sonuc = {}
        for p in self.tklasor.glob("*.json"):
            try:
                sonuc[p.stem] = json.loads(p.read_text(encoding="utf-8")).get("kim")
            except (OSError, ValueError):
                continue
        self._iki, self._iki_imza = sonuc, imza
        return sonuc

    def ikinci_kim(self, kare):
        return self.ikinciler().get(Path(kare).stem)

    def ikinci_bekliyor(self, kare, kim):
        """kim için bu kare kör ikinci etiket mi bekliyor? (ikili kare, başkası etiketlemiş, ikinci yok)"""
        s = self.sahip(kare)
        return ikili_mi(kare) and s is not None and s != kim and self.ikinci_kim(kare) is None

    def ikinci_yaz(self, kare, kim, kutular):
        self.tklasor.mkdir(parents=True, exist_ok=True)
        gecici = self._tyol(kare).with_suffix(".tmp")
        gecici.write_text(json.dumps({"kare": kare, "kim": kim, "kutular": kutular, "zaman": round(time.time())},
                                     ensure_ascii=False), encoding="utf-8")
        gecici.replace(self._tyol(kare))

    def tutarlilik(self, asil_oku):
        """Bütün ikili kareler için uyum raporu. asil_oku(kare) -> asıl etiketin kutuları [{cls,cx,cy,w,h}]."""
        if not self.tklasor.exists():
            return {"kare": 0, "ortalama": None, "ciftler": []}
        ciftler = {}
        sonuclar = []
        for p in sorted(self.tklasor.glob("*.json")):
            try:
                v = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            kare = v.get("kare")
            birinci = self.sahip(kare)
            if not kare or not birinci:
                continue
            u = uyum(asil_oku(kare), v.get("kutular", []))
            sonuclar.append(u["f1"])
            cift = tuple(sorted((self.ad(birinci), self.ad(v["kim"]))))
            ciftler.setdefault(cift, []).append(u)
        rapor = [{"kisiler": list(c), "kare": len(us), "f1": round(sum(x["f1"] for x in us) / len(us), 3),
                  "iou": round(sum(x["iou"] for x in us if x["iou"] is not None) /
                               max(1, sum(1 for x in us if x["iou"] is not None)), 3)}
                 for c, us in ciftler.items()]
        rapor.sort(key=lambda r: r["f1"])
        return {"kare": len(sonuclar), "ortalama": round(sum(sonuclar) / len(sonuclar), 3) if sonuclar else None,
                "ciftler": rapor}


# -------------------------------------------------------------------- iki kişinin kutularını karşılaştırma
def _xyxy(k):
    return (k["cx"] - k["w"] / 2, k["cy"] - k["h"] / 2, k["cx"] + k["w"] / 2, k["cy"] + k["h"] / 2)


def _iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    kes = ix * iy
    birlesim = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - kes
    return kes / birlesim if birlesim > 0 else 0.0


def uyum(k1, k2, esik=UYUM_IOU):
    """İki kişinin aynı karedeki kutuları ne kadar uyuşuyor?
    f1 : aynı sınıftan, IoU >= eşik ile eşleşen kutuların F1'i (1 = ikisi aynı nesneleri aynı sınıfla buldu)
    iou: eşleşen kutuların ortalama IoU'su (kutu kenarları ne kadar aynı yere çizilmiş)
    İkisi de boşsa tam uyum sayılır (ikisi de 'nesne yok' dedi)."""
    if not k1 and not k2:
        return {"f1": 1.0, "iou": None, "n1": 0, "n2": 0}
    a = [(_xyxy(k), int(k["cls"])) for k in k1]
    b = [(_xyxy(k), int(k["cls"])) for k in k2]
    ciftler = sorted(((_iou(x[0], y[0]), i, j) for i, x in enumerate(a) for j, y in enumerate(b) if x[1] == y[1]),
                     reverse=True)
    ka, kb, ious = set(), set(), []
    for v, i, j in ciftler:
        if v < esik:
            break
        if i not in ka and j not in kb:
            ka.add(i)
            kb.add(j)
            ious.append(v)
    eslesen = len(ious)
    f1 = 2 * eslesen / (len(a) + len(b)) if (a or b) else 1.0
    return {"f1": round(f1, 4), "iou": round(sum(ious) / len(ious), 4) if ious else None, "n1": len(a), "n2": len(b)}


# -------------------------------------------------------------------- istek kimliği
def yerel_mi(istek):
    """Yönetici yalnızca bu bilgisayardan, vekil (tünel) başlığı olmadan gelen istektir."""
    if istek.remote_addr not in ("127.0.0.1", "::1"):
        return False
    return not any(b in istek.headers for b in VEKIL_BASLIKLARI)


def https_mi(istek):
    return (istek.headers.get("X-Forwarded-Proto") == "https" or "https" in istek.headers.get("Cf-Visitor", "")
            or istek.scheme == "https")

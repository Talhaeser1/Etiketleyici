"""
Öncelik puanı (Priority Score) ve kullanıcıya gösterim.

Neden ayrı modül: v3.6'da öncelik tek satırda hesaplanıyordu (0,7 x kararsızlık + 0,3 x titreme) ve yeni bir
bileşen eklemek için o satırı değiştirmek gerekiyordu. Burada her bileşen bağımsız bir fonksiyondur ve bir
kayda (registry) eklenir; yeni bileşen eklemek bir fonksiyon yazıp @bilesen ile işaretlemekten ibarettir.

Mimari (performans kuralı: tek çıkarım geçişi):
  1) EĞİTİM İŞÇİSİ (egitim.py) tahmin sırasında, aynı çıkarım çıktısından her kare için HAM ÖLÇÜLERİ hesaplar
     ve ozet.json'a yazar: kararsızlık, entropi, titreme, kopya, yoğunluk, küçük nesne oranı, sınıf sayımı.
  2) SUNUCU (app.py) bu ham ölçüleri ağırlıklarla birleştirip sıralamayı yapar. Ağırlık değişince yeniden
     çıkarım gerekmez; birleştirme kare başına mikrosaniyeler sürer.

Literatür: aktif öğrenmede seçim ölçütü tek başına belirsizlik değil, belirsizlik + çeşitlilik +
temsil gücü birleşimidir (Settles, Active Learning Literature Survey, 2009; Sener ve Savarese, Core-Set,
ICLR 2018; Ash vd., BADGE, ICLR 2020). Sınıf dengesi terimi, az görülen sınıfa ağırlık verme fikrinin
(Lin vd., Focal Loss, ICCV 2017) veri seçimi seviyesindeki karşılığıdır.

Kullanıcıya sayı gösterilmez (Modül 6): puan yıldıza ve doğal dilde sebebe çevrilir.
"""
import json


def ikili_entropi(skorlar):
    import numpy as np
    p = np.clip(np.asarray(skorlar, dtype=float), 1e-6, 1-1e-6)
    return -(p*np.log2(p) + (1-p)*np.log2(1-p))


def zorluk_katsayisi(d, alfa=.3, beta=.2):
    import math
    return 1 + alfa*beta*math.log1p(math.expm1(1/alfa)*max(0, min(1, float(d))))


def dcus_puani(skorlar, siniflar, w=None, en_fazla_kutu=100):
    import numpy as np
    s, c = np.asarray(skorlar), np.asarray(siniflar)
    idx = np.argsort(-s, kind="stable")[:en_fazla_kutu]
    w = w or {}
    return float(sum(h * w.get(str(int(c[i])), w.get(int(c[i]), 1.2))
                     for i, h in zip(idx, ikili_entropi(s[idx]))))

# ------------------------------------------------------------------ bileşen kaydı
BILESENLER = {}   # ad -> tanım
SIRA = []         # kayıt sırası (gösterim sırası)


def bilesen(ad, baslik, varsayilan, *, guven=False, aktif=True, faz=2, neden=None, kaynak=None):
    """Bir öncelik bileşenini kaydeder.

    ad         : config anahtarı (oncelik.<ad>)
    baslik     : arayüzde/raporda görünen kısa ad
    varsayilan : varsayılan ağırlık (0 = kayıtlı ama kapalı; sonraki fazlarda açılacak)
    guven      : True ise bu bileşen "model ne kadar emin" sorusuna girer (yıldızları belirler).
                 Sınıf dengesi gibi bileşenler önceliği etkiler ama modelin güveniyle ilgili değildir.
    aktif      : False ise hiç hesaplanmaz (sonraki fazların yer tutucuları)
    faz        : hangi fazda devreye girdiği (rapor ve arayüz için)
    neden      : (deger, k, b) -> kullanıcıya gösterilecek doğal dil sebebi ya da None
    kaynak     : literatür notu
    Fonksiyon imzası: f(k, b) -> 0..1 arası değer ya da None (veri yok; ağırlık yeniden dağıtılır)
      k = karenin ham ölçüleri (ozet.json kaydı), b = bağlam (sınıf sayımı, sınıf listesi, ayarlar)
    """
    def sar(f):
        BILESENLER[ad] = {"ad": ad, "baslik": baslik, "varsayilan": float(varsayilan), "guven": guven,
                          "aktif": aktif, "faz": faz, "fn": f, "neden": neden, "kaynak": kaynak,
                          "aciklama": (f.__doc__ or "").strip()}
        SIRA.append(ad)
        return f
    return sar


def _d(k, alan):
    """Ham ölçü; kare kaydında yoksa None (eski sürümle eğitilmiş turlar için geriye dönük uyumluluk)."""
    v = k.get(alan)
    return None if v is None else float(v)


@bilesen("zorluk_entropi", "Kararsız kutuların toplamı yüksek", 0.0, guven=True, faz=4)
def _zorluk_entropi(k, b):
    """PPAL toplamının gösterim ölçeği; varsayılan öncelik puanını değiştirmez."""
    import math
    return None if "U" not in k else -math.expm1(-float(k["U"])/10)


# ------------------------------------------------------------------ Faz 2 bileşenleri
@bilesen("belirsizlik", "Model kararsız", 0.24, guven=True,
         neden=lambda v, k, b: "Model bu karedeki bazı kutularda kararsız (güveni %50 civarında)." if v >= 0.45 else None,
         kaynak="Lewis ve Gale, SIGIR 1994 (uncertainty sampling)")
def _belirsizlik(k, b):
    """Kutu güvenlerinden kararsızlık: u = 1 - |2p - 1|, en kararsız 3 kutunun ortalaması.
    v3.9 (Faz 4): p artık ham YOLO güveni değil, kalibre edilmiş güvendir (kalibrasyon.py). Ham güven aşırı
    güvenli olduğu için gerçekte kararsız kutular 'emin' görünüyordu."""
    return _d(k, "u")


@bilesen("entropi", "Kararsız kutu çok", 0.04, guven=True,
         neden=lambda v, k, b: "Karedeki kutuların çoğunda güven düşük." if v >= 0.5 else None,
         kaynak="Shannon entropisi; Settles 2009")
def _entropi(k, b):
    """Önerilen kutuların ikili entropisinin ortalaması: H(p) = -(p log2 p + (1-p) log2 (1-p)).
    Kararsızlıktan farkı: tek bir kararsız kutuya değil, karenin geneline bakar."""
    return _d(k, "e")


@bilesen("titreme", "Komşu karelerle tutarsız", 0.09, guven=True,
         neden=lambda v, k, b: "Bir nesne komşu karelerde görünüyor ama burada görünmüyor (ya da tersi)." if v >= 0.3 else None,
         kaynak="Zolfaghari Bengar vd., Temporal Coherence for Active Learning in Videos, ICCVW 2019")
def _titreme(k, b):
    """Ardışık karelerde var-yok-var / yok-var-yok olayları. Videoya özgü, bedava ikinci görüş:
    zamana yayılmış bir topluluk gibi çalışır (Deep Ensemble'ın ucuz yerine geçeni)."""
    return _d(k, "t")


@bilesen("kopya", "Kutular çakışıyor", 0.04, guven=True,
         neden=lambda v, k, b: "Aynı nesneye birden çok kutu konmuş olabilir; kutular çakışıyor." if v >= 0.2 else None,
         kaynak="Bodla vd., Soft-NMS, ICCV 2017")
def _kopya(k, b):
    """Kararsız çakışma oranı: aynı sınıftan, IoU'su 0,3 ile 0,8 arasında olan kutu çifti oranı.
    Bu aralık 'ne açık kopya ne ayrı nesne' bölgesidir; model orada karar veremiyor demektir."""
    return _d(k, "kopya")


@bilesen("yogunluk", "Yoğun görüntü", 0.02,
         neden=lambda v, k, b: f"Kalabalık kare: {k.get('n', 0)} nesne önerildi, gözden kaçırmak kolay." if v >= 0.5 else None,
         kaynak="Kalabalık sahneler etiket hatasının en sık kaynağıdır (data-centric AI)")
def _yogunluk(k, b):
    """Nesne yoğunluğu (doygunlaşan sayım). Yoğun kareler hem model için zor hem de insan için hatalıdır;
    ayrıca tek karede çok kutu demek, etiket başına maliyetin düşmesi demektir."""
    return _d(k, "yogunluk")


@bilesen("kucuk_nesne", "Çok küçük nesneler", 0.03,
         neden=lambda v, k, b: "Karedeki nesnelerin çoğu çok küçük; kutu kenarları kolay kayar." if v >= 0.5 else None,
         kaynak="Akyon vd., SAHI, ICIP 2022 (küçük nesne zorluğu)")
def _kucuk_nesne(k, b):
    """Küçük nesne oranı (kenar uzunluğu ~32 pikselin altı). Küçük nesnelerde hem model zorlanır hem de
    kutu kenarı tutturmak zordur; bu kareler mAP50-95'i en çok etkileyenlerdir."""
    return _d(k, "kucuk")


@bilesen("sinif_dengesi", "Az etiketlenen sınıf", 0.14,
         kaynak="Ters frekans ağırlığı; Lin vd., Focal Loss, ICCV 2017 fikrinin veri seçimi karşılığı")
def _sinif_dengesi(k, b):
    """Karede az etiketlenmiş bir sınıf varsa puanı yükseltir. Ağırlık: w_c = (en_az + 1) / (N_c + 1),
    N_c = o sınıfın etiketli verideki kutu sayısı. Hiç etiketlenmemiş sınıf w = 1 alır.
    Karenin puanı, içerdiği sınıfların en yüksek w değeridir."""
    sayim = k.get("sinif") or {}
    if not sayim:
        return None
    N = b.get("sinif_sayim") or {}
    if not N:
        return None
    en_az = min(N.values()) if N else 0
    return max((en_az + 1) / (N.get(str(c), 0) + 1) for c in sayim)


def _sinif_dengesi_neden(v, k, b):
    sayim, N = k.get("sinif") or {}, b.get("sinif_sayim") or {}
    if v < 0.5 or not sayim or not N:
        return None
    c = max(sayim, key=lambda c: 1.0 / (N.get(str(c), 0) + 1))
    return f"Az etiketlenmiş sınıf var: {b['siniflar'][int(c)] if int(c) < len(b.get('siniflar', [])) else c}."


BILESENLER["sinif_dengesi"]["neden"] = _sinif_dengesi_neden


@bilesen("sinif_cesitliligi", "Birden çok sınıf", 0.02,
         neden=lambda v, k, b: "Karede birden çok sınıf var; tek karede daha çok bilgi kazanılır." if v >= 0.9 else None,
         kaynak="Çeşitlilik tabanlı seçim; Sener ve Savarese, Core-Set, ICLR 2018")
def _sinif_cesitliligi(k, b):
    """Karedeki farklı sınıf sayısı (normalize). Birden çok sınıf içeren kare, aynı emekle daha çok
    bilgi verir ve sınıflar arası karışıklığı (confusion) ortaya çıkarır."""
    sayim, C = k.get("sinif") or {}, len(b.get("siniflar") or [])
    if not sayim or C < 2:
        return None
    return (len(sayim) - 1) / (C - 1)


# ------------------------------------------------------------------ sonraki fazların yer tutucuları
# Kayıtlı ama kapalı (ağırlık 0). Faz geldiğinde ham ölçü eklenip varsayılan ağırlık verilecek.
@bilesen("pseudo_kalite", "Model kendi etiketine güvenmiyor", 0.09, guven=True, faz=3,
         neden=lambda v, k, b: "Modelin kendi önerilerine güveni düşük: kutuların kalitesi şüpheli." if v >= 0.45 else None,
         kaynak="Sohn vd., STAC, 2020 (pseudo label filtreleme)")
def _pseudo_kalite(k, b):
    """Pseudo label kalitesinin tersi (1 - PQ). PQ, modelin kendi önerisine güvenidir: güven, önceki modelle
    uyuşma, kutu kararlılığı, çakışma ve boyut makullüğünden hesaplanır (bkz. kutu_pq)."""
    v = _d(k, "pq")
    return None if v is None else 1.0 - v


@bilesen("ogretmen_ogrenci", "İki model anlaşamıyor", 0.13, guven=True, faz=3,
         neden=lambda v, k, b: "Bu karede son model ile bir önceki model farklı şeyler görüyor." if v >= 0.3 else None,
         kaynak="Lakshminarayanan vd., Deep Ensembles, NeurIPS 2017 (iki modelli ucuz sürümü); "
                "Tarvainen ve Valpola, Mean Teachers, NeurIPS 2017")
def _ogretmen_ogrenci(k, b):
    """Son model (öğrenci) ile bir önceki turun modeli (öğretmen) arasındaki anlaşmazlık.
    Ek çıkarım yoktur: önceki turun tahminleri zaten diskte durur, iki liste karşılaştırılır.
    Deep Ensemble'ın ucuz yerine geçeni; iki model aynı kareyi farklı görüyorsa model o bölgede kararsızdır."""
    return _d(k, "ts")


@bilesen("oynaklik", "Her eğitimde değişiyor", 0.04, guven=True, faz=3,
         neden=lambda v, k, b: "Bu karedeki tahminler her eğitimde değişiyor; model bir türlü karar veremiyor." if v >= 0.4 else None,
         kaynak="Self Check: turlar arasında tahmin kararlılığı")
def _oynaklik(k, b):
    """Self Check: aynı karenin tahmini turdan tura ne kadar değişiyor. Anlaşmazlığın turlar boyunca üstel
    hareketli ortalaması (oynak = 0,5 x eski + 0,5 x bu turun anlaşmazlığı). Tek turda değil, uzun vadede
    kararsız kalan kareleri yakalar."""
    return _d(k, "oynak")


# ------------------------------------------------------------------ Faz 4: tam belirsizlik puanının kalan bileşenleri
@bilesen("sinif_belirsizligi", "Sınıf karışıyor", 0.05, guven=True, faz=4,
         neden=lambda v, k, b: "Model bazı nesnelerin sınıfından emin değil (insan mı taşıt mı?)." if v >= 0.2 else None,
         kaynak="Sınıf karışıklığı; Kendall ve Gal, NeurIPS 2017 (belirsizlik türleri)")
def _sinif_belirsizligi(k, b):
    """Class ambiguity: aynı yere farklı sınıftan iki kutu konmuş (IoU >= 0,5) ya da önceki model aynı nesneye
    başka sınıf demiş. İkisinin büyüğü alınır. Sınıf başına NMS farklı sınıfları birbirinden silmediği için
    bu durum gözden kaçmaz; burada açıkça ölçülür."""
    return _d(k, "sinif_bel")


@bilesen("konum_belirsizligi", "Nesneler kesik ya da örtülü", 0.04, guven=True, faz=4,
         neden=lambda v, k, b: "Bazı nesneler resmin kenarında kesilmiş ya da başka nesnelerin arkasında kalmış." if v >= 0.3 else None,
         kaynak="Spatial ambiguity; Kendall ve Gal, NeurIPS 2017 (aleatorik belirsizlik)")
def _konum_belirsizligi(k, b):
    """Spatial ambiguity: kutuların resmin kenarına değme (kesik nesne) ya da büyük bir kutunun içinde kalma
    (örtülü nesne) oranı. Bu kutuların sınırı doğası gereği belirsizdir; etiket hatası en çok burada olur."""
    return _d(k, "konum")


@bilesen("kutu_kararliligi", "Kutu kenarları oynuyor", 0.03, guven=True, faz=4,
         neden=lambda v, k, b: "Kutuların kenarları önceki modele göre kaymış; sınırlar tam oturmamış." if v >= 0.25 else None,
         kaynak="Bounding box stability; Choi vd., ICCV 2021'den esinlenme; burada önceki modele göre kutu kayması")
def _kutu_kararliligi(k, b):
    """Bounding box stability: önceki modelle eşleşen kutuların IoU'sunun tümleyeni (1 - ortalama IoU).
    Model nesneyi buluyor ama kenarı her turda başka yere koyuyorsa kutu sınırı belirsizdir (mAP50-95'i düşürür)."""
    return _d(k, "kk")


@bilesen("goruntu_cesitliligi", "Yeni görünen kare", 0.0, aktif=False, faz=5,
         kaynak="Sener ve Savarese, Core-Set, ICLR 2018")
def _goruntu_cesitliligi(k, b):
    """Faz 5: karenin daha önce etiketlenenlere benzemezliği (hafif gömme ile)."""
    return _d(k, "cesit")


@bilesen("kullanici_duzeltme", "Burada çok düzeltme yapıyorsun", 0.0, aktif=False, faz=6)
def _kullanici_duzeltme(k, b):
    """Faz 6: kullanıcının benzer karelerde geçmişte yaptığı düzeltme sıklığı."""
    return _d(k, "kd")


@bilesen("zor_ornek", "Model burada hep hata yapıyor", 0.0, aktif=False, faz=6,
         kaynak="Shrivastava vd., OHEM, CVPR 2016")
def _zor_ornek(k, b):
    """Faz 6: modelin tur tur aynı karede hata yapması (hard example)."""
    return _d(k, "zor")


# ------------------------------------------------------------------ ağırlıklar
def varsayilan_agirliklar():
    return {ad: BILESENLER[ad]["varsayilan"] for ad in SIRA if BILESENLER[ad]["aktif"]}


def agirlik_oku(yol):
    """Ağırlıklar çalışma klasöründeki oncelik.json dosyasından okunur (config; magic number yok).
    Döner: (ağırlıklar, kullanıcının elle belirlediği bileşen adları). İkincisi, eski ayarlarla çakışmayı
    çözmek için gerekir: kullanıcı yeni ağırlığı elle verdiyse eski ayar onu ezmez."""
    a = varsayilan_agirliklar()
    try:
        kayitli = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return a, set()
    acik = set()
    for k, v in (kayitli or {}).items():
        if k in BILESENLER and BILESENLER[k]["aktif"]:
            try:
                a[k] = max(0.0, min(1.0, float(v)))
                acik.add(k)
            except (TypeError, ValueError):
                pass
    return a, acik


def agirlik_yaz(yol, agirlik):
    yol.write_text(json.dumps(agirlik, ensure_ascii=False, indent=1), encoding="utf-8")


# v3.6'daki iki ayarın varsayılanları; kullanıcı bunları değiştirdiyse yeni bileşene taşınır.
ESKI_U, ESKI_T = 0.7, 0.3


def eski_ayarla_uyumlu(agirlik, ayar, acik=()):
    """Geriye dönük uyumluluk: v3.6'daki 'agirlik_u' ve 'agirlik_t' ayarları hâlâ çalışsın.
    Öncelik sırası: (1) kullanıcının bileşen ağırlığı olarak elle verdiği değer, (2) Ayarlar'da eski
    varsayılandan farklı bırakılmış eski ayar, (3) bu modüldeki varsayılan. 'titreme' kapalıysa her
    durumda 0 olur."""
    a = dict(agirlik)
    if "belirsizlik" not in acik and ayar.get("agirlik_u") not in (None, ESKI_U):
        a["belirsizlik"] = float(ayar["agirlik_u"])
    if "titreme" not in acik and ayar.get("agirlik_t") not in (None, ESKI_T):
        a["titreme"] = float(ayar["agirlik_t"])
    if not ayar.get("titreme", True):
        a["titreme"] = 0.0
    return a


# ------------------------------------------------------------------ hesap
def hesapla(k, b, agirlik):
    """Bir kare için öncelik puanı, belirsizlik puanı ve bileşen katkıları.

    Belirsizlik puanı (Uncertainty Score, Modül 2) = 'guven=True' bileşenlerin ağırlıklı ortalaması:
    kalibre güven, entropi, öğretmen-öğrenci, pseudo label kalitesi, konum, kopya, kutu kararlılığı, sınıf
    belirsizliği, titreme, oynaklık. Öncelik puanı = belirsizlik puanı + sınıf dengesi, çeşitlilik, yoğunluk
    gibi 'neyi etiketlemek daha faydalı' bileşenleri. Hiçbir bileşen ham YOLO güvenini kullanmaz (v3.9).

    Döner: {"oncelik": 0..1, "emin_degil": 0..1, "katki": {ad: katkı}, "deger": {ad: ham değer}}
    Veri olmayan bileşen (eski turlar, kapalı bileşen) hesaba girmez; kalan ağırlıklar normalize edilir,
    böylece puan her zaman 0-1 aralığında ve turlar arasında karşılaştırılabilir kalır.
    """
    deger, katki = {}, {}
    toplam = guven_toplam = 0.0
    puan = guven_puan = 0.0
    for ad in SIRA:
        t = BILESENLER[ad]
        w = float(agirlik.get(ad, 0.0))
        if not t["aktif"] or w <= 0:
            continue
        try:
            v = t["fn"](k, b)
        except Exception:  # noqa: BLE001  - bir bileşenin hatası sıralamayı durdurmasın
            v = None
        if v is None:
            continue
        v = max(0.0, min(1.0, float(v)))
        deger[ad] = v
        katki[ad] = w * v
        toplam += w
        puan += w * v
        if t["guven"]:
            guven_toplam += w
            guven_puan += w * v
    if toplam > 0:
        for ad in katki:
            katki[ad] /= toplam
    belirsizlik = guven_puan / guven_toplam if guven_toplam else 0.0
    return {"oncelik": puan / toplam if toplam else 0.0, "belirsizlik_puani": belirsizlik,
            "emin_degil": belirsizlik, "katki": katki, "deger": deger}


# ------------------------------------------------------------------ kullanıcıya gösterim (Modül 6)
# Yıldız = modelin ne kadar emin olduğu (5 = çok emin). Sayı gösterilmez.
YILDIZ = [
    (0.12, 5, "Model çok emin.", "Muhtemelen kontrol gerekmiyor."),
    (0.28, 4, "Model büyük oranda emin.", "Kısa kontrol önerilir."),
    (0.45, 3, "Model orta seviyede emin.", "Bazı kutular kontrol edilmeli."),
    (0.65, 2, "Model kararsız.", "Öncelikli kontrol önerilir."),
    (1.01, 1, "Model bu görüntüden emin değil.", "İlk önce bunu inceleyin."),
]


def yildiz(emin_degil):
    for esik, n, baslik, oneri in YILDIZ:
        if emin_degil < esik:
            return n, baslik, oneri
    return YILDIZ[-1][1:]


def nedenler(sonuc, k, b, en_fazla=3, esik=0.03):
    """Puanı en çok yükselten bileşenlerin doğal dil açıklamaları. 'Emin değil' tek başına yetmez (Modül 6):
    her kare için neden gösterildiği yazıyla söylenir. Sebepler katkıya göre sıralanır; eşik düşük tutulur,
    çünkü ağırlığı küçük ama değeri yüksek bir bileşen (örn. çakışan kutular) kullanıcı için önemli olabilir."""
    sirali = sorted(sonuc["katki"].items(), key=lambda x: -x[1])
    out = []
    for ad, pay in sirali:
        if pay < esik or len(out) >= en_fazla:
            break
        f = BILESENLER[ad].get("neden")
        metin = f(sonuc["deger"][ad], k, b) if f else None
        if metin:
            out.append(metin)
    return out


def gosterim(k, b, agirlik, deger=False):
    """Bir karenin kullanıcıya gösterilecek hali: yıldız, tek cümlelik özet, sebepler, pseudo label seviyesi."""
    s = hesapla(k, b, agirlik)
    n, baslik, oneri = yildiz(s["emin_degil"])
    neden = nedenler(s, k, b)
    if not neden:
        neden = ["Belirgin bir sorun görünmüyor; sıradan bir kare."] if n >= 4 else \
                ["Model bu karede ortalamanın altında emin."]
    sev = k.get("seviye")
    # kodlar: sebebi olan BÜTÜN bileşenler (gösterilen ilk üç sebeple sınırlı değil); listedeki filtreler bunu kullanır
    kodlar = [ad for ad, v in s["deger"].items()
              if BILESENLER[ad].get("neden") and BILESENLER[ad]["neden"](v, k, b)]
    cikti = {"oncelik": round(s["oncelik"], 4), "yildiz": n, "baslik": baslik, "oneri": oneri, "nedenler": neden,
             "kodlar": kodlar}
    if sev:
        cikti.update(seviye=sev, seviye_adi=SEVIYE_ADI[sev], seviye_oneri=SEVIYE_ONERI[sev])
    if deger:
        cikti["_deger"] = s["deger"]   # filtre üyeliği için; istemciye gönderilmeden önce çıkarılır
    return cikti


# ------------------------------------------------------------------ "model neden önerdi" filtreleri (v4.2)
FILTRE_GRUPLARI = {
    "kararsiz": ("belirsizlik", "entropi", "pseudo_kalite"),
    "tutarsiz": ("titreme", "oynaklik"),
    "celiski": ("ogretmen_ogrenci",),
    "kutu": ("kopya", "sinif_belirsizligi", "konum_belirsizligi", "kutu_kararliligi"),
    "az_sinif": ("sinif_dengesi",),
}
FILTRE_UST_DILIM = 0.20   # her filtre, o sorunu EN ÇOK taşıyan karelerin %20'sini gösterir


def filtre_uyelikleri(kayitlar):
    """Her kare hangi filtrelere girer? kayitlar: {kare: (bileşen değerleri, sebep kodları, öncelik)}.

    v4.1'de bir kare, sebep eşiğini aşınca filtreye giriyordu; gerçek veride neredeyse her kare her eşiği aşıyordu
    (ör. 759 karenin 758'i 'komşu karelerle tutarsız'), filtre ayırt etmiyordu. Artık:
      - şart: sebebin kendisi (mutlak eşik) ve değerin sıfırdan büyük olması,
      - üst sınır: bütün karelerin en çok %20'si; aday daha çoksa değeri en yüksek olanlar alınır, eşit değerlerde
        öncelik puanı yüksek olan önce gelir (sınıf dengesi gibi bileşenlerde birçok kare aynı değeri taşır).
    Sorun azsa (ör. karelerin %5'i) hepsi gösterilir; sorun yaygınsa yalnızca en ağır olanlar."""
    import math

    sonuc = {a: [] for a in kayitlar}
    if not kayitlar:
        return sonuc
    sinir = max(1, math.ceil(FILTRE_UST_DILIM * len(kayitlar)))
    for grup, bilesenler in FILTRE_GRUPLARI.items():
        aday = []
        for a, kayit in kayitlar.items():
            d, kodlar = kayit[0], kayit[1]
            oncelik = kayit[2] if len(kayit) > 2 else 0.0
            v = max((d.get(x, 0.0) for x in bilesenler), default=0.0)
            if v > 0 and any(x in kodlar for x in bilesenler):
                aday.append((v, oncelik, a))
        aday.sort(key=lambda x: (-x[0], -x[1], x[2]))
        for _, _, a in aday[:sinir]:
            sonuc[a].append(grup)
    return sonuc

# ------------------------------------------------------------------ ham ölçüler (eğitim işçisi kullanır)
KENAR_PAYI = 2.0   # piksel: kutu resmin kenarına bu kadar yakınsa "kesik nesne" sayılır


def ham_olculer(kutular, skorlar, siniflar, W, H, conf, kucuk_esik=32.0, yogun_doyum=25.0):
    """Tek çıkarım çıktısından karenin ham ölçüleri. Burada ağırlık YOKTUR; birleştirme sunucuda yapılır.
    kutular: [n,4] x1y1x2y2 (piksel), skorlar: [n], siniflar: [n]. conf: ön etiket eşiği."""
    import numpy as np

    b = np.asarray(kutular, dtype=np.float64).reshape(-1, 4)
    s = np.asarray(skorlar, dtype=np.float64)
    c = np.asarray(siniflar, dtype=np.int64)
    gorunen = s >= conf
    bg, sg, cg = b[gorunen], s[gorunen], c[gorunen]
    n = int(len(bg))
    olcu = {"n": n, "sinif": {}, "e": 0.0, "kopya": 0.0, "yogunluk": 0.0, "kucuk": 0.0, "konum": 0.0, "sinif_bel": 0.0}
    for k in np.unique(cg):
        olcu["sinif"][str(int(k))] = int((cg == k).sum())
    if n == 0:
        return olcu
    p = np.clip(sg, 1e-6, 1 - 1e-6)
    olcu["e"] = float(np.mean(ikili_entropi(p)))
    olcu["yogunluk"] = float(min(1.0, n / yogun_doyum))
    kenar = np.sqrt(np.clip(bg[:, 2] - bg[:, 0], 0, None) * np.clip(bg[:, 3] - bg[:, 1], 0, None))
    olcu["kucuk"] = float(np.mean(kenar < kucuk_esik))
    # Konum belirsizliği: resmin kenarına değen (kesik) kutular; aşağıda örtülü olanlar da eklenir.
    kesik = (bg[:, 0] <= KENAR_PAYI) | (bg[:, 1] <= KENAR_PAYI) | (bg[:, 2] >= W - KENAR_PAYI) | (bg[:, 3] >= H - KENAR_PAYI)
    ortulu = np.zeros(n, dtype=bool)
    if n > 1:
        from backend.utils import ortak as O

        iou = O.iou_matrisi(bg, bg)
        np.fill_diagonal(iou, 0.0)
        ayni = cg[:, None] == cg[None, :]
        kararsiz = ayni & (iou >= 0.3) & (iou < 0.8)   # ne açık kopya ne ayrı nesne: modelin karar veremediği bölge
        olcu["kopya"] = float(np.mean(kararsiz.any(axis=1)))
        # Sınıf belirsizliği: aynı yerde farklı sınıftan kutu (IoU >= 0,5)
        olcu["sinif_bel"] = float(np.mean(((~ayni) & (iou >= 0.5)).any(axis=1)))
        # Örtülü: kutunun alanının yarısından fazlası daha büyük bir kutunun içinde
        alan = np.clip(bg[:, 2] - bg[:, 0], 0, None) * np.clip(bg[:, 3] - bg[:, 1], 0, None)
        kes = (np.clip(np.minimum(bg[:, None, 2], bg[None, :, 2]) - np.maximum(bg[:, None, 0], bg[None, :, 0]), 0, None)
               * np.clip(np.minimum(bg[:, None, 3], bg[None, :, 3]) - np.maximum(bg[:, None, 1], bg[None, :, 1]), 0, None))
        np.fill_diagonal(kes, 0.0)
        buyuk = alan[None, :] > alan[:, None]
        ortulu = ((kes / np.maximum(alan[:, None], 1e-9) >= 0.5) & buyuk).any(axis=1)
    olcu["konum"] = float(np.mean(kesik | ortulu))
    return olcu


# ------------------------------------------------------------------ Faz 3: pseudo label kalitesi
# Modül 3: her pseudo label bir kalite puanı alır; düşük kalite eğitime girmez, yüksek kalite otomatik kabul
# edilebilir. Bileşenler ve ağırlıkları (config: oncelik.json içindeki "pq" bölümü değil, burada sabit tutulur
# çünkü bunlar kutu seviyesindedir ve arayüzde ayarlanması kullanıcıyı yorar).
PQ_AGIRLIK = {"guven": 0.40, "ogretmen": 0.25, "kararlilik": 0.15, "cakisma": 0.10, "boyut": 0.10}
PQ_YUKSEK, PQ_DUSUK = 0.80, 0.55        # seviye sınırları (ayarlardan değiştirilebilir)
SEVIYE_ADI = {1: "AI çok emin", 2: "AI orta emin", 3: "AI emin değil"}
SEVIYE_ONERI = {
    1: "Kutular büyük olasılıkla doğru; istersen hızlıca onayla.",
    2: "Kısa bir kontrol yeterli: birkaç kutuya bak.",
    3: "Dikkatli bak: model kendi etiketine güvenmiyor.",
}


def kutu_pq(guven, conf_esik, ogretmen=None, kararlilik=None, cakisma=False, boyut_orani=None):
    """Tek bir pseudo label (kutu) için kalite puanı, 0-1.

    guven        : modelin kutu güveni (Faz 4'te kalibre edilmiş güven gelecek)
    conf_esik    : ön etiket eşiği; bunun altındaki kutular zaten gösterilmez
    ogretmen     : önceki turun modeli bu kutuyu buldu mu (True/False), bilinmiyorsa None
    kararlilik   : eşleşen öğretmen kutusuyla IoU (kutu kenarı ne kadar oturmuş), bilinmiyorsa None
    cakisma      : bu kutu başka bir kutuyla kararsız biçimde çakışıyor mu (kopya şüphesi)
    boyut_orani  : kutunun kenar uzunluğu / o sınıfın etiketli verideki ortanca kenarı, bilinmiyorsa None

    Veri olmayan bileşenin ağırlığı kalanlara dağıtılır (öğretmen yoksa ilk turda da çalışır)."""
    pay = topl = 0.0

    def ekle(ad, deger):
        nonlocal pay, topl
        if deger is None:
            return
        w = PQ_AGIRLIK[ad]
        pay += w * max(0.0, min(1.0, deger))
        topl += w

    ekle("guven", (guven - conf_esik) / max(1e-6, 1.0 - conf_esik))
    ekle("ogretmen", None if ogretmen is None else (1.0 if ogretmen else 0.0))
    ekle("kararlilik", None if kararlilik is None else kararlilik)
    ekle("cakisma", 0.0 if cakisma else 1.0)
    if boyut_orani is not None and boyut_orani > 0:
        import math

        ekle("boyut", 1.0 / (1.0 + abs(math.log2(boyut_orani)) / 2.0))
    return pay / topl if topl else 0.5


def kare_pq(kutu_puanlari):
    """Karenin pseudo label kalitesi: ortalama ile 'zayıf ucun' ortalaması.

    Tek kötü kutu olan kare 'çok emin' sayılmamalı. Ama kalabalık karelerde (ör. 150 kutu) sınırda duran tek
    bir kutu bütün kareyi aşağı çekmemeli; yoksa yoğun kareler hiçbir zaman 'çok emin' olamaz. Bu yüzden
    zayıf uç, az kutuda en kötü kutu, çok kutuda alttan %10'luk dilimdir.
    Kutu yoksa 0,6 döner: model 'burada nesne yok' diyor; bu ne çok güvenilir ne de şüpheli bir iddiadır."""
    if not kutu_puanlari:
        return 0.6
    s = sorted(kutu_puanlari)
    zayif = s[0] if len(s) <= 3 else s[max(0, int(0.1 * len(s)) - 1)]
    return 0.5 * (sum(s) / len(s)) + 0.5 * zayif


def seviye(pq, yuksek=PQ_YUKSEK, dusuk=PQ_DUSUK):
    """Modül 3'ün üç seviyesi: 1 = AI çok emin, 2 = AI orta emin, 3 = AI emin değil."""
    if pq is None:
        return 2
    return 1 if pq >= yuksek else (3 if pq < dusuk else 2)


def eslestir(b1, c1, b2, c2, esik=0.5):
    """İki kutu listesini sınıf ve IoU ile eşler (açgözlü, en yüksek IoU önce).
    Döner: (eşleşme sayısı, b1 için eşleşme IoU'ları [eşleşmeyene 0], b2'de eşleşen var mı maskesi)."""
    import numpy as np

    from backend.utils import ortak as O

    b1 = np.asarray(b1, dtype=np.float64).reshape(-1, 4)
    b2 = np.asarray(b2, dtype=np.float64).reshape(-1, 4)
    c1 = np.asarray(c1, dtype=np.int64)
    c2 = np.asarray(c2, dtype=np.int64)
    iou1 = np.zeros(len(b1))
    kullanildi = np.zeros(len(b2), dtype=bool)
    if len(b1) == 0 or len(b2) == 0:
        return 0, iou1, kullanildi
    M = O.iou_matrisi(b1, b2)
    M[c1[:, None] != c2[None, :]] = 0.0
    n = 0
    for i, j in sorted(zip(*np.nonzero(M >= esik)), key=lambda ij: -M[ij[0], ij[1]]):
        if iou1[i] == 0 and not kullanildi[j]:
            iou1[i] = M[i, j]
            kullanildi[j] = True
            n += 1
    return n, iou1, kullanildi


def eslesme_ciftleri(b1, b2, esik=0.5):
    """Sınıfa bakmadan, konuma göre eşleşen kutu çiftleri [(i, j, iou), ...] (açgözlü, en yüksek IoU önce).
    Öğretmen ile öğrencinin aynı nesneye farklı sınıf deyip demediğini bulmak için kullanılır."""
    import numpy as np

    from backend.utils import ortak as O

    b1 = np.asarray(b1, dtype=np.float64).reshape(-1, 4)
    b2 = np.asarray(b2, dtype=np.float64).reshape(-1, 4)
    if len(b1) == 0 or len(b2) == 0:
        return []
    M = O.iou_matrisi(b1, b2)
    a_k, b_k, cift = set(), set(), []
    for i, j in sorted(zip(*np.nonzero(M >= esik)), key=lambda ij: -M[ij[0], ij[1]]):
        if i not in a_k and j not in b_k:
            a_k.add(i); b_k.add(j); cift.append((int(i), int(j), float(M[i, j])))
    return cift


def anlasmazlik(n_eslesen, n1, n2):
    """İki modelin anlaşmazlığı (Dice benzeri): 0 = tamamen aynı, 1 = hiç ortak kutu yok.
    İkisi de boşsa 0 (ikisi de 'nesne yok' diyor, anlaşıyorlar)."""
    if n1 + n2 == 0:
        return 0.0
    return 1.0 - 2.0 * n_eslesen / (n1 + n2)

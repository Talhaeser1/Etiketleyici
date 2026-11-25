"""Etiketleme ekranı uçları: bilgi, resim, etiket okuma/kaydetme, öneri sırası, durum, açıklama, kırpıntı, resim yükleme.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import json
import time
from pathlib import Path

from flask import Blueprint, Response, abort, current_app, g, jsonify, request, send_file

from backend.api.egitim_pipeline import gpu_mesgul
from backend.cekirdek import durum as st
from backend.servisler.aktif_ogrenme.model_etiket import tahmin_model_durumu
from backend.cekirdek.config import AGIRLIK_KLASORU, BASE, GIZLI_ALT_ORAN, RESIM_UZANTILAR
from backend.cekirdek.yetki import etiketci_mi
from backend.depolama.calisma import calisma
from backend.depolama.etiketler import etiket_yaz, etiketli_kume, label_path
from backend.depolama.goruntuler import (sinif_dosyasiyla_cakisir, etiket_koku, etiketi_ortak_kokler, etiketi_ortak_mi, find_image,
                                         goruntu_adlari)
from backend.depolama.siniflar import read_classes, sinif_renkleri
from backend.servisler.aktif_ogrenme.analiz import analiz_durumu
from backend.servisler.aktif_ogrenme.emek import davranis_kaydet, emek_ozeti
from backend.servisler.aktif_ogrenme.kuyruk import kuyruk_gosterim, oneri_kutulari, rol, tohum_listesi
from backend.servisler.aktif_ogrenme.model_etiket import seviye_sayimlari
from backend.servisler.aktif_ogrenme.test_seti import basarili_turlar, sayimlar, test_onayli, test_seti_kontrol
from backend.servisler.ayarlar import ayarlar_oku, durum_yaz, model_secenekleri
from backend.servisler.egitim import egitim_gecmisi as EGECMISI
from backend.servisler.egitim.tur import egitim_baslangici, egitim_kayitlari, veri_bolumu
from backend.servisler.ekip import etiketci as E
from backend.servisler.ekip.panel import etiketci_paneli
from backend.servisler.etiketleme import etiketci_kare_kontrol, guven_ekle, onizleme
from backend.servisler.kalite.aciklama import IsiMesgul, aciklama_hesapla, isi_haritasi_hesapla, kirpinti_jpeg
from backend.servisler.veri.ice_aktar import etiket_taramasi
from backend.utils import ortak as O

bp = Blueprint("etiketleme", __name__)


@bp.get("/api/info")
def info():
    """Kare listesi. Etiketçiye yalnızca onun etiketleyebileceği kareler gönderilir: test ve tampon kareleri,
    başkasında açık olan kareler ve başkasının etiketlediği kareler listede hiç yer almaz. Tutarlılık için
    ikinci kişiyi bekleyen kareler ona 'etiketsiz' görünür (kör etiketleme)."""
    k = getattr(g, "kim", {"rol": "yonetici", "ad": "", "anahtar": None})
    if not st.CFG.get("configured") or not st.CFG.get("etiketci"):
        return jsonify(configured=False, classes=read_classes(), images=[],
                       kim={"rol": k["rol"], "ad": k["ad"]}, bekle=None, theme=st.CFG.get("theme", "default"))
    depo = st.CFG["etiketci"]
    with st.KILIT:
        kume = etiketli_kume()
        mset = set(st.DURUM.get("model_etiket", []))
        test_hazir = test_onayli()
        baskasinda = depo.baskasinda(k["anahtar"]) if k["rol"] == "etiketci" else set()
        ortak = etiketi_ortak_kokler() if k["rol"] == "etiketci" else frozenset()
        imgs = []
        for ad in goruntu_adlari():
            lab = Path(ad).stem in kume
            bekleyen = depo.veri["inceleme"].get(ad)
            r = rol(ad)
            sahip = depo.sahip(ad) if lab else None
            kayit = {"name": ad, "labeled": lab, "count": 0, "rol": r, "model": ad in mset}
            if k["rol"] == "etiketci":
                if r != "havuz" or ad in baskasinda or not test_hazir or etiket_koku(ad) in ortak:
                    continue   # etiketi başka resimle ortak kare etiketçiye açılmaz (bkz. etiketci_kare_kontrol)
                if bekleyen:
                    if bekleyen["kim"] != k["anahtar"]:
                        continue
                    kayit.update(labeled=True, model=False, inceleme=True)
                if lab and ad not in mset and sahip != k["anahtar"]:
                    if depo.ikinci_bekliyor(ad, k["anahtar"]):
                        kayit.update(labeled=False, ikili=True)   # kör ikinci etiket: asıl kutular gösterilmez
                    elif depo.ikinci_kim(ad) == k["anahtar"]:
                        kayit.update(labeled=True, ikili=True)    # ikinci etiketi bu kişi vermiş
                    else:
                        continue
            if kayit["labeled"] and not kayit.get("ikili"):
                try:
                    kayit["count"] = sum(1 for l in label_path(ad).read_text(encoding="utf-8").splitlines() if l.strip())
                except OSError:
                    pass
            if sahip and sahip != E.YONETICI:
                kayit["z"] = depo.ad(sahip)       # ziyaretçinin (etiketçinin) etiketlediği kare: "Z" rozeti
            imgs.append(kayit)
    bekle = k["rol"] == "etiketci" and not test_hazir
    return jsonify(classes=read_classes(), renkler=sinif_renkleri(), images=imgs, kim={"rol": k["rol"], "ad": k["ad"]},
                   bekle="Yönetici henüz test setini onaylamadı. Biraz sonra sayfayı yenile." if bekle else None,
                   theme=st.CFG.get("theme", "default"))


@bp.get("/api/image/<path:name>")
def image(name):
    p = find_image(name)
    if request.args.get("orijinal") == "1":
        return send_file(p, max_age=3600)
    # Herkese 640px önizleme (q80 JPEG, disk önbellekli, ETag'lı): tünelden bağlanan ziyaretçi 4K ham
    # dosya yerine ~60 KB indirir. Kutular YOLO biçiminde (0-1 arası) tutulduğu için kayıtlı etiketler
    # çözünürlükten etkilenmez; piksel uzayındaki model önerileri istemcide gw/gh ile ölçeklenir.
    yol, etag = onizleme(p)
    if etag is None:
        return send_file(p, max_age=3600)
    if request.headers.get("If-None-Match") == f'"{etag}"':
        return "", 304
    yanit = send_file(yol, max_age=86400, mimetype="image/jpeg")
    yanit.headers["ETag"] = f'"{etag}"'
    return yanit


@bp.get("/api/labels/<path:name>")
def get_labels(name):
    p = find_image(name)
    lp = label_path(p)
    k = g.kim
    depo = st.CFG["etiketci"]
    ikili = False
    if k["rol"] == "etiketci":
        hata, ikili = etiketci_kare_kontrol(name, k)
        if hata:
            return hata
    boxes = []
    bekleyen = depo.veri["inceleme"].get(name) if k["rol"] == "etiketci" else None
    okunacak = depo.inceleme_yolu(name) if bekleyen and bekleyen["kim"] == k["anahtar"] else lp
    if okunacak.exists() and not ikili:
        for c, cx, cy, w, h in O.etiket_oku(okunacak):
            boxes.append({"cls": c, "cx": cx, "cy": cy, "w": w, "h": h})
    if ikili:
        ikinci = depo.ikinci(name)
        if ikinci and ikinci.get("kim") == k["anahtar"]:
            boxes = ikinci.get("kutular", [])
    with st.KILIT:
        r = rol(name)
        denetim = name in set(st.DURUM.get("denetim", []))
        t = st.DURUM.get("tahmin")
        ayar = ayarlar_oku()
    oneri, aday, tahmin_var, veri = [], [], False, None
    if t and r == "havuz" and not denetim and not ikili and not bekleyen:
        veri = O.json_oku(Path(t["dizin"]) / "kareler" / (p.stem + ".json"))
        if veri:
            nc = len(read_classes())
            kutular = [k for k in oneri_kutulari(veri, ayar) if 0 <= k[4] < nc]
            tahmin_var = True
            aday = kutular
            if not lp.exists():
                oneri = [k for k in kutular if k[5] >= ayar["conf_on_etiket"]]
    model = name in set(st.DURUM.get("model_etiket", []))
    if model and veri and boxes:
        guven_ekle(boxes, aday, veri["w"], veri["h"])
    sahip = depo.sahip(name) if lp.exists() else None
    ek = {"sahip": depo.ad(sahip) if sahip and sahip != E.YONETICI else None}
    if k["rol"] == "yonetici":
        r_ = depo.kimde(name)
        ek["acik"] = {"ad": depo.ad(r_[0]), "kalan_sn": r_[1]} if r_ and r_[0] != E.YONETICI else None
    labeled = (lp.exists() and not ikili) or bool(bekleyen) or bool(ikili and boxes)
    try:
        gw, gh = O.goruntu_boyutu(p)   # özgün çözünürlük: istemci 640px önizleme görür, öneri kutularını bununla ölçekler
    except Exception:  # noqa: BLE001
        gw = gh = None
    return jsonify(boxes=boxes, labeled=labeled, model=model and not ikili and not bekleyen, rol=r, denetim=denetim,
                   tahmin_var=tahmin_var, tahmin_tur=t["tur"] if t else None, oneri=oneri, aday=aday,
                   ikili=bool(ikili), esik=ayar["conf_on_etiket"], gizli_alt=GIZLI_ALT_ORAN * ayar["conf_on_etiket"],
                   gw=gw, gh=gh, **ek)


@bp.post("/api/labels/<path:name>")
def save_labels(name):
    p = find_image(name)
    k = g.kim
    depo = st.CFG["etiketci"]
    ikili = False
    if k["rol"] == "etiketci":
        hata, ikili = etiketci_kare_kontrol(name, k)
        if hata:
            return hata
    govde = request.get_json(force=True) or {}
    boxes = govde.get("boxes", [])
    emek = govde.get("emek")
    # v5.6: NaN, geçersiz sınıf, kenardan taşan kutu ve tekrarlanan satır artık dosyaya yazılmaz (önceden float(nan)
    # kırpmadan geçip "nan" satırı yazılıyor, eksik alan 500 veriyordu).
    if not isinstance(boxes, list):
        return jsonify(error="boxes bir liste olmalı."), 400
    yazilan, atilan = O.etiket_temizle(boxes, len(read_classes()))
    lines = [f"{b['cls']} {b['cx']:.6f} {b['cy']:.6f} {b['w']:.6f} {b['h']:.6f}" for b in yazilan]
    if atilan:
        print(f"[Uyarı] {name}: {atilan} geçersiz/tekrarlı kutu kaydedilmedi.")
    if ikili:
        # Tutarlılık karesinin ikinci (kör) etiketi: asıl etiketin yerine geçmez, ayrı saklanır ve karşılaştırılır.
        depo.ikinci_yaz(name, k["anahtar"], yazilan)
        depo.birak(k["anahtar"], name)
        return jsonify(ok=True, count=len(lines), atilan=atilan, ikili=True)
    if k["rol"] == "etiketci" and depo.yetki(k["anahtar"]) == "inceleme":
        try:
            import hashlib
            hedef = label_path(p)
            temel = hashlib.sha256(hedef.read_bytes()).hexdigest() if hedef.exists() and name in st.DURUM.get("model_etiket", []) else None
            depo.inceleme_yaz(name, k["anahtar"], "\n".join(lines) + ("\n" if lines else ""), temel)
        except ValueError as e:
            depo.birak(k["anahtar"], name)
            return jsonify(error=str(e)), 409
        depo.birak(k["anahtar"], name)
        return jsonify(ok=True, count=len(lines), atilan=atilan, inceleme=True)
    etiket_yaz(p, lines)   # boş liste de yazılır: "bu görüntüde nesne yok"
    depo.sahip_yaz(name, k["anahtar"])
    depo.birak(k["anahtar"], name)
    davranis_kaydet(name, govde.get("davranis"), yazilan)
    if isinstance(emek, dict):
        try:
            kayit = {"ad": name, "zaman": round(time.time()), "kutu": len(lines), "kim": k["anahtar"],
                     **{k: emek.get(k) for k in ("sure_sn", "eklenen", "silinen", "duzeltilen", "sinif_degisen",
                                                  "kaynak", "ilk_kutu")}}
            with open(calisma("emek.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
        except (OSError, TypeError, ValueError):
            pass
    with st.KILIT:
        if name in st.DURUM.get("model_etiket", []):   # kullanıcı kontrol edip kaydetti: artık onun etiketi
            st.DURUM["model_etiket"] = [a for a in st.DURUM["model_etiket"] if a != name]
            durum_yaz()
    return jsonify(ok=True, count=len(lines), atilan=atilan)


@bp.get("/api/kuyruk")
def kuyruk():
    with st.KILIT:
        ayar = ayarlar_oku()
        t = st.DURUM.get("tahmin")
        if t and st.DURUM.get("kuyruk"):
            return jsonify(tur=t["tur"], adlar=st.DURUM["kuyruk"], denetim=st.DURUM.get("denetim", []),
                           gosterim=kuyruk_gosterim(t), tohum=False, aktif=ayar["secim"] == "aktif")
        return jsonify(tur=None, adlar=tohum_listesi(ayar), denetim=[], gosterim={}, tohum=True, aktif=True)


@bp.get("/api/durum")
def durum():
    if not st.CFG.get("configured") or not st.CFG.get("etiketci"):
        try:
            ayar = ayarlar_oku()
        except Exception:  # noqa: BLE001
            ayar = {}
        return jsonify({"etiketci": False, "configured": False, "is": None, "turlar": [], "ayarlar": ayar, "sayac": {}, "seviye": {},
                       "oto_beklet": None, "son_hata": None, "xml_aktarim": None, "tarama": None, "test_onay": False,
                       "test_secim": None, "emek": None, "etiketli_sayi": 0, "test_kaynak": "son", "tahmin_tur": None,
                       "modeller": model_secenekleri(), "model_dosyasi_var": False, "test_kilitli": False,
                       "calisma": str(st.CFG.get("calisma") or (BASE / "calisma")), "ekip": None, "bolum": None,
                       "guvenli_not": None, "theme": st.CFG.get("theme", "default")})
    if etiketci_mi():
        # Etiketçiye yalnızca etiketlemek için gerekenler: yeni model geldi mi, test seti hazır mı.
        # Klasör yolları, ayarlar ve eğitim ayrıntıları gönderilmez.
        with st.KILIT:
            return jsonify(etiketci=True, test_onay=test_onayli(),
                           tahmin_tur=(st.DURUM.get("tahmin") or {}).get("tur"),
                           is_suruyor=st.IS["proc"] is not None)
    with st.KILIT:
        ayar = ayarlar_oku()
        is_bilgi = None
        if st.IS["proc"] is not None:
            d = O.json_oku(calisma("is_durumu.json"), {}) or {}
            if d.get("tur") != st.IS["tur"]:
                d = {}
            is_bilgi = {"tur": st.IS["tur"], "asama": d.get("asama", "baslatiliyor"), "ilerleme": d.get("ilerleme"),
                        "mesaj": d.get("mesaj", "Başlatılıyor"), "epoch": d.get("epoch"), "epochs": d.get("epochs"),
                        "val_map50": d.get("val_map50"), "cihaz": d.get("cihaz"), "batch": d.get("batch"),
                        "gecen_sn": round(time.time() - st.IS["baslangic"]),
                        "iptal_istendi": st.IS["iptal_zamani"] is not None}
        model_yolu = BASE / O.yerel_model(ayar["model"], AGIRLIK_KLASORU)   # önce weights/, yoksa eskisi gibi proje kökü
        kume = etiketli_kume()
        sayac = sayimlar(ayar)
        return jsonify({
            "oneri_model": tahmin_model_durumu(),
            "is": is_bilgi, "turlar": st.DURUM.get("turlar", []), "ayarlar": ayar, "sayac": sayac,
            "egitim_ozeti": EGECMISI.ozet(egitim_kayitlari()),
            "egitim_baslangici": egitim_baslangici(ayar, read_classes()),
            "seviye": seviye_sayimlari(), "oto_kabul_sayi": len(st.DURUM.get("oto_kabul_kareler", [])),
            "analiz": analiz_durumu(),
            "oto_beklet": st.DURUM.get("oto_beklet"), "son_hata": st.DURUM.get("son_hata"),
            "xml_aktarim": st.DURUM.get("xml_aktarim"), "tarama": etiket_taramasi(),
            "test_onay": test_onayli(), "test_secim": st.DURUM.get("test_secim"), "emek": emek_ozeti(),
            "etiketli_sayi": sayac["etiketli_toplam"] - sayac["model_etiketli"],
            "test_kaynak": "etiketli" if (st.DURUM.get("test") and all(Path(a).stem in kume for a in st.DURUM["test"])) else "son",
            "tahmin_tur": (st.DURUM.get("tahmin") or {}).get("tur"), "modeller": model_secenekleri(),
            "model_dosyasi_var": model_yolu.exists() or bool(st.DURUM.get("son_basarili")),
            "test_kilitli": bool(basarili_turlar()), "calisma": str(st.CFG["calisma"]),
            "ekip": etiketci_paneli(), "bolum": veri_bolumu(ayar), "guvenli_not": st.DURUM.get("guvenli_not"),
        })


@bp.get("/api/acikla/<path:name>")
def acikla(name):
    """Seçili kutu için 'neden bu sınıf?' açıklaması. Modelin içine bakan (ısı haritası gibi) yöntemler ekran kartı
    gerektirir; burada modelin kararını destekleyen ya da çelişen GÖZLENEBİLİR kanıtlar toplanır:
      1) güven (kalibre ve ham), aynı yerde başka sınıf adayı var mı (sınıf rekabeti),
      2) boyut ve en-boy oranı etiketli verideki sınıflara uyuyor mu (dağılım kanıtı),
      3) önceki ve sonraki karede aynı yerde ne var (zamansal kanıt; kullanıcının etiketi varsa en güçlü kanıt),
      4) etiketli verideki en benzer örnekler (örneğe dayalı açıklama; Kim vd., Examples are not enough, NeurIPS 2016;
         Chen vd., This Looks Like That, NeurIPS 2019).
    Etiketçi yalnız kendi açabildiği (havuz) kare için sorabilir ve kanıtlara yalnız kendi görebildiği etiketler girer:
    test / tampon kareleri, etiketi ortak kareler ve başkasının etiketlediği kareler kullanılmaz (2026-11-25: komşu
    test karesinin etiketi "sonraki karede ... var" satırıyla, kutu boyutları da boyut istatistiğiyle sızıyordu)."""
    find_image(name)
    etiketci = g.kim["rol"] == "etiketci"
    if etiketci and (rol(name) != "havuz" or etiketi_ortak_mi(name, kesin=True)):
        return jsonify(error="Bu kare için açıklama yalnızca yöneticiye açık."), 403
    try:
        kutu = [float(request.args[k]) for k in ("x1", "y1", "x2", "y2")]
        cls = int(request.args.get("cls", 0))
    except (KeyError, ValueError):
        return jsonify(error="Kutu koordinatları eksik."), 400
    sonuc = aciklama_hesapla(name, kutu, cls, request.args.get("norm") == "1",
                             etiketci=g.kim["anahtar"] if etiketci else None)
    return jsonify(**sonuc,
                   not_="Bu açıklama modelin iç hesabı değil, kararını destekleyen ya da çelişen gözlenebilir kanıtlardır.")


@bp.get("/api/acikla_isi/<path:name>")
def acikla_isi(name):
    """Seçili kutu için D-RISE benzeri ısı haritası (yalnız yönetici; ETIKETCI_UCLARI'nda yok). Kutu ya `kutu=<sıra>`
    (karenin kayıtlı kutuları) ya da /api/acikla gibi x1..y2 + cls (+ norm=1) ile verilir; koordinat varsa o kullanılır.
    n = maske sayısı (varsayılan 200, 10-2000). Ekran kartını kullanan bir iş sürerken 409. Hiçbir dosya yazmaz."""
    try:
        n = min(2000, max(10, int(request.args.get("n", 200))))
        seed = int(request.args.get("seed", 0))
        kutu_no = int(request.args["kutu"]) if request.args.get("kutu") not in (None, "") else None
        kutu = ([float(request.args[k]) for k in ("x1", "y1", "x2", "y2")]
                if all(k in request.args for k in ("x1", "y1", "x2", "y2")) else None)
        cls = int(request.args.get("cls", 0))
    except ValueError:
        return jsonify(error="Kutu ya da maske sayısı sayı olmalı."), 400
    if kutu is None and kutu_no is None:
        return jsonify(error="Kutu belirtilmedi (kutu=<sıra> ya da x1, y1, x2, y2)."), 400
    mesgul = gpu_mesgul() or ("SAHI analizi" if st.SAHI_IS["calisiyor"] else None)
    if mesgul:
        return jsonify(error=f"{mesgul} sürüyor; ekran kartı onda. İş bitince deneyin."), 409
    try:
        sonuc = isi_haritasi_hesapla(name, kutu=kutu, cls=cls, norm=request.args.get("norm") == "1",
                                     n_maske=n, seed=seed, kutu_no=kutu_no)
    except IsiMesgul as e:
        return jsonify(error=str(e)), 409
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(**sonuc)


@bp.get("/api/kirpinti/<path:name>")
def kirpinti(name):
    """Açıklamadaki örnekler için küçük kırpıntı (kutu çevresiyle). Resim yarı çözünürlükte çözülür (hızlı)."""
    try:
        x1, y1, x2, y2 = (float(request.args[k]) for k in ("x1", "y1", "x2", "y2"))
    except (KeyError, ValueError):
        abort(400)
    jpg = kirpinti_jpeg(find_image(name), x1, y1, x2, y2)
    if jpg is None:
        abort(404)
    return Response(jpg, mimetype="image/jpeg", headers={"Cache-Control": "max-age=86400"})


@bp.post("/api/resim/yukle")
def api_resim_yukle():
    """Tarayıcıdan seçilen görüntüleri CFG["images"] klasörüne yükler.
    Yalnızca jpg, jpeg, png, webp kabul edilir. Etiketlere (labels) ve YOLO
    dataset yapısına dokunmaz; yalnızca resim dosyalarını kopyalar."""
    if not st.CFG.get("configured") or not st.CFG.get("images"):
        return jsonify(error="Önce veri klasörü seçilmeli."), 400
    dosyalar = request.files.getlist("dosyalar")
    if not dosyalar:
        return jsonify(error="Dosya gelmedi."), 400
    hedef = Path(st.CFG["images"])
    if not hedef.is_dir():
        return jsonify(error=f"Görüntü klasörü bulunamadı: {hedef}"), 500
    eklenen, atlanan, hatali = [], [], []
    for f in dosyalar:
        if not f or not f.filename:
            continue
        ad = Path(f.filename).name            # güvenlik: alt klasör olmasın
        uz = Path(ad).suffix.lower()
        if uz not in RESIM_UZANTILAR:
            hatali.append(ad)
            continue
        if sinif_dosyasiyla_cakisir(ad):
            hatali.append(f"{ad} (ad, sınıf listesi dosyasıyla çakışıyor; resmin adını değiştirip yeniden yükle)")
            continue
        yol = hedef / ad
        if yol.exists():
            atlanan.append(ad)
            continue
        try:
            f.save(yol)
            eklenen.append(ad)
        except Exception as e:  # noqa: BLE001
            current_app.logger.exception("resim kaydedilemedi (%s): %s", ad, e)
            hatali.append(f"{ad} ({e})")
    # Görüntü adları önbelleğini sıfırla: yeni dosyalar hemen görünsün
    with st.KILIT:
        st._ONB["zaman"] = 0.0
        # Test seti güncellemesi: resim sayısı değiştiyse kontrol et
        if eklenen:
            test_seti_kontrol()
    mesaj_parcalar = []
    if eklenen:
        mesaj_parcalar.append(f"{len(eklenen)} resim yüklendi")
    if atlanan:
        mesaj_parcalar.append(f"{len(atlanan)} zaten vardı (atlandı)")
    if hatali:
        mesaj_parcalar.append(f"{len(hatali)} hatalı/desteklenmeyen")
    mesaj = ". ".join(mesaj_parcalar) + "." if mesaj_parcalar else "Hiçbir dosya işlenmedi."
    return jsonify(ok=True, eklenen=len(eklenen), atlanan=len(atlanan),
                   hatali=len(hatali), hatali_adlar=hatali[:20], mesaj=mesaj)

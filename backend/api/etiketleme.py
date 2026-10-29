"""Etiketleme ekranı uçları: bilgi, resim, etiket okuma/kaydetme, öneri sırası, durum, açıklama, kırpıntı, resim yükleme.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import json
import time
from pathlib import Path

import numpy as np
from flask import Blueprint, Response, abort, current_app, g, jsonify, request, send_file

from backend.cekirdek import durum as st
from backend.cekirdek.config import AGIRLIK_KLASORU, BASE, GIZLI_ALT_ORAN, RESIM_UZANTILAR
from backend.cekirdek.yetki import etiketci_mi
from backend.depolama.calisma import calisma
from backend.depolama.etiketler import etiket_degisti, etiketli_kume, label_path
from backend.depolama.goruntuler import find_image, goruntu_adlari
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
from backend.servisler.kalite.aciklama import _kare_kutulari, boyut_dizini
from backend.servisler.veri.ice_aktar import etiket_taramasi
from backend.utils import ortak as O
from backend.utils.bbox import _iou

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
        imgs = []
        for ad in goruntu_adlari():
            lab = Path(ad).stem in kume
            bekleyen = depo.veri["inceleme"].get(ad)
            r = rol(ad)
            sahip = depo.sahip(ad) if lab else None
            kayit = {"name": ad, "labeled": lab, "count": 0, "rol": r, "model": ad in mset}
            if k["rol"] == "etiketci":
                if r != "havuz" or ad in baskasinda or not test_hazir:
                    continue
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
        hata, ikili = etiketci_kare_kontrol(name, k, kaydediyor=True)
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
    # Boş dosya da yazılır: "bu görüntüde nesne yok" anlamına gelir.
    O.metin_yaz(label_path(p), "\n".join(lines) + ("\n" if lines else ""))
    etiket_degisti()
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


ACIKLAMA_ORNEK = 3            # aynı sınıftan gösterilecek benzer örnek sayısı


@bp.get("/api/acikla/<path:name>")
def acikla(name):
    """Seçili kutu için 'neden bu sınıf?' açıklaması. Modelin içine bakan (ısı haritası gibi) yöntemler ekran kartı
    gerektirir; burada modelin kararını destekleyen ya da çelişen GÖZLENEBİLİR kanıtlar toplanır:
      1) güven (kalibre ve ham), aynı yerde başka sınıf adayı var mı (sınıf rekabeti),
      2) boyut ve en-boy oranı etiketli verideki sınıflara uyuyor mu (dağılım kanıtı),
      3) önceki ve sonraki karede aynı yerde ne var (zamansal kanıt; kullanıcının etiketi varsa en güçlü kanıt),
      4) etiketli verideki en benzer örnekler (örneğe dayalı açıklama; Kim vd., Examples are not enough, NeurIPS 2016;
         Chen vd., This Looks Like That, NeurIPS 2019)."""
    try:
        kutu = [float(request.args[k]) for k in ("x1", "y1", "x2", "y2")]
        cls = int(request.args.get("cls", 0))
    except (KeyError, ValueError):
        return jsonify(error="Kutu koordinatları eksik."), 400
    with st.KILIT:
        ayar = ayarlar_oku()
        siniflar = read_classes()
        t = st.DURUM.get("tahmin")
        adlar = goruntu_adlari()
    esik = float(ayar["conf_on_etiket"])
    ad = lambda c: siniflar[c] if 0 <= c < len(siniflar) else f"sınıf {c}"   # noqa: E731
    kanit, oz = [], {}
    # 1) modelin bu kutu hakkındaki görüşü ve sınıf rekabeti
    veri = O.json_oku(Path(t["dizin"]) / "kareler" / (Path(name).stem + ".json")) if t else None
    if request.args.get("norm") == "1":
        # İstemci 640px önizleme gördüğü için kutuyu normalize (0-1) gönderir; karşılaştırma özgün piksel uzayında yapılır
        if veri and veri.get("w"):
            W0, H0 = veri["w"], veri["h"]
        else:
            try:
                W0, H0 = O.goruntu_boyutu(find_image(name))
            except Exception:  # noqa: BLE001
                W0 = H0 = 1
        kutu = [kutu[0] * W0, kutu[1] * H0, kutu[2] * W0, kutu[3] * H0]
    adaylar = oneri_kutulari(veri, ayar) if veri else []
    ayni = [(k, _iou(kutu, k)) for k in adaylar if int(k[4]) == cls]
    en = max(ayni, key=lambda x: x[1], default=(None, 0.0))
    if en[0] is not None and en[1] >= 0.5:
        k = en[0]
        oz["guven"] = k[5]
        metin = f"Model bu kutuya {k[5]:.2f} güvenle {ad(cls)} dedi" + (f" (ham güven {k[7]:.2f}, kalibrasyondan önce)" if len(k) > 7 else "") + "."
        kanit.append({"yon": "+" if k[5] >= esik else "-", "metin": metin})
        if len(k) > 6:
            kanit.append({"yon": "+" if k[6] >= 0.7 else ("-" if k[6] < 0.55 else "·"),
                          "metin": f"Modelin kendi etiketine güveni (kalite puanı) {k[6]:.2f}: "
                                   + ("yüksek" if k[6] >= 0.7 else "düşük" if k[6] < 0.55 else "orta") + "."})
    else:
        kanit.append({"yon": "·", "metin": f"Model bu konumda {ad(cls)} önermemişti; kutu senin ya da başka bir kaynaktan."})
    rakip = [(k, _iou(kutu, k)) for k in adaylar if int(k[4]) != cls and _iou(kutu, k) >= 0.3]
    if rakip:
        r_ = max(rakip, key=lambda x: x[0][5])[0]
        kanit.append({"yon": "-", "metin": f"Aynı yerde {ad(int(r_[4]))} adayı da var ({r_[5]:.2f} güven): model sınıf konusunda kararsız."})
    elif en[0] is not None:
        kanit.append({"yon": "+", "metin": "Aynı yerde başka sınıftan aday yok: model sınıf konusunda tereddüt etmiyor."})
    # 2) boyut kanıtı
    import numpy as np

    dizin = boyut_dizini()
    w, h = max(1.0, kutu[2] - kutu[0]), max(1.0, kutu[3] - kutu[1])
    kenar = (w * h) ** 0.5
    boyut = {}
    for c, kutular in dizin.items():
        if len(kutular) < 5:
            continue
        k_ = np.array([((b[3] - b[1]) * (b[4] - b[2])) ** 0.5 for b in kutular])
        sira = float((k_ <= kenar).mean())
        boyut[c] = {"p10": round(float(np.percentile(k_, 10))), "p90": round(float(np.percentile(k_, 90))),
                    "sira": round(sira, 2), "n": len(k_)}
    oz["boyut"] = {"kenar": round(kenar), "w": round(w), "h": round(h), "sinif": boyut}
    b_ = boyut.get(str(cls))
    if b_:
        uygun = b_["p10"] * 0.8 <= kenar <= b_["p90"] * 1.25
        kanit.append({"yon": "+" if uygun else "-",
                      "metin": f"Boyutu {round(w)}×{round(h)} px. Etiketli {ad(cls)} kutularının %80'i {b_['p10']}–{b_['p90']} px "
                               f"arasında: bu kutu {'bu aralığa uyuyor' if uygun else ('bunlardan çok küçük' if kenar < b_['p10'] else 'bunlardan çok büyük')}."})
    for c, b2 in boyut.items():
        if int(c) == cls:
            continue
        uygun2 = b2["p10"] * 0.8 <= kenar <= b2["p90"] * 1.25
        kanit.append({"yon": "-" if uygun2 else "+",
                      "metin": f"Etiketli {ad(int(c))} kutularının %80'i {b2['p10']}–{b2['p90']} px: bu kutu "
                               + ("o boyuta da uyuyor, boyut tek başına ayırt etmiyor." if uygun2 else f"{ad(int(c))} için {'çok küçük' if kenar < b2['p10'] else 'çok büyük'}.")})
    # 3) zamansal kanıt: önceki ve sonraki kare
    try:
        i = adlar.index(name)
    except ValueError:
        i = -1
    for yon_ad, j in (("Önceki", i - 1), ("Sonraki", i + 1)):
        if i < 0 or not 0 <= j < len(adlar):
            continue
        kutular, kaynak = _kare_kutulari(adlar[j], esik)
        if not kaynak:
            continue
        es = max(((k, _iou(kutu, k)) for k in kutular), key=lambda x: x[1], default=(None, 0.0))
        kim = "senin etiketinde" if kaynak == "etiket" else "modelin önerisinde"
        if es[0] is not None and es[1] >= 0.3:
            c2 = es[0][4]
            kanit.append({"yon": "+" if c2 == cls else "-",
                          "metin": f"{yon_ad} karede ({adlar[j][-10:]}) aynı yerde {kim} {ad(c2)} var."})
        else:
            kanit.append({"yon": "·", "metin": f"{yon_ad} karede ({adlar[j][-10:]}) aynı yerde {kim} bir şey yok (nesne hareket etmiş ya da yeni görünmüş olabilir)."})
    # 4) benzer örnekler
    def benzer(c, n):
        lw, lh = np.log(w), np.log(h)
        aday_ = [b for b in dizin.get(str(c), []) if b[0] != name]
        aday_.sort(key=lambda b: abs(np.log(max(1, b[3] - b[1])) - lw) + abs(np.log(max(1, b[4] - b[2])) - lh))
        return [{"ad": b[0], "kutu": [round(v) for v in b[1:]], "cls": c} for b in aday_[:n]]
    ornek = benzer(cls, ACIKLAMA_ORNEK)
    karsit = [x for c in dizin if int(c) != cls for x in benzer(int(c), 2)]
    lehte = sum(1 for k in kanit if k["yon"] == "+")
    aleyhte = sum(1 for k in kanit if k["yon"] == "-")
    ozet = (f"{lehte} kanıt {ad(cls)} lehine, {aleyhte} kanıt aleyhine. "
            + ("Model bu kararda tutarlı görünüyor." if aleyhte == 0 and lehte >= 2
               else "Bu kutuyu dikkatle kontrol et." if aleyhte >= lehte else "Kanıtların çoğu kararı destekliyor."))
    return jsonify(sinif=ad(cls), ozet=ozet, kanit=kanit, ornek=ornek, karsit=karsit, ayrinti=oz,
                   not_="Bu açıklama modelin iç hesabı değil, kararını destekleyen ya da çelişen gözlenebilir kanıtlardır.")


@bp.get("/api/kirpinti/<path:name>")
def kirpinti(name):
    """Açıklamadaki örnekler için küçük kırpıntı (kutu çevresiyle). Resim yarı çözünürlükte çözülür (hızlı)."""
    import cv2

    try:
        x1, y1, x2, y2 = (float(request.args[k]) for k in ("x1", "y1", "x2", "y2"))
    except (KeyError, ValueError):
        abort(400)
    veri = np.fromfile(str(find_image(name)), dtype=np.uint8)
    img = cv2.imdecode(veri, cv2.IMREAD_REDUCED_COLOR_2)
    if img is None:
        abort(404)
    x1, y1, x2, y2 = x1 / 2, y1 / 2, x2 / 2, y2 / 2
    pw, ph = max(12, (x2 - x1) * 0.5), max(12, (y2 - y1) * 0.5)
    H, W = img.shape[:2]
    a, b = int(max(0, x1 - pw)), int(max(0, y1 - ph))
    c, d = int(min(W, x2 + pw)), int(min(H, y2 + ph))
    kesit = img[b:d, a:c].copy()
    cv2.rectangle(kesit, (int(x1 - a), int(y1 - b)), (int(x2 - a), int(y2 - b)), (60, 200, 255), 1)
    olcek = 120 / max(1, kesit.shape[0])
    kesit = cv2.resize(kesit, None, fx=olcek, fy=olcek, interpolation=cv2.INTER_AREA if olcek < 1 else cv2.INTER_LINEAR)
    ok, jpg = cv2.imencode(".jpg", kesit, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return Response(jpg.tobytes(), mimetype="image/jpeg", headers={"Cache-Control": "max-age=86400"})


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

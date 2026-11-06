"""Kare Çıkarma sayfasının canlı demo uçları: yalnız yönetici, SALT OKUNUR.

Aktif veri setinin görüntülerinden örnek alınır; hiçbir dosya yazılmaz. Hesap
backend/servisler/video/kare_demo.py'dedir. url_prefix yok: adresler /api/kare_demo/...
"""
from pathlib import Path

from flask import Blueprint, Response, abort, jsonify, request

from backend.api.egitim_pipeline import gpu_mesgul
from backend.cekirdek import durum as st
from backend.depolama.etiketler import label_path
from backend.depolama.goruntuler import goruntu_adlari
from backend.servisler.model import aktif as AKTIF
from backend.servisler.model import sahi_degerlendirme as SD
from backend.servisler.video import kare_demo as D
from backend.utils import ortak as O

bp = Blueprint("kare_demo", __name__)

BOS = "Önce bir veri seti aç: demolar veri setindeki görüntüleri kullanır."


def _dur(kod, mesaj, **ek):
    """İsteği JSON hata cevabıyla keser (abort(Response) durum kodunu kendisi almaz)."""
    cevap = jsonify(error=mesaj, **ek)
    cevap.status_code = kod
    abort(cevap)


def _ornekler():
    """(önbellek anahtarı, ölçümler) ya da veri yoksa (None, None)."""
    with st.KILIT:
        images = st.CFG.get("images") if st.CFG.get("configured") else None
        adlar = goruntu_adlari() if images else []
    if not images or not adlar:
        return None, None
    anahtar = D.imza(images, D.ornek_adlari(adlar))
    olcu = D.olcumler(anahtar)
    return (anahtar, olcu) if olcu else (None, None)


def _gerekli():
    anahtar, olcu = _ornekler()
    if not olcu:
        _dur(404, BOS, bos=True)
    return anahtar, olcu


def _ad(olcu, ad):
    if ad not in olcu:
        _dur(404, "Bu görüntü demo örnekleri arasında değil.")
    return olcu[ad]


def _model():
    """Aktif model ve GPU meşgul nedeni (eğitim sürerken demo model çalıştırmaz)."""
    with st.KILIT:
        model = AKTIF.agirlik()
    return model, gpu_mesgul()


def _kutular(anahtar, ad, W, H):
    return D.etiket_kutulari(label_path(Path(anahtar[0]) / ad), W, H)


@bp.get("/api/kare_demo/veri")
def veri():
    anahtar, olcu = _ornekler()
    model, mesgul = _model()
    if not olcu:
        return jsonify(var=False, mesaj=BOS, ornekler=[], model=None)
    ornekler = [{"ad": o["ad"], "k": round(o["k"], 1), "W": o["W"], "H": o["H"],
                 "kutu": len(_kutular(anahtar, o["ad"], o["W"], o["H"]))} for o in olcu.values()]
    return jsonify(var=True, ornekler=ornekler, parcalar=D.PARCALAR, bulaniklik=D.BULANIKLIK,
                   model={"ad": model.get("ad"), "kaynak": model.get("kaynak")} if model else None,
                   mesgul=mesgul)


@bp.get("/api/kare_demo/kucuk/<path:ad>")
def kucuk(ad):
    _, olcu = _gerekli()
    return Response(_ad(olcu, ad)["kucuk"], mimetype="image/jpeg", headers={"Cache-Control": "max-age=600"})


@bp.get("/api/kare_demo/keskinlik/<path:ad>")
def keskinlik(ad):
    _, olcu = _gerekli()
    o = _ad(olcu, ad)
    return jsonify(ad=ad, seviyeler=D.keskinlik_seviyeleri(o["kucuk"]), olcum_640=round(o["k"], 1))


@bp.get("/api/kare_demo/dhash")
def dhash():
    anahtar, olcu = _gerekli()
    sonuc = {}
    for taraf in ("a", "b"):
        ad = request.args.get(taraf, "")
        _ad(olcu, ad)
        img = O.goruntu_oku(Path(anahtar[0]) / ad)
        if img is None:
            _dur(404, "Görüntü okunamadı.")
        sonuc[taraf] = {"ad": ad, **D.dhash_detay(img)}
    fark = sum(x != y for x, y in zip(sonuc["a"]["bitler"], sonuc["b"]["bitler"]))
    return jsonify(**sonuc, fark=fark)


@bp.get("/api/kare_demo/pencere")
def pencere():
    _, olcu = _gerekli()
    sira = list(olcu.values())
    zaman = [{"no": i, "zaman": float(i), "k": o["k"], "h": o["h"]} for i, o in enumerate(sira)]
    secimler = D.pencere_secimleri(zaman)
    return jsonify(kareler=[{"ad": o["ad"], "k": round(o["k"], 1)} for o in sira], secimler=secimler)


@bp.get("/api/kare_demo/vektor")
def vektor():
    anahtar, olcu = _gerekli()
    model, mesgul = _model()
    sonuc = D.vektorler(anahtar, olcu, None if mesgul else model)
    if mesgul and model:
        sonuc["hata"] = f"{mesgul} sürüyor; ekran kartı meşgul olduğu için model çalıştırılmadı."
    sonuc["model"] = model.get("ad") if model else None
    return jsonify(sonuc)


def _gizli():
    gizli = []
    for parca in filter(None, request.args.get("gizli", "").split(",")):
        try:
            i, j = (int(t) for t in parca.split("-"))
        except ValueError:
            _dur(400, "gizli: 'kare-kutu' çiftleri bekleniyor.")
        gizli.append((i, j))
    return gizli


@bp.get("/api/kare_demo/celiski")
def celiski():
    anahtar, olcu = _gerekli()
    sira = list(olcu.values())
    kutular = [_kutular(anahtar, o["ad"], o["W"], o["H"]) for o in sira]
    def gorunur_kutu(b, o):
        w, h = (b[3] - b[1]) / o["W"], (b[4] - b[2]) / o["H"]
        return w > 0 and h > 0 and .25 <= w / h <= 4 and b[1] > 0 and b[2] > 0

    uygun = [(max((max(0, b[3] - b[1]) * max(0, b[4] - b[2]) / (o["W"] * o["H"])
                   for b in k if gorunur_kutu(b, o)), default=0), n)
             for n, (o, k) in enumerate(zip(sira, kutular)) if 0 < len(k) <= 12]
    i = max(uygun)[1] if uygun else D.serit_karesi([len(k) for k in kutular])
    if i is None or (uygun and max(uygun)[0] == 0):
        i = D.serit_karesi([len(k) for k in kutular])
    if i is None:
        return jsonify(error="Örnek karelerde etiketli kutu yok; çelişki demosu etiket ister.", bos=True), 404
    o = sira[i]
    k = sorted(kutular[i], key=lambda b: (gorunur_kutu(b, o), (b[3] - b[1]) * (b[4] - b[2])), reverse=True)
    gizli = _gizli()
    return jsonify(ad=o["ad"], uzunluk=D.SERIT, gizli=gizli, ornek_canlandirma=True,
                   puanlar=D.celiski_seridi(k, gizli),
                   kutular=[[c, x1 / o["W"], y1 / o["H"], x2 / o["W"], y2 / o["H"]] for c, x1, y1, x2, y2 in k])


@bp.get("/api/kare_demo/sahi")
def sahi():
    anahtar, olcu = _gerekli()
    ad = request.args.get("ad", "")
    _ad(olcu, ad)
    try:
        parca = int(request.args.get("parca", 640))
    except ValueError:
        return jsonify(error="Parça boyutu sayı olmalı."), 400
    model, mesgul = _model()
    if not model:
        return jsonify(error="SAHI demosu için aktif model gerekir. Model sekmesinden bir model seç.", bos=True), 400
    if mesgul:
        return jsonify(error=f"{mesgul} sürüyor; bitince dene."), 409
    yol = Path(anahtar[0]) / ad
    try:
        sonuc = D.sahi_sonucu(D.model_anahtari(model), str(yol), yol.stat().st_mtime_ns, parca)
    except ValueError as e:
        return jsonify(error=str(e)), 400
    etiket_yolu = label_path(yol)
    etiket_var = etiket_yolu.is_file()
    gercekler = SD.etiket_oku(etiket_yolu, sonuc["W"], sonuc["H"]) if etiket_var else []
    uyum = model.get("sinif_uyumu") or {}
    from backend.utils.cikarim import sinif_eslemesi
    from backend.depolama.siniflar import read_classes
    esleme = sinif_eslemesi(model.get("sinif_adlari"), read_classes())

    def olc(detay):
        tahmin = [{**k, "cls": esleme.get(k["cls"], -1)} for k in detay]
        if not etiket_var:
            return None, [], []
        td, gd = SD.kutu_durumlari(tahmin, gercekler)
        return {"dogru": td.count("dogru"), "yanlis": td.count("yanlis"),
                "kacirilan": gd.count("kacirilan")}, td, gd

    normal_olcu, normal_durum, normal_etiket_durum = olc(sonuc.pop("normal_detay"))
    sahi_olcu, sahi_durum, sahi_etiket_durum = olc(sonuc.pop("sahi_detay"))
    etiketler = [[round(k[a] / b, 5) for a, b in (("x1", sonuc["W"]), ("y1", sonuc["H"]),
                                               ("x2", sonuc["W"]), ("y2", sonuc["H"]))] for k in gercekler]
    return jsonify(ad=ad, model=model.get("ad"), model_kaynak=model.get("kaynak"),
                   uyum=uyum, etiket_var=etiket_var, etiketler=etiketler,
                   normal_olcu=normal_olcu, sahi_olcu=sahi_olcu,
                   normal_kacirilan=[k for k, d in zip(etiketler, normal_etiket_durum) if d == "kacirilan"],
                   sahi_kacirilan=[k for k, d in zip(etiketler, sahi_etiket_durum) if d == "kacirilan"],
                   normal_durum=normal_durum, sahi_durum=sahi_durum, **sonuc)

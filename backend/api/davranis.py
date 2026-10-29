"""Davranış ve emek uçları: davranis.csv, davranış özeti, emek.csv.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import csv
import io
import time

from flask import Blueprint, Response, jsonify

from backend.cekirdek import durum as st
from backend.depolama.siniflar import read_classes
from backend.servisler.aktif_ogrenme import davranis as D
from backend.servisler.aktif_ogrenme.emek import emek_kayitlari

bp = Blueprint("davranis", __name__)


@bp.get("/api/davranis.csv")
def davranis_csv():
    return Response(D.csv_metni(st.CFG["davranis"].kayitlar()), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=davranis.csv"})


@bp.get("/api/davranis_ozet")
def davranis_ozet():
    """Sınıf başına model kutularının akıbeti (onay / düzeltme / sınıf değişimi / silme) ve eklenen yeni kutular.
    Arayüz şimdilik göstermiyor; sonraki fazlardaki öğrenme ve hata ayıklama için."""
    kayitlar = st.CFG["davranis"].kayitlar()
    return jsonify(kayit=len(kayitlar), kullanici=st.CFG.get("kullanici"), siniflar=read_classes(),
                   sinif=D.sinif_ozeti(kayitlar), min_ornek=D.MIN_ORNEK)


@bp.get("/api/emek.csv")
def emek_csv():
    alanlar = ["ad", "zaman", "kaynak", "sure_sn", "ilk_kutu", "kutu", "eklenen", "silinen", "duzeltilen", "sinif_degisen"]
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(alanlar)
    for k in emek_kayitlari():
        w.writerow([time.strftime("%d.%m.%Y %H:%M:%S", time.localtime(k["zaman"])) if a == "zaman" and k.get("zaman")
                    else (str(k.get(a)).replace(".", ",") if isinstance(k.get(a), float) else ("" if k.get(a) is None else k.get(a)))
                    for a in alanlar])
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=emek.csv"})

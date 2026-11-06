"""Yalnız yönetici deney uçları; URL öneki ve etiketçi izni yok."""
from flask import Blueprint, jsonify, request

from backend.cekirdek import durum as st
from backend.depolama.calisma import calisma
from backend.servisler.aktif_ogrenme.deney import DeneyIsleri
from backend.servisler.aktif_ogrenme.kuyruk import oncelik_agirlik
from backend.utils import ortak as O

bp = Blueprint("deney", __name__)


def isler():
    kok = calisma("deneyler", "al_100_100")
    kayit = st.DENEY
    if str(kok) not in kayit:
        kayit[str(kok)] = DeneyIsleri(kok)
    return kayit[str(kok)]


@bp.post("/api/deney/baslat")
def baslat():
    from backend.api.egitim_pipeline import gpu_mesgul
    v = request.get_json(silent=True)
    if not isinstance(v, dict):
        return jsonify(error="JSON nesnesi bekleniyor."), 400
    with st.KILIT, st.SAHI_KILIT:
        if gpu_mesgul() or st.SAHI_IS["calisiyor"] or isler().calisiyor():
            return jsonify(error="Ekran kartını kullanan iş sürüyor."), 409
        try:
            ayar = dict(v.get("ayar") or {})
            ayar["oncelik_agirlik"] = oncelik_agirlik()
            jid = isler().baslat(v.get("veri") or v["havuz"], v.get("on_ayar", "duman"), ayar)
        except (ValueError, TypeError, KeyError, OSError) as e:
            return jsonify(error=str(e)), 400
    return jsonify(ok=True, id=jid), 202


@bp.get("/api/deney/durum")
def durum():
    with st.KILIT:
        s = isler()
        jid = request.args.get("id") or s.jid
        if not jid:
            return jsonify(calisiyor=False, id=None, ilerleme=None)
        try:
            d = s.dizin(jid)
        except FileNotFoundError:
            return jsonify(error="Deney bulunamadı."), 404
        return jsonify(id=jid, calisiyor=s.calisiyor() and jid == s.jid,
                       ilerleme=O.json_oku(d / "durum.json", {}))


@bp.get("/api/deney/<jid>/sonuc")
def sonuc(jid):
    try:
        d = isler().dizin(jid)
    except FileNotFoundError:
        return jsonify(error="Deney bulunamadı."), 404
    return jsonify(O.json_oku(d / "sonuc.json", {"durum": "bekliyor"}))


@bp.post("/api/deney/<jid>/iptal")
def iptal(jid):
    with st.KILIT:
        try:
            d = isler().dizin(jid)
        except FileNotFoundError:
            return jsonify(error="Deney bulunamadı."), 404
        (d / "iptal.bayrak").touch()
    return jsonify(ok=True)

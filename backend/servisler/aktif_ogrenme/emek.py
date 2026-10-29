"""Etiketleme emeği: davranış kaydı ve emek özetleri.
Refactor Adım 4'te app.py'den taşındı."""
import json

from flask import g

from backend.cekirdek import durum as st
from backend.depolama.calisma import calisma
from backend.servisler.aktif_ogrenme import davranis as D


def davranis_kaydet(ad, istemci, kutular):
    """v3.7: kullanıcı davranışı kaydı (davranis.py). Kayıt yazılamasa bile etiket kaydı başarılı sayılır."""
    if not isinstance(istemci, dict):
        return   # eski istemci (v3.6 sayfası açık kalmış): yalnızca emek.jsonl yazılır
    try:
        kim = getattr(g, "kim", None) or {}
        kullanici = f"Z:{kim['ad']}" if kim.get("rol") == "etiketci" else st.CFG.get("kullanici")
        st.CFG["davranis"].ekle(D.kayit_olustur(ad, kullanici, istemci, kutular))
    except (OSError, TypeError, ValueError) as e:
        print(f"[Uyarı] Davranış kaydı yazılamadı ({ad}): {e}")


def emek_kayitlari():
    try:
        return [json.loads(l) for l in calisma("emek.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    except (OSError, ValueError):
        return []


def emek_ozeti():
    """Son 50 kayıttan: kare başına süre ve düzeltme sayıları, kaynağa göre (model önerisi / elle).
    v3.6: dosya değişmedikçe yeniden okunmaz (eskiden her 2 saniyede bütün dosya okunuyordu)."""
    try:
        dosya_bilgi = calisma("emek.jsonl").stat()
        anahtar = (dosya_bilgi.st_mtime_ns, dosya_bilgi.st_size)
    except OSError:
        return None
    if anahtar == st._EMEK["anahtar"]:
        return st._EMEK["sonuc"]
    st._EMEK.update(anahtar=anahtar, sonuc=_emek_ozeti_hesapla())
    return st._EMEK["sonuc"]


def _emek_ozeti_hesapla():
    kayit = [k for k in emek_kayitlari() if isinstance(k.get("sure_sn"), (int, float))]
    if not kayit:
        return None
    son = kayit[-50:]

    def ozet(ks):
        n = len(ks)
        return {"kare": n, "sure": round(sum(k["sure_sn"] for k in ks) / n, 1),
                "eklenen": round(sum(k.get("eklenen") or 0 for k in ks) / n, 1),
                "silinen": round(sum(k.get("silinen") or 0 for k in ks) / n, 1),
                "duzeltilen": round(sum((k.get("duzeltilen") or 0) + (k.get("sinif_degisen") or 0) for k in ks) / n, 1)}
    return {"toplam": len(kayit), "son": ozet(son),
            "model": ozet(m) if (m := [k for k in son if k.get("kaynak") in ("model", "oneri")]) else None,
            "elle": ozet(e) if (e := [k for k in son if k.get("kaynak") == "elle"]) else None}

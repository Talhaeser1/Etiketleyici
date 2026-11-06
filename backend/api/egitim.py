"""Eğitim uçları: eğit, iptal, mevcut modelle öneri, ayarlar, eğitim geçmişi, veri bölümü, sistem bilgisi, GPU önerisi.
Refactor Adım 6'da app.py'den taşındı. url_prefix yok: adresler aynı."""
import time
from pathlib import Path

from flask import Blueprint, abort, current_app, jsonify, request, send_file

from backend.api.egitim_pipeline import gpu_mesgul
from backend.cekirdek import durum as st
from backend.cekirdek.config import BASE
from backend.depolama.calisma import calisma
from backend.depolama.etiketler import etiketli_kume
from backend.depolama.goruntuler import goruntu_adlari
from backend.depolama.siniflar import read_classes
from backend.servisler.aktif_ogrenme.kuyruk import kuyruk_kur, model_etiket_kokleri
from backend.servisler.aktif_ogrenme.test_seti import basarili_turlar, test_seti_kur, test_seti_uygula
from backend.servisler.ayarlar import AYAR_TANIM, ayar_dogrula, ayar_yaz_tek, ayarlar_oku, dinamik_varsayilan, durum_yaz
from backend.servisler.egitim import egitim_gecmisi as EGECMISI
from backend.servisler.egitim.tur import egitim_baslangici, egitim_kayitlari, tur_baslat, veri_bolumu
from backend.servisler.model import aktif as AKTIF
from backend.utils import ortak as O
from backend.utils.gpu import _gpu_sayi

bp = Blueprint("egitim", __name__)


@bp.get("/api/egitimler")
def api_egitimler():
    """Eğitim geçmişi listesi (dashboard). Veri kümesi seçilmemiş olsa bile güvenli boş liste döner."""
    try:
        liste = egitim_kayitlari(request.args.get("yenile") == "1")
    except Exception as e:  # noqa: BLE001
        current_app.logger.exception("egitimler listelenemedi: %s", e)
        return jsonify(error="Eğitim geçmişi okunamadı. Çalışma klasörünü ve günlükleri kontrol et."), 500
    return jsonify(egitimler=liste, ozet=EGECMISI.ozet(liste))


@bp.post("/api/egitimler/kaynak")
def api_egitim_kaynagi():
    if not st.CFG.get("configured"):
        return jsonify(error="Önce veri klasörünü seç."), 400
    v = request.get_json(silent=True) or {}
    if not str(v.get("yol") or "").strip():
        return jsonify(error="Önce eski eğitim çıktı klasörünü yaz."), 400
    try:
        with st.KILIT:
            n = EGECMISI.kaynak_ekle(st.CFG["calisma"], v["yol"])
            egitim_kayitlari(True)
    except (ValueError, OSError) as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True, bulunan=n)


@bp.get("/api/egitim/<egitim_id>/gorsel/<dosya>")
def api_egitim_gorsel(egitim_id, dosya):
    d = EGECMISI.egitim_detay(st.CFG.get("calisma") or (BASE / "calisma"), egitim_id)
    if not d or dosya not in d.get("gorseller", []):
        abort(404)
    return send_file(Path(d["grafik_klasoru"]) / dosya, max_age=60)


@bp.get("/api/egitim/<egitim_id>/epoch.csv")
def api_egitim_epoch_csv(egitim_id):
    d = EGECMISI.egitim_detay(st.CFG.get("calisma") or (BASE / "calisma"), egitim_id)
    if not d or not d.get("csv_yolu"):
        return jsonify(error="Bu eğitimin epoch kayıt dosyası bulunamadı."), 404
    return send_file(d["csv_yolu"], as_attachment=True, download_name=f"{egitim_id}_epoch.csv")


@bp.get("/api/egitim/<egitim_id>")
def api_egitim_detay(egitim_id):
    try:
        calisma_klasoru = st.CFG.get("calisma") or (BASE / "calisma")
        detay = EGECMISI.egitim_detay(calisma_klasoru, egitim_id)
    except Exception as e:  # noqa: BLE001
        current_app.logger.exception("egitim detay okunamadi (%s): %s", egitim_id, e)
        detay = None
    if detay is None:
        return jsonify(error="Eğitim bulunamadı."), 404
    return jsonify(detay)


@bp.post("/api/egitim/<egitim_id>/ad")
def api_egitim_ad(egitim_id):
    """İncelenen eğitime kullanıcının verdiği ad ("köpek modeli v2"); boş ad varsayılan başlığa döndürür.

    Neden: listelerde kayıtlar "dış: tur_003" gibi görünüyordu, kullanıcı hangi best.pt'nin ne olduğunu
    ayırt edemiyordu. Ad yalnızca bir etikettir: dosya adı best.pt kalır, hiçbir yol değişmez.
    """
    with st.KILIT:
        try:
            ad = EGECMISI.ad_yaz(st.CFG.get("calisma") or (BASE / "calisma"), egitim_id,
                                 (request.get_json(silent=True) or {}).get("ad"))
        except ValueError as e:
            return jsonify(error=str(e)), 404
        except OSError as e:
            return jsonify(error=f"Ad kaydedilemedi: {e}"), 400
        egitim_kayitlari(True)   # liste önbelleği yeni adı hemen göstersin
    return jsonify(ok=True, ad=ad)


@bp.post("/api/egitim/<egitim_id>/agirlik/sil")
def api_egitim_agirlik_sil(egitim_id):
    """İncelenen eğitimin best.pt dosyasını siler; kayıt, grafikler, results.csv ve rapor kalır.

    Kullanıcı bunu "modelin kafası karışıyor" durumunda ister: başlangıç ağırlığı araması diskte bulduğu
    uyumlu her best.pt'yi seçebiliyor, bu yüzden istenmeyen bir ağırlık eğitime girebiliyordu.
    Aktif seçili modelin ağırlığı silinmez (önce başka model seçilmeli) ve ekran kartını kullanan bir iş
    sürerken hiçbir ağırlık silinmez.
    """
    with st.KILIT:
        mesgul = gpu_mesgul()
        if mesgul:
            return jsonify(error=f"{mesgul} sürüyor; model dosyası şu an kullanılıyor olabilir. Bitince tekrar dene."), 409
        # Yalnızca AÇIKÇA seçilmiş model korunur. Seçim yapılmamışken oku() son turu varsayılan olarak
        # döndürüyor; onu da kilitlemek "karıştıran ağırlığı sil" isteğini hiç çalışmaz hâle getirirdi.
        aktif = AKTIF.agirlik()
        if aktif and aktif.get("varsayilan"):
            aktif = None
        try:
            silinen = EGECMISI.agirlik_sil(st.CFG.get("calisma") or (BASE / "calisma"), egitim_id,
                                           korunan=aktif["yol"] if aktif else None)
        except ValueError as e:
            return jsonify(error=str(e)), 404
        except PermissionError:   # yalnızca korunan (aktif) model eşleşince; aktif o zaman hep doludur
            return jsonify(error=f"Bu ağırlık şu an aktif seçili model ({aktif['ad'] if aktif else '?'}). "
                                 "Önce başka bir model seç, sonra sil."), 400
        except OSError as e:
            return jsonify(error=f"Model dosyası silinemedi: {e}"), 400
        egitim_kayitlari(True)   # 3 sn'lik liste önbelleği silinen ağırlığı hemen unutsun
    return jsonify(ok=True, silinen=silinen)


@bp.get("/api/egitim/karsilastir")
def api_egitim_karsilastir():
    tur1 = request.args.get("tur1", "")
    tur2 = request.args.get("tur2", "")
    try:
        calisma_klasoru = st.CFG.get("calisma") or (BASE / "calisma")
        sonuc = EGECMISI.egitimleri_karsilastir(calisma_klasoru, tur1, tur2)
    except Exception as e:  # noqa: BLE001
        current_app.logger.exception("egitim karsilastir hatasi: %s", e)
        sonuc = {"hata": "Karşılaştırma yapılamadı"}
    return jsonify(sonuc)


@bp.get("/api/sistem")
def api_sistem():
    """Basit sistem bilgisi (dashboard). psutil yoksa güvenli varsayılanlar."""
    bilgi = {"ram_kullanilan_gb": 0, "ram_toplam_gb": 0, "ram_yuzde": 0, "cpu_yuzde": 0, "gpu": []}
    try:
        import psutil
        vm = psutil.virtual_memory()
        bilgi.update(ram_kullanilan_gb=round(vm.used / (1024**3), 2),
                     ram_toplam_gb=round(vm.total / (1024**3), 2),
                     ram_yuzde=round(vm.percent, 1),
                     cpu_yuzde=round(psutil.cpu_percent(interval=0.1), 1))
    except Exception:  # noqa: BLE001
        pass
    try:
        import subprocess as _sp
        # GPU bilgisi (nvidia-smi) - opsiyonel
        out = _sp.run(["nvidia-smi", "--query-gpu=index,name,memory.used,memory.total,utilization.gpu,temperature.gpu,power.draw", "--format=csv,noheader,nounits"],
                      capture_output=True, text=True, timeout=5)
        if out.returncode == 0:
            for satir in out.stdout.strip().splitlines():
                parca = [p.strip() for p in satir.split(",")]
                if len(parca) >= 4:
                    bilgi["gpu"].append({"id": parca[0], "ad": parca[1],
                                         "vram_kullanilan_gb": round(float(parca[2]) / 1024, 2),
                                         "vram_toplam_gb": round(float(parca[3]) / 1024, 2),
                                         "kullanim_yuzde": _gpu_sayi(parca, 4),
                                         "sicaklik_c": _gpu_sayi(parca, 5),
                                         "guc_w": _gpu_sayi(parca, 6)})
    except Exception:  # noqa: BLE001
        pass
    return jsonify(bilgi)


@bp.post("/api/bolum")
def bolum_uygula():
    """Veri bölümünü uygular: {"egitim": 80, "dogrulama": 10, "test": 10, "tampon": 5}.
    Test seti etiketli karelerin test payı kadarıyla, videonun dört bölümünden (bloklu) yeniden seçilir;
    doğrulama payı, kalan etiketli havuzdan kare adına göre sabit ayrılır. Test seti değiştiği için öğrenme
    eğrisi sıfırlanır (eski turlar yeni test setiyle karşılaştırılamaz)."""
    v = request.get_json(force=True) or {}
    try:
        e, d, t = int(v["egitim"]), int(v["dogrulama"]), int(v["test"])
        tampon = int(v.get("tampon", 5))
    except (KeyError, TypeError, ValueError):
        return jsonify(error="Eğitim, doğrulama ve test payı tam sayı olmalı (ör. 80, 10, 10)."), 400
    if e + d + t != 100:
        return jsonify(error=f"Payların toplamı 100 olmalı (şu an {e + d + t})."), 400
    if not (40 <= e <= 95 and 5 <= d <= 40 and 5 <= t <= 40):
        return jsonify(error="Eğitim %40-95, doğrulama %5-40, test %5-40 arasında olmalı."), 400
    if not 0 <= tampon <= 50:
        return jsonify(error="Tampon 0 ile 50 kare arasında olmalı."), 400
    with st.KILIT:
        if st.IS["proc"] is not None:
            return jsonify(error="Eğitim sürerken veri bölümü değiştirilemez. Önce iptal et ya da bitmesini bekle."), 409
        kume = etiketli_kume() - model_etiket_kokleri()
        etiketli = sum(1 for a in goruntu_adlari() if Path(a).stem in kume)
        sayi = max(1, round(etiketli * t / 100))
        if basarili_turlar():
            for tr in st.DURUM.get("turlar", []):
                if tr.get("durum") == "tamam":
                    tr["eski_test"] = True
            if st.DURUM.get("oto_beklet") == "plato":
                st.DURUM["oto_beklet"] = None
        hata = test_seti_uygula("etiketli", "bloklu", sayi, tampon)
        if hata:
            return jsonify(error=hata), 400
        for k, deger in (("bolum_egitim", e), ("bolum_dogrulama", d), ("bolum_test", t), ("test_tampon", tampon),
                         ("dogrulama_orani", round(d / (e + d), 4))):
            ayar_yaz_tek(k, deger)
        ayar = ayarlar_oku()
        bolum = veri_bolumu(ayar)
        durum_yaz()
    return jsonify(ok=True, bolum=bolum)


@bp.post("/api/ayarlar")
def ayar_kaydet():
    ayar, hatalar = ayar_dogrula(request.get_json(force=True))
    if hatalar:
        return jsonify(error=" ".join(hatalar)), 400
    with st.KILIT:
        eski = ayarlar_oku()
        test_degisti = ayar["test_orani"] != eski["test_orani"] or ayar["test_tampon"] != eski["test_tampon"]
        if test_degisti and basarili_turlar():
            return jsonify(error="Test seti ilk başarılı turdan sonra değiştirilemez (öğrenme eğrisi bozulur)."), 400
        # Sadece varsayılandan farklı olanlar saklanır; dokunulmayan eşikler resim sayısıyla güncellenmeye devam eder.
        varsayilan = {k: v[1] for k, v in AYAR_TANIM.items()}
        varsayilan.update(dinamik_varsayilan())
        O.json_yaz(calisma("ayarlar.json"), {k: v for k, v in ayar.items() if v != varsayilan.get(k)})
        if test_degisti:
            if ayar["test_orani"] != eski["test_orani"]:
                st.DURUM.pop("test_secim", None)
                st.DURUM["test_onay"] = False
            test_seti_kur(ayar)
        st._GOSTERIM["anahtar"] = None
        kuyruk_kur(ayar)
        durum_yaz()
        # Paket 1 köprüsü: ayarlardaki başlangıç modeli değiştiyse aktif model kaydı da o hazır ağırlığa geçer,
        # böylece Ayarlar penceresi ile diğer sayfaların model seçicisi ayrı düşmez.
        if ayar["model"] != eski["model"]:
            try:
                AKTIF.sec("hazir", ayar["model"])
            except ValueError:
                pass   # henüz indirilmemiş ağırlık: aktif model değişmez, ayarlar.model yine kaydedildi
    return jsonify(ok=True, ayarlar=ayar)


@bp.post("/api/egit")
def egit():
    with st.KILIT:
        ok, mesaj = tur_baslat(manuel=True)
    return (jsonify(ok=True, mesaj=mesaj), 200) if ok else (jsonify(error=mesaj), 400)


@bp.post("/api/mevcut_model_oneri")
def mevcut_model_oneri():
    with st.KILIT:
        mesgul = gpu_mesgul()
        if mesgul:
            return jsonify(error=f"{mesgul} sürüyor. Bitmesini veya iptalin tamamlanmasını bekle."), 409
        b = egitim_baslangici(ayarlar_oku(), read_classes())
        if not b['egitilmis'] and not (AKTIF.acik_secim() and b.get('agirlik')):
            return jsonify(error=b['neden'] + ' Eğitim geçmişinden eski çıktı klasörünü bağlayabilirsin.'), 400
        ok, mesaj = tur_baslat(manuel=True, dis={**b, 'ad': b.get('ad') or b['kaynak']})
    return (jsonify(ok=True, mesaj='Mevcut model ölçülüyor ve etiket önerileri hazırlanıyor; yeniden eğitim yapılmayacak.'), 200) if ok else (jsonify(error=mesaj), 400)


@bp.post("/api/iptal")
def iptal():
    with st.KILIT:
        if st.IS["proc"] is None:
            return jsonify(error="Çalışan bir eğitim yok."), 400
        calisma("iptal.bayrak").write_text("iptal", encoding="utf-8")
        st.IS["iptal_zamani"] = time.time()
    return jsonify(ok=True)


@bp.get("/api/gpu_oneri")
def api_gpu_oneri():
    """GPU VRAM'ine göre güvenli imgsz önerisi (büyük değer belleği doldurabilir).
    Başarısız olursa güvenli varsayılan 640 döner."""
    try:
        import torch
        if torch.cuda.is_available():
            props = torch.cuda.get_device_properties(0)
            vram = props.total_memory / (1024 ** 3)
            if vram >= 12:
                imgsz = 1280
            elif vram >= 8:
                imgsz = 960
            elif vram >= 6:
                imgsz = 640
            else:
                imgsz = 512
            return jsonify(ok=True, gpu=props.name, vram_gb=round(vram, 1),
                          onerilen_imgsz=imgsz,
                          mesaj=f"{props.name} ({vram:.1f} GB VRAM) için güvenli imgsz: {imgsz}")
        return jsonify(ok=True, gpu=None, vram_gb=0, onerilen_imgsz=640,
                      mesaj="GPU bulunamadı; CPU için güvenli imgsz: 640")
    except Exception as e:  # noqa: BLE001
        return jsonify(ok=True, gpu=None, vram_gb=0, onerilen_imgsz=640,
                      mesaj=f"GPU bilgisi alınamadı ({e}); güvenli varsayılan imgsz: 640")

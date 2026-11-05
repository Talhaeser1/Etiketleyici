"""Web dataset/eğitim işleri: doğrulama, ayrı süreç, durum ve iptal."""
import json
import math
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from flask import jsonify, request

from backend.cekirdek.config import BASE


def atomik_yaz(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, default=str), encoding='utf-8')
    temp.replace(path)


def ayar_hazirla(data, cfg, siniflar, egitim=False):
    d = dict(data)
    d['model_kutuphane'] = str(Path(cfg['calisma']) / 'modeller') if cfg.get('calisma') else None
    for key in ('images', 'labels'):
        value = str(d.get(key) or cfg.get(key) or '').strip().strip('"')
        if not value:
            raise ValueError('Önce görüntü ve etiket klasörlerini seçip kullanıma al.')
        p = Path(value).expanduser().resolve()
        if not p.is_dir():
            raise ValueError(f'{"Görüntü" if key == "images" else "Etiket"} klasörü bulunamadı: {p}')
        d[key] = str(p)
    raw = str(d.get('cikti') or '').strip().strip('"')
    if not raw:
        # Tek klasör düzeninde boş bırakılabilir: <kök>/<kök>_egitim/<tarih-saat> (her koşu kendi klasöründe)
        from backend.servisler.veri.duzen import egitim_cikti_varsayilani
        varsayilan = egitim_cikti_varsayilani(d['images'])
        if varsayilan is None:
            raise ValueError('Çıktı için yeni veya boş bir klasör yolu yaz. (Veri seti tek klasör düzenine '
                             'taşınırsa boş bırakabilirsin: çıktı <veri seti>_egitim klasörüne yazılır.)')
        raw = str(varsayilan)
    out = Path(raw).expanduser().resolve()
    for key in ('images', 'labels'):
        src = Path(d[key])
        if out == src or out in src.parents or src in out.parents:
            raise ValueError('Çıktı klasörü kaynak klasörlerden ayrı olmalı; örneğin yanındaki yolo_dataset klasörü.')
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f'Çıktı boş değil: {out}. Mevcut dosyalar korunuyor; yeni veya boş bir klasör seç.')
    d['cikti_klasoru'] = str(out)
    oran = [float(x) for x in d.get('oranlar', [.8, .1, .1])]
    if len(oran) != 3 or not all(math.isfinite(x) and x > 0 for x in oran) or abs(sum(oran)-1) > .001:
        raise ValueError('Train/val/test oranları pozitif olmalı ve toplamı 1 olmalı (örnek: 0.8, 0.1, 0.1).')
    d['oranlar'] = oran
    d['seed'] = int(d.get('seed', 42))
    d['siniflar'] = d.get('siniflar') or siniflar
    if not d['siniflar']:
        raise ValueError('Sınıf adları yok. Veri klasöründe classes.txt oluştur veya sınıfları gir.')
    if d.get('mod', 'normal') != 'normal' or int(d.get('resize') or 0) != 0:
        raise ValueError('Bu akış orijinalleri koruyarak, çözünürlüğü değiştirmeden kopyalar.')
    if egitim:
        for key, default, lo, hi in [('epochs',100,1,10000),('imgsz',640,320,1920),('batch',-1,-1,1024),('workers',0,0,32),('patience',10,0,10000)]:
            d[key] = int(d.get(key, default))
            if not lo <= d[key] <= hi or (key == 'batch' and d[key] == 0):
                raise ValueError(f'{key}: geçersiz değer.')
        if d['imgsz'] % 32:
            raise ValueError('Model girdi boyutu 32’nin katı olmalı (640, 960, 1280, 1600, 1920).')
        if not str(d.get('model', '')).strip():
            raise ValueError('Eğitilecek modeli seç.')
        from backend.servisler.veri.veri_hazirla import bolme_yap, goruntu_adlari, veri_dogru_mu
        img, lbl = Path(d['images']), Path(d['labels'])
        valid = [n for n in goruntu_adlari(img) if veri_dogru_mu(img/n, lbl/(Path(n).stem+'.txt'))[0]]
        if not all(bolme_yap(valid, oran, d['seed'])):
            raise ValueError('Bu oranlarla train, val veya test boş kalıyor. Daha fazla etiketli görüntü ekle ya da oranları değiştir.')
    return d


class WebIsler:
    def __init__(self, app, context):
        self.c = context
        self.lock = threading.RLock()
        self.jobs = {}
        for kind, route in [('dataset','/api/yolo_dataset_olustur'), ('pipeline','/api/egitim_pipeline')]:
            app.add_url_rule(route, kind+'_baslat', lambda k=kind: self.start(k), methods=['POST'])
            app.add_url_rule(route+'/durum', kind+'_durum', lambda k=kind: self.status(k))
            app.add_url_rule(route+'/iptal', kind+'_iptal', lambda k=kind: self.cancel(k), methods=['POST'])

    def active(self, kind='pipeline'):
        job = self.jobs.get(kind)
        return bool(job and job['proc'].poll() is None)

    def start(self, kind):
        with self.lock, self.c['KILIT']:
            if any(self.active(k) for k in self.jobs):
                return jsonify(error='Veri hazırlama veya eğitim işi sürüyor; bitmesini bekle.'), 409
            busy = self.c['gpu_mesgul']()
            if busy:
                return jsonify(error=f'{busy} sürüyor; bitmesini bekle.'), 409
            try:
                cfg = ayar_hazirla(request.get_json(silent=True) or {}, self.c['CFG'], self.c['read_classes'](), kind=='pipeline')
                root = Path(self.c['CFG']['calisma'])/'web_isler'/f'{kind}_{time.time_ns()}'
                root.mkdir(parents=True)
                atomik_yaz(root/'config.json', cfg)
                log = (root/'log.txt').open('w', encoding='utf-8')
                try:
                    # Modül olarak çalışır (backend.* importları için proje kökü PYTHONPATH'te). cwd bilerek verilmez:
                    # işçi eskisi gibi sunucunun klasöründe çalışır, Ultralytics'in model indirdiği yer değişmesin.
                    env = os.environ.copy()
                    env['PYTHONPATH'] = os.pathsep.join(p for p in (str(BASE), env.get('PYTHONPATH')) if p)
                    proc = subprocess.Popen([sys.executable, '-m', 'backend.servisler.egitim.web_egitim', kind, str(root)],
                                            stdout=log, stderr=log, env=env)
                finally:
                    log.close()
                self.jobs[kind] = {'proc':proc, 'root':root, 'config':cfg, 'start':time.time(), 'cancel':False}
            except (ValueError, TypeError, OSError) as e:
                return jsonify(error=str(e)), 400
        return jsonify(ok=True, calisiyor=True), 202

    def status(self, kind):
        with self.lock:
            job = self.jobs.get(kind)
            current = Path(self.c['CFG'].get('calisma') or '.')
            if not job or job['root'].parent.parent != current:
                from backend.servisler.egitim.egitim_gecmisi import oku
                roots = sorted((current / 'web_isler').glob(kind + '_*'), reverse=True)
                for root in roots:
                    result = oku(root / 'sonuc.json')
                    if result:
                        return jsonify(**result, id=root.name, calisiyor=False,
                                       durum=oku(root / 'durum.json'), config=oku(root / 'config.json'),
                                       gecen_sn=result.get('sure_sn'))
                return jsonify(calisiyor=False, basarili=False, hata=None, durum=None)
            root = job['root']
            def read(name):
                try: return json.loads((root/name).read_text(encoding='utf-8'))
                except (OSError, ValueError): return {}
            result = read('sonuc.json')
            active = self.active(kind)
            if not active and not result:
                result = {'basarili':False, 'hata':'İş iptal edildi.' if job['cancel'] else f'İşçi beklenmedik şekilde durdu. Günlük: {root / "log.txt"}'}
            if not active: job.setdefault('end', time.time())
            elapsed = result.get('sure_sn') if not active and result.get('sure_sn') is not None else round(job.get('end', time.time())-job['start'])
            return jsonify(**result, id=root.name, calisiyor=active, durum=read('durum.json'), config=job['config'], gecen_sn=elapsed)

    def cancel(self, kind):
        with self.lock:
            if not self.active(kind):
                return jsonify(ok=False, error='Çalışan iş yok.'), 409
            job = self.jobs[kind]
            job['cancel'] = True
            # Ayrı işçi süreç; CUDA ve Windows DataLoader alt süreçleri de sonlandırılır.
            try:
                import psutil
                for child in psutil.Process(job['proc'].pid).children(recursive=True):
                    child.terminate()
            except Exception:
                pass
            job['proc'].terminate()
            return jsonify(ok=True)


def _kayitlari_sakla(result, cfg, root):
    """Eğitim bitince küçük kayıtları (results.csv, grafikler, rapor ...) iş klasörüne de kopyalar ("hep kayıt
    tutulsun"): çıktı klasörü sonradan taşınsa ya da silinse eğitim geçmişi grafiklerini kaybetmez.
    Kopyalama hatası eğitimi başarısız saymaz; yalnızca günlüğe yazılır."""
    if not result.get('model_yolu'):
        return
    try:
        from backend.servisler.egitim.egitim_gecmisi import KAYIT_KLASORU, kayitlari_kopyala
        n = kayitlari_kopyala(Path(result['model_yolu']).parent, root / KAYIT_KLASORU,
                              Path(cfg['cikti_klasoru']) / 'egitim_raporu.txt')
        print(f'[Eğitim] {n} kayıt dosyası çalışma klasörüne kopyalandı: {root / KAYIT_KLASORU}', flush=True)
    except OSError as e:
        print(f'[Eğitim] Kayıtlar çalışma klasörüne kopyalanamadı: {e}', flush=True)


def worker(kind, root):
    cfg = json.loads((root/'config.json').read_text(encoding='utf-8'))
    def progress(faz, yuzde, mesaj, detay=None):
        atomik_yaz(root/'durum.json', dict(faz=faz, yuzde=yuzde, mesaj=mesaj, detay=detay or {}))
    try:
        progress('hazırlık', 1, 'Görüntüler özgün çözünürlükte kopyalanıyor.')
        if kind == 'dataset':
            from backend.servisler.veri.veri_hazirla import veri_hazirla
            report = veri_hazirla(cfg['images'], cfg['labels'], cfg['cikti_klasoru'], cfg['oranlar'], cfg['seed'], cfg['siniflar'])
            result = dict(ok=True, basarili=True, rapor=report)
        else:
            # Açık yol verilmiş ama dosya yoksa torch/ultralytics yüklenmeden hata yazılır (Windows'ta bu yükleme
            # 10 sn'yi aşabiliyor). Düz model adına ("yolo11n.pt") dokunulmaz; onu Ultralytics bulur ya da indirir.
            # Kontrol bilerek yalnızca bu gerçek işçide: EgitimPipeline._egit'e konursa sahte YOLO'lu uçtan uca test bozulur.
            model = Path(str(cfg.get('model') or ''))
            if (model.is_absolute() or model.parent != Path('.')) and not model.is_file():
                raise FileNotFoundError(f'Model dosyası bulunamadı: {model}')
            from backend.servisler.egitim.egitim_pipeline import EgitimPipeline
            cfg.setdefault('model_kutuphane', str(root.parent.parent / 'modeller'))
            result = EgitimPipeline(cfg, progress).calistir()
            _kayitlari_sakla(result, cfg, root)
        atomik_yaz(root/'sonuc.json', result)
    except BaseException as e:
        atomik_yaz(root/'sonuc.json', dict(basarili=False, hata=str(e)))
        raise


if __name__ == '__main__':
    worker(sys.argv[1], Path(sys.argv[2]))

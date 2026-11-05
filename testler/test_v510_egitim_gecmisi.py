"""Gerçek dosya akışıyla sonuç keşfi, yeniden açılış ve ölçüm ayrımı."""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.servisler.egitim import egitim_gecmisi as E
import app as A
from backend.api.egitim_pipeline import WEB_ISLER
from backend.cekirdek import durum as st


def yaz(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def history(tmp_path, monkeypatch):
    work = tmp_path / 'work'
    job = work / 'web_isler' / 'pipeline_100'
    model = tmp_path / 'output' / 'models' / 'yolo11m_1'
    model.mkdir(parents=True)
    (model / 'best.pt').write_bytes(b'not loaded by history')
    (model / 'results.csv').write_text('epoch, metrics/mAP50(B),metrics/mAP50-95(B),metrics/precision(B),metrics/recall(B),train/box_loss,val/box_loss,lr/pg0\n1,0,0,0,0,2,3,.01\n2,.5,.3,.6,.4,1.5,2,.005\n3,.8,.6,.85,.7,1,1.5,.001\n', encoding='utf-8')
    cfg = {'model':'yolo11m.pt','epochs':100,'imgsz':640,'batch':-1,'siniflar':['insan','tasit'],'cikti_klasoru':str(model.parent.parent)}
    result = {'basarili':True,'model_yolu':str(model/'best.pt'),'bitis':1793171688,'sure_sn':4661,
              'metrikler':{'mAP50':.9513,'mAP50_95':.6394,'precision':.9067,'recall':.9021,
                          'sinif_bazli':{'insan':{'mAP50':.9191,'precision':.8868,'recall':.832}}},
              'veri_ozeti':{'bolumler':{'train':774,'val':97,'test':97}}}
    yaz(job/'config.json',cfg)
    yaz(job/'sonuc.json',result)
    yaz(model/'egitim_ayarlari.json',cfg)
    monkeypatch.setattr(st,'CFG',dict(st.CFG,calisma=work,configured=True))
    monkeypatch.setattr(st,'_EGITIM_ONB',{'yol':None,'zaman':0,'liste':[]})
    monkeypatch.setattr(WEB_ISLER,'jobs',{})
    # WebIsler keeps module globals as its context, so CFG changes remain visible.
    return work,job,model,result


def test_pipeline_metrics_and_actual_epochs(history):
    work,job,model,result=history
    records=E.egitimleri_listele(work)
    assert len(records)==1
    r=records[0]
    assert r['metrics']['map50']==.9513 and r['olcum_kaynagi']=='test'
    assert r['epoch_yapilan']==3 and r['epochs']==100
    assert r['sure_sn']==4661 and r['tarih'] and r['sinif_bazli']['insan']['map50']==.9191
    d=E.egitim_detay(work,job.name)
    assert len(d['grafik_verisi'])==3 and d['grafik_verisi'][0]['metrics/mAP50(B)']==0
    assert d['metrics']['map50'] != d['grafik_verisi'][-1]['metrics/mAP50(B)']


def test_restart_status_and_api_csv(history):
    work,job,model,result=history
    client=A.app.test_client()
    status=client.get('/api/egitim_pipeline/durum').json
    assert status['basarili'] and status['id']==job.name and status['gecen_sn']==4661
    response=client.get('/api/egitimler').json
    assert response['ozet']['tamamlanan']==1 and response['ozet']['son']['metrics']['map50']==.9513
    text=client.get('/api/egri.csv').get_data(as_text=True)
    assert '0,9513' in text and 'pipeline_100' in text and 'tamamlanan_epoch' in text
    assert client.get('/api/egitim/pipeline_100/epoch.csv').status_code==200
    assert client.get('/rapor').location=='/?tab=egitim#egitim-sonuclari'


def test_old_output_can_be_reconnected_without_training(history,tmp_path):
    _,_,model,_=history
    new=tmp_path/'newwork'
    E.kaynak_ekle(new,model.parent.parent)
    r=E.egitimleri_listele(new)[0]
    assert r['model']=='yolo11m.pt' and r['epoch_yapilan']==3
    assert r['olcum_kaynagi']=='dogrulama' and r['metrics']['map50']==.8
    # Without final test record, validation must not pretend to be final test.
    assert E.egitim_detay(new,r['id'])['grafik_verisi']


def test_imported_report_recovers_test_and_classes(history,tmp_path):
    _,_,model,_=history
    (model.parent.parent/'egitim_raporu.txt').write_text('Tarih: 2026-10-28 10:15:14\nTrain/Val/Test: {\'train\': 774, \'val\': 97, \'test\': 97}\nGENEL METRİKLER:\n  mAP50: 0.9513\n  mAP50-95: 0.6394\n  Precision: 0.9067\n  Recall: 0.9021\nSINIF BAZLI METRİKLER:\n  insan:\n    mAP50: 0.9191\n    Precision: 0.8868\n    Recall: 0.8320\nANALİZ:\n',encoding='utf-8')
    work=tmp_path/'recovered'
    E.kaynak_ekle(work,model)
    r=E.egitimleri_listele(work)[0]
    assert r['metrics']['map50']==.9513 and r['olcum_kaynagi']=='test'
    assert r['sinif_bazli']['insan']['recall']==.832
    assert r['veri_ozeti']['bolumler']['test']==97


def test_missing_csv_preserves_final_metrics(history):
    work,job,model,_=history
    (model/'results.csv').unlink()
    d=E.egitim_detay(work,job.name)
    assert d['metrics']['map50']==.9513 and d['epoch_yapilan'] is None
    assert d['grafik_verisi']==[] and d['grafik_mesaji']


def test_example_only_record_excluded(history):
    work,_,_,_=history
    yaz(work/'turlar'/'tur_001'/'sonuc.json',{'durum':'tamam','map50':.9,'p':.8,'r':.7,'sure_sn':10,'tur':1})
    assert len(E.egitimleri_listele(work))==1


def test_active_nested_metrics_and_same_test_guard(history):
    work,job,_,_=history
    run=work/'turlar'/'tur_002'
    yaz(run/'is.json',{'ayarlar':{'model':'yolo11n.pt'},'epochs':20})
    yaz(run/'sonuc.json',{'durum':'tamam','epoch_yapilan':8,'metrik':{'map50':.7,'map5095':.4,'p':0,'r':.6}})
    r=E.egitim_detay(work,'tur_002')
    assert r['metrics']['precision']==0 and r['epoch_yapilan']==8
    comparison=E.egitimleri_karsilastir(work,'tur_002',job.name)
    assert not comparison['karsilastirilabilir'] and comparison['uyari']


def test_duplicate_source_not_counted_twice(history):
    work,_,model,_=history
    E.kaynak_ekle(work,model)
    assert len(E.egitimleri_listele(work))==1


def test_admin_only_history_and_safe_artifacts(history):
    _,job,model,_=history
    client=A.app.test_client()
    assert client.get('/api/egitimler',headers={'Cf-Connecting-Ip':'1.2.3.4'}).status_code==403
    assert client.get('/api/egitim/pipeline_100/gorsel/best.pt').status_code==404
    assert client.get('/api/egitim/unknown/epoch.csv').status_code==404
    assert client.post('/api/egitimler/kaynak',json={'yol':''}).status_code==400


def test_record_survives_bom(history):
    work,job,_,result=history
    (job/'sonuc.json').write_text(json.dumps(result),encoding='utf-8-sig')
    assert E.egitimleri_listele(work)[0]['metrics']['map50']==.9513


def test_csv_epoch_is_authoritative(history):
    work,job,_,result=history
    yaz(job/'sonuc.json',dict(result,epoch_yapilan=100))
    assert E.egitimleri_listele(work)[0]['epoch_yapilan']==3


def test_report_only_import_without_csv(history,tmp_path):
    _,_,model,_=history
    (model/'results.csv').unlink()
    (model.parent.parent/'egitim_raporu.txt').write_text('GENEL METRİKLER:\n mAP50: 0.9513\n',encoding='utf-8')
    work=tmp_path/'report_only'
    E.kaynak_ekle(work,model.parent.parent)
    r=E.egitimleri_listele(work)[0]
    assert r['metrics']['map50']==.9513 and r['epoch_yapilan'] is None


def test_tasinan_calisma_klasorunde_tur_agirligi_bulunur(tmp_path):
    """Çalışma klasörü taşınınca durum.json eski mutlak yolu gösterir; ağırlık yeni kökte aranır."""
    eski = tmp_path / 'Downloads' / 'veri_calisma'
    yeni = tmp_path / 'Projeler' / 'veri_calisma'
    tur = yeni / 'turlar' / 'tur_006'
    pt = tur / 'egitim_dis' / 'weights' / 'best.pt'
    pt.parent.mkdir(parents=True)
    pt.write_bytes(b'w')
    yaz(tur / 'sonuc.json', {'durum': 'tamam'})
    eski_yol = str(eski / 'turlar' / 'tur_006' / 'egitim_dis' / 'weights' / 'best.pt')
    yaz(yeni / 'durum.json', {'turlar': [{'tur': 6, 'durum': 'tamam', 'agirlik': eski_yol, 'map50': .95,
                                          'dis': {'ad': 'x', 'agirlik': 'y'}}]})
    r = E.egitimleri_listele(yeni)[0]
    assert r['model_mevcut'] is True
    assert Path(r['model_yolu']) == pt


def test_tasinmis_yol_bulunamazsa_kayit_aynen_kalir(tmp_path):
    root = tmp_path / 'turlar' / 'tur_001'
    root.mkdir(parents=True)
    yok = str(tmp_path / 'baska' / 'tur_001' / 'egitim' / 'weights' / 'best.pt')
    assert E._tasinmis_yol(yok, root) == yok
    assert E._tasinmis_yol(None, root) is None


def test_olcum_turu_is_json_ezilse_de_ozetten_dusar(tmp_path):
    """is.json'da dis_model yoksa (sonraki bir iş ezmiş) tur kaydındaki 'dis' ölçümü belirler."""
    work = tmp_path / 'work'
    tur = work / 'turlar' / 'tur_006'
    pt = tur / 'egitim_dis' / 'weights' / 'best.pt'
    pt.parent.mkdir(parents=True)
    pt.write_bytes(b'w')
    yaz(tur / 'is.json', {'tur': 6})
    yaz(work / 'durum.json', {'turlar': [{'tur': 6, 'durum': 'tamam', 'agirlik': str(pt), 'map50': .95,
                                          'dis': {'ad': 'x', 'agirlik': 'y'}}]})
    liste = E.egitimleri_listele(work)
    assert liste[0]['olcum'] is True
    o = E.ozet(liste)
    assert o['toplam'] == 1 and o['tamamlanan'] == 0 and o['son'] is None

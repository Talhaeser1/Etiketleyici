"""Tam kare modelinin aktif öğrenmede yeniden kullanılması."""
from pathlib import Path
import sys
import json
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as A
from backend.cekirdek import durum as st


@pytest.fixture
def model(tmp_path, monkeypatch):
    weight=tmp_path/'best.pt';weight.write_bytes(b'metadata test only')
    cfg={'model':'yolo11m.pt','siniflar':['insan','tasit'],'imgsz':640}
    record={'id':'pipeline_1','durum':'tamam','model_mevcut':True,'model_yolu':str(weight),
            'ayarlar':cfg,'kok':str(tmp_path),'kaynak':'pipeline','model':'yolo11m.pt'}
    monkeypatch.setattr(A,'egitim_kayitlari',lambda *args:[record])
    monkeypatch.setattr(st,'DURUM',{})
    ayar={'model':'yolo11m.pt','parca':1024}
    monkeypatch.setattr(A,'ayarlar_oku',lambda:ayar)
    monkeypatch.setattr(A,'read_classes',lambda:['insan','tasit'])
    monkeypatch.setattr(A,'gpu_mesgul',lambda:None)
    return ayar,record,weight


def test_pipeline_weight_is_used_even_when_tile_size_differs(model):
    a,r,w=model
    b=A.egitim_baslangici(a,['insan','tasit'])
    assert b['egitilmis'] and b['agirlik']==str(w)
    assert b['tam_kare'] and b['imgsz']==640 and b['genislik']==0


@pytest.mark.parametrize('change',['classes','selected_model','missing','failed'])
def test_incompatible_record_not_used(model,change):
    a,r,w=model
    if change=='classes':r['ayarlar']['siniflar']=['tasit','insan']
    if change=='selected_model':a['model']='yolo11n.pt'
    if change=='missing':r['model_mevcut']=False
    if change=='failed':r['durum']='hata'
    assert not A.egitim_baslangici(a,['insan','tasit'])['egitilmis']


def test_inference_only_uses_existing_worker_without_training(model,monkeypatch):
    captured=[]
    monkeypatch.setattr(A,'tur_baslat',lambda manuel,dis=None:(captured.append(dis) or True,'ok'))
    c=A.app.test_client();resp=c.post('/api/mevcut_model_oneri',json={})
    assert resp.status_code==200
    assert captured[0]['agirlik']==str(model[2]) and captured[0]['genislik']==0
    assert captured[0]['tam_kare']
    assert c.post('/api/mevcut_model_oneri',json={},headers={'Cf-Connecting-Ip':'1.2.3.4'}).status_code==403


def test_inference_only_rejects_busy_or_missing_model(model,monkeypatch):
    c=A.app.test_client()
    monkeypatch.setattr(A,'gpu_mesgul',lambda:'Eğitim')
    assert c.post('/api/mevcut_model_oneri',json={}).status_code==409
    monkeypatch.setattr(A,'gpu_mesgul',lambda:None)
    model[1]['model_mevcut']=False
    assert c.post('/api/mevcut_model_oneri',json={}).status_code==400


def test_active_model_remains_reusable_after_tile_change(model,monkeypatch):
    a,r,w=model
    monkeypatch.setattr(A,'egitim_kayitlari',lambda *args:[])
    st.DURUM['son_basarili']={'model':a['model'],'siniflar':['insan','tasit'],'parca':640,'agirlik':str(w)}
    assert A.egitim_baslangici(a,['insan','tasit'])['agirlik']==str(w)


@pytest.mark.parametrize('suggest_only',[False,True])
def test_job_uses_checkpoint_and_correct_epoch_count(model,tmp_path,monkeypatch,suggest_only):
    a,r,w=model
    settings={k:v[1] for k,v in A.AYAR_TANIM.items()}
    settings.update(a,ilk_epoch=100,tur_epoch=7)
    monkeypatch.setattr(A,'ayarlar_oku',lambda:settings)
    monkeypatch.setattr(st,'CFG',dict(st.CFG,calisma=tmp_path/'work',images=tmp_path,labels=tmp_path))
    monkeypatch.setattr(st,'IS',{'proc':None})
    for key in ['ANALIZ','VIDEO','VE']:
        monkeypatch.setattr(st,key,{'proc':None})
    monkeypatch.setattr(A,'test_onayli',lambda:True)
    monkeypatch.setattr(A,'MIN_ETIKETLI',1)
    monkeypatch.setattr(A,'goruntu_adlari',lambda:['one.jpg','two.jpg'])
    monkeypatch.setattr(A,'etiketli_kume',lambda:{'one'})
    monkeypatch.setattr(A,'rol',lambda _: 'havuz')
    monkeypatch.setattr(A,'sinif_say_liste',lambda _: [1,0])
    monkeypatch.setattr(A,'durum_yaz',lambda:None)
    monkeypatch.setattr(A.subprocess,'Popen',lambda *args,**kwargs:object())
    (tmp_path/'one.txt').write_text('0 0.5 0.5 0.2 0.2\n')
    dis={**A.egitim_baslangici(settings,['insan','tasit']),'ad':'pipeline_1'} if suggest_only else None
    ok,msg=A.tur_baslat(True,dis=dis)
    assert ok,msg
    try:
        job=json.loads((tmp_path/'work/turlar/tur_001/is.json').read_text())
        if suggest_only:
            assert job['epochs']==0 and job['dis_model'] and job['tam_genislik']==0
            assert Path(job['baslangic_agirlik']).read_bytes()==w.read_bytes()
        else:
            assert job['epochs']==7 and job['sicak']
            assert job['baslangic_agirlik']==str(w)
        assert job['tahmin']==['two.jpg']
    finally:
        st.IS['log'].close()

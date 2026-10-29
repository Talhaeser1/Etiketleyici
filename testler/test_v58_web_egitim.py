"""Web route and original-resolution export regression tests."""
import time
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest
from PIL import Image
import app as A
from backend.api.egitim_pipeline import WEB_ISLER
from backend.cekirdek import durum as st
from backend.servisler.egitim.web_egitim import ayar_hazirla

@pytest.fixture
def dataset(tmp_path, monkeypatch, yama):
    images=tmp_path/'images';images.mkdir()
    labels=tmp_path/'labels';labels.mkdir()
    for i in range(20):
        Image.new('RGB',(80,48),(i,10,20)).save(images/f'{i}.png')
        (labels/f'{i}.txt').write_text('0 0.5 0.5 0.2 0.2\n')
    monkeypatch.setattr(st,'CFG',dict(st.CFG,images=images,labels=labels,calisma=tmp_path/'work'))
    yama('read_classes',lambda:['insan'])
    yama('gpu_mesgul',lambda:None,kaynak='backend.api.egitim_pipeline')
    WEB_ISLER.jobs.clear()
    return dict(images=str(images),labels=str(labels),cikti=str(tmp_path/'output'),oranlar=[.8,.1,.1],seed=42)

def wait(client, route):
    deadline=time.monotonic()+10
    while time.monotonic()<deadline:
        d=client.get(route).get_json()
        if not d['calisiyor']:return d
        time.sleep(.05)
    raise AssertionError('İş bitmedi')

def test_dataset_route_exports_without_changing_sources(dataset):
    client=A.app.test_client()
    sources={p:p.read_bytes() for k in ('images','labels') for p in Path(dataset[k]).iterdir()}
    r=client.post('/api/yolo_dataset_olustur',json=dataset)
    assert r.status_code==202,r.get_json()
    d=wait(client,'/api/yolo_dataset_olustur/durum')
    assert d['basarili'],d
    report=d['rapor']
    assert report['ozet']['bolumler']=={'train':16,'val':2,'test':2}
    assert Path(report['yaml_yolu']).exists()
    for src,content in sources.items():assert src.read_bytes()==content
    for p in (Path(dataset['cikti'])/'images').rglob('*.png'):
        assert p.read_bytes()==sources[Path(dataset['images'])/p.name]
    assert client.post('/api/yolo_dataset_olustur',json=dataset).status_code==400

def test_missing_path_is_actionable_not_404(dataset):
    dataset['images']='/path/does/not/exist'
    for route in ('/api/yolo_dataset_olustur','/api/egitim_pipeline'):
        r=A.app.test_client().post(route,json=dataset)
        assert r.status_code==400
        assert 'Görüntü klasörü' in r.get_json()['error']

@pytest.mark.parametrize('change',[{'oranlar':[-.1,.5,.6]},{'oranlar':[.5,.2,.2]},{'resize':640},{'mod':'depolama'}])
def test_bad_export_settings_rejected(dataset,change):
    with pytest.raises(ValueError):ayar_hazirla(dict(dataset,**change),{},['insan'])

def test_output_cannot_overlap_sources(dataset):
    dataset['cikti']=str(Path(dataset['images'])/'output')
    with pytest.raises(ValueError,match='ayrı'):ayar_hazirla(dataset,{},['insan'])

def test_pipeline_parameter_mapping_and_zero_values(dataset):
    d=ayar_hazirla(dict(dataset,model='custom.pt',patience=0,workers=0,epochs=2,imgsz=1280),{},['insan'],True)
    assert d['cikti_klasoru']==dataset['cikti'] and d['patience']==0
    assert A.app.test_client().get('/api/egitim_pipeline/durum').status_code==200
    assert A.app.test_client().post('/api/egitim_pipeline/iptal',json={}).status_code==409

def test_pipeline_failure_is_reported_not_404(dataset):
    r=A.app.test_client().post('/api/egitim_pipeline',json=dict(dataset,model='/missing/model.pt',epochs=1))
    assert r.status_code==202
    d=wait(A.app.test_client(),'/api/egitim_pipeline/durum')
    assert not d['basarili'] and d['hata']

def test_pipeline_end_to_end_with_fake_training(dataset,monkeypatch,tmp_path):
    """Real data export and report, only GPU/YOLO is replaced by a fake."""
    import types
    from backend.servisler.egitim.egitim_pipeline import EgitimPipeline
    class FakeYOLO:
        def __init__(self,path): self.callback=None
        def add_callback(self,name,cb):self.callback=cb
        def train(self,**kwargs):
            assert kwargs['imgsz']==1280 and kwargs['patience']==0
            self.trainer=types.SimpleNamespace(epoch=0,save_dir=tmp_path/'trained')
            self.callback(self.trainer)
            weights=self.trainer.save_dir/'weights';weights.mkdir(parents=True)
            (weights/'best.pt').write_bytes(b'fake')
        def val(self,**kwargs):
            assert kwargs['imgsz']==1280 and kwargs['split']=='test'
            return types.SimpleNamespace(names={0:'insan',2:'tasit'},box=types.SimpleNamespace(map=.4,map50=.6,mp=.7,mr=.8,ap_class_index=[2],ap50=[.6],p=[.7],r=[.8]))
    monkeypatch.setitem(sys.modules,'torch',types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda:False)))
    monkeypatch.setitem(sys.modules,'ultralytics',types.SimpleNamespace(YOLO=FakeYOLO))
    cfg=ayar_hazirla(dict(dataset,model=str(tmp_path/'my-model.pt'),imgsz=1280,patience=0,epochs=1),{},['insan'],True)
    events=[]
    result=EgitimPipeline(cfg,lambda *x:events.append(x)).calistir()
    assert result['basarili'],result
    assert Path(result['model_yolu']).is_relative_to(Path(dataset['cikti']))
    assert result['metrikler']['sinif_bazli']=={'tasit':{'mAP50':.6,'precision':.7,'recall':.8}}
    assert any(e[0]=='egitim' and e[3].get('epoch')==1 for e in events if len(e)>3)

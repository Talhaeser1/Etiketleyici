import json
import sys
sys.path.insert(0, r'C:\Users\Talha Eser\Downloads\proje\etiketleyici_v5_1')

from egitim_pipeline import egitim_baslat

config = {
    'images': r'C:\Users\Talha Eser\Downloads\testt3',
    'labels': r'C:\Users\Talha Eser\Downloads\testt3',
    'cikti_klasoru': r'C:\Users\Talha Eser\Downloads\testt3_yolo_train',
    'oranlar': [0.7, 0.2, 0.1],
    'seed': 42,
    'siniflar': ['insan', 'tasit'],
    'model': 'yolo11n.pt',
    'epochs': 2,
    'imgsz': 640,
    'batch': 8,
    'patience': 10,
    'workers': 0,
    'cihaz': 'cpu',
    'optimizer': 'auto',
    'lr0': 0.01,
    'freeze': 0,
    'augmentation': {}
}

def durum_cb(faz, yuzde, mesaj, detay):
    print(f'[{faz}] %{yuzde:.0f} - {mesaj} {detay or ""}')

sonuc = egitim_baslat(config, durum_cb)
print(json.dumps(sonuc, ensure_ascii=False, indent=2))
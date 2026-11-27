"""Seçim yöntemleri için tur boyunca önbellekli model çıktıları."""
from pathlib import Path

import numpy as np


def tutulan_olasiliklar(raw, conf=.05, iou=.7, classes=None, agnostic=False, max_det=300):
    """Ultralytics NMS indekslerinden tam ham sınıf skor vektörlerini döndür."""
    from ultralytics.utils.nms import non_max_suppression
    if not hasattr(raw, 'ndim') or raw.ndim != 3:
        raise RuntimeError('Ham YOLO başlık çıktısı bulunamadı')
    _, indices = non_max_suppression(raw.clone(), conf_thres=conf, iou_thres=iou,
                                     classes=classes, agnostic=agnostic, max_det=max_det,
                                     return_idxs=True)
    ids = indices[0].detach().cpu().tolist()
    return [raw[0, 4:, index].detach().float().cpu().tolist() for index in ids]


class Baglam:
    def __init__(self, etiketsiz, etiketli, model, rng, agirliklar_gecmis=(), topla='ort'):
        self.etiketsiz = list(etiketsiz)
        self.etiketli = list(etiketli)
        self.model = model
        self.rng = rng
        self.agirliklar_gecmis = list(agirliklar_gecmis)
        self.topla = topla
        self._cache = {}

    def _infer(self, files, transform=None, model=None):
        """NMS sonrası kutuyu ham başlık adayına güven/sınıf yakınlığıyla bağla."""
        import torch
        from PIL import Image, ImageEnhance, ImageFilter
        model = model or self.model
        output = {}
        head = model.model.model[-1]
        raw = []

        def hook(_module, _inputs, result):
            tensor = result[0] if isinstance(result, tuple) else result
            raw.append(tensor.detach() if hasattr(tensor, 'detach') else None)

        handle = head.register_forward_hook(hook)
        try:
            for file in files:
                source = file
                if transform in ('cevirme', 'olcek', 'bulaniklik', 'parlaklik'):
                    im = Image.open(file).convert('RGB')
                    if transform == 'cevirme':
                        from PIL import ImageOps
                        im = ImageOps.mirror(im)
                    elif transform == 'olcek':
                        from PIL import ImageOps
                        w, h = im.size
                        im = ImageOps.pad(im.resize((max(1, int(w*.83)), max(1, int(h*.83)))), (w, h))
                    elif transform == 'bulaniklik':
                        im = im.filter(ImageFilter.GaussianBlur(1.5))
                    else:
                        im = ImageEnhance.Brightness(im).enhance(1.25)
                    source = np.asarray(im)
                raw.clear()
                prediction = model.predict(source, conf=.05, verbose=False, batch=1)[0]
                boxes = prediction.boxes
                candidates = raw[-1] if raw else None
                if candidates is None:
                    raise RuntimeError('Ham sınıf olasılıkları alınamadı')
                args = model.predictor.args
                vectors = tutulan_olasiliklar(candidates, conf=args.conf, iou=args.iou,
                                               classes=args.classes, agnostic=args.agnostic_nms,
                                               max_det=args.max_det)
                if len(vectors) != len(boxes):
                    raise RuntimeError('NMS kutuları ham adaylarla eşleşmedi')
                found = []
                for box, probs in zip(boxes, vectors):
                    conf, cls = float(box.conf[0]), int(box.cls[0])
                    if cls >= len(probs):
                        raise RuntimeError('Ham sınıf olasılıkları alınamadı; bu model başlığı desteklenmiyor')
                    found.append({'xyxy': box.xyxy[0].cpu().tolist(), 'conf': conf,
                                  'sinif': cls, 'olasilik': probs})
                output[file] = found
        finally:
            handle.remove()
        return output

    def tahminler(self):
        if 'tahminler' not in self._cache:
            self._cache['tahminler'] = self._infer(self.etiketsiz + self.etiketli)
        return self._cache['tahminler']

    def tahmin_tta(self, donusum):
        if donusum not in self._cache:
            if donusum == 'komite':
                from ultralytics import YOLO
                models = [YOLO(p) for p in self.agirliklar_gecmis]
                results = [self._infer(self.etiketsiz, model=m) for m in models]
                self._cache[donusum] = {x: [z for result in results for z in result[x]] for x in self.etiketsiz}
            else:
                self._cache[donusum] = self._infer(self.etiketsiz, transform=donusum)
        return self._cache[donusum]

    def ozellik(self, tur):
        if tur in self._cache:
            return self._cache[tur]
        if tur == 'yolo':
            features = self._yolo_features()
        elif tur == 'dinov2':
            features = self._dino_features()
        else:
            raise ValueError(tur)
        self._cache[tur] = {name: vector / max(np.linalg.norm(vector), 1e-12) for name, vector in features.items()}
        return self._cache[tur]

    def _yolo_features(self):
        import torch
        layer = next((m for m in self.model.model.model if m.__class__.__name__ == 'SPPF'), None)
        if layer is None:
            raise RuntimeError('YOLO SPPF katmanı bulunamadı')
        captured = []
        handle = layer.register_forward_hook(lambda _m, _i, o: captured.append(o.detach().float().mean((2, 3)).cpu().numpy()[0]))
        try:
            result = {}
            for file in [*self.etiketsiz, *self.etiketli]:
                captured.clear()
                self.model.predict(file, verbose=False, batch=1)
                result[file] = captured[-1]
            return result
        finally:
            handle.remove()

    def _dino_features(self):
        import torch
        import torch.nn.functional as F
        from PIL import Image
        try:
            model = torch.hub.load('facebookresearch/dinov2', 'dinov2_vits14').eval()
        except Exception as exc:
            raise RuntimeError(f'DINOv2 yüklenemedi; yöntem atlandı: {exc}') from exc
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
        model.to(device)
        result = {}
        for file in [*self.etiketsiz, *self.etiketli]:
            rgb = np.asarray(Image.open(file).convert('RGB').resize((224, 224))).copy()
            tensor = torch.from_numpy(rgb).permute(2, 0, 1).float().unsqueeze(0).to(device) / 255
            tensor = (tensor - torch.tensor([.485, .456, .406], device=device)[None, :, None, None]) / torch.tensor([.229, .224, .225], device=device)[None, :, None, None]
            with torch.no_grad():
                result[file] = model(tensor).float().cpu().numpy()[0]
        return result

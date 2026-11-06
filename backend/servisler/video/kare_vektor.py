"""İsteğe bağlı görüntü temsilleri. Ağır bağımlılıklar yalnız kullanımda yüklenir."""
import numpy as np


def l2_normla(x):
    x = np.asarray(x, dtype=np.float32)
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def bellek_hatasi(e):
    return "out of memory" in str(e).lower() or "cuda error: memory" in str(e).lower()


def uyarlanan_batch(kareler, cikar, *, batch=16, iptal=None, bellek_bosalt=None):
    """Başarısız batch baştan denenir; başarılı örnekler tekrar hesaplanmaz."""
    i, sonuclar = 0, []
    while i < len(kareler):
        if iptal:
            iptal()
        try:
            x = cikar(kareler[i:i + batch])
        except RuntimeError as e:
            if not bellek_hatasi(e) or batch <= 1:
                raise
            batch = max(1, batch // 2)
            if bellek_bosalt:
                bellek_bosalt()
            continue
        if len(x) != len(kareler[i:i + batch]):
            raise ValueError("Vektör modeli her kare için bir vektör döndürmeli.")
        sonuclar.extend(l2_normla(x))
        i += len(x)
        if not len(x):
            raise ValueError("Vektör modeli boş sonuç döndürdü.")
    return np.asarray(sonuclar, dtype=np.float32), batch


class GoruntuVektoru:
    def __init__(self, ad, cihaz="cpu"):
        import torch
        self.torch, self.cihaz, self.ad = torch, cihaz, ad
        if ad == "dinov2":
            from transformers import AutoImageProcessor, AutoModel
            kimlik = "facebook/dinov2-small"
            self.isleyici = AutoImageProcessor.from_pretrained(kimlik)
            self.model = AutoModel.from_pretrained(kimlik).to(cihaz).eval()
            self.bilgi = {"model": kimlik, "revizyon": getattr(self.model.config, "_commit_hash", None),
                          "girdi": 224, "temsil": "CLS", "donusum": "resize224-imagenet-v1"}
        elif ad == "clip":
            import open_clip
            self.model, _, self.isleyici = open_clip.create_model_and_transforms("ViT-B-32", pretrained="openai")
            self.model = self.model.to(cihaz).eval()
            self.bilgi = {"model": "ViT-B-32", "revizyon": "openai", "girdi": 224,
                          "donusum": "open_clip-eval-v1"}
        else:
            raise ValueError("Bilinmeyen görüntü vektör modeli.")

    def __call__(self, kareler):
        from PIL import Image
        imgs = [Image.fromarray(k[:, :, ::-1]) for k in kareler]
        with self.torch.inference_mode():
            if self.ad == "dinov2":
                # DINOv2 ViT-S/14: 224 / 14 = 16 patch; tüm görüntüye bakar.
                inp = self.isleyici(images=imgs, return_tensors="pt", do_center_crop=False,
                                    size={"height": 224, "width": 224}).to(self.cihaz)
                x = self.model(**inp).last_hidden_state[:, 0]
            else:
                inp = self.torch.stack([self.isleyici(i) for i in imgs]).to(self.cihaz)
                x = self.model.encode_image(inp)
        return x.float().cpu().numpy()

    def bellek_bosalt(self):
        if self.torch.cuda.is_available():
            self.torch.cuda.empty_cache()


class YoloVektorHook:
    """Aktif YOLO'da SPPF çıktısını GAP ile toplar; başka model oluşturmaz.

    İlk predict (warmup/fuse) çağrısından sonra bağlanmalı. Her karede reset
    edilir; son çağrının sonucu alınır. Context çıkışında hook mutlaka silinir.
    """
    def __init__(self, model):
        self.model, self.handle, self.son = model, None, None
        self.katman = None

    def _calisan_ag(self):
        """Tahminin gerçekten geçtiği ağ. Ultralytics 8.4'te ilk predict, modeli AutoBackend içinde ayrı bir
        (füzyonlu) nesneye taşır; kanca `model.model`e bağlanırsa hiç tetiklenmez ("vektör alınamadı")."""
        arka = getattr(getattr(self.model, "predictor", None), "model", None)
        ic = getattr(arka, "model", None)
        return ic if hasattr(ic, "named_modules") else self.model.model

    def __enter__(self):
        aday = [(ad, m) for ad, m in self._calisan_ag().named_modules() if m.__class__.__name__ == "SPPF"]
        if not aday:
            raise ValueError("Aktif modelde desteklenen SPPF katmanı bulunamadı; Akıllı seç kullanılamıyor.")
        self.katman, modul = aday[-1]
        self.handle = modul.register_forward_hook(self._al)
        return self

    def _al(self, modul, girdiler, cikti):
        if not hasattr(cikti, "ndim") or cikti.ndim != 4:
            raise ValueError("YOLO SPPF çıktısı beklenen B×C×H×W biçiminde değil.")
        self.son = l2_normla(cikti.detach().float().mean(dim=(-2, -1)).cpu().numpy())

    def sifirla(self):
        self.son = None

    def al(self):
        if self.son is None or len(self.son) != 1:
            raise ValueError("Bu kare için YOLO omurga vektörü alınamadı.")
        return self.son[0].copy()

    def __exit__(self, *args):
        if self.handle is not None:
            self.handle.remove()
        self.son = None

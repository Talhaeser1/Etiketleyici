"""İsteğe bağlı, son Detect katmanı ile sınırlı TracInCP hesabı."""
import hashlib
import re
from pathlib import Path

import numpy as np


def checkpointler(tur_dizini, epochs):
    """Bellek hatası sonrası yeniden denemelerden yalnız son eğitim dizini seçilir."""
    dizinler = sorted((p for p in Path(tur_dizini).glob("egitim*/weights")
                       if p.parent.name[6:].isdigit()),
                      key=lambda p: int(p.parent.name[6:]))
    if not dizinler:
        return []
    return sorted((p for p in dizinler[-1].glob("epoch*.pt")
                   if re.fullmatch(r"epoch\d+", p.stem) and int(p.stem[5:]) > int(epochs) // 5),
                  key=lambda p: int(p.stem[5:]))


def checkpoint_ogrenme_oranlari(yollar, kayit):
    """epochN.pt sıfır, callback JSON anahtarı bir tabanlıdır."""
    return [float(np.mean(kayit[str(int(p.stem[5:]) + 1)])) for p in yollar]


def son_katman_parametreleri(model):
    """Detect başlığının cv2/cv3 dallarındaki son 1×1 Conv parametreleri."""
    import torch

    detect = model.model[-1]
    sonuc = []
    for dal in (detect.cv2, detect.cv3):
        for olcek in dal:
            conv = [m for m in olcek.modules() if isinstance(m, torch.nn.Conv2d) and m.kernel_size == (1, 1)]
            if not conv:
                raise ValueError("Detect dalında son 1×1 Conv bulunamadı")
            sonuc.extend(conv[-1].parameters())
    return sonuc


def ornek_gradyani(model, batch):
    """Omurgayı dondurup yalnız başlığın son Conv ağırlık/bias gradyanını döndürür."""
    import torch
    from types import SimpleNamespace
    from ultralytics.cfg import DEFAULT_CFG_DICT

    # Kurulu Ultralytics sürümünde checkpoint model.args dict, kayıp nesnesi ise özellik erişimi bekliyor.
    if isinstance(model.args, dict):
        model.args = SimpleNamespace(**(DEFAULT_CFG_DICT | model.args))
    for p in model.parameters():
        p.requires_grad_(False)
    params = son_katman_parametreleri(model)
    for p in params:
        p.requires_grad_(True)
    model.train()
    kayip, _ = model.loss(batch)
    grad = torch.autograd.grad(kayip.sum(), params, allow_unused=False)
    return torch.cat([g.detach().flatten().float().cpu() for g in grad]).numpy()


def tracin_skor(sorgu_gradyanlari, egitim_gradyanlari, lr):
    """Checkpoint başına η × eğitim/sorgu iç çarpımları; skorlar olasılık değildir."""
    q = np.asarray(sorgu_gradyanlari, dtype=np.float32)
    g = np.asarray(egitim_gradyanlari, dtype=np.float32)
    eta = np.asarray(lr, dtype=np.float32)
    if g.ndim != 3 or q.shape != (g.shape[0], g.shape[2]) or eta.shape != (g.shape[0],):
        raise ValueError("TracInCP boyutları uyuşmuyor")
    katkilar = np.einsum("knd,kd->kn", g, q) * eta[:, None]
    return katkilar.sum(axis=0), katkilar


def dallari_normalize_et(vektorler, kutu_boyutu):
    """Kutu ve sınıf dalları iç çarpımda eşit ölçeğe gelsin."""
    a = np.asarray(vektorler, dtype=np.float32).copy()
    for bolum in (a[..., :kutu_boyutu], a[..., kutu_boyutu:]):
        norm = np.linalg.norm(bolum, axis=-1, keepdims=True)
        bolum /= np.maximum(norm, 1e-12)
    return a


def onbellek_anahtari(checkpointler, etiketler):
    """Checkpoint içeriği ve etiket mtime/boyutu değişince anahtar değişir."""
    h = hashlib.sha256()
    for yol in [*checkpointler, *etiketler]:
        p = Path(yol)
        h.update(str(p.resolve()).encode())
        if not p.exists():
            h.update(b"yok")
            continue
        s = p.stat()
        h.update(f"{s.st_mtime_ns}:{s.st_size}".encode())
        if p.suffix == ".pt":
            with p.open("rb") as f:
                for blok in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(blok)
    return h.hexdigest()


def spearman_uyumu(katkilar):
    """Checkpoint çiftlerinin en düşük sıra uyumu; sabit sıra belirsiz sayılır."""
    a = np.asarray(katkilar)
    if len(a) < 2 or a.shape[1] < 2:
        return None
    sira = np.argsort(np.argsort(a, axis=1), axis=1).astype(float)
    uyum = [np.corrcoef(sira[i], sira[j])[0, 1]
            for i in range(len(sira)) for j in range(i + 1, len(sira))]
    return float(np.nanmin(uyum)) if np.isfinite(uyum).all() else None

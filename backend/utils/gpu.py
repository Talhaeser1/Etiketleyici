"""Ekran kartı yardımcıları: meşguliyet kontrolü ve nvidia-smi çıktısı ayrıştırma. Refactor Adım 4'te app.py'den taşındı."""


def _gpu_sayi(parts, index):
    try: return float(parts[index])
    except (IndexError, ValueError): return None


def gpu_mesgul(pipeline_aktif, egitim, analiz, video, video_etiket):
    """Ekran kartını kullanan bir iş var mı? Eğitim, analiz, video testi ve videoyu etiketle aynı anda çalışmaz.
    pipeline_aktif: web eğitim pipeline'ı sürüyor mu diye soran fonksiyon (yoksa None).
    egitim, analiz, video, video_etiket: iş sözlükleri; "proc" None değilse iş sürüyor.
    Döner: işin adı ya da None."""
    if pipeline_aktif and pipeline_aktif():
        return "eğitim pipeline"
    if egitim["proc"] is not None:
        return "eğitim"
    if analiz["proc"] is not None:
        return "Kılavuz analizi"
    if video["proc"] is not None:
        return "video testi"
    if video_etiket["proc"] is not None:
        return "videoyu etiketle"
    return None

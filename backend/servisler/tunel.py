"""
Cloudflare hızlı tüneli (Quick Tunnel): programı internete güvenli bir https:// adresiyle açar.

Hesap ya da kayıt gerekmez. cloudflared programı bilgisayardaki 5000 portuna bağlanır ve Cloudflare rastgele
bir adres verir (ör. https://kirmizi-elma-1234.trycloudflare.com). Bağlantı şifrelidir; bilgisayarda port
açmak ya da modem ayarı yapmak gerekmez.

Not: adres her açılışta değişir. Etiketçi linklerindeki gizli anahtar değişmez, yalnızca baştaki adres değişir;
program yeni adresle linkleri kendisi yeniden üretir. Kalıcı bir adres için Cloudflare hesabıyla adlandırılmış
tünel kurulabilir (bu sürümde yok).

cloudflared nerede aranır: PATH, program klasörü (cloudflared.exe).
Kurulum (PowerShell):  winget install --id Cloudflare.cloudflared
"""
import atexit
import re
import shutil
import subprocess
import threading
from pathlib import Path

ADRES_DESENI = re.compile(r"https://[-a-z0-9]+\.trycloudflare\.com")
DURUM = {"durum": "kapali", "adres": None, "mesaj": None}


def bul(klasor):
    for aday in (shutil.which("cloudflared"), Path(klasor) / "cloudflared.exe", Path(klasor) / "cloudflared"):
        if aday and Path(aday).exists():
            return str(aday)
    return None


def baslat(klasor, port):
    """cloudflared'ı arka planda başlatır; çıktısından adresi okuyup DURUM'a yazar."""
    exe = bul(klasor)
    if not exe:
        DURUM.update(durum="hata", mesaj="cloudflared bulunamadı. Kurmak için PowerShell'de: "
                                         "winget install --id Cloudflare.cloudflared  (sonra terminali kapatıp yeniden aç)")
        print("[Tünel] " + DURUM["mesaj"])
        return
    DURUM.update(durum="baslatiliyor", mesaj="Cloudflare'e bağlanılıyor...")
    try:
        surec = subprocess.Popen([exe, "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                 encoding="utf-8", errors="replace")
    except OSError as e:
        DURUM.update(durum="hata", mesaj=f"cloudflared başlatılamadı: {e}")
        print("[Tünel] " + DURUM["mesaj"])
        return
    atexit.register(lambda: surec.poll() is None and surec.terminate())

    def oku():
        for satir in surec.stdout:
            m = ADRES_DESENI.search(satir)
            if m and DURUM["adres"] != m.group(0):
                DURUM.update(durum="acik", adres=m.group(0), mesaj=None)
                print(f"\n[Tünel] Açık: {m.group(0)}\n        Etiketçi linklerini Model ve eğitim sekmesinden kopyala.\n")
        DURUM.update(durum="hata", adres=None, mesaj="Tünel kapandı. Programı yeniden başlat.")
        print("[Tünel] " + DURUM["mesaj"])

    threading.Thread(target=oku, daemon=True).start()

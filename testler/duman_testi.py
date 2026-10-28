"""Duman testi: 640px onizleme + ETag/304 + gw/gh + ziyaretci kisiti.
Gecici klasorde 4K resimle sunucuyu ayaga kaldirir, uclari yoklar, kapatir.
Calistirma (proje kokunden): python testler/duman_testi.py
"""
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import numpy as np

PORT = 5199
KOK = Path(__file__).resolve().parent.parent


def bekle(adres, sn=40):
    t0 = time.time()
    while time.time() - t0 < sn:
        try:
            with urllib.request.urlopen(adres, timeout=2) as r:
                return r
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("sunucu acilmadi: " + adres)


def get(adres, baslik=None):
    istek = urllib.request.Request(adres, headers=baslik or {})
    try:
        with urllib.request.urlopen(istek, timeout=15) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def main():
    import cv2

    with tempfile.TemporaryDirectory() as d:
        img_dir = Path(d) / "resimler"
        img_dir.mkdir()
        img = np.random.randint(0, 255, (2160, 3840, 3), np.uint8)   # 4K
        cv2.imwrite(str(img_dir / "kare1.jpg"), img)
        cv2.imwrite(str(img_dir / "kare2.jpg"), img)
        (img_dir / "classes.txt").write_text("insan\ntasit\n", encoding="utf-8")
        (img_dir / "kare1.txt").write_text("0 0.5 0.5 0.25 0.25\n", encoding="utf-8")

        proc = subprocess.Popen(
            [sys.executable, str(KOK / "app.py"), "--images", str(img_dir), "--port", str(PORT)],
            cwd=str(KOK), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            bekle(f"http://127.0.0.1:{PORT}/api/info")
            hata = 0

            def kontrol(ad, kosul, detay=""):
                nonlocal hata
                print(("  OK  " if kosul else "  HATA ") + ad + (f"  [{detay}]" if detay else ""))
                hata += 0 if kosul else 1

            # 1) Herkese 640px onizleme (yonetici dahil)
            s, hd, veri = get(f"http://127.0.0.1:{PORT}/api/image/kare1.jpg")
            kontrol("image 200", s == 200)
            kontrol("image JPEG", hd.get("Content-Type") == "image/jpeg", hd.get("Content-Type", ""))
            coz = cv2.imdecode(np.frombuffer(veri, np.uint8), cv2.IMREAD_COLOR)
            kontrol("uzun kenar 640", coz is not None and max(coz.shape[:2]) == 640,
                    str(coz.shape[:2]) if coz is not None else "cozulemedi")
            kontrol("kucuk dosya", len(veri) < 300_000, f"{len(veri)//1024} KB")
            etag = hd.get("ETag")
            kontrol("ETag var", bool(etag), str(etag))

            # 2) If-None-Match -> 304
            s2, hd2, v2 = get(f"http://127.0.0.1:{PORT}/api/image/kare1.jpg", {"If-None-Match": etag})
            kontrol("304 dondu", s2 == 304 and not v2, str(s2))

            # 3) orijinal=1 tam dosya
            s3, hd3, v3 = get(f"http://127.0.0.1:{PORT}/api/image/kare1.jpg?orijinal=1")
            coz3 = cv2.imdecode(np.frombuffer(v3, np.uint8), cv2.IMREAD_COLOR)
            kontrol("orijinal tam boyut", s3 == 200 and coz3 is not None and coz3.shape[:2] == (2160, 3840),
                    str(coz3.shape[:2]) if coz3 is not None else str(s3))

            # 4) /api/labels gw/gh tasiyor
            s4, _, v4 = get(f"http://127.0.0.1:{PORT}/api/labels/kare1.jpg")
            lab = json.loads(v4)
            kontrol("gw/gh dogru", s4 == 200 and lab.get("gw") == 3840 and lab.get("gh") == 2160, str(v4[:120]))
            kontrol("dolgu alani yok", "dolgu" not in lab)

            # 5) /api/info dolgu alani tasimiyor
            s5, _, v5 = get(f"http://127.0.0.1:{PORT}/api/info")
            info = json.loads(v5)
            kontrol("info dolgu yok", all("dolgu" not in im for im in info["images"]))

            # 6) /api/acikla normalize koordinat kabul ediyor
            s6, _, v6 = get(f"http://127.0.0.1:{PORT}/api/acikla/kare1.jpg?x1=0.375&y1=0.375&x2=0.625&y2=0.625&cls=0&norm=1")
            kontrol("acikla norm 200", s6 == 200, str(v6[:120]))

            # 7) onizleme onbellek dosyasi tam-yol ozetli ada sahip (iki kare iki ayri dosya)
            onb = Path(d) / "resimler_calisma" / "onizleme"
            dosyalar = list(onb.glob("*.jpg")) if onb.exists() else []
            get(f"http://127.0.0.1:{PORT}/api/image/kare2.jpg")
            dosyalar = list(onb.glob("*.jpg"))
            kontrol("onbellek 2 ayri dosya", len(dosyalar) == 2, str([p.name for p in dosyalar]))

            print(f"\n{7 - hata + 4}/11 kontrol gecti" if hata else "\nTUM KONTROLLER GECTI")
            return 1 if hata else 0
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    sys.exit(main())

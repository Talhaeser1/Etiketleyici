# Proje özeti (Token Optimizer onboarding — kullanıcı adına yönetici doldurdu)

- Uygulama türü: Web uygulaması (YOLO etiketleme aracı; MYO öğrencileri için)
- Dil/teknoloji: Python (Flask arka uç, Ultralytics YOLO, PyTorch) + vanilla JavaScript ön yüz; testler pytest + Playwright (testler/e2e, `-m e2e`)
- Platform: Windows 11 masaüstü, RTX 3050 6 GB; `python run.py` ile yerel sunucu
- Kullanıcılar: tek yönetici + isteğe bağlı etiketçiler (tünel)
- Kısıtlar: ayrıntılı kurallar proje kökündeki claude.md'de; gerçek veri klasörü (Downloads/testt3) yalnız okunur
- Çalışma düzeni: kodu Codex (`--profile kod`/`hizli`) ve OpenCode ücretsiz modelleri yazar; Claude yalnız yönetir ve doğrular

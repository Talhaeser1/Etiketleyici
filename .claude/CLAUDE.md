# Proje özeti (Token Optimizer onboarding — kullanıcı adına yönetici doldurdu)

Oturum başında oku: proje kökündeki `AGENTS.md` (ortak giriş noktası), `hafiza/README.md` ve
`hafiza/02-kullanici-tercihleri.md`. Aşağıdaki üç satır bu dosyaları Claude Code'a kendiliğinden yükletir;
yüklenmemişlerse elle oku.

@../AGENTS.md
@../hafiza/README.md
@../hafiza/02-kullanici-tercihleri.md

- Uygulama türü: Web uygulaması (YOLO etiketleme aracı; MYO öğrencileri için)
- Dil/teknoloji: Python (Flask arka uç, Ultralytics YOLO, PyTorch) + vanilla JavaScript ön yüz; testler pytest + Playwright (testler/e2e, `-m e2e`)
- Platform: Windows 11 masaüstü, RTX 3050 6 GB; `python run.py` ile yerel sunucu
- Kullanıcılar: tek yönetici + isteğe bağlı etiketçiler (tünel)
- Kısıtlar: ayrıntılı kurallar proje kökündeki claude.md'de; gerçek veri klasörü (`D:\testt3`; eski belgelerde Downloads/testt3) yalnız okunur
- Çalışma düzeni: kodu Codex ve OpenCode ücretsiz modelleri yazar; Claude yalnız yönetir ve doğrular. (Eski makinedeki Codex `--profile kod`/`hizli` profilleri bu makinede tanımlı değil: `hafiza/07-ajan-calisma-duzeni.md` §3.)

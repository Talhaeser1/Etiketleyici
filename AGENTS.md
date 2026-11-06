# Ajan kuralları (Codex, OpenCode, Claude)

Proje kuralları `claude.md` dosyasındadır; önce onu oku ve uy. Bu dosya yalnız token tasarrufu kurallarını ekler.

- Dosyanın tamamını okumadan önce `rg` ile ara; yalnız ilgili satır aralığını oku.
- Bütün projeyi tarama; yalnız görevle ilgili klasörlere bak.
- Dosyayı baştan yazma; yalnız gereken satırları değiştir.
- Büyük kod bloklarını ve değişmeyen kodu yanıtta tekrarlama.
- Önce ilgili testleri çalıştır; tam takımı (`python -m pytest testler -q`) yalnız değişiklik bitince çalıştır.
- Komut çıktısını kısalt (`| tail -20`, `-q`); uzun günlükleri bağlama yapıştırma.
- Son yanıt kısa olsun: değişen dosyalar, neden, test sonucu, kalan sorunlar.
- Gerçek veri klasörüne (`veri_klasoru.json`'daki yol) asla yazma.

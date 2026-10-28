# Etiketleme UX Raporu

## Değişen dosyalar
- `static/index.html`: Undo/Redo stack, klavye kısayolları, kaydetme öncesi kalite kontrolü, periyodik snapshot

## Korunan fonksiyonlar
- Canvas çizim mantığı, YOLO txt formatı, kaydetme sistemi, API endpointleri, video/takip sistemleri değişmedi.

## Yeni özellikler
- Undo (Ctrl+Z) / Redo (Ctrl+Y)
- Kısayollar: Ctrl+S (kaydet), Delete/Backspace (seçili kutuyu sil), A (önceki), Space/D (sonraki), 1-9 (sınıf seç)
- Kalite kontrolü: NaN, sıfır boyut, görüntü dışı, çok küçük kutu uyarıları
- Periyodik snapshot (400ms) ile history takibi

## Test sonucu
- pytest: 107/107 geçti
- py_compile: OK (frontend JS; Python değişmedi)

## Kullanım açıklaması
Etiketleme ekranında klavye kısayolları ve undo/redo aktif. Kaydetmeden önce kalite kontrolü uyarısı gösterilir.  
Created file successfully: ETIKETLEME_UX_RAPORU.md
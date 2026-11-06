# 15 — H ve I kendi kendine denetim

Kaynaklar: `gece/H.md`, `gece/I.md` ve `git log 1c3b4da..HEAD` (H: `dbc6349`, `da4ac38`, `8df0ada`; I: `9047d85`). Gerçek veri yalnız okundu; tarayıcı denemesi geçici veri kopyasıyla yapıldı.

| Madde | Bulgular ve doğrulama |
| --- | --- |
| H1 dHash | Eski kaydırıcı en çok 20 bit gösteriyordu; seçili örnekte fark 23 bit olduğundan karar hiç değişemiyordu. `dbc6349` üst sınırı 64'e çıkarmış ve karar metnini/kırmızı-yeşil vurguyu kaydırıcı girdisine bağlamış. Canlı tarayıcıda 23 bitlik örnek için eşik 0 → “FARKLI kare”, 64 → “AYNI kare sayılır” görüldü. İki 8×8 parmak izi ve farklı bit vurgusu var. |
| H2 Akıllı seç | Küçük resimler, model kararsızlığı çubuğu, oynat/duraklat/adım düğmeleri, tek cümlelik açıklama ve sade ağırlık adları var. Formül ve “D²” arayüzde görünmüyor. Az hareket tercihinde oynat gizleniyor, geçişler kapanıyor; adım düğmesi çalışmaya devam ediyor. Denetimde “Benzer, atlanır” görünen karenin sonraki adımda seçilebildiği bulundu; seçim sırası benzerleri dışlayacak ve soluklaştırma önceki bütün seçimlere bakacak biçimde düzeltildi, Node davranış testi eklendi. |
| H3 Çelişenler | Başlangıçta orta kutu gizli, orta kare açıkça çelişki olarak işaretli. Veri setindeki tek gerçek kare beş kez kullanılıyor; “Örnek canlandırma · kullanılan model: yok” ve “Gerçek model sonucu değildir” yazıyor. Canlı tarayıcıda çelişki işareti ve “etiketlenmeye değer” açıklaması görüldü. Yakın görünüm ve az hareket için animasyon kapatma kuralı mevcut. |
| I ısı haritası | `9047d85` ile `drise.hesapla`, servis ve API varsayılanı 200; arayüzde 200 seçili, 500/1000/2000 seçenekleri korunuyor. `test_g3_drise.py` varsayılanı ve 500 isteğini denetliyor. |

H için mevcut ekran görüntüleri `docs/gece-raporu/ekran/h-*.png` altında. Bu denetimde canlı tarayıcıyla H1 ve H3 yeniden kontrol edildi. H2 düzeltmesinin seçim sırası Node testiyle doğrulandı.

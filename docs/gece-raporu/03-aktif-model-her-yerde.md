# 1. Ne yapıldı

Model sekmesinde seçtiğin modelin işlere nasıl gittiğini kodda takip ettim. Hazır model seçilince eski eğitim dosyasına geçebilen yolu düzelttim. Artık hazır, tur veya kütüphane modelini açıkça seçtiğinde yeni eğitim ve eğitimsiz öneri bu seçimi kullanır.

Önerilerin yanına model adı, kimliği ve dosyanın SHA-256 özeti kaydediliyor. SHA, aynı dosyanın başka klasördeki kopyasını da tanımaya yarar. Öneriler başka modelden geldiyse etiketleme yönetici ekranında “Öneriler eski modelden (<ad>). Yeni modelle yenile” çubuğu çıkar. Düğme mevcut eğitimsiz ölçüm işini açar. İş boyunca düğme bekleme durumunu gösterir.

Kendi modelini ekle bölümü artık gerçekten kütüphaneye ekler. Dosya yükleme ve yol girme çalışır; tam kare/parçalı, imgsz ve genişlik saklanır. Liste yenilenir. Sınıflar eşleşmiyorsa açık uyarı gösterilir. Altı bölüm aynı küçük model rozeti bileşenini kullanır.

| İş | Kodda nereden model alıyor | Durum | Düzeltme |
|---|---|---|---|
| Etiket önerileri | `api/etiketleme.get_labels` → `st.DURUM["tahmin"]` içindeki son tahmin dosyaları | Eski önerinin kaynağı görünmüyordu | `tur_sonucunu_isle` kimlik/ad/SHA kaydeder; `tahmin_model_durumu` aktif ağırlığı karşılaştırır; çubuk yenilemeyi sunar |
| Eğitmeden etiket öner | `api/egitim.mevcut_model_oneri` → `tur.egitim_baslangici` → `aktif.oku/egitim_agirligi` | Tur/kütüphane uygundu; açık hazır seçim eksikti | Hazır seçim yolu önce döner ve mevcut `tur_baslat(dis=...)` ölçüm işiyle çalışır |
| Video etiketleme | `api/video_etiket.video_etiket_baslat` → `aktif.agirlik()` → işin `agirlik/model_meta` alanları | Uygun | Davranış korundu; iş dosyasına seçilen yolun geçtiği test edildi |
| Kare çıkarma/seçme | `api/kare_secim.baslat` → `aktif.agirlik()` → işin `model` alanı → `isciler/kare_secim` | Uygun | Akıllı, çelişen, az sınıf ve diğer yöntemlerin ön etiketleri aynı aktif modeli kullanır; iş aktarımı test edildi |
| SAHI aktif modeli kullan | `index.html` aktif model yolunu alıyordu; `api/sahi.api_sahi_tahmin` istek yolunu kullanıyordu | Seçim değişirse yol eski kalabiliyordu | `aktif_model` işaretiyle sunucuda iş başlangıcında `aktif.agirlik()` çözülür; elle dosya seçimi korunur |
| Yeni aktif öğrenme turu | `tur.egitim_baslangici` → `aktif.oku/egitim_agirligi` | Hazır seçim eski eğitim aramasına düşebiliyordu | Açık hazır seçim aramadan önce kullanılır; iş sırasında yapılan yeni seçim tur sonunda korunur |

# 2. Hangi dosyalar değişti

- `backend/api/egitim.py`, `etiketleme.py`, `modeller.py`, `sahi.py` ve bu klasörün `README.md` dosyası.
- `backend/servisler/aktif_ogrenme/model_etiket.py`, `README.md`.
- `backend/servisler/egitim/tur.py`, `README.md`.
- `frontend/index.html`, `model-secici.js`, `tasarim.css`, `README.md`.
- `testler/test_a2_aktif_model.py`, `testler/README.md`.
- `docs/CHANGELOG.md`, `FEATURES.md`, `TESTING.md`, `BUG_HISTORY.md`, `README.md`.
- Bu rapor ve `docs/gece-raporu/README.md`.

# 3. Nasıl denendi ve sonuç

A2 için 19 pytest regresyonu geçti. JSON ve dosya yükleme metası; üç model kaynağıyla yeni tur/öneri; öneri SHA kaydı, model değişimi ve aynı dosya kopyası; video ve kare seçimi iş dosyaları; SAHI aktif modeli; yeni seçimin korunması sınandı. İlk ilgili mevcut test grubunda 63 test geçti.

`python -m pytest testler -q`: **327 geçti, 1 atlandı**, 176,42 saniye. Test hatası yok. Mevcut `.pytest_cache` klasörüne yazılamadığı için bir önbellek uyarısı var; test sonuçlarını etkilemedi.

`model-secici.js` ve index.html içindeki bir inline script Node sözdizimi kontrolünden geçti. Arayüz için kaynak sözleşmesi kontrolü var; gerçek tarayıcıda görsel kontrol yapılmadı. İş aktarımı testlerinde süreçler taklit edildi; bunlar GPU'da gerçek eğitim testi değildir.

İlk tam koşuda Windows genel geçici dizinine erişim hatası oluştu. Ayrı tanı koşusunda dataset dışa aktarma testinin 10 saniyelik süresi doldu. Son koşu için `PYTEST_DEBUG_TEMPROOT` izinli `abdul_test_model` klasörüne yönlendirildi. Gerçek veri klasörüne yazılmadı, commit yapılmadı.

# 4. Verdiğim kararlar ve emin olmadığım yerler

- Yeni iş türü ve yeni URL eklemedim. Yenileme mevcut `/api/mevcut_model_oneri` işini kullanır. Test seti onayı ve GPU meşgul kontrolü devam eder. Etiketçi izin listesi genişletilmedi; yenileme yönetici işlemidir.
- Eski önerileri kendiliğinden silmedim veya yeniden üretmedim. Kullanıcı uyarıyı görür ve yenilemeyi başlatır. Eski kayıtta model metası yoksa son başarılı ağırlıkla karşılaştırılır; kaynak bulunamazsa güvenli biçimde eski/bilinmeyen sayılır.
- Dosya kimliği olarak tam SHA-256 kullanıldı. Aynı ağırlığın başka klasördeki kopyası farklı model sayılmaz. Çıkarım ayarı değişimini model değişimi olarak değerlendirmek bu göreve dahil edilmedi.
- İşler başladıkları modelle tamamlanır. İş sürerken model değişirse sonraki işler yeni seçimi kullanır. Tamamlanan eğitim daha yeni bir seçimi ezmez.
- Kütüphaneye ekleme artık yalnızca ekler; kendiliğinden model seçmez veya tahmin başlatmaz. Kullanıcı yeni modeli listeden seçer, isterse eğitimsiz öneriyi çalıştırır.
- Hiç açık seçim yapılmamış eski projelerde eğitim geçmişi arama davranışı geriye uyumluluk için korundu. Açık seçim her zaman önceliklidir.
- Çeşitli kare seçiminin görsel benzerlik hesabı DINOv2/CLIP kullanır; bu, YOLO seçiminin alternatifi değildir. Seçilen karelerin YOLO ön etiketleri yine aktif modelden gelir. Bulanıklık/tekrar ölçümleri YOLO gerektirmez. Ham video önizlemesi de çıkarım yapmaz.
- Tarihsel tur karşılaştırması için kalan `/api/video/<vid>/baslat` video testi belirli turu ölçer; güncel Video etiketleme akışı `/api/video_etiket/baslat` üzerinden aktif modeli kullanır.
- Başlangıçta `git diff` boştu; A1 değişiklikleri mevcut tabanda bulunuyordu. `cikarim.py`, sınıf uyumu ve kütüphane akışını koddan okudum. İşçilere durum/API/Flask bağımlılığı eklenmedi; mevcut dosyaların satır sonları korundu.

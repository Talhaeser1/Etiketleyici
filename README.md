# Etiketleyici — Drone Görüntü Etiketleme Uygulaması ve XAI Tabanlı Aktif Öğrenme Araştırma Kodu

> **Arşiv deposu (private)**, 2026-11-28. Kaynak: `Desktop\etiketleyiciProje\etiketleyicianasürüm`.
> Depo **109 commit**, **6 dal** ve **6 etiket** (`geri-donus-20261125-*`) ile birlikte tam geçmişiyle kopyalandı.
> Kaynak depoda ve onun worktree'lerinde (`etiketleyici_deney_20261107`, `gereksiz/*`) hiçbir değişiklik yapılmadı.
> `yedek_git_disi_20261125\tum_dallar_ve_etiketler.bundle` dosyasındaki bütün referansların bu depoda bulunduğu doğrulandı.

## Bu depo nedir?
Bu depoda iki şey bir arada duruyor:
1. **Yazılım:** Drone videolarından kare çıkaran ve insan/taşıt etiketleyen bir web uygulaması (`backend/`, `frontend/`, `run.py`).
2. **Araştırma:** XAI tabanlı aktif öğrenme yöntemlerinin kodu ve günlükleri.
   - Seçim yöntemleri; 100→100 deney işçisi
   - AL Laboratuvarı sayfası
   - 50 yöntemli AL turnuvası (`al_turnuva/`)
   - Literatür (`mdler/al_literatur/`, `makalebuldum.md`, `docs/literatur/`)
   - Makale sitesi (`docs/makale-sitesi/`)
   - Gece raporları (`docs/gece-raporu/`)
   - Araştırma hafızası (`hafiza/`)

Deney **çıktıları** ayrı bir depoda: `xai-aktif-ogrenme-deneyleri`.

## Dallar
| Dal | Durum |
|---|---|
| `master` | Ana dal. Son commit: 2139570, 2026-11-25. Bu README ve `arsiv_ek/` en üste eklendi. |
| `deney-2026-11-07` | **master'da olmayan 4 commit içeriyor** (D1 özgün seçim yöntemleri DKS/ÖTS/OSS, D2 DINOv2, D3 TracIn etki tahmini, D6 tekil havuz + çok turlu seçim + eşli istatistik). **Birleştirilmedi.** |
| `gece-2026-11-06`, `gece-c-arka`, `worktree-agent-*` | master'a birleştirilmiş eski ajan/gece dalları |
| `arsiv/kaynak-calisma-agaci-20261128` | **Arşivleme sırasında eklendi.** Kaynak klasörde commit edilmemiş 81 değişikliği ve 129 izlenmeyen dosyayı (AL turnuvası, AL-Lab atlas dersleri, hafıza dosyaları, GECE/ONLINE raporları) master'ın üzerine anlık görüntü olarak içeriyor. |

## Araştırma özeti
Kaynak: `hafiza/05-denenen-yontemler.md`. Bu dosyanın en güncel hâli `arsiv/kaynak-calisma-agaci-20261128` dalında.

| # | Deney | Sonuç |
|---|---|---|
| D-01 | SAHI denemesi | Belirsiz. Yalnızca kutu sayısı ölçüldü. |
| D-02 | **XAI pilot A/B/C/D** (2026-11-04, tek seed) | B belirsizlik .592 vs A rastgele .542 mAP50-95. **Pilot**; kanıt sayılmıyor. |
| D-03, D-04 | testt3 seçim ayrımları | **Yarım kaldı.** |
| D-05 | rastgele_200 | Karşılaştırma kolu yok. |
| D-06 | testt3 YOLOv8n referans modeli | mAP50-95 .653. Değerlendirmenin val üzerinde mi test üzerinde mi yapıldığı doğrulanmadı. |
| D-07, D-08 | 100→100 duman / kısa (3 tekrar × 5 kol) | **Başarısız.** Kollar ayırt edilemedi. |
| D-09, D-10 | SAHI doğruluğu | **Başarısız** (ölçek uyumsuzluğu). |
| D-11 | 9 yöntem × 3 tekrar | **Tamamlanmadı** (kullanıcı durdurdu). |
| D-12, D-13 | `deney_makale_seed42`, `deney_xai_v3_kisa_seed42` (ev bilgisayarı) | **Ayırt edilemedi** (tek tekrar). |
| D-14 | NMS tekrar testi | Klasörler boş. |
| D-15 | AL turnuvası (50 yöntem) | Kod ve 103 test yazıldı. **Hiçbir aşama koşturulmadı.** |

Bunlardan sonra yapılan beş seed'lik **Q1 çalışmasında** (`xai-aktif-ogrenme-deneyleri/05`) da XAI kolları, Holm düzeltmesinden sonra anlamlı bir fark göstermedi.

**Genel durum:** Yazılım çalışıyor. Araştırmada **negatif / ayırt edilemedi** sonucu var. AL turnuvası **başlamadı**. `deney-2026-11-07` dalı **birleştirilmedi**.

## ⚠ Bilinen sorunlar
- Sınıf sırası tutarsız: testt3'te 0 = insan, teknofest_birlesik'te 0 = taşıt.
- teknofest_birlesik val/2021_ bölümünde etiket hatası var (bkz. `etiket-hatasi-duzeltme`). Bu veriyi kullanan D-12, D-13 ve Q1 deneyleri **etkilenmiş olabilir.**
- Açık sorunlar ayrıca `AKTIF_SORUNLAR.txt`, `docs/KNOWN_ISSUES.md` ve `hafiza/04-sorunlar-ve-nedenleri.md` dosyalarında.

## Yöntem ve dosya yapısı (özet)
- `backend/`: Flask tabanlı sunucu (etiketleme, eğitim, video kare çıkarma, aktif öğrenme işçileri)
- `frontend/`: web arayüzü; `frontend/sayfalar/al-lab*` aktif öğrenme laboratuvarı
- `al_turnuva/`: 50 yöntemli AL turnuvası kodu ve testleri
- `scripts/`: yardımcı betikler
- `testler/`: pytest testleri
- `docs/`: raporlar, literatür, makale sitesi, gece raporları
- `hafiza/`: araştırma hafızası; D-01…D-15 deney tablosu `05-denenen-yontemler.md` içinde
- `mdler/`: plan ve literatür notları

Seçim yöntemleri:
- belirsizlik (aktif)
- XAI açıklama yetersizliği (occlusion/D-RISE tabanlı)
- TypiClust, ProbCover, PPAL
- DKS/ÖTS/OSS (yalnızca `deney-2026-11-07` dalında)

Ayrıntılar `docs/gece-raporu/07-secim-yontemleri-ve-deney.md` dosyasında.

## arsiv_ek/
- `gece_2026-11-25/ILERLEME.md` ve `ajan_raporlari/`: 25 Kasım gece çalışmasının ilerleme kaydı ve 4 ajan denetim raporu (backend, frontend, ML, test/performans).
- `etiketleyici_deney_20261107.txt`, `etiketleyicianasürüm.txt`: kullanıcının klasör açıklama notları.

## Arşive alınmayanlar
| Öğe | Konum | Neden |
|---|---|---|
| Kökteki `yolo11{n,s,m}.pt`, `yolov8{n,s,m}.pt` ve `weights/` | kaynak klasör | Ultralytics'in resmi önceden eğitilmiş ağırlıkları (gitignore). İndirilerek yeniden elde edilebilir. |
| `runs/`, `calisma/`, `__pycache__/`, `.claude/`, `.opencode/` | kaynak klasör | gitignore. Çalışma ve önbellek dosyaları, ajan yapılandırması. |
| `gece_2026-11-25/{ekran_goruntuleri, prototipler, sikistirma_testi, tasarim_taslaklari, gecici}` (~1.3 GB) | kaynak klasör | Arayüz prototipleri, sıkıştırma testleri ve geçici doğrulayıcı kopyaları. Araştırma verisi değil, yazılım geliştirme artığı. |
| `gereksiz/*.zip` (eski yedekler) | kaynak klasör | Aynı geçmişin eski kopyaları. |
| Eski sürümler v3.1–v5.15 | `Desktop\leptop\Projeler\Etiketleyici\Surumler` | Yalnızca eski yazılım sürümleri; deney sonucu içermiyor. |

## Çalıştırma
```
pip install -r requirements.txt
python run.py
```
Testler: `pytest` (`pytest.ini`). AL turnuvası için `al_turnuva/README.md` dosyasına bakın.

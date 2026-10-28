# notlar

## Bu klasör ne için?
Geliştirme sırasında tutulmuş kısa çalışma notları. Eskiden proje kökündeydiler; refactor Adım 1'de içerikleri
değiştirilmeden buraya taşındı. Dosya adları zip açılırken bozulmuştu (`s#U0131ra1.txt`); doğru adlarıyla
(`sıra1.txt`, `sıra2.txt`) kaydedildi.

## İçindeki dosyalar
- `sıra1.txt` — "Paket 2" sayfa birleştirme planı: video sayfalarını tek sayfada toplama, eski URL'leri yönlendirme ve silinecek sayfa adayları.
- `sıra2.txt` — "Paket 2" uygulama özeti: yapılanlar, silinen sayfalar (`modeller.html`, `rehber.html`) ve iframe bağımlılığı nedeniyle korunan sayfalar.

## Buraya ne girer, ne girmez?
Girer: bir işin planı ya da özeti gibi kısa, düz metin notlar. Girmez: tamamlanmış ayrıntılı raporlar
(`docs/raporlar/`) ve sürekli güncellenen belgeler (`docs/` kökü).

## Bağımlılıklar
Hiçbir kod bu dosyaları okumaz.

## Dikkat
- `cfg_access.txt` ve `bitti.txt` bu kopyada yoktu; buraya taşınacaklar listesindeydiler ama bulunamadılar.
- `sıra2.txt`, `/modeller` ve `/rehber` sayfalarının bilerek silindiğini kaydeder: `/modeller` artık `/model`'e
  yönlendirir, `modeller.html` geri getirilmemeli.

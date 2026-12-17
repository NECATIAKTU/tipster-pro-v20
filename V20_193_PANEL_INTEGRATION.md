# V20 — 193. aşama: Güncel motor çıktısı ve mobil panel bağlantısı

17 Aralık 2026 UTC. Tasarım korunarak veri bağlantısı ve mobil giriş onarıldı. Canlı işlem/yayın veya tahmin garantisi yok.

## Bulunan ve onarılanlar

- Ana `index.html` mevcut mobil ana sayfadır. Önceki masaüstü denetim sayfası `v20_audit193.html` altında korunur; mobil menü bağlantıları bu ayrı denetime yönlendirilir.
- Motor sayfaları, Performans açılır bölümü, Yüzdelik Analiz, Ortak Maç Analizi ve Canlı Tahmin Merkezi'nin **güncel analiz** bölümü, artık eski statik çıktıyı güncel kabul etmek yerine ortak `v20_data/current_panel193.json` sözleşmesini kullanır. Eski arşivdeki bağlantılar ayrı kaynak olarak çalışmaya devam eder. Güncel maç bağlantısı yalnız güncel araştırma kayıtlarını gösterir.
- Yeni panel dosyası ancak 192 günlük beslemesi + yeniden kontrol edilmiş fikstürler + bağımsız yeniden hesaplanmış motor makbuzu ile üretilir. Ülke sahipliği denetlenir. Skor tahmini, uydurma seçim, kilit veya sonuç oluşturulmaz. Geçmişi kullanarak kazanma oranı uydurulmaz.
- Güncel feed 24 saat geçerlidir; biten/başlayan maçlar güncel listeye girmez. Eksik, eski veya bozuk feed sessizce eski paket verisine dönmez. Gerçek maç içi canlı kaynak ayrı tutulur; bağlı değilse bu açıkça belirtilir.
- Olympus yüzdeleri ortak güncel detayda ve kendi bağlantısında gösterilmez; mevcut laboratuvar verisi/matematiği değiştirilmez. Eski Olympus ve Mersin arşivleri korunur.

## Gerçek sağlayıcı provası

30 günlük rota / 92 gün sorgusu başarılı. 55 doğrulanmış review kaydı, yeni günlük sonuç 0. Bu işlem bellekte yapıldı; kalıcı state yazılmadı. İlk fikstür turunda 37 rotadan 35'i doğrulandı, 167 yaklaşan fikstür kaydı döndü. Almanya 3. Lig (`ger.3`) ve Polonya 1. Lig (`pol.1`) HTTP 400 döndürdü; her biri sekiz ayrı gün sorgusunda da aynı hata. Bu nedenle ilk tam tur **hesaplama/yayın öncesinde durdu**. Kısa aralık denemeleri de reddedildi; bunlar başarılı sayılmadı.

Nokta atışı çözüm: yalnız bu iki belirlenmiş rota, yalnız tam ve taze HTTP 400 hatası görülürse, **açıkça bekleyen kaynak** olarak ayrılır. İki taze sorgu turunun bekleyen kapsamı aynı olmalı; diğer tüm liglerin veri kontrolü değişmez. Başka hata veya kapsam değişimi işlemi durdurur. Lig katalogları, sahiplikler ve tarihî veriler silinmez; kaynak geri geldiğinde rota otomatik olarak kapsama döner. Başarısız rotaya sıfır maç varsayılmaz. 30 günlük rota aynen korunur; fikstürlerin istenen kapsamı 37'dir. İlk gerçek turda 35 doğrulanmış, 2 bekleyen kaynak vardır. Yeni ayrım kuralı otomatik testlerde doğrulandı; henüz yeni gerçek tam tur tekrar edilmedi.

## Büyük Action ve panel teslimi

Mevcut kalıcı state varsa geri yüklenir. `current_offline_execution=true`, `hades_feed192=true` ile çalıştır. Başarıyla tamamlanan varsayılan 192 kapsamlı çalışma `v20-current-mobile-panel` artifact'ini üretir. Artifact içindeki `current_panel193.json` dosyasının panelin `v20_data/` dizinine aktarılması gerekir; Action kendiliğinden GitHub Pages'e yayın yapmaz. Dosya 24 saat sonra araştırma ekranında güncel sayılmaz. Önceki state'i atlama; ilk çalışma için mevcut bootstrap/restore seçenekleri geçerlidir. Bu ZIP'e başarılı yeni gerçek makbuz olmadığından güncel panel verisi konmadı. Gerçek maç içi akış ve gerçek kilit/kupon yayını henüz etkin değildir. Performans yalnız doğrulanmış kilitli maçlar varsa doğru/yanlış gösterir.

## Test

1799 Python + 28 JS; 13 korunan arşiv hash doğrulaması; yerel HTML bağlantıları, JS sözdizimi ve workflow YAML kontrolü; yeni gerçek makbuz→panel projeksiyonunun sentetik uçtan uca testi. Fiziksel telefon/tarayıcı görsel testi yapılmadı (Chromium çalıştırılabilir dosyası ortamda yok). Gerçek kaynak denetimi ile sentetik senaryo sonuçları ayrı tutuldu. Ayrıntı: `v20_data/integration193_report.json`.

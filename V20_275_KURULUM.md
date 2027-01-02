# TIPSTER PRO V20 — FULL REPAIR 275
## En güncel tam kurulum
Bu paket V274 tam paketi üzerine uygulanan V275 son kontroldür. ZIP kökünde özgün GitHub deposunun bütün dosyaları, gizli .github dizini ve otomatik kurulum kaynakları vardır. V274 adlı dahili dosyalar uyumluluğu korumak için aynı adlarla bırakılmıştır; yeni bütünlük imzası V275 içeriğine aittir. Önceki V274 belgeleri tarihsel kayıttır; bu belge ve V20_275_DOGRULAMA_RAPORU.json geçerli son durumdur.

1. Var olan GitHub deponuzu yedekleyin. Yalnızca necatiaktu/tipster-pro-v20 varsayılan branch köküne açılmış ZIP içeriğini aktarın. ZIP'i tek dosya olarak repo'ya yüklemek yeterli değildir.
2. Mevcut .github/workflows/v20-offline.yml dosyasını paketteki sürümle değiştirin; eski ve yeni ana workflow'u ayrı isimlerle birlikte tutmayın.
3. v20-data-state ve diğer kalıcı arşiv branch'lerini silmeyin, sıfırlamayın veya üzerine ZIP içeriğini yüklemeyin.
4. Actions bölümünde aynı "TIPSTER PRO V20 - FULL UPDATE" workflow'unu çalıştırın. Kurulum ve state seçimi otomatik; ek seçenek yok. GitHub Pages/branch izinleri mevcut proje düzeniyle aynı kalmalıdır. Her çalışmada temiz checkout kullanılır.
5. İlk gerçek çalışmada history_repair274, motor_selection_audit, kurulum doğrulaması, test ve Pages loglarını izleyin.

## Yeni onarımlar
- Geçmiş veri kaynak etiketi null, metin, sözlük, karma dizi veya boş etiket gibi bozuk biçimde gelirse yalnız o satır özel ANA/KARTAL görünümünden dışlanır. Saf DVM/MERSIN kaynak iddiası yanlışlıkla üretilmez. Ham geçmişe yazılmaz.
- Geçmiş cache kurtarmasında UTC günü ile ESPN sağlayıcı takvim günü ayrı ayrı kontrol edilir. Aynı takım ve aynı sağlayıcı takvim günü farklı UTC günlerine düşerse güvenli şekilde bekletilir. Tarih hassasiyeti olmayan banka kaydı skor geçmişine dönüştürülmez. Yeni doğrulanan sonucun başka bir adayla çakışması ayrıca denetlenir. Bu konservatif politika bazı geçerli kayıtların onay beklemesine neden olabilir.
- Kaynak kurulumunda tüm içerik önceden derlenebilirlik kontrolünden geçer. Geçici dosyalar flush/fsync sonrası atomik değiştirilir; normal kaynak dosya izinleri (0644) uygulanır. Yanlış, karışık, bozuk, sembolik bağlantı veya klasör hedefi reddedilir. Tekrar kurulum etkisizdir.
- Ana workflow'da yeni kaynaklar ve tam regresyon, güncel raporlar staging klasörüne kopyalanmadan önce çalışır. Canlı raporlar eski test verisini değiştirmez. Doğrulanmış 6 rapor ve 4 arşiv projeksiyonunun eksik veya linkli girdi hataları yayın aşamasına ulaşmaz.
- Mobil panelin sadeleştirilmiş metinleri için ayrı, açık test modu vardır. Önceki ve sade görünümün 33'er JavaScript testi aynı maç, kimlik, arama, hata, boş liste, yayın güvenliği ve kaynak kapsama sözleşmelerini denetler. Panel tasarımı/metinleri geri değiştirilmedi. Yeni aşama bu testleri otomatik çalıştırır.
- V274'ün önceki onarımları korunur: veri kökeni düzeltmesi, özel ANA/KARTAL geçmiş görünümü, sınırlı 18 sorgu/6 sağlayıcı günü/10 yeni kayıt doğrulaması, geçmiş replay. Paketli 5.280 satırdan 5.183 özel model satırı elde edilmesi V275'te tekrar doğrulandı. V274 replay ölçümleri yeniden eğitilmiş model değildir; yeni katsayılar etkinleştirilmedi. Olympus'un 327 dosyası özgün ZIP ile aynı baytlardır.

## Kullanım ve doğrulama sınırı
Yerel testler gerçek GitHub Actions run veya güncel dış kaynak bağlantısı yerine geçmez. Bu ortamda paket indirme ve gerçek Chromium çalıştırma tamamlanamadı. GitHub izinleri, canlı ESPN/OpenLigaDB bağlantıları ve Pages yayını ilk gerçek çalışmada doğrulanmalıdır. Paketli geçmiş snapshot yayın güvenliği testinin BLOCKED sonucu, doğrulanmamış çevrimdışı kaydın canlı sonuç gibi yayımlanmasını engeller; bu ayrı tanı kontrolünün beklenen güvenlik sonucudur. Canlı veri yokken skor, fikstür veya tahmin uydurulmaz. Gelecek tahmin isabeti veya yazılımın her ortamda tamamen hatasız çalışması garanti değildir.

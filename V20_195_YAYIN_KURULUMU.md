# 195. aşama — Güvenli V20 mobil panel yayını

194. aşamada doğrulanan gerçek araştırma verisi, mevcut motorlar, arşivler ve V18 sistemi korunur. Eklenen özellik yalnızca V20'nin **okunabilir araştırma panelini** GitHub Pages'e yayınlama yoludur. Maç içi canlı akış, resmî kilitli tahmin ve kupon yayını açılmaz.

## Tek seferlik kurulum

1. ZIP içindeki `tipster-pro-v20/` klasörünün içeriğini **ayrı** `necatiaktu/tipster-pro-v20` deposuna yükle. `.github/` klasörü dahil, `index.html` repo kökünde olmalı. V18 deposuna yükleme yapma.
2. V20 deposunda Settings → Pages → Source: **GitHub Actions**. GitHub Pages erişim görünürlüğünü kontrol et; yayınlanırsa sayfalar başkaları tarafından görülebilir. Ham provanın, state veya motor kaynaklarının Pages paketine girmesi engellenir. Repo kendisi public yapılırsa repo içeriği yine public olur; bunu ayrı değerlendir.
3. Actions → **V20 - Manuel cevrimdisi kabul** → Run workflow. Varsayılan branch üzerinde:
   - current_offline_execution = true
   - hades_feed192 = true
   - durable_branch = true
   - bootstrap_durable_branch = true (**yalnız gerçekten ilk kurulum, önceki state/artifact yoksa**)
   - publish_readonly_panel195 = true (**okunabilir web panelini yayınlamak istediğinde açık**)
   - diğer scope/staging seçenekleri kapalı.
4. Sonraki çalıştırmalarda bootstrap_durable_branch = false. Mevcut state geri yüklenir. Daha önce state/artifact varsa sıfırdan başlatma; 194. aşama kurulum kılavuzuna göre kurtar.
5. Action, hesaplama + kalıcı state + bağımsız doğrulama + gerçek Chromium 320/390/430 px sayfa testinden sonra Pages'e yükler. Bir adım başarısızsa yayın adımı çalışmaz. Önceki başarılı yayın değiştirilmez.

Yayın URL'si GitHub Action'daki deploy-readonly-pages işinin çıktısından alınır. Standart proje adresi normalde https://necatiaktu.github.io/tipster-pro-v20/ olur; bu adresin aktifliği doğrulanmamıştır.

Sadece hesaplama/çevrimdışı prova yapmak için publish_readonly_panel195 kapalı kalır (varsayılan). İlk 192 seed'in 7 günlük kaynak sınırı ve panelin 24 saatlik geçerlilik süresi aynıdır. Yeni çalışma eski paneli tekrar yayınlamaz: aynı Action'ın ürettiği state ve panel artifact'i birebir bağımsız yeniden hesaplama ile doğrulanır.

## Yerel doğrulama

194. aşamanın gerçek state'i ve feed'i ile 77 dosyalı bağımsız yayın paketi oluşturuldu; HTTP sunucusunda her dosya birebir okundu. 226 statik HTML/JS bağlantısı ve 145 güncel maçın motor bağlantısı doğrulandı. Yayın paketi motor kodlarını, ZIP arşivlerini, ham araştırma kanıtlarını, günlük logları veya kalıcı state'i içermez. Mevcut kullanıcıya gösterilen arşiv ve performans JSON'ları korunur.

Yazılım testleri tamamlandı. Fiziksel/gerçek tarayıcı testi yerel ortamda Chromium çalıştırılabilir dosyası bulunmadığı için **henüz başarılı çalıştırılmadı**. GitHub'da çalışması için Playwright kurulumu ve 320/390/430 px sayfa taşma, tıklama, veri yükleme testleri zorunlu. GitHub deposu erişimi önceki aşamada 404 olduğundan bu Action henüz uzaktan çalıştırılmadı. Canlı in-play ve resmî kupon/kilit yayını kapalı kalır.

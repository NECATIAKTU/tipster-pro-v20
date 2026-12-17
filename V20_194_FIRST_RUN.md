# V20 — 194. aşama: İlk kurulum ve panelin gerçek güncelleme provası

## İlk kurulumun düzeltmesi

Önceki aşamada, V20 ilk kez kurulduğunda Action eski bir review bankası ya da eski fikstür ön aşamasını zorunlu tutuyordu. Bu, iki erişilemeyen sağlayıcı rotası yüzünden başlangıcı durdurabiliyordu.

Yeni açık ilk kurulum seçeneği: 192. aşamanın gerçek kaynaktan doğrulanmış 55 kayıtlı seed'i kullanılır. Boş başlangıç review bankası yalnız bellekte oluşturulur; her seed maçı bağımsız olarak yeniden doğrulanır. Başarılı hesaplama ve doğrulama yapılmadan dosya yazılmaz. Mevcut state, review bankası, daha önceki kalıcı GitHub artifact'i veya state branch varsa sıfırlama yapılmaz; geri yükleme gerekir. Geçmiş 7 günlük doğrulama sınırı, motor seçme eşikleri, sahiplik ve yayına kapalı korumaları aynıdır.

## GitHub'a ilk kez yükleme

V18 deposunun üzerine ZIP açma. V20 için ayrı `necatiaktu/tipster-pro-v20` deposunu kullan; bu ad mevcut güvenlik kontrolünde sabittir. ZIP içindeki `tipster-pro-v20/` klasörünün **içeriği** depo kökünde olmalı (`index.html` ve `.github/workflows/v20-offline.yml` doğrudan kökte). GitHub Pages ayarını V20 için ayrı yap.

İlk gerçek V20 kurulumuysa ve daha önce V20 kalıcı state/artifact oluşturulmadıysa, Actions → **V20 - Manuel cevrimdisi kabul** → Run workflow:

- `current_offline_execution`: true
- `hades_feed192`: true
- `durable_branch`: true
- `bootstrap_durable_branch`: true (**yalnızca ilk kurulum**)

Diğer scope ve eski staging kutuları kapalı. Daha sonraki çalışmalarda `bootstrap_durable_branch` false, aynı `durable_branch` true. Önceki kalıcı branch veya artifact varsa sıfırdan başlama; mevcut state'i geri yükle (artifact durumunda `auto_restore_current`, durable branch kapalı). İlk seed 7 günden sonra güncel doğrulanmış kaynak ile tekrar beslenmeden ilk kurulum kabul edilmez.

Başarılı çalışmada `v20-current-mobile-panel` artifact içindeki `current_panel193.json` dosyasını `v20_data/` dizinine al. Güncel analiz 24 saat sonra eski sayılır; Action kendi başına GitHub Pages'e yayın yapmaz. Canlı in-play akışı ve resmî kilit/kupon yayını bu çevrimdışı araştırma iş akışı tarafından etkinleştirilmez.

## Mobil ekran denetimi

Kaynak hata mesajındaki tanımsız değişken onarıldı. Motor ekranı, arama, tam maç bağlantısı, yüzdelik ekran, ana sayfa, güncel maç merkezi ve birden çok motorun aynı maçta ayrılmış verileri JavaScript DOM sözleşmesi testleriyle sınandı. Olympus için yüzdelik gösterim korunarak kapalı. Bu, fiziksel telefon ekranında piksel/görsel test anlamına gelmez; Chromium çalıştırılabilir dosyası yerel ortamda mevcut değil.

## 194. aşama gerçek veri provası — 17 Aralık 2026

30 günlük veri rotası / 92 sorgu: 55 doğrulanmış kayıt korundu. 37 fikstür rotasından 35 başarılı; ger.3 ve pol.1 HTTP 400 ile karantinada. 167 fikstür iki ayrı gerçek sorguda aynı; 164 kimlik eşleşmesi, 145 maçta model çıktısı, 19 eşleşmiş fakat çıkışsız ve 3 yetersiz geçmişli eşleşmemiş maç. 10 ana motor ve yardımcı modeller toplam 718 çıktı; geçici arşiv provası 718 kayıt ve tekrarında 0 çift kayıt. Canlı yayıma izin verilmedi.

Panel verisi ZIP içinde v20_data/current_panel193.json konumundadır. Veri zamanı: 2026-12-17T01:42:46.230124+00:00; geçerlilik sonu: 2026-12-18T01:42:46.230124+00:00. Tam kanıtlar v20_data/rehearsal194/ içinde; buradaki state bir arşiv/kanıt dosyasıdır, aktif kurulum state dosyası değildir. GitHub repo erişimi 404; gerçek GitHub Action, Pages yayını ve cihaz görsel testi gerçekleştirilmedi.

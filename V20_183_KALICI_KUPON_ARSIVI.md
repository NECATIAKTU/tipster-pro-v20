# Aşama 183 — Kalıcı günlük kupon arşivi

## Ne değişti?
- Tek kanonik JSON: `v20_data/daily_coupons183.json`. Günün Bankoları, Power X ve FOR YOU kendi tarih/dönem gruplarında bir bütün kupon olarak kaydedilir. Önceki 171/172/173 arşivleri korunur ve panel okuma sırasında birleştirilir. Aynı tarih çakışırsa otomatik üzerine yazılmaz.
- Yalnızca geçerli V20 kilit defterindeki, başlama zamanı gelecekte olan, 2.5 ÜST ve üzeri açık seçimler kullanılır. Seçimin mevcut model olasılığına göre sıralama; eşitlikte yüksek market çizgisi, başlama zamanı ve kimlik. Power X bir motor başına bir ve aynı maçtan en çok bir seçim; Banko/FOR YOU motor başına en çok iki. Motor matematikleri değişmedi.
- İlk boş olmayan geçerli kupon dondurulur. Eksik motorlar açıkça işaretlenir; sonraki çalıştırmada o kupon değiştirilmez. Boş kupon dondurulmaz ve sonraki çalıştırma beklenir. FOR YOU mevcut Pazartesi–Çarşamba, Perşembe–Cuma, Cumartesi ve Pazar dönemleri uygulanır.
- 10 ana motor, MERSIN ve CHAOS X gerçek bağımsız kimlikler olarak tanımlandı. Eski MERSİN LAB / OLYMPUS LAB toplu etiketleri ancak gerçek kilit varsa ayrı motor olarak kabul edilir; isim uydurulmaz.
- Tek atomik dosya yazımı, süreç kilidi, yazım sonrası doğrulama, aynı ID/farklı başlama zamanı karantinası. Önceki kayıtların içeriği değiştirilmez. Sonuçlar mevcut doğrulanmış sonuç kaynağından okunur.
- Güvenlik kontrolünde daha önce eklenen dört salt okunur araştırma workflow'u eksikti. Dosya bazında incelenip sabit SHA-256 ile kayıt altına alındı; bilinmeyen/yetkisiz veya değiştirilmiş workflow hâlâ engellenir. Yeni arşiv workflow'u da sabit hash ile doğrulanır. 13 korumalı arşiv bütünlük kontrolünden geçti.

## Action
- Yeni workflow: **V20 - Kalici gunluk kupon arsivi**. Varsayılan manuel çalışma yalnızca deneme raporudur. `persist=true` ile yalnızca kanonik arşiv dosyasını kaydetmeye izin verilir.
- Otomatik çalışma için yeni V20 deposunda `V20_COUPON_ARCHIVE_ENABLED=true` Actions repository variable ayarlanmalıdır. UTC'de iki saatte bir (20. dakika) çalışır; kupon yoksa veya değişiklik yoksa commit yoktur. Bu zamanlama kullanıcı açık saat belirtmediği için seçildi.
- İş akışı sadece doğru V20 deposunda çalışır, yalnızca hedef JSON'u stage eder ve force push kullanmaz; eşzamanlı commit olursa push reddedilir. V18, Mersin, Olympus depolarına yazmaz.
- Yerel: `python v20_coupon_archive183.py` (dry run), `python v20_coupon_archive183.py --commit` (yalnız V20 kanonik arşivi).
- Paket içinde gerçek kilit defteri boştur. Test çalıştırması herhangi bir kupon üretmemiştir. Üretim ve yayın bayrakları kapalı kalır. GitHub Action gerçek depoda çalıştırılmadı, GitHub Pages güncellemesi ve telefon görünümü doğrulanmadı.

## Test
23 Python ve 19 Node = 42/42 hedefli test; workflow YAML ve kapsam kontrolü, 13 korumalı arşiv sağlam. Tam büyük Action yürütülmedi.

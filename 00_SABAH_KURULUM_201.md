# V20 — 201. aşama kurulum adayı (17 Aralık 2026)

Bu dosya güncel kurulum yönlendirmesidir. Önceki kılavuzlar tarihsel olarak korunmuştur. 195. aşama yayın kılavuzu (V20_195_YAYIN_KURULUMU.md) ve 194. aşama geri yükleme kuralları geçerlidir.

## Yerel kabul
- Ana Python: 1826/1826; JavaScript: 33/33; MERSİN LAB: 8/8; V19: 13/13.
- v20_security.py başarılı, 13 eski arşiv doğrulandı.
- Arşivlenmiş 194 state ve panel ile 77 dosyalık Pages paketi yeniden üretildi; 164 fikstür. production=false, publication_blocked=true.
- Bu prova yeni canlı kaynak sorgusu değildir.

## Kurulum
1. Yalnız ayrı necatiaktu/tipster-pro-v20 deposunu kullan. V18 deposuna dokunma. ZIP içindeki tipster-pro-v20 klasörünün içeriğini (gizli .github dahil) depo köküne koy. 25 MB üstü iki Olympus JSON dosyası nedeniyle tarayıcı yüklemesi yerine Git kullan. Repo görünürlüğünü kontrol et; ham kaynakların public repo ile açığa çıkabileceğini unutma.
2. Settings > Pages > Source: GitHub Actions.
3. Actions > V20 - Manuel cevrimdisi kabul > Run workflow: current_offline_execution, hades_feed192, durable_branch, publish_readonly_panel195 true. bootstrap_durable_branch yalnız önceki state/artifact yoksa true; aksi halde false ve mevcut state kurtarma kuralları uygulanır. Diğer seçenekler kapalı. Varsayılan branch kullanılmalı.
4. Tüm işler başarılı olmadan yayın onayı verme. Gerçek Chromium ve deploy-readonly-pages sonucunu kontrol et. Başarısızlıkta kilitleri kaldırma, state sıfırlama veya V18'e yükleme yapma.
5. 194 provası panel verisi 18 Aralık 2026 01:42:46 UTC sonrasında eskidir; yeni doğrulanmış veri gereklidir. İlk seed için 7 günlük sınır geçerlidir.

## Açık engeller
- 19 eşleşmiş fakat çıkışsız maç ve 3 eşleşmeyen maç; ger.3 ve pol.1 HTTP 400 (önceki prova).
- Gerçek xG/xGA kapsamı ve üretim entegrasyonu, canlı tahmin/kupon kilidi, otomatik günlük çalışma, uzak Action ve gerçek tarayıcı doğrulaması tamamlanmadı.
- Bu paket araştırma paneli kurulum adayıdır; üretim onayı değildir. Motorlar ve mevcut dosyalar değiştirilmemiştir.

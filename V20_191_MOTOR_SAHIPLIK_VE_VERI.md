# V20 — 191. aşama: 10 ana motorun gerçek kaynak ve sahiplik denetimi

17 Aralık 2026 UTC. Gerçek ESPN günlük skor tablosu + bağımsız maç özeti, V20'nin gerçek mevcut motorları, 180 günlük zaman sınırı ve katı ülke çıkış filtresi. Hiçbir sonuç/kupon yayımlanmadı; canlı Action çalıştırılmadı.

## Gerçek veri sonuçları

- On ana motorun her biri kendi ülkesinde, kaynaktan doğrulanmış gerçek geçmiş bir maçta sonuç sızdırılmadan hesaplama yaptı.
- Hafta sonu birincil rota örneği 50 fikstür; 7 motor için ikişer bağımsız doğrulanmış fikstür ve 14 motor çıktısı. Alternatif Arjantin 2. Ligi (Athena) ve ABD (Odin) ile 9 motor ve 16 çıktı. Bu adaylar gol marketi yayın eşiğini geçmek zorunda değildir; başarı oranı veya bahis önerisi değil, veri/motor giriş denetimidir.
- Hades: Kolombiya geçmiş örneğinde başarılı. Kolombiya, Ekvador, Şili, Peru örnek tarihlerinde uygun yaklaşan maç yok. El Salvador'da ESPN event 401943428 (CD FAS–Internacional Santa Tecla) 20 Aralık 01:30 UTC için takım ID'leri ve bağımsız maç özeti doğrulandı, ama ligde geçmiş kayıt **0**. Veri eşiği gevşetilmedi. Sonraki aşamada hedef lig geçmişi gerçek kaynaktan kurtarılmalıdır.
- 28 ilk günlük rota, 80 başarılı gün sorgusu. 53 sonuç, 48 zaten mevcut, 5 yeni doğrulanmış sonuç. Ayrı ABD ek rota 6/6 gün sorgusu, 2 mevcut, yeni yok. Son kapsam 29 günlük rota, 36 varsayılan fikstür rotası, 47 izinli inceleme rotası (42 eski + 5 kapsama ekleme). 47 ülke ve 10 ana motor sahipliği değiştirilmedi.
- Önceki 11 + yeni 5 = 16 doğrulanmış inceleme bankası. 5280 orijinal arşiv korunur; 5296 ham hesaplama satırı, tek yanlış UTC kopyası yalnızca etkin görünümde dışlanır: 5295 etkin maç. Güncellenmiş havuzla gerçek fikstür örnekleri yeniden hesaplandı: 9 ana motor / 16 çıktı / ülke dışı ana çıktı 0.
- 1787 Python testi + 24 JS testi başarılı. 13 korunan arşiv hash doğrulandı. Olympus/Mersin orijinal matematikleri, V18, panel ve önceki arşivler değiştirilmedi. Ana motor ülke dışı *çıktıları* engellenir; mevcut laboratuvarların iç bileşik matematiği ve yardımcı araştırma hesapları korunur.

## GitHub Action

Eski varsayılanlar değiştirilmedi. Mevcut kalıcı state'i geri yükle. `current_offline_execution=true`, `owner_feed191=true` seç; eski `daily_feed190` modu tek başına da çalışır. Yeni mod önce 16 kayıtlı sonucu bağımsız özette yeniden kontrol eder, ilk defa eklenen rotayı kendi son arşiv tarihinden 1 gün örtüşmeyle tarar; diğer rotalarda önceki günlük kontrol kullanılır. Yedi günden uzun boşluk, kaynak hatası veya veri çakışması işlemi durdurur. Eski state'i atlama. Başarılı yeni state eski moda sessizce dönmez. Varsayılan fikstür kapsamı 36; mevcut kapsam seçicileri kullanılabilir. Yeni beş kaydı içeren seed review-only, üretim yetkisi değildir.

## Kanıt dosyaları

- `v20_data/owner_audit191_report.json`: 10 geçmiş motor ve ilk 7 güncel motor; o andaki 28 rota.
- `v20_data/owner_alternatives191_report.json`: iki ek güncel motor ve sınır teslimleri.
- `v20_data/owner_hades191_report.json`: Hades kaynak sorguları ve El Salvador boş geçmiş kanıtı.
- `v20_data/owner_feed191_report.json`: 28 rota gerçek günlük tarama, beş yeni sonuç.
- `v20_data/owner_usa191_report.json`: son 29. günlük rota, ayrı gerçek sorgu; yeni sonuç yok.
- `v20_data/verified_review191.json`: 16 review-only kayıt, eski on bir kaydın aynen korunması.
- `v20_data/verified_history191_effective.json`: 5295 kayıt izole görünüm, gerçek kaynak doğrulanmış.
- `v20_data/owner_audit191_updated_pool.json`: güncellenmiş havuzla yeniden hesaplama; aynı doğrulanmış fikstür kanıtları kullanıldı.

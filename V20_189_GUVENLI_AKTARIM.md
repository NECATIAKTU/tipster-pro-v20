# TIPSTER PRO V20 — 189. aşama: doğrulanmış veri aktarımı

16 Aralık 2026, UTC. ESPN günlük skor tablosu ve bağımsız maç özeti.
21 hedef lig, 85/85 başarılı gün sorgusu (13–16 Aralık sağlayıcı takvimi ve Arjantin 6 Aralık).
12 aday: 11 yeni doğrulanmış maç, 1 zaten mevcut; bekletilen aday yok.
Yeni sonuçlar: Hindistan 3, İtalya 2, Hollanda 2, Fransa 1, İskoçya 1, Avustralya 1, Arjantin 1.

- Brezilya: ESPN takım ID 3458 için yalnızca bra.1 ve iki kanıtlanmış etiket eşdeğer; genel takım alias dosyası değişmedi.
- Arjantin: event 401937487, Rosario Central–Boca Juniors. 6 Aralık 20:00 ET = 7 Aralık 01:00 UTC. İki kaynak kaydı orijinal arşivde korundu; yalnızca izole analiz görünümünde yanlış zamanlı kopya çıkarıldı. Başka satır çıkarılmadı.
- 5280 orijinal kayıt, 11 yeni kayıt, 1 izole kopya dışlama = 5290 izole analiz kaydı.
- Gerçek gelecek fikstürü örneği: 4/4 takım eşleşmesi, 13 hesaplayıcıda toplam 52 araştırma çıktısı. ASLAN ülke filtresinden dolayı bu örnekte çıktı vermedi. Bu sayılar başarı oranı veya yayın/kupon yetkisi değildir; tüm motorlara gerçek ülke sahipliği dağıtımının doğrulanması ayrı süreçtir.
- 1775 Python testi ve 24 JS testi başarılı. 13 korunan arşiv hash doğrulaması başarılı.

## Dosyalar

- v20_data/verified_transfer189_report.json: kaynak sorgusu ve karar kanıtları.
- v20_data/verified_review189.json: yeni 11 sonuç, review-only.
- v20_data/verified_history189_effective.json: izole motor veri görünümü, SHA256 bağlı.
- v20_data/verified_transfer189_motor_sample.json: gerçek fikstürlerle izole hesaplama örneği.

## Kullanım ve sınırlar

Araştırma taramasını yeniden yapmak için `python v20_transfer189.py`. Taranan aralık paket geçmişindeki son tarihten bugüne, ek olarak hedef Arjantin ve Brezilya kontrol günlerine kadardır.
Önce mevcut kalıcı review bankasını normal geri yükleme ile koruyun. Ardından açıkça seçilen `python v20_review_merge189.py` komutu 11 yeni sonuç için bağımsız maç özetlerini yeniden doğrular, çakışma varsa durur ve yalnızca review bankasına güvenli ekleme yapar. Mevcut bankayı taşımadan/geri yüklemeden çalıştırmayın. Komut canlı yayın açmaz. İzole tarih düzeltmesi önceki kalıcı hesaplama makbuzundaki satırları silmez; kalıcı durumun kanıtlı migrasyonu ayrı aşamadır, süreklilik koruması gevşetilmedi.
Orijinal history.json, V18, Mersin/Olympus motorları, matematikler, arşivler ve panel değiştirilmemiştir.

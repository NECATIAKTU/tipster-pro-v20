# V20 — 190. aşama: doğrulanmış günlük, kalıcı inceleme akışı

## Güvenlik ve davranış

- 189. aşamada kazanılan 11 sonuç yeni çalışmada ESPN maç özetiyle tekrar doğrulanır.
- 21 onaylanmış inceleme rotası, son başarılı günlük kontrolün tarihinden itibaren sağlayıcı takviminde bir gün örtüşmeyle taranır. Aynı kayıt tekrar eklenmez. Yedi günden uzun boşluk varsa otomatik geçiş durur; ayrıca geriye dönük doğrulama gerekir.
- Önceki review bankası geri yüklenir. Yeni sonuçlar ancak kimlik, zaman, skor, DVM, lig ve çakışma kontrollerinden geçerse eklenir. Bir kaynak başarısızsa günlük işlemin tamamı durur; kısmi yeni checkpoint yazılmaz.
- Özgün 5280 geçmiş kaydı ve önceki receipt satırları silinmez; yanlış UTC kopyası yalnızca doğrulanmış motor görünümünden çıkarılır. Makbuz hem ham hem etkin geçmiş digestini içerir. Eski receipt ve Git state zinciri korunur. Bir günlük mod checkpoint'i sessizce eski moda döndürülemez.
- 47 ülke, 10 ana motor; 21 inceleme liginde tek sahip. Ana motorların ülke dışı çıktısı yeni rotada elenir; orijinal Olympus/Mersin formülleri veya iç toplama hesapları değiştirilmez. Mersin, Chaos, V18 ve V19 ayrı yardımcı araştırma çıktıları olarak korunur. Bu yardımcılar için yeni ülke dağılımı icat edilmedi.
- Eski workflow varsayılanları ve V18 korunur. Bu geliştirme yayın izni açmaz, gerçek kupon kilitlemez; yalnızca offline state.

## GitHub Action

V20 reposunda **V20 - Manuel cevrimdisi kabul**:
1. Mevcut kalıcı state varsa normal yöntemle geri yükle (`durable_branch` veya önceki başarılı artifact).
2. `current_offline_execution=true`, `daily_feed190=true`. Yeni state ilk defa kuruluyorsa mevcut bootstrap kurallarını uygula; önceki bankayı atlama.
3. Varsayılan fixture rotası mevcut 10 lig + 21 yeni rota; istenirse mevcut owner_review_scope veya expanded_leagues seçimi kullanılır. Günlük sonuç taraması her durumda 21 rotadır.
4. Başarılı çalışma güncel `current_state.json`, `ingest_review_bank.json` ve `daily_feed190_report.json` oluşturur; dedicated branch yalnızca mevcut opt-in durumunda güncellenir. Sonraki çalışmada önceki state mutlaka geri yüklenmelidir; günlük mod otomatik devam eder. GitHub Action henüz bu çalışma ortamından çalıştırılmadı.

## Doğrulanmış deneme

Gerçek tarama 17 Aralık 2026 UTC: 21 lig, 42 kaynak sorgusu, 4 mevcut sonuç, 11 başlangıç sonucu yeniden doğrulandı. Yeni, eklenmemiş gün sonucu bulunmadı. Tam analiz/kayıt deneme sayıları `v20_data/daily_feed190_rehearsal.json` içindedir. Deneme production değildir ve tahmin başarı oranı ölçümü değildir.

Gerçek fikstür örneği (ita.1, ned.2): 20/20 eşleşme; MATRIX X 10, ZEUS X 10, ülke dışı ana motor çıktısı 0. Ayrıca 80 yardımcı araştırma çıktısı (Chaos, Mersin, V18 gol modeli ve V19). Ham makbuz 5291 satır (5280+11), etkin analiz 5290 satır; tek mükerrer yalnızca etkin görünümde dışlandı. Geçici dizinde state yazma, yeniden yazmama, geri yükleme ve bağımsız motor hesaplama doğrulandı. 1783 Python + 24 JS testi başarılı, 13 korunan arşiv doğrulandı.

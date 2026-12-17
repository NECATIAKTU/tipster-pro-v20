# V20 — 192. aşama: Hades / El Salvador veri kurtarma

17 Aralık 2026 UTC. İzole gerçek kaynak denetimi; üretim kapalı, hiçbir tahmin ya da kupon yayımlanmadı, canlı GitHub Action henüz çalıştırılmadı.

- ESPN `slv.1` geçmişi: 48 gün, 8/8 başarılı pencere, 39 final skorlu aday. 39/39 takım kimliği, tarih, skor, bağımsız maç özeti doğrulandı. Bekletilen 0. Sağlayıcı sonuçları ve özetlerinin SHA-256 kanıtları raporda saklandı.
- Hedef kimlikler 7229 ve 131295: her biri 9 gerçek geçmiş kaydı. Lig geçmişi 0'dan 39'a çıktı. Eski 16 inceleme kaydı korundu; yeni seed 55 kayıt. Etkin geçmiş 5295'ten 5334'e yükseldi. Orijinal 5280 kayıt değiştirilmedi.
- Önceki El Salvador fikstürü tekrar özet kaynağıyla doğrulandı ve gerçek Hades motoruna gönderildi: `NO_HISTORY` → `OWNER_OUTPUT`; sahip dışı ana motor çıktısı 0. Gol marketi uygunluğu **false**; yayın için yeterli sinyal yok. Bu bir veri ve hesaplama doğrulamasıdır, tahmin başarısı ya da kupon önerisi değildir. Önceki 9 motorun kanıtlarına 10. motorun hesaplama kanıtı eklendi; tüm motorlar aynı anda canlı çalıştırılmış değildir.
- Yeni hedef rotanın izole günlük tekrar kontrolü: 6/6 gerçek provider gün sorgusu, 2 zaten kayıtlı sonuç, yeni 0; veri/kimlik tutarlı. Günlük rota kapsamı 29→30, varsayılan fikstür rotası 36→37 (yeni mod seçildiğinde).
- 1793 Python + 24 JS test geçti; 13 korunan arşiv hash kontrolü geçti. Önceki ZIP'teki yalnızca dört mevcut altyapı dosyası değişti. Motor matematikleri, Olympus, Mersin, panel, V18 ve ham arşivler aynen korundu.

## Action

Önce mevcut kalıcı state'i geri yükle. Manuel çalıştırmada `current_offline_execution=true`, `hades_feed192=true` seç. 55 review seed kaydı yeniden doğrulanır. El Salvador ilk yeni rota başlangıcı kendi son doğrulanmış arşiv zamanından alınır; diğer rotalarda önceki günlük kontrol devam eder. Yedi günden uzun boşlukta, kimlik/sonuç çakışmasında veya kaynağın doğrulanamamasında işlem durur. Yeni kapsam kalıcı state'e işlendiğinde eski kapsama dönmez. Eski varsayılan seçenekler korunur. Bu aşamada tüm 30 rotanın tek canlı Action işlemi yapılmadı; kaynak denetimi ve otomatik testler ayrı olarak yürütüldü. Gol marketi yayın eşiği değiştirilmedi.

## Kanıt

- `v20_data/hades_history192_report.json`: kurtarma, provider hash'leri ve gerçek hesaplama. Fikstür kaydında eski `status` ve `history_count` önceki boş geçmişi, `history_status` ve `calculation` ise yeni gerçek kontrolü gösterir.
- `v20_data/hades_daily192_report.json`: gerçek günlük rota tekrar kontrolü.
- `v20_data/verified_review192.json`: 55 doğrulanmış inceleme kaydı; yayın yetkisi değildir.
- `v20_data/verified_history192_effective.json`: 5334 izole etkin geçmiş kaydı.

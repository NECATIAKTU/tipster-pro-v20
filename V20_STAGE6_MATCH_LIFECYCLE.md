# Aşama 6 — İnceleme bankası maç yaşam döngüsü

Aynı lig, ESPN maç kimliği, takım sırası ve kesin UTC başlangıç zamanı doğrulanırsa fikstür kaydı tamamlanmış sonuç kaydına dönüşebilir. Önceki fikstür `previous_fixture` alanında korunur ve bütünlük özetine dahildir. Aynı sonuç tekrar alındığında değişiklik yapılmaz. Farklı skor, takım veya başlangıç saati reddedilir; karantina geçerlidir. Önceki Action arşivinden geri yükleme sadece bu doğrulanabilir ileri geçişe izin verir.

Bu değişiklik yalnızca inceleme bankasını kapsar; canlı yayın ve ana matematik bankasına aktarım kapalıdır. ESPN erişimi ve GitHub üzerinde gerçek geri yükleme doğrulanmamıştır. Football-Data kilidi korunur.

Hedefli testler: 39 başarılı (8 yeni yaşam döngüsü testi dahil). Eski 13 arşiv güvenlik kontrolünden geçti.

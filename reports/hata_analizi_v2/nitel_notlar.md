# Hata analizi — nitel notlar (ana çalışma, Sonnet 5.5, 3 ajan; keşifsel)

Sayılar: `rapor.md` (atama kuralları `src/10_hata_analizi.py` başlığında). 400 üründen 244'ünde en az bir hatalı karar var; 425 hatalı kararın %69'u Ajan 2'ye, %23'ü Ajan 3'e, %8'i Ajan 1'e (veya Ajan 1/Ajan 3 ayrıştırılamaz) atanmıştır.

## Atama kuralında yapılan düzeltme (şeffaflık notu)

İlk sürümde Ajan 2 adayı, aynı tipteki tüm grupların yorumları **birleştirilerek** sayılıyordu. Örnek incelemede (B014SLXFBM, B078H7W8Z9) Ajan 2'nin "küçük geliyor" ve "büyük geliyor" şikayetlerini ayrı gruplara koyduğu görüldü. Etiketleme kurallarına göre yön farkı ayrı sorundur ve bir tip için **aynı sorundan** en az 2 yorum gerekir. Bu nedenle kural, sonuçlar yorumlanmadan önce "en büyük grubun yorum sayısı ≥ 2" olarak düzeltildi. İlk sürümde kaynak dağılımı Ajan 2 %56 / Ajan 3 %36 idi; düzeltilmiş kuralla Ajan 2 %69 / Ajan 3 %23. Hata analizi önceden kayıtlı değildir (keşifsel); iki sürüm de bu notta belirtilmiştir.

## Gözlemler

1. **Hataların çoğu Ajan 2'nin şikayet gruplamasından geliyor.** Tip yanlış negatiflerinin 143/166'sında Ajan 2 ilgili tipte en az 2 yorumluk bir grup oluşturmamıştır; 109'unda şikayetler tek yorumluk gruplara bölünmüştür (parçalı gruplama). Yanlış pozitiflerin 115/120'sinde Ajan 2 en az 2 yorumluk grup oluşturmuş ve Ajan 3 bunu olduğu gibi kabul etmiştir.

2. **Ajan 3 adaylara sadık.** Ajan 3 yalnızca 5 kez aday olmadan tip eklemiş, 23 kez adayı elemiştir. Yani son karar büyük ölçüde Ajan 2'nin gruplamasını izler; mimari, ilk aşamadaki hatayı düzeltmekten çok taşımaktadır.

3. **Kalite–Malzeme sınırı en büyük karışıklık.** Aynı üründe altın standartta Kalite olup sistemde Malzeme çıkan 12 durum var (en sık tip karışıklığı). Örnekler (B00NNJJ5SS, B0BVQSKHB5): "kumaş ucuz/kalitesiz hissettiriyor", "parlak polyester, ucuz görünümlü" gibi şikayetleri Ajan 2 Malzeme'ye, etiketleyici (kurallardaki "genel cheap/poor quality → Kalite" maddesiyle) Kalite'ye koymuştur. Kalite'nin recall'u düşük (0,32), Malzeme'nin yanlış pozitifi yüksek (49). Aynı örüntü baseline'da da vardır (Kalite FN 67, Malzeme FP 36; `reports/degerlendirme_v2/sonnet/tip_bazinda.csv`), yani mimariye özgü değil, tip sınırının yorumuyla ilgilidir.

4. **Kalite şikayetleri tekil ve çeşitli.** Kalite yanlış negatiflerinde Ajan 2 işçilik şikayetlerini ayrıntılarına göre ayrı gruplara bölmektedir (ör. "bilekte üretim hatası", "dikiş/yapıştırma çatlak"); etiketleyici bunları "üretim hatası" olarak aynı sorun saymıştır.

5. **Seviye: sistem "Yüksek"te temkinli.** Seviye hatalarının 69'u altın Yüksek → sistem Orta, 28'i Orta → Yüksek. Yüksek → Orta hatalarının 62'sinde Ajan 1 ilgili tipte somut bir iddia çıkarmış, ancak Ajan 3 yorumlarla doğrudan çelişki kurmamıştır.

6. **Gap var/yok.** 25 üründe altın "var" iken sistem "yok" demiştir; 20'sinde Ajan 2 hiçbir tipte 2 yorumluk grup oluşturmamıştır. 17 üründe altın "yok" iken sistem "var" demiştir; 15'inde Ajan 2 aday üretmiştir.

## Tezde kullanım

Bu bulgular Tartışma bölümünde "neden 3 ajanlı mimari güçlü modelde avantaj sağlamadı" sorusuna dayanak olabilir: ara adımlar hatayı izlenebilir kılıyor (kapsam §6 "Beklenti": açıklanabilirlik ve hata izlenebilirliği), ancak son karar Ajan 2'nin gruplamasını büyük ölçüde izlediği için ilk aşamadaki yorum farkları düzeltilmeden sonuca taşınıyor. Sonuçlar keşifseldir; atama mekaniktir ve etiketleyici ile model arasındaki tip yorumu farklarını da "Ajan 2" olarak sayar.

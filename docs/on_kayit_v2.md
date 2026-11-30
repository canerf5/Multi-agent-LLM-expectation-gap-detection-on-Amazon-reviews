# Ön Kayıt — Ana Çalışma (400 ürün)

**Tarih:** 26 Kasım 2026 · Bu belge etiketlemeden ve ana çalışmanın sistem koşularından ÖNCE commit'lenmiştir.

## 1. Gerekçe

Pilot çalışmada (40 ürünlük test kümesi; `v0.3-results`) ana metrik gap tipi micro-F1'de çok ajanlı sistem 0,683, tek LLM baseline 0,653 sonuç verdi; fark 0,030, %95 güven aralığı [−0,062, 0,119] ile istatistiksel olarak anlamlı değildi. Güven aralığının genişliği test kümesinin küçüklüğünden kaynaklandığından, pilot sonuçları örneklem büyüklüğünün belirlenmesinde kullanılmış ve yeni, bağımsız 400 ürünlük bir test kümesiyle ana çalışma yapılmasına karar verilmiştir. Pilot sonuçları tezde pilot çalışma olarak raporlanır.

## 2. Test kümesi (sabit)

- **N = 400** test ürünü + 20 yedek. Bu sayı değiştirilmez; sonuç ne çıkarsa çıksın ara analiz yapılmaz, erken durulmaz, ürün eklenmez veya çıkarılmaz (yalnızca etiketleme kurallarındaki "veri uygun değil" durumunda sıradaki yedek kullanılır).
- **Seçim:** Pilotla aynı uygunluk kuralları ve aynı karışık sıra (seed 42); pilotun 210 ürünü çıkarılarak sıranın devamından (`src/07_sample_v2.py`). Pilotun ürünlerinden hiçbiri yeni kümede yoktur; pilot seçimi aynı kodla birebir yeniden üretilerek doğrulanmıştır.
- **Ürün listesi:** `data/processed/products_v2.jsonl`; 420 ürünün (dosya sırasıyla) SHA-256 özeti: `057d1943db0c8969fd9aa62f8d9f63ff922ec139c0a53dfec1818d05c315306b`. Toplam istatistikler: `reports/orneklem_v2_raporu.md`.

## 3. Etiketleme

- Tek etiketleyici (araştırmacı), etiketleme kuralları sürüm 2 + "aynı sorun" eki (`docs/etiketleme_kurallari.md`), değiştirilmeden. Bir konunun işaretlenmesi için gereken yorum sayısı pilottaki gibi **en az 2**'dir; 3'e çıkarılması değerlendirilmiş, pilotla tutarlılık ve ana metriğin pozitif etiket sayısının (dolayısıyla gücünün) azalmaması için reddedilmiştir.
- Etiketleyiciye sistemlere verilen metnin aynısı gösterilir (fiyat ve detaylar dahil, kesilmeden; `src/08_etiketleme_v2.py`).
- Etiketleme sırasında bu ürünler için hiçbir sistem çıktısı yoktur; sistemler etiketler dondurulduktan sonra çalıştırılır.
- Etiketler 50'şer ürünlük partilerle commit'lenir; tamamlanınca dondurulur ve sürüm etiketiyle işaretlenir.

## 4. Sistemler

- Mimari, girdi ve kurallar pilottakiyle aynıdır (3 ajanlı sistem ve onun talimatlarının toplamından türetilen tek LLM baseline; aynı model, aynı girdi, aynı şema, aynı tutarlılık kontrolü ve tek tekrar).
- **Model:** Claude Sonnet 5.5 (`claude-sonnet-5-5`). Bu modelde `temperature` parametresi desteklenmediğinden tekrarlanabilirlik tarihli/sabit model kimliği ve önbellekle sağlanır.
- **Prompt geliştirme:** Yalnızca geliştirme verisiyle (pilotun 5 geliştirme ürünü ve 40 etiketli ürünü); iki sisteme eşit emek; en fazla 3 koşu; prompt'lar ana çalışmanın 400 ürününe hiç dokunulmadan dondurulur. Baseline, 3 ajanın dondurulmuş talimatlarının toplamı olarak yeniden türetilir.
- **Kararlar (30 Kasım 2026, sistem koşularından önce):**
  - **Prompt geliştirme yapılmaz.** İki sistem, pilotta dondurulmuş prompt'larla (`v0.2-agents`; kurallardaki "aynı sorun" eki dahil) çalışır. Yukarıdaki geliştirme maddesi uygulanmaz.
  - **İki model koşulu:** Her iki sistem, aynı 400 ürün ve aynı etiketlerle hem Claude Sonnet 5.5 (`claude-sonnet-5-5`, effort `medium`) hem pilot modeli GPT-4o-mini (`gpt-4o-mini-2024-07-18`, temperature 0) ile çalıştırılır. Analiz her model için ayrı ve aynı plana göre yapılır (§5). **Birincil karşılaştırma Sonnet 5.5 koşulundadır**; GPT-4o-mini koşulu ikincildir; iki model koşulunun birbiriyle karşılaştırılması keşifsel olarak raporlanır.

## 5. Analiz planı (pilotla aynı; `docs/kapsam.md` §6, `docs/yontem.md` §7)

- **Ana metrik:** gap tipi micro-F1 (6 tip; Eksik Bilgi support = 0 ise hesaplamadan çıkarılır, yanlış pozitifleri ayrıca raporlanır), yanında 6 tip macro-F1.
- **İkincil:** gap var/yok iki sınıf P/R/F1 + Macro F1 ve accuracy (çoğunluk referansıyla); seviye isabeti (çoğunluk referansıyla) ve 3 seviye macro-F1; tutarsız karar sayısı, maliyet, süre.
- **İstatistik:** 1000 tekrarlı eşleştirilmiş bootstrap (tohum 42), %95 yüzdelik güven aralığı; fark = çok ajanlı − baseline; güven aralığı 0'ı içeriyorsa fark anlamlı değildir. Tanımsız sınıf kuralı yöntem §7.1'deki gibidir.
- **Uygulama:** `src/evaluate.py` değiştirilmeden kullanılır.
- Bu planda olmayan her analiz tezde "ön kayıt dışı / keşifsel" olarak açıkça belirtilir.

# Değerlendirme: Metrikler Nasıl Hesaplanıyor? (adım adım)

Bu belge, ana çalışmada (400 ürün) doğruluk ve F1 değerlerinin nasıl hesaplandığını tezin Yöntem/Bulgular bölümüne aktarılabilecek biçimde adım adım anlatır. Hesaplamayı yapan kod `src/evaluate.py`'dir; metrik kodu pilottakiyle aynıdır (ön kayıt §5). Dayanak: `docs/kapsam.md` §6, `docs/yontem.md` §7, `docs/on_kayit_v2.md` §5.

---

## 0. Girdiler

| Girdi | Dosya | İçerik |
|---|---|---|
| Altın standart | `data/gold_v2/gold_v2_400.csv` (`v0.4-data`) | Her ürün için elle verilmiş etiket: `gap_var` (0/1), 7 tip sütunu (0/1), `seviye` (Yok / Orta / Yüksek) |
| 3 ajanlı sistemin çıktısı | `outputs/runs/test_v2/<koşu>/sonuclar.csv` (+ yedek ürün koşusu) | Aynı sütunlar, sistemin kararı |
| Baseline çıktısı | aynı yapıda | Aynı sütunlar |

- Değerlendirme **yalnızca altın standarttaki 400 ürün** üzerinde yapılır. Etiketleme sırasında "veri uygun değil" çıkan 2 ürün altın standartta yoktur; yerlerine sıradaki 2 yedek ürün etiketlenmiş ve sistemlerden ayrıca geçirilmiştir (aynı model, aynı prompt'lar). Değerlendirmede ana koşu ile yedek ürün koşusunun sonuçları birleştirilir; bir ürün iki koşuda birden olamaz.
- Her ürün için üç kayıt yan yana konur: altın standart, 3 ajanlı sistem, baseline.
- Değerlendirme her model için ayrı yapılır: **Sonnet 5.5 (birincil)** ve **GPT-4o-mini (ikincil)**.

**Tip listesi:** Beden/Kalıp, Renk, Görsel, Kalite, Malzeme, Dayanıklılık, Eksik Bilgi (7 tip).
**Hesaplamaya giren tipler:** ilk 6 tip. Eksik Bilgi ana hesaplamaya girmez; destek (support) sayısı ve sistemlerin bu tipteki yanlış pozitifleri ayrıca raporlanır (kapsam §6).

---

## 1. Temel sayımlar: TP, FP, FN

Her sınıf (ör. "Malzeme" tipi) için ürünler tek tek gezilir ve şu üç sayı tutulur:

| | Altın standart: VAR | Altın standart: YOK |
|---|---|---|
| **Sistem: VAR** | TP (doğru pozitif) | FP (yanlış pozitif) |
| **Sistem: YOK** | FN (yanlış negatif) | TN (doğru negatif; F1'de kullanılmaz) |

- **Support** (destek) = TP + FN = altın standartta o sınıfın gerçekten işaretli olduğu ürün sayısı.

## 2. Precision, Recall, F1

Her sınıf için:

- **Precision (kesinlik)** P = TP / (TP + FP) → sistemin "var" dediklerinin ne kadarı gerçekten var?
- **Recall (duyarlılık)** R = TP / (TP + FN) → gerçekten var olanların ne kadarını sistem buldu?
- **F1** = 2 · P · R / (P + R) → ikisinin harmonik ortalaması.

**Sıfıra bölme kuralları:**
- P veya R'nin paydası 0 ise o değer 0 sayılır.
- P + R = 0 ise F1 = 0.
- **Tanımsız sınıf kuralı:** Bir sınıfta TP + FP + FN = 0 ise (ne altın standartta ne sistemde hiç yok) F1 tanımsızdır ve macro ortalamaya katılmaz. Bu durum özellikle bootstrap örneklemlerinde nadir tiplerde ortaya çıkabilir.

## 3. Ana metrik: gap tipi micro-F1

Her ürün 6 tipin her biri için ayrı bir "var/yok" kararıdır; 400 ürün × 6 tip = **2400 karar**.

1. 6 tipin her biri için TP, FP, FN sayılır (Adım 1).
2. Bu sayılar **6 tip üzerinden toplanır**: TP_top = ΣTP, FP_top = ΣFP, FN_top = ΣFN.
3. Micro precision = TP_top / (TP_top + FP_top); micro recall = TP_top / (TP_top + FN_top).
4. **Micro-F1** = 2 · P · R / (P + R).

Micro-F1'de her tekil karar eşit ağırlıktadır; sık görülen tipler (ör. Beden/Kalıp) sonucu daha çok etkiler.

**Küçük örnek (3 ürün, 2 tip):**

| Ürün | Altın st. | Sistem | Beden/Kalıp | Malzeme |
|---|---|---|---|---|
| A | Beden/Kalıp | Beden/Kalıp, Malzeme | TP | FP |
| B | Malzeme | — | — | FN |
| C | Beden/Kalıp, Malzeme | Beden/Kalıp, Malzeme | TP | TP |

Toplam: TP = 3, FP = 1, FN = 1 → P = 3/4 = 0,75; R = 3/4 = 0,75; micro-F1 = 0,75.

## 4. Gap tipi macro-F1 (6 tip)

1. Her tip için F1 ayrı hesaplanır (Adım 2).
2. Tanımlı olan F1 değerlerinin **basit ortalaması** alınır.

Macro-F1'de her tip eşit ağırlıktadır; nadir tiplerdeki başarı/başarısızlık sonucu micro-F1'e göre daha çok etkiler. Tip bazında P/R/F1 ve support değerleri `tip_bazinda.csv`'dedir.

Yukarıdaki örnekte: Beden/Kalıp F1 = 1,0 (TP 2, FP 0, FN 0); Malzeme P = 1/2, R = 1/2, F1 = 0,5 → macro-F1 = (1,0 + 0,5) / 2 = 0,75.

## 5. İkincil metrik: gap var / yok

Her ürünün tek bir `gap_var` kararı vardır (Evet = 1, Hayır = 0).

1. **"Evet" sınıfı** için TP/FP/FN sayılır ve F1 hesaplanır (pozitif = Evet).
2. **"Hayır" sınıfı** için aynı işlem tekrarlanır (pozitif = Hayır).
3. **Macro F1** = (F1_Evet + F1_Hayır) / 2.
4. **Accuracy** = doğru `gap_var` kararı sayısı / 400.

**Çoğunluk referansı:** Accuracy tek başına yanıltıcı olabildiğinden (ürünlerin çoğu "gap var" olduğu için), her ürüne "Evet" diyen yapay bir sistemin accuracy ve Macro F1'i de raporlanır. Bir sistemin accuracy'si ancak bu referansla birlikte yorumlanır.

## 6. İkincil metrik: seviye

Seviye 3 sınıflıdır: Yok, Orta, Yüksek.

1. **Seviye isabeti** = sistemin seviyesi altın standartla aynı olan ürün sayısı / 400.
2. **3 seviye macro-F1:** Her seviye için (o seviye = pozitif) F1 hesaplanır; tanımlı olanların ortalaması alınır.
3. **Çoğunluk referansı:** Altın standartta en sık görülen seviyeyi her ürüne veren yapay sistemin isabeti ve macro-F1'i (pilotta "Orta", %70).

## 7. Ürün bazında doğruluk

`urun_bazinda.csv`'de her ürün için:
- `tip_dogru` = 1 → 6 tipin **hepsi** altın standartla aynı (tam eşleşme).
- `seviye_dogru` = 1 → seviye aynı.
- `tutarsiz` = 1 → sistemin kararı tutarlılık kontrolünden tekrar sonrası da geçemedi. Bu kararlar düzeltilmeden, **olduğu gibi** değerlendirilir; sayısı ayrıca raporlanır.

Bu dosya hata analizi içindir; ana metriği etkilemez.

## 8. İstatistiksel karşılaştırma: eşleştirilmiş bootstrap

Amaç: "3 ajanlı sistemin baseline'dan farkı, test kümesindeki ürünlerin şans eseri seçilmesinden kaynaklanıyor olabilir mi?" sorusunu yanıtlamak.

1. **Noktasal fark:** Tüm 400 ürün üzerinde fark = metrik(3 ajan) − metrik(baseline).
2. **Yeniden örnekleme:** 400 ürün arasından **yerine koyarak** 400 ürün çekilir (bir ürün birden fazla kez gelebilir, bazıları hiç gelmeyebilir). Rastgelelik tohumu 42'dir; aynı tohumla sonuçlar her seferinde aynı çıkar.
3. **Eşleştirme:** Aynı çekilen ürün listesi **iki sisteme birden** uygulanır. Böylece iki sistem her tekrarda tam olarak aynı ürünler üzerinde karşılaştırılır; ürünlerin kolay/zor olmasından gelen değişkenlik farktan düşülür.
4. Bu örneklemde her iki sistemin metriği ve aradaki fark hesaplanır.
5. Adım 2–4 **1000 kez** tekrarlanır → 1000 fark değeri.
6. **%95 güven aralığı (GA):** 1000 fark sıralanır; alt sınır %2,5'lik, üst sınır %97,5'lik değerdir (yüzdelik yöntemi). Tanımsız çıkan tekrarlar (ör. bir örneklemde bir sınıf hiç yoksa) bu hesaba katılmaz; geçerli tekrar sayısı raporlanır.
7. **Karar kuralı:** GA 0'ı içermiyorsa fark istatistiksel olarak anlamlıdır (alt sınır > 0 → 3 ajan daha iyi; üst sınır < 0 → baseline daha iyi). GA 0'ı içeriyorsa fark anlamlı değildir.
8. **"Fark ≤ 0 oranı":** 1000 tekrarın kaçında farkın 0 veya altında kaldığıdır; betimleyici bilgi olarak verilir (karar kuralı Adım 7'dir).

Bootstrap şu metriklere uygulanır: gap tipi micro-F1 (ana), gap tipi macro-F1, gap var/yok Macro F1 ve accuracy, seviye isabeti, 3 seviye macro-F1.

## 9. Süreç ölçüleri (doğruluk değil)

- **Tutarsız karar sayısı** (Adım 7).
- **Eşdeğer maliyet ($) ve API süresi:** her ürünün ilk (ücretli) çağrısının değerleri; önbellekten gelen çağrılar da bu değerle sayılır, böylece iki sistem eşit koşulda karşılaştırılır.

## 10. Çıktı dosyaları

`reports/degerlendirme_v2/<model>/` altında:

| Dosya | İçerik |
|---|---|
| `girdi.json` | Altın standart dosyasının SHA-256 özeti ve sürüm etiketi, koşu kimlikleri, model, prompt özeti, bootstrap ayarları, uyarılar |
| `metrikler.csv` | Her sistemin tüm metrikleri + %95 GA; çoğunluk referansları |
| `tip_bazinda.csv` | 7 tipin her biri için TP/FP/FN/P/R/F1/support |
| `karsilastirma.csv` | Fark, %95 GA, fark ≤ 0 oranı, anlamlı mı |
| `urun_bazinda.csv` | Her ürün için altın standart ve iki sistemin kararı, doğru/yanlış, tutarsız |
| `rapor.md` | Yukarıdakilerin okunabilir özeti |

## 11. Tezde yazılabilecek kısa yöntem metni (taslak)

> Sistemler, 400 ürünlük elle etiketlenmiş test kümesinde altın standarda göre değerlendirilmiştir. Ana metrik, altı gap tipi üzerinden hesaplanan micro-F1'dir: her ürün–tip çifti bir ikili karar olarak ele alınmış, doğru pozitif, yanlış pozitif ve yanlış negatif sayıları tipler üzerinden toplanarak kesinlik, duyarlılık ve F1 hesaplanmıştır. Her tipe eşit ağırlık veren macro-F1 de raporlanmıştır. "Eksik Bilgi" tipi ana hesaplamaya alınmamış, destek sayısı ve yanlış pozitifleri ayrıca verilmiştir. İkincil olarak gap var/yok kararı için iki sınıflı Macro F1 ve doğruluk, seviye için isabet oranı ve üç seviyeli macro-F1 hesaplanmış; doğruluk değerleri, en sık sınıfı her ürüne atayan çoğunluk referansıyla birlikte verilmiştir. İki sistem arasındaki fark, 1000 tekrarlı eşleştirilmiş bootstrap (ürünler yerine koyarak yeniden örneklenmiş, her tekrarda aynı örneklem iki sisteme uygulanmış, tohum 42) ile sınanmış; farkın %95 yüzdelik güven aralığı sıfırı içermediğinde fark anlamlı kabul edilmiştir. Tutarlılık kontrolünden geçemeyen kararlar düzeltilmeden değerlendirmeye alınmıştır.

## 12. Ön kayıttan sapmalar / kod notları

- `src/evaluate.py`'de **metrik ve bootstrap kodu değiştirilmemiştir.** Ana çalışma için yalnızca şunlar eklenmiştir (1 Aralık 2026, sonuçlara bakılmadan önce):
  - ana çalışmanın altın standart klasörü için erişim kilidi denetimi,
  - `girdi.json`'da doğru sürüm etiketi (`v0.4-data`),
  - ana koşu ile yedek ürün koşusunun sonuçlarını birleştirme (bir ürün iki koşuda olamaz; sistem ve model aynı olmalı).

---

## 13. Ana çalışma sonuçları (1 Aralık 2026)

Kaynak dosyalar: `reports/degerlendirme_v2/sonnet/` (birincil) ve `reports/degerlendirme_v2/gpt4omini/` (ikincil). Altın standart: 400 ürün, `v0.4-data`, SHA-256 `2b71048fc659…`. Her sistemde 400/400 ürün işlendi, hatalı ürün yok.

### 13.1 Adım adım örnek: Sonnet 5.5, ana metrik (gap tipi micro-F1)

Tip bazında sayımlar (`tip_bazinda.csv`):

| Tip | Support | 3 ajan TP / FP / FN | Baseline TP / FP / FN |
|---|---|---|---|
| Beden/Kalıp | 272 | 241 / 21 / 31 | 238 / 12 / 34 |
| Renk | 13 | 12 / 6 / 1 | 11 / 6 / 2 |
| Görsel | 33 | 19 / 9 / 14 | 22 / 13 / 11 |
| Kalite | 105 | 34 / 25 / 71 | 38 / 27 / 67 |
| Malzeme | 127 | 102 / 49 / 25 | 92 / 36 / 35 |
| Dayanıklılık | 107 | 83 / 10 / 24 | 86 / 11 / 21 |
| **Toplam (6 tip)** | **657** | **491 / 120 / 166** | **487 / 105 / 170** |

**3 ajan:**
- P = 491 / (491 + 120) = 491 / 611 = **0,804**
- R = 491 / (491 + 166) = 491 / 657 = **0,747**
- micro-F1 = 2 · 0,804 · 0,747 / (0,804 + 0,747) = **0,774**

**Baseline:**
- P = 487 / 592 = **0,823**
- R = 487 / 657 = **0,741**
- micro-F1 = **0,780**

**Fark** = 0,774 − 0,780 = **−0,005**; bootstrap %95 GA [−0,028, 0,016] → 0'ı içeriyor → **anlamlı değil**.

### 13.2 Birincil karşılaştırma: Claude Sonnet 5.5

| Metrik | 3 ajan | Baseline | Fark [%95 GA] | Anlamlı |
|---|---|---|---|---|
| Gap tipi micro-F1 (ana) | 0,774 | 0,780 | −0,005 [−0,028, 0,016] | hayır |
| Gap tipi macro-F1 (6 tip) | 0,713 | 0,717 | −0,004 [−0,052, 0,044] | hayır |
| Gap var/yok Macro F1 | 0,785 | 0,805 | −0,020 [−0,076, 0,035] | hayır |
| Gap var/yok accuracy | 0,895 | 0,902 | −0,007 [−0,037, 0,020] | hayır |
| Seviye isabeti | 0,652 | 0,650 | 0,002 [−0,045, 0,047] | hayır |
| Seviye macro-F1 | 0,643 | 0,652 | −0,009 [−0,057, 0,040] | hayır |

Çoğunluk referansları: hep "Evet" → accuracy 0,868, Macro F1 0,465; hep "Yüksek" → seviye isabeti 0,535, macro-F1 0,232.
Süreç: tutarsız karar 0 / 1; eşdeğer maliyet 11,72 $ / 5,33 $; API süresi 7072 sn / 3166 sn.

**Yorum:** Sonnet 5.5 koşulunda 3 ajanlı sistemin ana metrikte ölçülebilir avantajı yoktur; fark %95 GA ile [−0,028, 0,016] aralığındadır. İkincil metriklerin hiçbirinde de anlamlı fark yoktur.

### 13.3 İkincil karşılaştırma: GPT-4o-mini

| Metrik | 3 ajan | Baseline | Fark [%95 GA] | Anlamlı |
|---|---|---|---|---|
| Gap tipi micro-F1 (ana) | 0,689 | 0,671 | 0,018 [−0,009, 0,047] | hayır |
| Gap tipi macro-F1 (6 tip) | 0,549 | 0,548 | 0,002 [−0,043, 0,047] | hayır |
| Gap var/yok Macro F1 | 0,754 | 0,465 | 0,290 [0,217, 0,350] | **evet** |
| Gap var/yok accuracy | 0,900 | 0,868 | 0,032 [0,002, 0,060] | **evet** |
| Seviye isabeti | 0,623 | 0,598 | 0,025 [−0,035, 0,082] | hayır |
| Seviye macro-F1 | 0,584 | 0,392 | 0,193 [0,124, 0,254] | **evet** |

Süreç: tutarsız karar 62 / 223; eşdeğer maliyet 0,91 $ / 0,73 $.
Not: GPT-4o-mini baseline 400 ürünün **hepsine** "gap var" demiştir (altın standartta 347); bu yüzden "Hayır" sınıfı F1'i 0, Macro F1'i çoğunluk referansıyla aynıdır (0,465).

**Yorum:** Bu koşuldaki farklar ön kayıtlı ikincil analizdir (ön kayıt §4) ve birincil sonucun yerine geçmez. İki model koşulunun karşılaştırılması ve buna dayanan yorum (ör. mimarinin katkısının zayıf modelde karar tutarlılığında ve gap var/yok ayrımında görülmesi, güçlü modelde görülmemesi) keşifseldir. Anlamlı çıkan üç metrik 6 metrik × 2 model içinden gelir ve ön kayıtta çoklu karşılaştırma düzeltmesi tanımlı değildir; ayrıca bu farkların büyük kısmı baseline'ın her ürüne "gap var" demesinden kaynaklanır.

### 13.4 Eksik Bilgi notu

Ön kayıtta Eksik Bilgi'nin "support = 0 ise" hesaplamadan çıkarılacağı yazılmıştır; ana çalışmanın altın standardında Eksik Bilgi support'u **3**'tür. Ana metrik, ön kayıttaki "6 tip" tanımı ve değiştirilmeden kullanılan `evaluate.py` gereği 6 tip üzerinden hesaplanmıştır. Eksik Bilgi ayrıca: Sonnet 3 ajan TP 0 / FP 1, baseline TP 0 / FP 0; GPT-4o-mini 3 ajan TP 1 / FP 15, baseline TP 2 / FP 10. Bu sapma tezde açıkça belirtilmelidir.

**Karar (2 Aralık 2026):** Ana metrik ön kayıttaki gibi 6 tip kalır; 7 tipli duyarlılık analizi yapılmaz.

7 tipli nokta tahmini (keşifsel): Sonnet 0,772 / 0,778; GPT-4o-mini 0,681 / 0,668; sonuç değişmiyor.

# Değerlendirme Raporu

Altın standart: 400 ürün (`v0.4-data`, sha256 `2b71048fc659`) · Koşular: multi_agent `2026-12-01_155453_multi_agent_ana-gpt4omini+2026-12-01_190833_multi_agent_ana-yedek-gpt4omini`, baseline `2026-12-01_173327_baseline_ana-gpt4omini+2026-12-01_190916_baseline_ana-yedek-gpt4omini` · Bootstrap: 1000 tekrar, tohum 42

## Metrikler ve eşleştirilmiş karşılaştırma

| Metrik | 3 ajan | Baseline | Fark (3 ajan − baseline) [%95 GA] | Fark ≤ 0 oranı | Anlamlı |
|---|---|---|---|---|---|
| Gap tipi micro-F1 (ana) | 0.689 | 0.671 | 0.018 [-0.009, 0.047] | 0.104 | hayır |
| Gap tipi macro-F1 (6 tip) | 0.549 | 0.548 | 0.002 [-0.043, 0.047] | 0.529 | hayır |
| Gap var/yok Macro F1 | 0.754 | 0.465 | 0.290 [0.217, 0.350] | 0.000 | evet |
| Gap var/yok accuracy | 0.900 | 0.868 | 0.032 [0.002, 0.060] | 0.025 | evet |
| Seviye isabeti | 0.623 | 0.598 | 0.025 [-0.035, 0.082] | 0.242 | hayır |
| Seviye macro-F1 (3 seviye) | 0.584 | 0.392 | 0.193 [0.124, 0.254] | 0.000 | evet |

Çoğunluk referansları: hep "Evet" → accuracy 0.868, Macro F1 0.465; hep "Yüksek" → seviye isabeti 0.535, 3 seviye macro-F1 0.232.

## Tip bazında (6 tip; Eksik Bilgi ayrıca)

| Tip | Support | 3 ajan P / R / F1 | Baseline P / R / F1 |
|---|---|---|---|
| Beden/Kalıp | 272 | 0.89 / 0.91 / 0.90 | 0.77 / 0.97 / 0.86 |
| Renk | 13 | 1.00 / 0.23 / 0.38 | 0.33 / 0.23 / 0.27 |
| Görsel | 33 | 0.47 / 0.48 / 0.48 | 0.47 / 0.45 / 0.46 |
| Kalite | 105 | 0.40 / 0.31 / 0.35 | 0.35 / 0.85 / 0.50 |
| Malzeme | 127 | 0.59 / 0.77 / 0.67 | 0.57 / 0.71 / 0.63 |
| Dayanıklılık | 107 | 0.79 / 0.39 / 0.52 | 0.75 / 0.46 / 0.57 |
| Eksik Bilgi (hesaplama dışı) | 3 | 0.06 / 0.33 / 0.11 | 0.17 / 0.67 / 0.27 |

## Süreç

| | 3 ajan | Baseline |
|---|---|---|
| Tutarsız karar | 62 | 223 |
| Eksik Bilgi yanlış pozitif | 15 | 10 |
| Eşdeğer maliyet ($) | 0.911355 | 0.726968 |
| Eşdeğer API süresi (sn) | 5919.8 | 4667.3 |

Noktasal değerler tüm test kümesi üzerindendir; güven aralıkları `metrikler.csv` ve `karsilastirma.csv` dosyalarındadır. Tanımsız sınıf kuralı ve bootstrap ayrıntısı: `girdi.json`.

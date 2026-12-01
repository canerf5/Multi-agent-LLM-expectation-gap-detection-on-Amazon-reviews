# Değerlendirme Raporu

Altın standart: 400 ürün (`v0.4-data`, sha256 `2b71048fc659`) · Koşular: multi_agent `2026-12-01_130351_multi_agent_ana-sonnet+2026-12-01_190728_multi_agent_ana-yedek-sonnet`, baseline `2026-12-01_150207_baseline_ana-sonnet+2026-12-01_190812_baseline_ana-yedek-sonnet` · Bootstrap: 1000 tekrar, tohum 42

## Metrikler ve eşleştirilmiş karşılaştırma

| Metrik | 3 ajan | Baseline | Fark (3 ajan − baseline) [%95 GA] | Fark ≤ 0 oranı | Anlamlı |
|---|---|---|---|---|---|
| Gap tipi micro-F1 (ana) | 0.774 | 0.780 | -0.005 [-0.028, 0.016] | 0.694 | hayır |
| Gap tipi macro-F1 (6 tip) | 0.713 | 0.717 | -0.004 [-0.052, 0.044] | 0.576 | hayır |
| Gap var/yok Macro F1 | 0.785 | 0.805 | -0.020 [-0.076, 0.035] | 0.782 | hayır |
| Gap var/yok accuracy | 0.895 | 0.902 | -0.007 [-0.037, 0.020] | 0.751 | hayır |
| Seviye isabeti | 0.652 | 0.650 | 0.002 [-0.045, 0.047] | 0.470 | hayır |
| Seviye macro-F1 (3 seviye) | 0.643 | 0.652 | -0.009 [-0.057, 0.040] | 0.638 | hayır |

Çoğunluk referansları: hep "Evet" → accuracy 0.868, Macro F1 0.465; hep "Yüksek" → seviye isabeti 0.535, 3 seviye macro-F1 0.232.

## Tip bazında (6 tip; Eksik Bilgi ayrıca)

| Tip | Support | 3 ajan P / R / F1 | Baseline P / R / F1 |
|---|---|---|---|
| Beden/Kalıp | 272 | 0.92 / 0.89 / 0.90 | 0.95 / 0.88 / 0.91 |
| Renk | 13 | 0.67 / 0.92 / 0.77 | 0.65 / 0.85 / 0.73 |
| Görsel | 33 | 0.68 / 0.58 / 0.62 | 0.63 / 0.67 / 0.65 |
| Kalite | 105 | 0.58 / 0.32 / 0.41 | 0.58 / 0.36 / 0.45 |
| Malzeme | 127 | 0.68 / 0.80 / 0.73 | 0.72 / 0.72 / 0.72 |
| Dayanıklılık | 107 | 0.89 / 0.78 / 0.83 | 0.89 / 0.80 / 0.84 |
| Eksik Bilgi (hesaplama dışı) | 3 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |

## Süreç

| | 3 ajan | Baseline |
|---|---|---|
| Tutarsız karar | 0 | 1 |
| Eksik Bilgi yanlış pozitif | 1 | 0 |
| Eşdeğer maliyet ($) | 11.719455 | 5.328597 |
| Eşdeğer API süresi (sn) | 7071.9 | 3165.7 |

Noktasal değerler tüm test kümesi üzerindendir; güven aralıkları `metrikler.csv` ve `karsilastirma.csv` dosyalarındadır. Tanımsız sınıf kuralı ve bootstrap ayrıntısı: `girdi.json`.

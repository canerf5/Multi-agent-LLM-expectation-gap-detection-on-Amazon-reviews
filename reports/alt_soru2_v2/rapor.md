# Alt Soru 2 — Gap tipleri ve ürün puanı

Veri: 400 ürünün 3 ajanlı sistem çıktısı (koşu `2026-12-01_130351_multi_agent_ana-sonnet + 2026-12-01_190728_multi_agent_ana-yedek-sonnet`); puan = ürünün veri setindeki tüm yorumlarından hesaplanan ortalama (tüm ürünlerde ortalama 3.92). Gap tespit edilen ürün: 339/400.

Mann-Whitney U (iki yönlü), Holm düzeltmesi (α = 0,05). r = rank-biserial korelasyon (r > 0: tipe sahip ürünlerin puanı daha düşük).

| Tip | Ürün (oran) | Ort. puan: var / yok | Medyan: var / yok | U | p | p (Holm) | r | Anlamlı |
|---|---|---|---|---|---|---|---|---|
| Beden/Kalıp | 262 (65.5%) | 3.89 / 3.98 | 4.03 / 4.09 | 16033.5 | 0.0629 | 0.3776 | 0.113 | hayır |
| Renk | 18 (4.5%) | 3.85 / 3.92 | 3.95 / 4.07 | 2963.5 | 0.3227 | 1.0000 | 0.138 | hayır |
| Görsel | 28 (7.0%) | 3.69 / 3.94 | 3.93 / 4.08 | 3816.5 | 0.0184 | 0.1287 | 0.267 | hayır |
| Kalite | 59 (14.8%) | 3.87 / 3.93 | 4.00 / 4.08 | 9150.5 | 0.2678 | 1.0000 | 0.090 | hayır |
| Malzeme | 151 (37.8%) | 3.88 / 3.94 | 4.05 / 4.07 | 17867.0 | 0.4057 | 1.0000 | 0.050 | hayır |
| Dayanıklılık | 93 (23.2%) | 3.96 / 3.91 | 4.10 / 4.05 | 15154.5 | 0.3684 | 1.0000 | -0.062 | hayır |
| Eksik Bilgi | 1 (0.2%) | 3.94 / 3.92 | 3.94 / 4.07 | 161.5 | 0.7453 | 1.0000 | 0.190 | hayır |

Sınırlılık: analiz elle etiket yerine sistem çıktısına dayanır; Sonnet 5.5 3 ajanlı sistemin ana çalışma test kümesindeki gap tipi micro-F1'i 0,774 bu analizin güvenilirliği için referanstır.

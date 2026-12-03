# Hata analizi — ana çalışma, Sonnet 5.5, 3 ajanlı sistem (keşifsel)

400 ürün; en az bir hatası olan ürün: 244; hatalı karar: 425. Atama kuralları: `src/10_hata_analizi.py` başlığı.

## Kaynağa göre

| Kaynak | Hatalı karar | Oran |
|---|---|---|
| Ajan 2 | 293 | 68.9% |
| Ajan 3 | 97 | 22.8% |
| Ajan 1 / Ajan 3 | 28 | 6.6% |
| Ajan 1 | 7 | 1.6% |

## Hata türü ve alt neden

| Hata | Kaynak | Alt neden | Sayı |
|---|---|---|---|
| gap var→yok | Ajan 2 | hiçbir tipte aday yok | 20 |
| gap var→yok | Ajan 3 | aday vardı | 5 |
| gap yok→var | Ajan 2 | Ajan 2 aday üretti | 15 |
| gap yok→var | Ajan 3 | aday olmadan | 2 |
| seviye Orta→Yüksek | Ajan 1 / Ajan 3 | dayanılan iddia Ajan 1'de somut | 28 |
| seviye Yüksek→Orta | Ajan 1 | altın tiplerinde somut iddia yok | 7 |
| seviye Yüksek→Orta | Ajan 3 | somut iddia vardı, çelişki kurulmadı | 62 |
| tip FN | Ajan 2 | her grupta < 2 yorum | 109 |
| tip FN | Ajan 2 | ilgili grup yok (başka tip / ilgisiz / atlandı) | 34 |
| tip FN | Ajan 3 | aday elendi | 23 |
| tip FP | Ajan 2 | Ajan 2 en az 2 yorum topladı | 115 |
| tip FP | Ajan 3 | aday olmadan eklendi | 5 |

## Tip bazında (tip hataları)

| Tip | FN: Ajan 2 | FN: Ajan 3 | FP: Ajan 2 | FP: Ajan 3 |
|---|---|---|---|---|
| Beden/Kalıp | 25 | 6 | 20 | 1 |
| Renk | 1 | 0 | 6 | 0 |
| Görsel | 11 | 3 | 8 | 1 |
| Kalite | 63 | 8 | 22 | 3 |
| Malzeme | 22 | 3 | 49 | 0 |
| Dayanıklılık | 21 | 3 | 10 | 0 |

Tutarsız karar: 0.

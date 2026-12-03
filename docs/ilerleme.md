# İlerleme

Son güncelleme: 3 Aralık 2026 (kapsam 3.0)

Çalışma iki aşamalıdır: **pilot** (Faz 1–8; 200 ürünlük örneklem, 40 ürünlük test kümesi, GPT-4o-mini) ve **ana çalışma** (A1–A4; pilottan bağımsız 400 ürünlük yeni test kümesi, Claude Sonnet 5.5 birincil, GPT-4o-mini ikincil). Faz 9 ve 10 iki aşamaya ortaktır.

| Faz | Durum | Bitiş | Kanıt |
|---|---|---|---|
| 1. Kurulum | ✅ Bitti | 24 Ekim 2026 | `3c90537` |
| 2. Veri toplama | ✅ Bitti | 24 Ekim 2026 | `e5a9619`, tag `v0.1-sample` |
| 3. Etiketleme kuralları | ✅ Bitti (sürüm 2) | 29 Ekim 2026 | `docs/etiketleme_kurallari.md` |
| 4. 40 ürün gold etiketleme | ✅ Bitti | 29 Ekim 2026 | `726c41d`, tag `v0.1-data` |
| 5. 3 ajan | ✅ Bitti (prompt'lar donduruldu) | 30 Ekim 2026 | `7d5646a` + bu commit; `outputs/runs/index.csv` (dev deneme 1–3) |
| 6. Baseline + 5 dev ürünle deneme | ✅ Bitti (baseline donduruldu) | 30 Ekim 2026 | tag `v0.2-agents` |
| 7. 200 ürün tam koşu | ✅ Bitti | 30 Ekim 2026 | `outputs/runs/all/` |
| 8. Değerlendirme (pilot) | ✅ Bitti | 30 Ekim 2026 | `reports/degerlendirme/2026-10-30_215304/`, tag `v0.3-results` |
| **Ana çalışma** | | | |
| A1. Ön kayıt + 400 ürünlük yeni örneklem | ✅ Bitti | 26 Kasım 2026 | `c35c1d1`; `docs/on_kayit_v2.md`, `reports/orneklem_v2_raporu.md` |
| A2. 400 ürün etiketleme (altın standart v2) | ✅ Bitti (donduruldu) | 30 Kasım 2026 | `8442fe0`, tag `v0.4-data` |
| A3. Model profili (Sonnet 5.5) + 4 tam koşu | ✅ Bitti | 1 Aralık 2026 | `a5bf904`, `267a675`; `outputs/runs/test_v2/`, `outputs/runs/reserve_v2/` |
| A4. Değerlendirme (iki model) | ✅ Bitti | 2 Aralık 2026 | `133acbb`, tag `v0.5-results`; `reports/degerlendirme_v2/`, `docs/degerlendirme_hesaplama.md` |
| **9. Hata analizi + alt sorular** | ✅ Bitti (Alt Soru 2, Alt Soru 3 ve hata analizi ana çalışmada) | — | — |
| 10. Tez yazımı | Bekliyor | — | tag `v1.0-final` |

## Biten fazların özeti

**Faz 1 — Kurulum:** `.venv`, bağımlılıklar, GitHub bağlantısı.

**Faz 2 — Veri toplama:** Amazon Reviews 2023, Clothing_Shoes_and_Jewelry; yorum ve meta dosyalarının tamamı okundu (66 milyon yorum, 7,2 milyon ürün). Kurallar: ≥10 yorum, ≥3 negatif yorum, kapsam filtresi (giyim, ayakkabı, bot, spor giyim; takı/saat/çanta/aksesuar/kostüm hariç), dolu sayfa, tekrarlı yorum ayıklama. 204.789 uygun ürün arasından seed = 42 ile 200 ürün + 10 yedek. Rapor: `reports/orneklem_raporu.md`.

**Faz 3–4 — Etiketleme:**
- İlk etiketleme yapıldı ve ayrı commit olarak saklandı (`4c6896a`).
- Tutarlılık kontrolünde iki belirsizlik bulundu: "Kalite" tipinin Malzeme/Dayanıklılık ile örtüşmesi (aynı yorumların iki tipe sayılması) ve "açık iddia" tanımı.
- Kurallar sürüm 2: tek konu kuralı, tip tanımları ve öncelik, "somut iddia" şartı, kullanılmış ürün gönderimi = satıcı hatası.
- 40 ürün yeni kurallarla yeniden gözden geçirildi: 29 üründe 91 alan değişti (`data/gold/gozden_gecirme_degisiklikler.csv`).
- Altın standart (`data/gold/gold_40.csv`): 36 gap var / 4 yok; 62 tip etiketi (Beden/Kalıp 24, Malzeme 13, Dayanıklılık 13, Renk 5, Kalite 5, Görsel 2, Eksik Bilgi 0); seviye 8 Yüksek / 28 Orta / 4 Yok. Hiçbir gold ürün "veri uygun değil" çıkmadı, yedek kullanılmadı.
- Metrik kararları `docs/kapsam.md` §6'ya işlendi (ana metrik gap tipi micro-F1, bootstrap güven aralığı).

## Faz 5 — 3 ajan (bitti, 30 Ekim 2026)

**Model:** `gpt-4o-mini-2024-07-18`; erişim (model listesi) ve fiyat ($0,15 / $0,60 per 1M token) 30 Ekim 2026'da doğrulandı, `config.yaml` > `model_verified: true`.

**Dev denemeleri** (her biri 5 ürün; kayıt `outputs/runs/dev/`, özet `outputs/runs/index.csv`):

| Koşu | Değişiklik | Tekrar gereken | Tutarsız | Eşdeğer maliyet |
|---|---|---|---|---|
| deneme1 (geriye dönük arşiv) | İlk prompt'lar | 4/5 | 2/5 | $0,0086 |
| deneme2 | Yapılandırılmış öneri (tip, sayfa iddiası, müşteri deneyimi, işlem, düzeltme); yeni tutarlılık kontrolleri (iddia yokken Yüksek, alıntı doğruluğu, öneri–tip eşleşmesi); Ajan 1/2 netleştirmeleri | 3/5 | 1/5 | $0,0097 |
| deneme3 | Ajan 2 Eksik Bilgi tanımı, Ajan 3 "son kontrol" listesi ve öneri içeriği, Ajan 1 somut = doğrulanabilir | 2/5 | 1/5 | $0,0092 |
| dogrulama-nihai-prompt | Geliştirme denemesi değil: şablonlar değişmedi, kurallara "aynı sorun" tanımı eklendi; sonrasında hiçbir şey değiştirilmedi | 1/5 | 0/5 | $0,0085 |

**Dondurma:** Kapsam §6 "Prompt geliştirme sınırı" (her sistem en fazla 3 dev koşusu) gereği 3 ajanlı sistemin prompt'ları deneme3 haliyle donduruldu. Seçim, önceden belirlenen kurala ve süreç ölçülerine (tekrar/tutarsız) dayanır; ürün bazında "en iyi" deneme seçilmedi (dev ürünlerinin etiketi yok).

**Dev'de gözlenen ve düzeltilmeden bırakılan hatalar** (hata analizi ve tezde bulgu olarak): Ajan 3'ün 2 yorumlu bir tipi atlaması (B08V4QYTR6, Kalite); tekrar sorulunca çelişkili cevap (B0747LCQB1: gap var ama tip yok → tutarsız); somut iddiayla doğrudan çelişmeyen şikayete Yüksek verme (B08V4QYTR6, B06XGZMBL2); öneride şikayetlerde geçmeyen ayrıntı; Ajan 1'in materyal içeren ifadeyi Görsel'e koyması (B000XRJK5Q).

**Kayıt altyapısı:** `src/runs.py` (her koşu ayrı klasör: manifest, prompt'lar, ürün çıktıları, `sonuclar.csv`, `olcumler.json`; `index.csv`); `llm.py` çağrı süresi ve önbellekli çağrılar için eşdeğer maliyet. Değerlendirme kaydının yapısı kapsam §6'da tanımlı (Faz 8).

**Testler:** `tests/test_faz5.py` (27) + `tests/test_bariyer.py` (9) = 36 API'siz test geçti.

**İlk hazırlık (29 Ekim 2026):** `src/schemas.py`, `src/llm.py`, `src/agents.py`, `src/pipeline.py`, `prompts/*.md`; önbellek, maliyet logu, tutarlılık kontrolü (1 tekrar, sonra "tutarsız" işareti), girdi bütünlüğü kontrolü ve gold kilidi (kullanıcı kilidi + git kontrolleri) çalışıyor.

**Gold bariyeri (29 Ekim 2026):** izin kuralları + tüm araçlar için PreToolUse hook'u; ayrıntı CLAUDE.md "Gold bariyeri" bölümünde. Gerçek oturumda denendi: yasak kalıp içeren zararsız komut engellendi, dev işleri geçti. Gold sızıntı denetimi için `src/audit_gold.py` (kullanıcı çalıştırır).

## Faz 6 — Baseline (bitti, 30 Ekim 2026)

- **Baseline:** `prompts/baseline.md` (üç ajan prompt'unun talimatlarının toplamı; karşılaştırma `docs/yontem.md` Ek B), `src/baseline.py`. Aynı girdi, kural bölümleri, sonuç şeması, tutarlılık kontrolü ve tek tekrar (`agents.checked_call`, iki sisteme ortak; 3 ajanlı sistemin davranışı önbellekten yeniden oynatılarak değişmediği doğrulandı).
- **Dev koşusu 1 ve dondurma:** tekrar gereken 5/5, tutarsız 4/5, $0,0098 (3 ajan doğrulama koşusu: 1/5, 0/5, $0,0085). Hataların tümü talimat uyumsuzluğu (çoğunlukla tek yoruma dayanan tip); uyarlama hatası yok. Ek koşu ya yeni talimat ya ara adım gerektireceği için yapılmadı; baseline deneme 1 haliyle donduruldu (`docs/yontem.md` §4.5).
- **Değerlendirme:** `src/evaluate.py` (kapsam §6 metriklerinin hepsi, 1000 tekrarlı eşleştirilmiş bootstrap, tohum 42; yontem §7.3 dosyaları). Sahte altın standart ve elle hesaplanmış iki örnekle test edildi; gerçek altın standardı yalnızca kilit açıkken okur. 40 ürün × 1000 tekrar ≈ 0,3 sn.
- **Faz 7 hazırlığı:** `--split all` (200 ürün; gold kilidi gerekir), ürün bazında hata yakalama, aynı komutla kaldığı yerden devam (testli). Maliyet tahmini (gold dışı 160 üründen ölçekli): 3 ajan ~$0,50, baseline ~$0,23, toplam ~$0,73 (tekrarlarla en fazla ~$1,12).
- **Testler:** `tests/test_faz5.py` (28) + `tests/test_faz6.py` (7) + `tests/test_degerlendirme.py` (6) + `tests/test_bariyer.py` (9) = 50 API'siz test.

## Faz 7 — 200 ürün tam koşu (bitti, 30 Ekim 2026)

Kullanıcı denetim script'ini çalıştırdı (hiç iz yok) ve kilidi açtı. İki sistem `--split all` ile, dondurulmuş prompt, kural ve kodla çalıştı; sonuçlara bakarak hiçbir şey değiştirilmedi ve yeniden koşu yapılmadı.

| Sistem | Koşu | Ürün | Hatalı | Çağrı | Ödenen |
|---|---|---|---|---|---|
| 3 ajan | `2026-10-30_204205_multi_agent_faz7-tam-kosu` | 200/200 | 0 | 705 (16 önbellek) | $0,438 |
| Baseline | `2026-10-30_212510_baseline_faz7-tam-kosu` | 200/200 | 0 | 360 (10 önbellek) | $0,358 |

Toplam ödenen: $0,80 (tahmin ~$0,73, en fazla ~$1,12).

## Faz 8 — Değerlendirme (bitti, 30 Ekim 2026)

`src/evaluate.py`, gerçek altın standart (40 ürün, `v0.1-data`), 1000 tekrarlı eşleştirilmiş bootstrap (tohum 42). Çıktılar: `reports/degerlendirme/2026-10-30_215304/` (`rapor.md`, `metrikler.csv`, `tip_bazinda.csv`, `karsilastirma.csv`, `urun_bazinda.csv`, `girdi.json`).

| Metrik | 3 ajan | Baseline | Fark [%95 GA] | Anlamlı |
|---|---|---|---|---|
| Gap tipi micro-F1 (ana) | 0,683 | 0,653 | 0,030 [−0,062, 0,119] | hayır |
| Gap tipi macro-F1 (6 tip) | 0,565 | 0,530 | 0,034 [−0,126, 0,154] | hayır |
| Gap var/yok Macro F1 | 0,657 | 0,474 | 0,183 [−0,051, 0,381] | hayır |
| Gap var/yok accuracy | 0,850 | 0,900 | −0,050 [−0,175, 0,051] | hayır |
| Seviye isabeti | 0,450 | 0,375 | 0,075 [−0,100, 0,250] | hayır |
| Seviye macro-F1 (3 seviye) | 0,439 | 0,257 | 0,182 [−0,026, 0,353] | hayır |

Çoğunluk referansları: hep "Evet" → accuracy 0,900, Macro F1 0,474; hep "Orta" → seviye isabeti 0,700, 3 seviye macro-F1 0,275. Süreç: tutarsız karar 2 (3 ajan) / 21 (baseline); Eksik Bilgi yanlış pozitif 0 / 2; test kümesinde eşdeğer maliyet $0,087 / $0,070, eşdeğer API süresi 482 / 328 sn.

## Ana çalışma (A1–A4)

**Gerekçe:** Pilotta ana metrikteki fark (0,030) anlamlı değildi ve güven aralığı genişti ([−0,062, 0,119]); bunun başlıca nedeni 40 ürünlük test kümesiydi. Pilot sonuçları örneklem büyüklüğünü belirlemek için kullanıldı ve bağımsız, daha büyük bir test kümesiyle ana çalışma yapılmasına karar verildi. Pilot tezde pilot çalışma olarak raporlanır.

**A1 — Ön kayıt ve örneklem (26 Kasım 2026):** `docs/on_kayit_v2.md` etiketlemeden ve sistem koşularından önce commit'lendi.
- N = 400 test ürünü + 20 yedek, sabit (ara analiz, erken durma, ürün ekleme/çıkarma yok).
- Seçim pilotla aynı kurallar ve aynı karışık sıra (seed 42); pilotun 210 ürünü çıkarılarak sıranın devamından (`src/07_sample_v2.py`). Pilot seçimi aynı kodla birebir yeniden üretilerek doğrulandı; pilotla kesişim 0.
- Ürün listesi SHA-256: `057d1943…c315306b`. Yorum tarih aralığı 2006-11-06 – 2023-09-06.
- Bir konunun işaretlenmesi için gereken yorum sayısı pilottaki gibi **en az 2** (3 değerlendirildi, reddedildi).

**A2 — Etiketleme (30 Kasım 2026, `v0.4-data`):** Tek etiketleyici, kurallar sürüm 2 + "aynı sorun" eki, değiştirilmeden. Etiketleyiciye sistemlere verilen metnin aynısı gösterildi (`src/08_etiketleme_v2.py`); dışa aktarma ve doğrulama `src/09_export_gold_v2.py`. 2 ürün "veri uygun değil" çıktı, yerine sıradaki 2 yedek etiketlendi. Altın standart: 347 gap var / 53 yok; tip etiketleri Beden/Kalıp 272, Malzeme 127, Dayanıklılık 107, Kalite 105, Görsel 33, Renk 13, Eksik Bilgi 3; en sık seviye Yüksek (214, %53,5).

**Kararlar (30 Kasım 2026, sistem koşularından önce; ön kayıt §4):**
- Prompt geliştirme yapılmaz; iki sistem pilotta dondurulmuş prompt'larla (`v0.2-agents`) çalışır.
- İki model koşulu: Claude Sonnet 5.5 (`claude-sonnet-5-5`, effort `medium`) **birincil**; GPT-4o-mini (`gpt-4o-mini-2024-07-18`, temperature 0) **ikincil**; iki modelin karşılaştırılması keşifsel.

**A3 — Koşular (1 Aralık 2026):** Model profilleri `config.yaml` > `llm_profiles` (`--profil`); Anthropic yolu `src/llm.py` (yapılandırılmış çıktı, prompt önbelleği). Sonnet 5.5 erişimi model listesinden doğrulandı; 5 dev ürünüyle ölçüm koşusu yapıldı (ürün başı ~0,038 $). Dört koşu `--split test_v2` ile sırayla çalıştı; etiketlenen 2 yedek ürün aynı sistemlerle ayrıca çalıştırıldı (`--split reserve_v2`).

| Koşu | Ürün | Hatalı | Tekrar gereken | Tutarsız | Ödenen |
|---|---|---|---|---|---|
| Sonnet 5.5 — 3 ajan | 400/400 | 0 | 0 | 0 | $11,69 |
| Sonnet 5.5 — baseline | 400/400 | 0 | 24 | 1 | $5,30 |
| GPT-4o-mini — 3 ajan | 400/400 | 0 | 218 | 61 | $0,91 |
| GPT-4o-mini — baseline | 400/400 | 0 | 310 | 224 | $0,73 |
| Yedek ürün koşuları (2 ürün × 4) | 8/8 | 0 | — | — | $0,16 |

Toplam ödenen: $18,79 (Sonnet $17,15; GPT-4o-mini $1,65). Sonuçlara bakarak hiçbir şey değiştirilmedi ve yeniden koşu yapılmadı.

**A4 — Değerlendirme (2 Aralık 2026, `v0.5-results`):** `src/evaluate.py` (metrik ve bootstrap kodu değişmeden; yalnızca v2 kilit denetimi, sürüm etiketi ve ana + yedek koşu birleştirme eklendi), 400 ürün, 1000 tekrarlı eşleştirilmiş bootstrap (tohum 42). Hesaplama adımları ve sonuçlar: `docs/degerlendirme_hesaplama.md`.

| Metrik | Sonnet 3 ajan | Sonnet baseline | Fark [%95 GA] | GPT 3 ajan | GPT baseline | Fark [%95 GA] |
|---|---|---|---|---|---|---|
| Gap tipi micro-F1 (ana) | 0,774 | 0,780 | −0,005 [−0,028, 0,016] | 0,689 | 0,671 | 0,018 [−0,009, 0,047] |
| Gap tipi macro-F1 (6 tip) | 0,713 | 0,717 | −0,004 [−0,052, 0,044] | 0,549 | 0,548 | 0,002 [−0,043, 0,047] |
| Gap var/yok Macro F1 | 0,785 | 0,805 | −0,020 [−0,076, 0,035] | 0,754 | 0,465 | **0,290 [0,217, 0,350]** |
| Gap var/yok accuracy | 0,895 | 0,902 | −0,007 [−0,037, 0,020] | 0,900 | 0,868 | **0,032 [0,002, 0,060]** |
| Seviye isabeti | 0,652 | 0,650 | 0,002 [−0,045, 0,047] | 0,623 | 0,598 | 0,025 [−0,035, 0,082] |
| Seviye macro-F1 | 0,643 | 0,652 | −0,009 [−0,057, 0,040] | 0,584 | 0,392 | **0,193 [0,124, 0,254]** |

- **Birincil (Sonnet 5.5):** 3 ajanlı sistemin ana metrikte ölçülebilir avantajı yok; fark %95 GA ile [−0,028, 0,016]. Hiçbir ikincil metrikte anlamlı fark yok. 3 ajanlı sistem ~2,2 kat maliyetli ve yavaş.
- **İkincil (GPT-4o-mini):** Ana metrikte anlamlı fark yok; gap var/yok ve seviye macro-F1'de 3 ajanlı sistem anlamlı biçimde daha iyi. Bu farkların büyük kısmı baseline'ın 400 ürünün hepsine "gap var" demesinden gelir. İki modelin karşılaştırılması ve buna dayanan yorum keşifseldir; ön kayıtta çoklu karşılaştırma düzeltmesi tanımlı değildir.
- Çoğunluk referansları: hep "Evet" → accuracy 0,868, Macro F1 0,465; hep "Yüksek" → seviye isabeti 0,535, macro-F1 0,232.
- **Eksik Bilgi kararı (2 Aralık 2026):** Ön kayıtta Eksik Bilgi "support = 0 ise" hesaplama dışı bırakılıyordu; ana çalışmada support 3. Ana metrik ön kayıttaki gibi 6 tip kalır, 7 tipli duyarlılık analizi yapılmaz; 7 tipli nokta tahmini (keşifsel) sonucu değiştirmiyor (Sonnet 0,772 / 0,778; GPT-4o-mini 0,681 / 0,668). Tezde sapma olarak belirtilir.

## Devam eden: Faz 9 — Hata analizi ve alt sorular

**Alt Soru 2 (bitti, 31 Ekim 2026):** `src/06_alt_soru2.py` → `reports/alt_soru2/`. 200 ürünün 3 ajanlı çıktısında gap 176/200 üründe; tip sıklıkları: Beden/Kalıp 134, Malzeme 83, Kalite 40, Dayanıklılık 27, Görsel 15, Eksik Bilgi 6, Renk 5. Hiçbir tipte, tipe sahip olan ve olmayan ürünlerin ortalama puanları arasında anlamlı fark yok (Mann-Whitney U, Holm sonrası tüm p = 1,00; |r| ≤ 0,24).

**Alt Soru 2 — ana çalışma (bitti, 3 Aralık 2026; kullanıcı kararı):** `src/06_alt_soru2.py --v2` → `reports/alt_soru2_v2/`. Değerlendirilen 400 ürünün Sonnet 5.5 3 ajanlı çıktısı; gap 339/400 üründe. Tip sıklıkları: Beden/Kalıp 262, Malzeme 151, Dayanıklılık 93, Kalite 59, Görsel 28, Renk 18, Eksik Bilgi 1. Hiçbir tipte anlamlı puan farkı yok (Holm sonrası en küçük p = 0,13, Görsel; ham p = 0,018; |r| ≤ 0,27). Pilot sonucuyla aynı yönde.

**Alt Soru 3 — pilot (kullanılmayacak, 2 Aralık 2026 kararı; puanlanmadı):** `src/05_alt_soru3.py make` → `reports/degerlendirme/2026-10-30_215304/oneri_puanlama.xlsx` (20 ürün, 39 puanlanacak hücre, 1 hücrede öneri yok). Anahtar `oneri_anahtar.json` puanlama bitene kadar açılmaz ve commit'lenmez (`.gitignore`); SHA-256: `e267f83460a85ebd2abb0bb463cf5c69c8ca1a3ae6f6bc164e08e06092997a42`.

**Alt Soru 3 — ana çalışma (2 Aralık 2026, kullanıcı kararı; pilot puanlama dosyası kullanılmayacak):** `src/05_alt_soru3.py make --v2` → `reports/alt_soru3_v2/oneri_puanlama.xlsx` (değerlendirilen 400 üründen seed 42 ile 20 ürün, Sonnet 5.5 önerileri, 28 puanlanacak hücre, 12 hücrede öneri yok). Anahtar `reports/alt_soru3_v2/oneri_anahtar.json` puanlama bitene kadar açılmaz ve commit'lenmez; SHA-256: `0063e873c5753659e4490c24946a17fc9ec389a8229957e1939c74d931cc71a1`. Puanlayıcı bu 20 ürünü etiketlemiştir (ürünlere aşinalık; körleme sistem kimliğini gizler). **Bitti (3 Aralık 2026):** 28 hücrenin hepsi puanlandı; anahtar açılmadan önce puan dosyasının SHA-256'sı `4f8bcfa57353ec2f2fc9782e0cfe27c624f962e93f4a4559b8fb62c78a3bd427`, anahtarın SHA-256'sı kayıtlı değerle aynı. `ozet --v2` → `reports/alt_soru3_v2/oneri_puanlama.csv`, `oneri_puanlama_ozet.md`; anahtar commit'lendi, `.gitignore` satırı kaldırıldı.

| Sistem | Puanlanan | Öneri yok | Ortalama | Medyan | 1 / 2 / 3 / 4 / 5 |
|---|---|---|---|---|---|
| 3 ajan | 14 | 6 | 4,07 | 4,0 | 0 / 0 / 2 / 9 / 3 |
| Baseline | 14 | 6 | 3,64 | 4,0 | 0 / 1 / 4 / 8 / 1 |

İki sistem aynı 6 üründe öneri üretmedi (gap bulmadı); 14 ürünün hepsinde ikisi de puanlandı. Ürün bazında: 3 ajan 7 üründe daha yüksek, baseline 3 üründe, 4 üründe eşit. Yöntem (§7.5) betimsel özet tanımlar; istatistik testi önceden tanımlanmadığı için yapılmadı (14 eşleştirilmiş ürün).

**Hata analizi (bitti, 3 Aralık 2026; ana çalışma, Sonnet 5.5, 3 ajan; keşifsel):** `src/10_hata_analizi.py` → `reports/hata_analizi_v2/` (`hatalar.csv`, `ozet.csv`, `rapor.md`, `nitel_notlar.md`). Sabit kurallarla ajan ataması: 400 üründen 244'ünde en az bir hata; 425 hatalı kararın %69'u Ajan 2 (şikayet gruplama), %23'ü Ajan 3, %8'i Ajan 1 (veya ayrıştırılamaz). En sık karışıklık Kalite → Malzeme (aynı örüntü baseline'da da var). Atama kuralı örnek incelemesinden sonra "aynı sorun" kuralına uydurularak düzeltildi; iki sürüm de `nitel_notlar.md`'de.

**Kapanan kararlar (30 Ekim 2026):** fiyat/detay girdi farkı belgelendi (`docs/yontem.md` §3, kapsam sınırlılıkları); "markası" kapsamdan çıkarıldı; tutarsız kararlar olduğu gibi değerlendirilir, sayısı raporlanır; seviye isabeti çoğunluk referansı (%70) ve 3 seviye macro-F1 ile verilir; "aynı sorun" (yön farkı ayrı sorundur) kurallara eklendi; Alt Soru 2 (Mann-Whitney U) ve Alt Soru 3 (kalan kümeden 20 ürün, kör puanlama, rubrik) tanımlandı. Kapsam teknik ayrıntılardan arındırıldı, ayrıntılar `docs/yontem.md`'ye taşındı.

## Faz 5 planı (ilk hali)
- Ajan 1 (Expectation), Ajan 2 (Review Mining), Ajan 3 (Gap + Fix); JSON şemaları; OpenAI SDK, `temperature = 0`, önbellek, ara çıktıların `outputs/` altına kaydı.
- Ajan 2'nin ilgisiz saydığı şikayetler etiketleme kurallarındaki "Sayılmayanlar" ile aynı olmalı.
- Sistemlere yorumların tam metni verilir.
- Deneme SADECE 5 dev ürünle (gold'a dokunulmaz).
- Gerekli: `.env` içinde `OPENAI_API_KEY`.

## Karar kaydı

| Tarih | Olay | Etki | Alınan önlem |
|---|---|---|---|
| 29 Ekim 2026 | Faz 5 geliştirmesi sırasında asistan, gold kilidinin çalıştığını görmek için `pipeline.py --split gold --estimate` komutunu çalıştırdı. Komut maliyet tahmini için 40 gold ürünün sayfa ve yorum METNİNİ okudu (`products_200.jsonl` üzerinden, uzunluk hesabı için). | LLM çağrısı yapılmadı, hiçbir çıktı/dosya yazılmadı, gold etiketlerine (`data/gold/`) erişilmedi. Prompt'lar bu olaydan sonra gold içeriğine göre değiştirilmedi. | Gold bariyeri kuruldu: `.claude/settings.json` (Read/Edit deny) + PreToolUse hook `.claude/hooks/gold_guard.py`; `--split gold` için kullanıcı kilidi (`.gold_unlock`); test script'leri gold içeriği okumayacak şekilde değiştirildi; Faz 7 öncesi `src/audit_gold.py` denetimi kullanıcı tarafından çalıştırılacak. |
| 30 Ekim 2026 | Tutarlılık taramasında asistan `reports/orneklem_raporu.md` içinde grep yaptı; raporun ürün tablosu nedeniyle çıktıda 2 gold ürünün ASIN'i ve başlığı göründü. | Etiket görülmedi; bu bilgi hiçbir prompt'ta veya kararda kullanılmadı. | Kullanıcı ürün başlıklı tabloyu rapordan çıkardı, örneklem listesini hook'un koruduğu klasöre taşıdı (gold kilidinin tag karşılaştırması dışında), `.ignore` ile arama araçlarından gizledi. |
| 30 Ekim 2026 | 3 ajanlı sistemin prompt'ları 3 dev koşusundan sonra donduruldu. | Bundan sonra 3 ajanlı sistemin prompt'ları değiştirilmez. | Kapsam §6 "Prompt geliştirme sınırı"; aynı sınır baseline için geçerli. |
| 26 Kasım 2026 | Pilot sonucu anlamlı çıkmadı; 400 ürünlük bağımsız ana çalışmaya geçildi. | Pilot, pilot çalışma olarak raporlanır; ana çalışmanın tasarımı etiketlemeden önce ön kayda işlendi. | `docs/on_kayit_v2.md`; yeni örneklem pilotla kesişmez. |
| 1 Aralık 2026 | Değerlendirmede, "veri uygun değil" çıkan 2 ürünün yerine etiketlenen 2 yedek ürünün koşularda olmadığı görüldü (koşular yalnızca `test_v2` kümesini işlemişti). | Bu 2 ürün dört sistemden aynı model ve prompt'larla ayrıca geçirildi ($0,16). | `pipeline.py` `reserve_v2` kümesi; `evaluate.py` ana + yedek koşuyu birleştirir (aynı ürün iki koşuda olamaz, model aynı olmalı). Metrik kodu değişmedi. |
| 2 Aralık 2026 | Eksik Bilgi support'u ana çalışmada 3 (ön kayıt "support = 0 ise" diyordu). | Ana metrik ön kayıttaki gibi 6 tip; 7 tipli duyarlılık analizi yapılmadı. | `docs/degerlendirme_hesaplama.md` §13.4; tezde sapma olarak belirtilir. |
| 3 Aralık 2026 | Alt Soru 2 ana çalışmada tekrarlandı (Sonnet 5.5, 400 ürün). | Üç alt soru aynı veri ve modele dayanır; pilot sonucu pilot olarak raporlanır. | Pilot modu aynı çıktıyı birebir üretiyor (doğrulandı). |
| 2 Aralık 2026 | Alt Soru 3 ana çalışmada yapılacak (pilot puanlama dosyası kullanılmayacak). | 20 ürün değerlendirilen 400 üründen seçildi; puanlayıcı ürünleri etiketlemiştir. | Anahtar SHA-256 puanlamadan önce kaydedildi; tezde aşinalık belirtilir. |

## Açık notlar
- Ana çalışmada tek etiketleyici vardır; etiketleyiciler arası uyum ölçülmedi (sınırlılık).
- Az örnekli tipler (Görsel 2, Renk 5, Kalite 5) ve "gap yok" sınıfının 4 ürüne dayanması sınırlılıklarda belirtildi.
- `kapsam.md` §4 "Zaman tutarlılığı": yorum tarih aralığı örneklem raporunda var (2008-06-17 – 2023-09-02); tez metnine taşınacak.
- `kapsam.md` §10: Gold kümesinde birleştirilmiş (başka ürüne ait yorumlu) kayıt bulunmadı; tez metninde bu bulgu belirtilecek.

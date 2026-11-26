"""
ANA ÇALIŞMA — 400 ürünlük yeni test kümesi (+20 yedek) örneklemi

Pilot örneklemle (src/01_sample_data.py, products_200.jsonl) AYNI kurallar ve AYNI karışık sıra:
uygun ürünler sıralanır ve seed = 42 ile karıştırılır. Pilotun 210 ürünü (200 + 10 yedek) bu sıranın
başından seçilmişti; yeni küme, pilotun 210 ürünü ÇIKARILARAK aynı sıranın devamından alınır:
tekrarlı negatif yorumlar ayıklandıktan sonra Kural 2'yi hâlâ sağlayan ilk 400 ürün test, sonraki 20
ürün yedek olur. Böylece yeni kümede pilotun hiçbir ürünü (ve hiçbir sistem çıktısı görülmüş ürün)
bulunmaz.

Doğrulama: aynı kodla karışık sıranın başından pilotun 210 ürünü yeniden üretilir ve
products_200.jsonl ile (sıra dahil) birebir aynı olmalıdır; değilse script durur.

Çıktılar:
  data/processed/products_v2.jsonl     test_v2 (400) + reserve_v2 (20); kayıt biçimi pilotla aynı
  reports/orneklem_v2_raporu.md        yalnızca toplam istatistikler (ürün başlığı YOK)
Dosyalar varsa üzerine yazmaz. products_200.jsonl'a dokunmaz.

Kullanım:
    python src/07_sample_v2.py --reviews-file data/raw/Clothing_Shoes_and_Jewelry.jsonl \\
                               --meta-file data/raw/meta_Clothing_Shoes_and_Jewelry.jsonl
"""
import argparse
import hashlib
import importlib.util
import json
import random
import time
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

import yaml
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("sample1", ROOT / "src" / "01_sample_data.py")
s1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s1)                    # pilotun yardımcı fonksiyonları (aynı temizlik, aynı kurallar)

N_TEST, N_RESERVE = 400, 20
OUT = ROOT / "data" / "processed" / "products_v2.jsonl"
REPORT = ROOT / "reports" / "orneklem_v2_raporu.md"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reviews-file", required=True)
    ap.add_argument("--meta-file", required=True)
    args = ap.parse_args()
    for f in (OUT, REPORT):
        if f.exists():
            raise SystemExit(f"{f} zaten var; üzerine yazmamak için durdum.")

    cfg = yaml.safe_load(open(ROOT / "config.yaml", encoding="utf-8"))
    loads = s1.loads
    t0 = time.time()
    pilot = [json.loads(l) for l in open(ROOT / "data" / "processed" / f"products_{cfg['n_products']}.jsonl",
                                         encoding="utf-8")]
    pilot_ids = [p["parent_asin"] for p in pilot]

    # ---------- Geçiş 1: sayım (pilotla aynı) ----------
    print("[1/4] Yorum dosyası okunuyor (geçiş 1, sayım)")
    counts = {}
    with open(args.reviews_file, encoding="utf-8") as f:
        for line in tqdm(f, unit=" yorum", mininterval=5):
            try:
                r = loads(line)
            except ValueError:
                continue
            pid = r.get("parent_asin") or r.get("asin")
            if pid:
                counts[pid] = counts.get(pid, 0) + 1 + ((1 << s1.NEG_SHIFT) if s1.is_valid_negative(r, cfg) else 0)
    mask = (1 << s1.NEG_SHIFT) - 1
    step2 = {p for p, v in counts.items()
             if (v & mask) >= cfg["min_reviews"] and (v >> s1.NEG_SHIFT) >= cfg["min_negative"]}
    del counts

    # ---------- Meta (pilotla aynı) ----------
    print("[2/4] Meta dosyası okunuyor")
    meta = {}
    include = {c.lower() for c in (cfg.get("include_categories") or [])}
    exclude = {c.lower() for c in (cfg.get("exclude_categories") or [])}
    ct = s1.clean_text
    with open(args.meta_file, encoding="utf-8") as f:
        for line in tqdm(f, unit=" ürün", mininterval=5):
            try:
                m = loads(line)
            except ValueError:
                continue
            pid = m.get("parent_asin")
            if pid not in step2 or pid in meta:
                continue
            cats = [ct(c) for c in (m.get("categories") or []) if ct(c)]
            levels = {c.lower() for c in cats}
            if (include and not levels & include) or levels & exclude:
                continue
            title = ct(m.get("title"))
            features = [ct(x) for x in (m.get("features") or []) if ct(x)]
            description = " ".join(ct(x) for x in (m.get("description") or []) if ct(x))
            if not title or not (features or description):
                continue
            meta[pid] = {"title": title, "main_category": m.get("main_category"), "categories": cats,
                         "features": features, "description": description,
                         "details": {k: ct(v) for k, v in (m.get("details") or {}).items()},
                         "price": s1.to_price(m.get("price")), "store": ct(m.get("store")),
                         "average_rating": m.get("average_rating"), "rating_number": m.get("rating_number")}

    # ---------- Aynı karışık sıra ----------
    eligible = sorted(meta)
    random.Random(cfg["seed"]).shuffle(eligible)
    print(f"[3/4] {len(eligible):,} uygun ürün (pilot raporu: 204,789) karıştırıldı (seed {cfg['seed']})")
    if len(eligible) != 204789:
        raise SystemExit("Uygun ürün sayısı pilotla aynı değil; dur.")
    pilot_need = cfg["n_products"] + cfg.get("n_reserve", 0)
    pilot_pool = eligible[: pilot_need * 3]
    pilot_set = set(pilot_ids)
    rest = [p for p in eligible if p not in pilot_set]
    new_pool = rest[: (N_TEST + N_RESERVE) * 3]
    want = set(pilot_pool) | set(new_pool)

    # ---------- Geçiş 2: negatif yorumlar (pilotla aynı kurallar) ----------
    print("[4/4] Yorum dosyası okunuyor (geçiş 2)")
    negatives, neg_keys = defaultdict(list), defaultdict(set)
    dup_count, ratings, dates = defaultdict(int), defaultdict(list), defaultdict(list)
    with open(args.reviews_file, encoding="utf-8") as f:
        for line in tqdm(f, unit=" yorum", mininterval=5):
            k = line.find('"parent_asin": "')
            if k != -1 and line[k + 16: line.find('"', k + 16)] not in want:
                continue
            try:
                r = loads(line)
            except ValueError:
                continue
            pid = r.get("parent_asin") or r.get("asin")
            if pid not in want:
                continue
            rating = float(r.get("rating", 0))
            ratings[pid].append(rating)
            d = s1.to_date(r.get("timestamp"))
            if d:
                dates[pid].append(d)
            if s1.is_valid_negative(r, cfg):
                text = ct(r.get("text"))
                key = s1.norm_key(text)
                if cfg.get("dedupe_reviews", True) and key in neg_keys[pid]:
                    dup_count[pid] += 1
                    continue
                neg_keys[pid].add(key)
                negatives[pid].append({"rating": rating, "title": ct(r.get("title")), "text": text,
                                       "date": d.isoformat() if d else None})

    def first_passing(pool, n):
        return [p for p in pool if len(negatives[p]) >= cfg["min_negative"]][:n]

    # Doğrulama: pilot aynı kodla yeniden üretilebiliyor mu?
    if first_passing(pilot_pool, pilot_need) != pilot_ids:
        raise SystemExit("DOĞRULAMA BAŞARISIZ: pilotun 210 ürünü aynı kodla yeniden üretilemedi; dur.")
    print("      Doğrulama: pilotun 210 ürünü (sıra dahil) birebir yeniden üretildi ✓")

    chosen = first_passing(new_pool, N_TEST + N_RESERVE)
    if len(chosen) < N_TEST + N_RESERVE:
        raise SystemExit(f"Havuz yetmedi ({len(chosen)}).")
    assert not set(chosen) & pilot_set
    records = []
    for i, pid in enumerate(chosen):
        records.append({"parent_asin": pid, "split": "test_v2" if i < N_TEST else "reserve_v2", **meta[pid],
                        "n_reviews": len(ratings[pid]), "n_negative": len(negatives[pid]),
                        "mean_rating_sample": round(mean(ratings[pid]), 2) if ratings[pid] else None,
                        "first_review": min(dates[pid]).isoformat() if dates[pid] else None,
                        "last_review": max(dates[pid]).isoformat() if dates[pid] else None,
                        "n_duplicates_removed": dup_count[pid],
                        "negative_reviews": negatives[pid][: cfg["max_neg_per_product"]]})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    test = [r for r in records if r["split"] == "test_v2"]
    ids_hash = hashlib.sha256("\n".join(r["parent_asin"] for r in records).encode()).hexdigest()
    st = lambda v: f"{mean(v):.1f} (medyan {median(v)}, min {min(v)}, max {max(v)})"
    all_dates = [d for r in test for d in (r["first_review"], r["last_review"]) if d]
    L = ["# Ana çalışma örneklemi (v2)", "",
         f"Oluşturulma: {time.strftime('%Y-%m-%d %H:%M')} (süre {(time.time() - t0) / 60:.1f} dk) · seed {cfg['seed']} · "
         f"kurallar pilotla aynı (config.yaml)", "",
         f"- Uygun ürün: {len(eligible):,} (pilotla aynı); aynı karışık sıra, pilotun 210 ürünü çıkarılarak devamından seçim",
         "- Doğrulama: pilotun 210 ürünü aynı kodla sıra dahil birebir yeniden üretildi",
         f"- Test (test_v2): {len(test)} · Yedek (reserve_v2): {len(records) - len(test)} · pilotla kesişim: 0",
         f"- Ürün listesi SHA-256 (420 ürün, dosya sırasıyla): `{ids_hash}`", "",
         "| Ölçü (test_v2) | Değer |", "|---|---|",
         f"| Ürün başına yorum | {st([r['n_reviews'] for r in test])} |",
         f"| Ürün başına negatif yorum (ayıklama sonrası) | {st([r['n_negative'] for r in test])} |",
         f"| 15'ten fazla negatif yorumu olan ürün | {sum(r['n_negative'] > 15 for r in test)} |",
         f"| Ürün başına ortalama puan | {mean(r['mean_rating_sample'] for r in test):.2f} |",
         f"| Açıklaması dolu ürün | {sum(1 for r in test if r['description'])}/{len(test)} |",
         f"| Fiyatı olan ürün | {sum(1 for r in test if r['price'] is not None)}/{len(test)} |",
         f"| Yorum tarih aralığı | {min(all_dates)} – {max(all_dates)} |",
         f"| Ayıklanan tekrarlı negatif yorum | {sum(r['n_duplicates_removed'] for r in test)} |", "",
         "Ana kategori dağılımı (test_v2): " + ", ".join(f"{k} {v}" for k, v in
                                                       Counter(r['main_category'] for r in test).most_common()), ""]
    REPORT.write_text("\n".join(L), encoding="utf-8")
    print(f"Yazıldı: {OUT} ({len(records)} ürün)\n         {REPORT}\nÜrün listesi SHA-256: {ids_hash}")


if __name__ == "__main__":
    main()

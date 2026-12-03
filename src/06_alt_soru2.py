"""
FAZ 9 — Alt Soru 2: gap tiplerinin sıklığı ve ürün puanıyla ilişkisi (kapsam §6; yontem §7.4)

Veri: 200 ürünün (test + geliştirme + kalan) 3 ajanlı sistem çıktısı (Faz 7 tam koşusu) ve
ürünün veri setindeki tüm yorumlarından hesaplanan ortalama puan (products_200.jsonl >
mean_rating_sample; meta verisindeki average_rating KULLANILMAZ, gerekçe yontem §7.4).

Her tip için:
  - sıklık: tipin tespit edildiği ürün sayısı ve oranı
  - tipe sahip olan / olmayan ürünlerin ortalama ve medyan puanı
  - Mann-Whitney U (iki yönlü); etki büyüklüğü: rank-biserial korelasyon r = 1 − 2U / (n1·n2)
    (U, tipe sahip olan grup için; r > 0 → tipe sahip ürünlerin puanı daha düşük)
  - Holm düzeltmesi (α = 0,05), test edilebilen tipler üzerinden; bir grubu boş kalan tip test edilmez
Sınırlılık: analiz elle etiket yerine sistem çıktısına dayanır.

Çıktılar: reports/alt_soru2/sonuc.csv, reports/alt_soru2/rapor.md

Ana çalışma (--v2, 3 Aralık 2026): aynı yöntem; veri = ana çalışmanın değerlendirilen 400 ürününün Claude
Sonnet 5.5 3 ajanlı çıktısı (ana koşu + yedek ürün koşusu), puan products_v2.jsonl > mean_rating_sample.
Değerlendirilen ürün listesi Sonnet değerlendirmesinin ürün bazında dosyasının YALNIZCA parent_asin sütunundan
alınır. Çıktılar: reports/alt_soru2_v2/.

Kullanım:
    python src/06_alt_soru2.py           # pilot
    python src/06_alt_soru2.py --v2      # ana çalışma
"""
import argparse
import csv
import json
import sys
from pathlib import Path
from statistics import mean, median

from scipy.stats import mannwhitneyu

import pipeline
from schemas import GOLD_COLS

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "outputs" / "runs" / "all" / "2026-10-30_204205_multi_agent_faz7-tam-kosu"
OUT = ROOT / "reports" / "alt_soru2"
ALPHA = 0.05

# Ana çalışma
V2_RUNS = [ROOT / "outputs" / "runs" / "test_v2" / "2026-12-01_130351_multi_agent_ana-sonnet",
           ROOT / "outputs" / "runs" / "reserve_v2" / "2026-12-01_190728_multi_agent_ana-yedek-sonnet"]
V2_EVALUATED = ROOT / "reports" / "degerlendirme_v2" / "sonnet" / "urun_bazinda.csv"
V2_OUT = ROOT / "reports" / "alt_soru2_v2"


def holm(pvals):
    """Holm düzeltmeli p-değerleri (girdi sırasıyla)."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj, running = [0.0] * m, 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj


def analyse(results, ratings):
    """results: {asin: {tip: 0/1}}, ratings: {asin: puan}. Tip başına satırlar."""
    asins = sorted(results)
    rows = []
    for t in GOLD_COLS:
        has = [ratings[a] for a in asins if results[a][t]]
        not_ = [ratings[a] for a in asins if not results[a][t]]
        row = {"tip": t, "urun_var": len(has), "oran_var": len(has) / len(asins), "urun_yok": len(not_),
               "ort_puan_var": mean(has) if has else None, "ort_puan_yok": mean(not_) if not_ else None,
               "medyan_var": median(has) if has else None, "medyan_yok": median(not_) if not_ else None,
               "U": None, "p": None, "r_rank_biserial": None, "p_holm": None, "anlamli": "test edilemedi"}
        if has and not_:
            res = mannwhitneyu(has, not_, alternative="two-sided")
            row.update({"U": float(res.statistic), "p": float(res.pvalue),
                        "r_rank_biserial": 1 - 2 * float(res.statistic) / (len(has) * len(not_))})
        rows.append(row)
    tested = [r for r in rows if r["p"] is not None]
    for r, adj in zip(tested, holm([r["p"] for r in tested])):
        r["p_holm"] = adj
        r["anlamli"] = "evet" if adj < ALPHA else "hayır"
    return rows


def f(x, nd=3):
    return "—" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def load_results(run_dirs, keep=None):
    """Koşu klasör(ler)inin sonuclar.csv'sinden {asin: {tip: 0/1}}; keep verilirse yalnızca o ürünler."""
    results = {}
    for d in run_dirs:
        with open(Path(d) / "sonuclar.csv", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if keep is None or r["parent_asin"] in keep:
                    if r["parent_asin"] in results:
                        raise SystemExit(f"{r['parent_asin']} iki koşuda birden")
                    results[r["parent_asin"]] = {t: int(r[c]) for t, c in GOLD_COLS.items()}
    return results


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--v2", action="store_true", help="ana çalışma (Sonnet 5.5, değerlendirilen 400 ürün)")
    args = ap.parse_args(argv)
    if args.v2:
        with open(V2_EVALUATED, encoding="utf-8", newline="") as fh:
            keep = {r["parent_asin"] for r in csv.DictReader(fh)}
        run_dirs, out_dir, n_expected = V2_RUNS, V2_OUT, 400
        prod_file = pipeline.V2_FILE
        results = load_results(run_dirs, keep)
        ref = "Sonnet 5.5 3 ajanlı sistemin ana çalışma test kümesindeki gap tipi micro-F1'i 0,774"
    else:
        run_dirs, out_dir, n_expected = [RUN], OUT, 200
        prod_file = ROOT / "data" / "processed" / "products_200.jsonl"
        results = load_results(run_dirs)
        ref = "sistemin test kümesindeki başarısı (gap tipi micro-F1 0,683)"
    run_ids = [json.loads((Path(d) / "manifest.json").read_text(encoding="utf-8"))["run_id"] for d in run_dirs]
    ratings = {}
    with open(prod_file, encoding="utf-8") as fh:
        for line in fh:
            p = json.loads(line)
            if p["parent_asin"] in results:
                ratings[p["parent_asin"]] = p["mean_rating_sample"]
    if set(ratings) != set(results) or len(results) != n_expected:
        raise SystemExit(f"ürün sayısı/eşleşme hatalı: sonuç {len(results)}, puan {len(ratings)}")
    rows = analyse(results, ratings)
    n = len(results)

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "sonuc.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    n_gap = sum(any(v.values()) for v in results.values())
    L = ["# Alt Soru 2 — Gap tipleri ve ürün puanı", "",
         f"Veri: {n} ürünün 3 ajanlı sistem çıktısı (koşu `{' + '.join(run_ids)}`); puan = ürünün veri setindeki tüm "
         f"yorumlarından hesaplanan ortalama (tüm ürünlerde ortalama {mean(ratings.values()):.2f}). "
         f"Gap tespit edilen ürün: {n_gap}/{n}.", "",
         "Mann-Whitney U (iki yönlü), Holm düzeltmesi (α = 0,05). r = rank-biserial korelasyon "
         "(r > 0: tipe sahip ürünlerin puanı daha düşük).", "",
         "| Tip | Ürün (oran) | Ort. puan: var / yok | Medyan: var / yok | U | p | p (Holm) | r | Anlamlı |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['tip']} | {r['urun_var']} ({r['oran_var']:.1%}) | {f(r['ort_puan_var'], 2)} / {f(r['ort_puan_yok'], 2)} | "
                 f"{f(r['medyan_var'], 2)} / {f(r['medyan_yok'], 2)} | {f(r['U'], 1)} | {f(r['p'], 4)} | "
                 f"{f(r['p_holm'], 4)} | {f(r['r_rank_biserial'], 3)} | {r['anlamli']} |")
    L += ["", f"Sınırlılık: analiz elle etiket yerine sistem çıktısına dayanır; {ref} "
          "bu analizin güvenilirliği için referanstır.", ""]
    (out_dir / "rapor.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    sys.exit(main())

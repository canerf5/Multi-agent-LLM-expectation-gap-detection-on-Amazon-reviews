"""
Hata analizi — ana çalışma, Claude Sonnet 5.5, 3 ajanlı sistem (kapsam §6; yontem §7.6, §9). KEŞİFSEL.

Her hatalı kararın hangi ajandan kaynaklandığı, ajanların ara çıktılarına bakılarak SABİT kurallarla atanır.
Girdi: reports/degerlendirme_v2/sonnet/urun_bazinda.csv (altın standart + iki sistemin kararı; değerlendirme
çıktısı) ve Sonnet 3 ajan koşularının ara çıktıları (agent1/2/3.json; ana koşu + yedek ürün koşusu).

Tanım — Ajan 2 adayı: Ajan 2'nin "ilgili" işaretlediği, tipi T olan gruplardan en az biri en az 2 yorum
içeriyorsa T için Ajan 2 adayı vardır. Her grup bir "aynı sorun"dur (kurallar: yön farkı ayrı sorundur; bir tip
için aynı sorundan en az 2 yorum gerekir); bu yüzden gruplar birleştirilmez, en büyük grubun yorum sayısı alınır.

Atama kuralları (6 tip; Eksik Bilgi hariç, ana metrikle aynı):
  Tip yanlış negatifi (altın standartta T var, sistemde yok):
    A2 adayı var                      -> Ajan 3 (aday elendi)
    A2'de T grubu var, her biri < 2    -> Ajan 2 (her grupta < 2 yorum: parçalı gruplama / tek yorum)
    A2'de ilgili T grubu yok           -> Ajan 2 (tip başka tipe atandı / ilgisiz sayıldı / atlandı)
  Tip yanlış pozitifi (sistemde T var, altın standartta yok):
    A2 adayı var                      -> Ajan 2 (Ajan 2 T'ye en az 2 yorum topladı; etiketle uyuşmuyor)
    A2 adayı yok                      -> Ajan 3 (aday olmadan eklendi)
  Gap var/yok hatası:
    altın "var", sistem "yok": A2'de hiçbir tipte aday yok -> Ajan 2; varsa -> Ajan 3
    altın "yok", sistem "var": A2'de bir tipte aday var -> Ajan 2; yoksa -> Ajan 3
  Seviye hatası (yalnızca ikisi de gap var dediğinde):
    altın Yüksek, sistem Orta: Ajan 1'in altın standart tiplerinden birinde "somut" iddiası yoksa -> Ajan 1
                               (somut iddia kaçırıldı / genel sayıldı); varsa -> Ajan 3 (çelişki kurulmadı)
    altın Orta, sistem Yüksek: Ajan 3'ün dayandığı sayfa iddiası Ajan 1'de "somut" ise -> Ajan 1 / Ajan 3
                               (somut/genel ayrımı veya çelişki yorumu; ayrıştırılamaz); değilse -> Ajan 3
  Tutarsız kararlar ayrıca sayılır.

Sınırlılık: Atama mekaniktir; Ajan 2'nin hangi yorumları gruplaması gerektiğini altın standart göstermez (yalnızca
tipleri gösterir). Bu yüzden "Ajan 2" ataması etiketleyici ile Ajan 2 arasındaki tip yorumu farkını da kapsar.
Örnekler nitel inceleme içindir.

Çıktılar: reports/hata_analizi_v2/hatalar.csv, ozet.csv, rapor.md
Kullanım: python src/10_hata_analizi.py   (altın standart değerlendirme çıktısından okunur; kilit gerekir)
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pipeline  # noqa: E402
from schemas import EVAL_TYPES  # noqa: E402

PROD = ROOT / "reports" / "degerlendirme_v2" / "sonnet" / "urun_bazinda.csv"
RUNS = [ROOT / "outputs" / "runs" / "test_v2" / "2026-12-01_130351_multi_agent_ana-sonnet",
        ROOT / "outputs" / "runs" / "reserve_v2" / "2026-12-01_190728_multi_agent_ana-yedek-sonnet"]
OUT = ROOT / "reports" / "hata_analizi_v2"


def run_dir(asin):
    for r in RUNS:
        if (r / asin).is_dir():
            return r / asin
    raise SystemExit(f"{asin}: ara çıktı yok")


def load(asin):
    d = run_dir(asin)
    return [json.loads((d / f).read_text(encoding="utf-8")) for f in ("agent1.json", "agent2.json", "agent3.json")]


def a2_reviews(a2):
    """{tip: ilgili gruplar içinde en büyük grubun yorum sayısı}"""
    out = defaultdict(int)
    for g in a2["sikayet_gruplari"]:
        if g["ilgili"] and g["tip"]:
            out[g["tip"]] = max(out[g["tip"]], len(set(g["yorum_numaralari"])))
    return out


def types(s):
    return set(t for t in s.split(";") if t) & set(EVAL_TYPES)


def analyse():
    rows = list(csv.DictReader(open(PROD, encoding="utf-8", newline="")))
    errs = []
    for r in rows:
        asin = r["parent_asin"]
        a1, a2, a3 = load(asin)
        cand = a2_reviews(a2)
        gt, pt = types(r["gold_tipler"]), types(r["multi_agent_tipler"])
        base = {"parent_asin": asin, "tutarsiz": r["multi_agent_tutarsiz"]}
        for t in sorted(gt - pt):
            n = cand.get(t, 0)
            src, why = (("Ajan 3", "aday elendi") if n >= 2 else
                        ("Ajan 2", "her grupta < 2 yorum") if n == 1 else
                        ("Ajan 2", "ilgili grup yok (başka tip / ilgisiz / atlandı)"))
            errs.append({**base, "hata": "tip FN", "tip": t, "kaynak": src, "alt_neden": why, "a2_en_buyuk_grup": n})
        for t in sorted(pt - gt):
            n = cand.get(t, 0)
            src, why = (("Ajan 2", "Ajan 2 en az 2 yorum topladı") if n >= 2 else ("Ajan 3", "aday olmadan eklendi"))
            errs.append({**base, "hata": "tip FP", "tip": t, "kaynak": src, "alt_neden": why, "a2_en_buyuk_grup": n})
        g_var, p_var = int(r["gold_gap_var"]), int(r["multi_agent_gap_var"])
        any_cand = any(v >= 2 for t, v in cand.items() if t in EVAL_TYPES)
        if g_var and not p_var:
            errs.append({**base, "hata": "gap var→yok", "tip": "", "kaynak": "Ajan 3" if any_cand else "Ajan 2",
                         "alt_neden": "aday vardı" if any_cand else "hiçbir tipte aday yok", "a2_en_buyuk_grup": ""})
        if p_var and not g_var:
            errs.append({**base, "hata": "gap yok→var", "tip": "", "kaynak": "Ajan 2" if any_cand else "Ajan 3",
                         "alt_neden": "Ajan 2 aday üretti" if any_cand else "aday olmadan", "a2_en_buyuk_grup": ""})
        gs, ps = r["gold_seviye"], r["multi_agent_seviye"]
        if g_var and p_var and gs != ps:
            somut = {b["konu"] for b in a1["beklentiler"] if b["iddia_turu"] == "somut"}
            if gs == "Yüksek" and ps == "Orta":
                hit = bool(somut & gt)
                errs.append({**base, "hata": "seviye Yüksek→Orta", "tip": "",
                             "kaynak": "Ajan 3" if hit else "Ajan 1",
                             "alt_neden": "somut iddia vardı, çelişki kurulmadı" if hit else
                             "altın tiplerinde somut iddia yok", "a2_en_buyuk_grup": ""})
            elif gs == "Orta" and ps == "Yüksek":
                claims = {g["sayfa_iddiasi"] for g in a3["tip_gerekceleri"]}
                somut_claims = {b["iddia"] for b in a1["beklentiler"] if b["iddia_turu"] == "somut"}
                hit = bool(claims & somut_claims)
                errs.append({**base, "hata": "seviye Orta→Yüksek", "tip": "",
                             "kaynak": "Ajan 1 / Ajan 3" if hit else "Ajan 3",
                             "alt_neden": "dayanılan iddia Ajan 1'de somut" if hit else
                             "dayanılan iddia Ajan 1'de somut değil", "a2_en_buyuk_grup": ""})
    return rows, errs


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    pipeline.gold_lock_v2()                     # altın standart etiketleri okunur: yalnızca kilit açıkken
    rows, errs = analyse()
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "hatalar.csv", errs)
    summ = Counter((e["hata"], e["kaynak"], e["alt_neden"]) for e in errs)
    ozet = [{"hata": h, "kaynak": k, "alt_neden": a, "sayi": n} for (h, k, a), n in sorted(summ.items())]
    write_csv(OUT / "ozet.csv", ozet)

    by_src = Counter(e["kaynak"] for e in errs)
    by_type = defaultdict(Counter)
    for e in errs:
        if e["tip"]:
            by_type[(e["hata"], e["tip"])][e["kaynak"]] += 1
    wrong = {e["parent_asin"] for e in errs}
    L = ["# Hata analizi — ana çalışma, Sonnet 5.5, 3 ajanlı sistem (keşifsel)", "",
         f"{len(rows)} ürün; en az bir hatası olan ürün: {len(wrong)}; hatalı karar: {len(errs)}. "
         "Atama kuralları: `src/10_hata_analizi.py` başlığı.", "",
         "## Kaynağa göre", "", "| Kaynak | Hatalı karar | Oran |", "|---|---|---|"]
    for k, n in by_src.most_common():
        L.append(f"| {k} | {n} | {n / len(errs):.1%} |")
    L += ["", "## Hata türü ve alt neden", "", "| Hata | Kaynak | Alt neden | Sayı |", "|---|---|---|---|"]
    for o in ozet:
        L.append(f"| {o['hata']} | {o['kaynak']} | {o['alt_neden']} | {o['sayi']} |")
    L += ["", "## Tip bazında (tip hataları)", "", "| Tip | FN: Ajan 2 | FN: Ajan 3 | FP: Ajan 2 | FP: Ajan 3 |",
          "|---|---|---|---|---|"]
    for t in EVAL_TYPES:
        fn, fp = by_type[("tip FN", t)], by_type[("tip FP", t)]
        L.append(f"| {t} | {fn['Ajan 2']} | {fn['Ajan 3']} | {fp['Ajan 2']} | {fp['Ajan 3']} |")
    L += ["", f"Tutarsız karar: {sum(int(r['multi_agent_tutarsiz']) for r in rows)}.", ""]
    (OUT / "rapor.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    sys.exit(main())

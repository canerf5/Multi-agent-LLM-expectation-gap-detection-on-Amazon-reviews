"""
ANA ÇALIŞMA — 400 ürünlük altın standardı doğrula ve dışa aktar

Altın standart v2 klasöründeki etiketleme dosyasını (etiketleme_v2.xlsx) okur; pilotun dışa aktarma
script'iyle (src/03_export_gold.py) AYNI doğrulama kurallarını kullanır:
  - veri_uygun = Evet olan test ürünleri alınır; Hayır olan her ürün için Yedekler sayfasındaki
    SIRADAKİ uygun ürün alınır (atlama yok)
  - tam 400 satır, parent_asin tekrarı yok, ürünler products_v2.jsonl'daki test_v2 / reserve_v2 kümesinde
  - boş hücre yok (veri_uygun, gap_var, seviye, not); X dışı değer yok
  - gap_var = Hayır ise tüm tipler boş ve seviye Yok; Evet ise en az bir tip ve seviye Orta / Yüksek
Hata varsa CSV yazmaz ve hataları listeler.

Çıktı: altın standart v2 klasöründe gold_v2_400.csv (sütunlar pilotun altın standart CSV'si ile aynı;
src/evaluate.py doğrudan okur). Ekrana yalnızca doğrulama sonucu ve sayılar yazılır (etiket dağılımı yazılmaz).

Kullanım (kilit kapalıyken kullanıcı kendi terminalinde):
    .venv/bin/python src/09_export_gold_v2.py
"""
import csv
import importlib.util
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
GOLD_V2 = ROOT / "data" / "gold_v2"
XLSX, OUT = GOLD_V2 / "etiketleme_v2.xlsx", GOLD_V2 / "gold_v2_400.csv"
PRODUCTS = ROOT / "data" / "processed" / "products_v2.jsonl"
N = 400

_spec = importlib.util.spec_from_file_location("export1", ROOT / "src" / "03_export_gold.py")
ex1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ex1)                    # read_sheet / validate / TYPE_COLS: pilotla aynı kurallar


REQUIRED = ["no", "parent_asin", "veri_uygun", "gap_var", *ex1.GAP_TYPES, "seviye", "not"]


def check_headers(wb):
    """Başlık satırını denetler; eksik sütunları açıkça bildirir (etiket içeriği yazılmaz)."""
    problems = []
    for name in ("Etiketler", "Yedekler"):
        if name not in wb.sheetnames:
            problems.append(f"'{name}' sayfası yok (sayfalar: {wb.sheetnames})")
            continue
        head = [c.value for c in next(wb[name].iter_rows(max_row=1))]
        missing = [h for h in REQUIRED if h not in head]
        if missing:
            problems.append(f"'{name}' 1. satırda eksik sütun(lar): {missing} | bulunan 1. satır: {head}")
    return problems


def main():
    wb = load_workbook(XLSX, read_only=True)
    problems = check_headers(wb)
    if problems:
        print("BAŞLIK HATASI — CSV yazılmadı (1. satır pilot/boş dosyadaki başlıklarla aynı olmalı):")
        for p in problems:
            print(f"  - {p}")
        return 1
    gold, errors = ex1.read_sheet(wb["Etiketler"], "test_v2")
    reserve, reserve_errors = ex1.read_sheet(wb["Yedekler"], "yedek_v2")   # yalnızca sırası gelen yedeklerinki geçerli

    split_of = {p["parent_asin"]: p["split"] for p in map(json.loads, open(PRODUCTS, encoding="utf-8"))}
    for rec in gold + reserve:
        expected = "test_v2" if rec["kaynak"] == "test_v2" else "reserve_v2"
        if split_of.get(rec["parent_asin"]) != expected:
            errors.append(f"{rec['where']}: örneklemde split = {expected} değil ({split_of.get(rec['parent_asin'])!r})")

    excluded = [r for r in gold if r["veri_uygun"] == "Hayır"]
    selected = [r for r in gold if r["veri_uygun"] == "Evet"]
    need, used = len(excluded), []
    for r in reserve:                                # sırayla; kullanılmayan yedekler denetlenmez
        if len(used) == need:
            break
        errors += [e for e in reserve_errors if e.startswith(r["where"] + ":")]
        if r["veri_uygun"] == "Hayır":
            excluded.append(r)
        elif r["veri_uygun"] == "Evet":
            used.append(r)
        else:
            break                                    # sırası gelen yedek etiketlenmemiş (hata yukarıda eklendi)
    if len(used) < need:
        errors.append(f"Yedek yetmedi: {need} ürün çıkarıldı, {len(used)} uygun yedek var")
    selected += used
    for rec in selected:
        errors += ex1.validate(rec)
    asins = [r["parent_asin"] for r in selected]
    if len(set(asins)) != len(asins):
        errors.append("parent_asin tekrarı var")
    if len(selected) != N:
        errors.append(f"Satır sayısı {len(selected)}, beklenen {N}")

    filled = sum(r["veri_uygun"] is not None for r in gold)
    print(f"Etiketler sayfası: {len(gold)} satır, veri_uygun dolu {filled} | "
          f"veri_uygun = Hayır: {sum(r['veri_uygun'] == 'Hayır' for r in gold)} | kullanılan yedek: {len(used)}")
    if errors:
        print(f"\nHATA ({len(errors)}) — CSV yazılmadı:")
        for e in errors:
            print(f"  - {e}")
        return 1
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["parent_asin", "gap_var"] + ex1.TYPE_COLS + ["seviye", "not", "kaynak"])
        for r in selected:
            w.writerow([r["parent_asin"], 1 if r["gap_raw"] == "Evet" else 0]
                       + [r["types"][c] for c in ex1.TYPE_COLS] + [r["seviye"], r["not"], r["kaynak"]])
    print(f"\nDoğrulama geçti. Yazıldı: {OUT.name} ({len(selected)} satır: {len(selected) - len(used)} test + {len(used)} yedek)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

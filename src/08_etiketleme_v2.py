"""
ANA ÇALIŞMA — 400 ürünlük test kümesi için etiketleme dosyası

products_v2.jsonl'daki test_v2 (400) ürünü "Etiketler", reserve_v2 (20) ürünü "Yedekler" sayfasına
yazar. Pilottan farkı: sayfa ve yorum metni, sistemlere verilen metnin AYNISIDIR (agents.page_text ve
agents.reviews_text; fiyat ve detaylar dahil, kesilmeden). Kurallar sürüm 2 + "aynı sorun" eki.
Ürünler 50'şer ürünlük 8 partiye ayrılır (parti sütunu); her parti bitince commit'lenir.

Çıktı: data/processed/etiketleme_v2_bos.xlsx (BOŞ etiket dosyası). Kullanıcı doldurmaya başlamadan
önce bu dosyayı hook'un koruduğu altın standart v2 klasörüne taşır (yontem.md / ilerleme.md).
Dosya varsa üzerine yazmaz.

Kullanım:
    python src/08_etiketleme_v2.py
"""
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

import agents
from schemas import GAP_TYPES

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed" / "products_v2.jsonl"
OUT = ROOT / "data" / "processed" / "etiketleme_v2_bos.xlsx"
BATCH = 50

INSTRUCTIONS = [
    "ETİKETLEME TALİMATI — ANA ÇALIŞMA (kurallar sürüm 2 + 'aynı sorun' eki; ayrıntı: docs/etiketleme_kurallari.md)",
    "",
    "Her satırda bir ürün var. Ürünü GÖRMENE gerek yok; sadece 'Sayfada yazan' ve 'Negatif yorumlar' sütunlarını oku.",
    "Bu metinler sistemlere verilen metnin AYNISIDIR (fiyat ve detaylar dahil, kesilmeden).",
    "Soru: Sayfanın verdiği söz ile müşterilerin şikayeti arasında çelişki var mı?",
    "Ürünler 50'şer ürünlük partilere ayrıldı ('parti' sütunu). Her parti bitince dosyayı kaydet ve commit'le.",
    "Bu ürünlerde henüz hiçbir sistem çalıştırılmadı; sistemler etiketler dondurulduktan SONRA çalışacak.",
    "",
    "0) veri_uygun: Önce bunu doldur. Aşağıdakilerden biri varsa 'Hayır' yaz, notu yaz ve o satırın geri kalanını BOŞ bırak:",
    "   - Yorumlar sayfadaki ürünle ilgili değil (başka ürünler anlatılıyor; Amazon farklı ürünleri birleştirmiş)",
    "   - Ürün giyim/ayakkabı değil (filtreye rağmen kaçan)",
    "   - Geriye değerlendirilebilecek 2'den az yorum kalıyor",
    "   'Hayır' çıkan her ürün için 'Yedekler' sayfasındaki SIRADAKİ ürünü etiketle (atlama yapma, sırayla git).",
    "   Toplamda veri_uygun = Evet olan 400 ürün olmalı.",
    "   NOT: 'Çelişki yok' bir veri sorunu DEĞİLDİR. O durumda veri_uygun = Evet, gap_var = Hayır yazılır.",
    "",
    "1) gap_var: Evet / Hayır",
    "2) Konu sütunları: çelişki hangi konudaysa o sütuna X koy (birden fazla olabilir).",
    "   Kural: Bir konu ancak EN AZ 2 yorum AYNI sorundan bahsediyorsa işaretlenir.",
    "   TEK KONU KURALI: Bir şikayet yalnızca TEK konuya sayılır. Her konunun KENDİ en az 2 yorumu olmalı;",
    "   aynı yorumlar iki konuyu birden desteklemek için kullanılamaz.",
    "   AYNI SORUN: Yön farkı ayrı sorundur; aynı tipteki farklı sorunlar birleştirilerek 2'ye tamamlanmaz.",
    "   Örnek: 1 yorum 'çok küçük', 1 yorum 'çok büyük' -> iki ayrı sorun, Beden/Kalıp işaretlenmez; 2 yorum 'küçük' -> işaretlenir.",
    "   Konu tanımları:",
    "   - Beden/Kalıp:  ölçü, kalıp, oturuş",
    "   - Renk:         renk farklı veya soluk",
    "   - Görsel:       fotoğraftaki görünümden farklı (renk hariç)",
    "   - Malzeme:      kumaşın/materyalin özelliği (ince, şeffaf, plastik gibi, su geçirmiyor, kaşındırıyor, sert)",
    "   - Dayanıklılık: zamanla bozulma (X kullanım/yıkama sonra söküldü/yırtıldı)",
    "   - Kalite:       SADECE ilk günden işçilik/üretim hatası (dikiş, düğme, fermuar, defolu/lekeli geliş)",
    "                   ve somut sebep belirtmeyen genel 'cheap' / 'poor quality'",
    "   - Eksik Bilgi:  sayfada bilginin hiç olmaması",
    "   Öncelik: Şikayet birden fazla konuya uyuyorsa en spesifik olana gider (Malzeme ve Dayanıklılık, Kalite'den önce).",
    "3) seviye:",
    "   Yüksek = Sayfada ürüne özgü SOMUT bir iddia var ve yorumlar bu iddiayla DOĞRUDAN çelişiyor",
    "            (somut iddia: ölçü aralığı, kalıp uyarısı, materyal, 'waterproof', 'memory foam', renk adı vb.)",
    "   Orta   = Sayfa o konuda bilgi vermemiş VEYA sadece genel pazarlama dili kullanmış, yorumlar şikayet ediyor",
    "            (genel pazarlama dili iddia sayılmaz: 'high quality', 'premium', 'perfect fit', markanın her üründe kullandığı metin)",
    "   Renk:    renk adı var ve şikayet 'soluk/donuk' ise Orta; başka renk geldiyse Yüksek",
    "   Yok    = Çelişki yok (gap_var = Hayır ise seviye de Yok)",
    "   Birden fazla konu varsa en yüksek seviye yazılır.",
    "4) not: Neden bu kararı verdin, 1 cümle.",
    "",
    "SAYILMAYANLAR: kargo/paketleme, satıcı/iade süreci, 'beğenmedim' gibi kişisel zevk, tek seferlik arıza (1 yorum).",
    "   Kullanılmış/iade edilmiş ürün gönderimi satıcı hatasıdır, sayılmaz; hasarlı/delikli/lekeli/defolu YENİ ürün Kalite'dir.",
    "TEKRARLAR: Birebir aynı yorumlar script tarafından zaten ayıklandı. Yine de aynı kişinin neredeyse aynı yorumunu görürsen tek say.",
    "",
    "ÖRNEK: Sayfa 'Waterproof leather boot' diyor; 2 yorum 'su aldı', 1 yorum 'kargo geç'.",
    "        -> gap_var = Evet | Malzeme = X (su geçirmezlik malzeme iddiası) | seviye = Yüksek | not: 'Su geçirmez diyor, 2/2 ilgili yorum su aldı diyor'",
    "",
    "İPUCU: Yorgunken etiketleme; partiler arasında ara ver. Tutarlılık, hızdan önemlidir.",
]


def build_sheet(wb, title, items, with_batch):
    ws = wb.create_sheet(title)
    headers = (["no", "parent_asin", "Sayfada yazan", "Negatif yorumlar", "veri_uygun", "gap_var"]
               + GAP_TYPES + ["seviye", "not"] + (["parti"] if with_batch else []))
    ws.append(headers)
    for i, p in enumerate(items, 1):
        ws.append([i, p["parent_asin"], agents.page_text(p), agents.reviews_text(p), None, None]
                  + [None] * len(GAP_TYPES) + [None, None] + ([(i - 1) // BATCH + 1] if with_batch else []))
    n = len(items) + 1
    col_ok, col_gap, col_t0 = 5, 6, 7
    col_t1 = 6 + len(GAP_TYPES)
    col_lvl, col_note = col_t1 + 1, col_t1 + 2
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F3A5F")
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    yellow, green = PatternFill("solid", fgColor="FFF4CC"), PatternFill("solid", fgColor="E2EFDA")
    for r in range(2, n + 1):
        ws.row_dimensions[r].height = 300
        for c in range(1, len(headers) + 1):
            cell = ws.cell(row=r, column=c)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if c == col_ok:
                cell.fill = green
            elif col_gap <= c <= col_note:
                cell.fill = yellow
    for col, w in {"A": 5, "B": 13, "C": 60, "D": 80}.items():
        ws.column_dimensions[col].width = w
    for c in range(col_ok, col_t1 + 1):
        ws.column_dimensions[get_column_letter(c)].width = 9
    ws.column_dimensions[get_column_letter(col_lvl)].width = 10
    ws.column_dimensions[get_column_letter(col_note)].width = 35
    ws.freeze_panes = "C2"

    def dv(options, c0, c1):
        v = DataValidation(type="list", formula1='"' + ",".join(options) + '"', allow_blank=True)
        ws.add_data_validation(v)
        v.add(f"{get_column_letter(c0)}2:{get_column_letter(c1)}{n}")
    dv(["Evet", "Hayır"], col_ok, col_ok)
    dv(["Evet", "Hayır"], col_gap, col_gap)
    dv(["X"], col_t0, col_t1)
    dv(["Yok", "Orta", "Yüksek"], col_lvl, col_lvl)


def main():
    if OUT.exists():
        raise SystemExit(f"{OUT} zaten var; elle girilen etiketlerin üzerine yazmamak için durdum.")
    products = [json.loads(l) for l in open(SRC, encoding="utf-8")]
    test = [p for p in products if p["split"] == "test_v2"]
    reserve = [p for p in products if p["split"] == "reserve_v2"]
    for p in test + reserve:                                   # metin kesilmeden mi?
        errs = agents.check_input(p, agents.page_text(p), agents.reviews_text(p))
        if errs:
            raise SystemExit(f"{p['parent_asin']}: {errs}")
    wb = Workbook()
    ins = wb.active
    ins.title = "Talimatlar"
    for i, line in enumerate(INSTRUCTIONS, 1):
        ins.cell(row=i, column=1, value=line)
    ins["A1"].font = Font(bold=True, size=14)
    ins.column_dimensions["A"].width = 140
    build_sheet(wb, "Etiketler", test, with_batch=True)
    build_sheet(wb, "Yedekler", reserve, with_batch=False)
    wb.save(OUT)
    print(f"Yazıldı: {OUT}  ({len(test)} test, {(len(test) - 1) // BATCH + 1} parti; {len(reserve)} yedek)")


if __name__ == "__main__":
    main()

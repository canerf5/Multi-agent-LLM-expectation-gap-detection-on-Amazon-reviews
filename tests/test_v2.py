"""
ANA ÇALIŞMA — API'siz testler: model profilleri, Anthropic yolu (sahte istemci), test_v2 kümesi ve kilidi,
altın standart v2 dışa aktarma doğrulaması (sahte etiket dosyasıyla).

Çalıştırma:
    .venv/bin/python -m unittest tests.test_v2 -v

Gerçek API çağrılmaz; gerçek etiket dosyası okunmaz.
"""
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tests.test_faz5 import ROOT, VALID_RESULT, FakeGit, TempOutputs

import agents  # noqa: E402
import llm  # noqa: E402
import pipeline  # noqa: E402
import runs  # noqa: E402
import schemas  # noqa: E402


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / "src" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ProfileReset(unittest.TestCase):
    def tearDown(self):
        llm.set_profile(None)                                       # varsayılan profile dön (küresel durum)


class TestProfiles(ProfileReset):
    def test_default_is_pilot_and_cache_keys_unchanged(self):
        llm.set_profile(None)
        c = llm.cfg()
        self.assertEqual((c["llm_profile"], c["provider"], c["model"]), ("gpt4omini", "openai", "gpt-4o-mini-2024-07-18"))
        self.assertEqual(llm.model_tag(c), c["model"])             # pilotun önbellek anahtarları aynı kalır
        # pilotun gerçek bir önbellek kaydı aynı anahtarla bulunabiliyor mu?
        rec = json.loads(next((ROOT / "outputs" / "cache").glob("*.json")).read_text(encoding="utf-8"))
        self.assertEqual(rec["model"], "gpt-4o-mini-2024-07-18")

    def test_sonnet_profile(self):
        llm.set_profile("sonnet")
        c = llm.cfg()
        self.assertEqual((c["provider"], c["model"], c["effort"]), ("anthropic", "claude-sonnet-5-5", "medium"))
        self.assertIn("effort=medium", llm.model_tag(c))
        k_son = llm.cache_key(llm.model_tag(c), "s", "u", schemas.RESULT_SCHEMA)
        llm.set_profile("gpt4omini")
        self.assertNotEqual(k_son, llm.cache_key(llm.model_tag(llm.cfg()), "s", "u", schemas.RESULT_SCHEMA))
        with self.assertRaises(llm.LLMError):
            llm.set_profile("yok_boyle_profil")

    def test_cost_with_prompt_cache(self):
        llm.set_profile("sonnet")
        u = {"input_tokens": 10000, "output_tokens": 2000, "cache_write_tokens": 2000, "cache_read_tokens": 3000}
        self.assertAlmostEqual(llm.cost_usd(u), (5000 * 2 + 2000 * 2.5 + 3000 * 0.1 + 2000 * 10) / 1e6)

    def test_schema_conversion(self):
        for spec in schemas.ALL_SCHEMAS:
            conv = json.dumps(llm.to_anthropic_schema(spec["schema"]))
            self.assertNotIn('"null"]', conv)                       # tip listesi kalmadı
            self.assertNotIn("null,", conv.replace('"type": "null"', ""))
        tip = llm.to_anthropic_schema(schemas.REVIEW_MINING_SCHEMA["schema"])["properties"]["sikayet_gruplari"]
        tip = tip["items"]["properties"]["tip"]
        self.assertEqual(tip["anyOf"][1], {"type": "null"})
        self.assertEqual(tip["anyOf"][0]["enum"], schemas.GAP_TYPES)
        self.assertNotIn(None, tip["anyOf"][0]["enum"])
        self.assertIn("type", schemas.REVIEW_MINING_SCHEMA["schema"]["properties"]["sikayet_gruplari"]["items"]
                      ["properties"]["tip"])                          # orijinal şema değişmedi


class FakeAnthropic:
    def __init__(self, text=None, stop="end_turn"):
        self.kwargs, self.text, self.stop = [], text or json.dumps(VALID_RESULT), stop
        self.messages = self

    def create(self, **kw):
        self.kwargs.append(kw)
        return SimpleNamespace(
            stop_reason=self.stop, stop_details=None, model=kw["model"],
            content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=self.text)],
            usage=SimpleNamespace(input_tokens=1000, output_tokens=300, cache_creation_input_tokens=500,
                                  cache_read_input_tokens=0))


class TestAnthropicRequest(ProfileReset, TempOutputs):
    def setUp(self):
        TempOutputs.setUp(self)

    def tearDown(self):
        ProfileReset.tearDown(self)
        TempOutputs.tearDown(self)

    def call(self, fake):
        llm.set_profile("sonnet")
        with mock.patch.dict(llm.cfg(), {"model_verified": True}), mock.patch.object(llm, "_get_client", return_value=fake):
            return llm.call_llm("SİSTEM", "GİRDİ", schemas.RESULT_SCHEMA, "agent3:B0TEST")

    def test_request_shape_cache_and_log(self):
        fake = FakeAnthropic()
        self.assertEqual(self.call(fake), VALID_RESULT)
        kw = fake.kwargs[0]
        self.assertEqual(kw["model"], "claude-sonnet-5-5")
        self.assertNotIn("temperature", kw)                         # Anthropic'te gönderilmez
        self.assertEqual(kw["output_config"]["effort"], "medium")
        self.assertEqual(kw["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(kw["system"][0]["cache_control"], {"type": "ephemeral"})
        log = [json.loads(l) for l in (self.tmp / "llm_log.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual((log[0]["profil"], log[0]["model"], log[0]["input_tokens"]), ("sonnet", "claude-sonnet-5-5", 1500))
        self.assertAlmostEqual(log[0]["cost_usd"], (1000 * 2 + 500 * 2.5 + 300 * 10) / 1e6)
        fake2 = FakeAnthropic()
        self.call(fake2)                                            # ikinci kez: önbellekten, API yok
        self.assertEqual(fake2.kwargs, [])

    def test_refusal_and_truncation_raise(self):
        for stop in ("refusal", "max_tokens"):
            with self.assertRaises(llm.LLMError):
                self.call(FakeAnthropic(stop=stop))

    def test_real_api_blocked_until_verified(self):
        llm.set_profile("sonnet")
        with mock.patch.dict(llm.cfg(), {"model_verified": False}):    # config'teki değerden bağımsız
            with self.assertRaisesRegex(llm.LLMError, "model_verified"):
                llm.call_llm("s", "benzersiz-" + self.tmp.name, schemas.RESULT_SCHEMA, "t")


class TestV2Split(TempOutputs):
    def test_products_and_lock(self):
        prods = pipeline.load_products("test_v2")
        self.assertEqual(len(prods), 400)
        pilot = {p["parent_asin"] for s in ("all",) for p in pipeline.load_products(s)}
        self.assertFalse({p["parent_asin"] for p in prods} & pilot)   # pilotla kesişim yok
        for p in prods[:20]:
            self.assertEqual(agents.check_input(p, agents.page_text(p), agents.reviews_text(p)), [])

        unlock = self.tmp / "kilit"
        with self.assertRaises(pipeline.GoldLockError):
            pipeline.gold_lock_v2(run=FakeGit(), unlock_file=unlock)
        unlock.touch()
        pipeline.gold_lock_v2(run=FakeGit(), unlock_file=unlock)
        for kw in ({"dirty": " M x.xlsx"}, {"tag": False}, {"same": False}):
            with self.assertRaises(pipeline.GoldLockError):
                pipeline.gold_lock_v2(run=FakeGit(**kw), unlock_file=unlock)

        calls = []
        with mock.patch.object(llm, "_request", lambda *a, **k: calls.append(a)), \
                mock.patch.object(pipeline, "gold_lock_v2", side_effect=pipeline.GoldLockError("kilit")):
            with self.assertRaises(pipeline.GoldLockError):
                pipeline.main(["--split", "test_v2", "--profil", "sonnet"])
        llm.set_profile(None)
        self.assertEqual(calls, [])


class TestExportV2(unittest.TestCase):
    def test_validation_with_fake_workbook(self):
        from openpyxl import Workbook
        m08, m09 = load("m08", "08_etiketleme_v2.py"), load("m09", "09_export_gold_v2.py")
        prods = [json.loads(l) for l in open(pipeline.V2_FILE, encoding="utf-8")]
        test = [p for p in prods if p["split"] == "test_v2"]
        res = [p for p in prods if p["split"] == "reserve_v2"]
        tmp = Path(tempfile.mkdtemp())
        try:
            wb = Workbook()
            wb.active.title = "Talimatlar"
            m08.build_sheet(wb, "Etiketler", test, True)
            m08.build_sheet(wb, "Yedekler", res, False)
            ws, ys = wb["Etiketler"], wb["Yedekler"]
            for r in range(2, 402):
                if r == 5:
                    ws.cell(r, 5).value, ws.cell(r, 15).value = "Hayır", "uygun değil"
                    continue
                ws.cell(r, 5).value, ws.cell(r, 15).value = "Evet", "sahte"
                if r % 3:
                    ws.cell(r, 6).value, ws.cell(r, 7).value, ws.cell(r, 14).value = "Evet", "X", "Orta"
                else:
                    ws.cell(r, 6).value, ws.cell(r, 14).value = "Hayır", "Yok"
            ys.cell(2, 5).value, ys.cell(2, 6).value, ys.cell(2, 14).value, ys.cell(2, 15).value = "Evet", "Hayır", "Yok", "s"
            wb.save(tmp / "e.xlsx")
            m09.XLSX, m09.OUT = tmp / "e.xlsx", tmp / "out.csv"
            self.assertEqual(m09.main(), 0)
            rows = (tmp / "out.csv").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(rows), 401)
            self.assertEqual(sum(r.endswith("yedek_v2") for r in rows), 1)
            (tmp / "out.csv").unlink()
            ws.cell(1, 1).value = "c"                                   # başlık bozuk
            wb.save(tmp / "e.xlsx")
            self.assertEqual(m09.main(), 1)
            self.assertFalse((tmp / "out.csv").exists())
        finally:
            shutil.rmtree(tmp)


class TestManifestProfile(TempOutputs):
    def test_manifest_records_profile(self):
        from tests.test_faz5 import FakeLLM
        llm.set_profile("sonnet")
        try:
            with mock.patch.object(llm, "_request", FakeLLM()):
                pipeline.main(["--asin", "B08V4QYTR6", "--profil", "sonnet"])
            (run,) = (self.tmp / "runs" / "dev").iterdir()
            man = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual((man["model"], man["profil"], man["provider"], man["effort"], man["temperature"]),
                             ("claude-sonnet-5-5", "sonnet", "anthropic", "medium", None))
        finally:
            llm.set_profile(None)


if __name__ == "__main__":
    unittest.main()

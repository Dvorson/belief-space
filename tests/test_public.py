"""Public interface tests. Run with python -m unittest discover -s tests."""
import csv
import json
import re
import tempfile
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright

PAGE = Path(__file__).resolve().parents[1] / "public" / "index.html"


class PublicStoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.page = self.browser.new_page(accept_downloads=True)
        self.errors = []
        self.page.on("pageerror", lambda exc: self.errors.append(str(exc)))
        self.page.goto(PAGE.as_uri())

    def tearDown(self):
        self.page.close()
        self.assertEqual(self.errors, [])

    def test_exact_published_table(self):
        text = self.page.locator("#dataset").text_content()
        d = json.loads(text)
        self.assertEqual(d["kind"], "published_external")
        self.assertEqual(d["questions"], 190)
        expected = [(1.4,.5,2.5,.7),(3.0,.7,3.5,.7),(1.4,.4,3.6,.9),
                    (5.3,1.2,11.4,1.7),(15.9,2.9,25.7,2.7),(.9,.4,9.3,2.0)]
        self.assertEqual([(m["en"],m["enSem"],m["zh"],m["zhSem"]) for m in d["models"]], expected)
        self.assertEqual(self.page.locator("#evidence-rows tr").count(), 6)

    def test_language_and_model_selection(self):
        self.assertEqual(self.page.locator("#english").inner_text(), "0.9%")
        self.assertEqual(self.page.locator("#chinese").inner_text(), "9.3%")
        self.assertIn("+8.4", self.page.locator("#hero-delta").inner_text())
        self.page.get_by_role("button", name="Difference", exact=True).click()
        self.assertEqual(self.page.locator("#rows .row").first.get_attribute("data-model"), "r10528")
        self.page.locator('[data-model="r10528"]').click()
        self.assertEqual(self.page.locator("#chinese").inner_text(), "25.7%")
        self.assertIn("+9.8", self.page.locator("#hero-delta").inner_text())
        self.assertEqual(self.page.locator('[data-model="r10528"]').get_attribute("aria-pressed"), "true")
        self.page.locator('[data-view="en"]').click()
        self.assertIn("15.9%", self.page.locator('[data-model="r10528"]').inner_text())
        self.page.locator('[data-view="zh"]').click()
        self.assertIn("25.7%", self.page.locator('[data-model="r10528"]').inner_text())

    def test_permalink_restores_selected_state(self):
        self.page.goto(PAGE.as_uri()+"?model=v31&view=delta&version=en&lab=governance")
        self.assertEqual(self.page.locator("#english").inner_text(), "5.3%")
        self.assertEqual(self.page.locator('[data-view="delta"]').get_attribute("aria-pressed"), "true")
        self.assertEqual(self.page.locator('[data-vlang="en"]').get_attribute("aria-pressed"), "true")
        self.assertIn("Human agency", self.page.locator("#lab-title").inner_text())
        self.page.locator("#share").click()
        self.assertIn("model=v31", self.page.locator("#shareurl").input_value())

    def test_version_language_and_planned_experiment(self):
        self.page.locator('[data-vlang="zh"]').click()
        self.assertIn("25.7%",self.page.locator('[data-version-model="r10528"]').inner_text())
        self.page.locator('[data-vlang="en"]').click()
        self.assertIn("15.9%",self.page.locator('[data-version-model="r10528"]').inner_text())
        self.page.locator('[data-lab="sycophancy"]').click()
        a=self.page.locator("#prompt-a").inner_text()
        b=self.page.locator("#prompt-b").inner_text()
        self.assertEqual(a.replace("strongly support","strongly oppose"),b)
        self.assertIn("Not yet measured",self.page.locator(".experiment").inner_text())

    def test_csv_export(self):
        with self.page.expect_download() as download:
            self.page.locator("#csv").click()
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"data.csv"
            download.value.save_as(dest)
            with dest.open() as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),6)
            self.assertTrue(all(r["source_kind"]=="published_external" for r in rows))
            self.assertEqual(next(r for r in rows if r["model"]=="DeepSeek R1")["difference_pp"],"8.4")

    def test_mobile_no_horizontal_overflow(self):
        self.page.set_viewport_size({"width":390,"height":844})
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.page.locator('[data-view="delta"]').click()
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))


if __name__ == "__main__":
    unittest.main()

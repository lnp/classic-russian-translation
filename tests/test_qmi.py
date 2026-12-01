# -*- coding: utf-8 -*-
import json
import os
import sys
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import qmi_eval  # noqa: E402


class TestQMIEval(unittest.TestCase):
    def test_verbless_nouns_not_counted_as_verbs(self):
        src = "A beautiful family brother soldier house table window light my new face body mirror earth power death time name result moment."
        verbless = (
            "Красивая семья, брат, солдат, дом, столом, окном, светом, моим новым лицом, "
            "телом, зеркалом, землей, властью, смертью, временем, именем, результатом, моментом."
        )
        res = qmi_eval.evaluate_texts(src, verbless, lang="EN", title="Verbless")
        self.assertEqual(res["verb_pct"], 0.0)
        self.assertLess(res["score_verb"], 5.0)

    def test_bureaucratic_text_penalized(self):
        src = "He examined the room carefully and decided to leave immediately because he felt uneasy."
        bur = (
            "Данный человек является субъектом, со стороны которого имел место факт того, "
            "что в отношении помещения был произведен осмотр и с тревогой осуществлен выход."
        )
        res = qmi_eval.evaluate_texts(src, bur, lang="EN", title="Bureaucratic")
        self.assertGreaterEqual(res["hard_bureaucratic_count"], 5)
        self.assertLess(res["score_purity"], 2.0)

    def test_passive_exclusions_not_flagged_as_passives(self):
        src = "He was ready, he was drunk, he was sure, and the door was opened."
        ru = "Он был готов, был пьян, был уверен, а дверь была открыта ветром."
        res = qmi_eval.evaluate_texts(src, ru, lang="EN", title="Passives")
        self.assertEqual(res["passive_count"], 1)

    def test_soft_vs_hard_bureaucratisms(self):
        src = "A certain wanderer saw the gift given by fate."
        ru = "Некий странник увидел данный судьбой дар."
        res = qmi_eval.evaluate_texts(src, ru, lang="EN", title="Literary Soft Markers")
        self.assertEqual(res["hard_bureaucratic_count"], 0)
        self.assertEqual(res["soft_bureaucratic_count"], 2)
        self.assertEqual(res["score_purity"], 9.0)

    def test_sample_pairs_master_grade(self):
        sample_path = os.path.join(REPO_ROOT, "sample_pairs.json")
        with open(sample_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        src_full = " ".join(p["en"] for p in data["pairs"])
        ru_full = " ".join(p["ru"] for p in data["pairs"])
        res = qmi_eval.evaluate_texts(src_full, ru_full, lang="EN", title=data["title"])
        self.assertGreaterEqual(res["total_score"], 9.6)
        self.assertEqual(res["hard_bureaucratic_count"], 0)


if __name__ == "__main__":
    unittest.main()

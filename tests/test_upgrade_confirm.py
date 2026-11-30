import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from app.core.upgrade_menu import UpgradeRow
from app.core.upgrader import UpgradeAdvisor
from app.services.vision import OcrWordBox


class UpgradeConfirmationTests(unittest.TestCase):
    def setUp(self):
        self.advisor = UpgradeAdvisor(Mock(), Mock(), Mock(), Mock(), Mock())
        self.frame = np.zeros((900, 1600, 3), dtype=np.uint8)
        self.frame[732:840, 996:1247] = (0, 200, 120)
        self.frame[788:824, 1200:1228] = (90, 50, 80)

    def pick(self, cost=8000, resource='dark_elixir'):
        return UpgradeRow('Minion Prince', 'other', cost, resource, True, (580, 169), 169)

    @patch('app.core.upgrader.read_price_digits', return_value=SimpleNamespace(value=8000))
    def test_single_line_confirm_must_be_exact_confident_and_unique(self, _price):
        for words, expected in (
            ([OcrWordBox(1072, 740, 100, 18, 'Confirm', 62)], (1122, 749)),
            ([OcrWordBox(1072, 740, 100, 18, 'Confirm', 59)], None),
            ([OcrWordBox(1072, 740, 100, 18, 'Upgrade', 96)], None),
            ([
                OcrWordBox(1040, 740, 60, 18, 'Confirm', 96),
                OcrWordBox(1140, 740, 60, 18, 'Confirm', 96),
            ], None),
        ):
            with self.subTest(words=words):
                self.advisor.vision.find_words_ocr.side_effect = (
                    lambda *args, **kwargs: words if kwargs['tesseract_config'] == '--psm 7' else []
                )
                self.assertEqual(self.advisor._find_resource_confirm(self.frame, self.pick()), expected)

    @patch('app.core.upgrader.read_price_digits', return_value=SimpleNamespace(value=8000))
    def test_price_currency_and_red_veto_still_gate_the_button(self, _price):
        self.assertIsNone(self.advisor._find_resource_confirm(self.frame, self.pick(cost=9000)))
        self.assertIsNone(self.advisor._find_resource_confirm(self.frame, self.pick(resource='elixir')))
        self.frame[788:823, 1040:1150] = (0, 0, 255)
        self.assertIsNone(self.advisor._find_resource_confirm(self.frame, self.pick()))
        self.advisor.vision.find_words_ocr.assert_not_called()


if __name__ == '__main__':
    unittest.main()

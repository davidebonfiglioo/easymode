import unittest
from unittest.mock import Mock

import numpy as np

from app.core.ui_navigation import find_match_button, inspect_match_card, read_star_bonus_claimed
from app.services.vision import OcrWordBox


class ClashNavigationTests(unittest.TestCase):
    def setUp(self):
        self.frame = np.zeros((900, 1600, 3), dtype=np.uint8)
        self.vision = Mock()
        self.vision.find_words_ocr.side_effect = self.read_words
        self.vision.find_template.return_value = (None, None)
        self.words = [
            OcrWordBox(100, 61, 174, 23, 'Multiplayer', 74),
            OcrWordBox(172, 560, 141, 29, 'Battle', 96),
            OcrWordBox(533, 560, 162, 29, 'Ranked', 96),
            OcrWordBox(712, 560, 142, 29, 'Battle', 94),
            OcrWordBox(138, 630, 215, 23, 'Find a Match', 88),
            OcrWordBox(588, 638, 215, 23, 'Find a Match', 88),
        ]

    def read_words(self, frame, *, region, **kwargs):
        x, y, width, height = region
        return [
            word for word in self.words
            if x <= word.center[0] < x + width and y <= word.center[1] < y + height
        ]

    def test_find_a_match_is_tied_to_its_card_title(self):
        def find_ranked_template(frame, template, *, region):
            x, _, width, _ = region
            return (695, 649) if x <= 695 < x + width else (None, None)

        # Both templates can match the right-hand button. Casual must still pick the left card.
        self.vision.find_template.side_effect = find_ranked_template
        self.assertEqual(find_match_button(self.frame, self.vision, ranked=False), (245, 641))
        self.assertEqual(find_match_button(self.frame, self.vision, ranked=True), (695, 649))

    def test_missing_ranked_button_does_not_pick_casual(self):
        self.words.pop()
        self.assertEqual(find_match_button(self.frame, self.vision, ranked=True), (None, None))

    def test_tournament_join_label_blocks_ranked_without_exposing_click_target(self):
        self.words[-1] = OcrWordBox(557, 653, 270, 23, 'JOIN TOURNaMeNtT', 58)
        self.vision.find_template.return_value = (693, 664)
        point, status = inspect_match_card(self.frame, self.vision, ranked=True)
        self.assertEqual((point, status), ((None, None), 'join_tournament'))
        self.vision.find_template.assert_not_called()
        self.vision.find_template.return_value = (None, None)
        self.assertEqual(find_match_button(self.frame, self.vision, ranked=False), (245, 641))

    def test_signed_up_and_preparing_labels_report_the_same_status(self):
        self.words[-1] = OcrWordBox(635, 630, 120, 23, 'Signed up!', 96)
        self.words.append(OcrWordBox(570, 680, 246, 23, 'Preparing Tournament...', 73))
        point, status = inspect_match_card(self.frame, self.vision, ranked=True)
        self.assertEqual((point, status), ((None, None), 'preparing_tournament'))

    def test_tournament_text_outside_ranked_card_does_not_block_a_ready_match(self):
        self.words.append(OcrWordBox(980, 652, 244, 24, 'Join Tournament', 96))
        point, status = inspect_match_card(self.frame, self.vision, ranked=True)
        self.assertEqual((point, status), ((695, 649), None))

    def test_star_bonus_uses_cooldown_under_its_own_heading(self):
        self.words.append(OcrWordBox(302, 858, 174, 15, 'Next in: 22h 41m', 87))
        self.assertIsNone(read_star_bonus_claimed(self.frame, self.vision))

        self.words.append(OcrWordBox(302, 822, 160, 21, 'Star Bonus', 94))
        self.assertIs(read_star_bonus_claimed(self.frame, self.vision), True)
        del self.words[-2]
        self.assertIs(read_star_bonus_claimed(self.frame, self.vision), False)

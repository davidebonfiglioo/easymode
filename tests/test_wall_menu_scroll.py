import unittest
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np

from app.core.bot import Bot
from app.core.upgrade_menu import BuildMenuLayout


class WallMenuScrollTests(unittest.TestCase):
    def setUp(self):
        self.bot = Bot.__new__(Bot)
        self.bot.window = SimpleNamespace(mumu_ipc=object())
        self.bot.config = SimpleNamespace(scale_scalar=int)
        self.bot.stop_event = Mock(**{'is_set.return_value': False, 'wait.return_value': False})
        self.bot.input = Mock()
        self.bot._advisor = SimpleNamespace(_using_build_menu=True)
        self.bot._last_wall_build_layout = BuildMenuLayout(((1181, 390, 413, 58),), 38)
        self.bot._wall_menu_signature = lambda frame: np.array([frame], dtype=np.int16)

    def test_search_reaches_walls_beyond_the_old_scroll_limit(self):
        wall = (1270, 471)

        def read_row(**kwargs):
            scrolls = self.bot.input.scroll.call_count
            return ((scrolls % 2) * 40, wall if scrolls >= 32 else None)

        self.bot._find_wall_row_once = Mock(side_effect=read_row)

        self.assertEqual(self.bot._scan_wall_menu(skip_single_unbuilt=True), wall)
        self.assertEqual(self.bot.input.scroll.call_count, 32)
        self.bot.input.scroll.assert_called_with(1387, 419, 5, list_scroll=True)
        self.bot._find_wall_row_once.assert_called_with(skip_single_unbuilt=True)
        self.assertEqual(self.bot._find_wall_row_once.call_count, 34)

    def test_only_consecutive_stalls_mark_the_end_of_the_list(self):
        pages = [0, 0, 0, 40, 40, 40, 80, 80, 80, 80]
        self.bot._find_wall_row_once = Mock(side_effect=[(page, None) for page in pages])

        self.assertIsNone(self.bot._scan_wall_menu())
        self.assertEqual(self.bot.input.scroll.call_count, 9)

    def test_closes_details_overlay_and_reads_same_position(self):
        frame = np.zeros((900, 1600, 3), dtype=np.uint8)
        layout = self.bot._last_wall_build_layout
        wall = (1287, 747)
        self.bot.vision = Mock()
        self.bot.vision.find_template.side_effect = [(1572, 30), (1415, 68)]

        def read_row(**kwargs):
            if not self.bot.input.click.called:
                self.bot._last_wall_build_layout = None
                return frame, None
            self.bot._last_wall_build_layout = layout
            return frame, wall

        self.bot._find_wall_row_once = Mock(side_effect=read_row)

        self.assertEqual(self.bot._scan_wall_menu(), wall)
        self.bot.input.click.assert_called_once_with(1415, 68, pause=0.35, rand=False)
        self.bot.input.scroll.assert_not_called()

    def test_waits_at_the_same_position_while_wall_row_settles(self):
        row = (1287, 747)
        self.bot._find_wall_row_once = Mock(side_effect=[(0, (1287, 723)), (1, row), (2, row)])

        self.assertEqual(self.bot._scan_wall_menu(), row)
        self.bot.input.scroll.assert_not_called()

    def test_unknown_overlay_stops_without_swiping_or_clicking(self):
        frame = np.zeros((900, 1600, 3), dtype=np.uint8)
        self.bot.vision = Mock()
        self.bot.vision.find_template.return_value = (None, None)
        self.bot._last_wall_build_layout = None
        self.bot._find_wall_row_once = Mock(return_value=(frame, None))

        self.assertIsNone(self.bot._scan_wall_menu())
        self.bot.input.click.assert_not_called()
        self.bot.input.scroll.assert_not_called()

    def test_positive_threshold_requires_a_readable_balance(self):
        self.bot._wall_upgrade_threshold = 29_000_000
        self.bot._gold_pinned = True
        self.bot._update_home_account_name = Mock()
        self.bot._read_hud_triplet_stable = Mock(side_effect=[None, (28_000_000, 10_000_000, 0),
                                                             (28_000_000, 29_000_000, 0)])

        self.assertFalse(self.bot._should_upgrade_walls())
        self.assertFalse(self.bot._should_upgrade_walls())
        self.assertTrue(self.bot._should_upgrade_walls())

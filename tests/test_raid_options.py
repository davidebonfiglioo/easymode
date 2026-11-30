from collections import Counter
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

import numpy as np

from app.config import ASPECT_16_9, Config
from app.core.battle_damage import BattleDamageLimit, BattleDamageReached, read_battle_damage
from app.core.bot import Bot
from app.core.loot_tracker import LootLedger
from app.core.strategies import BarchSquadStrategy
from app.services.vision import OcrWordBox, VisionService


class RaidOptionTests(unittest.TestCase):
    def setUp(self):
        self.frame = np.zeros((900, 1600, 3), dtype=np.uint8)

    def test_damage_reader_requires_a_confident_percent_below_its_label(self):
        vision = Mock()
        label = [
            OcrWordBox(1362, 630, 86, 16, 'Overall', 96),
            OcrWordBox(1458, 629, 92, 19, 'Damage', 96),
        ]
        for text, y, confidence, expected in [
            ('49%', 659, 94, 49), ('50%', 659, 94, 50), ('69%', 659, 94, 69),
            ('110%', 659, 94, None), ('50', 659, 94, None),
            ('50%', 611, 94, None), ('50%', 659, 40, None),
        ]:
            with self.subTest(text=text, y=y, confidence=confidence):
                vision.find_words_ocr.return_value = label + [OcrWordBox(1500, y, 73, 27, text, confidence)]
                self.assertEqual(read_battle_damage(self.frame, vision), expected)
        vision.find_words_ocr.return_value = [OcrWordBox(1500, 659, 73, 27, '50%', 94)]
        self.assertIsNone(read_battle_damage(self.frame, vision))

    def test_threshold_immediately_confirms_on_a_fresh_frame(self):
        capture = Mock(return_value=self.frame.copy())
        goal = BattleDamageLimit(Mock(), capture)
        with (
            patch('app.core.battle_damage.time.monotonic', side_effect=[0, 0.1, 1, 2]),
            patch('app.core.battle_damage.read_battle_damage', side_effect=[49, 50, None, 52, 54]),
        ):
            for _ in range(3):
                goal.check(self.frame)
            with self.assertRaises(BattleDamageReached) as reached:
                goal.check(self.frame)
        self.assertEqual(reached.exception.percentage, 54)
        self.assertIs(reached.exception.frame, capture.return_value)
        self.assertEqual(capture.call_count, 2)

    def test_loot_ledger_reads_ranked_and_casual_currency_rows(self):
        colors = ((0, 180, 255), (200, 25, 200), (100, 49, 81))
        captured_amounts = {31: 1024000, 32: 1024000, 33: 10310, 34: 25}

        def read_amount(crop, _limit, _vision):
            marker, = [index for index in captured_amounts if (crop[:, :, 0] == index).any()]
            return captured_amounts[marker]

        for mode, centers in (('ranked', (385, 440, 495)), ('farming', (414, 473, 532))):
            with self.subTest(mode=mode):
                frame = self.frame.copy()
                for index, (y, color) in enumerate(zip(centers, colors), start=31):
                    frame[y - 20:y + 21, 851:892] = color
                    frame[y, 800, 0] = index
                if mode == 'ranked':
                    frame[527:568, 851:892] = colors[0]
                    frame[524, 800, 0] = 34

                bot = Bot.__new__(Bot)
                bot._loot_ledger = LootLedger()
                bot._loot_ledger.begin(mode=mode)
                bot._emit_loot_update = Mock()
                bot.window = Mock()
                bot.window.screenshot.return_value = frame
                bot.stop_event = Mock()
                bot.stop_event.is_set.return_value = False
                bot.stop_event.wait.return_value = False
                bot.vision = Mock()
                bot.vision.find_template.return_value = (800, 800)
                with (
                    patch('app.core.loot_tracker.get_template_path') as template_path,
                    patch('app.core.loot_tracker.find_ui_label') as find_label,
                    patch('app.core.loot_tracker._read_amount', side_effect=read_amount) as read,
                    patch('app.core.bot.read_raid_bonus', return_value=(395000, 395000, 2925)),
                    patch('app.core.bot._dump_debug_frame') as dump,
                ):
                    template_path.return_value.exists.return_value = True
                    bot._record_raid_result(frame)

                self.assertEqual(bot._loot_ledger.totals, [1419000, 1419000, 13235])
                self.assertEqual(bot._loot_ledger.complete, 1)
                self.assertEqual(read.call_count, 6)
                find_label.assert_not_called()
                dump.assert_not_called()

    def test_exit_confirms_returns_home_and_starts_the_next_cycle(self):
        bot = Bot.__new__(Bot)
        bot._end_at_half = True
        bot.config = SimpleNamespace(aspect_key=ASPECT_16_9, get_point=lambda key: (1040, 780))
        bot._battle_rewards = Mock()
        bot._battle_rewards.handle.return_value = False
        strategy = Mock()
        strategy.execute.return_value = True
        bot._get_strategy = Mock(return_value=strategy)
        bot._scroll_point = Mock(return_value=(800, 450))
        bot._find_reload_button = Mock(return_value=(None, None, None))
        for name in (
            '_update_config_size', '_begin_raid', '_record_raid_result', '_home_screen_recovery',
            '_maybe_clan_assist', '_maybe_upgrade_walls', '_maybe_auto_upgrade',
            '_maybe_idle',
        ):
            setattr(bot, name, Mock())
        bot._is_chest_tap_screen = Mock(return_value=False)
        bot._handle_unable_to_attack_cloud = Mock(return_value=False)
        bot.stop_event = Mock()
        bot.stop_event.is_set.return_value = False
        clock = 0

        def wait(seconds):
            nonlocal clock
            clock += seconds + 0.01
            return False

        bot.stop_event.wait.side_effect = wait
        bot.window = Mock()
        bot.window.screenshot.return_value = self.frame
        bot.vision = Mock()
        bot.input = Mock()
        scene = 'home'
        controls = {
            'battle': ('endbattle.png', (78, 683), 'confirm'),
            'confirm': ('okay.png', (800, 520), 'result'),
            'result': ('returnhome.png', (800, 800), 'home'),
            'home': ('attack.png', (100, 850), 'home'),
        }

        def find_template(frame, template, **kwargs):
            name, point, _ = controls[scene]
            return point if name == template else (None, None)

        def click(x, y, **kwargs):
            nonlocal scene
            _, point, next_scene = controls[scene]
            if (x, y) == point:
                scene = next_scene

        attempts = []

        def attack(method_id, ranked_fill):
            nonlocal scene
            attempts.append(scene)
            if len(attempts) == 2:
                raise InterruptedError('next raid started')
            scene = 'battle'
            return bot._deploy_home_raid(self.frame, method_id, ranked_fill)

        bot.vision.find_template.side_effect = find_template
        bot.input.click.side_effect = click
        bot._find_match_and_attack = Mock(side_effect=attack)
        with (
            patch('app.core.battle_damage.time.monotonic', side_effect=lambda: clock),
            patch('app.core.battle_damage.read_battle_damage', side_effect=[49, 50, 50]),
            self.assertRaisesRegex(InterruptedError, 'next raid started'),
        ):
            bot._run_loop(6, 0)

        self.assertEqual(attempts, ['home', 'home'])
        self.assertEqual(bot.input.click.call_args_list[-3:], [
            call(78, 683, pause=0.35, rand=False), call(800, 520, pause=0.3, rand=False),
            call(800, 800, pause=0.1),
        ])
        bot._record_raid_result.assert_called_once_with(self.frame)

    def test_barch_drops_23_squads_across_all_four_sides(self):
        config = Config()
        input_service, vision, stop = Mock(), Mock(), Mock()
        stop.is_set.return_value = False
        stop.wait.return_value = False
        vision.find_template.return_value = (160, 820)
        squad = BarchSquadStrategy(input_service, vision, config, stop)
        squad.event_handler = Mock()
        squad.event_handler.handle.return_value = False
        squad.deploy_heroes = Mock()
        squad.deploy_spells = Mock()

        def screenshot():
            frame = self.frame.copy()
            if input_service.click_at.call_count <= 23:
                frame[802:839, 140:180] = (5, 180, 250)
            return frame

        input_service.window_service.screenshot.side_effect = screenshot
        with patch.object(VisionService, '_active_ui_scale', 1.22):
            self.assertTrue(squad.execute(screenshot()))
        points = [shot.args for shot in input_service.click_at.call_args_list]
        self.assertEqual(points[0], (160, 820))
        self.assertEqual(len(set(points[1:])), 23)
        sides = Counter((x < 800, y < 450) for x, y in points[1:])
        self.assertEqual(sorted(sides.values()), [5, 6, 6, 6])
        self.assertTrue(all(0 <= x < 1600 and 0 <= y < 700 for x, y in points[1:]))


if __name__ == '__main__':
    unittest.main()

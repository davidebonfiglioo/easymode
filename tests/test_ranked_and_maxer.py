import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from app.config import ASPECT_16_9
from app.core.bot import (
    Bot,
    _RANKED_LAUNCH_TIMEOUT_SECONDS,
    _RANKED_RESULT_TIMEOUT_SECONDS,
    _UPGRADE_IDLE_RECHECK_SECONDS,
)
from app.core.upgrade_policy import MODE_MAXER
from app.core.upgrader import UpgradeAdvisor
from app.core.village_state import VillageState


class BattleModeTests(unittest.TestCase):
    def setUp(self):
        self.clock = 0
        self.frame = np.zeros((90, 160, 3), dtype=np.uint8)
        self.bot = Bot.__new__(Bot)
        self.bot.config = SimpleNamespace(aspect_key=ASPECT_16_9, get_point=lambda _: (10, 20))
        self.bot.input = Mock()
        self.bot.stop_event = Mock()
        self.bot.stop_event.is_set.return_value = False
        self.bot.stop_event.wait.side_effect = self.advance_clock
        self.bot.window = Mock()
        self.bot.window.screenshot.return_value = self.frame
        self.bot._end_at_half = True
        self.bot.vision = Mock()
        self.bot._battle_rewards = Mock()
        self.bot._battle_rewards.handle.return_value = False
        self.bot._begin_raid = Mock()
        self.bot._record_raid_result = Mock()
        self.bot._find_reload_button = Mock(return_value=(None, None, None))
        self.bot._is_chest_tap_screen = Mock(return_value=False)
        self.bot._match_ui_control = Mock(return_value=(None, None))
        self.bot._update_config_size = Mock()
        self.strategy = Mock()
        self.strategy.execute.return_value = True
        self.bot._get_strategy = Mock(return_value=self.strategy)

    def advance_clock(self, seconds):
        self.clock += seconds
        return False

    def check_ranked_result(self, deployment_succeeded):
        self.strategy.execute.return_value = deployment_succeeded
        self.bot._find_reload_button.return_value = ('connection', 20, 45)

        def find_template(frame, template, **kwargs):
            if self.clock >= 78 and template == 'returnhome.png':
                return (80, 80)
            if template in ('endbattle.png', 'surrender.png', 'okay.png'):
                return (10, 80)
            return (None, None)

        self.bot.vision.find_template.side_effect = find_template
        with (
            patch('app.core.bot.time.time', side_effect=lambda: self.clock),
            patch('app.core.bot.BattleDamageLimit') as damage_limit,
            patch('app.core.bot.read_battle_remaining_loot') as remaining_loot,
        ):
            outcome = self.bot._deploy_home_raid(self.frame, 1, ranked_fill=True)

        self.assertGreaterEqual(self.clock, 78)
        self.assertIsNone(self.strategy.damage_limit)
        damage_limit.assert_not_called()
        remaining_loot.assert_not_called()
        self.bot._begin_raid.assert_called_once_with(ranked=True)
        self.bot._record_raid_result.assert_called_once_with(self.frame)
        self.bot.input.click.assert_called_once_with(80, 80, pause=0.1)
        self.bot._find_reload_button.assert_not_called()
        return outcome

    def test_ranked_ignores_casual_early_exit_and_returns_after_result(self):
        self.assertIsNone(self.check_ranked_result(deployment_succeeded=True))

    def test_missing_ranked_troops_still_waits_for_the_result(self):
        self.assertEqual(self.check_ranked_result(deployment_succeeded=False), 'troop')

    def test_ranked_timeout_stops_without_recovery_or_new_match(self):
        self.bot.vision.find_template.return_value = (None, None)
        self.bot._scroll_point = Mock(return_value=(80, 60))
        self.bot._home_screen_recovery = Mock()
        self.bot._maybe_clan_assist = Mock()
        self.bot._maybe_upgrade_walls = Mock()
        self.bot._maybe_auto_upgrade = Mock()
        self.bot._maybe_idle = Mock()
        self.bot._status_callback = Mock()
        self.bot._find_match_and_attack = Mock(
            side_effect=lambda method, ranked: self.bot._deploy_home_raid(self.frame, method, ranked)
        )
        with patch('app.core.bot.time.time', side_effect=lambda: self.clock):
            self.assertIs(self.bot._run_loop(1, 0, ranked_fill=True), False)

        self.assertGreaterEqual(self.clock, _RANKED_RESULT_TIMEOUT_SECONDS)
        self.bot._find_match_and_attack.assert_called_once_with(1, True)
        self.bot._home_screen_recovery.assert_not_called()
        self.bot._maybe_idle.assert_not_called()
        self.bot.input.click.assert_called_once_with(10, 20, pause=0.2)
        self.bot._status_callback.assert_called_once()

    def test_ranked_launch_clicks_only_one_confirmation_before_battlefield(self):
        maybe_confirm = self.frame.copy()
        active = self.frame.copy()
        self.bot.window.screenshot.side_effect = [None, maybe_confirm, maybe_confirm, active]

        def find_template(frame, template, **kwargs):
            if frame is maybe_confirm and template == 'rankedattackconfirm.png':
                return (90, 60)
            if frame is active and template == 'endbattle.png':
                return (10, 80)
            if template in ('okay.png', 'reload.png', 'attack2.png'):
                return (40, 65)
            return (None, None)

        self.bot.vision.find_template.side_effect = find_template
        with patch('app.core.bot.time.time', side_effect=lambda: self.clock):
            self.assertIs(self.bot._wait_for_ranked_battlefield(), active)

        self.bot.input.click.assert_called_once_with(90, 60, pause=0.3, rand=False)
        self.bot._find_reload_button.assert_not_called()

    def test_unconfirmed_ranked_launch_waits_for_result_without_fallback_clicks(self):
        self.bot._select_battle_mode_button = Mock(return_value=(75, 48))
        self.bot._dismiss_okay_or_exit_on_frame = Mock(return_value=False)
        self.bot._wait_for_image = Mock(return_value=(95, 70))

        def find_template(frame, template, *, region=None):
            if template == 'returnhome.png':
                if self.clock > _RANKED_LAUNCH_TIMEOUT_SECONDS + 4:
                    return (80, 80)
                if region and region[0] == 0:
                    return (10, 80)  # Return Home on the cloud screen.
            if template == 'okay.png':
                return (105, 53)
            return (None, None)

        self.bot.vision.find_template.side_effect = find_template
        with patch('app.core.bot.time.time', side_effect=lambda: self.clock):
            self.assertIsNone(self.bot._find_match_and_attack(6, ranked_fill=True))

        self.strategy.execute.assert_not_called()
        self.bot._find_reload_button.assert_not_called()
        self.assertEqual(
            [call.args for call in self.bot.input.click.call_args_list],
            [(75, 48), (95, 70), (80, 80)],
        )

    def test_ranked_verifies_home_before_next_match(self):
        self.bot._scroll_point = Mock(return_value=(80, 60))
        self.bot._home_screen_recovery = Mock()
        self.bot._maybe_clan_assist = Mock()
        self.bot._maybe_upgrade_walls = Mock()
        self.bot._maybe_auto_upgrade = Mock()
        self.bot._detect_village_type = Mock(side_effect=(None, 'home'))
        self.bot._update_home_account_name = Mock()
        self.bot._find_match_and_attack = Mock(side_effect=(None, 'ranked_unconfirmed'))
        with patch('app.core.bot.time.time', side_effect=lambda: self.clock):
            self.assertIs(self.bot._run_loop(6, 0, ranked_fill=True), False)

        self.assertEqual(self.bot._find_match_and_attack.call_count, 2)
        self.assertEqual(self.bot._detect_village_type.call_count, 2)
        self.bot._home_screen_recovery.assert_not_called()

    def test_ranked_recovery_only_looks_for_home(self):
        self.bot._ranked_session = True
        self.bot._detect_village_type = Mock(return_value=None)
        with patch('app.core.bot.time.time', side_effect=lambda: self.clock):
            self.assertFalse(self.bot._home_screen_recovery())
        self.bot._find_reload_button.assert_not_called()
        self.bot.input.click.assert_not_called()

    def test_ranked_lobby_prerequisites_stop_the_session_without_a_battle_click(self):
        for already_open, status, message in (
            (True, 'join_tournament', 'Join a tournament'),
            (False, 'preparing_tournament', 'You are signed up'),
        ):
            with self.subTest(already_open=already_open):
                self.setUp()
                del self.bot._match_ui_control
                lobby = self.frame.copy()
                self.bot.window.screenshot.side_effect = (
                    [self.frame, lobby] if already_open else [self.frame, self.frame, self.frame, lobby]
                )
                self.bot.vision.find_template.return_value = (None, None)
                self.bot._scroll_point = Mock(return_value=(80, 60))
                self.bot._home_screen_recovery = Mock()
                self.bot._maybe_clan_assist = Mock()
                self.bot._maybe_upgrade_walls = Mock()
                self.bot._maybe_auto_upgrade = Mock()
                self.bot._status_callback = Mock()
                self.bot._dismiss_okay_or_exit_on_frame = Mock(return_value=False)
                self.bot._wait_for_attack_with_nudge = Mock(return_value=(9, 70))
                self.bot._refresh_home_resources = Mock()

                def inspect(frame, _vision, *, ranked):
                    self.assertTrue(ranked)
                    return (None, None), status if frame is lobby else None

                with (
                    patch('app.core.bot.time.time', side_effect=lambda: self.clock),
                    patch('app.core.bot.inspect_match_card', side_effect=inspect),
                ):
                    self.bot._run_loop(6, 0, ranked_fill=True)

                self.bot._begin_raid.assert_not_called()
                self.bot._home_screen_recovery.assert_not_called()
                expected_clicks = [(10, 20)] if already_open else [(10, 20), (9, 70)]
                self.assertEqual([click.args for click in self.bot.input.click.call_args_list], expected_clicks)
                self.bot._status_callback.assert_called_once()
                self.assertIn(message, self.bot._status_callback.call_args.args[0])


class MaxerIdleTests(unittest.TestCase):
    def setUp(self):
        self.bot = Bot.__new__(Bot)
        self.bot._auto_upgrade_mode = MODE_MAXER
        self.bot._gold_pinned = self.bot._elixir_pinned = True
        self.bot._reserve_builders = 1
        self.bot.window = Mock()
        self.bot.stop_event = Mock()
        self.bot.stop_event.is_set.return_value = False
        self.bot.stop_event.wait.return_value = False
        self.bot._update_config_size = Mock()
        self.bot._emit_village_state = Mock()
        self.bot._read_state_stable = Mock()
        self.bot._home_screen_recovery = Mock()
        self.bot._maybe_clan_assist = Mock()
        self.bot._maybe_upgrade_walls = Mock()
        self.bot._maybe_auto_upgrade = Mock()
        self.capped_balance = (30_000_000, 30_000_000, 1000)
        self.bot._refresh_home_resources = Mock(return_value=self.capped_balance)
        self.enterContext(patch('app.core.bot.read_village_state'))

    @staticmethod
    def full_state(free_builders):
        return VillageState((free_builders, 5), None, True, True, 0)

    def test_maxer_tries_upgrades_after_a_builder_frees_up(self):
        self.bot._read_state_stable.side_effect = [self.full_state(1), self.full_state(2)]
        self.bot._maybe_idle(None, upgrade_walls=True)
        self.bot.stop_event.wait.assert_called_once_with(_UPGRADE_IDLE_RECHECK_SECONDS)
        self.bot._maybe_auto_upgrade.assert_called_once_with(force=True)
        self.bot._maybe_upgrade_walls.assert_not_called()

    def test_maxer_can_spend_on_walls_with_a_free_reserved_builder(self):
        self.bot._read_state_stable.side_effect = [self.full_state(0), self.full_state(1)]
        self.bot._refresh_home_resources.side_effect = [
            self.capped_balance, self.capped_balance, (29_000_000, 30_000_000, 1000),
        ]
        self.bot._maybe_idle(None, upgrade_walls=True)
        self.bot._maybe_upgrade_walls.assert_called_once_with(True)
        self.bot._maybe_auto_upgrade.assert_called_once_with(force=True)

    def test_maxer_stays_idle_when_wall_spend_is_not_confirmed(self):
        self.bot._read_state_stable.return_value = self.full_state(1)
        self.bot.stop_event.wait.side_effect = [False, True]
        self.bot._maybe_idle(None, upgrade_walls=True)
        self.bot._maybe_upgrade_walls.assert_called_once_with(True)
        self.bot._maybe_auto_upgrade.assert_not_called()

    def test_maxer_idle_wait_respects_session_deadline(self):
        self.bot._read_state_stable.return_value = self.full_state(0)
        with patch('app.core.bot.time.time', side_effect=[100, 104]):
            self.bot._maybe_idle(104, upgrade_walls=True)
        self.bot.stop_event.wait.assert_called_once_with(4)
        self.bot._home_screen_recovery.assert_not_called()
        self.bot._maybe_upgrade_walls.assert_not_called()

    def test_maxer_skips_stable_reads_while_storage_is_filling(self):
        self.bot._gold_pinned = False
        self.bot._maybe_idle(None)
        self.bot._read_state_stable.assert_not_called()
        self.bot.stop_event.wait.assert_not_called()

    def test_empty_cached_menu_is_scanned_again_when_needed(self):
        advisor = UpgradeAdvisor(None, None, None, None, None)
        advisor._cache_new_ui = True
        advisor._cached_at = 90
        with patch('app.core.upgrader.time.monotonic', return_value=100):
            advisor._cached_rows = []
            self.assertFalse(advisor.has_cached_inventory())
            advisor._cached_rows = [object()]
            self.assertTrue(advisor.has_cached_inventory())

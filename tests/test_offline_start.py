import threading
import unittest
from unittest.mock import Mock, call, patch

from app.services.input import InputService
from app.ui.qt.bot_controller import BotController
from app.utils.profile_settings_store import ProfileSettings


class OfflineStartTests(unittest.TestCase):
    def make_controller(self):
        controller = BotController.__new__(BotController)
        bot = controller._bot = Mock()

        def bind_stop_event(event):
            bot.stop_event = event

        bot.bind_stop_event.side_effect = bind_stop_event
        bot.stop.side_effect = lambda: bot.stop_event.set()
        controller._bot_thread = None
        controller._active_worker_thread = None
        controller._restart_generation = 0
        for signal_name in ('statusChanged', 'botStarted', 'botFinished', 'runningChanged'):
            setattr(controller, signal_name, Mock())
        return controller

    def start_session(self, controller):
        controller.start(method=6, minutes=3, star_bonus=False, ranked_fill=False,
                         upgrade_walls=False, multi_run_players=None)

    def test_controller_announces_start_once_the_game_is_ready(self):
        controller = self.make_controller()
        finished = threading.Event()
        controller.botFinished.emit.side_effect = lambda _: finished.set()

        def start(*args, run_started_callback, **kwargs):
            controller.botStarted.emit.assert_not_called()
            run_started_callback()

        controller._bot.start.side_effect = start
        with patch('app.ui.qt.bot_controller.load_profile_settings', return_value=ProfileSettings()):
            self.start_session(controller)
            self.assertTrue(finished.wait(2))

        controller._bot.start.assert_called_once()
        controller.botStarted.emit.assert_called_once_with()
        self.assertEqual(controller.runningChanged.emit.call_args_list, [call(True), call(False)])
        controller.botFinished.emit.assert_called_once_with(None)

    def test_stop_stays_available_during_retry_backoff(self):
        controller = self.make_controller()
        controller._bot.start.side_effect = RuntimeError('temporary capture failure')
        backoff = threading.Event()
        original_sleep = controller._sleep_interruptible

        def observe_backoff(*args):
            backoff.set()
            return original_sleep(*args)

        controller._sleep_interruptible = observe_backoff
        with patch('app.ui.qt.bot_controller.load_profile_settings', return_value=ProfileSettings()):
            self.start_session(controller)
            worker = controller._active_worker_thread
            try:
                self.assertTrue(backoff.wait(2))
                self.assertTrue(controller.is_running())
                controller.runningChanged.emit.assert_called_once_with(True)
            finally:
                controller.stop()
                worker.join(2)

        self.assertFalse(worker.is_alive())
        self.assertFalse(controller.is_running())
        controller._bot.start.assert_called_once()
        self.assertEqual(controller.runningChanged.emit.call_args_list, [call(True), call(False)])
        controller.botFinished.emit.assert_called_once_with(None)

    def test_stop_blocks_new_input_and_allows_held_touch_release(self):
        stop_event = threading.Event()
        stop_event.set()
        window = Mock()
        window.mumu_ipc.is_mumu_ipc = True
        inputs = InputService(window, stop_event)

        inputs.click(35, 40, rand=False)
        inputs.click_at(35, 40)
        inputs.mouse_down(35, 40)
        inputs.move(35, 40, wparam=1)
        inputs.scroll(35, 40, 4)
        self.assertEqual(window.mumu_ipc.mock_calls, [])

        inputs.mouse_up(35, 40)
        window.mumu_ipc.touch_up.assert_called_once_with()

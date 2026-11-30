"""Read destruction from the Home Village battle HUD."""

import re
import time


_MIN_CONFIDENCE = 65
_DAMAGE_PERCENT = re.compile(r'([0-9]{1,3})\s*%')
_READ_INTERVAL_SECONDS = 0.6
_NEAR_LIMIT_READ_INTERVAL_SECONDS = 0.15


def read_battle_damage(frame, vision):
    """Return a percentage only when it appears below the Overall Damage label."""
    if frame is None or not frame.size:
        return None

    height, width = frame.shape[:2]
    left = round(width * 0.82)
    top = round(height * 0.66)
    bottom = round(height * 0.81)
    region = (left, top, width - left, bottom - top)
    words = [
        word for word in vision.find_words_ocr(
            frame, region=region, white_text=True, brightness_floor=205, roi_upscale=3,
        )
        if word.confidence >= _MIN_CONFIDENCE
    ]
    for overall, damage in zip(words, words[1:]):
        if (overall.text.casefold(), damage.text.casefold()) != ('overall', 'damage'):
            continue
        if abs(overall.center[1] - damage.center[1]) > max(overall.height, damage.height) / 2:
            continue
        label_bottom = max(overall.top + overall.height, damage.top + damage.height)
        percentages = []
        for word in words:
            if word.top < label_bottom:
                continue
            match = _DAMAGE_PERCENT.fullmatch(word.text.strip())
            if match:
                percentages.append(int(match[1]))
        if len(percentages) == 1 and percentages[0] <= 100:
            return percentages[0]
    return None


class BattleDamageReached(Exception):
    """The raid can end at its destruction target."""

    def __init__(self, percentage, frame=None):
        super().__init__(f'The raid reached {percentage}% destruction.')
        self.percentage = percentage
        self.frame = frame


class BattleDamageLimit:
    """Confirm the first eligible reading on a fresh frame before sending more input."""

    def __init__(self, vision, capture):
        self._vision = vision
        self._capture = capture
        self._last_read_at = float('-inf')
        self._previous = None

    def check(self, frame, *, throttle=True):
        now = time.monotonic()
        near_limit = self._previous is not None and self._previous >= 40
        interval = _NEAR_LIMIT_READ_INTERVAL_SECONDS if near_limit else _READ_INTERVAL_SECONDS
        if throttle and now - self._last_read_at < interval:
            return False
        self._last_read_at = now
        damage = read_battle_damage(frame, self._vision)
        self._previous = damage
        if damage is not None and damage >= 50:
            confirmed_frame = self._capture()
            confirmed = read_battle_damage(confirmed_frame, self._vision)
            if confirmed is not None and confirmed >= damage:
                raise BattleDamageReached(confirmed, confirmed_frame)
        return damage is not None

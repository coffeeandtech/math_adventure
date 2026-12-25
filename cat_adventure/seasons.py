"""The seasons: spring, summer, autumn and winter.

The cats' home follows the real season outside, going by the computer's
calendar, so the treehouse and the meadow by it dress for spring, summer,
autumn or winter (see SEASON and SOUTH_OF_EQUATOR in config.py). The lands
far away on the adventure stay as they are. Nothing about the season is
saved: it is worked out afresh each time a screen is built.
Plain Python, no graphics.
"""

import datetime

from . import config

# The four seasons, in the order they come round.
SEASONS = ("spring", "summer", "autumn", "winter")

# The months of each season north of the equator. South of the equator it is
# the other way round: summer there is winter here.
_NORTH = {12: "winter", 1: "winter", 2: "winter",
          3: "spring", 4: "spring", 5: "spring",
          6: "summer", 7: "summer", 8: "summer",
          9: "autumn", 10: "autumn", 11: "autumn"}
_OPPOSITE = {"spring": "autumn", "summer": "winter", "autumn": "spring", "winter": "summer"}

# Other ways a grown-up might write a season in config.py.
_ALSO_CALLED = {"fall": "autumn"}


def season_on(day, south=False):
    """The season a date falls in: north of the equator, or `south` of it."""
    season = _NORTH[day.month]
    return _OPPOSITE[season] if south else season


def pinned(setting):
    """The season `setting` names (as SEASON in config.py might), or None if
    it names none: then the calendar decides."""
    if not isinstance(setting, str):
        return None
    word = setting.strip().lower()
    word = _ALSO_CALLED.get(word, word)
    return word if word in SEASONS else None


def season_now(today=None):
    """The season to show just now. That is the one SEASON in config.py keeps
    to, if it names one; otherwise the season of `today` (the computer's
    date, if not given), north or south of the equator as SOUTH_OF_EQUATOR
    says."""
    return pinned(config.SEASON) or season_on(today or datetime.date.today(), bool(config.SOUTH_OF_EQUATOR))


def season_name(season):
    """What a season is called on the screen (see SEASON_NAMES in config.py)."""
    return config.SEASON_NAMES.get(season) or season.capitalize()

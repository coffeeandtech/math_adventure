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
    """Work out the season a date falls in.

    Args:
        day: The date to look up (a datetime.date).
        south: True for south of the equator, where the seasons are the other
            way round.

    Returns:
        One of SEASONS: "spring", "summer", "autumn" or "winter".
    """
    season = _NORTH[day.month]
    return _OPPOSITE[season] if south else season


def pinned(setting):
    """Read the season a grown-up has chosen in config.py, if there is one.

    Big letters and stray spaces do not matter, and "fall" counts as autumn.

    Args:
        setting: What SEASON in config.py is set to. It can be anything at all.

    Returns:
        The season it names, or None if it names none: then the calendar
        decides.
    """
    if not isinstance(setting, str):
        return None
    word = setting.strip().lower()
    word = _ALSO_CALLED.get(word, word)
    return word if word in SEASONS else None


def season_now(today=None):
    """Find the season to show just now.

    That is the one SEASON in config.py keeps to, if it names one. Otherwise it
    goes by the date, north or south of the equator as SOUTH_OF_EQUATOR says.

    Args:
        today: The date to go by. Left out, it is the computer's date.

    Returns:
        One of SEASONS: "spring", "summer", "autumn" or "winter".
    """
    return pinned(config.SEASON) or season_on(today or datetime.date.today(), bool(config.SOUTH_OF_EQUATOR))


def season_name(season):
    """Look up what a season is called on the screen.

    Args:
        season: One of SEASONS.

    Returns:
        The name from SEASON_NAMES in config.py, or the season's own name with a
        capital letter if there is none there.
    """
    return config.SEASON_NAMES.get(season) or season.capitalize()

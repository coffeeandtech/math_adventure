"""Checks on the seasons: which season each day of the year falls in, north
and south of the equator, and keeping to one season with SEASON in
config.py. Needs no screen and no pygame.

Run with:  python3 -m unittest discover -s tests
"""

import datetime
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cat_adventure import config
from cat_adventure.seasons import SEASONS, pinned, season_name, season_now, season_on

# Every month of the year, north of the equator.
NORTH = {1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring", 6: "summer",
         7: "summer", 8: "summer", 9: "autumn", 10: "autumn", 11: "autumn", 12: "winter"}
# And south of it, where the seasons come the other way round.
SOUTH = {1: "summer", 2: "summer", 3: "autumn", 4: "autumn", 5: "autumn", 6: "winter",
         7: "winter", 8: "winter", 9: "spring", 10: "spring", 11: "spring", 12: "summer"}


def calendar(**settings):
    """Leave the season to the calendar, with any settings given here.

    Args:
        **settings: Settings from config.py to use instead, such as
            SEASON="winter".

    Returns:
        Something to use with "with": config.py goes back to normal afterwards.
    """
    settings = dict(dict(SEASON=None, SOUTH_OF_EQUATOR=False), **settings)
    return mock.patch.multiple(config, **settings)


class SeasonTests(unittest.TestCase):
    def test_four_seasons_in_order(self):
        """There are four seasons, starting with spring."""
        self.assertEqual(SEASONS, ("spring", "summer", "autumn", "winter"))

    def test_every_month_north_of_the_equator(self):
        """Every month has the right season north of the equator."""
        for month, season in NORTH.items():
            for day in (1, 15, 28):                     # the whole month long
                self.assertEqual(season_on(datetime.date(2026, month, day)), season, (month, day))

    def test_every_month_south_of_the_equator(self):
        """Every month has the opposite season south of the equator."""
        for month, season in SOUTH.items():
            for day in (1, 15, 28):
                self.assertEqual(season_on(datetime.date(2026, month, day), south=True), season, (month, day))

    def test_the_seasons_turn_at_the_start_of_a_month(self):
        """A new season starts on the first day of its month."""
        for last, first, before, after in (((2, 28), (3, 1), "winter", "spring"), ((5, 31), (6, 1), "spring", "summer"),
                                           ((8, 31), (9, 1), "summer", "autumn"),
                                           ((11, 30), (12, 1), "autumn", "winter")):
            self.assertEqual(season_on(datetime.date(2027, *last)), before)
            self.assertEqual(season_on(datetime.date(2027, *first)), after)
        self.assertEqual(season_on(datetime.date(2028, 2, 29)), "winter")   # a leap day too

    def test_now_follows_the_calendar(self):
        """The season is today's, on the side of the equator that is set."""
        with calendar():
            self.assertEqual(season_now(datetime.date(2026, 4, 10)), "spring")
            self.assertEqual(season_now(datetime.date(2026, 12, 25)), "winter")
            self.assertIn(season_now(), SEASONS)        # today, whatever day it is
        with calendar(SOUTH_OF_EQUATOR=True):
            self.assertEqual(season_now(datetime.date(2026, 4, 10)), "autumn")
            self.assertEqual(season_now(datetime.date(2026, 12, 25)), "summer")

    def test_a_grown_up_can_keep_to_one_season(self):
        """A season set in config.py stays all year, on either side."""
        for season in SEASONS:
            for south in (False, True):
                with calendar(SEASON=season, SOUTH_OF_EQUATOR=south):
                    for month in range(1, 13):
                        self.assertEqual(season_now(datetime.date(2026, month, 1)), season, (season, month))
                    self.assertEqual(season_now(), season)

    def test_how_a_season_may_be_written(self):
        """Capitals, spaces and "fall" are all understood."""
        for setting, season in (("winter", "winter"), ("Winter", "winter"), (" SPRING ", "spring"),
                                ("fall", "autumn"), ("Fall", "autumn"), ("autumn", "autumn")):
            self.assertEqual(pinned(setting), season, setting)
            with calendar(SEASON=setting):
                self.assertEqual(season_now(datetime.date(2026, 7, 1)), season, setting)

    def test_anything_else_and_the_calendar_decides(self):
        """A setting that is no season is ignored, and the calendar decides."""
        for setting in (None, "", "snowy", "summertime", "monsoon", 3, True, ["winter"], ("summer",)):
            self.assertIsNone(pinned(setting), setting)
            with calendar(SEASON=setting):
                self.assertEqual(season_now(datetime.date(2026, 7, 1)), "summer", setting)
                self.assertEqual(season_now(datetime.date(2026, 1, 1)), "winter", setting)

    def test_names_on_the_screen(self):
        """Each season is called by its name in config.py, or a plain one."""
        for season in SEASONS:
            self.assertEqual(season_name(season), config.SEASON_NAMES[season])
        with mock.patch.dict(config.SEASON_NAMES, {"autumn": "Fall"}):
            self.assertEqual(season_name("autumn"), "Fall")
        with mock.patch.object(config, "SEASON_NAMES", {}):     # a name left out: the plain one
            self.assertEqual([season_name(s) for s in SEASONS], ["Spring", "Summer", "Autumn", "Winter"])


if __name__ == "__main__":
    unittest.main()

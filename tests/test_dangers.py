"""Checks on the "Uh-oh!" moments: which lands have one, when it comes, and
the words for each. Needs no screen and no pygame.

Run with:  python3 -m unittest discover -s tests
"""

import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cat_adventure import dangers
from cat_adventure.config import DANGER_PUZZLES, DANGERS, LANDS, QUESTIONS_PER_LAND

KEYS = [land["key"] for land in LANDS]


class DangerTests(unittest.TestCase):
    def test_every_land_has_its_own(self):
        """Every land has its own Uh-oh!, in words that are short and cheerful.
        """
        self.assertEqual(sorted(dangers.BY_LAND), sorted(KEYS))
        lines = set()
        for key, danger in dangers.BY_LAND.items():
            for words in (danger.line, danger.goal, danger.cheer):
                self.assertTrue(words.endswith("!"), words)        # short and cheerful
                self.assertLessEqual(len(words), 24, words)
                self.assertNotIn("danger", words.lower())           # on the screen it is only ever an "Uh-oh!"
            lines.add(danger.line)
        self.assertEqual(len(lines), len(KEYS))

    def test_the_settings(self):
        """The settings in config.py are used, kept to what can work."""
        self.assertEqual(dangers.COUNT, dangers.nearest(DANGERS, 0, len(LANDS)))
        self.assertEqual(dangers.PUZZLES, dangers.nearest(DANGER_PUZZLES, 1))
        self.assertGreaterEqual(dangers.PUZZLES, 1)

    def test_out_of_range_settings_become_the_nearest_that_works(self):
        """A setting that is too big or too small becomes the nearest good one.
        """
        self.assertEqual(dangers.nearest(2, 0, 5), 2)
        self.assertEqual(dangers.nearest(-3, 0, 5), 0)
        self.assertEqual(dangers.nearest(7, 0, 5), 5)
        self.assertEqual(dangers.nearest(2.6, 0, 5), 3)
        self.assertEqual(dangers.nearest(0, 1), 1)
        self.assertEqual(dangers.nearest(40, 1), 40)              # no most puzzles to put one right
        self.assertIs(type(dangers.nearest(2.0, 1)), int)

    def test_picking(self):
        """The right number of lands is picked, each with a place that works."""
        for seed in range(200):
            rng = random.Random(seed)
            count = seed % (len(KEYS) + 1)
            picked = dangers.pick(rng, count)
            self.assertEqual(len(picked), count)
            self.assertEqual(list(picked), [key for key in KEYS if key in picked])   # in the order of the lands
            for after in picked.values():
                self.assertTrue(1 <= after <= QUESTIONS_PER_LAND - 1, picked)       # never first, never after the last
        self.assertEqual(len(dangers.pick(random.Random(1))), dangers.COUNT)

    def test_the_same_seed_picks_the_same(self):
        """The same starting point for chance picks the same moments."""
        self.assertEqual(dangers.pick(random.Random(7), 3), dangers.pick(random.Random(7), 3))

    def test_every_land_and_every_place_comes_up(self):
        """Any land can be picked, and any place in it where one can come."""
        lands, places = set(), set()
        for seed in range(300):
            for key, after in dangers.pick(random.Random(seed), 1, per_land=6).items():
                lands.add(key)
                places.add(after)
        self.assertEqual(lands, set(KEYS))
        self.assertEqual(places, {1, 2, 3, 4, 5})

    def test_too_many_or_too_few(self):
        """Asking for too many gives every land, and for too few gives none."""
        rng = random.Random(3)
        self.assertEqual(dangers.pick(rng, 0), {})
        self.assertEqual(sorted(dangers.pick(rng, 99)), sorted(KEYS))      # every land, and no more
        self.assertEqual(dangers.pick(rng, -2), {})
        self.assertEqual(list(dangers.pick(rng, 2, keys=["woods"])), ["woods"])   # only so many lands to choose from

    def test_no_room_in_a_land_of_one_puzzle(self):
        """There is no Uh-oh! in lands too short to have a middle."""
        for per_land in (0, 1):
            self.assertEqual(dangers.pick(random.Random(0), 5, per_land=per_land), {})
        self.assertEqual(set(dangers.pick(random.Random(0), 5, per_land=2).values()), {1})


if __name__ == "__main__":
    unittest.main()

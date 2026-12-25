"""Checks on saving a game and reading it back. Needs no screen and no pygame.

Run with:  python3 -m unittest discover -s tests
"""

import json
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cat_adventure import dangers
from cat_adventure.config import DEFAULT_KINDS, DIFFICULTIES, LAND_GAMES, LANDS, QUESTIONS_PER_LAND
from cat_adventure.questions import KINDS, QuestionMaker, plan
from cat_adventure.saves import VERSION, SaveFile, stars_earned

KEYS = [land["key"] for land in LANDS]
LAST = QUESTIONS_PER_LAND - 1
# A game saved in the last land, in the middle of its Uh-oh!: one puzzle of
# it solved. (The second land had one too, put right long ago.)
GAME = dict(level="medium", kinds=("+", "-", "<>", "/"), land=len(LANDS) - 1, solved=LAST,
            first_try=1, here=[(3, "+", 4), (9, "-", 9)],
            asked=[(1, "+", 1), (3, "+", 4), (7, "<>", 5), (9, "-", 9), (12, "/", 3)],
            dangers={KEYS[1]: 1, KEYS[-1]: LAST}, fixed=1)
# A game saved by the version before there were Uh-oh! moments, as it was written then.
OLD_GAME = dict(version=VERSION - 1, level="easy", kinds=["+", "-"], land=3, solved=2, first_try=4,
                here=[[7, "-", 2], [5, "-", 5]], asked=[[2, "+", 3], [6, "-", 1], [7, "-", 2], [5, "-", 5]])


class SaveFileTests(unittest.TestCase):
    def setUp(self):
        """Pick a place for the saved game, in a folder that is thrown away."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.path = os.path.join(self.folder, "saved_game.json")
        self.file = SaveFile(self.path)

    def write(self, text):
        """Write the saved game's file by hand, whatever is in it.

        Args:
            text: What to put in the file.
        """
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_what_goes_in_comes_out(self):
        """A game that is saved is read back the same."""
        self.assertIsNone(self.file.load())              # nothing saved yet
        self.assertTrue(self.file.store(GAME))
        self.assertEqual(self.file.load(), GAME)
        newer = dict(GAME, level="easy", kinds=("*",), first_try=0)
        self.assertTrue(self.file.store(newer))          # a newer save takes its place
        self.assertEqual(self.file.load(), newer)
        self.assertEqual(os.listdir(self.folder), ["saved_game.json"])   # and nothing is left lying about

    def test_forgetting(self):
        """A saved game can be forgotten, and its file goes with it."""
        self.file.clear()                                # fine when there is nothing to forget
        self.file.store(GAME)
        self.file.clear()
        self.assertIsNone(self.file.load())
        self.assertEqual(os.listdir(self.folder), [])

    def test_a_damaged_file_is_ignored(self):
        """A file with anything wrong in it counts as no saved game."""
        good = dict(GAME, version=VERSION, kinds=list(GAME["kinds"]), here=[list(s) for s in GAME["here"]],
                    asked=[list(s) for s in GAME["asked"]])
        self.write(json.dumps(good))
        self.assertEqual(self.file.load(), GAME)         # the starting point is a file that works
        for text in ("", "{oops", "[]", "{}", "null", '"medium"'):
            self.write(text)
            self.assertIsNone(self.file.load(), text)
        spoiled = [dict(version=VERSION + 1), dict(version=VERSION - 1), dict(version=0), dict(version=True),
                   dict(version=str(VERSION)),
                   dict(level="impossible"), dict(level=None),
                   dict(kinds=None), dict(kinds=[]), dict(kinds="+-"), dict(kinds=["+", "x"]), dict(kinds=["+", "+"]),
                   dict(kinds=["+", 7]), dict(kinds={"+": 1}),
                   dict(land=-1), dict(land=len(LANDS)), dict(land="2"), dict(land=1.0), dict(land=True),
                   dict(solved=-1), dict(solved=QUESTIONS_PER_LAND), dict(solved=None),
                   dict(first_try=-1), dict(first_try=10 ** 6),
                   dict(here="3+4"), dict(here=[[3, "+"]]), dict(here=[[3, "x", 4]]), dict(here=[["3", "+", 4]]),
                   dict(here=[[3, "+-", 4]]), dict(asked=None), dict(asked=[[1, "+", -1]]), dict(asked=[7]),
                   dict(dangers=None), dict(dangers=[]), dict(dangers=KEYS[-1]), dict(dangers=[[KEYS[-1], LAST]]),
                   dict(dangers={"seaside": 1, KEYS[-1]: LAST}), dict(dangers={KEYS[-1]: 0}),
                   dict(dangers={KEYS[-1]: QUESTIONS_PER_LAND}), dict(dangers={KEYS[-1]: str(LAST)}),
                   dict(dangers={KEYS[-1]: float(LAST)}), dict(dangers={KEYS[-1]: None}),
                   dict(fixed=-1), dict(fixed=dangers.PUZZLES + 1), dict(fixed=None), dict(fixed="1"), dict(fixed=1.0),
                   dict(fixed=True),
                   dict(dangers={KEYS[1]: 1}),                       # puzzles put right an Uh-oh! this land has not got
                   dict(solved=LAST - 1),                            # ...or one that has not come yet
                   dict(first_try=stars_earned(GAME) + 1)]           # more right first time than there are stars
        for change in spoiled:
            self.write(json.dumps(dict(good, **change)))
            self.assertIsNone(self.file.load(), change)
        for missing in good:
            self.write(json.dumps({k: v for k, v in good.items() if k != missing}))
            self.assertIsNone(self.file.load(), f"without {missing}")
        self.write(json.dumps(dict(good, kinds=["/", "+"])))   # in any order is fine: it is put in order
        self.assertEqual(self.file.load()["kinds"], ("+", "/"))

    def test_a_game_saved_by_an_older_version_is_not_offered(self):
        """A game saved by an older version counts as no saved game."""
        self.write(json.dumps(OLD_GAME))
        self.assertIsNone(self.file.load())
        self.write(json.dumps(dict(OLD_GAME, dangers={}, fixed=0)))   # even with everything a game has now
        self.assertIsNone(self.file.load())
        self.write(json.dumps(dict(OLD_GAME, dangers={}, fixed=0, version=VERSION)))
        self.assertEqual(self.file.load()["land"], 3)                  # (which is all it was missing)

    def test_where_the_uh_oh_moments_are_is_remembered(self):
        """A saved game knows where each Uh-oh! is, and how much is put right.
        """
        # Every place a game can be saved in a land with an Uh-oh!, and in one
        # without: before it comes, in the middle of it, and once it is put right.
        after = 1
        for solved in range(QUESTIONS_PER_LAND):
            for fixed in range(dangers.PUZZLES + 1):
                for here in ({}, {KEYS[2]: after}):
                    game = dict(GAME, land=2, solved=solved, fixed=fixed, first_try=0,
                                dangers=dict(here, **{KEYS[0]: 1, KEYS[4]: LAST}))
                    works = fixed == 0 if not here or solved < after else \
                        fixed == dangers.PUZZLES if solved > after else True
                    self.file.store(game)
                    self.assertEqual(self.file.load(), game if works else None, (solved, fixed, here))
        self.write(json.dumps(dict(GAME, version=VERSION, dangers={KEYS[4]: LAST, KEYS[0]: 2, KEYS[2]: 1})))
        self.assertEqual(list(self.file.load()["dangers"]), [KEYS[0], KEYS[2], KEYS[4]])   # put in the lands' order

    def test_stars_earned(self):
        """The stars are added up from how far the game has got."""
        # One for every puzzle of the lands before, every puzzle solved in this
        # one, and every puzzle that put an Uh-oh! right.
        game = dict(GAME, land=3, solved=1, dangers={}, fixed=0)
        self.assertEqual(stars_earned(game), 3 * QUESTIONS_PER_LAND + 1)
        game = dict(game, dangers={KEYS[0]: 1, KEYS[1]: LAST, KEYS[3]: 1, KEYS[4]: 1}, fixed=dangers.PUZZLES - 1)
        self.assertEqual(stars_earned(game), 3 * QUESTIONS_PER_LAND + 1 + 2 * dangers.PUZZLES + dangers.PUZZLES - 1)
        self.assertEqual(stars_earned(dict(GAME, land=0, solved=0, dangers={KEYS[0]: 1}, fixed=0)), 0)
        # A game right first time all the way has as many right first time as stars.
        best = dict(game, first_try=stars_earned(game))
        self.file.store(best)
        self.assertEqual(self.file.load(), best)

    def test_no_path_means_no_saving(self):
        """With nowhere to keep it, a game is not saved."""
        nowhere = SaveFile()
        self.assertFalse(nowhere.store(GAME))
        self.assertIsNone(nowhere.load())
        nowhere.clear()

    def test_a_folder_that_cannot_be_written_is_not_a_disaster(self):
        """A game that cannot be written down is lost without a crash."""
        lost = SaveFile(os.path.join(self.folder, "no", "such", "folder", "saved_game.json"))
        self.assertFalse(lost.store(GAME))               # no crash: the game just carries on
        self.assertIsNone(lost.load())
        lost.clear()

    def test_sums_stay_fresh_and_fair_after_carrying_on(self):
        """Stopping and carrying on brings no repeats and an even mix."""
        # Stop in the middle of every land, save, and carry on with a brand new
        # question maker, as happens when the game is closed and opened again.
        # First with what is ticked to begin with, then with every kind of puzzle.
        for kinds in (DEFAULT_KINDS, KINDS):
            for level, cfg in DIFFICULTIES.items():
                for seed in range(40):
                    rng = random.Random(seed)
                    maker = QuestionMaker(cfg["caps"], plan(kinds, LAND_GAMES), cfg["choices"], rng, LAND_GAMES)
                    stop = 1 + seed % max(1, QUESTIONS_PER_LAND - 1)
                    for land in range(len(LANDS)):
                        sums = []
                        for n in range(QUESTIONS_PER_LAND):
                            if n == stop:
                                self.file.store(dict(level=level, kinds=kinds, land=land, solved=n, first_try=0,
                                                     dangers={}, fixed=0, **maker.memory()))
                                game = self.file.load()
                                maker = QuestionMaker(cfg["caps"], plan(game["kinds"], LAND_GAMES), cfg["choices"],
                                                      rng, LAND_GAMES)
                                maker.remember(game["land"], game["here"], game["asked"])
                            q = maker.make(land)
                            sums.append((q.a, q.op, q.b))
                        where = f"{kinds} {level} land {land}, stopped after {stop}: {sums}"
                        self.assertEqual(len(set(sums)), len(sums), where)            # no repeats
                        easy = [(a, op, b) for a, op, b in sums
                                if (op == "-" and a == b) or (op == "*" and 1 in (a, b)) or (op == "/" and b in (1, a))]
                        self.assertLessEqual(len(easy), 1, where)                     # 3 - 3 or 5 × 1 just the once
                        self.assertLessEqual(sum(a == b and op == "<>" for a, op, b in sums), 1, where)
                        mix = plan(kinds, LAND_GAMES)[land]
                        if len(mix) > 1:                                              # still a fair mix
                            counts = [sum(op == k for _, op, _ in sums) for k in mix]
                            self.assertLessEqual(max(counts) - min(counts), 1, where)


if __name__ == "__main__":
    unittest.main()

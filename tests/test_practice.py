"""Checks on remembering what each player has chosen to practise. Needs no
screen and no pygame.

Run with:  python3 -m unittest discover -s tests
"""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cat_adventure import practice
from cat_adventure.config import DEFAULT_KINDS
from cat_adventure.practice import FILE_NAME, VERSION, Practice, beside, default_kinds, kept_with
from cat_adventure.questions import KINDS, tidy_kinds


class ChoosingTests(unittest.TestCase):
    def test_what_is_ticked_to_begin_with(self):
        """A new player starts with the kinds of puzzle set in config.py."""
        self.assertEqual(default_kinds(), tidy_kinds(DEFAULT_KINDS))
        self.assertTrue(default_kinds())                 # there is always something to practise
        self.assertEqual(Practice().kinds, default_kinds())

    def test_a_setting_left_empty_still_makes_a_game(self):
        """A setting that makes no sense gives adding, so there is a game."""
        for setting in ((), [], None, "+-", ("sums",)):
            with mock.patch.object(practice, "DEFAULT_KINDS", setting):
                self.assertEqual(default_kinds(), ("+",), setting)
                self.assertEqual(Practice().kinds, ("+",), setting)

    def test_choosing(self):
        """A choice is put in order, and choosing nothing changes nothing."""
        p = Practice()
        p.choose(["/", "*", "/"])
        self.assertEqual(p.kinds, ("*", "/"))            # tidied: in order, and each once
        for nothing in ([], (), None, "+", ["x"]):
            self.assertFalse(p.choose(nothing), nothing)  # at least one is needed...
            self.assertEqual(p.kinds, ("*", "/"), nothing)   # ...so nothing changes
        p.choose(KINDS)
        self.assertEqual(p.kinds, KINDS)


class PracticeFileTests(unittest.TestCase):
    def setUp(self):
        """Pick a place for the file, in a folder that is thrown away."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.path = os.path.join(self.folder, FILE_NAME)

    def write(self, text):
        """Write the file by hand, whatever is in it.

        Args:
            text: What to put in the file.
        """
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_it_is_kept_next_to_the_saved_game(self):
        """The choice is kept in the same folder as the saved game."""
        saved_game = os.path.join(self.folder, "saved_game.json")
        self.assertEqual(beside(saved_game), self.path)
        self.assertIsNone(beside(None))
        self.assertEqual(kept_with(saved_game).path, self.path)
        self.assertIsNone(kept_with(None).path)

    def test_what_goes_in_comes_out(self):
        """A choice that is written down is read back the same."""
        p = Practice(self.path)
        self.assertFalse(os.path.exists(self.path))      # nothing to write down yet
        self.assertEqual(p.kinds, default_kinds())
        self.assertTrue(p.choose(["*", "+"]))
        self.assertEqual(Practice(self.path).kinds, ("+", "*"))   # another day
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(json.load(f), dict(version=VERSION, kinds=["+", "*"]))
        self.assertFalse(p.choose([]))                   # not allowed, so the file is left as it was
        self.assertEqual(Practice(self.path).kinds, ("+", "*"))
        self.assertTrue(p.choose(["<>"]))                # a new choice takes the old one's place
        self.assertEqual(Practice(self.path).kinds, ("<>",))
        self.assertEqual(os.listdir(self.folder), [FILE_NAME])   # and nothing is left lying about

    def test_no_path_means_no_saving(self):
        """With nowhere to keep it, a choice lasts for this sitting only."""
        nowhere = Practice()
        self.assertFalse(nowhere.choose(["-"]))
        self.assertEqual(nowhere.kinds, ("-",))          # chosen all the same, for this sitting
        self.assertFalse(nowhere.save())
        self.assertEqual(os.listdir(self.folder), [])

    def test_a_folder_that_cannot_be_written_is_not_a_disaster(self):
        """A choice that cannot be written down still works, with no crash."""
        lost = Practice(os.path.join(self.folder, "no", "such", "folder", FILE_NAME))
        self.assertFalse(lost.choose(["<>"]))            # no crash: the game just carries on
        self.assertEqual(lost.kinds, ("<>",))

    def test_a_damaged_file_is_ignored(self):
        """A damaged file gives the kinds ticked to begin with."""
        good = dict(version=VERSION, kinds=["-", "/"])
        self.write(json.dumps(good))
        self.assertEqual(Practice(self.path).kinds, ("-", "/"))   # the starting point is a file that works
        for text in ("", "{oops", "[]", "{}", "null", '"+"', "7"):
            self.write(text)
            self.assertEqual(Practice(self.path).kinds, default_kinds(), text)
        spoiled = [dict(version=VERSION + 1), dict(version=None), dict(kinds=None), dict(kinds=[]),
                   dict(kinds="+-"), dict(kinds=["plus"]), dict(kinds={"+": 1}), dict(kinds=["+", 7])]
        for change in spoiled:
            self.write(json.dumps(dict(good, **change)))
            self.assertEqual(Practice(self.path).kinds, default_kinds(), change)
        for missing in good:
            self.write(json.dumps({k: v for k, v in good.items() if k != missing}))
            self.assertEqual(Practice(self.path).kinds, default_kinds(), f"without {missing}")

    def test_kinds_the_game_does_not_know_are_dropped(self):
        """Kinds of puzzle the game does not know are left out."""
        self.write(json.dumps(dict(version=VERSION, kinds=["%", "/", "+", "/"])))
        self.assertEqual(Practice(self.path).kinds, ("+", "/"))


if __name__ == "__main__":
    unittest.main()

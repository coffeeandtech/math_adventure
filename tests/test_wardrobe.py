"""Checks on the stars and the cats' clothes. Needs no screen and no pygame.

Run with:  python3 -m unittest discover -s tests
"""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cat_adventure import dangers
from cat_adventure.config import LANDS, PRICES, QUESTIONS_PER_LAND
from cat_adventure.saves import SaveFile
from cat_adventure.wardrobe import CATS, FILE_NAME, ITEMS, SLOTS, VERSION, Wardrobe, beside, kept_with


class ShopTests(unittest.TestCase):
    def test_everything_in_the_shop_has_a_price(self):
        """Everything in the shop has a price, a name and a place to wear it."""
        self.assertEqual(set(PRICES), set(ITEMS))
        for name, price in PRICES.items():
            self.assertTrue(type(price) is int and price >= 0, name)
        for name, (label, slot) in ITEMS.items():
            self.assertTrue(label, name)
            self.assertIn(slot, SLOTS, name)

    def test_the_first_thing_does_not_take_long_to_earn(self):
        """One land's worth of stars is enough to buy something."""
        self.assertLessEqual(min(PRICES.values()), 5)    # five puzzles is one land

    def test_earning_and_spending(self):
        """Stars are earned and spent, and nothing is paid for twice."""
        w = Wardrobe()
        self.assertEqual((w.stars, w.owned), (0, set()))
        self.assertFalse(w.tempting())
        self.assertFalse(w.buy("bow_tie"))               # no stars, no bow tie
        w.earn()
        w.earn(2)
        self.assertEqual(w.stars, 3)
        self.assertEqual(w.short("bow_tie"), 0)
        self.assertEqual(w.short("crown"), PRICES["crown"] - 3)
        self.assertTrue(w.tempting())
        self.assertFalse(w.buy("crown"))                 # too dear: nothing is taken
        self.assertEqual((w.stars, w.owned), (3, set()))
        self.assertTrue(w.buy("bow_tie"))
        self.assertEqual((w.stars, w.owned), (3 - PRICES["bow_tie"], {"bow_tie"}))
        self.assertFalse(w.buy("bow_tie"))               # it is paid for only once
        self.assertEqual(w.stars, 3 - PRICES["bow_tie"])

    def test_nothing_is_tempting_once_everything_is_bought(self):
        """With nothing left to buy, the shop is not tempting."""
        w = Wardrobe()
        w.earn(sum(PRICES.values()) + 9)
        for name in ITEMS:
            self.assertTrue(w.buy(name), name)
        self.assertEqual(w.stars, 9)
        self.assertFalse(w.tempting())

    def test_dressing_the_cats(self):
        """Each cat wears one thing in each place, and only what is bought."""
        w = Wardrobe()
        w.earn(100)
        self.assertFalse(w.put_on("pumpkin", "crown"))   # it has to be bought first
        self.assertEqual(w.wearing("pumpkin"), ())
        for name in ("crown", "party_hat", "scarf", "cape", "sunglasses"):
            w.buy(name)
        self.assertTrue(w.put_on("pumpkin", "crown"))
        self.assertTrue(w.put_on("pumpkin", "scarf"))
        self.assertTrue(w.put_on("pumpkin", "cape"))
        self.assertTrue(w.put_on("pumpkin", "sunglasses"))
        self.assertEqual(w.wearing("pumpkin"), ("cape", "scarf", "sunglasses", "crown"))   # back to front
        self.assertTrue(w.put_on("pumpkin", "party_hat"))                # one hat at a time
        self.assertEqual(w.wearing("pumpkin"), ("cape", "scarf", "sunglasses", "party_hat"))
        self.assertTrue(w.is_on("pumpkin", "party_hat"))
        self.assertFalse(w.is_on("pumpkin", "crown"))
        self.assertEqual(w.wearing("pepper"), ())                        # the other cat is left alone...
        self.assertTrue(w.put_on("pepper", "party_hat"))                 # ...but may wear the same things
        self.assertTrue(w.is_on("pumpkin", "party_hat"))
        w.take_off("pumpkin", "crown")                                   # not on: nothing happens
        self.assertTrue(w.is_on("pumpkin", "party_hat"))
        w.take_off("pumpkin", "party_hat")
        self.assertEqual(w.wearing("pumpkin"), ("cape", "scarf", "sunglasses"))
        self.assertEqual(w.wearing("pepper"), ("party_hat",))

    def test_trying_something_on_changes_nothing(self):
        """Trying something on shows it, but does not buy it or keep it on."""
        w = Wardrobe()
        w.earn(PRICES["bow"])
        w.buy("bow")
        w.put_on("pepper", "bow")
        self.assertEqual(w.wearing("pepper", trying="wings"), ("wings", "bow"))
        self.assertEqual(w.wearing("pepper", trying="crown"), ("crown",))   # in place of the bow
        self.assertEqual(w.wearing("pepper"), ("bow",))
        self.assertEqual((w.stars, w.owned), (0, {"bow"}))


class WardrobeFileTests(unittest.TestCase):
    def setUp(self):
        """Pick a place for the file, in a folder that is thrown away."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.path = os.path.join(self.folder, FILE_NAME)

    def write(self, text):
        """Write the wardrobe's file by hand, whatever is in it.

        Args:
            text: What to put in the file.
        """
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_it_is_kept_next_to_the_saved_game(self):
        """The wardrobe is kept in the same folder as the saved game."""
        self.assertEqual(beside(os.path.join(self.folder, "saved_game.json")), self.path)
        self.assertIsNone(beside(None))

    def test_what_goes_in_comes_out(self):
        """A wardrobe that is written down is read back the same."""
        w = Wardrobe(self.path)
        self.assertFalse(os.path.exists(self.path))      # nothing to write down yet
        w.earn(30)
        for name in ("crown", "bow_tie", "wings"):
            self.assertTrue(w.buy(name), name)
        w.put_on("pumpkin", "crown")
        w.put_on("pepper", "wings")
        w.put_on("pepper", "bow_tie")
        w.put_on("pepper", "crown")
        w.take_off("pepper", "bow_tie")
        again = Wardrobe(self.path)                      # another day
        self.assertEqual(again.stars, 30 - PRICES["crown"] - PRICES["bow_tie"] - PRICES["wings"])
        self.assertEqual(again.owned, {"crown", "bow_tie", "wings"})
        self.assertEqual(again.wearing("pumpkin"), ("crown",))
        self.assertEqual(again.wearing("pepper"), ("wings", "crown"))
        self.assertEqual(os.listdir(self.folder), [FILE_NAME])   # and nothing is left lying about

    def test_stars_to_begin_with(self):
        """Stars to begin with count only until there is a file."""
        # A game saved before there was a shop brings the stars it had earned...
        w = Wardrobe(self.path, first_stars=11)
        self.assertEqual(w.stars, 11)
        w.buy("bow_tie")
        # ...but only the first time: after that the file is what counts.
        self.assertEqual(Wardrobe(self.path, first_stars=11).stars, 11 - PRICES["bow_tie"])

    def test_the_stars_a_saved_game_had_earned(self):
        """A new wardrobe starts with the stars the saved game had earned."""
        # Every puzzle solved, the ones that put an Uh-oh! right as well: here,
        # two lands done (the first with an Uh-oh!), two puzzles solved in the
        # third, and one puzzle of its Uh-oh!.
        saved = os.path.join(self.folder, "saved_game.json")
        keys = [land["key"] for land in LANDS]
        SaveFile(saved).store(dict(level="easy", kinds=("+",), land=2, solved=2, first_try=0, here=[], asked=[],
                                   dangers={keys[0]: 1, keys[2]: 2}, fixed=1))
        self.assertEqual(kept_with(saved).stars, 2 * QUESTIONS_PER_LAND + 2 + dangers.PUZZLES + 1)
        self.assertEqual(kept_with(os.path.join(self.folder, "nothing_saved.json")).stars, 0)

    def test_no_path_means_no_saving(self):
        """With nowhere to keep it, the wardrobe lasts for one sitting."""
        nowhere = Wardrobe()
        nowhere.earn(5)
        self.assertFalse(nowhere.save())
        self.assertTrue(nowhere.buy("bow_tie"))          # everything still works, for this sitting
        self.assertEqual(os.listdir(self.folder), [])

    def test_a_folder_that_cannot_be_written_is_not_a_disaster(self):
        """A wardrobe that cannot be written down still works."""
        lost = Wardrobe(os.path.join(self.folder, "no", "such", "folder", FILE_NAME))
        lost.earn(5)                                     # no crash: the game just carries on
        self.assertFalse(lost.save())
        self.assertTrue(lost.buy("bow_tie"))
        self.assertTrue(lost.put_on("pumpkin", "bow_tie"))

    def test_a_damaged_file_is_ignored(self):
        """A file with anything wrong in it gives an empty wardrobe."""
        good = dict(version=VERSION, stars=7, owned=["crown", "scarf"],
                    worn=dict(pumpkin=["scarf", "crown"], pepper=[]))
        self.write(json.dumps(good))
        w = Wardrobe(self.path)                          # the starting point is a file that works
        self.assertEqual((w.stars, w.owned), (7, {"crown", "scarf"}))
        self.assertEqual(w.wearing("pumpkin"), ("scarf", "crown"))
        for text in ("", "{oops", "[]", "{}", "null", '"crown"'):
            self.write(text)
            w = Wardrobe(self.path)
            self.assertEqual((w.stars, w.owned, w.worn), (0, set(), {cat: {} for cat in CATS}), text)
        spoiled = [dict(version=VERSION + 1), dict(stars=-1), dict(stars="7"), dict(stars=2.5), dict(stars=True),
                   dict(stars=None), dict(owned="crown"), dict(owned=None), dict(owned={"crown": 1}),
                   dict(worn=None), dict(worn=[]), dict(worn=dict(pumpkin=["crown"])),
                   dict(worn=dict(pumpkin="crown", pepper=[])), dict(worn=dict(pumpkin=None, pepper=[]))]
        for change in spoiled:
            self.write(json.dumps(dict(good, **change)))
            w = Wardrobe(self.path)
            self.assertEqual((w.stars, w.owned, w.worn), (0, set(), {cat: {} for cat in CATS}), change)
        for missing in good:
            self.write(json.dumps({k: v for k, v in good.items() if k != missing}))
            self.assertEqual(Wardrobe(self.path).stars, 0, f"without {missing}")

    def test_things_the_shop_no_longer_sells_are_dropped(self):
        """Clothes the shop does not know, or were never bought, are left out.
        """
        self.write(json.dumps(dict(
            version=VERSION, stars=4, owned=["crown", "jetpack", 7, ["bow"]],
            worn=dict(pumpkin=["jetpack", "crown", None], pepper=["scarf", "party_hat"]))))
        w = Wardrobe(self.path)
        self.assertEqual((w.stars, w.owned), (4, {"crown"}))
        self.assertEqual(w.wearing("pumpkin"), ("crown",))
        self.assertEqual(w.wearing("pepper"), ())        # it cannot wear what was never bought

    def test_two_hats_in_the_file_come_back_as_one(self):
        """A file with two hats on one cat gives just one of them."""
        self.write(json.dumps(dict(version=VERSION, stars=0, owned=["crown", "bow"],
                                   worn=dict(pumpkin=["crown", "bow"], pepper=[]))))
        self.assertEqual(len(Wardrobe(self.path).wearing("pumpkin")), 1)


if __name__ == "__main__":
    unittest.main()

"""Checks on the cats' treehouse and the things stars buy for it. Needs no
screen and no pygame.

Run with:  python3 -m unittest discover -s tests
"""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cat_adventure import wardrobe
from cat_adventure.config import PRICES, TREEHOUSE_PRICES
from cat_adventure.treehouse import FILE_NAME, SPOTS, THINGS, VERSION, Treehouse, beside, in_spot, kept_with
from cat_adventure.wardrobe import Wardrobe


def purse(stars):
    """Make a wardrobe with some stars in it to spend.

    Args:
        stars: How many stars.

    Returns:
        The wardrobe, which is not saved anywhere.
    """
    w = Wardrobe()
    w.earn(stars)
    return w


class TreehouseTests(unittest.TestCase):
    def test_everything_has_a_price_and_a_spot(self):
        """Everything for sale has a price, a name and a spot to go in."""
        self.assertEqual(set(TREEHOUSE_PRICES), set(THINGS))
        for key, price in TREEHOUSE_PRICES.items():
            self.assertTrue(type(price) is int and price >= 0, key)
        for key, (name, spot) in THINGS.items():
            self.assertTrue(name, key)
            self.assertIn(spot, SPOTS, key)
        for spot, (name, prompt) in SPOTS.items():
            self.assertTrue(name and prompt, spot)
            self.assertEqual(len(in_spot(spot)), 4, spot)                # four to choose from in every spot
            prices = [TREEHOUSE_PRICES[key] for key in in_spot(spot)]
            self.assertEqual(prices, sorted(prices), spot)               # cheapest first

    def test_something_cheap_to_start_with(self):
        """There is something to buy after a few puzzles."""
        self.assertLessEqual(min(TREEHOUSE_PRICES.values()), 3)

    def test_one_purse_of_stars_for_clothes_and_the_treehouse(self):
        """Clothes and treehouse things are paid for with the same stars."""
        w = purse(10)
        house = Treehouse(purse=w)
        self.assertTrue(w.buy("bow"))                    # stars spent on a bow...
        self.assertEqual(w.stars, 10 - PRICES["bow"])
        self.assertEqual(house.short("royal_bed"), TREEHOUSE_PRICES["royal_bed"] - w.stars)   # ...are gone for the treehouse
        self.assertTrue(house.buy("basket"))             # and stars spent on a basket...
        self.assertEqual(w.stars, 10 - PRICES["bow"] - TREEHOUSE_PRICES["basket"])
        self.assertEqual(w.short("crown"), PRICES["crown"] - w.stars)    # ...are gone for the clothes
        self.assertEqual(w.owned, {"bow"})               # each keeps its own things
        self.assertEqual(house.owned, {"basket"})

    def test_too_dear_or_bought_already_takes_nothing(self):
        """No stars go if a thing is too dear or has been bought already."""
        w = purse(5)
        house = Treehouse(purse=w)
        self.assertFalse(house.buy("slide"))             # too dear: nothing is taken
        self.assertEqual((w.stars, house.owned, house.placed), (5, set(), {}))
        self.assertTrue(house.buy("cushion"))
        self.assertEqual(w.stars, 5 - TREEHOUSE_PRICES["cushion"])
        self.assertFalse(house.buy("cushion"))           # it is paid for only once
        self.assertEqual(w.stars, 5 - TREEHOUSE_PRICES["cushion"])
        self.assertFalse(Treehouse().buy("cushion"))     # no purse, no stars
        self.assertFalse(w.spend(w.stars + 1))           # the purse never goes below nothing
        self.assertEqual(w.stars, 5 - TREEHOUSE_PRICES["cushion"])

    def test_buying_puts_it_in_its_spot(self):
        """A thing that is bought goes straight into its spot."""
        house = Treehouse(purse=purse(100))
        self.assertEqual(house.things(), ())
        house.buy("paw_rug")
        house.buy("starry")
        house.buy("slide")
        self.assertEqual(house.things(), ("starry", "paw_rug", "slide"))   # back to front
        self.assertTrue(house.is_in("paw_rug"))
        self.assertEqual(house.placed, {"walls": "starry", "rug": "paw_rug", "outside": "slide"})

    def test_one_thing_in_each_spot(self):
        """Something new takes the old one's place, which can come back free."""
        house = Treehouse(purse=purse(100))
        self.assertFalse(house.put_in("hammock"))        # it has to be bought first
        self.assertEqual(house.placed, {})
        house.buy("hammock")
        house.buy("cushion")                             # in place of the hammock
        self.assertEqual(house.things(), ("cushion",))
        self.assertFalse(house.is_in("hammock"))
        self.assertTrue(house.put_in("hammock"))         # and back again: no paying twice
        self.assertEqual(house.things(), ("hammock",))
        house.take_out("cushion")                        # not in: nothing happens
        self.assertEqual(house.things(), ("hammock",))
        house.take_out("hammock")
        self.assertEqual((house.things(), house.owned), ((), {"hammock", "cushion"}))

    def test_trying_something_changes_nothing(self):
        """Trying something shows it, but does not buy it or put it in."""
        house = Treehouse(purse=purse(TREEHOUSE_PRICES["lantern"]))
        house.buy("lantern")
        house.buy("round_rug")                           # (too dear)
        self.assertEqual(house.things(trying="disco_ball"), ("disco_ball",))   # in place of the lantern
        self.assertEqual(house.things(trying="fish_rug"), ("lantern", "fish_rug"))
        self.assertEqual(house.things(), ("lantern",))
        self.assertEqual((house.purse.stars, house.owned), (0, {"lantern"}))

    def test_tempting(self):
        """It is tempting only if there is something new to afford."""
        w = Wardrobe()
        house = Treehouse(purse=w)
        self.assertFalse(house.tempting())               # no stars
        w.earn(min(TREEHOUSE_PRICES.values()))
        self.assertTrue(house.tempting())
        w.earn(sum(TREEHOUSE_PRICES.values()))
        for key in THINGS:
            self.assertTrue(house.buy(key), key)
        self.assertEqual(w.stars, min(TREEHOUSE_PRICES.values()))
        self.assertFalse(house.tempting())               # everything is bought


class TreehouseFileTests(unittest.TestCase):
    def setUp(self):
        """Pick a place for the file, in a folder that is thrown away."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.path = os.path.join(self.folder, FILE_NAME)
        self.save_path = os.path.join(self.folder, "saved_game.json")

    def write(self, text):
        """Write the treehouse's file by hand, whatever is in it.

        Args:
            text: What to put in the file.
        """
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_it_is_kept_next_to_the_saved_game(self):
        """The treehouse is kept in the same folder as the saved game."""
        self.assertEqual(beside(self.save_path), self.path)
        self.assertIsNone(beside(None))

    def test_what_goes_in_comes_out(self):
        """A treehouse that is written down is read back the same."""
        w = wardrobe.kept_with(self.save_path)
        w.earn(30)
        house = kept_with(self.save_path, w)
        self.assertFalse(os.path.exists(self.path))      # nothing to write down yet
        for key in ("hearts", "hammock", "cushion", "telescope"):
            self.assertTrue(house.buy(key), key)
        house.take_out("telescope")
        w2 = wardrobe.kept_with(self.save_path)           # another day
        again = kept_with(self.save_path, w2)
        self.assertEqual(again.owned, {"hearts", "hammock", "cushion", "telescope"})
        self.assertEqual(again.things(), ("hearts", "cushion"))
        left = 30 - sum(TREEHOUSE_PRICES[k] for k in ("hearts", "hammock", "cushion", "telescope"))
        self.assertEqual(w2.stars, left)                 # the stars spent were written down too
        self.assertEqual(sorted(os.listdir(self.folder)), sorted([FILE_NAME, wardrobe.FILE_NAME]))
        self.assertTrue(again.put_in("telescope"))       # and it all still works
        self.assertEqual(kept_with(self.save_path, w2).things(), ("hearts", "cushion", "telescope"))

    def test_no_path_means_no_saving(self):
        """With nowhere to keep it, the treehouse lasts for one sitting."""
        nowhere = Treehouse(purse=purse(5))
        self.assertFalse(nowhere.save())
        self.assertTrue(nowhere.buy("cushion"))          # everything still works, for this sitting
        self.assertEqual(nowhere.things(), ("cushion",))
        self.assertEqual(os.listdir(self.folder), [])

    def test_a_folder_that_cannot_be_written_is_not_a_disaster(self):
        """A treehouse that cannot be written down still works."""
        lost = Treehouse(os.path.join(self.folder, "no", "such", "folder", FILE_NAME), purse(5))
        self.assertTrue(lost.buy("cushion"))             # no crash: the game just carries on
        self.assertFalse(lost.save())
        self.assertEqual(lost.things(), ("cushion",))

    def test_a_damaged_file_is_ignored(self):
        """A file with anything wrong in it gives an empty treehouse."""
        good = dict(version=VERSION, owned=["dots", "basket"], placed=["dots", "basket"])
        self.write(json.dumps(good))
        house = Treehouse(self.path)                     # the starting point is a file that works
        self.assertEqual((house.owned, house.things()), ({"dots", "basket"}, ("dots", "basket")))
        for text in ("", "{oops", "[]", "{}", "null", '"dots"'):
            self.write(text)
            house = Treehouse(self.path)
            self.assertEqual((house.owned, house.placed), (set(), {}), text)
        spoiled = [dict(version=VERSION + 1), dict(version="1"), dict(owned="dots"), dict(owned=None),
                   dict(owned={"dots": 1}), dict(placed=None), dict(placed="dots"), dict(placed={"walls": "dots"})]
        for change in spoiled:
            self.write(json.dumps(dict(good, **change)))
            house = Treehouse(self.path)
            self.assertEqual((house.owned, house.placed), (set(), {}), change)
        for missing in good:
            self.write(json.dumps({k: v for k, v in good.items() if k != missing}))
            self.assertEqual(Treehouse(self.path).owned, set(), f"without {missing}")

    def test_things_no_longer_for_sale_are_dropped(self):
        """Things the game does not know, or were never bought, are left out."""
        self.write(json.dumps(dict(version=VERSION, owned=["dots", "trampoline", 7, ["basket"], "slide"],
                                   placed=["trampoline", "dots", None, "hammock", "slide"])))
        house = Treehouse(self.path)
        self.assertEqual(house.owned, {"dots", "slide"})
        self.assertEqual(house.things(), ("dots", "slide"))   # nothing goes in a spot that was never bought

    def test_two_things_in_one_spot_come_back_as_one(self):
        """A file with two things in one spot gives just one of them."""
        self.write(json.dumps(dict(version=VERSION, owned=["swing", "slide"], placed=["swing", "slide"])))
        self.assertEqual(len(Treehouse(self.path).things()), 1)


if __name__ == "__main__":
    unittest.main()

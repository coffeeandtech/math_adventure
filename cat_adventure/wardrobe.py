"""The cats' wardrobe, and the stars that pay for it.

Every puzzle solved earns a star. Stars are spent in the dressing-up shop
(and on the treehouse, see treehouse.py: the stars for both are kept here),
and whatever they buy is kept for good: unlike a saved game, the wardrobe is
not forgotten when an adventure ends. It lives in a small text file next to
the saved game, so every player has a wardrobe of their own (see players.py).
Plain Python, no graphics.
"""

import os

from .config import PRICES
from .saves import SaveFile, read_json, stars_earned, whole, write_json

VERSION = 1
FILE_NAME = "wardrobe.json"
CATS = ("pumpkin", "pepper")

# A cat wears one thing in each of these places at a time. This is also the
# order they are drawn in, from the back to the front.
SLOTS = ("back", "neck", "glasses", "hat")

# Everything in the shop, in the order it is shown: (name, where it is worn).
ITEMS = {
    "party_hat": ("Party hat", "hat"),
    "bow": ("Bow", "hat"),
    "top_hat": ("Top hat", "hat"),
    "crown": ("Crown", "hat"),
    "round_glasses": ("Glasses", "glasses"),
    "sunglasses": ("Sunglasses", "glasses"),
    "heart_glasses": ("Heart glasses", "glasses"),
    "star_glasses": ("Star glasses", "glasses"),
    "bow_tie": ("Bow tie", "neck"),
    "scarf": ("Scarf", "neck"),
    "garland": ("Flower garland", "neck"),
    "medal": ("Medal", "neck"),
    "balloon": ("Balloon", "back"),
    "cape": ("Cape", "back"),
    "wings": ("Fairy wings", "back"),
    "cloak": ("Royal cloak", "back"),
}


def beside(save_path):
    """Where the wardrobe is kept: next to the saved game."""
    return os.path.join(os.path.dirname(save_path), FILE_NAME) if save_path else None


def kept_with(save_path):
    """The wardrobe that goes with a saved game. A game saved before there
    was a shop starts it off with the stars it had earned so far."""
    game = SaveFile(save_path).load()
    return Wardrobe(beside(save_path), first_stars=stars_earned(game) if game else 0)


class Wardrobe:
    """The stars waiting to be spent, the clothes bought so far, and what
    each cat has on. Every change is written down straight away. Given no
    path, nothing is ever read or written.

    `first_stars` is how many stars to begin with when nothing has been
    written down yet.
    """

    def __init__(self, path=None, first_stars=0):
        self.path = path
        self.stars = first_stars
        self.owned = set()
        self.worn = {cat: {} for cat in CATS}   # for each cat: {slot: item}
        self._load()

    # ---- stars
    def price(self, key):
        return PRICES[key]

    def short(self, key):
        """How many more stars it would take to buy this (0 if there are enough)."""
        return max(0, self.price(key) - self.stars)

    def tempting(self):
        """Is there anything left in the shop that the stars would pay for?"""
        return any(key not in self.owned and not self.short(key) for key in ITEMS)

    def earn(self, stars=1):
        self.stars += stars
        self.save()

    def spend(self, stars):
        """Pay out some stars, for clothes or for the treehouse (the stars
        are kept here for both). Returns False, and takes none, if there are
        too few of them."""
        if stars > self.stars:
            return False
        self.stars -= stars
        self.save()
        return True

    def buy(self, key):
        """Pay for something. Returns False, and takes no stars, if there are
        too few of them or the thing has been bought already."""
        if key in self.owned or not self.spend(self.price(key)):
            return False
        self.owned.add(key)
        self.save()
        return True

    # ---- clothes (once bought, a thing can be worn by both cats at once)
    def wearing(self, cat, trying=None):
        """What a cat has on, in the order it is drawn. `trying` is something
        it is trying on in the shop, in place of whatever was there."""
        on = dict(self.worn[cat])
        if trying is not None:
            on[ITEMS[trying][1]] = trying
        return tuple(on[slot] for slot in SLOTS if slot in on)

    def is_on(self, cat, key):
        return self.worn[cat].get(ITEMS[key][1]) == key

    def put_on(self, cat, key):
        """Dress a cat in something that has been bought. It takes the place
        of anything worn in the same spot."""
        if key not in self.owned:
            return False
        self.worn[cat][ITEMS[key][1]] = key
        self.save()
        return True

    def take_off(self, cat, key):
        if self.is_on(cat, key):
            del self.worn[cat][ITEMS[key][1]]
            self.save()

    # ---- remembering
    def save(self):
        """Write everything down. Returns False if that was not possible, and
        the game simply carries on."""
        if not self.path:
            return False
        return write_json(self.path, dict(version=VERSION, stars=self.stars, owned=sorted(self.owned),
                                          worn={cat: list(self.wearing(cat)) for cat in CATS}))

    def _load(self):
        """Read the file back, if there is one that can be used. Anything in
        it that the shop no longer sells is quietly dropped."""
        data = read_json(self.path) if self.path else None
        try:
            if data["version"] != VERSION or not whole(data["stars"], 0, 10 ** 6):
                return
            owned = set(self._known(data["owned"]))
            worn = {cat: {ITEMS[key][1]: key for key in self._known(data["worn"][cat]) if key in owned}
                    for cat in CATS}
        except (KeyError, TypeError, ValueError):
            return
        self.stars, self.owned, self.worn = data["stars"], owned, worn

    @staticmethod
    def _known(keys):
        if not isinstance(keys, list):
            raise ValueError("not a list of clothes")
        return [key for key in keys if isinstance(key, str) and key in ITEMS]

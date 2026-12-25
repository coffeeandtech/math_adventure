"""The cats' treehouse, and the things stars buy for it.

Stars buy clothes in the dressing-up shop, and they buy things for the
treehouse too. There is just the one pile of stars for both, and it is kept
in the wardrobe (see wardrobe.py). Whatever the treehouse gets is kept for
good, like the clothes. It lives in a small text file next to the saved
game, so every player has a treehouse of their own (see players.py).
Plain Python, no graphics.
"""

import os

from .config import TREEHOUSE_PRICES
from .saves import read_json, write_json
from .wardrobe import Wardrobe

VERSION = 1
FILE_NAME = "treehouse.json"

# The places in the treehouse that can each hold one thing. This is also the
# order they are drawn in, from the back to the front.
#   spot: (its name, what the tray says before anything in it is tapped)
SPOTS = {
    "walls": ("Wallpaper", "Pick some wallpaper!"),
    "picture": ("Picture", "Pick a picture for the wall!"),
    "light": ("Light", "Pick a light!"),
    "bed": ("Bed", "Pick a bed for the cats!"),
    "rug": ("Rug", "Pick a rug!"),
    "toy": ("Toy", "Pick a toy!"),
    "bowls": ("Bowls", "Pick bowls for food and water!"),
    "outside": ("Outside", "Pick something for outside!"),
}

# Everything there is for the treehouse, in the order the tray shows it,
# cheapest first: (name, the spot it goes in).
THINGS = {
    "stripes": ("Sunny stripes", "walls"),
    "dots": ("Polka dots", "walls"),
    "hearts": ("Hearts", "walls"),
    "starry": ("Starry sky", "walls"),
    "fish_picture": ("Fish picture", "picture"),
    "rainbow_picture": ("Rainbow", "picture"),
    "yarn_picture": ("Golden yarn ball", "picture"),
    "cats_picture": ("Cat portrait", "picture"),
    "lantern": ("Lantern", "light"),
    "fairy_lights": ("Fairy lights", "light"),
    "paper_moon": ("Paper moon", "light"),
    "disco_ball": ("Disco ball", "light"),
    "cushion": ("Cushion", "bed"),
    "basket": ("Basket", "bed"),
    "hammock": ("Hammock", "bed"),
    "royal_bed": ("Royal bed", "bed"),
    "round_rug": ("Round rug", "rug"),
    "fish_rug": ("Fish rug", "rug"),
    "rainbow_rug": ("Rainbow rug", "rug"),
    "paw_rug": ("Paw rug", "rug"),
    "yarn_basket": ("Yarn basket", "toy"),
    "scratching_post": ("Scratching post", "toy"),
    "fish_tank": ("Fish tank", "toy"),
    "cat_tower": ("Cat tower", "toy"),
    "swing": ("Swing", "outside"),
    "bird_house": ("Bird house", "outside"),
    "telescope": ("Telescope", "outside"),
    "slide": ("Slide", "outside"),
    "plain_bowls": ("Plain bowls", "bowls"),
    "fish_bowls": ("Fish bowls", "bowls"),
    "paw_bowls": ("Paw bowls", "bowls"),
    "golden_bowls": ("Golden bowls", "bowls"),
}


def in_spot(spot):
    """The things that go in one spot, in the order the tray shows them."""
    return [key for key, (_, where) in THINGS.items() if where == spot]


def beside(save_path):
    """Where the treehouse is kept: next to the saved game."""
    return os.path.join(os.path.dirname(save_path), FILE_NAME) if save_path else None


def kept_with(save_path, purse):
    """The treehouse that goes with a saved game. It is paid for with the
    stars in `purse`, the wardrobe that goes with the same game."""
    return Treehouse(beside(save_path), purse)


class Treehouse:
    """What has been bought for the treehouse, and what is in each spot.
    Every change is written down straight away. Given no path, nothing is
    ever read or written.

    `purse` is the wardrobe, which keeps the stars that pay for things.
    Without one there are no stars to spend.
    """

    def __init__(self, path=None, purse=None):
        self.path = path
        self.purse = purse if purse is not None else Wardrobe()
        self.owned = set()
        self.placed = {}    # {spot: thing}, one thing in a spot at most
        self._load()

    # ---- stars
    def price(self, key):
        return TREEHOUSE_PRICES[key]

    def short(self, key):
        """How many more stars it would take to buy this (0 if there are enough)."""
        return max(0, self.price(key) - self.purse.stars)

    def tempting(self):
        """Is there anything left for the treehouse that the stars would pay for?"""
        return any(key not in self.owned and not self.short(key) for key in THINGS)

    def buy(self, key):
        """Pay for something, and put it in its spot. Returns False, and
        takes no stars, if there are too few of them or the thing has been
        bought already."""
        if key in self.owned or not self.purse.spend(self.price(key)):
            return False
        self.owned.add(key)
        self.placed[THINGS[key][1]] = key
        self.save()
        return True

    # ---- the spots (once bought, a thing can go in and out as often as you like)
    def things(self, trying=None):
        """What is in the treehouse, in the order it is drawn. `trying` is
        something being tried in its spot, in place of whatever was there."""
        placed = dict(self.placed)
        if trying is not None:
            placed[THINGS[trying][1]] = trying
        return tuple(placed[spot] for spot in SPOTS if spot in placed)

    def is_in(self, key):
        return self.placed.get(THINGS[key][1]) == key

    def put_in(self, key):
        """Put something that has been bought in its spot. It takes the place
        of whatever was there."""
        if key not in self.owned:
            return False
        self.placed[THINGS[key][1]] = key
        self.save()
        return True

    def take_out(self, key):
        if self.is_in(key):
            del self.placed[THINGS[key][1]]
            self.save()

    # ---- remembering
    def save(self):
        """Write everything down. Returns False if that was not possible, and
        the game simply carries on. (The stars are written down by the wardrobe.)"""
        if not self.path:
            return False
        return write_json(self.path, dict(version=VERSION, owned=sorted(self.owned), placed=list(self.things())))

    def _load(self):
        """Read the file back, if there is one that can be used. Anything in
        it that is no longer for sale is quietly dropped, and so is anything
        in a spot that was never bought."""
        data = read_json(self.path) if self.path else None
        try:
            if data["version"] != VERSION:
                return
            owned = set(self._known(data["owned"]))
            placed = {THINGS[key][1]: key for key in self._known(data["placed"]) if key in owned}
        except (KeyError, TypeError, ValueError):
            return
        self.owned, self.placed = owned, placed

    @staticmethod
    def _known(keys):
        if not isinstance(keys, list):
            raise ValueError("not a list of things")
        return [key for key in keys if isinstance(key, str) and key in THINGS]

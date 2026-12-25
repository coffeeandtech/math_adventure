"""Remembers a game in progress, so it can be carried on another day.

There is nothing to press: the game saves itself after every right answer.
Each player has one game remembered at a time, in a small text file in that
player's folder (see players.py). Delete that file to forget the saved game.
Plain Python, no graphics.
"""

import json
import os

from . import dangers
from .config import DIFFICULTIES, LANDS, QUESTIONS_PER_LAND
from .questions import KINDS, tidy_kinds

VERSION = 3   # a game saved by an older version of the game is not offered
# Where the one saved game was kept before there were players. A game still
# found here is handed to the first player (see Players.adopt).
DEFAULT_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "saved_game.json")


def whole(n, low, high):
    """Check that something is a whole number in a range.

    True and False do not count as numbers here.

    Args:
        n: The thing to check. It can be anything at all.
        low: The smallest number allowed.
        high: The biggest number allowed.

    Returns:
        True if it is a whole number from `low` to `high`, otherwise False.
    """
    return type(n) is int and low <= n <= high


def read_json(path):
    """Read a file back.

    Args:
        path: Where the file is.

    Returns:
        What is written in the file, or None if it is missing or damaged.
    """
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_json(path, data):
    """Write a file safely.

    It is written under another name first and then swapped in, so a power cut
    cannot leave half a file. If it cannot be written (a read-only folder, a
    full disk...), the game simply carries on.

    Args:
        path: Where the file is.
        data: What to write: anything JSON can hold.

    Returns:
        True if the file was written, or False if that was not possible.
    """
    scratch = path + ".tmp"   # written first, then swapped in, so a
    try:                      # power cut cannot leave half a file
        with open(scratch, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(scratch, path)
        return True
    except OSError:
        return False


def _sums(rows):
    """Read back a list of sums from a saved game.

    Args:
        rows: A list of sums such as [3, "+", 4] or [7, "<>", 5].

    Returns:
        The same sums, each as a tuple.

    Raises:
        ValueError: If it is not a list, or anything in it is not a sum.
    """
    if not isinstance(rows, list):
        raise ValueError("not a list of sums")
    for row in rows:
        if not (isinstance(row, list) and len(row) == 3 and whole(row[0], 0, 10 ** 6)
                and row[1] in KINDS and whole(row[2], 0, 10 ** 6)):
            raise ValueError(f"not a sum: {row!r}")
    return [tuple(row) for row in rows]


def _kinds(game):
    """Read back the kinds of puzzle a saved game asks.

    Args:
        game: A saved game, as a dictionary.

    Returns:
        The kinds, such as ("+", "-"), as a tuple.

    Raises:
        ValueError: If they are not a list of kinds the game knows, with each
            there only once.
    """
    kinds = game["kinds"]
    tidy = tidy_kinds(kinds)
    if not (isinstance(kinds, list) and tidy and len(tidy) == len(kinds)):
        raise ValueError(f"not a list of kinds of puzzle: {kinds!r}")
    return tidy


def _dangers(found):
    """Read back which lands have an Uh-oh! in a saved game, and when.

    Args:
        found: What the saved game says: {land key: how many of the land's
            puzzles are solved when it comes} (see dangers.py).

    Returns:
        The same dictionary, in the order of the lands.

    Raises:
        ValueError: If it is not a dictionary, or names a land or a moment that
            cannot be.
    """
    keys = [land["key"] for land in LANDS]
    if not isinstance(found, dict):
        raise ValueError(f"not a list of Uh-oh! moments: {found!r}")
    for key, after in found.items():
        if key not in keys or key not in dangers.BY_LAND or not whole(after, 1, QUESTIONS_PER_LAND - 1):
            raise ValueError(f"not an Uh-oh! moment: {key!r}: {after!r}")
    return {key: found[key] for key in keys if key in found}


def stars_earned(game):
    """Count the stars a saved game has earned so far.

    There is one for every puzzle solved, the puzzles that put an Uh-oh! right
    included. (Every land before this one had its Uh-oh! put right, if it had
    one: there is no getting past it otherwise.)

    Args:
        game: A saved game, as a dictionary.

    Returns:
        How many stars that is.
    """
    keys = [land["key"] for land in LANDS]
    before = sum(1 for key in game["dangers"] if keys.index(key) < game["land"])
    return game["land"] * QUESTIONS_PER_LAND + game["solved"] + before * dangers.PUZZLES + game["fixed"]


def check(game):
    """Look over a saved game read from the file, and tidy it up.

    Besides how far the game has got, a saved game remembers which lands have an
    Uh-oh! (`dangers`, see dangers.py), and how many puzzles have been solved to
    put this land's right (`fixed`): none until it comes, and all of them once
    it is put right.

    Args:
        game: What was read from the file. It can be anything at all, even None.

    Returns:
        The saved game, tidied up, or None if it cannot be used: a damaged file,
        one saved by an older version of the game, or one that no longer fits
        the settings in config.py.
    """
    try:
        if not whole(game["version"], VERSION, VERSION) or game["level"] not in DIFFICULTIES:
            return None
        land, solved, fixed = game["land"], game["solved"], game["fixed"]
        if not (whole(land, 0, len(LANDS) - 1) and whole(solved, 0, QUESTIONS_PER_LAND - 1)):
            return None
        found = _dangers(game["dangers"])
        after = found.get(LANDS[land]["key"])     # when this land's Uh-oh! comes, if it has one
        least = dangers.PUZZLES if after is not None and solved > after else 0
        most = dangers.PUZZLES if after is not None and solved >= after else 0
        if not whole(fixed, least, most):
            return None
        tidy = dict(level=game["level"], kinds=_kinds(game), land=land, solved=solved, first_try=game["first_try"],
                    here=_sums(game["here"]), asked=_sums(game["asked"]), dangers=found, fixed=fixed)
        if not whole(tidy["first_try"], 0, stars_earned(tidy)):
            return None
        return tidy
    except (KeyError, TypeError, ValueError):
        return None


class SaveFile:
    """One player's saved game. Given no path, it never reads or writes anything."""

    def __init__(self, path=None):
        """Remember where the saved game is kept.

        Args:
            path: The file it is kept in. With None, nothing is ever read or
                written.
        """
        self.path = path

    def load(self):
        """Fetch the saved game.

        Returns:
            The saved game, or None if there is none that can be used.
        """
        return check(read_json(self.path)) if self.path else None

    def store(self, game):
        """Write the game down.

        Args:
            game: The game to save, as a dictionary (see Journey.to_save in
                scenes.py).

        Returns:
            True if it was written, or False if that was not possible (a
            read-only folder, a full disk...). The game simply carries on.
        """
        return bool(self.path) and write_json(self.path, dict(game, version=VERSION))

    def clear(self):
        """Forget the saved game, because the adventure was finished."""
        if self.path:
            try:
                os.remove(self.path)
            except OSError:
                pass

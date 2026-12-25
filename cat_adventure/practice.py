"""What a player has chosen to practise: adding, taking away, comparing,
times or sharing, in any mix (see DEFAULT_KINDS in config.py).

The boxes on the title screen are ticked to choose, and the choice is
remembered from one game to the next. It lives in a small text file next to
the saved game, so every player has a choice of their own (see players.py).
Plain Python, no graphics.
"""

import os

from .config import DEFAULT_KINDS
from .questions import tidy_kinds
from .saves import read_json, write_json

VERSION = 1
FILE_NAME = "practice.json"


def default_kinds():
    """What is ticked the first time somebody plays (DEFAULT_KINDS in
    config.py), or just adding if a grown-up has left that setting empty."""
    return tidy_kinds(DEFAULT_KINDS) or ("+",)


def beside(save_path):
    """Where the choice is kept: next to the saved game."""
    return os.path.join(os.path.dirname(save_path), FILE_NAME) if save_path else None


def kept_with(save_path):
    """The choice that goes with a saved game."""
    return Practice(beside(save_path))


class Practice:
    """The kinds of puzzle a player has chosen to practise (see KINDS in
    questions.py). A new choice is written down straight away. Given no
    path, nothing is ever read or written."""

    def __init__(self, path=None):
        self.path = path
        self.kinds = default_kinds()
        self._load()

    def choose(self, kinds):
        """Practise these from now on. At least one kind is needed: given none
        (or none the game knows), nothing changes and False comes back.
        Otherwise the choice is written down, and False comes back if that
        was not possible (the game simply carries on)."""
        kinds = tidy_kinds(kinds)
        if not kinds:
            return False
        self.kinds = kinds
        return self.save()

    def save(self):
        """Write the choice down. Returns False if that was not possible."""
        if not self.path:
            return False
        return write_json(self.path, dict(version=VERSION, kinds=list(self.kinds)))

    def _load(self):
        """Read the file back, if there is one that can be used. Any kind of
        puzzle in it that the game does not know is quietly dropped."""
        data = read_json(self.path) if self.path else None
        try:
            if data["version"] != VERSION:
                return
            kinds = tidy_kinds(data["kinds"])
        except (KeyError, TypeError):
            return
        if kinds:
            self.kinds = kinds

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
    """Find what is ticked the first time somebody plays.

    Returns:
        The kinds of puzzle in DEFAULT_KINDS in config.py, or just adding if a
        grown-up has left that setting empty.
    """
    return tidy_kinds(DEFAULT_KINDS) or ("+",)


def beside(save_path):
    """Work out where the choice is kept: next to the saved game.

    Args:
        save_path: Where the saved game is kept, or None if games are not kept.

    Returns:
        The path of the practice file, or None if there is no saved game to be
        next to.
    """
    return os.path.join(os.path.dirname(save_path), FILE_NAME) if save_path else None


def kept_with(save_path):
    """Fetch the choice that goes with a saved game.

    Args:
        save_path: Where the saved game is kept, or None if games are not kept.

    Returns:
        The Practice kept next to that saved game.
    """
    return Practice(beside(save_path))


class Practice:
    """The kinds of puzzle a player has chosen to practise (see KINDS in
    questions.py). A new choice is written down straight away. Given no
    path, nothing is ever read or written."""

    def __init__(self, path=None):
        """Start with the usual kinds ticked, then read the player's own choice.

        Args:
            path: The file the choice is kept in. With None, nothing is ever
                read or written.
        """
        self.path = path
        self.kinds = default_kinds()
        self._load()

    def choose(self, kinds):
        """Practise these kinds of puzzle from now on, and write that down.

        At least one kind is needed. Given none (or none the game knows),
        nothing changes. If the choice cannot be written down, the game simply
        carries on with it.

        Args:
            kinds: The kinds of puzzle to practise (see KINDS in questions.py).

        Returns:
            True if the choice was made and written down, otherwise False.
        """
        kinds = tidy_kinds(kinds)
        if not kinds:
            return False
        self.kinds = kinds
        return self.save()

    def save(self):
        """Write the choice down.

        Returns:
            True if it was written, or False if that was not possible.
        """
        if not self.path:
            return False
        return write_json(self.path, dict(version=VERSION, kinds=list(self.kinds)))

    def _load(self):
        """Read the file back, if there is one that can be used.

        Any kind of puzzle in it that the game does not know is quietly dropped.
        If nothing useful is left, the usual kinds stay ticked.
        """
        data = read_json(self.path) if self.path else None
        try:
            if data["version"] != VERSION:
                return
            kinds = tidy_kinds(data["kinds"])
        except (KeyError, TypeError):
            return
        if kinds:
            self.kinds = kinds

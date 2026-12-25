"""The people who play. Each has a saved game, stars, clothes and a treehouse
of their own, and their own choice of puzzles to practise.

Every player gets a numbered folder inside players/ (next to run.sh): 1 for
the first to join, 2 for the next, and so on. In it are five small text
files: player.json (the name), saved_game.json, wardrobe.json (the stars and
clothes), treehouse.json (what the stars bought for the treehouse) and
practice.json (the kinds of puzzle they have ticked). Delete a folder to
remove that player. Plain Python, no graphics.
"""

import os
import shutil

from .saves import DEFAULT_PATH, read_json, write_json
from .wardrobe import beside

VERSION = 1
DEFAULT_FOLDER = os.path.join(os.path.dirname(DEFAULT_PATH), "players")
NAME_FILE = "player.json"
SAVE_FILE = os.path.basename(DEFAULT_PATH)
MOST = 8             # as many players as fit on the "Who is playing?" screen
LONGEST_NAME = 12    # letters


def tidy(name):
    """Make a name neat.

    Spaces round the outside, doubled spaces and characters that cannot be shown
    all go, and so does anything past LONGEST_NAME letters.

    Args:
        name: The name to tidy. It can be anything at all.

    Returns:
        The neat name. Anything that is not writing comes back as "".
    """
    if not isinstance(name, str):
        return ""
    name = "".join(c for c in name if c.isprintable())
    return " ".join(name.split())[:LONGEST_NAME].strip()


class Player:
    """Someone who plays. With no folder, nothing of theirs is kept."""

    def __init__(self, name, folder=None):
        """Set up somebody who plays.

        Args:
            name: What they are called, or "" if that is not known (yet).
            folder: Where their things are kept. With None, nothing of theirs is
                kept.
        """
        self.name = name       # "" if it is not known (yet)
        self.folder = folder

    @property
    def save_path(self):
        """Where this player's saved game is kept, or None if it is not kept.

        The wardrobe, the treehouse and the rest are beside it.
        """
        return os.path.join(self.folder, SAVE_FILE) if self.folder else None


class Players:
    """Everyone who plays. Given no folder, there is nobody and nobody can
    be added."""

    def __init__(self, folder=None):
        """Remember where the players' folders are.

        Args:
            folder: The folder that holds them all. With None, there is nobody
                and nobody can be added.
        """
        self.folder = folder

    def _numbers(self):
        """List the numbers of the players' folders.

        Returns:
            The numbers, lowest (the first to join) first. Anything else in the
            folder is left out.
        """
        try:
            names = os.listdir(self.folder) if self.folder else []
        except OSError:
            return []
        return sorted(int(n) for n in names
                      if n.isascii() and n.isdigit() and n == str(int(n)) and n != "0"
                      and os.path.isdir(os.path.join(self.folder, n)))

    def _player(self, number):
        """Read back one player.

        Args:
            number: The number of the player's folder.

        Returns:
            The Player. If the name is missing or damaged it is "", but the
            stars and clothes are still theirs.
        """
        folder = os.path.join(self.folder, str(number))
        data = read_json(os.path.join(folder, NAME_FILE))
        try:
            name = tidy(data["name"]) if data["version"] == VERSION else ""
        except (KeyError, TypeError):
            name = ""   # a missing or damaged name: the stars and clothes are still theirs
        return Player(name, folder)

    def all(self):
        """List everybody who plays.

        Returns:
            The players, in the order they joined, as many as fit on the "Who is
            playing?" screen.
        """
        return [self._player(n) for n in self._numbers()[:MOST]]

    def full(self):
        """Check whether there is no room for anybody else.

        Returns:
            True if there are as many players as there can be, otherwise False.
        """
        return len(self._numbers()) >= MOST

    def taken(self, name, but=None):
        """Check whether somebody is called this already.

        Big and small letters count as the same.

        Args:
            name: The name to look for.
            but: A Player whose own name does not count, or None.

        Returns:
            True if somebody else has that name, otherwise False.
        """
        name = tidy(name).casefold()
        return any(p.name.casefold() == name and not (but and p.folder == but.folder) for p in self.all())

    def add(self, name):
        """Let a new player join in.

        Args:
            name: The name, as it was typed.

        Returns:
            The new Player, or None if that was not possible: no name, a name
            that is taken, no room, or a folder that cannot be written.
        """
        name, numbers = tidy(name), self._numbers()
        if not self.folder or not name or len(numbers) >= MOST or self.taken(name):
            return None
        player = Player(name, os.path.join(self.folder, str(max(numbers, default=0) + 1)))
        try:
            os.makedirs(player.folder)
        except OSError:
            return None
        if not write_json(os.path.join(player.folder, NAME_FILE), dict(version=VERSION, name=name)):
            shutil.rmtree(player.folder, ignore_errors=True)
            return None
        return player

    def rename(self, player, name):
        """Give a player a (new) name.

        Args:
            player: The Player.
            name: The name, as it was typed.

        Returns:
            True if it was written down, or False if that was not possible.
        """
        name = tidy(name)
        if not player.folder or not name or self.taken(name, but=player):
            return False
        if not write_json(os.path.join(player.folder, NAME_FILE), dict(version=VERSION, name=name)):
            return False
        player.name = name
        return True

    def remove(self, player):
        """Forget a player for good: saved game, stars, clothes, treehouse, all.

        Only a numbered folder inside the players' folder is ever deleted.

        Args:
            player: The Player.

        Returns:
            True if their folder is gone, otherwise False.
        """
        if not (self.folder and player.folder and os.path.dirname(player.folder) == self.folder
                and os.path.basename(player.folder).isdigit()):
            return False
        shutil.rmtree(player.folder, ignore_errors=True)
        return not os.path.exists(player.folder)

    def adopt(self, save_path):
        """Hand a game from before there were players to the first player.

        Before there were players there was one game, with its wardrobe beside
        it. If it is still there and nobody has joined yet, it becomes the first
        player's. That player has no name until somebody says whose game it is.

        Args:
            save_path: Where that one game was kept.

        Returns:
            The new Player, or None if there was nothing to hand over or it
            could not be moved.
        """
        if not self.folder or not save_path or self._numbers():
            return None
        player = Player("", os.path.join(self.folder, "1"))
        moves = [(old, new) for old, new in ((beside(save_path), beside(player.save_path)),
                                             (save_path, player.save_path)) if os.path.isfile(old)]
        if not moves:
            return None
        try:
            os.makedirs(player.folder)
        except OSError:
            return None
        moved = 0
        for old, new in moves:
            try:
                os.replace(old, new)
                moved += 1
            except OSError:
                pass
        if not moved:
            shutil.rmtree(player.folder, ignore_errors=True)
            return None
        return player

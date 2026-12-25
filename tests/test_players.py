"""Checks on the list of players. Needs no screen and no pygame.

Run with:  python3 -m unittest discover -s tests
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cat_adventure.players import LONGEST_NAME, MOST, NAME_FILE, Player, Players, tidy
from cat_adventure.saves import SaveFile
from cat_adventure.wardrobe import Wardrobe, beside

GAME = dict(level="easy", kinds=("+", "-", "<>"), land=1, solved=2, first_try=3, here=[], asked=[], dangers={}, fixed=0)


class PlayersTests(unittest.TestCase):
    def setUp(self):
        """Make an empty list of players in a folder that is thrown away."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name
        self.players = Players(os.path.join(self.home, "players"))

    def names(self):
        """List everybody's names, in the order they joined.

        Returns:
            The names.
        """
        return [p.name for p in self.players.all()]

    def test_names_are_tidied(self):
        """Names lose extra spaces and odd characters, and are not too long."""
        self.assertEqual(tidy("  Mary   Jane "), "Mary Jane")
        self.assertEqual(tidy("x" * 40), "x" * LONGEST_NAME)
        self.assertEqual(tidy("Em\nma\x07"), "Emma")
        for junk in ("", "   ", None, 7, ["Emma"]):
            self.assertEqual(tidy(junk), "", junk)

    def test_joining_in_order(self):
        """Players are kept in the order they joined, each in a folder."""
        self.assertEqual(self.players.all(), [])         # nobody yet, and no folder either
        emma, sam = self.players.add("Emma"), self.players.add(" Sam ")
        self.assertEqual(self.names(), ["Emma", "Sam"])
        self.assertEqual(sorted(os.listdir(self.players.folder)), ["1", "2"])
        self.assertNotEqual(emma.save_path, sam.save_path)
        self.assertEqual(self.names(), [p.name for p in Players(self.players.folder).all()])   # another day

    def test_each_player_has_their_own_game_stars_and_clothes(self):
        """What one player earns or buys does not touch another's."""
        emma, sam = self.players.add("Emma"), self.players.add("Sam")
        SaveFile(emma.save_path).store(GAME)
        w = Wardrobe(beside(emma.save_path))
        w.earn(9)
        w.buy("bow")
        self.assertIsNone(SaveFile(sam.save_path).load())
        theirs = Wardrobe(beside(sam.save_path))
        self.assertEqual((theirs.stars, theirs.owned), (0, set()))
        again = Wardrobe(beside(self.players.all()[0].save_path))
        self.assertEqual(again.owned, {"bow"})

    def test_a_name_is_needed_and_only_once(self):
        """A player needs a name, and no two players can share one."""
        self.assertIsNone(self.players.add("   "))
        self.assertIsNotNone(self.players.add("Emma"))
        self.assertTrue(self.players.taken("emma "))     # big and small letters count as the same
        self.assertIsNone(self.players.add("EMMA"))
        self.assertEqual(self.names(), ["Emma"])

    def test_there_is_room_for_only_so_many(self):
        """Nobody else can join once the list is full."""
        for i in range(MOST):
            self.assertFalse(self.players.full())
            self.assertIsNotNone(self.players.add(f"Kid{i}"))
        self.assertTrue(self.players.full())
        self.assertIsNone(self.players.add("Late"))
        self.assertEqual(len(self.players.all()), MOST)

    def test_renaming(self):
        """A player can be renamed, but not to somebody else's name."""
        emma, sam = self.players.add("Emmma"), self.players.add("Sam")
        self.assertFalse(self.players.rename(emma, "sam"))        # that is somebody else
        self.assertFalse(self.players.rename(emma, ""))
        self.assertTrue(self.players.rename(emma, "Emma"))
        self.assertTrue(self.players.rename(sam, "SAM"))          # their own name, written differently
        self.assertEqual(self.names(), ["Emma", "SAM"])

    def test_removing(self):
        """Removing a player takes their folder and leaves all others alone."""
        emma, sam, joe = (self.players.add(n) for n in ("Emma", "Sam", "Joe"))
        Wardrobe(beside(sam.save_path)).earn(5)
        self.assertTrue(self.players.remove(sam))
        self.assertEqual(self.names(), ["Emma", "Joe"])
        self.assertFalse(os.path.exists(sam.folder))
        self.assertEqual(Wardrobe(beside(self.players.add("Sam").save_path)).stars, 0)   # a fresh start
        self.assertEqual(self.names(), ["Emma", "Joe", "Sam"])
        self.assertFalse(self.players.remove(Player("Guest")))
        self.assertFalse(self.players.remove(Player("Sly", self.home)))   # not one of ours: left alone
        self.assertTrue(os.path.isdir(self.home))

    def test_a_missing_or_damaged_name_keeps_the_player(self):
        """A player whose name cannot be read keeps everything else."""
        emma = self.players.add("Emma")
        Wardrobe(beside(emma.save_path)).earn(4)
        for text in (None, "{oops", "[]", '{"version": 99, "name": "Emma"}', '{"version": 1, "name": 7}'):
            path = os.path.join(emma.folder, NAME_FILE)
            if text is None:
                os.remove(path)
            else:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
            (player,) = self.players.all()
            self.assertEqual(player.name, "", text)
            self.assertEqual(Wardrobe(beside(player.save_path)).stars, 4)
        self.assertTrue(self.players.rename(player, "Emma"))      # and the name can be given again
        self.assertEqual(self.names(), ["Emma"])

    def test_other_things_in_the_folder_are_not_players(self):
        """Stray files and folders are not mistaken for players."""
        self.players.add("Emma")
        os.mkdir(os.path.join(self.players.folder, "notes"))
        os.mkdir(os.path.join(self.players.folder, "007"))
        open(os.path.join(self.players.folder, "5"), "w").close()
        self.assertEqual(self.names(), ["Emma"])

    def test_the_game_from_before_becomes_the_first_players(self):
        """A game from before there were players is moved to the first one."""
        old = os.path.join(self.home, "saved_game.json")
        self.assertIsNone(self.players.adopt(old))                # nothing from before: nothing happens
        self.assertFalse(os.path.exists(self.players.folder))
        SaveFile(old).store(GAME)
        w = Wardrobe(beside(old))
        w.earn(11)
        w.buy("bow")
        player = self.players.adopt(old)
        self.assertEqual((player.name, self.names()), ("", [""]))  # nobody has said whose it is yet
        self.assertEqual(SaveFile(player.save_path).load(), GAME)
        moved = Wardrobe(beside(player.save_path))
        self.assertEqual((moved.stars, moved.owned), (11 - w.price("bow"), {"bow"}))
        self.assertEqual(os.listdir(self.home), ["players"])      # moved, not copied
        self.assertTrue(self.players.rename(player, "Emma"))
        self.assertIsNone(self.players.adopt(old))                # only the once

    def test_just_a_wardrobe_from_before_is_enough(self):
        """Stars from before are kept even if there is no game to carry on."""
        old = os.path.join(self.home, "saved_game.json")
        Wardrobe(beside(old)).earn(3)
        player = self.players.adopt(old)
        self.assertEqual(Wardrobe(beside(player.save_path)).stars, 3)
        self.assertIsNone(SaveFile(player.save_path).load())

    def test_nothing_is_adopted_once_somebody_has_joined(self):
        """A game from before is left where it is if there is a player."""
        old = os.path.join(self.home, "saved_game.json")
        self.players.add("Emma")
        Wardrobe(beside(old)).earn(3)
        self.assertIsNone(self.players.adopt(old))
        self.assertTrue(os.path.exists(beside(old)))              # left where it was
        self.assertEqual(self.names(), ["Emma"])

    def test_no_folder_means_no_players(self):
        """With nowhere to keep players, nobody can join or be renamed."""
        nowhere = Players()
        self.assertEqual(nowhere.all(), [])
        self.assertIsNone(nowhere.add("Emma"))
        self.assertIsNone(nowhere.adopt(os.path.join(self.home, "saved_game.json")))
        guest = Player("Guest")
        self.assertIsNone(guest.save_path)
        self.assertFalse(nowhere.rename(guest, "Emma"))

    def test_a_folder_that_cannot_be_written_is_not_a_disaster(self):
        """A folder that cannot be written means no players, not a crash."""
        blocker = os.path.join(self.home, "blocker")
        open(blocker, "w").close()
        lost = Players(os.path.join(blocker, "players"))
        self.assertIsNone(lost.add("Emma"))                       # no crash
        self.assertEqual(lost.all(), [])
        self.assertFalse(lost.full())


if __name__ == "__main__":
    unittest.main()

"""The tick boxes on the title screen, where a player chooses which kinds of
puzzle to practise before picking a level. A robot taps them with no window
and no sound.

Run with:  .venv/bin/python -m unittest discover -s tests
"""

import json
import os
import sys
import tempfile
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"   # no real window
os.environ["SDL_AUDIODRIVER"] = "dummy"   # no real sound
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import pygame
except ImportError:
    pygame = None

if pygame is not None:
    from cat_adventure import scenes
    from cat_adventure.config import KIND_NAMES, H, W
    from cat_adventure.players import Players
    from cat_adventure.practice import FILE_NAME, Practice, default_kinds, kept_with
    from cat_adventure.questions import KINDS, SIGNS
    from cat_adventure.saves import SaveFile
    from cat_adventure.ui import Checkbox
    from test_playthrough import Robot

SMALL_PRINT = (0, 691, 1280, 26)   # the line of small print at the bottom ("F11  full screen ...")


def ticked(title):
    """List the kinds of puzzle ticked on the title screen.

    Args:
        title: The title screen.

    Returns:
        The kinds, going by the boxes themselves.
    """
    return tuple(b.tag for b in title.tick_boxes if b.ticked)


def box(title, kind):
    """Find the tick box for one kind of puzzle.

    Args:
        title: The title screen.
        kind: The kind of puzzle: "+", "-", "<>", "*" or "/".

    Returns:
        The tick box.
    """
    return next(b for b in title.tick_boxes if b.tag == kind)


def stop_for_now(bot):
    """Go from the middle of a game back to the title screen.

    Args:
        bot: The robot that is playing (see Robot in test_playthrough.py).
    """
    bot.app.key(pygame.K_ESCAPE)
    bot.run(0.3)
    bot.app.click(bot.app.menu.home.rect.center)
    bot.wait_for(scenes.TitleScene)


@unittest.skipIf(pygame is None, "pygame is not installed")
class TickBoxTests(unittest.TestCase):
    def setUp(self):
        """Pick a place for saved games, in a folder that is thrown away."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name
        self.path = os.path.join(self.home, "saved_game.json")

    def save(self, kinds):
        """Save a game to carry on with.

        Args:
            kinds: The kinds of puzzle it asks.
        """
        self.assertTrue(SaveFile(self.path).store(dict(level="medium", kinds=kinds, land=1, solved=2, first_try=2,
                                                       here=[], asked=[], dangers={}, fixed=0)))

    def test_the_boxes_start_as_the_defaults(self):
        """The boxes start with the kinds set in config.py ticked."""
        for bot in (Robot(), Robot(self.path)):        # nothing chosen yet, kept or not
            bot.wait_for(scenes.TitleScene)
            title = bot.scene
            self.assertEqual([b.tag for b in title.tick_boxes], list(KINDS))   # one each, in order
            self.assertEqual([(b.sign, b.label) for b in title.tick_boxes], [(SIGNS[k], KIND_NAMES[k]) for k in KINDS])
            self.assertEqual(ticked(title), default_kinds())
            self.assertEqual(title.kinds, default_kinds())
            for b in title.tick_boxes:
                self.assertIn(b, title.buttons())    # so they can be tapped, and light up under the mouse

    def test_tapping_ticks_and_unticks(self):
        """Tapping a box ticks or unticks it, and it is remembered."""
        bot = Robot()
        bot.wait_for(scenes.TitleScene)
        title = bot.scene
        played = []
        bot.app.sounds.play = lambda name, volume=1.0: played.append(name)
        times = box(title, "*")
        bot.run(1)
        bot.app.move(times.rect.center)
        self.assertTrue(times.hover)
        bot.press(times)
        self.assertTrue(times.ticked)
        self.assertEqual(title.kinds, ("+", "-", "<>", "*"))
        self.assertEqual(played, ["click"])
        bot.press(box(title, "+"))
        bot.press(times)
        self.assertEqual(ticked(title), ("-", "<>"))
        self.assertEqual(title.kinds, ("-", "<>"))
        self.assertEqual(played, ["click"] * 3)
        self.assertEqual(bot.app.practice.kinds, ("-", "<>"))   # remembered straight away

    def test_the_last_ticked_box_stays_ticked(self):
        """The last ticked box shakes instead of being unticked."""
        bot = Robot(self.path)
        bot.tick(("/",))
        title = bot.scene
        self.assertEqual(ticked(title), ("/",))
        self.assertEqual(title.nudge, 0)
        chosen = []                                      # every time the choice is written down
        choose = bot.app.practice.choose
        bot.app.practice.choose = lambda kinds: chosen.append(kinds) or choose(kinds)
        sharing = box(title, "/")
        bot.press(sharing)                               # there must be something to practise...
        self.assertTrue(sharing.ticked)
        self.assertEqual(title.kinds, ("/",))
        self.assertEqual(chosen, [])                     # (nothing changed, so nothing is written)
        self.assertEqual(kept_with(self.path).kinds, ("/",))
        self.assertGreater(sharing.shake_t, 0)           # ...so it shakes...
        self.assertGreater(title.nudge, 0)               # ...and the prompt says to keep one ticked
        bot.run(2.5)
        self.assertEqual(title.nudge, 0)                 # then goes back to what it said before
        bot.press(sharing)
        bot.press(box(title, "<>"))                      # ticking another one is always fine
        self.assertEqual(title.nudge, 0)
        bot.press(sharing)                               # and now this one can go
        self.assertEqual(ticked(title), ("<>",))
        self.assertEqual(chosen, [("<>", "/"), ("<>",)])  # the second tap on the last one wrote nothing either

    def test_a_game_asks_just_what_is_ticked(self):
        """A new game asks the kinds of puzzle that are ticked."""
        for kinds in (("*",), KINDS, ("-", "/")):
            bot = Robot()
            bot.start("easy", kinds=kinds)
            self.assertEqual(bot.app.journey.kinds, kinds)
            self.assertEqual(bot.app.practice.kinds, kinds)
        bot = Robot()
        bot.start("hard")                                # nothing tapped: what was ticked to begin with
        self.assertEqual(bot.app.journey.kinds, default_kinds())

    def test_the_choice_is_remembered_for_next_time(self):
        """The ticks are still there when the game is opened again."""
        bot = Robot(self.path)
        bot.tick(("<>", "*"))                            # written down at once, before any game begins
        with open(os.path.join(self.home, FILE_NAME)) as f:
            self.assertEqual(json.load(f)["kinds"], ["<>", "*"])
        bot = Robot(self.path)                           # another day
        bot.wait_for(scenes.TitleScene)
        self.assertEqual(ticked(bot.scene), ("<>", "*"))
        bot.press(bot.scene.level_btns[0])               # not changed this time: still the same
        bot.wait_for(scenes.StoryScene)
        self.assertEqual(bot.app.journey.kinds, ("<>", "*"))

    def test_without_a_save_path_nothing_is_written(self):
        """With nowhere to keep them, the ticks last for one sitting."""
        here = os.getcwd()
        os.chdir(self.home)
        self.addCleanup(os.chdir, here)
        bot = Robot()
        bot.start("easy", kinds=("+", "*"))
        self.assertEqual(bot.app.journey.kinds, ("+", "*"))
        self.assertIsNone(bot.app.practice.path)
        self.assertEqual(os.listdir(self.home), [])
        bot = Robot()                                    # and so nothing is remembered
        bot.wait_for(scenes.TitleScene)
        self.assertEqual(ticked(bot.scene), default_kinds())

    def test_each_player_has_their_own_choice(self):
        """Each player's ticks are kept in their own folder."""
        players = Players(os.path.join(self.home, "players"))
        bot = Robot(players=players)
        bot.join("Emma")
        bot.start("easy", kinds=("*",))
        stop_for_now(bot)
        bot.swap()
        bot.join("Sam")                                  # Sam starts with the usual ticks
        self.assertEqual(ticked(bot.scene), default_kinds())
        bot.start("easy", kinds=("+", "/"))
        stop_for_now(bot)
        bot.swap()
        bot.play_as("Emma")                              # Emma's are as she left them
        self.assertEqual(ticked(bot.scene), ("*",))
        for name, kinds in (("Emma", ("*",)), ("Sam", ("+", "/"))):   # each written down in their own folder
            player = next(p for p in players.all() if p.name == name)
            self.assertEqual(kept_with(player.save_path).kinds, kinds)
            self.assertTrue(os.path.isfile(os.path.join(player.folder, FILE_NAME)))

    def test_ticks_survive_the_shop_and_a_change_of_player(self):
        """The ticks stay as they were after a trip to another screen."""
        bot = Robot(self.path)
        bot.tick(("-", "/"))
        shop = bot.open_shop()                           # off to the dress-up shop...
        bot.press(shop.done_btn)
        bot.wait_for(scenes.TitleScene)
        self.assertEqual(ticked(bot.scene), ("-", "/"))  # ...and back: just as they were left

        players = Players(os.path.join(self.home, "players"))
        bot = Robot(players=players)
        bot.join("Emma")
        bot.tick(("*",))
        bot.swap()                                       # somebody else's turn...
        bot.join("Sam")
        self.assertEqual(ticked(bot.scene), default_kinds())
        bot.tick(("+", "<>", "/"))
        bot.swap()
        bot.play_as("Emma")                              # ...then back again: each has their own
        self.assertEqual(ticked(bot.scene), ("*",))
        bot.swap()
        bot.play_as("Sam")
        self.assertEqual(ticked(bot.scene), ("+", "<>", "/"))

    def test_keep_going_carries_on_with_the_saved_kinds(self):
        """A game that is carried on keeps the kinds it started with."""
        self.save(["+", "<>"])
        Practice(os.path.join(self.home, FILE_NAME)).choose(("/",))   # chosen for some other game
        bot = Robot(self.path)
        bot.wait_for(scenes.TitleScene)
        title = bot.scene
        self.assertEqual(title.tick_boxes, [])           # hidden while the saved game is offered
        self.assertEqual(title.level_btns, [])
        bot.press(title.new_btn)
        self.assertEqual(ticked(title), ("/",))
        bot.tick(("-", "*"))                             # ticked, but then...
        bot.press(title.back_btn)                        # ...no, carry on after all
        bot.press(title.resume_btn)
        bot.wait_for(scenes.MapScene)
        self.assertEqual(bot.app.journey.kinds, ("+", "<>"))
        self.assertEqual(bot.app.practice.kinds, ("-", "*"))   # what was ticked waits for the next new game

    def test_new_game_back_and_new_game_again_keeps_the_ticks(self):
        """Changing your mind about a new game keeps the ticks."""
        self.save(["+", "-", "<>"])
        bot = Robot(self.path)
        bot.wait_for(scenes.TitleScene)
        title = bot.scene
        bot.press(title.new_btn)
        bot.tick(("-", "*", "/"))
        bot.press(title.back_btn)
        self.assertEqual((title.tick_boxes, title.level_btns), ([], []))
        for b in title.buttons():
            self.assertNotIsInstance(b, Checkbox)
        bot.press(title.new_btn)
        self.assertEqual(ticked(title), ("-", "*", "/"))
        bot.press(title.level_btns[1])
        bot.wait_for(scenes.StoryScene)
        self.assertEqual(bot.app.journey.kinds, ("-", "*", "/"))

    def test_everything_fits(self):
        """Nothing on the title screen touches anything else."""
        players = Players(os.path.join(self.home, "players"))
        player = players.add("Maximilianne")             # as long a name as there is room for
        SaveFile(player.save_path).store(dict(level="hard", kinds=["+"], land=4, solved=0, first_try=0,
                                              here=[], asked=[], dangers={}, fixed=0))
        board = pygame.Rect(0, 0, W, H)
        for bot in (Robot(), Robot(players=players)):
            if bot.app.players:
                bot.play_as(player.name)
                bot.press(bot.scene.new_btn)             # the busiest the screen gets: Back, and a name
            bot.run(1.5)
            title = bot.scene

            def drawn(b):   # where a button is drawn, with the darker edge underneath
                """Find where a button is drawn, with its darker edge below.

                Args:
                    b: The button.

                Returns:
                    The rectangle it covers.
                """
                return pygame.Rect(b.rect.x, b.rect.y, b.rect.w, b.rect.h + b.LIP)

            corner = [drawn(b) for b in (title.shop_btn, title.treehouse_btn, title.back_btn) if b]
            for i, rect in enumerate(corner):            # the buttons down the left do not touch
                self.assertEqual(rect.collidelist(corner[:i]), -1, i)
            others = corner + [drawn(b) for b in (title.player_btn, bot.app.sound_btn) if b]
            others.append(pygame.Rect(SMALL_PRINT))
            mine = [drawn(b) for b in title.tick_boxes + title.level_btns]
            self.assertEqual(len(mine), len(KINDS) + 3)
            for i, rect in enumerate(mine):
                self.assertTrue(board.contains(rect), i)
                self.assertEqual(rect.collidelist(mine[:i] + mine[i + 1:]), -1, i)
                self.assertEqual(rect.collidelist(others), -1, i)
            for b in title.tick_boxes:
                self.assertGreater(b.rect.h, 48)         # big enough for a finger
                for cat in title.cats:
                    self.assertGreater(b.rect.top, cat.y + 20)   # clear of the cats' feet


if __name__ == "__main__":
    unittest.main()

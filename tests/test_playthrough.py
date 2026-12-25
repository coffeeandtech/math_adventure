"""A robot plays the whole game with no window and no sound, to prove that
every screen works from the title to the ending.

Run with:  .venv/bin/python -m unittest discover -s tests
"""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ["SDL_VIDEODRIVER"] = "dummy"   # no real window
os.environ["SDL_AUDIODRIVER"] = "dummy"   # no real sound
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import pygame
except ImportError:
    pygame = None

if pygame is not None:
    from cat_adventure import art, config, dangers, scenes
    from cat_adventure.app import App
    from cat_adventure.gfx import text_width
    from cat_adventure.config import H, LAND_GAMES, LANDS, PRICES, QUESTIONS_PER_LAND, TREEHOUSE_PRICES, TRY_AGAIN, W
    from cat_adventure.players import LONGEST_NAME, MOST, Players
    from cat_adventure.practice import default_kinds
    from cat_adventure.questions import COMPARE, GAMES, HOPS, KINDS, Question, plan
    from cat_adventure.saves import SaveFile
    from cat_adventure.seasons import SEASONS
    from cat_adventure.treehouse import SPOTS, THINGS, in_spot
    from cat_adventure.ui import ItemTile
    from cat_adventure.wardrobe import ITEMS, Wardrobe, beside

STEP = 1 / 30
NO_DANGERS = {}     # a game with no Uh-oh! moments (see Robot.start)


def worth(kind):
    """Tell what one of the things to count stands for.

    A picture is one, and beads are worth what they are: a hundred square 100, a
    ten bar 10, a 7-bar 7.

    Args:
        kind: What it is: "pic" for a picture, or the number of beads.

    Returns:
        How much it adds to the count.
    """
    return 1 if kind == "pic" else kind


def counted(scene, group=None):
    """Add up the things to count on the card.

    Args:
        scene: The land's screen.
        group: Which box to count: 0 for the first, 1 for the next, and so on.
            Left out, they are all counted.

    Returns:
        Two numbers: how much is still there, and how much is crossed out.
    """
    there = gone = 0
    for kind, _, _, crossed, _, in_group in scene.dots["cells"]:
        if group is not None and in_group != group:
            continue
        if crossed:
            gone += worth(kind)
        else:
            there += worth(kind)
    return there, gone


class Robot:
    def __init__(self, save_path=None, players=None):
        """Open the game, ready to be played by a robot.

        With no path and no players, nothing is saved.

        Args:
            save_path: Where to keep the saved game.
            players: The list of players to pick from (see Players in
                players.py).
        """
        # With no path and no players, nothing is saved.
        self.app = App(save_path=save_path, players=players)

    @property
    def scene(self):
        """The screen the game is showing now."""
        return self.app.scene

    def run(self, seconds):
        """Let the game run on for a while.

        Args:
            seconds: How long, in the game's own time.
        """
        for _ in range(max(1, round(seconds / STEP))):
            self.app.frame(STEP)

    def press(self, button):
        """Wait for a button to be ready, as a person would, then click it.

        Args:
            button: The button to click.

        Returns:
            Whatever the game's click gives back, which is nothing.

        Raises:
            AssertionError: The button never became ready.
        """
        for _ in range(600):
            if button.hit(button.rect.center) and self.app._next is None:
                return self.app.click(button.rect.center)
            self.run(STEP)
        raise AssertionError(f"button never became clickable: {button.label!r}")

    def wait_for(self, kind):
        """Wait until the game is showing one kind of screen.

        Args:
            kind: The kind of screen, such as scenes.MapScene.

        Raises:
            AssertionError: That screen never came.
        """
        for _ in range(600):
            if isinstance(self.scene, kind) and self.app._next is None:
                return
            self.run(STEP)
        raise AssertionError(f"never reached {kind.__name__}; stuck on {type(self.scene).__name__}")

    def wait_for_question(self):
        """Wait until the land is ready for an answer, or finished.

        Raises:
            AssertionError: The land never got that far.
        """
        for _ in range(900):
            sc = self.scene
            if not isinstance(sc, scenes.LandScene) or sc.phase == "done":
                return
            if sc.phase == "ask" and all(b.hit(b.rect.center) for b in sc.game.buttons() if b.enabled):
                return
            self.run(STEP)
        raise AssertionError("the land never asked its next question")

    def start(self, level, game=None, kinds=None, dangers=NO_DANGERS):
        """Begin a new game, even if there is a saved one to carry on with.

        Args:
            level: Which level: "easy", "medium" or "hard".
            game: The game every land plays, with every kind of puzzle.
                Comparing is still played as "compare", and a sum never is. Left
                out, each land plays its own.
            kinds: The kinds of puzzle to tick first, so that it asks just
                those. Left out, the ticks stay as they are.
            dangers: The lands with an Uh-oh! and when it comes in each, as
                {land key: puzzles solved when it comes}. There are none at all,
                unless they are asked for. With None, it has the ones the game
                picked by chance, as it would for a player.
        """
        self.wait_for(scenes.TitleScene)
        if self.scene.new_btn:
            self.press(self.scene.new_btn)
        if kinds:
            self.tick(kinds)
        self.press(next(b for b in self.scene.level_btns if b.tag == level))
        self.wait_for(scenes.StoryScene)
        if dangers is not None:
            self.app.journey.dangers = dict(dangers)
        if game:
            self.app.journey.maker.games = (game,) * len(LANDS)
            self.app.journey.maker.plus_minus_game = game
        for _ in self.scene.pages:
            self.press(self.scene.next_btn)
        self.wait_for(scenes.MapScene)

    def tick(self, kinds):
        """Tick just these kinds of puzzle on the title screen.

        The wanted ones are ticked first and then the others are taken off, so
        there is always one left ticked.

        Args:
            kinds: The kinds of puzzle wanted.
        """
        boxes = self.scene.tick_boxes
        for box in [b for b in boxes if b.tag in kinds and not b.ticked] + \
                   [b for b in boxes if b.tag not in kinds and b.ticked]:
            self.press(box)

    def enter_land(self):
        """Go from the map into the next land, and wait for its puzzle."""
        self.press(self.scene.go_btn)
        self.wait_for(scenes.LandScene)
        self.wait_for_question()

    def answer(self, right=True):
        """Give an answer, the way the land's game asks for it.

        Args:
            right: True for the right answer, False for a wrong one.

        Returns:
            The button that gave the answer.
        """
        sc = self.scene
        if sc.q.game == "count":
            self.count_out(sc.q.answer if right else sc.q.answer - 1 if sc.q.answer else 1)
            button = sc.game.done_btn
        else:
            button = next(b for b in sc.game.choices if b.enabled and (b.tag == sc.q.answer) == right)
        self.press(button)
        return button

    def count_out(self, number):
        """Tap the "+" buttons until they add up to a number.

        Whatever was in the tray is taken out first.

        Args:
            number: The number to count out.
        """
        game = self.scene.game
        while game.count:
            self.press(game.undo_btn)
        for worth in game.worths:
            while game.count + worth <= number:
                self.press(game.plus[worth])
        assert game.count == number

    def open_shop(self):
        """Go into the dressing-up shop, from the title screen or the map.

        Returns:
            The shop's screen.
        """
        self.press(self.scene.shop_btn)
        self.wait_for(scenes.ShopScene)
        return self.scene

    def tile(self, name):
        """Find the square that holds one thing to buy.

        In the shop it is on the shelves, and in the treehouse it is in the
        tray.

        Args:
            name: The short name of the thing, such as "crown".

        Returns:
            The square.
        """
        return next(t for t in self.scene.tiles if t.tag == name)

    def open_treehouse(self):
        """Go into the cats' treehouse, from the title screen or the map.

        Returns:
            The treehouse screen.
        """
        self.press(self.scene.treehouse_btn)
        self.wait_for(scenes.TreehouseScene)
        return self.scene

    def tap_spot(self, spot):
        """Tap a spot in the treehouse, in the middle of its sparkle.

        Args:
            spot: Which spot, such as "rug" (see SPOTS in treehouse.py).
        """
        self.app.click(art.SPOT_AREAS[spot][1])

    def card(self, name):
        """Find a player's card on the "Who is playing?" screen.

        Args:
            name: The player's name.

        Returns:
            The card.
        """
        self.wait_for(scenes.PickScene)
        return next(c for c in self.scene.cards if c.label == name)

    def tap_name(self, name):
        """Spell a name with the letters on the "What is your name?" screen.

        Args:
            name: The name to spell.
        """
        self.wait_for(scenes.NameScene)
        for letter in name:
            self.press(next(k for k in self.scene.keys if k.tag == letter.upper()))

    def join(self, name):
        """Have somebody new join in.

        It works from "Who is playing?" and from "What is your name?".

        Args:
            name: The new player's name.
        """
        self.run(STEP)
        if isinstance(self.scene, scenes.PickScene):
            self.press(self.scene.new_card)
        self.tap_name(name)
        self.press(self.scene.done_btn)
        self.wait_for(scenes.TitleScene)

    def play_as(self, name):
        """Pick a player on "Who is playing?", and go to the title screen.

        Args:
            name: The player's name.
        """
        self.press(self.card(name))
        self.wait_for(scenes.TitleScene)

    def swap(self):
        """Go from the title screen back to "Who is playing?"."""
        self.wait_for(scenes.TitleScene)
        self.press(self.scene.player_btn)
        self.wait_for(scenes.PickScene)


# How each level asks for the answer to an adding or taking-away puzzle, the
# same in every land: (the game, and the numbers to choose from on the number
# line, or the buttons to count out with).
PLUS_MINUS = {"easy": ("hop", list(range(11))), "medium": ("count", [10, 1]), "hard": ("count", [100, 10, 1])}


def every_land():
    """Put an Uh-oh! in every land, trying each place it can come.

    Returns:
        When it comes in each land, as {land key: puzzles solved when it comes}
        (see Robot.start).
    """
    return {land["key"]: 1 + i % (QUESTIONS_PER_LAND - 1) for i, land in enumerate(LANDS)}


@unittest.skipIf(pygame is None, "pygame is not installed")
class PlaythroughTests(unittest.TestCase):
    def play_whole_game(self, level, kinds=None, hints=False, uh_ohs=NO_DANGERS, oops=False):
        """Play a whole game, with every ordinary puzzle right first time.

        Args:
            level: Which level: "easy", "medium" or "hard".
            kinds: The kinds of puzzle to ask. Left out, it asks the ones ticked
                to begin with.
            hints: True to ask for the hint every time, so that the things to
                count are drawn as well.
            uh_ohs: The lands with an Uh-oh! (see Robot.start).
            oops: True to give a wrong answer first to each puzzle of an Uh-oh!.
        """
        bot = Robot()
        bot.start(level, kinds=kinds, dangers=uh_ohs)
        journey = bot.app.journey
        self.assertEqual(journey.kinds, tuple(kinds) if kinds else default_kinds())
        if uh_ohs is not None:
            self.assertEqual(journey.dangers, uh_ohs)
        asks = plan(journey.kinds, LAND_GAMES)
        total = wrong = 0
        for land in range(len(LANDS)):
            self.assertEqual(journey.land, land)
            bot.enter_land()
            sc = bot.scene
            after = journey.dangers.get(LANDS[land]["key"])
            fixed = 0
            for n in range(QUESTIONS_PER_LAND + (dangers.PUZZLES if after is not None else 0)):
                fixing = sc.solved == after and fixed < dangers.PUZZLES
                where = f"{level} land {land}, puzzle {n}: {sc.q}"
                self.assertEqual(sc.phase, "ask", where)
                self.assertEqual((sc.solved, sc.fixing, journey.fixed), (n - fixed, fixing, fixed), where)
                self.assertEqual(sc.danger is not None and sc.danger.on, fixing, where)
                self.assertIn(sc.q.op, asks[land])
                self.check_game(level, land, sc)
                if hints and sc.hint_btn:
                    bot.press(sc.hint_btn)
                    bot.run(0.4)
                    self.assertTrue(sc.hint_on)
                if oops and fixing:
                    bot.answer(right=False)
                    bot.run(0.6)
                    wrong += 1
                    self.assertEqual((sc.phase, sc.tries, journey.fixed, sc.danger.steps), ("ask", 1, fixed, fixed))
                bot.answer()
                total += 1
                fixed += fixing
                self.assertEqual(journey.stars, total, where)
                if fixing:
                    self.assertEqual(sc.danger.steps, fixed, where)
                bot.wait_for_question()
            self.assertEqual(fixed, dangers.PUZZLES if after is not None else 0)
            if land < len(LANDS) - 1:
                self.assertEqual(bot.scene.phase, "done")
                bot.press(bot.scene.next_btn)
                bot.wait_for(scenes.MapScene)
        bot.wait_for(scenes.FinaleScene)
        self.assertEqual(journey.stars, len(LANDS) * QUESTIONS_PER_LAND + len(journey.dangers) * dangers.PUZZLES)
        self.assertEqual(journey.stars, total)
        self.assertEqual(journey.first_try, journey.stars - wrong)
        bot.run(3)
        bot.press(bot.scene.again)
        bot.wait_for(scenes.TitleScene)
        self.assertIsNone(bot.app.journey)

    def check_game(self, level, land, sc):
        """Check that a puzzle is played with the right game.

        Adding and taking away are played the same way in every land, as the
        level says. Comparing is always "compare". Times and sharing are played
        with the land's own game, but never "compare".

        Args:
            level: Which level: "easy", "medium" or "hard".
            land: Which land, counting from 0.
            sc: The land's screen, with the puzzle on its card.
        """
        q, game = sc.q, LAND_GAMES[land]
        where = f"{level} land {land}: {q}"
        if q.op in ("+", "-"):
            how, numbers = PLUS_MINUS[level]
            self.assertEqual(q.game, how, where)
            if how == "count":   # counted out with just these buttons, biggest first
                self.assertEqual(list(sc.game.plus), numbers, where)
            else:                # every one of these numbers to choose from
                self.assertEqual([b.tag for b in sc.game.choices], numbers, where)
        elif q.op == COMPARE:
            self.assertEqual(q.game, "compare", where)
        else:
            self.assertEqual(q.game, "pick" if game == "compare" else game, where)

    # The three levels, with an Uh-oh! in every land, and a wrong try at each of its puzzles.
    def test_easy_from_start_to_finish(self):
        """Easy can be played from the title to the ending."""
        self.play_whole_game("easy", uh_ohs=every_land(), oops=True)

    def test_medium_from_start_to_finish(self):
        """Medium can be played from the title to the ending."""
        self.play_whole_game("medium", uh_ohs=every_land(), oops=True)

    def test_hard_from_start_to_finish(self):
        """Hard can be played from the title to the ending."""
        self.play_whole_game("hard", uh_ohs=every_land(), oops=True)

    def test_adding_and_taking_away_in_every_land(self):
        """A whole game can be played with only adding and taking away."""
        self.play_whole_game("medium", ("+", "-"))           # counted out, even in the comparing land

    def test_nothing_but_comparing(self):
        """A whole game can be played with only comparing."""
        self.play_whole_game("hard", ("<>",), hints=True)    # big numbers: piles of blocks to compare

    def test_every_kind_of_puzzle(self):
        """A whole game can be played with all five kinds of puzzle."""
        self.play_whole_game("medium", KINDS, hints=True,    # pictures for some, blocks for others
                             uh_ohs=None)                    # (and the Uh-oh! moments the game picks)

    def test_nothing_but_times(self):
        """A whole game can be played with only times puzzles."""
        self.play_whole_game("hard", ("*",), hints=True)     # groups of blocks, or one pile when they will not fit

    def test_nothing_but_sharing(self):
        """A whole game can be played with only sharing puzzles."""
        self.play_whole_game("easy", ("/",), hints=True)     # groups of pictures, always out

    def test_wrong_answer_is_gentle(self):
        """A wrong answer brings help and another try, and costs nothing."""
        bot = Robot()
        bot.start("medium", "pick")
        bot.enter_land()
        sc = bot.scene
        question = sc.q
        self.assertFalse(sc.hint_on)             # medium starts without pictures
        wrong = bot.answer(right=False)
        bot.run(1)
        self.assertEqual(sc.phase, "ask")        # still the same question...
        self.assertIs(sc.q, question)
        self.assertFalse(wrong.enabled)          # ...that button is switched off...
        self.assertTrue(sc.hint_on)              # ...and the pictures to count appear
        self.assertEqual(bot.app.journey.stars, 0)
        bot.app.click(wrong.rect.center)         # clicking it again does nothing
        self.assertEqual(sc.tries, 1)
        bot.answer()
        self.assertEqual(bot.app.journey.stars, 1)
        self.assertEqual(bot.app.journey.first_try, 0)

    def test_every_wrong_button_then_the_right_one(self):
        """Trying every wrong button still leaves the right one to press."""
        for game in ("pick", "hop", "compare", "stars"):
            bot = Robot()
            bot.start("hard", game, ("<>",) if game == "compare" else None)   # "compare" is for comparing
            bot.enter_land()
            sc = bot.scene
            self.assertEqual(sc.q.game, game)
            for _ in range(len(sc.game.choices) - 1):
                bot.answer(right=False)
                bot.run(0.6)
            self.assertEqual(sc.phase, "ask", game)
            self.assertEqual(sum(b.enabled for b in sc.game.choices), 1, game)
            bot.answer()
            self.assertEqual(sc.solved, 1, game)

    def test_hint_button(self):
        """Asking for a hint shows things to count, and is no mistake."""
        bot = Robot()
        bot.start("hard")
        bot.enter_land()
        sc = bot.scene
        self.assertIsNotNone(sc.hint_btn)
        bot.press(sc.hint_btn)
        bot.run(1)
        self.assertTrue(sc.hint_on)
        self.assertEqual(sc.tries, 0)            # asking for a hint is not a mistake
        q = sc.q
        self.assertEqual(counted(sc), (q.a + q.b, 0) if q.op == "+" else (q.answer, q.b))

    def test_things_to_count_fit_on_the_card(self):
        """Things to count fit the card, from 1 + 1 up to 200 - 199."""
        # Pictures up to 20; bigger numbers get hundreds, tens and ones blocks.
        bot = Robot()
        bot.start("hard")
        bot.enter_land()
        sc = bot.scene
        sums = [(1, 1, "+"), (9, 8, "+"), (10, 10, "-"), (20, 20, "+"), (20, 13, "-"), (21, 4, "+"),
                (45, 5, "+"), (50, 23, "-"), (50, 50, "-"), (99, 99, "+"), (100, 100, "+"), (137, 48, "+"),
                (163, 78, "-"), (198, 99, "-"), (199, 1, "+"), (200, 1, "-"), (200, 199, "-")]
        for a, b, op in sums:
            q = Question(a, b, op, (0, 1, 2, 3))
            bot.app.journey.maker.make = lambda land, q=q: q
            sc.ask()
            where = f"{a} {op} {b}"
            self.assertEqual(counted(sc), (a + b, 0) if op == "+" else (a - b, b), where)
            pictures = all(cell[0] == "pic" for cell in sc.dots["cells"])
            self.assertEqual(pictures, max(a, b) <= 20, where)
            room = sc.CARD.w / 2 - 20
            for x, y, w, h, _ in sc.dots["boxes"]:
                self.assertTrue(-room <= x and x + w <= room, where)      # inside the card...
                self.assertLessEqual(h, 100, where)                       # ...between caption and sum
            self.assertLessEqual(sc._sum_width(sc.sum_size), sc.CARD.w - 100, where)
        # Comparing: two piles side by side, like adding, but with no "+" between them.
        for a, b in ((1, 1), (5, 3), (9, 10), (20, 20), (20, 18), (21, 20), (99, 100), (137, 150), (200, 175)):
            q = Question(a, b, "<>", ("<", "=", ">"), "compare")
            bot.app.journey.maker.make = lambda land, q=q: q
            sc.ask()
            sc.show_hint()
            bot.run(0.5)                                  # (drawn, too)
            where = f"{a} <> {b}"
            self.assertEqual(counted(sc), (a + b, 0), where)
            self.assertEqual(len(sc.dots["boxes"]), 2, where)
            self.assertIsNone(sc.dots["plus_x"], where)
            self.assertEqual(all(cell[0] == "pic" for cell in sc.dots["cells"]), max(a, b) <= 20, where)
            for x, y, w, h, _ in sc.dots["boxes"]:
                self.assertTrue(-room <= x and x + w <= room, where)
                self.assertLessEqual(h, 100, where)
            self.assertLessEqual(sc._sum_width(sc.sum_size), sc.CARD.w - 100, where)

    def test_easy_always_shows_pictures(self):
        """Easy shows the things to count without being asked."""
        bot = Robot()
        bot.start("easy")
        bot.enter_land()
        self.assertTrue(bot.scene.hint_on)
        self.assertIsNone(bot.scene.hint_btn)

    def test_typing_the_answer(self):
        """Answers can be typed, even those with several digits."""
        bot = Robot()
        bot.start("hard", "pick")
        bot.enter_land()
        for n in range(QUESTIONS_PER_LAND):       # hard has answers of two and three digits
            sc = bot.scene
            for char in str(sc.q.answer):
                bot.app.key(getattr(pygame, f"K_{char}"), char)
            bot.run(1.2)                          # long enough for the "is a second digit coming?" wait
            self.assertEqual(sc.solved, n + 1, f"typing {sc.q.answer} for {sc.q}")
            bot.wait_for_question()

    def test_typing_a_three_digit_answer(self):
        """The first digits of a long answer are not taken for the answer."""
        bot = Robot()
        bot.start("hard")
        q = Question(137, 48, "+", (183, 184, 185, 186))
        bot.app.journey.maker.make = lambda land: q
        bot.enter_land()
        for char in "18":
            bot.app.key(getattr(pygame, f"K_{char}"), char)
        self.assertEqual(bot.scene.solved, 0)     # "18" is not an answer yet...
        self.assertEqual(bot.scene.game.slot(), "18")   # (it stands in the sum while it is typed)
        bot.app.key(pygame.K_5, "5")
        self.assertEqual(bot.scene.solved, 1)     # ...but "185" is

    def test_typing_a_number_on_no_button_is_a_gentle_wrong_try(self):
        """Typing a number that is on no button is a gentle wrong try."""
        bot = Robot()
        bot.start("easy", "pick")                 # a few answer buttons to tap
        q = Question(3, 4, "+", (6, 7, 8))
        bot.app.journey.maker.make = lambda land: q
        bot.enter_land()
        sc = bot.scene
        self.assertEqual(sc.game.slot(), "?")
        bot.app.key(pygame.K_5, "5")              # 5 is on none of the buttons
        self.assertEqual((sc.phase, sc.solved, sc.tries, sc.typed), ("ask", 0, 1, ""))
        self.assertIn(sc.toast, TRY_AGAIN)        # a kind word...
        self.assertGreater(sc.toast_t, 0)
        self.assertTrue(sc.hint_on)               # ...the things to count...
        self.assertTrue(all(b.enabled for b in sc.game.choices))   # ...and nothing is switched off
        self.assertEqual(sc.game.slot(), "?")
        bot.app.key(pygame.K_8, "8")              # on a button, but not the answer: that button switches off
        self.assertEqual((sc.phase, sc.tries), ("ask", 2))
        self.assertFalse(next(b for b in sc.game.choices if b.tag == 8).enabled)
        bot.app.key(pygame.K_8, "8")              # typed again: one more try, just as gentle
        self.assertEqual((sc.phase, sc.tries), ("ask", 3))
        bot.app.key(pygame.K_7, "7")
        self.assertEqual((sc.phase, sc.solved), ("cheer", 1))
        self.assertEqual(bot.app.journey.first_try, 0)

    def test_typed_digits_wait_in_the_sum(self):
        """Digits show in the sum as they are typed."""
        bot = Robot()
        bot.start("hard", "pick")
        q = Question(137, 48, "+", (183, 184, 185, 186))
        bot.app.journey.maker.make = lambda land: q
        bot.enter_land()
        sc = bot.scene
        for char, shown in (("1", "1"), ("8", "18")):
            bot.app.key(getattr(pygame, f"K_{char}"), char)
            self.assertEqual(sc.game.slot(), shown)
            self.assertEqual(sc.tries, 0)
        bot.run(1.2)                              # the player stops at "18", on no button
        self.assertEqual((sc.phase, sc.tries, sc.game.slot()), ("ask", 1, "?"))
        for char in "185":
            bot.app.key(getattr(pygame, f"K_{char}"), char)
        self.assertEqual((sc.phase, sc.solved), ("cheer", 1))

    def test_typing_when_counting_out(self):
        """A typed number is counted out in the tray, and Enter checks it."""
        # Medium and Hard count out adding and taking away. Typing the answer
        # counts it out in the tray, and Enter checks it, like "Done".
        for level, q, too_big in (("medium", Question(23, 14, "+", (), "count"), "120"),
                                  ("hard", Question(163, 78, "-", (), "count"), "300")):
            bot = Robot()
            bot.start(level)
            bot.app.journey.maker.make = lambda land, q=q: q
            bot.enter_land()
            sc, game = bot.scene, bot.scene.game
            self.assertIs(sc.q, q)
            self.assertEqual(game.slot(), "?")
            bot.app.key(pygame.K_0, "0")
            self.assertEqual(game.slot(), "0")    # a typed 0 shows as 0, not "?"
            bot.run(1.2)
            for char in too_big:                  # more than the buttons can count out
                bot.app.key(getattr(pygame, f"K_{char}"), char)
            self.assertEqual((sc.phase, sc.tries, sc.typed, game.count), ("ask", 1, "", 0), level)
            self.assertIn(sc.toast, TRY_AGAIN, level)
            self.assertTrue(game.done_btn.enabled, level)   # "Done" shakes, but stays on
            self.assertGreater(game.done_btn.shake_t, 0, level)
            self.assertEqual(game.slot(), "?", level)
            answer = str(q.answer)
            for n, char in enumerate(answer):
                bot.app.key(getattr(pygame, f"K_{char}"), char)
                self.assertEqual(game.slot(), answer[:n + 1], level)   # it shows as it is typed...
            self.assertEqual(game.count, q.answer, level)              # ...and is counted out in the tray
            bot.run(1.2)
            self.assertEqual((game.slot(), game.count, sc.solved), (answer, q.answer, 0), level)   # until Enter
            bot.app.key(pygame.K_RETURN)
            self.assertEqual((sc.phase, sc.solved, sc.tries), ("cheer", 1, 1), level)

    def test_typing_again_straight_after_a_wrong_answer(self):
        """After Enter, the next digit typed begins a new number."""
        bot = Robot()
        bot.start("medium")
        q = Question(9, 6, "+", (), "count")
        bot.app.journey.maker.make = lambda land: q
        bot.enter_land()
        sc, game = bot.scene, bot.scene.game
        for char in "12":
            bot.app.key(getattr(pygame, f"K_{char}"), char)
        bot.app.key(pygame.K_RETURN)
        self.assertEqual((sc.phase, sc.tries, sc.typed), ("ask", 1, ""))
        self.assertEqual((game.count, game.slot()), (12, "12"))   # still in the tray, to be put right
        bot.run(0.2)                              # no waiting: straight on with another number
        for char, shown in (("1", "1"), ("5", "15")):
            bot.app.key(getattr(pygame, f"K_{char}"), char)
            self.assertEqual((game.slot(), sc.tries), (shown, 1))   # 15, not 1215
        bot.app.key(pygame.K_RETURN)
        self.assertEqual((sc.phase, sc.solved, sc.tries), ("cheer", 1, 1))

    def test_a_tap_straight_after_typing_is_not_lost(self):
        """Tapping "+1" or the rub-out button adds to what was typed."""
        bot = Robot()
        bot.start("medium")
        q = Question(9, 6, "+", (), "count")
        bot.app.journey.maker.make = lambda land: q
        bot.enter_land()
        bot.run(1)                                # (the buttons have all popped in)
        game = bot.scene.game
        for button, count in ((game.plus[1], 4), (game.undo_btn, 2)):
            bot.app.key(pygame.K_3, "3")
            bot.app.click(button.rect.center)
            self.assertEqual((game.count, game.slot()), (count, str(count)))
            bot.run(1.2)                          # the typing is over, and does not come back
            self.assertEqual((game.count, game.slot()), (count, str(count)))

    def test_pause_menu(self):
        """The pause menu freezes the game, and can carry on or stop it."""
        bot = Robot()
        bot.start("easy")
        bot.app.key(pygame.K_ESCAPE)
        self.assertIsNotNone(bot.app.menu)
        bot.run(0.3)
        bot.app.click(bot.scene.go_btn.rect.center)      # the game underneath is frozen
        self.assertIsInstance(bot.scene, scenes.MapScene)
        self.assertIsNone(bot.app._next)
        bot.app.click(bot.app.menu.keep.rect.center)
        self.assertIsNone(bot.app.menu)
        bot.app.key(pygame.K_ESCAPE)
        bot.app.click(bot.app.menu.home.rect.center)
        bot.wait_for(scenes.TitleScene)
        bot.app.key(pygame.K_ESCAPE)                     # Esc on the title screen quits
        self.assertFalse(bot.app.running)

    def test_sound_button(self):
        """The sound button and the M key switch the sound off and on."""
        bot = Robot()
        bot.run(0.5)
        self.assertFalse(bot.app.sounds.muted)
        bot.app.click(bot.app.sound_btn.rect.center)
        self.assertTrue(bot.app.sounds.muted)
        bot.app.key(pygame.K_m)
        self.assertFalse(bot.app.sounds.muted)

    def test_tapping_a_cat_makes_it_jump(self):
        """A cat that is tapped jumps, and comes down again."""
        bot = Robot()
        bot.run(0.5)
        cat = bot.scene.cats[0]
        bot.app.click((cat.x, cat.y - 60))
        self.assertEqual(cat.jumps, 1)
        bot.run(1.5)
        self.assertEqual(cat.jumps, 0)

    def test_full_screen_and_back(self):
        """F11 fills the whole screen, and goes back to a window."""
        bot = Robot()
        bot.run(0.1)
        bot.app._present()
        before = pygame.display.get_surface().get_size()
        bot.app.key(pygame.K_F11)
        self.assertTrue(bot.app.fullscreen)
        bot.run(0.1)
        bot.app._present()
        self.assertTrue(pygame.display.get_surface().get_rect().contains(bot.app.view))
        bot.app.key(pygame.K_F11)
        self.assertFalse(bot.app.fullscreen)
        bot.run(0.1)
        bot.app._present()
        self.assertEqual(pygame.display.get_surface().get_size(), before)

    def test_window_stretching(self):
        """The picture is never squashed, whatever shape the window is."""
        bot = Robot()
        for size in ((1920, 1080), (1000, 900), (640, 360), (W, H)):
            pygame.display.set_mode(size, pygame.RESIZABLE)
            bot.run(0.1)
            bot.app._present()
            view = bot.app.view
            self.assertAlmostEqual(view.w / view.h, W / H, delta=0.01)   # never squashed
            self.assertTrue(pygame.display.get_surface().get_rect().contains(view))
            for corner, want in ((view.topleft, (0, 0)), (view.bottomright, (W, H)), (view.center, (W / 2, H / 2))):
                got = bot.app._to_board(corner)
                self.assertAlmostEqual(got[0], want[0], delta=2)
                self.assertAlmostEqual(got[1], want[1], delta=2)


@unittest.skipIf(pygame is None, "pygame is not installed")
class UhOhTests(unittest.TestCase):
    """The "Uh-oh!" moments: something gets in the cats' way, and a few
    puzzles put it right (see dangers.py)."""

    def setUp(self):
        """Pick a place for the saved game, in a folder that is thrown away."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "saved_game.json")

    def wait_for_phase(self, bot, phase):
        """Wait until the land gets to one part of a puzzle.

        Args:
            bot: The robot that is playing.
            phase: Which part, such as "ask", "cheer" or "uhoh".

        Raises:
            AssertionError: The land never got to it.
        """
        for _ in range(600):
            if bot.scene.phase == phase:
                return
            bot.run(STEP)
        raise AssertionError(f"the land never got to {phase!r}; stuck on {bot.scene.phase!r}")

    def finish_land(self, bot):
        """Solve every puzzle left in this land, then go on to the map.

        Args:
            bot: The robot that is playing.
        """
        while bot.scene.phase != "done":
            bot.answer()
            bot.wait_for_question()
        bot.press(bot.scene.next_btn)
        bot.wait_for(scenes.MapScene)

    def stop_for_now_and_keep_going(self, bot):
        """Stop in the middle of a land, then come straight back to it.

        It is Esc, "Stop for now", then "Keep going!" and into the land again.

        Args:
            bot: The robot that is playing.

        Returns:
            The land's screen, which is a new one.
        """
        bot.app.key(pygame.K_ESCAPE)
        self.assertTrue(bot.app.menu.saved)
        bot.run(0.3)
        bot.app.click(bot.app.menu.home.rect.center)
        bot.wait_for(scenes.TitleScene)
        bot.press(bot.scene.resume_btn)
        bot.wait_for(scenes.MapScene)
        bot.press(bot.scene.go_btn)
        bot.wait_for(scenes.LandScene)
        return bot.scene

    def test_it_comes_and_is_put_right(self):
        """An Uh-oh! comes at its time, and its puzzles put it right."""
        key = LANDS[0]["key"]
        bot = Robot()
        bot.start("medium", dangers={key: 2})
        j = bot.app.journey
        bot.enter_land()
        sc = bot.scene
        bot.answer()
        bot.wait_for_question()
        self.assertIsNone(sc.danger)                     # not yet...
        self.assertFalse(sc.fixing)
        bot.answer()
        while sc.phase == "cheer":                       # ...it waits for the cats to land from their hop...
            bot.run(STEP)
        self.assertEqual(sc.phase, "uhoh")               # ...then comes
        self.assertFalse(any(cat.busy for cat in sc.cats))
        self.assertEqual(sc.shout, ("Uh-oh!", dangers.BY_LAND[key].line))
        self.assertEqual([cat.expr for cat in sc.cats], ["wow", "wow"])
        self.assertTrue(sc.danger.on and sc.danger.busy)
        self.assertEqual((sc.solved, j.fixed, j.stars), (2, 0, 2))
        bot.wait_for_question()
        self.assertTrue(sc.fixing)
        self.assertFalse(sc.danger.busy)                 # it has all come before its first puzzle
        self.assertGreaterEqual(sc.shout_t, sc.SHOUT)    # and the banner has gone
        for step in range(1, dangers.PUZZLES + 1):
            bot.answer()
            self.assertEqual((sc.solved, j.fixed, sc.danger.steps, j.stars), (2, step, step, 2 + step))
            bot.run(1.0)                                 # the cats cheer where they stand
            self.assertAlmostEqual(sc.follower.x, art.STONES[2][0], delta=1)
            self.assertAlmostEqual(sc.leader.x, art.STONES[3][0], delta=1)
            if step < dangers.PUZZLES:
                bot.wait_for_question()
                self.assertTrue(sc.fixing)
        self.wait_for_phase(bot, "hooray")               # put right: the happy ending
        self.assertEqual(sc.shout, ("Hooray!", dangers.BY_LAND[key].cheer))
        bot.wait_for_question()
        self.assertFalse(sc.danger.busy)                 # the next puzzle waited for it to finish
        self.assertFalse(sc.danger.on or sc.fixing)
        self.assertEqual(sc.solved, 2)
        self.finish_land(bot)                            # and the land carries on, every puzzle of it
        every = QUESTIONS_PER_LAND + dangers.PUZZLES
        self.assertEqual((j.land, j.stars, j.first_try), (1, every, every))

    def test_a_wrong_answer_does_not_make_it_worse(self):
        """Wrong answers and waiting change nothing about an Uh-oh!."""
        bot = Robot()
        bot.start("easy", "pick", dangers={LANDS[0]["key"]: 1})
        bot.enter_land()
        sc = bot.scene
        bot.answer()
        bot.wait_for_question()
        for _ in range(len(sc.game.choices) - 1):
            bot.answer(right=False)
            bot.run(3)                                   # no hurry
            self.assertEqual((sc.phase, sc.danger.steps, bot.app.journey.fixed), ("ask", 0, 0))
        bot.answer()
        self.assertEqual((sc.danger.steps, bot.app.journey.stars, bot.app.journey.first_try), (1, 2, 1))

    def test_hints_and_typing_put_it_right_too(self):
        """The hint and the keyboard work in an Uh-oh! as they always do."""
        bot = Robot()
        bot.start("hard", "pick", dangers={LANDS[0]["key"]: 1})
        bot.enter_land()
        sc = bot.scene
        bot.answer()
        bot.wait_for_question()
        self.assertTrue(sc.fixing)
        bot.press(sc.hint_btn)
        bot.run(0.5)
        self.assertEqual((sc.hint_on, sc.tries), (True, 0))
        for char in str(sc.q.answer):
            bot.app.key(getattr(pygame, f"K_{char}"), char)
        bot.run(1.2)
        self.assertEqual((sc.solved, bot.app.journey.fixed, sc.danger.steps), (1, 1, 1))

    def test_counting_out_puts_it_right_too(self):
        """The puzzles of an Uh-oh! can be counted out."""
        bot = Robot()
        bot.start("medium", kinds=("+", "-"), dangers={LANDS[1]["key"]: 3})
        bot.enter_land()
        self.finish_land(bot)
        bot.enter_land()
        sc = bot.scene
        for _ in range(3):
            bot.answer()
            bot.wait_for_question()
        self.assertTrue(sc.fixing)
        self.assertEqual(sc.q.game, "count")
        bot.answer(right=False)                          # one short: "Done" says try again
        bot.run(0.6)
        self.assertEqual((sc.phase, sc.tries, bot.app.journey.fixed), ("ask", 1, 0))
        bot.answer()
        self.assertEqual((bot.app.journey.fixed, sc.danger.steps), (1, 1))

    def test_its_puzzles_on_the_stars_leave_the_picture_alone(self):
        """The star picture waits while an Uh-oh! is put right."""
        bot = Robot()
        bot.start("medium", "stars", dangers={LANDS[0]["key"]: 2})
        bot.enter_land()
        sc = bot.scene
        game = sc.game
        for _ in range(2):
            bot.answer()
            bot.wait_for_question()
        for _ in range(dangers.PUZZLES):
            self.assertTrue(sc.fixing)
            self.assertEqual(sc.q.game, "stars")
            right = next(b for b in game.choices if b.tag == sc.q.answer)
            self.assertNotIn(game.spots.index(right.rect.center), game.path)   # a spare star, not one of the picture
            bot.answer()
            bot.run(1)
            self.assertEqual(game.lit, game.path[:2])    # no new star in the picture
            bot.wait_for_question()
        right = next(b for b in game.choices if b.tag == sc.q.answer)
        self.assertEqual(right.rect.center, game.spots[game.path[2]])   # then the picture carries on
        bot.answer()
        self.assertEqual(game.lit, game.path[:3])

    def test_pausing_in_the_middle_of_one(self):
        """The pause menu freezes an Uh-oh! as it comes."""
        bot = Robot()
        bot.start("easy", dangers={LANDS[0]["key"]: 1})
        bot.enter_land()
        sc = bot.scene
        bot.answer()
        self.wait_for_phase(bot, "uhoh")
        bot.app.key(pygame.K_ESCAPE)
        shout_t, come_t = sc.shout_t, sc.danger.come_t
        bot.run(1)
        self.assertEqual((sc.shout_t, sc.danger.come_t, sc.phase), (shout_t, come_t, "uhoh"))   # all frozen
        bot.app.click(bot.app.menu.keep.rect.center)
        bot.wait_for_question()
        self.assertTrue(sc.fixing)

    def test_stopping_for_now_and_coming_back_to_it(self):
        """A half-finished Uh-oh! is still half finished another day."""
        first, second = LANDS[0]["key"], LANDS[1]["key"]
        bot = Robot(self.path)
        bot.start("hard", dangers={first: 1, second: 3})
        bot.enter_land()
        self.finish_land(bot)
        bot.enter_land()
        sc = bot.scene
        for _ in range(3):
            bot.answer()
            bot.wait_for_question()
        bot.answer()                                     # one of its puzzles solved
        bot.wait_for_question()
        game = SaveFile(self.path).load()
        self.assertEqual((game["land"], game["solved"], game["fixed"], game["dangers"]),
                         (1, 3, 1, {first: 1, second: 3}))
        stars = QUESTIONS_PER_LAND + dangers.PUZZLES + 4
        self.assertEqual(bot.app.journey.stars, stars)

        sc = self.stop_for_now_and_keep_going(bot)       # another day
        j = bot.app.journey
        self.assertEqual((j.land, j.solved, j.fixed, j.stars, j.first_try), (1, 3, 1, stars, stars))
        self.assertEqual(j.dangers, {first: 1, second: 3})
        bot.wait_for_question()
        self.assertTrue(sc.fixing)                       # just where it was...
        self.assertEqual(sc.danger.steps, 1)             # ...one step of it done
        self.assertTrue(sc.danger.on)
        self.assertIsNone(sc.shout)                      # (no "Uh-oh!" again)
        self.assertAlmostEqual(sc.follower.x, art.STONES[3][0], delta=1)
        self.assertAlmostEqual(sc.leader.x, art.STONES[4][0], delta=1)
        self.finish_land(bot)
        self.assertEqual(j.stars, 2 * (QUESTIONS_PER_LAND + dangers.PUZZLES))
        game = SaveFile(self.path).load()
        self.assertEqual((game["land"], game["solved"], game["fixed"]), (2, 0, 0))

    def test_coming_back_before_any_of_its_puzzles_are_solved(self):
        """An Uh-oh! that had only just come arrives again another day."""
        bot = Robot(self.path)
        bot.start("medium", dangers={LANDS[0]["key"]: 2})
        bot.enter_land()
        bot.answer()
        bot.wait_for_question()
        bot.answer()
        self.wait_for_phase(bot, "uhoh")
        game = SaveFile(self.path).load()
        self.assertEqual((game["solved"], game["fixed"]), (2, 0))
        sc = self.stop_for_now_and_keep_going(bot)       # stopped as it came
        self.wait_for_phase(bot, "uhoh")                 # it comes again, "Uh-oh!" and all
        self.assertEqual(sc.shout[0], "Uh-oh!")
        bot.wait_for_question()
        self.assertEqual((sc.fixing, sc.danger.steps), (True, 0))

    def test_one_in_the_last_land_then_the_end(self):
        """An Uh-oh! just before the last puzzle still leads to the ending."""
        key = LANDS[-1]["key"]
        SaveFile(self.path).store(dict(level="easy", kinds=("+", "-", "<>"), land=len(LANDS) - 1,
                                       solved=QUESTIONS_PER_LAND - 2, first_try=3, here=[], asked=[],
                                       dangers={LANDS[0]["key"]: 1, key: QUESTIONS_PER_LAND - 1}, fixed=0))
        bot = Robot(self.path)
        bot.wait_for(scenes.TitleScene)
        bot.press(bot.scene.resume_btn)
        bot.wait_for(scenes.MapScene)
        j = bot.app.journey
        self.assertEqual(j.stars, len(LANDS) * QUESTIONS_PER_LAND - 2 + dangers.PUZZLES)   # the first land's too
        bot.enter_land()
        sc = bot.scene
        bot.answer()
        self.wait_for_phase(bot, "uhoh")
        for _ in range(dangers.PUZZLES):
            bot.wait_for_question()
            self.assertTrue(sc.fixing)
            bot.answer()
            self.assertEqual(SaveFile(self.path).load()["fixed"], j.fixed)   # saved after every one
        self.wait_for_phase(bot, "hooray")
        bot.wait_for_question()
        self.assertEqual(j.solved, QUESTIONS_PER_LAND - 1)
        bot.answer()                                     # the very last puzzle
        self.assertIsNone(SaveFile(self.path).load())    # the adventure is over
        bot.wait_for(scenes.FinaleScene)
        self.assertEqual(j.stars, len(LANDS) * QUESTIONS_PER_LAND + 2 * dangers.PUZZLES)
        self.assertEqual(j.first_try, 3 + 2 + dangers.PUZZLES)


@unittest.skipIf(pygame is None, "pygame is not installed")
class SavedGameTests(unittest.TestCase):
    def setUp(self):
        """Pick a place for the saved game, in a folder that is thrown away."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "saved_game.json")

    def saved(self):
        """Read the saved game.

        Returns:
            What is in it, or None if there is none.
        """
        return SaveFile(self.path).load()

    def save(self, **game):
        """Save a game for the robot to carry on with.

        Args:
            **game: What is in it (see SaveFile in saves.py). Anything left out
                is filled in, except the level, the land and the puzzles solved.
        """
        self.assertTrue(SaveFile(self.path).store(dict(dict(kinds=("+", "-", "<>"), first_try=0, here=[], asked=[],
                                                            dangers={}, fixed=0), **game)))

    def stop_for_now(self, bot):
        """Press Esc, then "Stop for now".

        Args:
            bot: The robot that is playing.
        """
        bot.app.key(pygame.K_ESCAPE)
        bot.run(0.3)
        bot.app.click(bot.app.menu.home.rect.center)

    def test_saving_and_carrying_on(self):
        """A game is saved as it goes, and carries on where it stopped."""
        bot = Robot(self.path)
        bot.start("medium")
        bot.enter_land()
        self.assertIsNone(self.saved())                  # nothing worth saving yet
        self.assertFalse(bot.app.journey.saved)
        bot.answer(right=False)
        bot.run(0.6)
        self.assertIsNone(self.saved())                  # a wrong answer is not progress
        for _ in range(2):
            bot.answer()
            bot.wait_for_question()
        game = self.saved()
        self.assertEqual((game["level"], game["land"], game["solved"], game["first_try"]), ("medium", 0, 2, 1))
        self.assertEqual(game["kinds"], default_kinds())
        self.assertEqual(len(game["here"]), 2)
        self.assertTrue(bot.app.journey.saved)

        bot = Robot(self.path)                           # another day...
        bot.wait_for(scenes.TitleScene)
        title = bot.scene
        self.assertEqual(title.level_btns, [])           # ...the title offers the saved game
        self.assertIn("2 stars", title.resume_btn.sub)
        self.assertIn(LANDS[0]["name"], title.resume_btn.sub)
        bot.press(title.resume_btn)
        bot.wait_for(scenes.MapScene)                    # straight to the map: no story this time
        j = bot.app.journey
        self.assertEqual((j.level, j.land, j.solved, j.stars, j.first_try), ("medium", 0, 2, 2, 1))
        self.assertEqual(j.maker.memory()["here"], game["here"])
        bot.enter_land()
        sc = bot.scene
        self.assertEqual(sc.solved, 2)
        self.assertEqual(sc.shown_stars, 2)
        self.assertAlmostEqual(sc.follower.x, art.STONES[2][0], delta=1)   # the cats are where they had got to
        self.assertAlmostEqual(sc.leader.x, art.STONES[3][0], delta=1)
        for _ in range(QUESTIONS_PER_LAND - 2):
            bot.answer()
            bot.wait_for_question()
        self.assertEqual(sc.phase, "done")
        game = self.saved()                              # a finished land is saved as the start of the next
        self.assertEqual((game["land"], game["solved"], game["here"]), (1, 0, []))
        self.assertEqual(len(game["asked"]), QUESTIONS_PER_LAND)
        bot.press(sc.next_btn)
        bot.wait_for(scenes.MapScene)
        self.assertEqual((bot.app.journey.land, bot.app.journey.solved), (1, 0))

    def test_carrying_on_asks_the_same_kinds_of_puzzle(self):
        """A game that is carried on asks the kinds it started with."""
        bot = Robot(self.path)
        bot.start("easy", kinds=("/", "*"))
        bot.enter_land()
        bot.answer()
        self.assertEqual(self.saved()["kinds"], ("*", "/"))
        bot = Robot(self.path)                           # another day
        bot.wait_for(scenes.TitleScene)
        bot.press(bot.scene.resume_btn)
        bot.wait_for(scenes.MapScene)
        self.assertEqual(bot.app.journey.kinds, ("*", "/"))
        bot.enter_land()
        self.assertEqual(bot.scene.q.op, plan(("*", "/"), LAND_GAMES)[0][0])

    def test_a_game_saved_by_an_older_version_is_not_offered(self):
        """A game saved by an older version is not there to carry on with."""
        with open(self.path, "w") as f:                  # as it was written then: no Uh-oh! moments in it
            json.dump(dict(version=2, level="medium", kinds=["+", "-"], land=3, solved=2, first_try=2,
                           here=[[29, "-", 4], [33, "-", 3]], asked=[[20, "+", 5], [29, "-", 4], [33, "-", 3]]), f)
        bot = Robot(self.path)
        bot.wait_for(scenes.TitleScene)
        self.assertIsNone(bot.scene.resume_btn)          # a new game it is
        self.assertEqual(len(bot.scene.level_btns), 3)

    def test_finishing_the_adventure_forgets_the_saved_game(self):
        """Once the adventure is over, there is nothing to carry on with."""
        self.save(level="easy", land=len(LANDS) - 1, solved=QUESTIONS_PER_LAND - 1, first_try=3)
        bot = Robot(self.path)
        bot.wait_for(scenes.TitleScene)
        bot.press(bot.scene.resume_btn)
        bot.wait_for(scenes.MapScene)
        bot.enter_land()
        bot.answer()
        self.assertIsNone(self.saved())
        self.assertFalse(os.path.exists(self.path))
        bot.wait_for(scenes.FinaleScene)
        j = bot.app.journey
        self.assertEqual((j.stars, j.first_try), (len(LANDS) * QUESTIONS_PER_LAND, 4))
        bot.run(3)
        bot.press(bot.scene.again)
        bot.wait_for(scenes.TitleScene)
        self.assertIsNone(bot.scene.resume_btn)          # nothing to carry on with: pick a level
        self.assertEqual(len(bot.scene.level_btns), 3)
        self.assertIsNone(bot.scene.back_btn)

    def test_a_new_game_keeps_the_old_one_until_its_first_star(self):
        """The old game is safe until the new one has a star."""
        self.save(level="hard", land=2, solved=1, first_try=7)
        bot = Robot(self.path)
        bot.wait_for(scenes.TitleScene)
        title = bot.scene
        bot.press(title.new_btn)
        self.assertEqual(len(title.level_btns), 3)
        self.assertIsNone(title.resume_btn)
        bot.press(title.back_btn)                        # changed my mind
        self.assertEqual(title.level_btns, [])
        self.assertIsNotNone(title.resume_btn)
        bot.start("easy")                                # no, really: a new game
        bot.enter_land()
        self.assertEqual(self.saved()["level"], "hard")  # the old game is still there...
        bot.answer()
        game = self.saved()                              # ...until the new one gets a star
        self.assertEqual((game["level"], game["land"], game["solved"]), ("easy", 0, 1))

    def test_a_damaged_save_is_ignored(self):
        """A damaged saved game is ignored, and a good one replaces it."""
        with open(self.path, "w") as f:
            f.write("{oops")
        bot = Robot(self.path)
        bot.wait_for(scenes.TitleScene)
        self.assertIsNone(bot.scene.resume_btn)
        bot.start("easy")
        bot.enter_land()
        bot.answer()
        self.assertEqual(self.saved()["solved"], 1)      # and a good one takes its place

    def test_stopping_for_now_and_coming_back(self):
        """"Stop for now" goes to the title screen, and Enter carries on."""
        bot = Robot(self.path)
        bot.start("easy")
        bot.enter_land()
        bot.app.key(pygame.K_ESCAPE)
        self.assertFalse(bot.app.menu.saved)             # nothing saved yet, so the menu does not say so
        bot.app.key(pygame.K_ESCAPE)
        bot.answer()
        bot.wait_for_question()
        bot.app.key(pygame.K_ESCAPE)
        self.assertTrue(bot.app.menu.saved)
        bot.run(0.3)
        bot.app.click(bot.app.menu.home.rect.center)     # "Stop for now"
        bot.wait_for(scenes.TitleScene)
        resume = bot.scene.resume_btn
        self.assertIn("1 star ", resume.sub + " ")       # one star, not "1 stars"
        for _ in range(100):
            if resume.hit(resume.rect.center):
                break
            bot.run(STEP)
        bot.app.key(pygame.K_RETURN)                     # Enter carries on, like the button
        bot.wait_for(scenes.MapScene)
        self.assertEqual(bot.app.journey.stars, 1)

    def test_stopping_while_a_typed_answer_is_waiting(self):
        """An answer typed just before "Stop for now" still counts."""
        bot = Robot(self.path)
        bot.start("easy")
        q = Question(3, 2, "-", tuple(range(11)), "hop")
        bot.app.journey.maker.make = lambda land: q
        bot.enter_land()
        bot.app.key(pygame.K_1, "1")                     # it could be the start of 10, so the game waits a moment
        bot.run(0.6)
        self.assertEqual(bot.scene.solved, 0)
        self.stop_for_now(bot)                           # the wait ends as the screen fades away
        bot.wait_for(scenes.TitleScene)
        self.assertIsNone(bot.app.journey)
        self.assertEqual(self.saved()["solved"], 1)
        self.assertIn("1 star ", bot.scene.resume_btn.sub + " ")

    def test_stopping_after_the_very_last_answer_goes_to_the_ending(self):
        """There is no coming back to the ending, so it is not skipped."""
        last = dict(level="easy", land=len(LANDS) - 1, solved=QUESTIONS_PER_LAND - 1)
        for typed in (False, True):                      # the last answer tapped, or typed and still waiting
            self.save(**last)
            bot = Robot(self.path)
            bot.wait_for(scenes.TitleScene)
            bot.press(bot.scene.resume_btn)
            bot.wait_for(scenes.MapScene)
            q = Question(3, 2, "-", tuple(range(11)), "hop")
            bot.app.journey.maker.make = lambda land: q
            bot.enter_land()
            if typed:
                bot.app.key(pygame.K_1, "1")
                bot.run(0.6)
            else:
                bot.answer()
                bot.run(0.5)
            self.assertEqual(bot.app.journey.finished, not typed)
            self.stop_for_now(bot)
            bot.wait_for(scenes.FinaleScene)
            self.assertIsNone(self.saved())
            self.assertEqual(bot.app.journey.stars, len(LANDS) * QUESTIONS_PER_LAND)
            self.stop_for_now(bot)                       # from the ending, it goes to the title screen
            bot.wait_for(scenes.TitleScene)
            self.assertIsNone(bot.app.journey)
            self.assertIsNone(bot.scene.resume_btn)

    def test_enter_on_the_number_pad(self):
        """Enter on the number pad does all that the other Enter does."""
        def enter_when_ready(button):
            """Wait for a button to be ready, then press Enter.

            Args:
                button: The button that Enter stands for.
            """
            for _ in range(600):
                if button.hit(button.rect.center) and bot.app._next is None:
                    break
                bot.run(STEP)
            bot.app.key(pygame.K_KP_ENTER, "\r")

        bot = Robot()
        bot.wait_for(scenes.TitleScene)
        bot.press(bot.scene.level_btns[0])
        bot.wait_for(scenes.StoryScene)
        for _ in bot.scene.pages:                        # through the story...
            enter_when_ready(bot.scene.next_btn)
        bot.wait_for(scenes.MapScene)

        self.save(level="medium", kinds=("+",), land=0, solved=QUESTIONS_PER_LAND - 1)
        bot = Robot(self.path)
        bot.wait_for(scenes.TitleScene)
        enter_when_ready(bot.scene.resume_btn)           # ..."Keep going!"...
        bot.wait_for(scenes.MapScene)
        enter_when_ready(bot.scene.go_btn)               # ...into the land...
        bot.wait_for(scenes.LandScene)
        bot.wait_for_question()
        sc = bot.scene
        for char in str(sc.q.answer):
            bot.app.key(getattr(pygame, f"K_KP{char}"), char)
        bot.app.key(pygame.K_KP_ENTER, "\r")             # ...to check the answer...
        self.assertEqual((sc.phase, sc.solved, sc.tries), ("cheer", QUESTIONS_PER_LAND, 0))
        bot.wait_for_question()
        enter_when_ready(sc.next_btn)                    # ...and on to the next land
        bot.wait_for(scenes.MapScene)
        self.assertEqual(bot.app.journey.land, 1)

    def test_without_a_save_file_nothing_is_saved(self):
        """With nowhere to save, the menu does not say the game is saved."""
        bot = Robot()
        bot.start("easy")
        bot.enter_land()
        bot.answer()
        self.assertFalse(bot.app.journey.saved)
        bot.app.key(pygame.K_ESCAPE)
        self.assertFalse(bot.app.menu.saved)


@unittest.skipIf(pygame is None, "pygame is not installed")
class DressUpTests(unittest.TestCase):
    HAT, TIE = "party_hat", "bow_tie"

    def setUp(self):
        """Pick a place to save, and find the cheapest and dearest clothes."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "saved_game.json")
        self.cheap = min(PRICES, key=PRICES.get)
        self.dear = max(PRICES, key=PRICES.get)

    def test_every_right_answer_earns_a_star_to_spend(self):
        """A right answer earns a star, which is saved straight away."""
        bot = Robot(self.path)
        bot.start("medium")
        self.assertFalse(bot.scene.shop_btn.tempting)    # nothing to spend yet
        bot.enter_land()
        bot.answer(right=False)
        bot.run(0.6)
        self.assertEqual(bot.app.wardrobe.stars, 0)
        bot.answer()
        self.assertEqual(bot.app.wardrobe.stars, 1)
        self.assertEqual(Wardrobe(beside(self.path)).stars, 1)           # written down straight away
        bot.wait_for_question()
        for _ in range(QUESTIONS_PER_LAND - 1):
            bot.answer()
            bot.wait_for_question()
        self.assertEqual(bot.scene.shown_stars, QUESTIONS_PER_LAND)
        bot.press(bot.scene.next_btn)
        bot.wait_for(scenes.MapScene)
        self.assertEqual(bot.scene.shop_btn.tempting, PRICES[self.cheap] <= QUESTIONS_PER_LAND)

    def test_trying_things_on_is_free(self):
        """Clothes can be tried on for nothing, and are not kept."""
        bot = Robot()
        shop = bot.open_shop()
        pumpkin, pepper = shop.cats
        tile = bot.tile(self.dear)
        self.assertEqual(tile.state, "dear")
        bot.press(tile)
        self.assertEqual((pumpkin.wearing, pepper.wearing), ((self.dear,), ()))   # Pumpkin tries it on...
        self.assertEqual(tile.state, "trying")
        self.assertIsNone(shop.buy_btn)                  # ...but with no stars there is no buying it
        shop.buy()
        self.assertEqual(bot.app.wardrobe.owned, set())
        bot.press(shop.tabs[1])                          # Pepper wants a go
        self.assertIs(shop.who, pepper)
        self.assertEqual((pumpkin.wearing, pepper.wearing), ((), (self.dear,)))
        bot.press(tile)                                  # a second tap puts it back on the shelf
        self.assertEqual(pepper.wearing, ())
        self.assertEqual(tile.state, "dear")
        bot.press(tile)
        bot.press(shop.done_btn)
        bot.wait_for(scenes.TitleScene)                  # back where we came from, and
        self.assertEqual([cat.wearing for cat in bot.scene.cats], [(), ()])   # what was tried on stayed behind

    def test_buying_and_wearing(self):
        """Clothes that are bought are worn everywhere, by either cat."""
        hat, tie = self.HAT, self.TIE
        bot = Robot(self.path)
        w = bot.app.wardrobe
        w.earn(PRICES[hat] + PRICES[tie] + 1)
        bot.start("easy")
        self.assertTrue(bot.scene.shop_btn.tempting)
        shop = bot.open_shop()
        pumpkin, pepper = shop.cats
        bot.press(bot.tile(hat))
        self.assertEqual(w.owned, set())                 # trying it on is not buying it
        bot.press(shop.buy_btn)
        self.assertEqual((w.stars, w.owned), (PRICES[tie] + 1, {hat}))
        self.assertEqual((pumpkin.wearing, pepper.wearing), ((hat,), ()))
        self.assertEqual(bot.tile(hat).state, "on")
        self.assertEqual(shop.owing, PRICES[hat])        # the stars are still to fly out of the counter
        bot.run(2)
        self.assertEqual((shop.owing, shop.flying), (0, []))
        self.assertFalse(shop.buy_btn.hit(shop.buy_btn.rect.center))     # nothing left to buy just now

        bot.app.click((pepper.x, pepper.y - 60))         # tapping a cat chooses it
        self.assertIs(shop.who, pepper)
        self.assertEqual(bot.tile(hat).state, "owned")   # ours, but Pepper has not got it on
        bot.press(bot.tile(hat))                         # both cats can wear it: no paying twice
        self.assertEqual((pumpkin.wearing, pepper.wearing), ((hat,), (hat,)))
        self.assertEqual(w.stars, PRICES[tie] + 1)
        bot.press(bot.tile(hat))                         # tapped again, it comes off
        self.assertEqual((pumpkin.wearing, pepper.wearing), ((hat,), ()))
        bot.press(bot.tile(tie))
        bot.press(shop.buy_btn)
        self.assertEqual(pepper.wearing, (tie,))
        self.assertEqual(w.stars, 1)

        bot.press(shop.done_btn)
        bot.wait_for(scenes.MapScene)                    # back to the map, dressed up
        self.assertEqual([cat.wearing for cat in bot.scene.cats], [(hat,), (tie,)])
        bot.enter_land()
        self.assertEqual((bot.scene.leader.wearing, bot.scene.follower.wearing), ((hat,), (tie,)))
        self.assertEqual(bot.scene.shown_stars, 1)
        bot.answer()
        bot.wait_for_question()
        self.assertEqual(bot.scene.shown_stars, 2)       # spent stars are spent; new ones still arrive
        self.assertEqual(bot.app.journey.stars, 1)

        bot = Robot(self.path)                           # another day, the cats are still dressed
        bot.wait_for(scenes.TitleScene)
        self.assertEqual([cat.wearing for cat in bot.scene.cats], [(hat,), (tie,)])
        self.assertEqual((bot.app.wardrobe.stars, bot.app.wardrobe.owned), (2, {hat, tie}))
        self.assertIn("2 stars", bot.scene.resume_btn.sub)

    def test_too_dear(self):
        """Something one star too dear cannot be bought."""
        bot = Robot()
        w = bot.app.wardrobe
        w.earn(PRICES[self.dear] - 1)
        shop = bot.open_shop()
        bot.press(bot.tile(self.cheap))
        buy = shop.buy_btn
        self.assertTrue(buy.enabled)
        bot.press(bot.tile(self.dear))                   # one star short
        self.assertFalse(buy.enabled)                    # the button goes away...
        bot.run(0.5)
        bot.app.click(buy.rect.center)                   # ...and a tap where it was does nothing
        shop.buy()
        self.assertEqual((w.stars, w.owned), (PRICES[self.dear] - 1, set()))
        bot.press(bot.tile(self.cheap))                  # the cheap thing can still be bought
        bot.press(shop.buy_btn)
        self.assertEqual(w.owned, {self.cheap})

    def test_esc_leaves_the_shop(self):
        """Esc leaves the shop, instead of pausing."""
        bot = Robot()
        bot.start("easy")
        bot.open_shop()
        bot.app.key(pygame.K_ESCAPE)
        self.assertIsNone(bot.app.menu)                  # no pause menu: here Esc means "Done"
        bot.wait_for(scenes.MapScene)
        bot.app.key(pygame.K_ESCAPE)                     # on the map it pauses, as before
        self.assertIsNotNone(bot.app.menu)

    def test_stars_and_clothes_outlast_the_adventure(self):
        """Stars and clothes are kept when the adventure is over."""
        # A game saved before there was a shop: the stars in it are there to spend.
        almost = len(LANDS) * QUESTIONS_PER_LAND - 1
        SaveFile(self.path).store(dict(level="easy", kinds=("+", "-", "<>"), land=len(LANDS) - 1,
                                       solved=QUESTIONS_PER_LAND - 1, first_try=0, here=[], asked=[],
                                       dangers={}, fixed=0))
        bot = Robot(self.path)
        w = bot.app.wardrobe
        self.assertEqual(w.stars, almost)
        self.assertTrue(w.buy(self.cheap) and w.put_on("pepper", self.cheap))
        bot.wait_for(scenes.TitleScene)
        bot.press(bot.scene.resume_btn)
        bot.wait_for(scenes.MapScene)
        bot.enter_land()
        bot.answer()
        bot.wait_for(scenes.FinaleScene)
        self.assertEqual(bot.scene.cats[1].wearing, (self.cheap,))
        bot.run(3)
        bot.press(bot.scene.again)
        bot.wait_for(scenes.TitleScene)
        self.assertFalse(os.path.exists(self.path))      # the adventure is over and forgotten...
        left = almost + 1 - PRICES[self.cheap]
        bot = Robot(self.path)                           # ...but not the stars, nor the clothes
        self.assertEqual((bot.app.wardrobe.stars, bot.app.wardrobe.owned), (left, {self.cheap}))
        self.assertEqual(bot.scene.cats[1].wearing, (self.cheap,))
        bot.start("hard")                                # and a new game does not start them again
        bot.enter_land()
        bot.answer()
        self.assertEqual(Wardrobe(beside(self.path)).stars, left + 1)

    def test_every_outfit_can_be_drawn(self):
        """Everything to wear can be drawn, on either cat at any size."""
        Robot()
        board = pygame.Surface((W, H))
        self.assertEqual(set(art._CLOTHES), set(ITEMS))
        outfits = [(name,) for name in ITEMS] + [("cloak", "medal", "star_glasses", "crown")]
        for outfit in outfits:
            for kind, flip in (("pumpkin", True), ("pepper", False)):
                for scale in (0.36, 0.68, 1.05, 1.3):                    # as small as on the map, as big as in the story
                    art.draw_cat(board, kind, "happy", 2, 640, 600, scale, flip, wearing=outfit)
                    art.draw_cat(board, kind, "open", -3, 640, 600, scale, flip, 1.07, 0.9, wearing=outfit)
        for name in ITEMS:
            icon = art.clothing_icon(name, 120, 76)
            self.assertTrue(icon.get_width() <= 120 and icon.get_height() <= 76, name)
            self.assertGreater(icon.get_bounding_rect().w, 20, name)     # there is something to see
            for part, painter in enumerate(art._CLOTHES[name]):
                if painter:
                    x, y, w, h = art._clothing_box(name, part)
                    self.assertGreaterEqual(y, -50, name)                # no hat so tall it pokes into the title
                    self.assertLessEqual(y + h, art.CAT_FEET + 6, name)  # nothing hangs below the feet
                    self.assertTrue(-20 <= x and x + w <= art.CAT_W + 10, name)


@unittest.skipIf(pygame is None, "pygame is not installed")
class TreehouseTests(unittest.TestCase):
    LAMP, BED = "lantern", "royal_bed"           # a cheap light, and the dearest bed

    def setUp(self):
        """Pick a place for the saved game, in a folder that is thrown away."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name
        self.path = os.path.join(self.home, "saved_game.json")

    def test_the_way_in_and_out(self):
        """The treehouse leads back to the screen it was opened from."""
        bot = Robot()
        bot.wait_for(scenes.TitleScene)
        self.assertFalse(bot.scene.treehouse_btn.tempting)   # nothing to spend yet
        house = bot.open_treehouse()
        self.assertEqual(house.sign, "Our Treehouse")        # nobody's name to put on it
        self.assertEqual(house.empty(), list(SPOTS))         # a sparkle on every spot
        bot.press(house.done_btn)
        bot.wait_for(scenes.TitleScene)                      # back where we came from
        bot.app.wardrobe.earn(min(TREEHOUSE_PRICES.values()))
        bot.start("easy")
        self.assertTrue(bot.scene.treehouse_btn.tempting)    # a star bounces: there is something to buy
        bot.open_treehouse()
        bot.press(bot.scene.done_btn)
        bot.wait_for(scenes.MapScene)

    def test_every_sparkle_opens_its_tray(self):
        """Tapping a spot brings up its tray, and tapping away shuts it."""
        bot = Robot()
        bot.wait_for(scenes.TitleScene)
        house = bot.open_treehouse()
        for spot in SPOTS:
            bot.app.move(art.SPOT_AREAS[spot][1])
            self.assertTrue(bot.app._hand, spot)             # the hand says "tap here"
            bot.tap_spot(spot)                               # no cat and no other spot is in the way
            self.assertEqual(house.spot, spot)
            self.assertEqual([t.tag for t in house.tiles], in_spot(spot))
        bot.run(0.5)
        bot.app.click((house.TRAY.x + 6, house.TRAY.centery))    # the tray between its tiles: nothing happens
        self.assertEqual(house.spot, "outside")
        pumpkin = house.cats[0]
        bot.app.click((pumpkin.x, pumpkin.y - 60))           # a cat in front of the wall jumps...
        self.assertEqual((pumpkin.jumps, house.spot), (1, "outside"))   # ...and the tray stays
        bot.tap_spot("outside")                              # the chosen spot again puts the tray away
        self.assertIsNone(house.spot)
        bot.tap_spot("light")
        bot.app.click((120, 470))                            # and so does a tap on the sky
        self.assertIsNone(house.spot)
        bot.run(0.5)
        self.assertEqual(house.tiles, [])

    def test_trying_is_free_and_nothing_tried_is_kept(self):
        """Things can be tried for nothing, and are not kept."""
        bot = Robot()
        bot.wait_for(scenes.TitleScene)
        house = bot.open_treehouse()
        th = bot.app.treehouse
        bot.tap_spot("bed")
        tile = bot.tile(self.BED)
        self.assertEqual(tile.state, "dear")
        bot.press(tile)
        self.assertEqual((tile.state, house.things()), ("trying", (self.BED,)))   # there it is, in the room
        self.assertNotIn("bed", house.empty())
        self.assertEqual([cat.expr for cat in house.cats], ["wow", "wow"])
        self.assertIsNone(house.buy_btn)                     # with no stars there is no buying it
        house.buy()
        self.assertEqual((th.owned, th.placed), (set(), {}))
        bot.press(tile)                                      # a second tap puts it back
        self.assertEqual((tile.state, house.things()), ("dear", ()))
        for put_away in (lambda: bot.tap_spot("rug"),        # choosing another spot puts it back,
                         lambda: bot.app.key(pygame.K_ESCAPE)):  # and so does putting the tray away
            if house.spot != "bed":
                bot.tap_spot("bed")
            bot.press(bot.tile(self.BED))
            self.assertEqual(house.things(), (self.BED,))
            put_away()
            self.assertEqual(house.things(), ())
        bot.tap_spot("bed")
        bot.press(bot.tile(self.BED))
        bot.press(house.done_btn)                            # and leaving keeps nothing either
        bot.wait_for(scenes.TitleScene)
        self.assertEqual(bot.open_treehouse().things(), ())

    def test_buying_puts_it_in_for_good(self):
        """A thing that is bought is still there another day."""
        bot = Robot(self.path)
        w, th = bot.app.wardrobe, bot.app.treehouse
        w.earn(TREEHOUSE_PRICES[self.LAMP] + 1)
        bot.wait_for(scenes.TitleScene)
        house = bot.open_treehouse()
        bot.tap_spot("light")
        bot.press(bot.tile(self.LAMP))
        self.assertEqual(th.owned, set())                    # trying it is not buying it
        bot.press(house.buy_btn)
        self.assertEqual((w.stars, th.owned, th.placed), (1, {self.LAMP}, {"light": self.LAMP}))
        self.assertEqual(bot.tile(self.LAMP).state, "on")
        self.assertEqual(house.owing, TREEHOUSE_PRICES[self.LAMP])   # the stars are still to fly out of the counter
        bot.run(2)
        self.assertEqual((house.owing, house.flying), (0, []))
        self.assertFalse(house.buy_btn.hit(house.buy_btn.rect.center))   # nothing left to buy just now
        bot.press(house.done_btn)
        bot.wait_for(scenes.TitleScene)
        self.assertEqual(bot.open_shop().wardrobe.stars, 1)  # one purse: the stars are gone from the shop too

        bot = Robot(self.path)                               # another day, it is still there
        bot.wait_for(scenes.TitleScene)
        house = bot.open_treehouse()
        self.assertEqual((house.things(), bot.app.wardrobe.stars), ((self.LAMP,), 1))
        self.assertNotIn("light", house.empty())

    def test_swapping_and_taking_out(self):
        """Things already bought can be swapped and taken out for nothing."""
        bot = Robot()
        w, th = bot.app.wardrobe, bot.app.treehouse
        w.earn(TREEHOUSE_PRICES["swing"] + TREEHOUSE_PRICES["slide"])
        th.buy("swing")
        th.buy("slide")                                      # the slide went in last
        bot.wait_for(scenes.TitleScene)
        house = bot.open_treehouse()
        self.assertEqual(house.things(), ("slide",))
        bot.tap_spot("outside")
        self.assertEqual([t.state for t in house.tiles], ["owned", "dear", "dear", "on"])
        bot.press(bot.tile("swing"))                         # ours: in it goes, in place of the slide
        self.assertEqual((th.things(), bot.tile("swing").state, bot.tile("slide").state), (("swing",), "on", "owned"))
        bot.press(bot.tile("swing"))                         # tapped again, it comes out
        self.assertEqual((th.things(), house.empty()), ((), list(SPOTS)))
        self.assertEqual(w.stars, 0)                         # and nothing is paid twice

    def test_esc_puts_the_tray_away_then_leaves(self):
        """Esc puts the tray away first, and then leaves."""
        bot = Robot()
        bot.start("easy")
        house = bot.open_treehouse()
        bot.tap_spot("toy")
        bot.app.key(pygame.K_ESCAPE)
        self.assertIsNone(bot.app.menu)                      # no pause menu: Esc puts the tray away...
        self.assertIsNone(house.spot)
        self.assertIs(bot.scene, house)
        bot.app.key(pygame.K_ESCAPE)                         # ...and then means "Done"
        self.assertIsNone(bot.app.menu)
        bot.wait_for(scenes.MapScene)

    def test_each_player_has_their_own_treehouse_with_their_name_on_it(self):
        """Each player has a treehouse, with their name on its sign."""
        players = Players(os.path.join(self.home, "players"))
        bot = Robot(players=players)
        bot.join("Emma")
        bot.app.wardrobe.earn(TREEHOUSE_PRICES["round_rug"])
        house = bot.open_treehouse()
        self.assertEqual(house.sign, "Emma's Treehouse")
        bot.tap_spot("rug")
        bot.press(bot.tile("round_rug"))
        bot.press(house.buy_btn)
        bot.press(house.done_btn)
        bot.swap()
        bot.join("Sam")
        house = bot.open_treehouse()
        self.assertEqual((house.sign, house.things()), ("Sam's Treehouse", ()))   # Sam has a treehouse of his own
        bot.press(house.done_btn)
        bot.swap()
        bot.play_as("Emma")
        self.assertEqual(bot.open_treehouse().things(), ("round_rug",))   # Emma's is as she left it
        player = next(p for p in players.all() if p.name == "Emma")
        self.assertIn("treehouse.json", os.listdir(player.folder))
        bot.app.player.name = "M" * LONGEST_NAME             # as long a name as there is room for
        sign = scenes.TreehouseScene(bot.app, back=None)
        self.assertEqual(sign.sign, "M" * LONGEST_NAME + "'s Treehouse")
        self.assertLessEqual(text_width(sign.sign, sign.sign_size), art.SIGN[2] - 20)   # it fits on the sign

    def test_everything_can_be_drawn(self):
        """Everything for the treehouse can be drawn, alone and together."""
        bot = Robot()
        board = pygame.Surface((W, H))
        self.assertEqual(set(art._THINGS) | set(art._WALLPAPERS), set(THINGS))
        self.assertEqual(set(art.SPOT_AREAS), set(SPOTS))
        for spot, (rect, sparkle) in art.SPOT_AREAS.items():
            self.assertLessEqual(pygame.Rect(rect).bottom, 548, spot)    # above the tray
            self.assertTrue(pygame.Rect(rect).collidepoint(sparkle), spot)
        bot.wait_for(scenes.TitleScene)
        house = bot.open_treehouse()
        for key in THINGS:                                   # each alone...
            house.picked = key
            house.draw(board)
            for state in ItemTile.LOOKS:                     # ...and on its tile
                tile = ItemTile((0, 0, house.TILE_W, house.TILE_H), key, TREEHOUSE_PRICES[key], art.thing_icon)
                tile.state = state
                tile.draw(board)
            icon = art.thing_icon(key, house.TILE_W - 40, house.TILE_H - 62)
            self.assertTrue(icon.get_width() <= house.TILE_W - 40 and icon.get_height() <= house.TILE_H - 62, key)
            seen = icon.get_bounding_rect()
            self.assertTrue(seen.w > 20 and seen.h > 20, key)    # there is something to see
        house.picked = None
        bot.app.wardrobe.earn(sum(TREEHOUSE_PRICES.values()))
        for key in THINGS:
            bot.app.treehouse.buy(key)
        for k in range(4):                                   # and all at once
            for spot in SPOTS:
                bot.app.treehouse.put_in(in_spot(spot)[k])
            self.assertEqual(house.empty(), [])
            house.draw(board)


@unittest.skipIf(pygame is None, "pygame is not installed")
class FeedingTests(unittest.TestCase):
    """Feeding the cats in their treehouse, once there are bowls."""

    BOWLS = ("plain_bowls", "fish_bowls", "paw_bowls", "golden_bowls")

    def with_bowls(self, *keys):
        """Go into the treehouse with some bowls, and a star to spare.

        Args:
            *keys: The bowls to buy, such as "fish_bowls". The last is the one
                put in.

        Returns:
            The robot, and the treehouse screen.
        """
        bot = Robot()
        bot.app.wardrobe.earn(sum(TREEHOUSE_PRICES[key] for key in keys) + 1)
        for key in keys:
            self.assertTrue(bot.app.treehouse.buy(key))
        bot.wait_for(scenes.TitleScene)
        house = bot.open_treehouse()
        bot.run(0.5)
        return bot, house

    def ready(self, house):
        """Tell whether the Feed button is there and can be pressed.

        Args:
            house: The treehouse screen.

        Returns:
            True if it can.
        """
        return bool(house.feed_btn and house.feed_btn.enabled and house.feed_btn.hit(house.feed_btn.rect.center))

    def at_home(self, house):
        """Tell whether the cats are back on the rug, as they were before.

        Args:
            house: The treehouse screen.

        Returns:
            True if both are in their places and keeping still.
        """
        return [(cat.x, cat.y, cat.flip) for cat in house.cats] == house.seats and not any(c.busy for c in house.cats)

    def until_fed(self, bot, house, most=8.0):
        """Let feeding time run on until it is over.

        Args:
            bot: The robot that is playing.
            house: The treehouse screen.
            most: The longest it may take, in seconds.

        Returns:
            How long it took, in seconds.
        """
        t = 0.0
        while house.meal is not None:
            bot.run(STEP)
            t += STEP
            self.assertLess(t, most, "feeding time never ended")
        return t

    def test_the_bowls_are_a_spot_of_their_own(self):
        """The bowls sit in front, with the Feed button clear of all spots."""
        self.assertEqual(in_spot("bowls"), list(self.BOWLS))
        self.assertLess(list(SPOTS).index("bed"), list(SPOTS).index("bowls"))   # drawn after the bed and rug...
        self.assertLess(list(SPOTS).index("rug"), list(SPOTS).index("bowls"))   # ...so they sit in front
        feed = scenes.TreehouseScene.FEED
        self.assertEqual(feed.collidelist([pygame.Rect(rect) for rect, _ in art.SPOT_AREAS.values()]), -1)
        self.assertGreater(feed.w, 120)                      # big enough for a finger
        self.assertGreater(feed.h, 48)

    def test_no_bowls_no_feeding(self):
        """There is no feeding until some bowls have been bought."""
        bot = Robot()
        bot.app.wardrobe.earn(TREEHOUSE_PRICES["golden_bowls"])
        bot.wait_for(scenes.TitleScene)
        house = bot.open_treehouse()
        bot.run(0.5)
        self.assertIsNone(house.feed_btn)
        bot.tap_spot("bowls")
        bot.press(bot.tile("golden_bowls"))                  # only trying them on: still no feeding
        self.assertEqual(house.things(), ("golden_bowls",))
        house.feed()
        self.assertIsNone(house.meal)
        bot.press(house.buy_btn)                             # bought: Feed comes once the tray is put away
        self.assertFalse(self.ready(house))
        bot.tap_spot("bowls")
        bot.run(0.5)
        self.assertTrue(self.ready(house))
        self.assertEqual(bot.app.wardrobe.stars, 0)

    def test_feeding_time(self):
        """The cats eat, drink and go back to the rug, and it is free."""
        bot, house = self.with_bowls("plain_bowls")
        self.assertTrue(self.ready(house))
        self.assertTrue(self.at_home(house))
        self.assertEqual((house.food, house.water), (0, 0.0))   # the bowls start empty
        stars = bot.app.wardrobe.stars
        bot.press(house.feed_btn)
        self.assertEqual(house.meal, 0.0)
        bot.run(STEP)
        self.assertFalse(house.feed_btn.enabled)             # not again until the cats are done
        bot.run(1.2)
        self.assertEqual((house.food, house.water), (art.KIBBLE, 1.0))   # kibble in one, water in the other
        bot.run(0.6)
        self.assertEqual([(cat.x, cat.y) for cat in house.cats], list(art.EAT_SEATS))   # one cat at each bowl
        self.assertTrue(all(cat.eating > 0 and cat.expr == "happy" for cat in house.cats))
        self.assertTrue(0 < house.food < art.KIBBLE and 0 < house.water < 1)   # nom nom, lap lap
        t = 1.8 + self.until_fed(bot, house)
        self.assertTrue(4 <= t <= 6.5, t)                    # a short treat, not a wait
        self.assertTrue(self.at_home(house))                 # back on the rug
        self.assertEqual((house.food, house.water), (0, 0.0))   # all gone
        self.assertTrue(self.ready(house))
        self.assertEqual(bot.app.wardrobe.stars, stars)      # free...
        bot.press(house.feed_btn)                            # ...and as often as you like
        self.until_fed(bot, house)
        self.assertTrue(self.at_home(house) and self.ready(house))

    def test_no_feed_button_while_the_tray_is_out(self):
        """The Feed button goes away while the tray is out."""
        bot, house = self.with_bowls("fish_bowls")
        bot.tap_spot("light")
        bot.run(0.5)
        self.assertIsNone(house.feed_btn)
        bot.app.click(house.FEED.center)                     # where it was is the tray now: nothing happens
        self.assertIsNone(house.meal)
        bot.tap_spot("light")
        bot.run(0.5)
        self.assertTrue(self.ready(house))

    def test_the_tray_comes_out_mid_meal(self):
        """The cats carry on eating when the tray comes out."""
        bot, house = self.with_bowls("paw_bowls")
        bot.press(house.feed_btn)
        bot.run(2.0)
        bot.tap_spot("toy")                                  # the cats carry on eating
        bot.run(0.5)
        self.assertIsNone(house.feed_btn)
        self.until_fed(bot, house)
        self.assertTrue(self.at_home(house))
        bot.tap_spot("toy")
        bot.run(0.5)
        self.assertTrue(self.ready(house))

    def test_the_bowls_are_changed_mid_meal(self):
        """The cats carry on eating when the bowls are changed."""
        bot, house = self.with_bowls("plain_bowls", "golden_bowls")
        bot.press(house.feed_btn)
        bot.run(2.0)
        bot.tap_spot("bowls")                                # tapping the bowls brings up their tray
        self.assertEqual(house.spot, "bowls")
        bot.press(bot.tile("plain_bowls"))                   # the other bowls of ours go in
        self.assertEqual(house.things(), ("plain_bowls",))
        bot.press(bot.tile("fish_bowls"))                    # and some only tried on
        self.assertEqual(house.things(), ("fish_bowls",))
        bot.run(0.5)
        self.assertTrue(all(cat.eating > 0 for cat in house.cats))   # and still they eat
        self.until_fed(bot, house)
        self.assertTrue(self.at_home(house))
        bot.app.key(pygame.K_ESCAPE)
        bot.run(0.5)
        self.assertEqual(house.things(), ("plain_bowls",))
        self.assertTrue(self.ready(house))

    def test_the_bowls_are_taken_out_mid_meal(self):
        """The cats go back to the rug when the bowls are taken away."""
        for when in (0.5, 1.0, 2.0, 4.0):                    # filling, trotting over, eating, purring
            bot, house = self.with_bowls("paw_bowls")
            bot.press(house.feed_btn)
            bot.run(when)
            bot.tap_spot("bowls")
            bot.press(bot.tile("paw_bowls"))                 # out they come
            self.assertEqual(house.things(), ())
            self.assertLess(self.until_fed(bot, house), 1.5, when)   # nothing to eat from: back to the rug
            self.assertTrue(self.at_home(house), when)
            self.assertEqual((house.food, house.water), (0, 0.0))
            bot.app.key(pygame.K_ESCAPE)
            bot.run(0.5)
            self.assertIsNone(house.feed_btn)

    def test_a_cat_is_tapped_mid_meal(self):
        """Tapping the cats while they eat does not upset the meal."""
        bot, house = self.with_bowls("golden_bowls")
        bot.press(house.feed_btn)
        for when in (0.3, 0.9, 1.5, 0.8, 1.0, 0.5):          # all the way through: waiting, trotting, eating...
            bot.run(when)
            for cat in house.cats:
                bot.app.click((cat.x, cat.y - 60))
        self.until_fed(bot, house)
        bot.run(1.0)                                         # (a last little jump)
        self.assertTrue(self.at_home(house))
        self.assertTrue(self.ready(house))

    def test_leaving_mid_meal(self):
        """Leaving while the cats eat does no harm."""
        for leave in ("done", "esc"):
            bot, house = self.with_bowls("fish_bowls")
            bot.press(house.feed_btn)
            bot.run(1.6)
            if leave == "done":
                bot.press(house.done_btn)
            else:
                bot.app.key(pygame.K_ESCAPE)
            bot.wait_for(scenes.TitleScene)
            house = bot.open_treehouse()                     # back again: the bowls are empty, the cats at home
            self.assertEqual((house.meal, house.food, house.water), (None, 0, 0.0))
            self.assertTrue(self.at_home(house))
            bot.run(0.5)
            self.assertTrue(self.ready(house))


@unittest.skipIf(pygame is None, "pygame is not installed")
class SeasonScreensTests(unittest.TestCase):
    """The title screen, "Who is playing?" and the treehouse in every season."""

    def setUp(self):
        """Make a folder for the players, which is thrown away afterwards."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name

    def test_every_season_can_be_drawn(self):
        """The title screen and the treehouse can be drawn in every season."""
        board = pygame.Surface((W, H))
        for season in SEASONS:
            with mock.patch.object(config, "SEASON", season):
                bot = Robot()
                bot.wait_for(scenes.TitleScene)
                bot.run(1.0)
                self.assertEqual(bot.scene.season, season)
                bot.scene.draw(board)
                house = bot.open_treehouse()
                self.assertEqual(house.season, season)
                bot.run(1.0)
                house.draw(board)
                bot.app.wardrobe.earn(sum(TREEHOUSE_PRICES.values()))
                for key in THINGS:
                    bot.app.treehouse.buy(key)
                for k in range(4):                           # everything in, as each wallpaper
                    for spot in SPOTS:
                        bot.app.treehouse.put_in(in_spot(spot)[k])
                    house.draw(board)
                house._refresh()                             # (the bowls went in behind its back)
                bot.press(house.feed_btn)                    # and feeding time, outdoors as it is
                for _ in range(4):
                    bot.run(1.4)
                    house.draw(board)
                self.assertEqual(art.home(season).get_size(), (W, H))
        self.assertIsNot(art.home("winter"), art.home("summer"))
        self.assertIsNot(art.treehouse(None, "winter"), art.treehouse(None, "summer"))
        self.assertIsNot(art.home("summer"), art.background("meadow"))   # the Sunny Meadow keeps its own look

    def test_the_season_follows_config(self):
        """The name, title and player screens show the season that is set."""
        for season in SEASONS:
            with mock.patch.object(config, "SEASON", season):
                bot = Robot(players=Players(os.path.join(self.home, season)))
                bot.wait_for(scenes.NameScene)               # nobody yet: "What is your name?"
                self.assertEqual(bot.scene.season, season)
                bot.join("Mia")
                self.assertEqual(bot.scene.season, season)
                bot.swap()
                self.assertEqual(bot.scene.season, season)   # "Who is playing?"
        with mock.patch.object(config, "SEASON", "monsoon"):   # not a season: the calendar decides
            bot = Robot()
            bot.wait_for(scenes.TitleScene)
            self.assertIn(bot.scene.season, SEASONS)

    def test_the_badge_crowds_nothing(self):
        """The season's badge does not touch anything else on the screen."""
        players = Players(os.path.join(self.home, "players"))
        player = players.add("Bartholomews")                 # a long name
        SaveFile(player.save_path).store(dict(level="hard", kinds=["+"], land=4, solved=0, first_try=0,
                                              here=[], asked=[]))
        board = pygame.Rect(0, 0, W, H)
        for season in SEASONS:
            with mock.patch.object(config, "SEASON", season):
                for bot in (Robot(), Robot(players=players)):
                    if bot.app.players:
                        bot.play_as(player.name)
                    bot.wait_for(scenes.TitleScene)
                    bot.run(1.0)
                    title = bot.scene
                    badge = title.badge_rect
                    self.assertTrue(board.contains(badge))
                    title_words = [pygame.Rect(0, 0, text_width(title.title, title.title_size), title.title_size),
                                   pygame.Rect(0, 0, text_width("The Big Math Adventure", 50), 50)]
                    title_words[0].center, title_words[1].center = (W / 2, 84), (W / 2, 168)
                    stars = pygame.Rect(scenes.STAR_HOME[0] - 32, 10, 124, 46)
                    others = [b.rect.inflate(0, 12) for b in title.buttons() + [bot.app.sound_btn]]
                    self.assertEqual(badge.collidelist(others + title_words + [stars]), -1, season)
                    for cat in title.cats:
                        self.assertLess(badge.bottom, cat.y - 214 * cat.scale)   # above the cats' ears
                    house = bot.open_treehouse()
                    bot.tap_spot("outside")                  # with the tray out, too
                    bot.run(0.5)
                    others = [b.rect.inflate(0, 12) for b in house.buttons() + [bot.app.sound_btn]]
                    self.assertEqual(house.badge_rect.collidelist(others + [stars, house.TRAY]), -1, season)


@unittest.skipIf(pygame is None, "pygame is not installed")
class PlayersTests(unittest.TestCase):
    def setUp(self):
        """Make an empty list of players in a folder that is thrown away."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name
        self.players = Players(os.path.join(self.home, "players"))
        self.cheap = min(PRICES, key=PRICES.get)

    def robot(self):
        """Open the game with this list of players.

        Returns:
            The robot that is playing.
        """
        return Robot(players=self.players)

    def clothes(self, name):
        """Read what is written down for one player.

        Args:
            name: The player's name.

        Returns:
            The wardrobe with their stars and clothes.
        """
        player = next(p for p in self.players.all() if p.name == name)
        return Wardrobe(beside(player.save_path))

    def test_the_first_player_gives_their_name(self):
        """The first player spells a name, and gets a folder for it."""
        bot = self.robot()
        name = bot.scene
        self.assertIsInstance(name, scenes.NameScene)    # nobody plays yet, so there is nobody to pick
        self.assertIsNone(name.back_btn)
        self.assertFalse(name.done_btn.enabled)          # no name, no playing
        name.done()
        self.assertIsNone(bot.app._next)
        bot.tap_name("emma")
        self.assertEqual(name.name, "Emma")              # a capital to begin with, then small letters
        bot.press(name.rub_btn)
        self.assertEqual(name.name, "Emm")
        bot.tap_name("a")
        bot.press(name.done_btn)
        bot.wait_for(scenes.TitleScene)
        self.assertEqual(bot.app.player.name, "Emma")
        self.assertEqual(bot.scene.player_btn.label, "Emma")
        self.assertEqual([p.name for p in self.players.all()], ["Emma"])
        bot.start("easy")
        bot.enter_land()
        bot.answer()
        self.assertEqual(self.clothes("Emma").stars, 1)                  # written down in Emma's own folder
        self.assertEqual(SaveFile(bot.app.player.save_path).load()["solved"], 1)
        self.assertEqual(os.listdir(self.home), ["players"])

    def test_each_player_has_their_own_game_stars_and_clothes(self):
        """Players take turns, and each finds everything as they left it."""
        bot = self.robot()
        bot.join("Emma")
        bot.app.wardrobe.earn(PRICES[self.cheap])
        shop = bot.open_shop()
        bot.press(bot.tile(self.cheap))
        bot.press(shop.buy_btn)
        bot.press(shop.done_btn)
        bot.start("medium")
        bot.enter_land()
        for _ in range(3):
            bot.answer()
            bot.wait_for_question()
        bot.app.key(pygame.K_ESCAPE)
        bot.run(0.3)
        bot.app.click(bot.app.menu.home.rect.center)     # "Stop for now"
        bot.swap()
        self.assertIsNone(bot.app.player)                # nobody is playing just now
        emma = bot.card("Emma")
        self.assertEqual((emma.stars, emma.outfits["pumpkin"]), (3, (self.cheap,)))
        self.assertIsNotNone(bot.scene.new_card)

        bot.join("Sam")                                  # Sam starts with nothing...
        title = bot.scene
        self.assertEqual((bot.app.wardrobe.stars, bot.app.wardrobe.owned), (0, set()))
        self.assertEqual([cat.wearing for cat in title.cats], [(), ()])
        self.assertIsNone(title.resume_btn)              # ...and no game to carry on with
        bot.start("easy")
        bot.enter_land()
        bot.answer()
        bot.wait_for_question()
        self.assertEqual(bot.scene.shown_stars, 1)
        bot.app.key(pygame.K_ESCAPE)
        bot.run(0.3)
        bot.app.click(bot.app.menu.home.rect.center)

        bot.swap()                                       # Emma's turn again: all as she left it
        self.assertEqual([c.label for c in bot.scene.cards], ["Emma", "Sam"])
        self.assertEqual([c.stars for c in bot.scene.cards], [3, 1])
        bot.play_as("Emma")
        title = bot.scene
        self.assertEqual((bot.app.wardrobe.stars, bot.app.wardrobe.owned), (3, {self.cheap}))
        self.assertEqual(title.cats[0].wearing, (self.cheap,))
        self.assertIn("Medium", title.resume_btn.sub)
        self.assertIn("3 stars", title.resume_btn.sub)
        bot.press(title.resume_btn)
        bot.wait_for(scenes.MapScene)
        self.assertEqual((bot.app.journey.level, bot.app.journey.solved), ("medium", 3))
        bot.enter_land()
        bot.answer()
        self.assertEqual((self.clothes("Emma").stars, self.clothes("Sam").stars), (4, 1))

        bot = self.robot()                               # another day: both are still there
        self.assertIsInstance(bot.scene, scenes.PickScene)
        self.assertEqual([(c.label, c.stars) for c in bot.scene.cards], [("Emma", 4), ("Sam", 1)])
        bot.play_as("Sam")
        self.assertIn("Easy", bot.scene.resume_btn.sub)
        self.assertEqual(bot.app.wardrobe.stars, 1)

    def test_typing_a_name_on_the_keyboard(self):
        """A name can be typed, and only a good one is let through."""
        self.players.add("Sam")
        bot = self.robot()
        bot.press(bot.scene.new_card)
        bot.wait_for(scenes.NameScene)
        name = bot.scene

        def type(text):
            """Type some letters on the keyboard.

            Args:
                text: What to type.
            """
            for char in text:
                bot.app.key(pygame.key.key_code(char) if char.isalnum() else pygame.K_SPACE, char)

        type("mim")
        self.assertEqual(name.name, "Mim")
        self.assertFalse(bot.app.sounds.muted)           # here an M is a letter, not the sound switch
        for _ in range(5):                               # rubbing out more than there is does no harm
            bot.app.key(pygame.K_BACKSPACE)
        self.assertEqual(name.name, "")
        type(" sam")
        self.assertEqual(name.name, "Sam")               # no space to begin with
        self.assertTrue(name.taken)                      # but there is a Sam already
        self.assertFalse(name.done_btn.enabled)
        bot.app.key(pygame.K_RETURN)
        self.assertIsNone(bot.app._next)
        type("  b!?")
        self.assertEqual(name.name, "Sam b")             # one space at a time, and nothing fancy
        self.assertFalse(name.taken)
        type("x" * 30)
        self.assertEqual(len(name.name), LONGEST_NAME)   # there is only so much room
        for _ in range(LONGEST_NAME - 5):
            bot.app.key(pygame.K_BACKSPACE)
        bot.app.key(pygame.K_RETURN)                     # Enter is as good as "That's me!"
        bot.wait_for(scenes.TitleScene)
        self.assertEqual([p.name for p in self.players.all()], ["Sam", "Sam b"])
        bot.app.key(pygame.K_m)                          # and M is the sound switch again
        self.assertTrue(bot.app.sounds.muted)

    def test_changing_your_mind_about_joining(self):
        """Going back from the name screen adds nobody."""
        self.players.add("Sam")
        bot = self.robot()
        bot.press(bot.scene.new_card)
        bot.tap_name("zz")
        bot.press(bot.scene.back_btn)
        bot.wait_for(scenes.PickScene)
        bot.press(bot.scene.new_card)
        bot.tap_name("zz")
        bot.app.key(pygame.K_ESCAPE)                     # Esc goes back too
        bot.wait_for(scenes.PickScene)
        self.assertIsNone(bot.app.menu)
        self.assertEqual([p.name for p in self.players.all()], ["Sam"])
        bot.app.key(pygame.K_ESCAPE)                     # and from here it leaves the game
        self.assertFalse(bot.app.running)

    def test_esc_leaves_when_nobody_plays_yet(self):
        """Esc leaves the game when there are no players yet."""
        bot = self.robot()
        bot.run(0.5)
        bot.app.key(pygame.K_ESCAPE)
        self.assertFalse(bot.app.running)

    def test_removing_a_player_takes_a_grown_up(self):
        """Removing a player takes the Delete key and a second yes."""
        for name in ("Emma", "Sam", "Joe"):
            Wardrobe(beside(self.players.add(name).save_path)).earn(5)
        bot = self.robot()
        pick = bot.scene
        bot.run(1)
        self.assertEqual(pick.buttons(), pick.cards + [pick.new_card])   # no button on the screen removes anybody
        bot.app.key(pygame.K_DELETE)
        self.assertTrue(all(card.crossed for card in pick.cards))
        self.assertNotIn(pick.new_card, pick.buttons())
        bot.press(pick.back_btn)                         # "Back": nothing happens
        self.assertFalse(any(card.crossed for card in pick.cards))
        bot.app.key(pygame.K_DELETE)
        bot.app.key(pygame.K_ESCAPE)                     # Esc: nothing happens either
        self.assertTrue(bot.app.running)
        self.assertFalse(pick.removing)

        bot.app.key(pygame.K_DELETE)
        bot.press(bot.card("Sam"))
        self.assertEqual(pick.doomed.name, "Sam")        # are you sure?
        self.assertEqual(len(self.players.all()), 3)
        bot.app.click(bot.card("Emma").rect.center)      # the cards underneath are out of reach
        bot.app.key(pygame.K_DELETE)
        self.assertEqual(pick.doomed.name, "Sam")
        bot.press(pick.keep_btn)                         # "Keep": Sam stays
        self.assertEqual([p.name for p in self.players.all()], ["Emma", "Sam", "Joe"])
        self.assertFalse(pick.removing)

        bot.app.key(pygame.K_DELETE)
        bot.press(bot.card("Sam"))
        bot.press(pick.remove_btn)
        self.assertEqual([p.name for p in self.players.all()], ["Emma", "Joe"])
        self.assertEqual([c.label for c in pick.cards], ["Emma", "Joe"])
        self.assertFalse(pick.removing)                  # one at a time
        self.assertEqual((self.clothes("Emma").stars, self.clothes("Joe").stars), (5, 5))
        bot.play_as("Joe")                               # and the others play on as before
        self.assertEqual(bot.app.wardrobe.stars, 5)

    def test_when_the_last_player_is_removed_somebody_new_can_join(self):
        """With the last player gone, somebody new can still join."""
        self.players.add("Emma")
        bot = self.robot()
        bot.run(1)
        bot.app.key(pygame.K_DELETE)
        bot.press(bot.card("Emma"))
        bot.press(bot.scene.remove_btn)
        self.assertEqual(bot.scene.cards, [])
        bot.app.key(pygame.K_DELETE)                     # nobody left to remove
        self.assertFalse(bot.scene.removing)
        bot.join("Joe")
        self.assertEqual([p.name for p in self.players.all()], ["Joe"])

    def test_the_game_from_before_there_were_players_is_not_lost(self):
        """A game from before there were players waits for a name."""
        old = os.path.join(self.home, "saved_game.json")
        SaveFile(old).store(dict(level="hard", kinds=("+", "-", "<>"), land=1, solved=2, first_try=5,
                                 here=[], asked=[], dangers={}, fixed=0))
        w = Wardrobe(beside(old))
        w.earn(PRICES[self.cheap] + 6)
        w.buy(self.cheap)
        w.put_on("pepper", self.cheap)
        self.players.adopt(old)                          # (this is what starting the game does)
        bot = self.robot()
        (card,) = bot.scene.cards                        # there it is, with nobody's name on it yet
        self.assertEqual((card.label, card.stars, card.outfits["pepper"]), ("", 6, (self.cheap,)))
        bot.press(card)                                  # "That one is mine!"
        bot.tap_name("emma")
        self.assertEqual(bot.scene.cats[1].wearing, (self.cheap,))
        bot.press(bot.scene.done_btn)
        bot.wait_for(scenes.TitleScene)
        self.assertEqual((bot.app.wardrobe.stars, bot.app.wardrobe.owned), (6, {self.cheap}))
        self.assertIn("Hard", bot.scene.resume_btn.sub)
        self.assertEqual([p.name for p in self.players.all()], ["Emma"])   # the same game, now Emma's
        self.assertEqual(os.listdir(self.home), ["players"])
        bot.swap()
        bot.join("Sam")                                  # and somebody new does not get any of it
        self.assertEqual((bot.app.wardrobe.stars, bot.scene.resume_btn), (0, None))

    def test_there_is_room_for_only_so_many(self):
        """A full list of players fits the screen, and has no "new" card."""
        for i in range(MOST - 1):
            self.players.add(f"Kid{i}")
        bot = self.robot()
        bot.run(1.5)
        board = pygame.Rect(0, 0, W, H)
        cards = bot.scene.cards + [bot.scene.new_card]
        self.assertEqual(len(cards), MOST)
        for i, card in enumerate(cards):                 # they all fit, without touching
            self.assertTrue(board.contains(card.rect), i)
            self.assertEqual(card.rect.collidelist([c.rect for c in cards[:i]]), -1, i)
        bot.join("Last")
        bot.swap()
        self.assertIsNone(bot.scene.new_card)            # full up
        self.assertEqual(len(bot.scene.cards), MOST)

    def test_a_folder_that_cannot_be_written_is_not_a_disaster(self):
        """The game can be played even if nothing can be written down."""
        blocker = os.path.join(self.home, "blocker")
        open(blocker, "w").close()
        bot = Robot(players=Players(os.path.join(blocker, "players")))
        bot.join("Emma")                                 # Emma can play all the same...
        self.assertEqual(bot.app.player.name, "Emma")
        bot.start("easy")
        bot.enter_land()
        bot.answer()
        self.assertEqual(bot.app.wardrobe.stars, 1)
        self.assertFalse(bot.app.journey.saved)          # ...though nothing is kept
        self.assertEqual(os.listdir(self.home), ["blocker"])


if __name__ == "__main__":
    unittest.main()

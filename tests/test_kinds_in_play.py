"""Times, sharing and comparing, as they are played: the sign in the big sum,
the words on the card, the things to count, and (in comparing) the sign
buttons. Every sum, in every game, asks for the number after the "=". A
robot plays with no window and no sound.

Run with:  .venv/bin/python -m unittest discover -s tests
"""

import os
import sys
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
    from cat_adventure import art, scenes
    from cat_adventure.config import DIFFICULTIES, LANDS, W
    from cat_adventure.games import GAMES, Compare, Count
    from cat_adventure.gfx import text_width
    from cat_adventure.questions import COMPARE, HOPS, KINDS, Question, possible_sums
    from cat_adventure.ui import ORANGE
    from test_playthrough import STEP, Robot, counted

SIGNS = {"+": "+", "-": "−", "*": "×", "/": "÷"}
MEADOW, WOODS, RIVER, MOUNTAIN = 0, 1, 2, 3     # butterflies, acorns, fish, snowmen


def puzzle(a, op, b, game="pick"):
    """Make a puzzle as a game would ask it.

    It comes with the things to pick from that suit the game.

    Args:
        a: The first number in the puzzle.
        op: The kind of puzzle: "+", "-", "*", "/" or "<>".
        b: The second number in the puzzle.
        game: The game it is played as, such as "pick" or "hop".

    Returns:
        The puzzle (see Question in questions.py).
    """
    answer = Question(a, b, op, (), game).answer
    if game == "compare":
        choices = ("<", "=", ">")
    elif game == "count":
        choices = ()
    elif game == "hop":
        start = max(0, answer - 5)
        choices = tuple(range(start, start + HOPS + 1))
    else:
        choices = tuple(range(answer, answer + 4))
    return Question(a, b, op, choices, game)


def every_sum(level, op):
    """List every puzzle of one kind that a level can ask in any land.

    Args:
        level: Which level: "easy", "medium" or "hard".
        op: The kind of puzzle: "+", "-", "*", "/" or "<>".

    Returns:
        The puzzles, each as (first number, kind, second number), in order.
    """
    return sorted({s for cap in DIFFICULTIES[level]["caps"] for s in possible_sums(cap, op)})


@unittest.skipIf(pygame is None, "pygame is not installed")
class KindsInPlayTests(unittest.TestCase):
    def setUp(self):
        """Walk a robot into the first land of a Hard game of times puzzles."""
        self.bot = Robot()
        self.bot.start("hard", game="pick", kinds=("*",))
        self.bot.enter_land()
        self.sc = self.bot.scene

    def ask(self, q):
        """Put this puzzle on the card, instead of one the game makes up.

        Args:
            q: The puzzle (see Question in questions.py).

        Returns:
            The land's screen.
        """
        self.bot.app.journey.maker.make = lambda land: q
        self.sc.ask()
        return self.sc

    def words(self, land, a, op, b, game="pick", found=False):
        """Find the words on the card for a puzzle, in one of the lands.

        Args:
            land: Which land, counting from 0.
            a: The first number in the puzzle.
            op: The kind of puzzle: "+", "-", "*", "/" or "<>".
            b: The second number in the puzzle.
            game: The game it is played as, such as "pick" or "compare".
            found: True for the words once the answer has been found.

        Returns:
            The words, as they would be on the card.
        """
        self.sc.land = LANDS[land]
        played = self.sc._game(game)
        played.q = Question(a, b, op, (), game)
        return played.caption(found)

    def test_the_sign_in_the_big_sum(self):
        """Each kind of puzzle shows its own sign, and the sum fits the card."""
        biggest = {"+": [(100, 100)], "-": [(200, 199)], "*": [(100, 2), (2, 100)], "/": [(200, 2), (200, 100)]}
        for op, sign in SIGNS.items():
            for a, b in [(12, 3)] + biggest[op]:
                for game in ("pick", "count", "hop", "stars"):
                    sc = self.ask(puzzle(a, op, b, game))
                    where = f"{a} {op} {b} in {game}"
                    self.assertEqual(sc.game.sum()[1], sign, where)
                    self.assertLessEqual(sc._sum_width(sc.sum_size), sc.CARD.w - 100, where)   # it fits the card
        sc = self.ask(puzzle(7, COMPARE, 5, "compare"))
        self.assertEqual(sc.game.sum(), ["7", None, "5"])   # comparing has no sign: the "?" goes between
        colors = [scenes.SIGN_COLORS[sign] for sign in SIGNS.values()]
        self.assertEqual(len(set(colors)), 4)                # each sign has a colour of its own

    def test_every_sum_asks_for_the_number_after_the_equals(self):
        """Every sum asks for the one number after the "="."""
        # The rule: whatever the game, a sum never asks 9 − ? = 5. Both of its
        # numbers are there to see, and the player finds the one number after
        # the "=": 9 − 4 = ?. (Comparing, 7 ? 4, has no "=", so it is left out.)
        sums = {"easy": [(2, "+", 3), (6, "-", 2), (2, "*", 3), (6, "/", 2)],
                "hard": [(47, "+", 38), (120, "-", 45), (7, "*", 8), (96, "/", 8)]}
        for name, kind in GAMES.items():
            if kind is Compare:
                continue
            for level, puzzles in sums.items():
                bot = Robot()                                 # (a land each, so the stars have room for all four)
                bot.start(level, name)
                bot.enter_land()
                sc = bot.scene
                for a, op, b in puzzles:
                    where = f"{a} {op} {b} in {name} ({level})"
                    q = puzzle(a, op, b, name)
                    bot.app.journey.maker.make = lambda land, q=q: q
                    sc.ask()
                    bot.wait_for_question()
                    parts = sc.game.sum()
                    self.assertEqual(parts[-2:], ["=", None], where)               # the "?" is after the "="...
                    self.assertEqual(parts.count(None), 1, where)                  # ...and it is the only one
                    self.assertEqual(parts[:3], [str(a), SIGNS[op], str(b)], where)   # both numbers are there to see
                    solved = sc.solved
                    if isinstance(sc.game, Count):                # count out the answer, then "Done"
                        bot.count_out(q.answer)
                        button = sc.game.done_btn
                    else:                                         # or tap the button with the answer on it
                        button = next(c for c in sc.game.choices if c.tag == q.answer)
                    bot.press(button)
                    self.assertEqual((sc.phase, sc.solved, sc.tries), ("cheer", solved + 1, 0), where)
                    self.assertEqual(sc.game.found(), str(q.answer), where)        # and there it stands
                    bot.wait_for_question()

    def test_the_words_on_the_card(self):
        """The words say what the puzzle is about, in good English."""
        said = [
            # times, and sharing
            (WOODS, 3, "*", 4, "pick", "3 groups of 4 acorns. How many altogether?"),
            (RIVER, 1, "*", 5, "pick", "1 group of 5 fish. How many altogether?"),
            (WOODS, 3, "*", 1, "pick", "3 groups of 1 acorn. How many altogether?"),
            (MEADOW, 1, "*", 1, "pick", "1 group of 1 butterfly. How many altogether?"),
            (WOODS, 12, "/", 3, "pick", "12 acorns shared into 3 equal groups. How many in each?"),
            (RIVER, 6, "/", 1, "pick", "6 fish in 1 group. How many in the group?"),
            (WOODS, 1, "/", 1, "pick", "1 acorn in 1 group. How many in the group?"),
            (MOUNTAIN, 2, "/", 2, "pick", "2 snowmen shared into 2 equal groups. How many in each?"),
            # adding and taking away, as before
            (WOODS, 3, "+", 2, "pick", "3 acorns and 2 more. How many now?"),
            (WOODS, 5, "-", 1, "pick", "5 acorns. 1 rolls away. How many are left?"),
        ]
        for land, a, op, b, game, words in said:
            self.assertEqual(self.words(land, a, op, b, game), words)
            if game == "pick":   # counting, hopping and the stars put it the same way
                for same in ("count", "hop", "stars"):
                    self.assertEqual(self.words(land, a, op, b, same), words, same)
        # Comparing: once it is answered, the sum is read out the way it is written, left to right.
        for a, b, words in ((47, 39, "47 is greater than 39"), (5, 7, "5 is less than 7"), (6, 6, "6 is equal to 6")):
            self.assertEqual(self.words(WOODS, a, COMPARE, b, "compare"), "Which sign goes in the middle?")
            self.assertEqual(self.words(WOODS, a, COMPARE, b, "compare", found=True), words)

    def test_the_words_always_fit_the_card(self):
        """The longest words of every land fit on the card."""
        # The longest words of every land, with every puzzle of the Hard level.
        room = self.sc.CARD.w - 60
        smallest = 20                                         # the smallest size the words on the card may be
        for kind in KINDS:
            games = [("compare", False), ("compare", True)] if kind == COMPARE else [("pick", False)]
            sums = every_sum("hard", kind)
            for land in range(len(LANDS)):
                for game, found in games:
                    widest = max(sums, key=lambda s: text_width(
                        self.words(land, s[0], kind, s[2], game, found), smallest))
                    words = self.words(land, widest[0], kind, widest[2], game, found)
                    self.sc._set_caption(words)
                    self.assertLessEqual(text_width(self.sc.caption, self.sc.caption_size), room, words)

    def test_things_to_count_in_equal_groups(self):
        """Times and sharing show equal groups, or one pile if too many."""
        # Every way of making up to MOST_PICTURES in equal groups: pictures, which always fit.
        sums = [(g, "*", e) for g in range(1, 21) for e in range(1, 21) if g * e <= scenes.MOST_PICTURES]
        sums += [(g * e, "/", g) for g, _, e in sums]
        # Bigger ones: a pile of blocks for each group...
        # (The ones are a single bead bar, so 12 groups of 16, a ten bar and a 6-bar each, fit.)
        groups = [(7, "*", 8), (3, "*", 16), (12, "*", 12), (12, "*", 16), (2, "*", 87), (1, "*", 200), (10, "*", 20),
                  (56, "/", 7), (48, "/", 3), (180, "/", 4), (126, "/", 9), (200, "/", 1), (150, "/", 10)]
        # ...unless there are too many groups to fit: then one pile, of the answer.
        one_pile = [(87, "*", 2), (16, "*", 12), (20, "*", 10), (200, "*", 1), (21, "*", 1),
                    (200, "/", 100), (150, "/", 50), (195, "/", 15), (200, "/", 200), (120, "/", 20), (38, "/", 19)]
        for a, op, b in sums + groups + one_pile:
            sc = self.ask(puzzle(a, op, b))
            sc.show_hint()
            sc.hint_t = 9                                     # (all of them out)
            self.bot.run(STEP)                                # drawn, too
            where = f"{a} {op} {b}"
            in_groups = self.check_groups(sc, sc.q, where)
            self.assertEqual(in_groups, (a, op, b) not in one_pile, where)

    def test_every_times_and_sharing_puzzle_fits(self):
        """Things to count fit the card for all times and sharing puzzles."""
        for level in DIFFICULTIES:
            for op in ("*", "/"):
                for a, _, b in every_sum(level, op):
                    sc = self.ask(puzzle(a, op, b))
                    self.check_groups(sc, sc.q, f"{a} {op} {b} ({level})")

    def check_groups(self, sc, q, where):
        """Check the things to count for a times or sharing puzzle.

        They must be equal groups, pictures or blocks as they should be, and all
        on the card.

        Args:
            sc: The land's screen, with the puzzle on its card.
            q: The puzzle (see Question in questions.py).
            where: What to call this puzzle if a check fails.

        Returns:
            True if they are shown in groups, or False if there were too many
            groups and it is one pile.
        """
        groups, each = (q.a, q.b) if q.op == "*" else (q.b, q.answer)
        boxes = sc.dots["boxes"]
        in_groups = len(boxes) == groups
        if in_groups:
            self.assertEqual(counted(sc), (groups * each, 0), where)   # everything (or everything shared out)...
            for group in range(groups):
                self.assertEqual(counted(sc, group), (each, 0), where)  # ...in equal groups
        else:
            self.assertEqual(len(boxes), 1, where)
            self.assertEqual(counted(sc), (q.answer, 0), where)        # times: all of it; sharing: one group
            self.assertGreater(groups * each, scenes.MOST_PICTURES, where)   # (pictures always fit)
        pictures = all(cell[0] == "pic" for cell in sc.dots["cells"])
        self.assertEqual(pictures, counted(sc)[0] <= scenes.MOST_PICTURES, where)
        self.assertIsNone(sc.dots["plus_x"], where)                    # nothing between the groups
        room = sc.CARD.w / 2 - 20
        for x, y, w, h, _ in boxes:
            self.assertTrue(-room <= x and x + w <= room, where)       # inside the card...
        top, bottom = min(y for _, y, _, _, _ in boxes), max(y + h for _, y, _, h, _ in boxes)
        self.assertLessEqual(bottom - top, 100, where)                 # ...between caption and sum
        rects = [pygame.Rect(round(x), round(y), round(w), round(h)) for x, y, w, h, _ in boxes]
        for i, rect in enumerate(rects):
            self.assertEqual(rect.collidelist(rects[:i]), -1, where)   # no box on top of another
        for (x0, y0, _, _, tint0), (x1, y1, _, _, tint1) in zip(boxes, boxes[1:]):
            if y0 == y1:
                self.assertNotEqual(tint0, tint1, where)               # next-door groups take turns with the tints
        self.assertLessEqual(sc._sum_width(sc.sum_size), sc.CARD.w - 100, where)
        return in_groups

    def test_hopping_sets_off_from_the_paw_print_only_when_adding_or_taking_away(self):
        """Only adding and taking away mark where to hop from with a paw."""
        line = tuple(range(HOPS + 1))
        for a, op, b, paw in ((3, "+", 4, True), (8, "-", 3, True), (2, "*", 4, False), (8, "/", 2, False)):
            sc = self.ask(Question(a, b, op, line, "hop"))
            sc.show_hint()
            self.bot.run(1)                                   # the stones are out
            with mock.patch.object(art, "icon", wraps=art.icon) as icon:
                sc.game.draw(self.bot.app.board)
            self.assertEqual(any(c.args[0] == "paw_on" for c in icon.call_args_list), paw, f"{a} {op} {b}")


@unittest.skipIf(pygame is None, "pygame is not installed")
class ComparingTests(unittest.TestCase):
    """Comparing: two numbers in the big sum, and the sign that goes between
    them (<, = or >) is picked from three buttons, or typed."""

    SIGNS = ["<", "=", ">"]
    SAID = ["less than", "equal to", "greater than"]

    def setUp(self):
        """Walk a robot into the comparing land of an Easy game."""
        self.bot = Robot()
        self.bot.start("easy", kinds=(COMPARE,))
        self.bot.app.journey.land = MOUNTAIN          # (the land comparing has to itself)
        self.bot.enter_land()
        self.sc = self.bot.scene
        self.assertEqual(self.sc.q.game, "compare")

    def ask(self, a, b):
        """Put this pair on the card, and wait until it can be answered.

        Args:
            a: The first number in the puzzle.
            b: The second number in the puzzle.

        Returns:
            The land's screen.
        """
        q = puzzle(a, COMPARE, b, "compare")
        self.bot.app.journey.maker.make = lambda land: q
        self.sc.ask()
        self.bot.wait_for_question()
        return self.sc

    def button(self, sign):
        """Find the button for one of the signs.

        Args:
            sign: The sign on it: "<", "=" or ">".

        Returns:
            The button.
        """
        return next(b for b in self.sc.game.choices if b.tag == sign)

    def type(self, key, char):
        """Press one key on the keyboard.

        Args:
            key: Which key it is (one of pygame's K_ numbers).
            char: What the key types.
        """
        self.bot.app.key(key, char)

    def test_three_sign_buttons_less_equal_greater(self):
        """There are three sign buttons, the same size and evenly spaced."""
        sc = self.ask(7, 4)
        buttons = sc.game.choices
        self.assertEqual([b.label for b in buttons], self.SIGNS)    # left to right
        self.assertEqual([b.tag for b in buttons], self.SIGNS)
        self.assertEqual([b.sub for b in buttons], self.SAID)       # the small line under each sign
        self.assertEqual(len({b.rect.size for b in buttons}), 1)    # all the same size...
        gaps = [right.rect.left - left.rect.right for left, right in zip(buttons, buttons[1:])]
        self.assertEqual(gaps[0], gaps[1])                          # ...evenly spaced...
        self.assertGreater(gaps[0], 0)
        self.assertAlmostEqual((buttons[0].rect.left + buttons[-1].rect.right) / 2, W / 2, delta=1)   # ...in the middle
        self.assertEqual(len({b.rect.y for b in buttons}), 1)
        for b in buttons:
            self.assertEqual(b.color, ORANGE, b.label)
            self.assertLessEqual(text_width(b.sub, 22) + 40, b.rect.w, b.sub)   # "greater than" fits with room to spare
        self.assertEqual(sc.game.sum(), ["7", None, "4"])          # the numbers stay in the sum, not on buttons

    def test_the_right_sign_wins(self):
        """The right sign earns a star, and a wrong one is a gentle try."""
        for a, b, sign, words in ((7, 4, ">", "7 is greater than 4"), (4, 7, "<", "4 is less than 7"),
                                  (6, 6, "=", "6 is equal to 6")):
            sc = self.ask(a, b)
            where = f"{a} ? {b}"
            stars, solved = self.bot.app.journey.stars, sc.solved
            self.assertEqual(sc.caption, "Which sign goes in the middle?", where)
            for wrong in [s for s in self.SIGNS if s != sign]:   # a wrong sign is a wrong answer
                self.bot.press(self.button(wrong))
                self.assertEqual(sc.phase, "ask", where)
                self.assertFalse(self.button(wrong).enabled, where)   # that button switches off
                self.assertTrue(sc.hint_on, where)                   # and the piles to compare are out
                self.assertEqual(self.bot.app.journey.stars, stars, where)
            self.assertEqual(sc.tries, 2, where)
            self.bot.press(self.button(sign))
            self.assertEqual(sc.phase, "cheer", where)
            self.assertEqual((sc.solved, self.bot.app.journey.stars), (solved + 1, stars + 1), where)
            self.assertEqual(sc.game.found(), sign, where)           # the sign now stands between the numbers
            self.assertEqual(sc.caption, words, where)               # and the card reads it out
            self.bot.wait_for_question()

    def test_right_first_time(self):
        """A right sign at the first try counts as right first time."""
        sc = self.ask(3, 8)
        self.bot.press(self.button("<"))
        self.assertEqual((sc.phase, sc.tries, sc.caption), ("cheer", 0, "3 is less than 8"))
        self.assertEqual(self.bot.app.journey.first_try, 1)

    def test_typing_the_sign(self):
        """Typing a sign presses its button, and digits do nothing."""
        sc = self.ask(7, 4)
        for key, char in ((pygame.K_7, "7"), (pygame.K_4, "4"), (pygame.K_1, "1")):   # digits do nothing here
            self.type(key, char)
            self.bot.run(1.2)
            self.assertEqual((sc.phase, sc.tries, sc.typed), ("ask", 0, ""), char)
            self.assertTrue(all(b.enabled for b in sc.game.choices), char)
        self.type(pygame.K_COMMA, "<")                    # (shift and the comma key)
        less = self.button("<")
        self.assertGreater(less.squish_t, 0)              # it looks pressed...
        self.assertEqual(sc.tries, 1)                     # ...and it was a wrong answer
        self.assertFalse(less.enabled)
        self.type(pygame.K_EQUALS, "=")
        self.assertEqual(sc.tries, 2)
        self.assertFalse(self.button("=").enabled)
        self.type(pygame.K_COMMA, "<")                    # switched off: typing it again is one more gentle try
        self.assertEqual((sc.phase, sc.tries), ("ask", 3))
        self.assertFalse(less.enabled)
        self.type(pygame.K_PERIOD, ">")
        self.assertGreater(self.button(">").squish_t, 0)
        self.assertEqual((sc.phase, sc.solved), ("cheer", 1))
        self.assertEqual(sc.caption, "7 is greater than 4")

    def test_typing_each_sign_presses_its_own_button(self):
        """Each of the three signs can be typed to give the right answer."""
        for a, b, key, char in ((2, 9, pygame.K_COMMA, "<"), (5, 5, pygame.K_EQUALS, "="),
                                (9, 2, pygame.K_PERIOD, ">")):
            sc = self.ask(a, b)
            solved = sc.solved
            self.type(key, char)
            self.assertEqual((sc.phase, sc.solved, sc.tries), ("cheer", solved + 1, 0), char)
            self.assertEqual(self.button(char).look, "win", char)
            self.bot.wait_for_question()

    def test_the_signs_do_nothing_in_the_other_games(self):
        """Typing a sign does nothing when the answer is a number."""
        for game in ("pick", "count"):
            bot = Robot()
            bot.start("easy", game, kinds=("+",))
            bot.enter_land()
            sc = bot.scene
            q = Question(3, 4, "+", (6, 7, 8) if game == "pick" else (), game)
            bot.app.journey.maker.make = lambda land, q=q: q
            sc.ask()
            bot.wait_for_question()
            for key, char in ((pygame.K_COMMA, "<"), (pygame.K_EQUALS, "="), (pygame.K_PERIOD, ">")):
                bot.app.key(key, char)
                bot.run(1.2)
            self.assertEqual((sc.phase, sc.tries, sc.typed), ("ask", 0, ""), game)
            bot.app.key(pygame.K_7, "7")                  # the number keys work as before
            if game == "count":
                self.assertEqual(sc.game.count, 7)
                bot.app.key(pygame.K_RETURN)
            self.assertEqual(sc.solved, 1, game)


if __name__ == "__main__":
    unittest.main()

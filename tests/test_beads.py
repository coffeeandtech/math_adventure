"""The Montessori bead colours: every number wears the colour of its bead bar
(1 red, 2 green, 3 pink ... 7 white ... 10 gold), and numbers too big for
pictures are counted in beads. A robot plays with no window and no sound.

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
    from cat_adventure.config import BEAD_COLORS, DIFFICULTIES, H, W
    from cat_adventure.gfx import lighten
    from cat_adventure.questions import Question
    from cat_adventure.ui import GREY, INK, ORANGE, WHITE, Button, number_color
    from test_playthrough import STEP, Robot, counted

    RED, WHITE_BEAD, GOLD = BEAD_COLORS[1], BEAD_COLORS[7], BEAD_COLORS[10]


def pieces(cells, crossed=False):
    """List the pieces of beads in a layout, from left to right.

    Args:
        cells: The things to count, as the card lays them out.
        crossed: True for the pieces that are taken away, False for those that
            stay.

    Returns:
        A list with 100 for a hundred square, 10 for a ten bar, and 1 to 9 for a
        bar of ones.
    """
    return [kind for kind, _, _, gone, _, _ in sorted(cells, key=lambda c: c[1]) if gone == crossed]


def bead_color(piece, gone=False):
    """Find the colour of a piece's first bead, from a big drawing of it.

    The colour is taken from a spot on the bead that is neither the rim nor the
    shine.

    Args:
        piece: Which piece to draw: 100, 10, or 1 to 9 for a bar of ones.
        gone: True for the pale ghost of a piece that is taken away.

    Returns:
        The colour, as (red, green, blue).
    """
    bead = 40
    r, end = bead * 0.49, bead / 4
    x, y = 0.5 + bead / 2, 0.5 + end + bead / 2
    return tuple(art.beads(piece, gone, bead).get_at((round(x + 0.2 * r), round(y + 0.2 * r))))[:3]


@unittest.skipIf(pygame is None, "pygame is not installed")
class NumberColorTests(unittest.TestCase):
    def setUp(self):
        """Start pygame, and open a tiny window if there is none yet."""
        pygame.init()                                  # (for the writing on the buttons)
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((1, 1))

    def test_the_colour_of_a_number(self):
        """Every number wears its bead colour, with writing that shows up."""
        self.assertEqual(number_color(1), (RED, WHITE))
        self.assertEqual(number_color(7), (WHITE_BEAD, INK))      # a white button, so dark writing
        self.assertEqual(number_color(4)[1], INK)                 # yellow: dark writing too
        for n in range(1, 11):
            self.assertEqual(number_color(n)[0], BEAD_COLORS[n], n)
        for n in (10, 11, 47, 100, 147, 200):
            self.assertEqual(number_color(n), (GOLD, INK), n)      # made of golden beads
        self.assertEqual(number_color(0)[0], GREY)                 # no beads at all
        self.assertNotEqual(BEAD_COLORS[4], BEAD_COLORS[10])       # lemon yellow is not gold

    def test_right_and_wrong_look_the_same_whatever_the_colour(self):
        """A right or switched-off button looks the same in every colour."""
        # Switched off, or green for a right answer, a gold button with dark
        # writing looks just like a blue one with white writing.
        for look in ("off", "win"):
            gold = Button((0, 0, 140, 90), "47", GOLD, size=60, ink=INK)._image(look)
            blue = Button((0, 0, 140, 90), "47", (78, 160, 246), size=60)._image(look)
            self.assertEqual(pygame.image.tobytes(gold, "RGBA"), pygame.image.tobytes(blue, "RGBA"), look)

    def test_beads_are_drawn_in_their_colours(self):
        """The beads, their ghosts and the confetti use the bead colours."""
        for n in range(1, 10):
            self.assertEqual(bead_color(n), BEAD_COLORS[n], n)
        self.assertEqual(bead_color(10), GOLD)
        self.assertEqual(bead_color(100), GOLD)
        self.assertEqual(bead_color(3, gone=True), lighten(BEAD_COLORS[3], 0.72))   # a ghost is pale
        self.assertEqual(art.beads(7).get_height(), art.beads(10).get_height() - 3 * art.BLOCK)
        self.assertEqual(art.CONFETTI_COLORS, tuple(BEAD_COLORS[n] for n in range(1, 11)))


@unittest.skipIf(pygame is None, "pygame is not installed")
class BeadsInPlayTests(unittest.TestCase):
    def land(self, level, game):
        """Start a new game and walk into its first land.

        Args:
            level: Which level: "easy", "medium" or "hard".
            game: The game every land plays, such as "pick" or "count".

        Returns:
            The robot, with the first puzzle ready to be answered.
        """
        bot = Robot()
        bot.start(level, game)
        bot.enter_land()
        return bot

    def ask(self, bot, q):
        """Put this puzzle on the card, instead of one the game makes up.

        Args:
            bot: The robot that is playing (see Robot in test_playthrough.py).
            q: The puzzle to ask (see Question in questions.py).

        Returns:
            The land's screen.
        """
        bot.app.journey.maker.make = lambda land: q
        bot.scene.ask()
        return bot.scene

    def assert_number_colors(self, buttons):
        """Check that each button wears the colour of the number on it.

        Args:
            buttons: The buttons to check.
        """
        for b in buttons:
            self.assertEqual((b.color, b.ink), number_color(int(b.label)), b.label)

    def test_answer_buttons_wear_their_numbers_colours(self):
        """Answer buttons are coloured by their number, not their place."""
        bot = self.land("easy", "pick")
        sc = self.ask(bot, Question(3, 4, "+", (6, 7, 8)))
        self.assertEqual([b.color for b in sc.game.choices], [BEAD_COLORS[6], WHITE_BEAD, BEAD_COLORS[8]])
        sc = self.ask(bot, Question(9, 2, "-", (2, 7, 0)))
        self.assert_number_colors(sc.game.choices)
        self.assertEqual(sc.game.choices[2].color, GREY)          # 0
        sc = self.ask(bot, Question(140, 7, "+", (146, 147, 148, 149)))
        self.assertEqual({b.color for b in sc.game.choices}, {GOLD})

    def test_the_number_line_is_a_bead_stair(self):
        """The number line runs from a grey 0 up through the bead colours."""
        bot = self.land("easy", "hop")
        sc = self.ask(bot, Question(3, 4, "+", tuple(range(11)), "hop"))
        self.assertEqual([b.color for b in sc.game.choices], [GREY] + [BEAD_COLORS[n] for n in range(1, 11)])
        self.assert_number_colors(sc.game.choices)

    def test_the_signs_to_compare_with_are_orange_not_bead_colours(self):
        """The buttons <, = and > are orange, which is no number's colour."""
        # The signs are not numbers, so they must not wear a number's colour:
        # they are orange, like the "?" they fill in the sum.
        bot = self.land("easy", "pick")
        for a, b in ((7, 3), (6, 6), (47, 39)):
            sc = self.ask(bot, Question(a, b, "<>", ("<", "=", ">"), "compare"))
            for button in sc.game.choices:
                self.assertEqual((button.color, button.ink), (ORANGE, WHITE), button.label)
                self.assertNotIn(button.color, BEAD_COLORS.values(), button.label)
                self.assertNotEqual(button.color, GREY, button.label)   # (0's colour)

    def test_47_is_four_ten_bars_and_a_7_bar(self):
        """Big numbers are laid out as hundreds, then tens, then ones."""
        bot = self.land("hard", "pick")
        sc = bot.scene
        cells = sc._lay_out_beads([[(47, False)]])["cells"]
        self.assertEqual(pieces(cells), [10, 10, 10, 10, 7])
        floor = {y + kind * art.BLOCK / 2 for kind, _, y, _, _, _ in cells}
        self.assertEqual(floor, {5 * art.BLOCK})                   # the 7-bar stands on the same floor as the tens
        cells = sc._lay_out_beads([[(147, False)]])["cells"]
        self.assertEqual(pieces(cells), [100, 10, 10, 10, 10, 7])
        cells = sc._lay_out_beads([[(30, False)]])["cells"]
        self.assertEqual(pieces(cells), [10, 10, 10])              # no ones: no bar for them

    def test_a_ghost_bar_is_coloured_by_its_own_length(self):
        """Beads taken away are pale, in the colour of their own bar."""
        bot = self.land("hard", "pick")
        sc = self.ask(bot, Question(50, 23, "-", (25, 26, 27, 28)))
        sc.show_hint()
        sc.hint_t = 9                                              # (all of them out)
        self.assertEqual(pieces(sc.dots["cells"]), [10, 10, 7])                # 27 is left...
        self.assertEqual(pieces(sc.dots["cells"], crossed=True), [10, 10, 3])  # ...and 23 went
        self.assertEqual(counted(sc), (27, 23))
        with mock.patch.object(art, "beads", wraps=art.beads) as beads:
            sc._draw_card(bot.app.board)
        drawn = {(c.args[0], c.kwargs.get("gone", False)) for c in beads.call_args_list}
        self.assertEqual(drawn, {(10, False), (7, False), (10, True), (3, True)})   # a pale pink 3-bar

    def test_times_with_beads_is_bead_bar_multiplication(self):
        """A times puzzle lays out one group of bead bars for each time."""
        bot = self.land("hard", "pick")
        sc = self.ask(bot, Question(3, 7, "*", (20, 21, 22, 23)))
        self.assertEqual(pieces(sc.dots["cells"]), [7, 7, 7])      # three white 7-bars
        self.assertEqual(len(sc.dots["boxes"]), 3)
        self.assertEqual({h for _, _, _, h, _ in sc.dots["boxes"]}, {7 * art.BLOCK + 12})   # as tall as a 7-bar
        sc = self.ask(bot, Question(4, 12, "*", (46, 47, 48, 49)))
        self.assertEqual(pieces(sc.dots["cells"]), [10, 2] * 4)    # four groups of a ten bar and a green 2-bar

    def test_counting_out_climbs_the_bead_stair(self):
        """Counting out ones changes one bar's length and colour as it grows."""
        bot = self.land("hard", "count")
        sc = self.ask(bot, Question(100, 47, "+", (), "count"))
        game = sc.game
        self.assertEqual((game.plus[1].color, game.plus[1].ink), (RED, WHITE))
        self.assertEqual((game.plus[10].color, game.plus[10].ink), (GOLD, INK))
        self.assertEqual(game.plus[100].color, GOLD)
        self.assertIs(game.plus[1].icon, art.bead_icon(1))

        def ones_bar():
            """Count the beads on the bar of ones in the tray.

            Its colour goes with it: art.beads(n) is drawn in BEAD_COLORS[n].

            Returns:
                How many beads the bar has, or 0 if there is no bar.
            """
            bars = [n for picture, *_ in game._cells for n in range(1, 10) if picture is art.beads(n)]
            self.assertLessEqual(len(bars), 1)
            return bars[0] if bars else 0

        for n in range(1, 10):                                     # 1 red, 2 green, 3 pink...
            bot.press(game.plus[1])
            self.assertEqual(ones_bar(), n)
        bot.press(game.plus[10])
        self.assertEqual(ones_bar(), 9)                            # a ten does not change the ones
        bot.press(game.undo_btn)
        bot.press(game.undo_btn)
        self.assertEqual(ones_bar(), 8)                            # undo takes the bar back down a step
        for _ in range(8):
            bot.press(game.undo_btn)
        self.assertEqual(ones_bar(), 0)
        self.assertTrue(game.set(147))                             # typed: a hundred, four tens and a white 7-bar
        self.assertEqual(ones_bar(), 7)
        self.assertEqual([p for p, *_ in game._cells].count(art.beads(10)), 4)
        self.assertEqual([p for p, *_ in game._cells].count(art.beads(100)), 1)
        bot.run(STEP)                                              # drawn, too

    def test_counting_out_changes_ten_ones_into_a_ten(self):
        """Ten ones become a ten bar, and ten tens a hundred square.

        It also checks that the buttons stop at the most there is room for.
        """
        # The buttons keep adding past a 9: ten ones change into a ten bar, and
        # ten tens into a hundred square, as beads are exchanged in class. Only
        # the most there is room for stops them.
        def pieces():
            """List the pieces of beads in the tray, biggest first.

            Returns:
                A list with 100 for a hundred square, 10 for a ten bar, and 1 to
                9 for a bar of ones.
            """
            return sorted((n for picture, *_ in game._cells for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 100)
                           if picture is art.beads(n)), reverse=True)

        bot = self.land("medium", "count")
        game = self.ask(bot, Question(12, 9, "+", (), "count")).game
        self.assertEqual((game.worths, game.most), ((10, 1), 99))
        for _ in range(19):
            bot.press(game.plus[1])
        self.assertEqual((game.count, pieces()), (19, [10, 9]))      # a ten bar and a dark blue 9-bar
        bot.press(game.plus[1])
        self.assertEqual((game.count, pieces()), (20, [10, 10]))     # 20: two ten bars, and no ones
        self.assertEqual(game.slot(), "20")
        bot.press(game.undo_btn)
        self.assertEqual((game.count, pieces()), (19, [10, 9]))      # the rub-out button goes back to 19
        bot.press(game.plus[1])
        bot.press(game.plus[1])
        self.assertEqual(game.count, 21)
        bot.press(game.done_btn)
        self.assertEqual(bot.scene.phase, "cheer")                   # 12 + 9 = 21, counted with 21 ones

        bot = self.land("medium", "count")
        game = self.ask(bot, Question(12, 9, "+", (), "count")).game
        self.assertTrue(game.set(95))
        bot.press(game.plus[10])                                     # 105 is more than there is room for
        self.assertEqual(game.count, 95)
        self.assertGreater(game.plus[10].shake_t, 0)
        for _ in range(4):
            bot.press(game.plus[1])
        bot.press(game.plus[1])                                      # nor 100, on Medium
        self.assertEqual(game.count, 99)

        bot = self.land("hard", "count")
        game = self.ask(bot, Question(150, 50, "+", (), "count")).game
        self.assertEqual((game.worths, game.most), ((100, 10, 1), 299))
        self.assertTrue(game.set(99))
        bot.press(game.plus[1])
        self.assertEqual((game.count, pieces()), (100, [100]))       # 99 and one more: a hundred square
        bot.press(game.undo_btn)
        self.assertTrue(game.set(95))
        bot.press(game.plus[10])
        self.assertEqual((game.count, pieces()), (105, [100, 5]))    # 95 and ten more: a hundred and a 5-bar
        bot.press(game.plus[10])
        bot.press(game.plus[10])
        for _ in range(8):
            bot.press(game.plus[10])
        self.assertEqual(game.count, 205)                            # past 199, into the second hundred
        bot.press(game.plus[100])
        self.assertEqual(game.count, 205)                            # 305 is more than there is room for
        self.assertTrue(game.set(299))
        bot.press(game.plus[1])
        self.assertEqual(game.count, 299)
        bot.press(game.undo_btn)
        self.assertEqual(game.count, 298)                            # typed, it still comes back one at a time
        bot.run(STEP)                                                # drawn, too

    def test_everything_that_can_be_counted_out_fits_in_the_tray(self):
        """Every number that can be counted out fits inside the tray."""
        # In every land of every level: each number the buttons can count out
        # (up to 299 on Hard, where the biggest number is 200) fits inside the
        # tray's border, and the buttons all fit on the screen.
        screen = pygame.Rect(0, 0, W, H)
        for level, cfg in DIFFICULTIES.items():
            bot = self.land(level, "count")
            for cap in sorted(set(cfg["caps"])):
                bot.scene.cap = cap                                # as it is in that land
                game = self.ask(bot, Question(1, 1, "+", (), "count")).game
                self.assertGreaterEqual(game.most, cap, cap)
                inside = game.tray.inflate(-8, -8)
                for n in range(game.most + 1):
                    self.assertTrue(game.set(n), n)
                    for picture, x, y in game._cells:
                        spot = picture.get_rect(center=(round(game.tray.centerx + x), round(game.tray.centery + y)))
                        self.assertTrue(inside.contains(spot), f"{n} in a land up to {cap} ({level})")
                self.assertFalse(game.set(game.most + 1), cap)
                for b in game.buttons():
                    self.assertTrue(screen.contains(b.rect), f"{b.label} ({level}, up to {cap})")
                bot.run(STEP)                                      # drawn, too


if __name__ == "__main__":
    unittest.main()

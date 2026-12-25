"""Checks on the puzzles themselves. Needs no screen and no pygame.

Run with:  python3 -m unittest discover -s tests
"""

import itertools
import os
import random
import sys
import unittest
from collections import Counter
from functools import lru_cache

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cat_adventure.config import DEFAULT_KINDS, DIFFICULTIES, LAND_GAMES, LANDS, QUESTIONS_PER_LAND
from cat_adventure.questions import (COMPARE, GAMES, HOPS, KINDS, SAME_CHANCE, TIMES_TABLES, Question,
                                     QuestionMaker, plan, possible_sums, tidy_kinds)

LAND_KINDS = tuple(plan(DEFAULT_KINDS, LAND_GAMES))   # what each land asks, with what is ticked to begin with
PICK = ("pick",) * len(LANDS)
SUMS = tuple(k for k in KINDS if k != COMPARE)
# Other mixes of puzzles to try, each as (what each land asks, the game each
# land plays): every kind on its own, all five, all the sums, and all five in
# every land. There are many, so each gets fewer play-throughs.
MIXES = tuple((tuple(plan(kinds, LAND_GAMES)), LAND_GAMES) for kinds in [(k,) for k in KINDS] + [KINDS, SUMS]) \
    + (((KINDS,) * len(LANDS), LAND_GAMES),)
MIX_SEEDS = 60


def too_easy(a, op, b):
    """Tell whether a puzzle is almost too easy.

    These are the likes of 3 - 3, 5 × 1, 1 × 5, 6 ÷ 1 and 6 ÷ 6: worth meeting,
    but only now and then.

    Args:
        a: The first number in the puzzle.
        op: The kind of puzzle: "+", "-", "*", "/" or "<>".
        b: The second number in the puzzle.

    Returns:
        True if it is almost too easy.
    """
    return (op == "-" and a == b) or (op == "*" and 1 in (a, b)) or (op == "/" and b in (1, a))


@lru_cache(maxsize=None)
def how_many_easy(cap, op):
    """Count the almost too easy puzzles of one kind.

    Args:
        cap: The biggest number the puzzles may use.
        op: The kind of puzzle: "+", "-", "*", "/" or "<>".

    Returns:
        Two numbers: how many are almost too easy, and how many puzzles there
        are in all.
    """
    sums = possible_sums(cap, op)
    return sum(too_easy(*s) for s in sums), len(sums)


def play(caps, choices, seed, ops=LAND_KINDS, games=None, plus_minus_game=None):
    """Play one whole game through, and gather its puzzles.

    Args:
        caps: The biggest number in each land.
        choices: How many answer buttons there are.
        seed: The starting point for chance: the same one gives the same game.
        ops: The kinds of puzzle each land asks.
        games: The game each land plays. Left out, every land plays "pick".
        plus_minus_game: The game for adding and taking away. Left out, they are
            played with the land's own.

    Returns:
        For each land, a list of the puzzles it asked.
    """
    maker = QuestionMaker(caps, ops, choices, random.Random(seed), games, plus_minus_game)
    return [[maker.make(land) for _ in range(QUESTIONS_PER_LAND)] for land in range(len(LANDS))]


@lru_cache(maxsize=None)
def journeys(seeds=200, ops=LAND_KINDS, games=PICK):
    """Play many whole games at each level, and gather their puzzles.

    They are worked out once and shared by all the tests.

    Args:
        seeds: How many games to play at each level.
        ops: The kinds of puzzle each land asks.
        games: The game each land plays.

    Returns:
        A list with (level, land, puzzles) for every land of every game.
    """
    return [(level, land, questions)
            for level, cfg in DIFFICULTIES.items()
            for seed in range(seeds)
            for land, questions in enumerate(play(cfg["caps"], cfg["choices"], seed, ops, games))]


def every_journey():
    """Go through the puzzles of all the games, and of all the MIXES.

    Yields:
        For every land of every game: (level, land, the kinds of puzzle it asks,
        the game it plays, puzzles).
    """
    for level, land, questions in journeys():
        yield level, land, LAND_KINDS[land], PICK[land], questions
    for ops, games in MIXES:
        for level, land, questions in journeys(MIX_SEEDS, ops, games):
            yield level, land, ops[land], games[land], questions


class QuestionTests(unittest.TestCase):
    def test_answer(self):
        """Every kind of puzzle knows its own answer."""
        self.assertEqual(Question(3, 2, "+", (4, 5, 6)).answer, 5)
        self.assertEqual(Question(7, 3, "-", (3, 4, 5)).answer, 4)
        self.assertEqual(Question(3, 4, "*", (11, 12, 13)).answer, 12)
        self.assertEqual(Question(12, 3, "/", (3, 4, 5)).answer, 4)
        signs = ("<", "=", ">")
        self.assertEqual([Question(a, b, "<>", signs, "compare").answer for a, b in ((7, 5), (5, 7), (6, 6))],
                         [">", "<", "="])                # the sign that goes between the two numbers

    def test_every_land_is_configured(self):
        """The settings in config.py have something for every land."""
        self.assertEqual(len(LAND_GAMES), len(LANDS))
        self.assertTrue(set(LAND_GAMES) <= set(GAMES))
        self.assertEqual(tidy_kinds(DEFAULT_KINDS), tuple(DEFAULT_KINDS))   # all known, each once, in order
        for cfg in DIFFICULTIES.values():
            self.assertEqual(len(cfg["caps"]), len(LANDS))

    def test_kinds_are_tidied(self):
        """Kinds of puzzle are put in order, and anything unknown is dropped."""
        self.assertEqual(tidy_kinds(["/", "+", "<>", "+"]), ("+", "<>", "/"))   # in order, each once
        self.assertEqual(tidy_kinds(("*", "x", "plus")), ("*",))                # unknown ones are dropped
        self.assertEqual(tidy_kinds({"-", "*"}), ("-", "*"))
        self.assertEqual(tidy_kinds(KINDS), KINDS)
        for junk in ("+-", "+", "", None, 7, [], (), ["+", 7], [["+"]], {"+": 1}):
            self.assertEqual(tidy_kinds(junk), (), junk)

    def test_what_each_land_asks(self):
        """The kinds that are ticked are dealt out to the lands as planned."""
        lands = ("count", "pick", "hop", "compare", "stars")
        self.assertEqual(plan(("+", "-", "<>"), lands), [("+",), ("-",), ("+",), ("<>",), ("+", "-")])
        self.assertEqual(plan(("+", "-"), lands), [("+",), ("-",), ("+",), ("-",), ("+", "-")])
        self.assertEqual(plan(("*",), lands), [("*",)] * 5)
        self.assertEqual(plan(("<>",), lands), [("<>",)] * 5)
        self.assertEqual(plan(KINDS, lands), [("+",), ("-",), ("*",), ("<>",), ("/",)])
        self.assertEqual(plan(("+", "-", "*", "/"), lands), [("+",), ("-",), ("*",), ("/",), ("+", "-", "*", "/")])
        self.assertEqual(plan(("+", "<>"), lands), [("+",), ("+",), ("+",), ("<>",), ("+",)])
        for games in (("pick",) * 5, ("compare",) * 5):  # no land of its own for comparing
            self.assertEqual(plan(("+", "<>"), games), [("+",), ("<>",), ("+",), ("<>",), ("+", "<>")], games)
        self.assertEqual(plan(KINDS, ("pick",) * 5), [("+",), ("-",), ("<>",), ("*",), ("/",)])
        self.assertEqual(plan(("+",), ("compare",) * 5), [("+",)] * 5)
        self.assertEqual(plan(["<>", "-", "+"], lands), plan(("+", "-", "<>"), lands))   # in any order
        for nothing in ((), [], "+-", ["x"]):
            with self.assertRaises(ValueError):
                plan(nothing, lands)

    def test_every_land_asks_something_and_everything_ticked_is_asked(self):
        """No land is left empty, and no ticked kind is left out."""
        for n in range(1, len(KINDS) + 1):
            for kinds in itertools.combinations(KINDS, n):
                for games in (LAND_GAMES, PICK, ("compare",) * len(LANDS)):
                    asks, where = plan(kinds, games), f"{kinds} in {games}"
                    self.assertEqual(len(asks), len(games), where)
                    self.assertEqual({k for ask in asks for k in ask}, set(kinds), where)
                    for ask in asks:
                        self.assertTrue(ask, where)
                        self.assertEqual(ask, tidy_kinds(ask), where)
                    if COMPARE in kinds and n > 1 and "compare" in games and set(games) != {"compare"}:
                        # Comparing has the "compare" land to itself, and is not asked anywhere else.
                        for ask, game in zip(asks, games):
                            self.assertEqual(ask == (COMPARE,), game == "compare", where)
                            self.assertTrue(ask == (COMPARE,) or COMPARE not in ask, where)

    def test_numbers_stay_in_range(self):
        """No number is too big, negative or left with a remainder."""
        for level, land, kinds, _, questions in every_journey():
            cap = DIFFICULTIES[level]["caps"][land]
            for q in questions:
                where = f"{level} land {land}: {q}"
                self.assertIn(q.op, kinds, where)
                self.assertTrue(1 <= q.a <= cap and 1 <= q.b <= cap, where)
                if q.op != COMPARE:
                    self.assertTrue(0 <= q.answer <= cap, where)    # never a negative answer
                if q.op == "/":
                    self.assertEqual(q.a % q.b, 0, where)           # nothing left over

    def test_answer_buttons(self):
        """The right answer is always on a button, and no button is doubled."""
        for level, land, _, _, questions in every_journey():
            want = DIFFICULTIES[level]["choices"]
            for q in questions:
                where = f"{level} land {land}: {q}"
                if q.game == "count":
                    self.assertEqual(q.choices, (), where)         # nothing to pick: it is counted out
                    continue
                self.assertIn(q.answer, q.choices, where)
                if q.game == "compare":
                    self.assertEqual(q.choices, ("<", "=", ">"), where)
                elif q.game == "hop":
                    start = q.choices[0]
                    self.assertEqual(q.choices, tuple(range(start, start + HOPS + 1)), where)
                    self.assertGreaterEqual(start, 0, where)
                else:
                    self.assertEqual(len(q.choices), want, where)
                    self.assertEqual(len(set(q.choices)), want, where)       # no doubles
                    self.assertEqual(list(q.choices), sorted(q.choices), where)
                    self.assertGreaterEqual(min(q.choices), 0, where)

    def test_comparing_is_always_played_as_compare_and_a_sum_never_is(self):
        """Comparing has a game of its own, which no sum is ever played as."""
        for level, land, _, game, questions in every_journey():
            for q in questions:
                want = "compare" if q.op == COMPARE else "pick" if game == "compare" else game
                self.assertEqual(q.game, want, f"{level} land {land} plays {game}: {q}")
        for game in GAMES:                               # even when every land is made to play one game
            for land in play((10,) * len(LANDS), 3, 1, ((COMPARE, "+", "*"),) * len(LANDS), (game,) * len(LANDS)):
                for q in land:
                    self.assertEqual(q.game, "compare" if q.op == COMPARE else "pick" if game == "compare" else game)

    def test_adding_and_taking_away_play_the_levels_game_in_every_land(self):
        """The level sets how adding and taking away are answered."""
        # Adding and taking away are answered the same way in every land, as
        # the level says, even in the land that plays "compare". Times and
        # sharing play the land's own game ("pick" in the "compare" land), and
        # comparing is always "compare".
        for level, cfg in DIFFICULTIES.items():
            how = cfg["plus_minus_game"]
            self.assertIn(how, GAMES, level)
            self.assertNotEqual(how, "compare", level)      # that is for comparing
            seen = set()
            for seed in range(10):
                maker = QuestionMaker(cfg["caps"], (KINDS,) * len(LANDS), cfg["choices"], random.Random(seed),
                                      LAND_GAMES, how)
                for land, game in enumerate(LAND_GAMES):
                    for _ in range(QUESTIONS_PER_LAND):
                        q = maker.make(land)
                        seen.add((land, q.op))
                        if q.op in ("+", "-"):
                            want = how
                        elif q.op == COMPARE:
                            want = "compare"
                        else:
                            want = "pick" if game == "compare" else game
                        where = f"{level} land {land} plays {game}: {q}"
                        self.assertEqual(q.game, want, where)
                        if want == "count":
                            self.assertEqual(q.choices, (), where)
                        elif want == "pick":
                            self.assertEqual(len(q.choices), cfg["choices"], where)
            self.assertEqual(seen, {(land, op) for land in range(len(LANDS)) for op in KINDS}, level)
        # Any game will do for adding and taking away, except "compare": a sum is never played that way.
        for how in GAMES:
            for land in play((10,) * len(LANDS), 3, 1, ((COMPARE, "+", "-", "*"),) * len(LANDS), LAND_GAMES, how):
                for q in land:
                    if q.op in ("+", "-"):
                        self.assertEqual(q.game, "pick" if how == "compare" else how, q)

    def test_no_repeats_within_a_land(self):
        """A land asks the same puzzle twice only when it has run out."""
        # A sum may only come round again once every possible one has been used.
        for level, land, kinds, _, questions in every_journey():
            cap = DIFFICULTIES[level]["caps"][land]
            for op in kinds:
                sums = [(q.a, q.op, q.b) for q in questions if q.op == op]
                most = min(len(sums), len(possible_sums(cap, op)))
                self.assertEqual(len(set(sums)), most, f"{level} land {land}: {sums}")

    def test_possible_sums(self):
        """The lists of adding and taking-away puzzles are as they should be."""
        self.assertEqual(sorted(possible_sums(4, "+")),
                         [(1, "+", 1), (1, "+", 2), (1, "+", 3), (2, "+", 1), (2, "+", 2), (3, "+", 1)])
        self.assertEqual(sorted(possible_sums(3, "-")),
                         [(2, "-", 1), (2, "-", 2), (3, "-", 1), (3, "-", 2), (3, "-", 3)])
        for cap in list(range(3, 21)) + [50, 200]:
            for a, op, b in possible_sums(cap, "+") + possible_sums(cap, "-"):
                self.assertTrue(1 <= b and 1 <= a <= cap)
                self.assertTrue(0 <= (a + b if op == "+" else a - b) <= cap)

    def test_possible_times_sharing_and_comparing(self):
        """The lists of the other kinds of puzzle are as they should be."""
        self.assertEqual(sorted(possible_sums(6, "*")),
                         [(1, "*", 3), (1, "*", 4), (1, "*", 5), (1, "*", 6), (2, "*", 2), (2, "*", 3),
                          (3, "*", 1), (3, "*", 2), (4, "*", 1), (5, "*", 1), (6, "*", 1)])
        self.assertEqual(sorted(possible_sums(6, "/")),
                         [(3, "/", 1), (3, "/", 3), (4, "/", 1), (4, "/", 2), (4, "/", 4), (5, "/", 1),
                          (5, "/", 5), (6, "/", 1), (6, "/", 2), (6, "/", 3), (6, "/", 6)])
        self.assertEqual(sorted(possible_sums(4, "<>")),
                         [(1, "<>", 2), (1, "<>", 3), (2, "<>", 1), (2, "<>", 2), (2, "<>", 3), (2, "<>", 4),
                          (3, "<>", 1), (3, "<>", 2), (3, "<>", 3), (3, "<>", 4), (4, "<>", 2), (4, "<>", 3),
                          (4, "<>", 4)])
        self.assertIn((2, "*", 50), possible_sums(200, "*"))        # 50 twos is in the two times table...
        self.assertNotIn((13, "*", 13), possible_sums(200, "*"))    # ...but 13 × 13 is in none of them
        self.assertIn((12, "/", 3), possible_sums(20, "/"))
        for cap in list(range(3, 21)) + [30, 40, 50, 120, 160, 200]:
            low, near, every = max(2, cap // 2), max(2, cap // 8), range(1, cap + 1)
            times = possible_sums(cap, "*")
            self.assertEqual(len(set(times)), len(times), cap)
            self.assertEqual(set(times), {(a, "*", b) for a in every for b in every
                                          if low <= a * b <= cap and min(a, b) <= TIMES_TABLES}, cap)
            shares = possible_sums(cap, "/")         # the same facts the other way round
            self.assertEqual(sorted(shares), sorted((a * b, "/", b) for a, _, b in times), cap)
            for a, _, b in shares:
                self.assertTrue(a % b == 0 and 1 <= a // b and low <= a <= cap, (cap, a, b))
            pairs = possible_sums(cap, "<>")
            self.assertEqual(len(set(pairs)), len(pairs), cap)
            self.assertEqual(set(pairs), {(a, "<>", b) for a in every for b in every
                                          if max(a, b) >= low and abs(a - b) <= near}, cap)
            self.assertTrue(any(a == b for a, _, b in pairs), cap)   # equal numbers can be asked
        with self.assertRaises(ValueError):
            possible_sums(10, "+-")

    def test_zero_answers_are_occasional(self):
        """An answer of 0 comes up now and then, but never twice in a land."""
        for level in DIFFICULTIES:                      # never common...
            answers = [q.answer for lv, _, qs in journeys() if lv == level for q in qs]
            self.assertLess(answers.count(0) / len(answers), 0.08, level)
        for level, land, questions in journeys():       # ...and never two in one land
            zeros = sum(q.answer == 0 for q in questions)
            self.assertLessEqual(zeros, 1, f"{level} land {land}")
        # But with small numbers "3 - 3 = 0" does turn up now and then. (Among
        # big numbers it is rare anyway, so this plays a little level of its own.)
        small = [q.answer for seed in range(200) for qs in play((5,) * len(LANDS), 3, seed) for q in qs]
        self.assertGreater(small.count(0) / len(small), 0.005)

    def test_right_answer_is_not_always_in_the_same_place(self):
        """The right answer moves about among the buttons."""
        spots = set()
        for _, _, questions in journeys(seeds=20):
            spots.update(q.choices.index(q.answer) for q in questions)
        self.assertGreaterEqual(len(spots), 3)

    def test_almost_too_easy_sums_are_occasional(self):
        """Puzzles that are almost too easy are met only now and then."""
        # 3 - 3, 5 × 1 and 6 ÷ 6 come now and then, and one in a land is plenty: a
        # second only comes when a kind of sum has run out of others (as times
        # does in the smallest lands, where 2 × 2, 2 × 3 and 3 × 2 are all there is).
        likely, easy = Counter(), Counter()
        for level, land, kinds, _, questions in every_journey():
            cap = DIFFICULTIES[level]["caps"][land]
            short = 0
            for op in kinds:
                n_easy, n_all = how_many_easy(cap, op)
                short += max(0, sum(q.op == op for q in questions) - (n_all - n_easy))
            found = [too_easy(q.a, q.op, q.b) for q in questions]
            self.assertLessEqual(sum(found), 1 + short, f"{level} land {land}: {questions}")
            if not short:
                for q, e in zip(questions, found):
                    n_easy, n_all = how_many_easy(cap, q.op)
                    likely[q.op] += n_easy / n_all       # how many there would be, picked like any other sum
                    easy[q.op] += e
        # Where there are others to ask, they are met far less often than that.
        for op, n in likely.items():
            self.assertLessEqual(easy[op], n / 2, f"{op}: {easy[op]} of a likely {n:.0f}")

    def test_the_same_now_and_then_but_never_twice_in_a_land(self):
        """Equal numbers to compare come now and then, once in a land at most.
        """
        same = asked = 0
        bigger = Counter()
        for level, land, _, _, questions in every_journey():
            pairs = [(q.a, q.b) for q in questions if q.op == COMPARE]
            twins = sum(a == b for a, b in pairs)
            self.assertLessEqual(twins, 1, f"{level} land {land}: {pairs}")
            bigger.update(">" if a > b else "<" for a, b in pairs if a != b)
            if len(pairs) == QUESTIONS_PER_LAND:          # a land of nothing but comparing
                same, asked = same + twins, asked + len(pairs)
        # Each comparison has a SAME_CHANCE of equal numbers until a land has had one,
        # which comes to a little under one time in five (about one in seven).
        expected = (1 - (1 - SAME_CHANCE) ** QUESTIONS_PER_LAND) / QUESTIONS_PER_LAND
        self.assertAlmostEqual(same / asked, expected, delta=0.02)
        self.assertTrue(0.1 < same / asked <= 0.2, same / asked)
        self.assertAlmostEqual(bigger[">"] / bigger["<"], 1, delta=0.1)   # the bigger one is on either side

    def test_mixed_lands_are_a_fair_mix(self):
        """A land with several kinds of puzzle asks each about as often."""
        # Every single game, not just on average: no kind is asked more than
        # once more than any other.
        for level, land, kinds, _, questions in every_journey():
            if len(kinds) > 1:
                counts = [sum(q.op == op for q in questions) for op in kinds]
                self.assertLessEqual(max(counts) - min(counts), 1, f"{level} land {land}: {kinds} asked {counts}")


if __name__ == "__main__":
    unittest.main()

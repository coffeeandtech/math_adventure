"""Makes the puzzles: sums of every kind, and comparing two numbers. Plain
Python with no graphics, so it is easy to test."""

import random
from dataclasses import dataclass
from functools import lru_cache

# Every kind of puzzle, in the order they are offered (config.py says which
# are ticked the first time somebody plays):
#   "+"   adding                    "*"   times
#   "-"   taking away               "/"   sharing
#   "<>"  comparing. Two numbers side by side: which sign goes between them, <, = or >?
# All but "<>" are sums.
KINDS = ("+", "-", "<>", "*", "/")
COMPARE = "<>"
# How each kind is written on the screen (config.py has what each is called).
SIGNS = {"+": "+", "-": "−", "<>": "< = >", "*": "×", "/": "÷"}
TIMES_TABLES = 12   # times tables go up to 12, so in a times sum the smaller number is 12 at most

EASY_WEIGHT = 0.25  # a sum that is almost too easy (3 - 3, 5 × 1, 6 ÷ 6) is worth meeting, but only now and then
SEEN_WEIGHT = 0.25  # a sum from an earlier land may come back, but new ones are likelier
SAME_CHANCE = 0.2   # the chance comparing has the same number on both sides (but not twice in one land)
# The likely mix-up in each kind of sum, which makes a tempting wrong answer:
# taking away instead of adding, adding instead of times, and so on.
MIX_UP = {"+": "-", "-": "+", "*": "+", "/": "-"}

# The games that can be played with a puzzle. Times and sharing play each
# land's own game, while adding and taking away are played the same way in
# every land, set by the level (config.py says which: LAND_GAMES, and
# plus_minus_game in DIFFICULTIES). Whatever the game, the answer can be typed.
#   "pick"     tap the button with the answer
#   "count"    tap out the answer, one thing (or one bead, ten bar or hundred square) at a time
#   "hop"      tap the answer on a number line
#   "compare"  pick the sign that goes between two numbers: <, = or >. Only
#              comparing is played this way, and it always is.
#   "stars"    tap the star with the answer, to join up a picture in the sky
GAMES = ("pick", "count", "hop", "compare", "stars")
HOPS = 10           # a number line has this many hops, so one more number than that
MOST_ONES = 20      # up to here an answer is counted out in ones; beyond, in tens and ones


def work_out(a, op, b):
    """What a sum comes to. For "<>" (comparing) it is the sign that
    belongs between the two numbers: ">", "<" or "="."""
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        return a // b
    return ">" if a > b else "<" if a < b else "="


@dataclass(frozen=True)
class Question:
    a: int
    b: int
    op: str                # the kind of puzzle (see KINDS). In "<>", a is on the left and b on the right
    choices: tuple         # what there is to pick from, smallest first (nothing, in "count")
    game: str = "pick"     # the game being played (see GAMES)

    @property
    def answer(self):
        """What the sum comes to. For comparing it is the sign that
        belongs between the two numbers: ">", "<" or "="."""
        return work_out(self.a, self.op, self.b)


def counters(cap):
    """What an answer is counted out with when `cap` is the land's biggest
    number: what each button adds, biggest first, and the most that can be
    counted out altogether.

    Ten ones change into a ten, and ten tens into a hundred, as they do with
    the beads, so 19 and one more is 20, and 95 and ten more is 105. A button
    only stops adding when that would go past the most."""
    if cap <= MOST_ONES:
        return (1,), 10 if cap <= 10 else MOST_ONES
    if cap < 100:
        return (10, 1), 99
    return (100, 10, 1), 100 * max(2, min(9, cap // 100)) + 99


def tidy_kinds(kinds):
    """The kinds of puzzle in `kinds` that the game knows (see KINDS), each
    once, in the order they are offered. Anything that is not a list (or a
    tuple, or a set) of kinds comes back as ()."""
    if not isinstance(kinds, (list, tuple, set, frozenset)) or not all(isinstance(k, str) for k in kinds):
        return ()
    return tuple(k for k in KINDS if k in kinds)


def plan(kinds, games):
    """What each land asks: one tuple of kinds of puzzle for every land, when
    `kinds` are the ones ticked and games[land] is the game each land plays.

    Comparing has a land of its own: the land that plays "compare". The
    sums take the other lands in turn, and the last land mixes them. When
    there are as many kinds as lands, each simply gets its own. With no land
    of its own (only comparing is ticked, or no land plays "compare", or
    every land does), comparing takes its turn like the rest.
    """
    kinds = tidy_kinds(kinds)
    if not kinds:
        raise ValueError("at least one kind of puzzle has to be ticked")
    sums = [k for k in kinds if k != COMPARE]
    homes = [land for land, game in enumerate(games) if game == "compare"] if COMPARE in kinds and sums else []
    if len(homes) == len(games):
        homes = []                            # no land would be left for the sums
    turns = sums if homes else list(kinds)   # with no land of its own, comparing takes its turn like the rest
    lands = [land for land in range(len(games)) if land not in homes]
    early, last = lands[:-1], lands[-1]
    asks = [(COMPARE,)] * len(games)
    if len(turns) < len(lands):              # the sums go round in turn, then all of them in the last land
        for n, land in enumerate(early):
            asks[land] = (turns[n % len(turns)],)
        asks[last] = tuple(turns)
    else:                                    # one land each (any left over share the last land)
        for n, land in enumerate(early):
            asks[land] = (turns[n],)
        asks[last] = tuple(turns[len(early):])
    return asks


@lru_cache(maxsize=None)
def possible_sums(cap, op):
    """Every puzzle of one kind a land may ask, as (a, op, b), when `cap` is
    its biggest number.

    Totals stay in the upper half of the range so that harder levels do not
    ask 1 + 1 (in sharing, that is the number shared out; in comparing,
    the bigger of the two), and no answer is ever below zero. Times sums keep
    to the times tables, sharing always comes out exact with none left over,
    and two numbers to compare are close enough to need a moment's thought.
    """
    low = max(2, cap // 2)
    if op == "+":
        return tuple((a, "+", total - a) for total in range(low, cap + 1) for a in range(1, total))
    if op == "-":
        return tuple((a, "-", b) for a in range(low, cap + 1) for b in range(1, a + 1))
    if op == "*":
        return tuple((a, "*", b) for a in range(1, cap + 1) for b in range(1, cap // a + 1)
                     if a * b >= low and min(a, b) <= TIMES_TABLES)
    if op == "/":   # the times sums the other way round: 3 × 4 = 12 becomes 12 ÷ 4 = 3
        return tuple((a * b, "/", b) for a, _, b in possible_sums(cap, "*"))
    if op == COMPARE:
        near = max(2, cap // 8)
        return tuple((a, COMPARE, b) for a in range(1, cap + 1)
                     for b in range(max(1, a - near), min(cap, a + near) + 1) if max(a, b) >= low)
    raise ValueError(f"not a kind of puzzle: {op!r}")


def _too_easy(a_sum):
    """3 - 3, 5 × 1, 1 × 5, 6 ÷ 1 and 6 ÷ 6: worth meeting, but only now and then."""
    a, op, b = a_sum
    return (op == "-" and a == b) or (op == "*" and 1 in (a, b)) or (op == "/" and b in (1, a))


class QuestionMaker:
    """Hands out puzzles for one play-through, trying not to repeat itself.

    caps[land] is the biggest number allowed in that land, ops[land] the
    kinds of puzzle it asks, such as ("+",) or ("+", "-") (see KINDS, and
    plan), and games[land] which game it plays with times and sharing (see
    GAMES; left out, every land plays "pick"). Adding and taking away are
    played with `plus_minus_game` in every land, the level's way of
    answering them (left out, they play the land's game too). Comparing is
    always played as "compare", and a sum never is: in a land that plays
    "compare", a sum is played as "pick".
    """

    def __init__(self, caps, ops, n_choices, rng=None, games=None, plus_minus_game=None):
        self.caps = caps
        self.ops = ops
        self.games = games or ("pick",) * len(caps)
        self.plus_minus_game = plus_minus_game
        self.n_choices = n_choices
        self.rng = rng or random.Random()
        self._asked = set()   # every sum asked so far this game
        self._here = []       # sums asked in the current land, in order
        self._land = None

    def make(self, land):
        if land != self._land:
            self._land, self._here = land, []
        cap = self.caps[land]
        op = self._next_op(self.ops[land])
        sums = possible_sums(cap, op)
        # Never repeat a sum within a land (unless there are no others left)...
        fresh = [s for s in sums if s not in self._here]
        # ...and one that is almost too easy (3 - 3, 5 × 1) per land is plenty.
        if any(_too_easy(s) for s in self._here):
            fresh = [s for s in fresh if not _too_easy(s)] or fresh
        fresh = fresh or sums
        if op == COMPARE:
            fresh = self._same_or_not(fresh)
        weights = [(SEEN_WEIGHT if s in self._asked else 1.0)
                   * (EASY_WEIGHT if _too_easy(s) else 1.0) for s in fresh]
        a, _, b = self.rng.choices(fresh, weights)[0]
        self._asked.add((a, op, b))
        self._here.append((a, op, b))
        game, answer = self.game_for(land, op), work_out(a, op, b)
        if game == "count":
            return Question(a, b, op, (), game)
        if game == "hop":
            return Question(a, b, op, self._line(answer, cap), game)
        if game == "compare":
            return Question(a, b, op, ("<", "=", ">"), game)
        return Question(a, b, op, self._near(answer, work_out(a, MIX_UP[op], b), cap), game)

    def memory(self):
        """What a saved game has to keep so as not to repeat itself later:
        the sums asked in this land, and in the whole game."""
        return dict(here=list(self._here), asked=sorted(self._asked))

    def remember(self, land, here, asked):
        """Pick up where a saved game left off (see memory)."""
        self._land, self._here, self._asked = land, list(here), set(asked)

    def _next_op(self, ops):
        """In a land that mixes kinds of puzzle, keep them in balance."""
        asked = {op: sum(1 for _, o, _ in self._here if o == op) for op in ops}
        fewest = min(asked.values())
        return self.rng.choice([op for op in ops if asked[op] == fewest])

    def game_for(self, land, op):
        """The game a puzzle of kind `op` is played with in a land. Adding
        and taking away play the level's game (plus_minus_game), the same in
        every land; times and sharing play the land's own. Comparing is
        always played as "compare", and a sum never is (there, it is simply
        picked)."""
        if op == COMPARE:
            return "compare"
        game = self.plus_minus_game if op in ("+", "-") and self.plus_minus_game else self.games[land]
        return "pick" if game == "compare" else game

    def _same_or_not(self, pairs):
        """Two numbers to compare. Now and then they are the same (see
        SAME_CHANCE), but never twice in one land."""
        same = [p for p in pairs if p[0] == p[2]]
        different = [p for p in pairs if p[0] != p[2]]
        had_same = any(a == b for a, op, b in self._here if op == COMPARE)
        if not had_same and self.rng.random() < SAME_CHANCE:
            return same or different
        return different or same

    def _near(self, right, tempting, cap):
        """Numbers to pick from: the right one, with wrong ones close by.
        `tempting` is a wrong one that comes from a likely mistake."""
        near = {right - 2, right - 1, right + 1, right + 2, tempting}
        pool = sorted(n for n in near if n != right and 0 <= n <= cap + 2)
        self.rng.shuffle(pool)
        need = self.n_choices - 1
        wrong = pool[:need]
        step = 3
        while len(wrong) < need:  # only when the right one is close to zero
            for n in (right + step, right - step):
                if n >= 0 and n not in wrong and len(wrong) < need:
                    wrong.append(n)
            step += 1
        return tuple(sorted(wrong + [right]))

    def _line(self, answer, cap):
        """The numbers along a number line that has the answer somewhere on
        it. Small numbers get the whole line, from 0; bigger ones a stretch
        of it, and the answer may be anywhere along that."""
        start = 0 if cap <= HOPS else max(0, answer - self.rng.randint(0, HOPS))
        return tuple(range(start, start + HOPS + 1))

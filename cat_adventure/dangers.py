"""The "Uh-oh!" moments on the adventure: each land's danger, and when they
come. Plain Python with no graphics, so it is easy to test. (How they look
and move is in uh_oh.py.)

Now and then something gets in the cats' way, and the player puts it right
by solving a few puzzles. On the screen it is never called a danger: it is
an "Uh-oh!". It is never frightening and never in a hurry. A wrong answer
does not make it worse; it simply waits until it is put right.

config.py says how many lands have one in each adventure (DANGERS) and how
many puzzles it takes to put one right (DANGER_PUZZLES).
"""

from dataclasses import dataclass

from .config import DANGER_PUZZLES, DANGERS, LANDS, QUESTIONS_PER_LAND


@dataclass(frozen=True)
class Danger:
    line: str    # what it is, said when it comes: "A giant snowball!"
    goal: str    # what puts it right, at the top of the screen while it is there
    cheer: str   # said after "Hooray!" once it is put right


# Each land's own Uh-oh!, by the land's key (see LANDS in config.py).
BY_LAND = {
    "meadow": Danger("A rain cloud!", "Chase the cloud away!", "A rainbow!"),
    "woods": Danger("A log on the path!", "Roll the log away!", "The path is clear!"),
    "river": Danger("A stone floated away!", "Make a lily pad path!", "A lily pad path!"),
    "mountain": Danger("A giant snowball!", "Build a snow wall!", "A snowman friend!"),
    "night": Danger("A cloud hid the moon!", "Light up the fireflies!", "The moon is back!"),
}


def nearest(value, low, high=None):
    """A setting from config.py as the nearest whole number that works: no
    lower than `low`, and no higher than `high` (if there is a highest)."""
    n = max(low, round(value))
    return n if high is None else min(high, n)


COUNT = nearest(DANGERS, 0, len(LANDS))   # how many lands have an Uh-oh! in each adventure
PUZZLES = nearest(DANGER_PUZZLES, 1)      # how many puzzles put one right


def pick(rng, count=None, per_land=QUESTIONS_PER_LAND, keys=None):
    """Which lands have an Uh-oh! in a new adventure, and when each comes:
    {land key: how many of the land's puzzles are solved when it comes}.

    `rng` is a random.Random. `count` lands get one (left out, COUNT), out
    of `keys` (left out, every land), and `per_land` is how many puzzles a
    land has. An Uh-oh! comes after the first puzzle at the soonest and
    after the next-to-last at the latest, never before the first or after
    the last; so with fewer than two puzzles in a land there is no room for
    one, and there are none."""
    keys = [key for key in (keys or [land["key"] for land in LANDS]) if key in BY_LAND]
    count = COUNT if count is None else nearest(count, 0, len(keys))
    if per_land < 2:
        return {}
    return {key: rng.randint(1, per_land - 1) for key in sorted(rng.sample(keys, count), key=keys.index)}

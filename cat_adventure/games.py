"""The games a puzzle can be played with.

Times and sharing play each land's own game, so that no two lands feel the
same (config.py says which land plays which: LAND_GAMES). Adding and taking
away are played the same way in every land, set by the level (plus_minus_game
in DIFFICULTIES), and comparing is always played with Compare. In every game
the answer can be typed as well. The sum itself, and what there is to pick
from, come from questions.py; a game decides how it is put to the player and
how the answer is given.
"""

import math
import random

import pygame

from . import art
from .config import QUESTIONS_PER_LAND, W
from .gfx import clamp, darken, draw_text, ease_out_back, panel
from .questions import SIGNS, counters
from .ui import GREEN, GREY, ORANGE, WHITE, Button, StarButton, number_color

ROW = 350                                   # the things to tap begin here, just under the card


def sign(q):
    """Look up the sign in the middle of a sum.

    Args:
        q: The puzzle (see Question in questions.py).

    Returns:
        The sign: +, −, × or ÷.
    """
    return SIGNS[q.op]


def groups(n):
    """Say how many groups there are, in words.

    Args:
        n: How many.

    Returns:
        "3 groups", say, or "1 group".
    """
    return f"{n} group" if n == 1 else f"{n} groups"


def number_button(rect, n, size, tag=None, **more):
    """Make a button with a number on it, in the number's bead colour.

    A 7 is white, and 47 is gold: see number_color in ui.py.

    Args:
        rect: Where it goes on the board, as (x, y, width, height).
        n: The number.
        size: How big the writing is.
        tag: What the button stands for. Left out, it is the number.
        **more: Anything else to pass on to Button (see ui.py).

    Returns:
        The button.
    """
    face, ink = number_color(n)
    return Button(rect, str(n), face, size=size, ink=ink, tag=n if tag is None else tag, **more)


class Pick:
    """Tap the button with the answer. The plain game: the others build on it."""

    KEYS = "0123456789"                     # what may be typed instead of clicking (see typed)

    def __init__(self, scene):
        """Get the game ready to be played in a land.

        Args:
            scene: The land this game is played in (see LandScene in scenes.py).
        """
        self.scene = scene                  # the land this game is played in
        self.q = None
        self.choices = []                   # the things there are to pick from

    # ------------------------------------------------------- asking
    def ask(self, q):
        """Put a new puzzle to the player.

        Args:
            q: The puzzle (see Question in questions.py).
        """
        self.q = q
        self.choices = self.lay_out(q)

    def lay_out(self, q):
        """Set out the buttons to pick from, in a row.

        Args:
            q: The puzzle (see Question in questions.py).

        Returns:
            The buttons, from left to right.
        """
        n, bw, gap = len(q.choices), 140, 26
        x0 = W / 2 - (n * bw + (n - 1) * gap) / 2
        return [number_button((x0 + i * (bw + gap), ROW, bw, 90), c, 60).appear(0.3 + 0.07 * i)
                for i, c in enumerate(q.choices)]

    def things(self, n=None):
        """Say how many things there are, in words, such as "3 acorns".

        Args:
            n: How many. Left out, it is the first number of the sum.

        Returns:
            The words.
        """
        n = self.q.a if n is None else n
        one, many = self.scene.land["thing"]
        return f"{n} {one if n == 1 else many}"

    def caption(self, found=False):
        """Choose the words on the card, above the sum.

        Args:
            found: True once the player has got it right.

        Returns:
            The words, such as "3 acorns and 4 more. How many now?".
        """
        q = self.q
        if q.op == "+":
            return f"{self.things()} and {q.b} more. How many now?"
        if q.op == "*":   # 3 × 4: three groups of four
            return f"{groups(q.a)} of {self.things(q.b)}. How many altogether?"
        if q.op == "/":   # 12 ÷ 3: twelve shared out into three groups
            if q.b == 1:
                return f"{self.things()} in 1 group. How many in the group?"
            return f"{self.things()} shared into {q.b} equal groups. How many in each?"
        leave = self.scene.land["leave"][0 if q.b == 1 else 1]
        return f"{self.things()}. {q.b} {leave}. How many are left?"

    def sum(self):
        """Split the big sum into its parts.

        Returns:
            The parts, from left to right, with None where the "?" goes.
        """
        q = self.q
        return [str(q.a), sign(q), str(q.b), "=", None]

    def slot(self):
        """Say what stands where the "?" goes, until the player gets it right.

        Returns:
            What they have typed so far, or "?".
        """
        return self.scene.typed or "?"

    def found(self):
        """Say what stands where the "?" was, once the player gets it right.

        Returns:
            The answer, as writing.
        """
        return str(self.q.answer)

    def slot_fits(self):
        """List everything that may stand where the "?" goes.

        This is so that room can be left for it. What is typed only stays there
        while it could still be one of the choices, so it is never wider than
        the widest of them.

        Returns:
            The pieces of writing.
        """
        return ("?", self.found()) + tuple(b.label for b in self.choices)

    # ---------------------------------------------------- answering
    def buttons(self):
        """List everything there is to tap in this game.

        Returns:
            The buttons.
        """
        return self.choices

    def pressed(self, button):
        """Check whether the button that was tapped has the answer on it.

        Args:
            button: What was tapped.
        """
        if button.tag == self.q.answer:
            self.scene.right(button)
        else:
            self.scene.wrong(button)

    def typed(self, text, final):
        """Try what has been typed so far as the answer.

        Typing the number (or, when comparing, the sign) works as well as
        clicking it. For numbers of more than one digit we wait a moment to see
        if another is coming. A number that is on none of the buttons still to
        be tapped is a wrong try, as gentle as any other.

        Args:
            text: What has been typed so far.
            final: True if the wait is over, and nothing more is coming.

        Returns:
            True once the typing is used up, or False to keep waiting.
        """
        live = [b for b in self.choices if b.enabled]
        exact = [b for b in live if b.label == text]
        longer = [b for b in live if b.label.startswith(text) and b.label != text]
        if exact and (final or not longer):
            exact[0].press()
            self.scene.pick(exact[0])
            return True
        if final or not (exact or longer):
            self.scene.wrong()
            return True
        return False

    def enter(self):
        """Deal with Enter (or the space bar). In this game it does nothing."""

    def won(self, button):
        """Clear away what there was to tap: the player has got it right.

        Args:
            button: The button that gave the answer. It turns green first.
        """
        button.look = "win"
        button.enabled = False
        for b in self.buttons():
            if b is not button:
                b.vanish()
        self.scene.after(0.3, button.vanish)

    def clear(self):
        """Put everything away, because the land is finished."""
        self.q, self.choices = None, []

    # ---------------------------------------------------- every frame
    def update(self, dt):
        """Move the game on a little. This one has nothing that moves.

        Args:
            dt: Seconds since the last time.
        """
        pass

    def draw(self, dst):
        """Draw anything the game shows apart from its buttons.

        It goes underneath them. This game has nothing more to show.

        Args:
            dst: The picture to draw on: the game's board.
        """


class Hop(Pick):
    """The numbers stand in a row, in order, like stepping stones: hop along
    to the answer and tap it."""

    SIZE, GAP = 84, 10

    def lay_out(self, q):
        """Set out the numbers in a row, like stepping stones.

        Args:
            q: The puzzle (see Question in questions.py).

        Returns:
            The buttons, from left to right.
        """
        n, size = len(q.choices), self.SIZE
        x0 = W / 2 - (n * size + (n - 1) * self.GAP) / 2
        return [number_button((x0 + i * (size + self.GAP), ROW + 2, size, size), c, 40 if c < 100 else 30,
                              radius=size // 2).appear(0.25 + 0.03 * i)
                for i, c in enumerate(q.choices)]

    def draw(self, dst):
        """Draw the line the numbers stand on.

        Once the things to count are out, a paw print marks where an adding or
        taking-away sum sets off from, if that is on this stretch of the line.

        Args:
            dst: The picture to draw on: the game's board.
        """
        stones = [b for b in self.choices if not b.gone and b.age >= 0]
        if len(stones) < 2:
            return
        # The line the numbers stand on.
        first, last = stones[0].rect, stones[-1].rect
        rail = panel(last.centerx - first.centerx, 12, darken(self.scene.accent, 0.25), 6)
        dst.blit(rail, (first.centerx, first.centery + Button.LIP // 2 - 6))
        # Once the things to count are out, a paw print marks where an adding
        # or taking away sum sets off from (if that is on this stretch of the line).
        if self.scene.hint_on and self.scene.phase == "ask" and self.q.op in ("+", "-"):
            for b in stones:
                if b.tag == self.q.a:
                    paw = art.icon("paw_on", 30)
                    hop = abs(math.sin(self.scene.t * 3.2)) * 6
                    dst.blit(paw, paw.get_rect(center=(b.rect.centerx, round(b.rect.bottom + 28 - hop))))


class Compare(Pick):
    """Comparing: which sign goes between the two numbers? Tap "<" (less
    than), "=" (equal to) or ">" (greater than). The signs can be typed, too."""

    SIGNS = ("<", "=", ">")                 # the buttons, left to right
    SAID = {"<": "less than", "=": "equal to", ">": "greater than"}   # how each sign is read out
    KEYS = "<=>"                            # typed like numbers: each sign is the label on its button

    def lay_out(self, q):
        """Set out the three signs to pick from.

        Args:
            q: The puzzle (see Question in questions.py).

        Returns:
            The buttons, from left to right.
        """
        # The signs are not numbers, so they do not wear a bead colour: they are
        # orange, like the "?" they take the place of in the sum.
        bw, gap = 200, 40
        x0 = W / 2 - (3 * bw + 2 * gap) / 2
        return [Button((x0 + i * (bw + gap), ROW, bw, 96), s, ORANGE, size=68, sub=self.SAID[s], tag=s)
                .appear(0.3 + 0.07 * i) for i, s in enumerate(self.SIGNS)]

    def caption(self, found=False):
        """Choose the words on the card, above the two numbers.

        Args:
            found: True once the player has got it right.

        Returns:
            The question, or, once it is found, the answer read out the way it
            is written: "47 is greater than 39".
        """
        q = self.q
        if not found:
            return "Which sign goes in the middle?"
        return f"{q.a} is {self.SAID[q.answer]} {q.b}"   # read the way it is written: "47 is greater than 39"

    def sum(self):
        """Split the puzzle into its parts: the two numbers, and no "=".

        Returns:
            The parts, from left to right, with None where the "?" goes.
        """
        q = self.q
        return [str(q.a), None, str(q.b)]

    def slot_fits(self):
        """List everything that may stand where the "?" goes.

        Returns:
            The "?" and the three signs.
        """
        return ("?",) + self.SIGNS


class Count(Pick):
    """Tap out the answer, one thing at a time, then press "Done". Numbers
    too big for that are counted out in beads: golden hundred squares,
    golden ten bars, and a bar for the ones that changes colour as it grows
    (1 red, 2 green, 3 pink...), like climbing the bead stair. When the bar
    of ones gets to ten it changes into a ten bar (19 and one more is two ten
    bars), and ten ten bars change into a hundred square, the way beads are
    exchanged in class."""

    TRAY_W, TRAY_H = 420, 100

    def __init__(self, scene):
        """Get the game ready to be played in a land.

        Args:
            scene: The land this game is played in (see LandScene in scenes.py).
        """
        super().__init__(scene)
        self.added_t = 9.0                  # update() runs before the first question is asked

    def ask(self, q):
        """Put a new puzzle to the player, with nothing counted out yet.

        Args:
            q: The puzzle (see Question in questions.py).
        """
        self.q = q
        self.worths, self.most = counters(self.scene.cap)    # what each button adds, and the most there can be
        self.ones_only = self.worths == (1,)
        self.count = 0                                       # what has been counted out so far
        self.steps = []                                      # what it was before each one was added, for the rub-out button
        self.added_t = 9.0                                   # seconds since the last one was
        n, pw = len(self.worths), 150 if self.ones_only else 148
        x = (W - (n * pw + (n - 1) * 10 + 16 + self.TRAY_W + 12 + 76 + 16 + 150)) / 2
        self.plus = {}                                       # the buttons that add one, by what it is worth
        for i, worth in enumerate(self.worths):
            face, ink = number_color(worth)                  # a red bead, or gold
            picture = art.icon(self.scene.thing, 48) if self.ones_only else art.bead_icon(worth)
            self.plus[worth] = Button((x, ROW, pw, 96), f"+{worth}", face, size=36, icon=picture, ink=ink,
                                      tag=worth).appear(0.3 + 0.07 * i)
            x += pw + 10
        self.tray = pygame.Rect(round(x + 6), ROW - 2, self.TRAY_W, self.TRAY_H)
        x = self.tray.right + 12
        self.undo_btn = Button((x, ROW + 10, 76, 76), color=GREY, icon=art.icon("rub_out", 40), radius=22).appear(0.5)
        self.done_btn = Button((x + 92, ROW, 150, 96), "Done", GREEN, size=40).appear(0.57)
        self._cells = []

    def set(self, number):
        """Count out a number all in one go, because it was typed.

        The rub-out button then takes it back one at a time, as if it had been
        tapped out, biggest first.

        Args:
            number: The number to count out.

        Returns:
            True if it was counted out, or False if it is more than can be.
        """
        if not 0 <= number <= self.most:
            return False
        self.count, self.steps = 0, []
        for worth in self.worths:
            while self.count + worth <= number:
                self.steps.append(self.count)
                self.count += worth
        self._lay_out_tray()
        return True

    def add(self, worth):
        """Count out one more thing, bead, ten bar or hundred square.

        Args:
            worth: What it is worth: 1, 10 or 100.

        Returns:
            True if it was added, or False if that would be more than can be
            counted out.
        """
        if self.count + worth > self.most:
            return False
        self.steps.append(self.count)
        self.count += worth
        self.added_t = 0.0
        self._lay_out_tray()
        return True

    def take_back(self):
        """Put back the last one that was added."""
        if self.steps:
            self.count = self.steps.pop()
            self._lay_out_tray()

    def _lay_out_tray(self):
        """Work out where the things counted out so far go in the tray.

        They are kept as (picture, x, y), measured from the middle of the tray.
        """
        if not self.ones_only:
            cells = self.scene._lay_out_beads([[(self.count, False)]])["cells"] if self.count else []
            self._cells = [(art.beads(piece), x, y) for piece, x, y, *_ in cells]
            return
        size, step = (36, 38) if self.most <= 10 else (30, 36)
        rows = (self.count + 9) // 10
        picture = art.icon(self.scene.thing, size)
        self._cells = [(picture, (i % 10 - 4.5) * step, (i // 10 - (rows - 1) / 2) * step) for i in range(self.count)]

    def slot(self):
        """Say what stands where the "?" goes, until the player gets it right.

        Returns:
            What is being typed, or else what is counted out so far, or "?".
        """
        if self.scene.typed:
            return self.scene.typed
        return str(self.count) if self.steps else "?"

    def slot_fits(self):
        """List everything that may stand where the "?" goes.

        Returns:
            The "?", and the widest number that can be counted out.
        """
        return ("?", "8" * len(str(self.most)))

    # ---------------------------------------------------- answering
    def buttons(self):
        """List everything there is to tap in this game.

        Returns:
            The buttons that add, then the rub-out button and "Done". There are
            none before the first puzzle, or after the last.
        """
        return list(self.plus.values()) + [self.undo_btn, self.done_btn] if self.q else []

    def pressed(self, button):
        """Count out one more, take one back, or check the answer.

        When the answer is wrong nothing is switched off, because the counting
        can be put right.

        Args:
            button: What was tapped.
        """
        sounds = self.scene.app.sounds
        if button is self.done_btn:
            if self.count == self.q.answer:
                self.scene.right(button)
            else:                           # the counting can be put right, so nothing is switched off
                self.scene.wrong(button, switch_off=False)
        elif button is self.undo_btn:
            self.take_back()
            sounds.play("click")
        else:
            worth, before = button.tag, self.count
            if not self.add(worth):
                button.shake()
                return
            sounds.play("pop")
            if self.count // (worth * 10) > before // (worth * 10):
                # Ten of them have just changed into one of the next size up
                # (ten ones into a ten bar, or ten tens into a hundred square):
                # a little chime and a twinkle, so the change is noticed.
                sounds.play("star", 0.5)
                sparkle = art.icon("sparkle", 24)
                self.scene.bits.burst(self.tray.centerx, self.tray.centery, [sparkle], n=8,
                                      speed=(80, 200), life=(0.4, 0.7))

    def typed(self, text, final):
        """Count out a typed number in the tray, all in one go.

        It stays there until "Done" (or Enter). One too big to count out with
        the buttons there are is a wrong try: the tray is emptied, to start
        again.

        Args:
            text: What has been typed so far.
            final: True if the wait is over, and nothing more is coming.

        Returns:
            True once the typing is used up, or False to keep waiting.
        """
        if len(text) <= len(str(self.most)) and self.set(int(text)):
            return final
        self.set(0)
        self.scene.wrong(self.done_btn, switch_off=False)
        return True

    def enter(self):
        """Press "Done", because Enter (or the space bar) was pressed."""
        if self.done_btn.hit(self.done_btn.rect.center):
            self.done_btn.press()
            self.scene.pick(self.done_btn)

    def clear(self):
        """Put everything away, because the land is finished."""
        self.q = None

    # ---------------------------------------------------- every frame
    def update(self, dt):
        """Move the game on a little, so the newest thing can pop in.

        Args:
            dt: Seconds since the last time.
        """
        self.added_t += dt

    def draw(self, dst):
        """Draw the tray, and everything counted out in it so far.

        Args:
            dst: The picture to draw on: the game's board.
        """
        if not self.q or self.done_btn.gone:
            return
        tray = self.tray
        dst.blit(panel(tray.w, tray.h, WHITE, 26, border=self.scene.accent, bw=4), tray.topleft)
        for i, (picture, x, y) in enumerate(self._cells):
            if i == len(self._cells) - 1 and self.added_t < 0.2 and self.ones_only:   # the newest pops in
                grow = ease_out_back(self.added_t / 0.2)
                picture = pygame.transform.smoothscale(
                    picture, (max(2, round(picture.get_width() * grow)), max(2, round(picture.get_height() * grow))))
            dst.blit(picture, picture.get_rect(center=(round(tray.centerx + x), round(tray.centery + y))))


class Stars(Pick):
    """Tap the star with the answer. Each one found lights up and is joined
    to the last, until the whole land's worth make a picture in the sky."""

    SPARE = 3      # stars that are never part of the picture, so the last sum still has wrong answers
    #                (and an Uh-oh!'s puzzles have somewhere to put their answers)
    SIZE = 96

    def __init__(self, scene):
        """Hang the stars in the sky, and choose the picture they will make.

        Args:
            scene: The land this game is played in (see LandScene in scenes.py).
        """
        super().__init__(scene)
        n = QUESTIONS_PER_LAND + self.SPARE
        self.spots = [(round(96 + i * (W - 192) / (n - 1)), ROW + 34 + (i % 2) * 32) for i in range(n)]
        self.path = sorted(random.sample(range(n), QUESTIONS_PER_LAND))   # the picture: these stars, in this order
        self._dim = art.icon("star_gray", 34).copy()
        self._dim.set_alpha(150)
        self._glow = art.glow(110, (255, 236, 150))

    @property
    def lit(self):
        """The stars found so far, in the order they are joined up."""
        return self.path[:self.scene.solved]

    def lay_out(self, q):
        """Put the answer and the wrong answers on stars.

        The next star of the picture has the answer. For a puzzle that puts an
        Uh-oh! right it is a spare star instead, which is not in the picture.

        Args:
            q: The puzzle (see Question in questions.py).

        Returns:
            The stars to pick from, from left to right.
        """
        here = self.path[self.scene.solved]                 # the next star of the picture has the answer...
        if self.scene.fixing:                               # ...unless it puts an Uh-oh! right: then a spare star,
            here = random.choice([i for i in range(len(self.spots)) if i not in self.path])   # not in the picture
        free = [i for i in range(len(self.spots)) if i != here and i not in self.lit]
        wrong = [c for c in q.choices if c != q.answer]
        random.shuffle(wrong)
        places = sorted(random.sample(free, len(wrong)) + [here])
        numbers = {here: q.answer, **dict(zip((i for i in places if i != here), wrong))}
        return [StarButton(self.spots[i], self.SIZE, str(numbers[i]), tag=numbers[i]).appear(0.25 + 0.06 * n)
                for n, i in enumerate(places)]

    def won(self, button):
        """Clear away what there was to tap, with a twinkle.

        Args:
            button: The star that gave the answer.
        """
        super().won(button)
        self.scene.app.sounds.play("star", 0.5)

    def draw(self, dst):
        """Draw the picture so far, and the stars still waiting.

        The stars found twinkle, joined by a dotted line. The newest line draws
        itself.

        Args:
            dst: The picture to draw on: the game's board.
        """
        lit, t = self.lit, self.scene.t
        newest = clamp(self.scene.reveal_t / 0.5) if self.scene.phase == "cheer" and not self.scene.fixing else 1.0
        for n in range(1, len(lit)):                        # the lines of the picture, in dots
            (x0, y0), (x1, y1) = self.spots[lit[n - 1]], self.spots[lit[n]]
            steps = max(2, round(math.hypot(x1 - x0, y1 - y0) / 16))
            shown = steps if n < len(lit) - 1 else round(steps * newest)   # the newest line draws itself
            for i in range(1, shown):
                dot = art.dot((255, 244, 190), 4)
                dst.blit(dot, dot.get_rect(center=(round(x0 + (x1 - x0) * i / steps), round(y0 + (y1 - y0) * i / steps))))
        taken = {b.rect.center for b in self.choices if not b.gone}
        for i, spot in enumerate(self.spots):
            if i in lit:
                dst.blit(self._glow, self._glow.get_rect(center=spot))
                size = round(60 + 5 * math.sin(t * 3 + i))  # found: it twinkles
                star = pygame.transform.smoothscale(art.icon("star", 64), (size, size))
                dst.blit(star, star.get_rect(center=spot))
            elif spot not in taken:                         # waiting for a later sum
                dst.blit(self._dim, self._dim.get_rect(center=spot))


GAMES = {"pick": Pick, "count": Count, "hop": Hop, "compare": Compare, "stars": Stars}

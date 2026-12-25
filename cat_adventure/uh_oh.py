"""The "Uh-oh!" moments as they are seen in a land: how each land's danger
arrives on the path ahead, how each puzzle solved puts it one step nearer
right, and the happy ending. What they are and when they come is in
dangers.py, and the pictures are in art.py.

None of them is frightening, and none is ever in a hurry: while one waits
to be put right it just wobbles a little where it is. They keep to the
path, below the puzzles and their buttons, and out of the cats' way.
"""

import math
import random

import pygame

from . import art, dangers
from .config import H, W
from .gfx import clamp, ease_in_out, ease_out, ease_out_back, lerp

DELAY = 0.3        # how long after a right answer its step begins (the star bursts out first)


def put(dst, img, center, alpha=255, scale=1.0, angle=0.0):
    """Draw a picture with its middle at a spot: faded, grown or turned.

    Args:
        dst: The picture to draw on: the game's board.
        img: The picture.
        center: Where its middle goes, as (x, y).
        alpha: How solid it is, from 0 (cannot be seen) to 255 (solid).
        scale: How many times bigger to draw it.
        angle: How far to turn it, in degrees (more than 0 is anticlockwise).
    """
    if alpha <= 2 or scale <= 0.02:
        return
    if scale != 1.0 or angle:
        img = pygame.transform.rotozoom(img, angle, scale)
    elif alpha < 255:
        img = img.copy()
    if alpha < 255:
        img.set_alpha(round(alpha))
    dst.blit(img, img.get_rect(center=(round(center[0]), round(center[1]))))


def stand(dst, img, foot, alpha=255, scale=1.0):
    """Draw a picture standing on a spot.

    Args:
        dst: The picture to draw on: the game's board.
        img: The picture.
        foot: Where the middle of its bottom edge goes, as (x, y).
        alpha: How solid it is, from 0 (cannot be seen) to 255 (solid).
        scale: How many times bigger to draw it.
    """
    w, h = img.get_size()
    put(dst, img, (foot[0], foot[1] - h * scale / 2), alpha, scale)


def ease_in(t):
    """Make a movement start gently and end fast.

    Args:
        t: How much of the time has gone, from 0 to 1.

    Returns:
        How much of the movement is done, from 0 to 1.
    """
    t = clamp(t)
    return t * t


def hop(a, b, u, height):
    """Work out where something is, part of the way through a hop.

    Args:
        a: Where the hop starts, as (x, y).
        b: Where it ends, as (x, y).
        u: How much of the hop is done, from 0 to 1.
        height: How high it goes in the middle.

    Returns:
        The spot, as (x, y).
    """
    u = clamp(u)
    return lerp(a[0], b[0], u), lerp(a[1], b[1], u) - height * math.sin(math.pi * u)


class UhOh:
    """What every Uh-oh! has in common. The land tells it when it arrives,
    when a puzzle is solved (step), and when it is put right; it does the
    rest itself. `after` is how many of the land's puzzles are solved when
    it comes: the cats are on that stone and the next, and it gets in the
    way on the stone after. A saved game carrying on brings it back with the
    `steps` it had, or `over` if it had been put right."""

    ARRIVE = 1.6       # seconds it takes to arrive
    STEP = 0.9         # seconds each step takes
    END = 3.2          # seconds the happy ending takes
    hidden_stone = None   # a stepping stone the land should leave out, because this draws it itself

    def __init__(self, key, after, sounds=None, steps=0, over=False):
        """Set the trouble up on the path ahead.

        Unless arrive() is called, it is already there.

        Args:
            key: The key of the land it is in (see LANDS in config.py).
            after: How many of the land's puzzles are solved when it comes.
            sounds: What plays its sounds (a SoundBox), or None for no sounds.
            steps: How many of its puzzles have been solved already.
            over: True if it has been put right already.
        """
        self.key = key
        self.words = dangers.BY_LAND[key]
        self.sounds = sounds
        self.stone = after + 2
        self.ahead = art.STONES[self.stone]                       # the stone where it gets in the way
        self.follower, self.leader = art.STONES[after], art.STONES[after + 1]   # where the cats are
        self.steps = dangers.PUZZLES if over else steps
        self.t = 0.0
        self.come_t = 99.0                 # seconds since it began to arrive (it is already here...
        self.step_t = 99.0                 # ...unless arrive() is called), and since the latest step
        self.end_t = 99.0 if over else None   # seconds since the happy ending began
        self._cues = []                    # sounds still to play: [seconds to go, name, volume]

    # ------------------------------------------- what the land asks of it
    def arrive(self):
        """Begin to arrive."""
        self.come_t = 0.0

    def step(self):
        """Move one step nearer right: a puzzle that helps was solved."""
        self.steps += 1
        self.step_t = -DELAY

    def put_right(self):
        """Begin the happy ending: the last of its puzzles was solved."""
        self.end_t = 0.0

    @property
    def on(self):
        """Still to be put right (or still showing that it has been)."""
        return self.end_t is None or self.end_t < self.END

    @property
    def busy(self):
        """Arriving, or in the middle of its happy ending."""
        return self.come_t < self.ARRIVE or (self.end_t is not None and self.end_t < self.END)

    # ---------------------------------------------------- for the pictures
    def done(self, i, slow=1.0):
        """Work out how far one step has happened.

        Args:
            i: Which step, counting from 0.
            slow: How much of the time a step takes to spread it over: 1 is all
                of it.

        Returns:
            0 until its puzzle is solved, then rising to 1.
        """
        if i < self.steps - 1:
            return 1.0
        if i == self.steps - 1:
            return clamp(self.step_t / (self.STEP * slow))
        return 0.0

    @property
    def fixed(self):
        """How far it has been put right, from 0 to 1.

        It moves smoothly as each step happens.
        """
        return sum(ease_in_out(self.done(i)) for i in range(self.steps)) / dangers.PUZZLES

    def ending(self, start=0.0, length=1.0):
        """Work out how far one part of the happy ending has got.

        Args:
            start: When that part begins, in seconds from the start of the
                ending.
            length: How long it lasts, in seconds.

        Returns:
            How far, from 0 to 1.
        """
        if self.end_t is None:
            return 0.0
        return clamp((self.end_t - start) / length)

    def play(self, name, volume=1.0, delay=0.0):
        """Play a sound, now or a little later.

        Args:
            name: Which sound (see sounds.py).
            volume: How loud, from 0 to 1.
            delay: How long to wait first, in seconds.
        """
        self._cues.append([delay, name, volume])

    # ------------------------------------------------------- every frame
    def update(self, dt):
        """Move everything on a little, and play any sound that is due.

        Args:
            dt: Seconds since the last time.
        """
        self.t += dt
        self.come_t += dt
        self.step_t += dt
        if self.end_t is not None:
            self.end_t += dt
        for cue in list(self._cues):
            cue[0] -= dt
            if cue[0] <= 0:
                self._cues.remove(cue)
                if self.sounds is not None:
                    self.sounds.play(cue[1], cue[2])

    def draw(self, dst):
        """Draw it as it is now. Each land's own Uh-oh! does this its own way.

        Args:
            dst: The picture to draw on: the game's board.
        """
        pass

    def sparkles(self, dst, x, y, spread, u, n=6, size=26):
        """Draw a ring of twinkles bursting out from a spot.

        Args:
            dst: The picture to draw on: the game's board.
            x: Its middle, across the board.
            y: Its middle, down the board.
            spread: How far out they go.
            u: How far the burst has got, from 0 to 1.
            n: How many twinkles there are.
            size: How big each one is.
        """
        if not 0 < u < 1:
            return
        img = art.icon("sparkle", size)
        for i in range(n):
            a = i * math.tau / n + 0.4
            d = spread * ease_out(u)
            put(dst, img, (x + math.cos(a) * d, y + math.sin(a) * d * 0.7), alpha=255 * (1 - u), scale=1 - 0.5 * u)


# ============================================================ Sunny Meadow

class RainCloud(UhOh):
    """A puffy grey-blue cloud drifts over the path ahead and rains gently.
    Each puzzle solved lets a sunbeam through, and the cloud shrinks, grows
    paler and rains less, until it puffs apart and a rainbow arches over
    the path (and stays there)."""

    WIDE = 210         # how wide the cloud is to begin with
    Y = 528            # the height of its middle: low over the path, under the puzzle
    BOW = 124          # how big the rainbow is, from its middle to the outside
    END = 3.0

    def __init__(self, *args, **kwargs):
        """Set the rain cloud up over the path ahead.

        Args:
            *args: The same as for every Uh-oh! (see UhOh).
            **kwargs: The same as for every Uh-oh! (see UhOh).
        """
        super().__init__(*args, **kwargs)
        self.x = self.ahead[0]
        self.ground = self.ahead[1] + 4
        self.bow_x = min(self.ahead[0] + 36, W - 10 - self.BOW)
        spread = random.Random(4)                     # where each raindrop falls, the same every time
        self.drops = [(spread.random(), spread.random()) for _ in range(18)]

    def step(self):
        """Let another sunbeam through, with a twinkle."""
        super().step()
        self.play("star", 0.45, DELAY + 0.1)          # a twinkle as the sunbeam breaks through

    def put_right(self):
        """Puff the cloud away, for the rainbow to come."""
        super().put_right()
        self.play("poof", 0.7)

    def draw(self, dst):
        """Draw the cloud with its rain and sunbeams, or the rainbow after it.

        Args:
            dst: The picture to draw on: the game's board.
        """
        fixed, gone = self.fixed, self.ending(0, 0.45)
        came = ease_out(self.come_t / 1.4)
        x = lerp(W + 150, self.x, came)
        y = self.Y + math.sin(self.t * 1.6) * 4
        scale = lerp(1.0, 0.64, fixed)
        wide = self.WIDE * scale
        bottom = y + 30 * scale
        # The sunbeams breaking through, behind the cloud.
        long, lean = round(self.ground - self.Y + 4), 0.28
        beam = art.sunbeam(64, long, lean)
        beams = []
        for i in range(self.steps):
            shine = self.done(i) * (1 - self.ending(0, 0.8))
            bx = x + (-0.5 + (i + 0.5) / dangers.PUZZLES) * wide * 0.8
            beams.append((bx, shine))
            put(dst, beam, (bx - beam.get_width() / 2 + 32, self.Y + long / 2),
                alpha=255 * shine * (0.88 + 0.12 * math.sin(self.t * 2.4 + i)))
            spark = art.icon("sparkle", 18)
            for k in range(2):                        # glints drifting down in the light
                u = (self.t * 0.35 + k * 0.5 + i * 0.3) % 1
                put(dst, spark, (bx - lean * long * u * 0.9 + 6 * math.sin(self.t * 2 + k), lerp(bottom + 10, self.ground - 14, u)),
                    alpha=255 * shine * math.sin(math.pi * u))
        # The rain, thinning out as it is put right.
        if came > 0.6 and gone < 1:
            drop = art.raindrop()
            for i in range(round(lerp(16, 3, fixed))):
                across, start = self.drops[i]
                u = (self.t * 1.6 + start) % 1
                put(dst, drop, (x + (across - 0.5) * wide * 0.74, lerp(bottom, self.ground - 12, u)),
                    alpha=255 * min(1.0, (1 - u) * 5) * (1 - gone) * clamp((came - 0.6) * 3))
        # The cloud, or the puffs it breaks into.
        if gone < 1:
            cloud = art.rain_cloud(round(wide / 4) * 4, round(fixed * 8))
            put(dst, cloud, (x, y), alpha=255 * (1 - gone) * clamp(came * 3))
            glow = art.glow(70, (255, 240, 170))
            for bx, shine in beams:                   # the sun shining through
                put(dst, glow, (bx, bottom - 4), alpha=230 * shine * (1 - gone))
        if self.end_t is not None:
            u = self.ending(0, 0.9)
            puff = art.puff(18, (236, 242, 252))
            for i, a in enumerate((-170, -125, -90, -55, -10)):
                d = 30 + 70 * ease_out(u)
                put(dst, puff, (x + math.cos(math.radians(a)) * d * 1.3, y + math.sin(math.radians(a)) * d * 0.5),
                    alpha=255 * (1 - u), scale=lerp(1.2, 0.6, u))
            self.sparkles(dst, x, y, 120, self.ending(0.05, 0.8), n=7)
            self._draw_rainbow(dst)

    def _draw_rainbow(self, dst):
        """Draw the rainbow growing over the path, a little cloud at each foot.

        Args:
            dst: The picture to draw on: the game's board.
        """
        grow = ease_in_out(self.ending(0.3, 1.1))
        if grow <= 0:
            return
        img = art.rainbow(self.BOW)
        w, h = img.get_size()
        left, top = self.bow_x - w / 2, self.ground - h + 4
        if w * grow < 3:
            return
        part = img.subsurface(pygame.Rect(0, 0, round(w * grow), h)).copy()
        if self.end_t >= self.END:
            part.set_alpha(225)
        dst.blit(part, (round(left), round(top)))
        puff = art.puff(16)
        for side, u in ((-1, self.ending(0.3, 0.4)), (1, self.ending(1.2, 0.4))):   # a little cloud at each foot
            foot = (self.bow_x + side * (self.BOW - self.BOW * 0.19), self.ground - 6)
            put(dst, puff, foot, scale=ease_out_back(u) * 1.1)
        self.sparkles(dst, self.bow_x, self.ground - self.BOW, 150, self.ending(1.3, 0.9), n=8, size=30)


# ======================================================= Whispering Woods

class RollingLog(UhOh):
    """A big round log rolls in and stops on the path ahead. Each puzzle
    solved gives it a push, and it rolls a bit further off; at the end a
    squirrel pops out of it to wave hello, and rides it away into the bushes."""

    R = 52             # how big round its end is
    PUSH = 120         # how far it is pushed, altogether, before it rolls away
    END = 3.4

    def __init__(self, *args, **kwargs):
        """Set the log up on the path ahead.

        Args:
            *args: The same as for every Uh-oh! (see UhOh).
            **kwargs: The same as for every Uh-oh! (see UhOh).
        """
        super().__init__(*args, **kwargs)
        self.rest = self.ahead[0] - 6
        self.y = self.ahead[1] + 6 - self.R          # the middle of its round end, resting on the path

    def arrive(self):
        """Begin to roll in, with a whoosh."""
        super().arrive()
        self.play("whoosh", 0.6)

    def step(self):
        """Give the log another push."""
        super().step()
        self.play("whoosh", 0.5, DELAY)

    def put_right(self):
        """Bring the squirrel out, and then roll the log away."""
        super().put_right()
        self.play("pop", 0.7, 0.1)
        self.play("whoosh", 0.6, 1.9)

    def where(self):
        """Work out how far along the path the log is.

        Returns:
            The middle of its round end, across the board.
        """
        came = self.come_t / 1.3
        if came < 1:
            return lerp(W + 160, self.rest, ease_out(came))
        settle = max(0.0, 1 - (self.come_t - 1.3) / 0.8)
        x = self.rest + 5 * math.sin((self.come_t - 1.3) * 12) * settle   # it rocks to a stop...
        x += 2 * math.sin(self.t * 2.2)                                      # ...and wobbles a little
        x += self.PUSH / dangers.PUZZLES * sum(ease_out(self.done(i, 0.75)) for i in range(self.steps))
        return x + (W + 260 - x) * ease_in(self.ending(1.9, 1.4))           # away it rolls

    def draw(self, dst):
        """Draw the log, with a puff of dust as it is pushed.

        Args:
            dst: The picture to draw on: the game's board.
        """
        x, y, r = self.where(), self.y, self.R
        if x > W + 200:
            return
        side = art.log_side(r)
        dst.blit(side, (round(x - r - 4), round(y + r + 4 - side.get_height())))
        put(dst, art.log_end(r), (x, y), angle=-math.degrees(x / r))
        if 0 < self.step_t < 0.6:                       # a puff of dust as it is pushed
            u = self.step_t / 0.6
            dust = art.puff(9, (226, 206, 168))
            for i in range(3):
                put(dst, dust, (x - r * 0.7 - 16 * u * (i + 1) * 0.6, y + r - 6 - 10 * u * i),
                    alpha=200 * (1 - u), scale=0.6 + 0.6 * u)
        if self.end_t is not None:
            self._draw_squirrel(dst, x, y)

    def _draw_squirrel(self, dst, x, y):
        """Draw the squirrel popping out to wave, and riding the log away.

        Args:
            dst: The picture to draw on: the game's board.
            x: The middle of the log's round end, across the board.
            y: The middle of the log's round end, down the board.
        """
        out = self.ending(0.1, 0.5)
        if out <= 0:
            return
        seat = (x - 4, y - self.R + 8)                  # sitting on top of the log
        riding = self.ending(1.9, 1.4) > 0
        wave = 0 if riding or self.end_t < 0.6 else int(self.end_t * 6) % 2
        bob = 3 * abs(math.sin(self.end_t * 14)) if riding else 0
        img = art.squirrel(wave)
        grow = ease_out_back(out)
        foot = (lerp(x, seat[0], ease_out(out)), lerp(y + 20, seat[1], ease_out(out)) - bob)
        # (the picture's feet are 40 across and 91 down its 96 x 96 square)
        put(dst, img, (foot[0] + 8 * grow, foot[1] - 43 * grow), scale=grow)
        self.sparkles(dst, x, y, 70, out, n=6, size=22)


# ========================================================== Sparkle River

class LostStone(UhOh):
    """The next stepping stone floats away, leaving ripples. Each puzzle
    solved brings a lily pad floating into the gap; then a frog hops along
    the lily pad path to croak hello, the stone floats back, and the frog
    plops back into the water. The lily pads stay."""

    END = 3.4
    DIVE = 2.8         # when the frog hops back into the water
    PAD_SPREAD = 124   # how far apart the first and last lily pads are

    def __init__(self, *args, **kwargs):
        """Work out where the stone, the lily pads and the frog will go.

        Args:
            *args: The same as for every Uh-oh! (see UhOh).
            **kwargs: The same as for every Uh-oh! (see UhOh).
        """
        super().__init__(*args, **kwargs)
        hx, hy = self.ahead
        self.away = (min(hx + 92, W - 64), hy + 48)  # where the stone drifts to
        n = dangers.PUZZLES
        self.rx = round(clamp(150 / n * 0.72, 16, 40))
        spread = self.PAD_SPREAD if n > 1 else 0
        self.pads = [(hx - spread / 2 + spread * i / max(1, n - 1), hy + 4 - 6 * (i % 2)) for i in range(n)]
        # where they drift to, to make room for the stone when it comes back
        self.moored = [(hx + (px - hx) * 1.7, hy + 46 + 6 * (i % 2)) for i, (px, py) in enumerate(self.pads)]
        self.flower = n // 2
        path = []
        for i in (n - 1, n // 2, 0):                 # the frog hops onto three pads at most
            if i not in path:
                path.append(i)
        self.path = path
        self.start = (min(hx + 160, W - 40), hy + 58)   # where the frog comes up out of the water

    @property
    def hidden_stone(self):
        """The stepping stone the land leaves out, because this draws it itself.
        """
        return self.stone

    def arrive(self):
        """Begin to float the stone away, with a bloop."""
        super().arrive()
        self.play("bloop", 0.6)

    def step(self):
        """Bring another lily pad floating in."""
        super().step()
        self.play("bloop", 0.6, DELAY + 0.5)

    def put_right(self):
        """Bring the frog out to say hello, and then the stone back."""
        super().put_right()
        self.play("bloop", 0.5, 0.1)
        self.play("croak", 0.8, self.hop_end + 0.1)
        self.play("croak", 0.7, self.hop_end + 0.55)
        self.play("bloop", 0.6, self.DIVE + 0.35)

    @property
    def hop_end(self):
        """When the frog lands on its last lily pad, in seconds.

        That is counted from the start of the happy ending.
        """
        return 0.3 + 0.4 * len(self.path)

    def stone_at(self):
        """Work out where the stone is just now.

        Returns:
            The spot, as (x, y).
        """
        came = ease_in_out(self.come_t / 1.5)
        bob = math.sin(self.t * 2) * 3 * came
        x, y = lerp(self.ahead[0], self.away[0], came), lerp(self.ahead[1], self.away[1], came) + bob
        back = ease_in_out(self.ending(1.9, 1.1))
        return lerp(x, self.ahead[0], back), lerp(y, self.ahead[1], back)

    def pad_at(self, i):
        """Work out where a lily pad is just now.

        Args:
            i: Which lily pad, counting from 0.

        Returns:
            The spot, as (x, y), or None while it has not come yet.
        """
        d = self.done(i, 0.9)
        if d <= 0:
            return None
        px, py = self.pads[i]
        u = ease_out(d)
        x, y = lerp(px + 80, px, u), lerp(py + 52, py, u) + math.sin(self.t * 2 + i) * 1.5
        apart = ease_in_out(self.ending(1.9, 1.1))
        return lerp(x, self.moored[i][0], apart), lerp(y, self.moored[i][1], apart)

    def draw(self, dst):
        """Draw the ripples, the stone, the lily pads and the frog.

        Whatever is further back is drawn first.

        Args:
            dst: The picture to draw on: the game's board.
        """
        sx, sy = self.stone_at()
        hx, hy = self.ahead
        # Ripples spreading where the stone was, while it is away.
        if self.come_t > 0.2 and self.ending(1.9, 1.1) < 1:
            for k in range(2):
                u = ((self.t * 0.6 + k * 0.5) % 1)
                ring = art.ripple(round(lerp(30, 84, u)))
                put(dst, ring, (hx, hy + 12), alpha=200 * (1 - u) * (1 - self.fixed * 0.7))
        settle = self.ending(2.9, 0.7)
        if settle > 0:
            put(dst, art.ripple(round(lerp(60, 110, settle))), (hx, hy + 14), alpha=220 * (1 - settle))
        things = []                                  # drawn from the back to the front
        stone = art.stone(self.key)
        ax, ay = art.STONE_ANCHOR
        things.append((sy, lambda: dst.blit(stone, (round(sx - ax), round(sy - ay)))))
        for i in range(self.steps):
            at = self.pad_at(i)
            if at is not None:
                pad = art.lily_pad(self.rx, i == self.flower)
                things.append((at[1] - 1, lambda pad=pad, at=at: stand(dst, pad, (at[0], at[1] + self.rx * 0.42 + 4))))
        if self.end_t is not None:
            things.append((999, lambda: self._draw_frog(dst)))
        for _, draw in sorted(things, key=lambda thing: thing[0]):
            draw()

    def _draw_frog(self, dst):
        """Draw the frog: up, hop along the lily pads, croak hello, and plop.

        Args:
            dst: The picture to draw on: the game's board.
        """
        e = self.end_t
        if e < 0.05:
            return
        spots = [self.start] + [self.pad_at(i) or self.pads[i] for i in self.path]
        if e < 0.3:                                  # up it comes, out of the water
            u = e / 0.3
            stand(dst, art.frog(), (self.start[0], self.start[1] + 2), scale=ease_out_back(u))
            put(dst, art.ripple(round(lerp(30, 60, u))), (self.start[0], self.start[1] + 4), alpha=200 * (1 - u))
            return
        k = min(len(self.path) - 1, int((e - 0.3) / 0.4))
        u = (e - 0.3 - 0.4 * k) / 0.4
        if e < self.hop_end:                         # hop, hop, hop along the lily pads
            foot = hop(spots[k], spots[k + 1], u, 34)
            stand(dst, art.frog(hop=0.1 < u < 0.9), (foot[0], foot[1] + 2))
            return
        foot = self.pad_at(self.path[-1]) or self.pads[self.path[-1]]
        if e >= self.DIVE:                           # plop! back into the water, out of the cats' way
            splash = (foot[0] + 46, foot[1] + 18)
            u = (e - self.DIVE) / 0.35
            if u < 1:
                at = hop((foot[0], foot[1] - 2), splash, u, 30)
                stand(dst, art.frog(hop=True), at, scale=lerp(1.0, 0.8, u))
            r = self.ending(self.DIVE + 0.35, 0.9)
            if 0 < r < 1:
                put(dst, art.ripple(round(lerp(24, 70, r))), splash, alpha=230 * (1 - r))
            return
        croak = 0
        for start in (self.hop_end + 0.1, self.hop_end + 0.55):   # croaks hello
            if start < e < start + 0.4:
                croak = round(4 * math.sin(math.pi * (e - start) / 0.4))
        stand(dst, art.frog(puff_size=croak), (foot[0], foot[1] - 2))
        heart = self.ending(self.hop_end + 0.2, 1.1)
        if 0 < heart < 1:
            put(dst, art.icon("heart", 22), (foot[0] + 22, foot[1] - 62 - 36 * heart),
                alpha=255 * min(1.0, (1 - heart) * 3), scale=ease_out_back(min(1.0, heart * 4)))


# ========================================================= Snowy Mountain

class Snowball(UhOh):
    """A giant snowball rolls down and stops, wobbling, on the path ahead.
    Each puzzle solved adds a block of snow to a little wall between the
    cats and the snowball; at the end the snowball bumps gently into the
    wall and pops up as a friendly snowman, who waves, and stays beside the
    path."""

    R = 54
    END = 3.6
    BLOCK_W = 34

    def __init__(self, *args, **kwargs):
        """Work out where the snowball, the wall and the snowman will go.

        Args:
            *args: The same as for every Uh-oh! (see UhOh).
            **kwargs: The same as for every Uh-oh! (see UhOh).
        """
        super().__init__(*args, **kwargs)
        ax, ay = self.ahead
        self.ground = ay + 6
        self.rest = ax + 34                            # where the snowball stops
        self.home = (ax + 64, ay - 40)                 # where the snowman stands, after, beside the path
        n = dangers.PUZZLES
        rows = -(-n // 2)                              # two blocks to a row (the top one may have one)
        self.block_h = round(min(26, 100 / rows))
        wall_x, base = ax - 72, (self.leader[1] + ay) / 2 + 4
        self.blocks = []
        for i in range(n):
            row, col = divmod(i, 2)
            in_row = min(2, n - 2 * row)
            self.blocks.append((wall_x + (col - (in_row - 1) / 2) * (self.BLOCK_W + 2),
                                base - self.block_h / 2 - row * (self.block_h + 1)))

    def arrive(self):
        """Begin to roll down, with a whoosh."""
        super().arrive()
        self.play("whoosh", 0.7)

    def step(self):
        """Drop another block of snow onto the wall."""
        super().step()
        self.play("poof", 0.6, DELAY + 0.4)

    def put_right(self):
        """Bump the snowball into the wall, for the snowman to pop up."""
        super().put_right()
        self.play("poof", 0.6, 0.35)
        self.play("poof", 0.9, 0.75)
        self.play("pop", 0.7, 0.8)

    def ball_at(self):
        """Work out where the snowball is, and how far it has turned.

        Returns:
            Three numbers: its middle across the board, its middle down the
            board, and how far round it has turned, in degrees.
        """
        u = ease_out(self.come_t / 1.4)
        start = W + self.R + 40
        x = lerp(start, self.rest, u)
        y = self.ground - self.R - 130 * ((x - self.rest) / (start - self.rest)) ** 2   # down the slope
        x -= 16 * math.sin(math.pi * self.ending(0, 0.7))                                 # bump!
        wobble = 2.5 * math.sin(self.t * 2.6)
        if self.come_t > 1.4:
            wobble += 8 * math.sin((self.come_t - 1.4) * 9) * max(0.0, 1 - (self.come_t - 1.4) / 1.2)
        return x, y, -math.degrees(x / self.R) + wobble

    def draw(self, dst):
        """Draw the wall, and the snowball or the snowman it turns into.

        Args:
            dst: The picture to draw on: the game's board.
        """
        self._draw_wall(dst)
        x, y, turn = self.ball_at()
        pop = self.ending(0.75, 0.35)
        if pop < 1:
            if self.come_t < 1.4:                        # a trail of snow puffs as it rolls
                puff = art.puff(10)
                for i in range(4):
                    put(dst, puff, (x + self.R * 0.6 + i * 26, y + self.R - 8 - i * 9),
                        alpha=170 - i * 40, scale=1 - i * 0.15)
            grow = 1 - 0.2 * pop
            put(dst, art.snowball(self.R), (x, y), alpha=255 * (1 - pop), scale=grow)
            put(dst, art.snowball_lumps(self.R), (x, y), alpha=255 * (1 - pop), scale=grow, angle=turn)
        if self.end_t is not None:
            self._draw_snowman(dst, x)
            u = self.ending(0.75, 0.6)
            if 0 < u < 1:
                puff = art.puff(16)
                for i in range(7):
                    a = math.radians(i * 360 / 7 + 20)
                    put(dst, puff, (x + math.cos(a) * 70 * ease_out(u), y + math.sin(a) * 50 * ease_out(u)),
                        alpha=255 * (1 - u), scale=1.2 - 0.6 * u)
            self.sparkles(dst, x, y - 30, 110, self.ending(0.8, 0.9), n=8, size=30)

    def _draw_wall(self, dst):
        """Draw the snow blocks, landing one by one and melting at the end.

        Args:
            dst: The picture to draw on: the game's board.
        """
        melt = ease_in_out(self.ending(2.4, 0.6))
        if melt >= 1:
            return
        shake = 3 * math.sin(self.end_t * 60) * (1 - self.ending(0.3, 0.4)) if self.ending(0.3, 0.4) > 0 else 0
        block = art.snow_block(self.BLOCK_W, self.block_h)
        for i, (bx, by) in enumerate(self.blocks):
            d = self.done(i, 0.7)
            if d <= 0:
                continue
            fall = clamp(d / 0.5)
            y = by - 70 * (1 - fall ** 2)
            squash = 1 - 0.18 * math.sin(math.pi * clamp((d - 0.5) / 0.3)) if d > 0.5 else 1
            img = block
            if squash != 1 or melt > 0:
                w, h = block.get_size()
                img = pygame.transform.smoothscale(block, (round(w * (1 + (1 - squash) * 0.5)),
                                                           max(2, round(h * squash * (1 - melt)))))
            dst.blit(img, img.get_rect(midbottom=(round(bx + shake), round(y + self.block_h / 2 + 3))))
            if 0.5 < d < 1:                              # a puff of snow as it lands
                u = (d - 0.5) / 0.5
                for s in (-1, 1):
                    put(dst, art.puff(7), (bx + s * (20 + 14 * u), by + self.block_h / 2 - 2 - 6 * u),
                        alpha=200 * (1 - u), scale=0.7 + 0.5 * u)
        if melt > 0:
            self.sparkles(dst, self.blocks[0][0], self.blocks[0][1] - 10, 60, melt, n=5, size=20)

    def _draw_snowman(self, dst, x):
        """Draw the snowman popping up, hopping aside, and waving.

        Args:
            dst: The picture to draw on: the game's board.
            x: Where the snowball was, across the board.
        """
        grow = self.ending(0.75, 0.45)
        if grow <= 0:
            return
        e = self.end_t
        wave = 1 if 1.1 < e < 2.6 and int(e * 4) % 2 == 0 else 0
        if e > self.END:
            later = (e - self.END) % 5
            wave = 1 if later < 1.2 and int(later * 4) % 2 == 0 else 0
        back = self.ending(2.7, 0.7)
        foot = hop((x, self.ground + 3), (self.home[0], self.home[1] + 3), back, 30)
        scale = ease_out_back(grow) * lerp(1.0, 0.72, ease_in_out(back))
        stand(dst, art.snowman(46, wave), foot, scale=scale)


# ============================================================ Starry Hill

class HiddenMoon(UhOh):
    """A cloud drifts over the moon and the land grows dim. Each puzzle
    solved lights up a firefly that buzzes about near the cats, and the land
    grows a little brighter; at the end the cloud drifts off the moon, the
    land is bright again, and the fireflies dance away."""

    MOON = (1140, 120)   # where the moon is in the night sky (see art._night)
    CLOUD_Y = 130
    WIDE = 250
    DIM = 130            # how dark the land grows (out of 255)
    END = 3.4

    def __init__(self, *args, **kwargs):
        """Get the dark ready, and choose where each firefly will buzz.

        Args:
            *args: The same as for every Uh-oh! (see UhOh).
            **kwargs: The same as for every Uh-oh! (see UhOh).
        """
        super().__init__(*args, **kwargs)
        self.veil = pygame.Surface((W, H))
        self.veil.fill((8, 10, 40))
        fx, lx = self.follower[0], self.leader[0]
        mid = (fx + lx) / 2
        spots = [(mid, 566), (lx + 92, 560), (fx - 92, 568), (mid + 6, 494), (lx + 74, 498), (fx - 72, 500)]
        self.homes = [(x + 24 * (i // len(spots)), y - 10 * (i // len(spots)))
                      for i, (x, y) in ((i, spots[i % len(spots)]) for i in range(dangers.PUZZLES))]

    def step(self):
        """Light up another firefly, with a twinkle."""
        super().step()
        self.play("star", 0.5, DELAY)

    def put_right(self):
        """Send the cloud drifting off the moon."""
        super().put_right()
        self.play("whoosh", 0.4)
        self.play("star", 0.5, 1.3)

    def cloud_x(self):
        """Work out where the cloud is just now.

        Returns:
            Its middle, across the board.
        """
        came = ease_in_out(self.come_t / 1.6)
        x = lerp(W + 170, self.MOON[0], came) + 6 * math.sin(self.t * 0.6)
        return lerp(x, W + 220, ease_in_out(self.ending(0, 1.8)))

    def draw(self, dst):
        """Draw the cloud, the dark, and the fireflies dancing.

        Args:
            dst: The picture to draw on: the game's board.
        """
        x = self.cloud_x()
        if x < W + 160:
            put(dst, art.night_cloud(self.WIDE), (x, self.CLOUD_Y))
        cover = clamp(1 - abs(x - self.MOON[0]) / 200)
        dark = self.DIM * cover * (1 - 0.55 * self.fixed)
        if dark > 1:
            self.veil.set_alpha(round(dark))
            dst.blit(self.veil, (0, 0))
        shine = self.ending(1.0, 1.4)
        if 0 < shine < 1:                            # the moon is back!
            put(dst, art.glow(300, (255, 244, 196)), self.MOON, alpha=220 * math.sin(math.pi * shine))
        glow = art.glow(64, (255, 236, 130))
        for i in range(self.steps):
            d = self.done(i, 0.6)
            if d <= 0:
                continue
            hx, hy = self.homes[i]
            at = (hx + 18 * math.sin(self.t * 2.1 + i * 1.7), hy + 10 * math.sin(self.t * 3.3 + i))
            away = self.ending(0.5 + i * 0.12, 2.2)
            if away >= 1:
                continue
            if away > 0:                             # dancing away, up to the moon
                u = ease_in(away)
                spin = (1 - away) * 34
                at = (lerp(at[0], self.MOON[0] - 70 + i * 30, u) + math.cos(away * 9 + i) * spin,
                      lerp(at[1], self.MOON[1] + 50, u) + math.sin(away * 9 + i) * spin)
            fade = 255 * min(1.0, (1 - away) * 3)
            flash = 1 + 1.4 * (1 - ease_out(d))       # it lights up with a flash
            put(dst, glow, at, alpha=fade * (0.6 + 0.3 * math.sin(self.t * 5 + i)), scale=flash)
            put(dst, art.firefly(26, int(self.t * 16 + i) % 2), at, alpha=fade * clamp(d * 3))


KINDS = {"meadow": RainCloud, "woods": RollingLog, "river": LostStone, "mountain": Snowball, "night": HiddenMoon}


def make(key, after, sounds=None, steps=0, over=False):
    """Make the Uh-oh! that belongs to a land.

    Args:
        key: The key of the land (see LANDS in config.py, and dangers.py).
        after: How many of the land's puzzles are solved when it comes.
        sounds: What plays its sounds (a SoundBox), or None for no sounds.
        steps: How many of its puzzles have been solved already.
        over: True if it has been put right already.

    Returns:
        The Uh-oh! (see UhOh).
    """
    return KINDS[key](key, after, sounds, steps, over)

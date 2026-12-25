"""Things that move by themselves: the cats, the life in each land, and the season round the cats' home."""

import math
import random

import pygame

from . import art
from .config import H, W
from .gfx import clamp, ease_in_out, lerp


class Cat:
    """One cat. (x, y) is where its feet are."""

    def __init__(self, kind, x, y, scale, flip=False, wearing=()):
        """Put a cat on the board.

        Args:
            kind: Which cat: "pumpkin" or "pepper".
            x: Where to stand, across the board.
            y: Where the feet are, down the board.
            scale: How big it is: 1 is the size it is drawn at.
            flip: True to turn it round, so that its tail is on the left.
            wearing: The names of the clothes it has on (see wardrobe.py).
        """
        self.kind = kind
        self.x, self.y = x, y
        self.scale = scale
        self.flip = flip
        self.wearing = wearing             # clothes from the shop (see wardrobe.py)
        self.lift = 0.0                    # height off the ground, mid-hop
        self.t = random.uniform(0, 10)     # so the two tails sway out of step
        self.expr = "open"
        self.expr_left = None              # seconds until the face relaxes
        self.blink = 0.0
        self.next_blink = random.uniform(1.5, 4.0)
        self.move = None
        self.jumps = 0                     # happy jumps still to do (-1 = keep going)
        self.jump_t = 0.0
        self.squash = 0.0
        self.eating = 0.0                  # seconds of eating (or drinking) still to do (see eat())

    # ---- things you can ask a cat to do
    def face(self, expr, seconds=None):
        """Pull a face.

        Args:
            expr: Which face: "open", "blink", "happy", "think" or "wow".
            seconds: How long to keep it before relaxing. Left out, it stays.
        """
        self.expr, self.expr_left = expr, seconds

    def walk_to(self, x, y, seconds, hops=3, delay=0.0, height=None):
        """Set off for another place, hopping along.

        Args:
            x: Where to stand, across the board.
            y: Where the feet are, down the board.
            seconds: How long the walk takes.
            hops: How many hops it takes to get there.
            delay: How long to wait before setting off, in seconds.
            height: How high each hop is. Left out, it suits the size of the
                cat.
        """
        self.move = dict(x0=self.x, y0=self.y, x1=x, y1=y, t=-delay, dur=seconds, hops=hops,
                         height=height if height is not None else 30 * self.scale)

    def hop_to(self, x, y, delay=0.0):
        """Go to another place in one big hop.

        Args:
            x: Where to stand, across the board.
            y: Where the feet are, down the board.
            delay: How long to wait before hopping, in seconds.
        """
        self.walk_to(x, y, 0.5, hops=1, delay=delay, height=66 * self.scale)

    def jump(self, times=1):
        """Jump for joy on the spot.

        Args:
            times: How many jumps. With -1, it keeps on jumping.
        """
        if self.jumps == 0:
            self.jump_t = 0.0
        self.jumps = times

    def eat(self, seconds):
        """Eat (or drink) from a bowl in front of the cat for a while.

        The cat gives happy little nods, down to the bowl and back up again.

        Args:
            seconds: How long to eat for.
        """
        self.eating = seconds
        self.face("happy", seconds)

    def poke(self):
        """Jump, because the player tapped this cat.

        A cat that is already walking or jumping carries on with that instead.

        Returns:
            True if it jumped, otherwise False.
        """
        if self.move is None and self.jumps == 0:
            self.jump(1)
            if self.expr == "open":
                self.face("happy", 0.9)
            return True
        return False

    def hit(self, pos):
        """Check whether a tap landed on this cat.

        Args:
            pos: Where the tap was on the board, as (x, y).

        Returns:
            True if it did, otherwise False.
        """
        w, h = 150 * self.scale, 214 * self.scale
        return abs(pos[0] - self.x) < w / 2 and self.y - h < pos[1] < self.y

    @property
    def busy(self):
        """Whether the cat is on its way somewhere, or about to set off."""
        return self.move is not None

    # ---- every frame
    def update(self, dt):
        """Move the cat on a little: its walk, jumps, face and blinking.

        Args:
            dt: Seconds since the last time.
        """
        self.t += dt
        if self.expr_left is not None:
            self.expr_left -= dt
            if self.expr_left <= 0:
                self.expr, self.expr_left = "open", None
        self.next_blink -= dt
        if self.next_blink <= 0:
            self.blink, self.next_blink = 0.13, random.uniform(2.0, 5.0)
        self.blink = max(0.0, self.blink - dt)
        self.squash = max(0.0, self.squash - dt)
        self.eating = max(0.0, self.eating - dt)

        if self.move is not None:
            m = self.move
            m["t"] += dt
            if m["t"] > 0:
                u = clamp(m["t"] / m["dur"])
                glide = ease_in_out(u) if m["hops"] == 1 else u
                self.x = lerp(m["x0"], m["x1"], glide)
                self.y = lerp(m["y0"], m["y1"], glide)
                self.lift = m["height"] * abs(math.sin(u * math.pi * m["hops"]))
                if u >= 1:
                    self.move, self.lift, self.squash = None, 0.0, 0.14
        elif self.jumps:
            before = self.jump_t
            self.jump_t += dt
            self.lift = 46 * self.scale * math.sin(math.pi * clamp(self.jump_t / 0.42))
            if before < 0.42 <= self.jump_t:
                self.squash = 0.12
            if self.jump_t >= 0.68:  # a short rest between jumps
                self.jump_t = 0.0
                if self.jumps > 0:
                    self.jumps -= 1

    def draw(self, dst):
        """Draw the cat, with its shadow on the ground under it.

        Args:
            dst: The picture to draw on: the game's board.
        """
        expr = self.expr
        if self.blink > 0 and expr in ("open", "think"):
            expr = "blink"
        tail = round(math.sin(self.t * 2.4) * art.TAIL_STEPS)
        sx = sy = 1.0
        if self.squash > 0:
            k = self.squash / 0.14
            sx, sy = 1 + 0.07 * k, 1 - 0.1 * k
        elif self.lift > 3:
            sx, sy = 0.97, 1.05
        elif self.eating > 0:   # a nod down to the bowl, about three times a second
            nod = abs(math.sin(self.eating * 9.5))
            sx, sy = 1 + 0.05 * nod, 1 - 0.1 * nod
        shade = art.shadow(round(130 * self.scale))
        if self.lift > 1:
            f = clamp(1 - self.lift / (220 * self.scale), 0.4, 1.0)
            shade = pygame.transform.smoothscale(
                shade, (max(2, round(shade.get_width() * f)), max(2, round(shade.get_height() * f))))
        dst.blit(shade, shade.get_rect(center=(round(self.x), round(self.y - 2 * self.scale))))
        art.draw_cat(dst, self.kind, expr, tail, self.x, self.y - self.lift,
                     self.scale, self.flip, sx, sy, self.wearing)


class Ambient:
    """Small moving touches that make each land feel alive."""

    def __init__(self, key):
        """Scatter the small moving things of a land about.

        Args:
            key: Which land (see LANDS in config.py). Any other has nothing
                moving.
        """
        self.key = key
        self.t = 0.0
        r = random.Random()
        if key == "meadow":
            self.items = [dict(x=x, y=y, ph=r.uniform(0, 6.3))
                          for x, y in ((84, 452), (1196, 566), (330, 574), (930, 548))]
        elif key == "woods":
            colors = ((236, 160, 60), (222, 120, 56), (140, 190, 90), (244, 196, 80))
            self.items = [dict(x=r.uniform(0, W), y=r.uniform(-40, H), v=r.uniform(26, 52),
                               ph=r.uniform(0, 6.3), img=art.leaf(r.choice(colors))) for _ in range(12)]
            self._turned = {}
        elif key == "river":
            self.items = [dict(x=r.uniform(20, W - 20), y=r.uniform(594, 712), ph=r.uniform(0, 6.3))
                          for _ in range(16)]
            self.spark = art.icon("sparkle", 20).copy()
        elif key == "mountain":
            self.items = [dict(x=r.uniform(0, W), y=r.uniform(0, H), v=r.uniform(28, 66),
                               ph=r.uniform(0, 6.3), r=r.choice((2, 3, 3, 4))) for _ in range(52)]
        elif key == "night":
            self.items = [dict(x=r.uniform(40, W - 40), y=r.uniform(450, 640), ph=r.uniform(0, 6.3),
                               sp=r.uniform(0.5, 1.1)) for _ in range(12)]
            self.light = art.glow(40, (255, 240, 140)).copy()
        else:
            self.items = []

    def update(self, dt):
        """Move everything on a little. What falls off the bottom starts again.

        Args:
            dt: Seconds since the last time.
        """
        self.t += dt
        if self.key in ("woods", "mountain"):
            for it in self.items:
                it["y"] += it["v"] * dt
                if it["y"] > H + 20:
                    it["y"], it["x"] = -20, random.uniform(0, W)

    def draw(self, dst):
        """Draw the land's butterflies, leaves, glints, snow or fireflies.

        Args:
            dst: The picture to draw on: the game's board.
        """
        t = self.t
        if self.key == "meadow":
            base = art.icon("butterfly", 34)
            for it in self.items:
                x = it["x"] + 70 * math.sin(0.6 * t + it["ph"])
                y = it["y"] + 28 * math.sin(1.1 * t + 2 * it["ph"])
                flap = 0.3 + 0.7 * abs(math.sin(9 * t + it["ph"]))
                img = pygame.transform.smoothscale(base, (max(2, round(34 * flap)), 34))
                dst.blit(img, img.get_rect(center=(round(x), round(y))))
        elif self.key == "woods":
            for it in self.items:
                step = int((t * 50 + it["ph"] * 60) // 30) % 12
                key = (id(it["img"]), step)
                img = self._turned.get(key)
                if img is None:
                    img = self._turned[key] = pygame.transform.rotozoom(it["img"], step * 30, 1.0)
                x = it["x"] + 26 * math.sin(1.3 * t + it["ph"])
                dst.blit(img, img.get_rect(center=(round(x), round(it["y"]))))
        elif self.key == "river":
            for it in self.items:
                glint = max(0.0, math.sin(1.8 * t + it["ph"])) ** 2
                if glint > 0.03:
                    self.spark.set_alpha(round(255 * glint))
                    dst.blit(self.spark, (round(it["x"]) - 10, round(it["y"]) - 10))
        elif self.key == "mountain":
            for it in self.items:
                img = art.dot((255, 255, 255), it["r"])
                x = it["x"] + 14 * math.sin(0.9 * t + it["ph"])
                dst.blit(img, (round(x), round(it["y"])))
        elif self.key == "night":
            for it in self.items:
                x = it["x"] + 46 * math.sin(0.5 * it["sp"] * t + it["ph"])
                y = it["y"] + 22 * math.sin(0.8 * it["sp"] * t + 2 * it["ph"])
                self.light.set_alpha(round(255 * (0.35 + 0.65 * (0.5 + 0.5 * math.sin(2.2 * t + it["ph"])))))
                dst.blit(self.light, (round(x) - 20, round(y) - 20))
                dst.blit(art.dot((255, 252, 200), 2), (round(x) - 3, round(y) - 3))


class SeasonLife:
    """Small moving touches of the season round the cats' home (see
    seasons.py): blossom petals and a butterfly or two in spring, butterflies
    in summer, leaves falling in autumn, and snowflakes in winter.

    Petals, leaves and snowflakes fall down the strips in `lanes` (each from
    one x to another), as far down as `floor`. Butterflies flutter round the
    places in `flutters`, `reach` across and up and down."""

    MEADOW = ((84, 452), (1196, 566), (330, 574), (930, 548))   # where the Sunny Meadow's butterflies are

    def __init__(self, season, lanes=((0, W),), floor=H + 20, flutters=MEADOW, reach=(70, 28)):
        """Scatter the season's petals, leaves, snowflakes or butterflies about.

        Args:
            season: One of SEASONS (see seasons.py).
            lanes: The strips that things fall down, each as (left edge, right
                edge).
            floor: How far down they fall before starting again at the top.
            flutters: The places that butterflies flutter round, each as (x, y).
            reach: How far butterflies stray from there, across and up and down.
        """
        self.season = season
        self.floor = floor
        self.reach = reach
        self.t = 0.0
        self._turned = {}
        r = random.Random()
        # What falls, how many to each 100 pixels across, how fast, how far
        # it sways from side to side, and whether it turns over as it falls.
        if season == "spring":
            looks, many, speed, sway, spin = [art.petal(c) for c in art.BLOSSOM], 1.1, (22, 40), 30, True
            flutters = flutters[:max(1, len(flutters) // 2)]
        elif season == "summer":
            looks, many, speed, sway, spin = [], 0, (0, 0), 0, False
        elif season == "autumn":
            looks = [art.leaf(shades[1]) for shades in art.SEASON_LOOKS["autumn"]["leaves"]]
            many, speed, sway, spin = 0.9, (26, 52), 26, True
            flutters = ()
        else:
            looks = [art.snowflake(12), art.snowflake(16), art.snowflake(20),
                     art.dot(art.WHITE, 3), art.dot(art.WHITE, 4)]
            many, speed, sway, spin = 3.6, (30, 66), 14, False
            flutters = ()
        self.falling = []
        for lane in lanes:
            for _ in range(max(1, round((lane[1] - lane[0]) / 100 * many)) if looks else 0):
                self.falling.append(dict(x=r.uniform(*lane), y=r.uniform(-40, floor), v=r.uniform(*speed),
                                         ph=r.uniform(0, 6.3), sway=sway * r.uniform(0.6, 1.0), lane=lane,
                                         img=r.choice(looks), spin=spin))
        self.flutters = [dict(x=x, y=y, ph=r.uniform(0, 6.3)) for x, y in flutters]

    def update(self, dt):
        """Move everything on a little. What reaches the floor starts again.

        Args:
            dt: Seconds since the last time.
        """
        self.t += dt
        for it in self.falling:
            it["y"] += it["v"] * dt
            if it["y"] > self.floor:
                it["y"], it["x"] = -20, random.uniform(*it["lane"])

    def draw(self, dst):
        """Draw whatever is falling, and then the butterflies.

        Args:
            dst: The picture to draw on: the game's board.
        """
        t = self.t
        for it in self.falling:
            img = it["img"]
            if it["spin"]:   # turning over and over as it falls
                step = int((t * 50 + it["ph"] * 60) // 30) % 12
                key = (id(img), step)
                if key not in self._turned:
                    self._turned[key] = pygame.transform.rotozoom(img, step * 30, 1.0)
                img = self._turned[key]
            x = it["x"] + it["sway"] * math.sin(1.3 * t + it["ph"])
            dst.blit(img, img.get_rect(center=(round(x), round(it["y"]))))
        if self.flutters:
            base = art.icon("butterfly", 34)
            for it in self.flutters:
                x = it["x"] + self.reach[0] * math.sin(0.6 * t + it["ph"])
                y = it["y"] + self.reach[1] * math.sin(1.1 * t + 2 * it["ph"])
                flap = 0.3 + 0.7 * abs(math.sin(9 * t + it["ph"]))
                img = pygame.transform.smoothscale(base, (max(2, round(34 * flap)), 34))
                dst.blit(img, img.get_rect(center=(round(x), round(y))))

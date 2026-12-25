"""Big friendly buttons, the colour each number wears, bursts of stars and
confetti, and the badge that shows the season."""

import math
import random
from functools import lru_cache

import pygame

from . import art
from .config import BEAD_COLORS
from .gfx import (Pen, clamp, darken, ease_out_back, fit_size, font, lighten, panel, render_text,
                  text_width)
from .seasons import season_name

INK = (44, 52, 94)        # dark blue used for most writing
WHITE = (255, 255, 255)
GREEN = (84, 196, 108)
BLUE = (78, 160, 246)
PURPLE = (158, 122, 240)
PINK = (255, 120, 168)
ORANGE = (255, 156, 58)
YELLOW = (255, 206, 64)
GREY = (150, 160, 186)    # for buttons that are not the main thing to press, and for 0


def brightness(color):
    """How light a colour looks, from 0 (black) to 1 (white). Green looks
    much lighter than blue, so they do not count the same."""
    def linear(c):
        c /= 255
        return c / 12.92 if c <= 0.04 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (linear(c) for c in color[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def number_color(n):
    """The colour a number wears: its Montessori bead colour (see BEAD_COLORS
    in config.py). Numbers bigger than 10 are made of golden beads, so they
    are gold; 0 has no beads at all, so it is plain grey. Returns (colour,
    colour to write the number in): dark writing on light colours like
    yellow, white, pink and gold, and white writing on the others."""
    face = GREY if n <= 0 else BEAD_COLORS[min(n, 10)]
    return face, INK if brightness(face) > 0.36 else WHITE


class Button:
    LIP = 7  # the darker edge underneath that makes it look pressable

    def __init__(self, rect, label="", color=BLUE, size=44, sub=None, pips=0,
                 icon=None, tag=None, radius=26, ink=WHITE):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.color = color
        self.size = size
        self.sub = sub          # a smaller line of writing under the label
        self.pips = pips        # a row of little stars above the label
        self.icon = icon        # a picture to the left of the label
        self.tag = tag          # anything the owner wants to remember
        self.radius = radius
        self.ink = ink
        self.enabled = True
        self.hover = False
        self.look = "normal"    # "normal", "off" (greyed out) or "win" (green)
        self.age = 1.0          # below zero while waiting to pop in
        self.leaving = None     # counts down while shrinking away
        self.gone = False
        self.shake_t = 0.0
        self.squish_t = 0.0
        self._images = {}

    # ---- things you can ask a button to do
    def appear(self, delay=0.0):
        self.age = -delay
        return self

    def vanish(self):
        self.enabled = False
        if self.leaving is None:
            self.leaving = 0.18

    def shake(self):
        self.shake_t = 0.45

    def press(self):
        self.squish_t = 0.12

    def set_label(self, label):
        self.label = label
        self._images.clear()

    def set_icon(self, icon):
        self.icon = icon
        self._images.clear()

    def set_color(self, color):
        if color != self.color:
            self.color = color
            self._images.clear()

    def hit(self, pos):
        return (self.enabled and not self.gone and self.age >= 0.1
                and self.rect.collidepoint(pos))

    # ---- every frame
    def update(self, dt):
        self.age += dt
        self.shake_t = max(0.0, self.shake_t - dt)
        self.squish_t = max(0.0, self.squish_t - dt)
        if self.leaving is not None:
            self.leaving -= dt
            if self.leaving <= 0:
                self.gone = True

    def draw(self, dst):
        if self.gone or self.age < 0:
            return
        scale = ease_out_back(self.age / 0.3) if self.age < 0.3 else 1.0
        if self.leaving is not None:
            scale *= clamp(self.leaving / 0.18)
        if self.squish_t > 0:
            scale *= 1 - 0.1 * self.squish_t / 0.12
        look = self.look
        if look == "normal" and self.hover and self.enabled:
            look = "hover"
        img = self._image(look)
        if abs(scale - 1) > 0.01:
            if scale < 0.03:
                return
            img = pygame.transform.smoothscale(
                img, (max(1, round(img.get_width() * scale)), max(1, round(img.get_height() * scale))))
        dx = math.sin(self.shake_t * 42) * 10 * self.shake_t / 0.45
        dst.blit(img, img.get_rect(center=(round(self.rect.centerx + dx),
                                           round(self.rect.centery + self.LIP / 2))))

    def _image(self, look):
        img = self._images.get(look)
        if img is not None:
            return img
        face = {"normal": self.color, "hover": lighten(self.color, 0.16),
                "off": (206, 211, 222), "win": GREEN}[look]
        lip = darken(face, 0.28)
        w, h = self.rect.size
        p = Pen(w, h + self.LIP, edge=lip, ss=2)
        p.rrect(lip, (0, self.LIP, w, h), self.radius)
        if look in ("normal", "hover") and brightness(self.color) > 0.8:   # a white button gets a grey
            p.rrect(darken(self.color, 0.2), (0, 0, w, h), self.radius)    # edge, or it would vanish in the snow
            p.rrect(face, (3, 3, w - 6, h - 6), self.radius - 3)
        else:
            p.rrect(face, (0, 0, w, h), self.radius)
        p.rrect((255, 255, 255, 44), (6, 5, w - 12, h * 0.4), max(4, self.radius - 6))
        img = p.finish()

        # Switched off, or green for a right answer, every button looks the same.
        ink = {"off": (240, 242, 247), "win": WHITE}.get(look, self.ink)
        edge = darken(face, 0.36) if ink != INK else None
        ow = 2 if edge else 0

        def put(surface, cx, cy):
            img.blit(surface, surface.get_rect(center=(round(cx), round(cy))))

        if self.pips or self.sub:  # stacked: stars, label, small print
            for i in range(self.pips):
                put(art.icon("star", 28), w / 2 + (i - (self.pips - 1) / 2) * 30, h * 0.2)
            put(render_text(self.label, self.size, ink, edge, ow), w / 2, h * (0.5 if self.pips else 0.38))
            if self.sub:
                put(render_text(self.sub, 22, ink, edge, ow), w / 2, h * 0.81)
        else:
            text = render_text(self.label, self.size, ink, edge, ow) if self.label else None
            tw = text.get_width() if text else 0
            iw = self.icon.get_width() if self.icon else 0
            gap = 8 if text and self.icon else 0
            x = (w - tw - iw - gap) / 2
            if self.icon:
                put(self.icon, x + iw / 2, h / 2)
            if text:
                put(text, x + iw + gap + tw / 2, h / 2 - 1)
        self._images[look] = img
        return img


class StarButton(Button):
    """A star in the sky with a number on it."""

    def __init__(self, center, size, label, tag=None):
        super().__init__((center[0] - size / 2, center[1] - size / 2, size, size), label, YELLOW, tag=tag)

    def _image(self, look):
        img = self._images.get(look)
        if img is not None:
            return img
        size = self.rect.w
        img = pygame.Surface((size, size + self.LIP), pygame.SRCALPHA)
        img.blit(art.icon("star_gray" if look == "off" else "star", size), (0, 0))
        if look == "hover":
            img.fill((34, 34, 34, 0), special_flags=pygame.BLEND_RGBA_ADD)
        ink = (150, 158, 186) if look == "off" else INK
        text = render_text(self.label, fit_size(self.label, (34, 30, 26, 22), size * 0.5), ink, WHITE, 3)
        img.blit(text, text.get_rect(center=(size // 2, round(size * 0.55))))
        self._images[look] = img
        return img


class CornerButton(Button):
    """A way in, at the top left of the title screen and the map: the
    dressing-up shop in the first row, and the treehouse in the row under
    it. A little star bounces on its corner while `tempting` is switched on
    (when there are enough stars to buy something new there)."""

    SIZE = 26   # the writing: small enough for "Treehouse" to fit beside its picture

    def __init__(self, label, color, icon, row=0, delay=0.0):
        super().__init__((14, 10 + 66 * row, 190, 56), label, color, size=self.SIZE, radius=24, icon=icon)
        self.appear(delay)
        self.tempting = False

    def draw(self, dst):
        super().draw(dst)
        if self.tempting and self.age >= 0.3 and not self.gone:
            hop = abs(math.sin(self.age * 3.2)) * 9
            star = art.icon("star", 34)
            dst.blit(star, star.get_rect(center=(self.rect.right - 5, round(self.rect.y + 8 - hop))))


class ItemTile(Button):
    """A square on the shelves of the dressing-up shop, or in the treehouse's
    tray: a picture of something to buy, with its price in stars, or a tick
    once it is bought. `picture(name, w, h)` draws the thing called `name`
    to fit in w x h (art.clothing_icon, say).

    `state` is one of:
      "price"   for sale, and there are enough stars to buy it
      "dear"    for sale, but it costs more stars than there are
      "trying"  for sale, and it is being tried (on a cat, or in the treehouse)
      "owned"   bought
      "on"      bought, and in use: the cat being dressed is wearing it, or
                it is in its spot in the treehouse
    """

    EDGE = (208, 214, 230)
    LOOKS = {   # state: (colour of the tile, colour of its edge)
        "price": (WHITE, EDGE), "dear": (WHITE, EDGE), "owned": (WHITE, EDGE),
        "trying": ((255, 242, 212), ORANGE), "on": ((220, 246, 226), GREEN),
    }

    def __init__(self, rect, name, price, picture):
        super().__init__(rect, tag=name, radius=22)
        self.price = price
        self.picture = picture
        self.state = "price"

    def _image(self, look):
        key = (self.state, look)
        img = self._images.get(key)
        if img is not None:
            return img
        face, edge = self.LOOKS[self.state]
        if look == "hover":
            face = darken(face, 0.05)
        lip = darken(edge, 0.22)
        w, h = self.rect.size
        p = Pen(w, h + self.LIP, edge=lip, ss=2)
        p.rrect(lip, (0, self.LIP, w, h), self.radius)
        p.rrect(edge, (0, 0, w, h), self.radius)
        p.rrect(face, (5, 5, w - 10, h - 10), self.radius - 5)
        img = p.finish()

        picture = self.picture(self.tag, w - 40, h - 62)
        img.blit(picture, picture.get_rect(center=(w // 2, (h - 36) // 2 + 4)))
        y = h - 25
        if self.state in ("owned", "on"):
            tick = art.icon("tick", 36)
            img.blit(tick, tick.get_rect(center=(w // 2, y)))
        else:
            dear = self.state == "dear"
            star = art.icon("star_gray" if dear else "star", 30)
            number = render_text(str(self.price), 28, (150, 158, 186) if dear else INK)
            x = (w - star.get_width() - 5 - number.get_width()) // 2
            img.blit(star, star.get_rect(midleft=(x, y)))
            img.blit(number, number.get_rect(midleft=(x + star.get_width() + 5, y)))
        self._images[key] = img
        return img


class Checkbox(Button):
    """A tick box: a sign and a name (say "+ Adding") with a box beside them
    that is ticked or empty. A tap does not tick it by itself: whoever owns
    it decides, and switches `ticked`. snug() says how wide it needs to be."""

    PAD, GAP = 14, 10   # the space at either end, and between the box and the writing
    LOOKS = {True: ((236, 250, 240), GREEN), False: (WHITE, (208, 214, 230))}   # (tile, edge)

    def __init__(self, rect, sign, name, ticked=False, tag=None, size=24):
        super().__init__(rect, name, GREEN, size=size, tag=tag, radius=20, ink=INK)
        self.sign = sign
        self.ticked = ticked

    @classmethod
    def snug(cls, sign, name, size, h):
        """How wide a tick box `h` tall must be to fit its writing (the sign is a little bigger)."""
        return 2 * cls.PAD + (h - 22) + cls.GAP + text_width(sign, size + 6) + 7 + text_width(name, size)

    def _image(self, look):
        key = (self.ticked, look)
        img = self._images.get(key)
        if img is not None:
            return img
        face, edge = self.LOOKS[self.ticked]
        if look == "hover":
            face, edge = darken(face, 0.05), darken(edge, 0.1)
        lip = darken(edge, 0.22)
        w, h = self.rect.size
        p = Pen(w, h + self.LIP, edge=lip, ss=2)
        p.rrect(lip, (0, self.LIP, w, h), self.radius)
        p.rrect(edge, (0, 0, w, h), self.radius)
        p.rrect(face, (4, 4, w - 8, h - 8), self.radius - 4)
        s, x, y = h - 22, self.PAD, 11   # the box: s across, its top left corner at (x, y)
        if self.ticked:
            p.rrect(darken(GREEN, 0.12), (x, y, s, s), 9)
            p.stroke(WHITE, [(x + s * 0.25, y + s * 0.52), (x + s * 0.43, y + s * 0.7), (x + s * 0.76, y + s * 0.3)],
                     s * 0.15)
        else:
            p.rrect(GREEN if look == "hover" else (176, 184, 204), (x, y, s, s), 9)   # green: tap to tick
            p.rrect(WHITE, (x + 3, y + 3, s - 6, s - 6), 6)
        img = p.finish()
        sign = render_text(self.sign, self.size + 6, self.ink)
        name = render_text(self.label, self.size, self.ink)
        spot = name.get_rect(midleft=(x + s + self.GAP + sign.get_width() + 7, h // 2 - 1))
        line = spot.top + font(self.size).get_ascent()   # the sign and the name sit on the same line
        img.blit(sign, (x + s + self.GAP, line - font(self.size + 6).get_ascent()))
        img.blit(name, spot)
        self._images[key] = img
        return img


class PlayerCard(Button):
    """A card on the "Who is playing?" screen: a player's name, the cats in
    the clothes that player left them in, and the stars there are to spend.

    `outfits` is what each cat has on: {"pumpkin": (...), "pepper": (...)}.
    While `crossed` is switched on the card turns red and gets a cross: a
    click on it now would remove the player.
    """

    FACE = WHITE
    RED = (236, 76, 76)
    CAT_SIZE = 0.5

    def __init__(self, rect, color, name="", stars=0, outfits=None, tag=None):
        super().__init__(rect, name, color, tag=tag, radius=30)
        self.stars = stars
        self.outfits = outfits or {}
        self.crossed = False

    def _image(self, look):
        key = (self.crossed, look)
        img = self._images.get(key)
        if img is not None:
            return img
        edge = self.RED if self.crossed else self.color
        face = (255, 236, 236) if self.crossed else self.FACE
        if look == "hover":
            face = darken(face, 0.05)
        lip = darken(edge, 0.22)
        w, h = self.rect.size
        p = Pen(w, h + self.LIP, edge=lip, ss=2)
        p.rrect(lip, (0, self.LIP, w, h), self.radius)
        p.rrect(edge, (0, 0, w, h), self.radius)
        p.rrect(face, (6, 6, w - 12, h - 12), self.radius - 6)
        img = p.finish()
        self._fill(img, w, h)
        if self.crossed:
            cross = art.icon("cross", 44)
            img.blit(cross, cross.get_rect(center=(w - 34, 34)))
        self._images[key] = img
        return img

    def _fill(self, img, w, h):
        # A game from before there were players has nobody's name on it yet.
        name, ink = (self.label, INK) if self.label else ("Who is this?", (150, 158, 186))
        text = render_text(name, fit_size(name, (36, 32, 28, 24, 20), w - 40), ink)
        img.blit(text, text.get_rect(center=(w // 2, 36)))
        s, feet = self.CAT_SIZE, h - 58
        for kind, x, flip in (("pumpkin", w / 2 - 52, True), ("pepper", w / 2 + 52, False)):
            shade = art.shadow(round(130 * s))
            img.blit(shade, shade.get_rect(center=(round(x), feet - 1)))
            art.draw_cat(img, kind, "open", 0, x, feet, s, flip, wearing=self.outfits.get(kind, ()))
        star = art.icon("star", 30)
        number = render_text(str(self.stars), 28, INK)
        x = (w - star.get_width() - 6 - number.get_width()) // 2
        img.blit(star, star.get_rect(midleft=(x, h - 30)))
        img.blit(number, number.get_rect(midleft=(x + star.get_width() + 6, h - 30)))


class NewPlayerCard(PlayerCard):
    """The card that lets somebody new join in."""

    FACE = (238, 250, 240)

    def _fill(self, img, w, h):
        plus = render_text("+", 150, self.color)
        img.blit(plus, plus.get_rect(center=(w // 2, h // 2 - 34)))
        text = render_text("New player", 32, INK)
        img.blit(text, text.get_rect(center=(w // 2, h - 54)))


class Bits:
    """Little pictures that fly about: stars from a right answer, confetti."""

    def __init__(self):
        self.items = []
        self._turned = {}

    def add(self, image, x, y, vx, vy, life=1.0, gravity=700.0, spin=0.0):
        self.items.append(dict(image=image, x=x, y=y, vx=vx, vy=vy, age=0.0, life=life,
                               gravity=gravity, spin=spin, angle=random.uniform(0, 360)))

    def burst(self, x, y, images, n=16, speed=(160, 430), life=(0.7, 1.2)):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            v = random.uniform(*speed)
            self.add(random.choice(images), x, y, math.cos(a) * v, math.sin(a) * v - 140,
                     random.uniform(*life), spin=random.uniform(-240, 240))

    def update(self, dt):
        for b in self.items:
            b["age"] += dt
            b["vy"] += b["gravity"] * dt
            b["x"] += b["vx"] * dt
            b["y"] += b["vy"] * dt
            b["angle"] += b["spin"] * dt
        self.items = [b for b in self.items if b["age"] < b["life"] and b["y"] < 800]

    def draw(self, dst):
        for b in self.items:
            step = int(b["angle"] // 30) % 12 if b["spin"] else 0
            key = (id(b["image"]), step)
            img = self._turned.get(key)
            if img is None:  # private copies, so fading them never dims the original
                img = pygame.transform.rotozoom(b["image"], step * 30, 1.0)
                self._turned[key] = img
            left = 1 - b["age"] / b["life"]
            img.set_alpha(round(255 * clamp(left / 0.35)))
            dst.blit(img, img.get_rect(center=(round(b["x"]), round(b["y"]))))


# ---- the season's badge

SEASON_EDGES = {"spring": (255, 150, 190), "summer": (255, 176, 40),
                "autumn": (236, 120, 52), "winter": (110, 160, 230)}   # the colour round each season's badge


def season_badge(season):
    """A little label with the season's picture and its name (see seasons.py,
    and SEASON_NAMES in config.py), for the title screen and the treehouse.
    It is only to look at: tapping it does nothing."""
    return _badge(season, season_name(season))


@lru_cache(maxsize=None)
def _badge(season, name):
    size = fit_size(name, (26, 22, 18, 15), 150)
    w = 58 + text_width(name, size) + 18
    img = panel(w, 46, WHITE, 23, border=SEASON_EDGES[season], bw=3).copy()
    pic = art.season_icon(season, 34)
    img.blit(pic, pic.get_rect(center=(31, 23)))
    words = render_text(name, size, INK)
    img.blit(words, words.get_rect(midleft=(58, 24)))
    return img

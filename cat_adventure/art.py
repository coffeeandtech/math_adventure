"""All the pictures, drawn in code: the cats and their clothes, the things to
count, the lands.

Nothing is loaded from image files. Each picture is drawn once with a Pen
(see gfx.py) and then kept, so the game stays fast.
"""

import math
import random
from functools import lru_cache

import pygame

from .config import BEAD_COLORS, H, QUESTIONS_PER_LAND, W
from .gfx import (Pen, arc_points, bezier, darken, lerp, lighten, mix, qbezier,
                  star_points)

OUT = (72, 48, 40)   # the dark brown cartoon outline
LINE = 3.2           # how thick that outline is on a cat
WHITE = (255, 255, 255)

# Where the cats stand in a land: a row of stepping stones (one cat starts a
# stone ahead of the other, so there are two more stones than puzzles), then
# the goal at the far right.
STONES = [(round(130 + 990 / (QUESTIONS_PER_LAND + 1) * i), 654 + (5 if i % 2 else -3))
          for i in range(QUESTIONS_PER_LAND + 2)]
GOAL = (1216, 652)


# ================================================================= cats

CAT_W, CAT_H = 230, 230          # the box a cat is drawn in
CAT_CX, CAT_FEET = 105, 214      # where its feet touch the ground in that box
TAIL_BOX = (114, 96, 116, 130)   # the tail gets its own smaller box (x, y, w, h)
TAIL_STEPS = 4                   # the tail sways from -4 to +4

COATS = {
    "pumpkin": dict(fur=(247, 164, 68), dark=(222, 120, 36), light=(255, 240, 212),
                    paws=(255, 240, 212), ear=(255, 178, 170), collar=(232, 72, 72),
                    stripes=True, tip=False),
    "pepper": dict(fur=(140, 152, 180), dark=(106, 118, 150), light=WHITE,
                   paws=WHITE, ear=(255, 186, 198), collar=(54, 186, 170),
                   stripes=False, tip=True),
}
EYE = (52, 38, 36)
NOSE = (240, 110, 130)
MOUTH = (232, 92, 108)


def _paint_eye(p, x, y, expr):
    """Draw one of a cat's eyes.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        expr: The cat's face: "open", "blink", "happy", "think" or "wow".
    """
    if expr == "blink":
        p.stroke(EYE, qbezier((x - 9, y + 1), (x, y + 7.5), (x + 9, y + 1)), 3.2)
    elif expr == "happy":
        p.stroke(EYE, qbezier((x - 9.5, y + 5), (x, y - 9.5), (x + 9.5, y + 5)), 3.8)
    else:
        wow, think = expr == "wow", expr == "think"
        if think:
            y -= 2.5
        p.ellipse(EYE, (x, y), 11 if wow else 9.5, 13.5 if wow else 12.5)
        hx = x + 2.5 if think else x - 3.2
        p.circle(WHITE, (hx, y - 5.2), 4.8 if wow else 3.8)
        p.circle(WHITE, (hx + (-5.5 if think else 5.5), y + 5), 2.8 if wow else 1.9)


def _paint_body(p, coat, expr):
    """Draw a cat, all but its tail.

    Args:
        p: The Pen to draw with (see gfx.py).
        coat: The cat's colours (one of COATS).
        expr: The cat's face: "open", "blink", "happy", "think" or "wow".
    """
    fur, dark, light, paws = coat["fur"], coat["dark"], coat["light"], coat["paws"]
    o = LINE

    def X(dx):
        """Measure across from the middle of the cat.

        Args:
            dx: How far to the right of the middle. Less than 0 is to the left.

        Returns:
            Where that is on the cat's grid.
        """
        return CAT_CX + dx

    # back feet, peeking out on either side
    for s in (-1, 1):
        p.ellipse(OUT, (X(38 * s), 204), 21 + o, 10.5 + o)
        p.ellipse(paws, (X(38 * s), 204), 21, 10.5)

    # body, with a fluffy chest
    p.ellipse(OUT, (X(0), 170), 46 + o, 44 + o)
    p.ellipse(fur, (X(0), 170), 46, 44)
    p.ellipse(light, (X(0), 162), 24, 22)

    # front legs and paws
    legs = [[(X(12.5 * s), 182), (X(12.5 * s), 201)] for s in (-1, 1)]
    for leg in legs:
        p.stroke(OUT, leg, 22 + 2 * o)
    for leg in legs:
        p.stroke(fur, leg, 22)
    for s in (-1, 1):
        p.ellipse(OUT, (X(13 * s), 204), 11.5 + o, 8.5 + o)
    for s in (-1, 1):
        p.ellipse(paws, (X(13 * s), 204), 11.5, 8.5)

    # collar (the head hides the top of it)
    p.ellipse(OUT, (X(0), 141), 39 + o * 0.8, 13 + o * 0.8)
    p.ellipse(coat["collar"], (X(0), 141), 39, 13)

    # ears and head, sharing one outline
    ears = [[(X(58 * s), 66), (X(55 * s), 9), (X(15 * s), 40)] for s in (-1, 1)]
    for ear in ears:
        p.poly(OUT, ear, round=4 + o)
    p.ellipse(OUT, (X(0), 88), 64 + o, 54 + o)
    for ear in ears:
        p.poly(fur, ear, round=4)
        cx = sum(x for x, _ in ear) / 3
        cy = sum(y for _, y in ear) / 3 + 5
        p.poly(coat["ear"], [(cx + (x - cx) * 0.5, cy + (y - cy) * 0.5) for x, y in ear], round=2.5)
    p.ellipse(fur, (X(0), 88), 64, 54)

    # markings
    p.ellipse(light, (X(0), 110), 27, 18)
    if coat["stripes"]:
        for dx, lean in ((0, 0), (-15, 2.5), (15, -2.5)):
            p.stroke(dark, [(X(dx), 39 + abs(dx) * 0.2), (X(dx + lean), 53)], 6.5, 2.5)
        for s in (-1, 1):
            for y in (82, 94):
                p.stroke(dark, [(X(60 * s), y), (X(49 * s), y + 1.5)], 5.5, 2)

    # face
    for s in (-1, 1):
        p.ellipse((255, 120, 140, 105), (X(46 * s), 109), 9.5, 5.5)
        p.stroke(OUT, [(X(42 * s), 104), (X(75 * s), 99)], 1.8)
        p.stroke(OUT, [(X(42 * s), 110), (X(76 * s), 114)], 1.8)
        _paint_eye(p, X(27 * s), 91, expr)
    if expr in ("happy", "wow"):
        p.ellipse(OUT, (X(0), 112.5), 8, 9.5, arc=(0, 180))
        p.ellipse(MOUTH, (X(0), 113.5), 5.6, 6.6, arc=(0, 180))
    if expr == "think":
        p.stroke(OUT, [(X(0), 106), (X(0), 110)], 2.2)
        p.circle(OUT, (X(0), 114), 3.8)
        p.circle(MOUTH, (X(0), 114), 1.8)
    else:
        for s in (-1, 1):
            p.stroke(OUT, qbezier((X(0), 107.5), (X(-1 * s), 116), (X(10.5 * s), 112.5)), 2.4)
    p.poly(NOSE, [(X(-4.8), 101), (X(4.8), 101), (X(0), 106.5)], round=1.4)

    # bell
    p.circle(OUT, (X(0), 156), 8 + o * 0.8)
    p.circle((255, 206, 64), (X(0), 156), 8)
    p.circle((255, 238, 160), (X(-2.6), 153.4), 2.5)
    p.stroke(OUT, [(X(-3.4), 158.4), (X(3.4), 158.4)], 1.5)
    p.circle(OUT, (X(0), 160.6), 1.4)


def _paint_tail(p, coat, sway):
    """Draw a cat's tail.

    Args:
        p: The Pen to draw with (see gfx.py).
        coat: The cat's colours (one of COATS).
        sway: How far it has swayed, from -1 (one way) to 1 (the other).
    """
    def X(dx):
        """Measure across from the middle of the cat.

        Args:
            dx: How far to the right of the middle. Less than 0 is to the left.

        Returns:
            Where that is on the cat's grid.
        """
        return CAT_CX + dx

    pts = bezier((X(26), 200), (X(84), 212), (X(100), 170 + 5 * sway),
                 (X(74 + 15 * sway), 124), n=28)
    n = len(pts)
    widths = [lerp(17, 13, i / (n - 1)) for i in range(n)]
    p.stroke(OUT, pts, [w + 2 * LINE for w in widths])
    p.stroke(coat["fur"], pts, widths)
    if coat["stripes"]:
        for i in (10, 16, 22):
            p.stroke(coat["dark"], pts[i:i + 3], widths[i:i + 3])
    if coat["tip"]:
        p.stroke(coat["light"], pts[-7:], widths[-7:])


@lru_cache(maxsize=None)
def cat_body(kind, expr, scale, flip=False):
    """Make a picture of a cat, all but its tail, kept for reuse.

    Args:
        kind: Which cat: "pumpkin" or "pepper".
        expr: The cat's face: "open", "blink", "happy", "think" or "wow".
        scale: How many times bigger to make it.
        flip: True to turn it round, left to right.

    Returns:
        The picture.
    """
    p = Pen(CAT_W, CAT_H, scale=scale, edge=OUT)
    _paint_body(p, COATS[kind], expr)
    img = p.finish()
    return pygame.transform.flip(img, True, False) if flip else img


@lru_cache(maxsize=None)
def cat_tail(kind, step, scale, flip=False):
    """Make a picture of a cat's tail, kept for reuse.

    Args:
        kind: Which cat: "pumpkin" or "pepper".
        step: How far it has swayed, from -TAIL_STEPS to TAIL_STEPS.
        scale: How many times bigger to make it.
        flip: True to turn it round, left to right.

    Returns:
        The picture.
    """
    p = Pen(TAIL_BOX[2], TAIL_BOX[3], scale=scale, origin=TAIL_BOX[:2], edge=OUT)
    _paint_tail(p, COATS[kind], step / TAIL_STEPS)
    img = p.finish()
    return pygame.transform.flip(img, True, False) if flip else img


def draw_cat(dst, kind, expr, tail_step, x, y, scale, flip=False, sx=1.0, sy=1.0, wearing=()):
    """Draw a cat, dressed, with its feet at a spot.

    Args:
        dst: The picture to draw on.
        kind: Which cat: "pumpkin" or "pepper".
        expr: The cat's face: "open", "blink", "happy", "think" or "wow".
        tail_step: How far its tail has swayed, from -TAIL_STEPS to TAIL_STEPS.
        x: Where its feet are, across.
        y: Where its feet are, down.
        scale: How many times bigger to make it.
        flip: True to turn it round, left to right.
        sx: How many times wider to stretch it. Less than 1 squeezes it.
        sy: How many times taller to stretch it. Less than 1 squashes it.
        wearing: The names of the clothes it has on (see _CLOTHES), from the
            back to the front.
    """
    # Each part is a picture and the box it fills on the cat's grid, back to front.
    parts = [(clothing(name, 0, scale, flip), _clothing_box(name, 0)) for name in wearing if _CLOTHES[name][0]]
    parts.append((cat_tail(kind, tail_step, scale, flip), TAIL_BOX))
    parts.append((cat_body(kind, expr, scale, flip), (0, 0, CAT_W, CAT_H)))
    parts += [(clothing(name, 1, scale, flip), _clothing_box(name, 1)) for name in wearing if _CLOTHES[name][1]]
    ax = (CAT_W - CAT_CX if flip else CAT_CX) * scale
    ay = CAT_FEET * scale
    for img, (bx, by, bw, _) in parts:
        left = (CAT_W - bx - bw if flip else bx) * scale
        top = by * scale
        if sx != 1.0 or sy != 1.0:
            img = pygame.transform.smoothscale(
                img, (max(1, round(img.get_width() * sx)), max(1, round(img.get_height() * sy))))
        dst.blit(img, (round(x + (left - ax) * sx), round(y + (top - ay) * sy)))


def app_icon():
    """Make the cat face for the window's title bar.

    Returns:
        The picture.
    """
    img = pygame.Surface((64, 64), pygame.SRCALPHA)
    img.blit(cat_body("pumpkin", "open", 0.44), (-14, -4))
    return img


# ============================================================== clothes
#
# Everything from the dressing-up shop. Clothes are drawn on the same grid as
# the cat (see _paint_body), so a hat knows where the head is. A piece of
# clothing can have a part that goes behind the cat, a part in front, or both.

TRIM = 2.7                       # the outline on clothes: a touch finer than on a cat
CHIN = (CAT_CX, 88, 64, 54)      # the oval of the head: middle, then half its width and height
GOLD = (255, 206, 64)
FUR = (255, 250, 240)


def _shape(p, color, pts, round=2.0):
    """Fill a shape, with the cartoon outline round it.

    Args:
        p: The Pen to draw with (see gfx.py).
        color: Its colour.
        pts: The corners, in order, each as (x, y).
        round: How round the corners are.
    """
    p.poly(OUT, pts, round=round + TRIM)
    p.poly(color, pts, round=round)


def _ball(p, color, c, r):
    """Draw a ball, with the cartoon outline round it.

    Args:
        p: The Pen to draw with (see gfx.py).
        color: Its colour.
        c: Its middle, as (x, y).
        r: How far it is from the middle to the edge.
    """
    p.circle(OUT, c, r + TRIM)
    p.circle(color, c, r)


def _cord(p, color, pts, width, line=TRIM):
    """Draw a thick line, with the cartoon outline round it.

    Args:
        p: The Pen to draw with (see gfx.py).
        color: Its colour.
        pts: The points it goes through, in order, each as (x, y).
        width: How thick it is.
        line: How thick the outline is.
    """
    p.stroke(OUT, pts, width + 2 * line)
    p.stroke(color, pts, width)


def _oval(cx, cy, rx, ry, start, end, n=12):
    """Find points along part of an oval.

    Angles are in degrees: 0 is right, 90 is down.

    Args:
        cx: The middle of the oval, across.
        cy: The middle of the oval, down.
        rx: Half its width.
        ry: Half its height.
        start: The angle to start from.
        end: The angle to end at.
        n: How many steps to split it into.

    Returns:
        The points, in order, each as (x, y): one more than `n`.
    """
    return [(cx + rx * math.cos(math.radians(lerp(start, end, i / n))),
             cy + ry * math.sin(math.radians(lerp(start, end, i / n)))) for i in range(n + 1)]


def _between(a, b, t):
    """Find the point part of the way from one point to another.

    Args:
        a: The first point, as (x, y).
        b: The second point, as (x, y).
        t: How far along, from 0 (at the first) to 1 (at the second).

    Returns:
        The point in between, as (x, y).
    """
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t))


def _bow_shape(p, c, tilt, w, h, cloth):
    """Draw a bow: two loops and a knot.

    Args:
        p: The Pen to draw with (see gfx.py).
        c: Its middle, as (x, y).
        tilt: How far it is tilted, in degrees.
        w: How far each loop reaches out from the middle.
        h: Half the height of a loop.
        cloth: Its colour.
    """
    ca, sa = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))

    def at(dx, dy):
        """Find a spot on the bow, tilted as the bow is.

        Args:
            dx: How far across from the middle.
            dy: How far down from the middle.

        Returns:
            The spot, as (x, y).
        """
        return (c[0] + dx * ca - dy * sa, c[1] + dx * sa + dy * ca)

    for s in (-1, 1):
        _shape(p, cloth, [at(4 * s, 0), at((w - 4) * s, -h), at(w * s, 0), at((w - 4) * s, h)], 3)
        p.stroke(darken(cloth, 0.14), [at(10 * s, 0), at((w - 8) * s, 0)], 2.6, 1.0)
    p.ellipse(OUT, c, w * 0.27 + TRIM, h * 0.72 + TRIM, angle=tilt)
    p.ellipse(lighten(cloth, 0.2), c, w * 0.27, h * 0.72, angle=tilt)


# ---- on the head

def _party_hat(p):
    """Draw the party hat: blue with spots, and a pompom on top.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x = CAT_CX
    rim = qbezier((x - 29, 37), (x, 52), (x + 29, 37), n=8)
    _shape(p, (92, 154, 246), [(x + 4, -32)] + rim[::-1], 3)
    for dx, y, r, color in ((1, -4, 4.2, (255, 222, 90)), (-10, 14, 4.6, (255, 150, 190)),
                            (12, 13, 4.2, WHITE), (2, 28, 4.8, (255, 222, 90)),
                            (-17, 30, 3.6, WHITE), (19, 29, 3.8, (255, 150, 190))):
        p.circle(color, (x + dx, y), r)
    _cord(p, (255, 150, 190), rim, 8)
    _ball(p, (255, 222, 90), (x + 4, -34), 8)


def _bow(p):
    """Draw the pink bow, worn beside one ear.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    _bow_shape(p, (CAT_CX + 35, 40), -24, 26, 12.5, (255, 120, 168))


def _top_hat(p):
    """Draw the top hat, with a red band.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x = CAT_CX
    felt, shine = (64, 62, 92), (104, 104, 142)
    _shape(p, felt, [(x - 25, -26), (x + 25, -26), (x + 22, 33), (x - 22, 33)], 2.5)
    p.stroke(shine, [(x - 16, -17), (x - 15, 10)], 5)
    p.poly((232, 72, 72), [(x - 25.2, 18), (x + 25.2, 18), (x + 24.6, 31), (x - 24.6, 31)])
    p.ellipse(OUT, (x, 36), 44 + TRIM, 8 + TRIM)
    p.ellipse(felt, (x, 36), 44, 8)
    p.ellipse(shine, (x - 20, 33.5), 14, 2.2, angle=-4)


def _crown(p):
    """Draw the golden crown, with its jewels.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x = CAT_CX
    rim = qbezier((x - 30, 36), (x, 50), (x + 30, 36), n=8)
    _shape(p, GOLD, rim + [(x + 35, 6), (x + 17, 20), (x, -4), (x - 17, 20), (x - 35, 6)], 2.5)
    p.stroke((236, 160, 30), [(px, py - 3.5) for px, py in rim], 6)
    for dx, y in ((-35, 4), (0, -6), (35, 4)):
        _ball(p, (255, 238, 160), (x + dx, y), 4.2)
    for dx, y, r, color in ((0, 27, 5.4, (232, 72, 72)), (-18, 28, 3.8, (78, 160, 246)),
                            (18, 28, 3.8, (78, 160, 246))):
        p.circle(OUT, (x + dx, y), r + 1.6)
        p.circle(color, (x + dx, y), r)
        p.circle(WHITE, (x + dx - r * 0.3, y - r * 0.3), r * 0.28)


# ---- on the nose (the eyes are 27 either side of the middle, at 91 down)

def _frames(p, color):
    """Draw what all glasses share.

    That is a bridge over the nose, and an arm to each ear.

    Args:
        p: The Pen to draw with (see gfx.py).
        color: The colour of the frames.
    """
    x = CAT_CX
    for s in (-1, 1):
        _cord(p, color, [(x + 43 * s, 86), (x + 63 * s, 80)], 3.2, 1.5)
    _cord(p, color, qbezier((x - 11, 87), (x, 82), (x + 11, 87), n=6), 3.2, 1.5)


def _lens(p, glass, rim, edge):
    """Draw a see-through lens with a rim round it.

    Args:
        p: The Pen to draw with (see gfx.py).
        glass: The colour of the glass. Its fourth number says how see-through
            it is.
        rim: The colour of the rim.
        edge: The outline of the lens: points in order, each as (x, y).
    """
    p.poly(glass, edge)
    _cord(p, rim, edge + edge[:1], 3.4, 1.5)


def _round_glasses(p):
    """Draw the round red glasses.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    rim = (232, 72, 72)
    _frames(p, rim)
    for s in (-1, 1):
        cx = CAT_CX + 27 * s
        _lens(p, (226, 244, 255, 84), rim, arc_points(cx, 91, 17, 0, 360, n=36)[:-1])
        p.stroke((255, 255, 255, 210), arc_points(cx, 91, 11.5, 200, 252, n=6), 2.6)


def _sunglasses(p):
    """Draw the sunglasses.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    dark = (46, 50, 84)
    _frames(p, dark)
    for s in (-1, 1):
        cx = CAT_CX + 27 * s
        _shape(p, dark, [(cx - 17, 79), (cx + 17, 79), (cx + 14, 100), (cx - 14, 100)], 5)
        p.stroke((255, 255, 255, 120), [(cx - 9, 81), (cx - 14, 93)], 4)
        p.stroke((255, 255, 255, 120), [(cx - 1, 80), (cx - 4, 87)], 2.6)


def _heart_glasses(p):
    """Draw the pink glasses with heart-shaped lenses.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    rim = (238, 70, 130)
    _frames(p, rim)
    for s in (-1, 1):
        cx, edge = CAT_CX + 27 * s, []
        for i in range(40):
            t = math.tau * i / 40
            edge.append((cx + 17 * math.sin(t) ** 3, 88.5 - 1.06 * (
                13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))))
        _lens(p, (255, 120, 168, 140), rim, edge)


def _star_glasses(p):
    """Draw the golden glasses with star-shaped lenses.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    rim = (240, 150, 30)
    _frames(p, rim)
    for s in (-1, 1):
        cx = CAT_CX + 27 * s
        _lens(p, (255, 226, 92), rim, star_points(cx, 92, 20, 10.5))
        p.ellipse((255, 250, 205), (cx - 4, 88), 2.2, 4, angle=35)


# ---- round the neck (these all hide the bell)

def _neck_band(rx, cy, ry, n=12):
    """Find the outline of something wrapped round the neck.

    Its top edge runs along the chin, and its bottom edge is part of an oval a
    little lower.

    Args:
        rx: Half the width of that oval.
        cy: The middle of that oval, down.
        ry: Half the height of that oval.
        n: How many steps to split each edge into.

    Returns:
        The top edge and the bottom edge: two rows of points, each from left to
        right.
    """
    return _oval(*CHIN, 138, 42, n), _oval(CAT_CX, cy, rx, ry, 165, 15, n)


def _bow_tie(p):
    """Draw the purple bow tie.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    _bow_shape(p, (CAT_CX, 156), 0, 33, 14, (150, 110, 240))


def _scarf(p):
    """Draw the green and cream striped scarf, with one end hanging down.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x = CAT_CX
    wool, stripe = (64, 172, 120), (255, 244, 214)
    end = [(x + 12, 160), (x + 33, 156), (x + 39, 189), (x + 20, 193)]   # the end that hangs down
    for t in (0.2, 0.5, 0.8):
        tassel = _between(end[3], end[2], t)
        _cord(p, stripe, [tassel, (tassel[0] + 1, tassel[1] + 7)], 2.6, 1.6)
    _shape(p, wool, end, 2.5)
    p.poly(stripe, [_between(end[0], end[3], 0.52), _between(end[1], end[2], 0.52),
                    _between(end[1], end[2], 0.8), _between(end[0], end[3], 0.8)])
    top, low = _neck_band(50, 139, 28)
    _shape(p, wool, top + low[::-1], 2)
    for i in range(1, 12, 2):
        p.poly(stripe, [top[i], top[i + 1], low[i + 1], low[i]])


def _blossom(p, x, y, s, color, turn):
    """Draw a flower with five round petals and a golden middle.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        s: How big to draw it: 1 is its usual size.
        color: The colour of the petals.
        turn: How far round it is turned, in degrees.
    """
    petals = [(x + 5 * s * math.cos(math.radians(turn + i * 72)),
               y + 5 * s * math.sin(math.radians(turn + i * 72))) for i in range(5)]
    for c in petals:
        p.circle(OUT, c, 4.4 * s + 1.6)
    for c in petals:
        p.circle(color, c, 4.4 * s)
    p.circle(GOLD, (x, y), 3.3 * s)


def _garland(p):
    """Draw the flower garland, with a big flower in the middle.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x = CAT_CX
    _cord(p, (98, 186, 96), _oval(x, 128, 47, 23, 164, 16, n=16), 6)
    spots = _oval(x, 128, 47, 23, 160, 20, n=6)
    colors = ((255, 150, 190), (255, 232, 120), (190, 160, 255), WHITE,
              (255, 170, 110), (255, 232, 120), (255, 150, 190))
    for i in (0, 6, 1, 5, 2, 4):
        _blossom(p, *spots[i], 1.0, colors[i], -90 + i * 17)
    _blossom(p, x, spots[3][1] + 2, 1.45, colors[3], -90)   # a big one in the middle


def _medal(p):
    """Draw the gold medal on its blue ribbon.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x = CAT_CX
    _shape(p, (70, 130, 236), [(x - 19, 144), (x + 19, 144), (x, 171)], 2)
    for s in (-1, 1):
        p.stroke(WHITE, [(x + 9 * s, 145), (x, 163)], 3.2)
    _ball(p, GOLD, (x, 178), 12.5)
    p.stroke((236, 160, 30), arc_points(x, 178, 9.4, 0, 360, n=30), 1.8)
    p.poly((255, 248, 214), star_points(x, 178.6, 6.6, 3), round=0.5)


# ---- on the back (drawn behind the cat, so only the edges show)

def _balloon(p):
    """Draw the red balloon, on a string held behind the cat.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x, red = CAT_CX, (240, 84, 96)
    c = (x + 100, 14)
    p.stroke(OUT, bezier((c[0], c[1] + 34), (x + 102, 96), (x + 84, 128), (x + 30, 158), n=20), 2.2)
    _shape(p, red, [(c[0], c[1] + 30), (c[0] - 5, c[1] + 37), (c[0] + 5, c[1] + 37)], 1)
    p.ellipse(OUT, c, 25 + TRIM, 30 + TRIM)
    p.ellipse(red, c, 25, 30)
    p.ellipse((255, 196, 200), (c[0] - 10, c[1] - 12), 5, 9.5, angle=30)


def _cape_cloth(p, color):
    """Draw the cloth that the cape and the cloak are both made from.

    Args:
        p: The Pen to draw with (see gfx.py).
        color: Its colour.
    """
    x = CAT_CX
    half = [(36, 132), (60, 150), (76, 178), (86, 203), (64, 208), (42, 204), (21, 208), (0, 204)]
    _shape(p, color, [(x + dx, y) for dx, y in half] + [(x - dx, y) for dx, y in half[-2::-1]], 3)
    for s in (-1, 1):
        p.stroke(darken(color, 0.16), [(x + 52 * s, 152), (x + 70 * s, 201)], 2.6, 1.2)


def _cape(p):
    """Draw the red cape.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    _cape_cloth(p, (232, 64, 78))


def _wings(p):
    """Draw the fairy wings.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x = CAT_CX
    top, low = (255, 150, 200), (186, 150, 255)
    for line in (TRIM, 0):
        for s in (-1, 1):
            p.ellipse(low if not line else OUT, (x + 58 * s, 180), 27 + line, 19 + line, angle=s * 24)
            p.ellipse(top if not line else OUT, (x + 70 * s, 130), 46 + line, 28 + line, angle=-s * 30)
    for s in (-1, 1):
        p.circle(WHITE, (x + 88 * s, 118), 5.5)
        p.circle(lighten(top, 0.5), (x + 76 * s, 132), 3.6)
        p.circle(WHITE, (x + 68 * s, 186), 3.6)


def _cloak_back(p):
    """Draw the part of the royal cloak that goes behind the cat.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x = CAT_CX
    _cape_cloth(p, (140, 92, 216))
    for s in (-1, 1):   # a fur edge down each side
        edge = [(x + 59 * s, 150), (x + 76 * s, 178), (x + 86 * s, 203)]
        _cord(p, FUR, edge, 8)
        for a, b in zip(edge, edge[1:]):
            for t in (0.3, 0.75):
                p.ellipse(OUT, _between(a, b, t), 1.5, 2.8, angle=-s * 25)


def _cloak_front(p):
    """Draw the royal cloak's fur collar, which goes in front of the cat.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x = CAT_CX
    top, low = _neck_band(52, 136, 25)
    _shape(p, FUR, top + low[::-1], 2)
    for i in (1, 3, 5, 7, 9, 11):
        p.ellipse(OUT, _between(top[i], low[i], 0.5), 1.6, 3.2, angle=(6 - i) * 7)
    _ball(p, GOLD, (x, 158), 8.5)
    p.circle((255, 238, 160), (x - 2.8, 155.2), 2.6)


_CLOTHES = {   # name: (the part behind the cat, the part in front), with None for no such part
    "party_hat": (None, _party_hat), "bow": (None, _bow), "top_hat": (None, _top_hat),
    "crown": (None, _crown),
    "round_glasses": (None, _round_glasses), "sunglasses": (None, _sunglasses),
    "heart_glasses": (None, _heart_glasses), "star_glasses": (None, _star_glasses),
    "bow_tie": (None, _bow_tie), "scarf": (None, _scarf), "garland": (None, _garland),
    "medal": (None, _medal),
    "balloon": (_balloon, None), "cape": (_cape, None), "wings": (_wings, None),
    "cloak": (_cloak_back, _cloak_front),
}


@lru_cache(maxsize=None)
def _clothing_box(name, front):
    """Find the room one part of a piece of clothing takes up.

    It is found by drawing it on a big sheet and seeing where the paint went, so
    nothing is ever cut off.

    Args:
        name: The name of the clothes (see _CLOTHES).
        front: Which part: 0 is behind the cat, and 1 is in front.

    Returns:
        The room it takes up on the cat's grid, as (x, y, width, height).
    """
    x0, y0 = -70, -90
    p = Pen(370, 340, origin=(x0, y0), ss=1)
    _CLOTHES[name][front](p)
    box = p.surf.get_bounding_rect()
    return (box.x + x0 - 2, box.y + y0 - 2, box.w + 4, box.h + 4)


@lru_cache(maxsize=None)
def clothing(name, front, scale, flip=False):
    """Make a picture of one part of some clothes, kept for reuse.

    Args:
        name: The name of the clothes (see _CLOTHES).
        front: Which part: 0 is behind the cat, and 1 is in front.
        scale: How many times bigger to make it.
        flip: True to turn it round, left to right.

    Returns:
        The picture.
    """
    x, y, w, h = _clothing_box(name, front)
    p = Pen(w, h, scale=scale, origin=(x, y), edge=OUT)
    _CLOTHES[name][front](p)
    img = p.finish()
    return pygame.transform.flip(img, True, False) if flip else img


@lru_cache(maxsize=None)
def clothing_icon(name, w, h):
    """Make a picture of a whole piece of clothing, for the shop.

    Args:
        name: The name of the clothes (see _CLOTHES).
        w: How wide it can be, in pixels.
        h: How high it can be, in pixels.

    Returns:
        The picture, as big as will fit.
    """
    boxes = [_clothing_box(name, part) for part in (0, 1) if _CLOTHES[name][part]]
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[0] + b[2] for b in boxes), max(b[1] + b[3] for b in boxes)
    if name == "balloon":   # most of the string is left out, or the balloon would be tiny
        x0, y1 = 172, 96
    p = Pen(x1 - x0, y1 - y0, scale=min(w / (x1 - x0), h / (y1 - y0), 1.3), origin=(x0, y0), edge=OUT)
    for painter in _CLOTHES[name]:
        if painter:
            painter(p)
    return p.finish()


# ================================================================ icons

def _butterfly(p):
    """Draw a butterfly, on the 48 x 48 grid that all the icons share.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    top, low = (255, 132, 188), (176, 136, 255)
    for outline in (True, False):
        e = 1.7 if outline else 0
        for s in (-1, 1):
            p.ellipse(OUT if outline else top, (24 + s * 10.5, 17.5), 9.5 + e, 9 + e, angle=s * 20)
            p.ellipse(OUT if outline else low, (24 + s * 8.5, 31), 7 + e, 6.5 + e, angle=-s * 15)
    for s in (-1, 1):
        p.circle(WHITE, (24 + s * 11.5, 16.5), 2.6)
        p.stroke(OUT, qbezier((24 + s, 17), (24 + s * 4, 9), (24 + s * 8, 7)), 1.4)
        p.circle(OUT, (24 + s * 8, 7), 1.4)
    p.stroke(OUT, [(24, 16), (24, 35)], 5)


def _acorn(p):
    """Draw an acorn.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    nut, cap = (224, 170, 98), (150, 98, 54)
    tip = [(19, 39.5), (29, 39.5), (24, 45.5)]
    p.poly(OUT, tip, round=1.7)
    p.ellipse(OUT, (24, 29), 12.7, 14.7)
    p.poly(nut, tip)
    p.ellipse(nut, (24, 29), 11, 13)
    p.ellipse((244, 204, 140), (18.5, 30.5), 2.3, 5.5, angle=10)
    p.stroke(OUT, [(24, 13), (25.5, 5.5)], 4.4)
    p.ellipse(OUT, (24, 19.5), 15.7, 9.2)
    p.ellipse(cap, (24, 19.5), 14, 7.5)
    p.stroke(darken(cap, 0.25), qbezier((13, 21), (24, 26), (35, 21)), 1.5)


def _fish(p):
    """Draw an orange fish.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    body, fin = (255, 152, 66), (238, 108, 40)
    tail = [(13, 24), (3.5, 13.5), (3.5, 34.5)]
    top = [(20, 15), (32, 14.5), (25, 7.5)]
    p.poly(OUT, tail, round=2.8)
    p.poly(OUT, top, round=2.6)
    p.ellipse(OUT, (27, 24), 17.7, 12.7)
    p.poly(fin, tail, round=1.1)
    p.poly(fin, top, round=0.9)
    p.ellipse(body, (27, 24), 16, 11)
    p.ellipse((255, 204, 128), (27, 28.6), 11, 4.8)
    p.stroke(fin, qbezier((21, 17.5), (24.5, 24), (21, 30.5)), 1.7)
    p.circle(WHITE, (35.4, 21), 3.7)
    p.circle(OUT, (36.2, 21.3), 2)
    p.stroke(OUT, qbezier((37.5, 27.2), (39.6, 29.6), (42, 27.6)), 1.2)


def _snowman(p):
    """Draw a little snowman, with a hat and a scarf.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    edge = (86, 108, 150)
    p.circle(edge, (24, 34), 13.5)
    p.circle(edge, (24, 17.5), 10.1)
    p.circle(WHITE, (24, 34), 12)
    p.circle(WHITE, (24, 17.5), 8.6)
    p.ellipse((222, 234, 248), (27, 38), 7, 5.5)
    p.stroke((230, 72, 72), [(16.6, 25.2), (31.4, 25.2)], 4.4)
    p.stroke((230, 72, 72), [(29.6, 25.5), (31.2, 32)], 3.8)
    p.rrect(OUT, (17.6, 2.6, 12.8, 9), 1.6)
    p.stroke(OUT, [(13.6, 11.4), (34.4, 11.4)], 3)
    p.circle(OUT, (20.8, 16.4), 1.5)
    p.circle(OUT, (27.2, 16.4), 1.5)
    p.poly((255, 140, 50), [(24, 18.6), (31.6, 20.3), (24, 21.8)], round=0.5)
    p.circle(OUT, (24, 31), 1.5)
    p.circle(OUT, (24, 37), 1.5)


def _star(p, fill=(255, 212, 59), edge=(212, 136, 20), shine=(255, 242, 170)):
    """Draw a star.

    Args:
        p: The Pen to draw with (see gfx.py).
        fill: The colour of the star.
        edge: The colour of its outline.
        shine: The colour of the spot of light on it.
    """
    pts = star_points(24, 25.5, 18.5, 9)
    p.poly(edge, pts, round=3.4)
    p.poly(fill, pts, round=1.2)
    p.ellipse(shine, (18.6, 20), 2.6, 4.6, angle=35)


def _star_gray(p):
    """Draw a grey star, for something that is not to be had yet.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    _star(p, (226, 230, 238), (176, 184, 200), (242, 244, 250))


def _paw(p, color):
    """Draw a paw print.

    Args:
        p: The Pen to draw with (see gfx.py).
        color: Its colour.
    """
    p.ellipse(color, (24, 31.5), 12, 10)
    for x, y, tilt in ((9.5, 20.5, -25), (18.5, 11.5, -8), (29.5, 11.5, 8), (38.5, 20.5, 25)):
        p.ellipse(color, (x, y), 4.8, 6.3, angle=tilt)


def _bulb(p):
    """Draw a light bulb, for the Hint button.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    glass = (255, 222, 90)
    p.circle(OUT, (24, 19), 14.6)
    p.rrect(OUT, (17.4, 27, 13.2, 15.6), 3.4)
    p.circle(glass, (24, 19), 12.8)
    p.rrect(glass, (19.2, 26, 9.6, 6.4), 0)
    p.rrect((172, 178, 192), (19.2, 32.4, 9.6, 8.4), 2)
    p.stroke(OUT, [(19.6, 35.6), (28.4, 35.6)], 1.2)
    p.ellipse((255, 248, 196), (19.2, 14.4), 3, 5, angle=35)


def _speaker(p, on):
    """Draw a loudspeaker, for the sound button.

    Args:
        p: The Pen to draw with (see gfx.py).
        on: True to show it making a sound, or False for a cross beside it.
    """
    p.poly(WHITE, [(8, 19.5), (16, 19.5), (26, 10.5), (26, 37.5), (16, 28.5), (8, 28.5)], round=1.5)
    if on:
        p.stroke(WHITE, arc_points(26, 24, 8.5, -48, 48), 3.2)
        p.stroke(WHITE, arc_points(26, 24, 15, -48, 48), 3.2)
    else:
        p.stroke(WHITE, [(32.5, 18.5), (42.5, 29.5)], 3.6)
        p.stroke(WHITE, [(42.5, 18.5), (32.5, 29.5)], 3.6)


def _sparkle(p):
    """Draw a twinkle with four points.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    p.poly((255, 250, 205), star_points(24, 24, 21, 5.5, n=4), round=1)


def _heart(p):
    """Draw a pink heart.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    c = (255, 110, 150)
    p.circle(c, (15.5, 18), 10.5)
    p.circle(c, (32.5, 18), 10.5)
    p.poly(c, [(6.8, 24), (41.2, 24), (24, 42)], round=1.5)
    p.ellipse((255, 180, 200), (12.5, 14.5), 2.6, 4.4, angle=35)


def _cross(p):
    """Draw a red cross.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    for color, w in ((WHITE, 11), ((236, 76, 76), 6.4)):
        p.stroke(color, [(11, 11), (37, 37)], w)
        p.stroke(color, [(37, 11), (11, 37)], w)


def _tick(p):
    """Draw a green tick.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    for color, w in ((WHITE, 12), ((58, 176, 98), 7)):
        p.stroke(color, [(10, 25), (20, 35), (38, 13)], w)


def _rub_out(p):
    """Draw an arrow pointing back: the key that rubs out a letter.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    p.stroke(WHITE, [(38, 24), (12, 24)], 5.5)
    p.stroke(WHITE, [(22, 13), (11, 24), (22, 35)], 5.5)


def _treehouse_icon(p):
    """Draw a little house up a tree: the way in to the cats' treehouse.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    leaves, light, bark, wood, roof = (110, 196, 98), (156, 222, 128), (150, 104, 66), (240, 196, 132), (226, 92, 72)
    for c, r in (((13, 15), 10.5), ((35, 15), 10.5), ((24, 9), 11.5)):
        p.circle(OUT, c, r + 1.8)
    for c, r in (((13, 15), 10.5), ((35, 15), 10.5), ((24, 9), 11.5)):
        p.circle(leaves, c, r)
    p.circle(light, (20, 6), 4)
    p.circle(light, (31, 11), 3)
    trunk = [(19.5, 46), (21.5, 34), (26.5, 34), (28.5, 46)]
    p.poly(OUT, trunk, round=1.8)
    p.poly(bark, trunk)
    p.rrect(OUT, (9.2, 32.4, 29.6, 4.4), 1.5)         # the floor it stands on
    p.rrect(OUT, (12.2, 21.2, 23.6, 13.6), 1.5)
    p.rrect(wood, (14, 23, 20, 10), 0.5)
    p.rrect((96, 62, 44), (21.6, 25.6, 4.8, 7.4), 1)   # the door
    p.rrect(wood, (11, 33.6, 26, 2), 0.5)
    p.poly(OUT, [(9, 24), (24, 13), (39, 24)], round=2.6)
    p.poly(roof, [(9, 24), (24, 13), (39, 24)], round=1)


def _map(p):
    """Draw a treasure map.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    paper = (250, 232, 188)
    p.rrect(OUT, (4.4, 8.4, 39.2, 31.2), 4.6)
    p.rrect(paper, (6, 10, 36, 28), 3)
    for x in (18, 30):
        p.stroke((226, 200, 150), [(x, 11), (x, 37)], 1.6)
    trail = qbezier((11, 31), (19, 18), (27, 28), n=6) + qbezier((27, 28), (31, 32), (34, 22), n=4)[1:]
    for x, y in trail[::2]:
        p.circle((170, 120, 70), (x, y), 1.2)
    p.stroke((232, 72, 72), [(32, 15), (38, 21)], 2.2)
    p.stroke((232, 72, 72), [(38, 15), (32, 21)], 2.2)


_ICONS = {
    "butterfly": (_butterfly, OUT),
    "acorn": (_acorn, OUT),
    "fish": (_fish, OUT),
    "snowman": (_snowman, (86, 108, 150)),
    "star": (_star, (212, 136, 20)),
    "star_gray": (_star_gray, (176, 184, 200)),
    "paw_on": (lambda p: _paw(p, (255, 150, 60)), (255, 150, 60)),
    "paw_off": (lambda p: _paw(p, (214, 220, 232)), (214, 220, 232)),
    "paw_white": (lambda p: _paw(p, WHITE), WHITE),
    "bulb": (_bulb, OUT),
    "sound_on": (lambda p: _speaker(p, True), WHITE),
    "sound_off": (lambda p: _speaker(p, False), WHITE),
    "sparkle": (_sparkle, (255, 250, 205)),
    "heart": (_heart, (255, 110, 150)),
    "cross": (_cross, WHITE),
    "tick": (_tick, WHITE),
    "rub_out": (_rub_out, WHITE),
    "map": (_map, OUT),
    "treehouse": (_treehouse_icon, OUT),
}


@lru_cache(maxsize=None)
def icon(name, size, flip=False):
    """Make a small square picture, kept for reuse.

    Args:
        name: Which picture (see _ICONS).
        size: How big it is across, in pixels.
        flip: True to turn it round, left to right.

    Returns:
        The picture.
    """
    painter, edge = _ICONS[name]
    p = Pen(48, 48, scale=size / 48, edge=edge)
    painter(p)
    img = p.finish()
    return pygame.transform.flip(img, True, False) if flip else img


@lru_cache(maxsize=None)
def yarn_ball(size):
    """Make a picture of the treasure: a golden ball of yarn.

    Args:
        size: How big it is across, in pixels.

    Returns:
        The picture.
    """
    fill, dark, light = (255, 202, 62), (224, 148, 24), (255, 234, 150)
    p = Pen(100, 100, scale=size / 100, edge=OUT)
    c, r = (46, 54), 35
    thread = bezier((70, 82), (90, 96), (99, 76), (88, 66), n=16)
    p.stroke(OUT, thread, 10)
    p.circle(OUT, c, r + 2.8)
    p.stroke(fill, thread, 4.6)
    p.circle(fill, c, r)

    def rim(angle, inset=3):
        """Find a spot just inside the edge of the ball.

        Args:
            angle: Which way it is from the middle, in degrees: 0 is right, 90
                is down.
            inset: How far in from the edge it is.

        Returns:
            The spot, as (x, y).
        """
        a = math.radians(angle)
        return (c[0] + (r - inset) * math.cos(a), c[1] + (r - inset) * math.sin(a))

    for a0, a1, bend in ((200, 340, (0, -40)), (180, 0, (0, -12)), (160, 20, (0, 14)),
                         (250, 110, (-26, 0)), (270, 90, (-2, 0)), (290, 70, (22, 0))):
        mid = (c[0] + bend[0], c[1] + bend[1])
        p.stroke(dark, qbezier(rim(a0), mid, rim(a1), n=18), 2.6)
    p.ellipse(light, (32, 37), 5, 9, angle=38)
    return p.finish()


@lru_cache(maxsize=None)
def flag(color):
    """Make a picture of the flag that marks the end of a land.

    Args:
        color: The colour of the flag.

    Returns:
        The picture.
    """
    p = Pen(80, 140, edge=OUT)
    pole = [(16, 132), (16, 14)]
    cloth = [(21, 18), (66, 34), (21, 52)]
    p.stroke(OUT, pole, 7 + 5)
    p.poly(OUT, cloth, round=2 + 2.6)
    p.stroke((176, 124, 76), pole, 7)
    p.poly(color, cloth, round=2)
    p.poly(lighten(color, 0.3), [(22, 21), (40, 27.5), (22, 30)], round=1)
    p.circle(OUT, (16, 10), 7 + 2.6)
    p.circle((255, 206, 64), (16, 10), 7)
    return p.finish()


_STONE_COLORS = {
    "meadow": ((204, 196, 184), (150, 140, 130)),
    "woods": ((186, 172, 150), (130, 114, 96)),
    "river": ((196, 204, 212), (130, 142, 160)),
    "mountain": ((236, 242, 250), (150, 166, 194)),
    "night": ((160, 170, 222), (92, 100, 160)),
}
STONE_ANCHOR = (75, 25)  # the middle of a stone's top, inside its picture


@lru_cache(maxsize=None)
def stone(key):
    """Make a picture of a stepping stone, in a land's own colours.

    Args:
        key: The key of the land (see LANDS in config.py).

    Returns:
        The picture. STONE_ANCHOR says where the middle of the stone's top is in
        it.
    """
    top, side = _STONE_COLORS[key]
    edge = darken(side, 0.42)
    p = Pen(150, 62, edge=edge)
    p.ellipse(edge, (75, 34), 70, 22.5)
    p.ellipse(edge, (75, 25), 70, 22.5)
    p.ellipse(side, (75, 34), 67, 19.5)
    p.ellipse(top, (75, 25), 67, 19.5)
    p.ellipse(lighten(top, 0.4), (58, 20), 27, 6.5, angle=-3)
    return p.finish()


@lru_cache(maxsize=None)
def shadow(w):
    """Make the soft shadow that something casts on the ground.

    Args:
        w: How wide it is, in pixels.

    Returns:
        The picture.
    """
    p = Pen(w, max(6, round(w * 0.28)), edge=(0, 0, 0), ss=2)
    p.ellipse((0, 0, 0, 58), (w / 2, w * 0.14), w / 2 - 1, w * 0.14 - 1)
    return p.finish()


@lru_cache(maxsize=None)
def glow(size, color):
    """Make a soft blob of light.

    Args:
        size: How big it is across, in pixels.
        color: The colour of the light.

    Returns:
        The picture.
    """
    steps = max(14, size // 9)                          # many faint rings, so no banding
    alpha = round(255 * (1 - 0.4 ** (1 / steps)))
    p = Pen(size, size, edge=color, ss=1)
    for i in range(steps):
        p.circle((*color, alpha), (size / 2, size / 2), (size / 2 - 1) * (1 - i / steps))
    return p.finish()


CONFETTI_COLORS = tuple(BEAD_COLORS[n] for n in range(1, 11))   # the ten bead colours


@lru_cache(maxsize=None)
def confetti(i):
    """Make one piece of confetti.

    Args:
        i: Which piece. Each one takes the next of the colours, round and round.

    Returns:
        The picture.
    """
    color = CONFETTI_COLORS[i % len(CONFETTI_COLORS)]
    p = Pen(16, 12, edge=color)
    p.rrect(color, (1, 1, 14, 10), 2.5)
    return p.finish()


BLOCK = 8   # how big a bead is; a ten bar is ten of them, standing ten beads tall
WIRE = (150, 140, 128)   # the wire the beads are threaded on


def _bead(p, color, c, r, metal=False, gone=False):
    """Draw one round bead: a dark rim, a shaded body, and a spot of light.

    Args:
        p: The Pen to draw with (see gfx.py).
        color: Its colour.
        c: Its middle, as (x, y).
        r: How far it is from the middle to the edge.
        metal: True for a golden bead, which shines more.
        gone: True for a bead that was taken away: it is pale, but keeps a rim.
    """
    rim = darken(color, 0.38)
    shade = darken(color, 0.22 if metal else 0.12)
    shine = lighten(color, 0.8 if metal else 0.6)
    if gone:
        color, shade, shine = (lighten(k, 0.72) for k in (color, shade, shine))
        rim = lighten(rim, 0.55)
    x, y = c
    for paint, spot, size in ((rim, c, 1), (shade, c, 0.84), (color, (x - r * 0.1, y - r * 0.12), 0.66),
                              (shine, (x - r * 0.3, y - r * 0.34), 0.26)):
        p.ellipse(paint, spot, r * size, r * size)    # (an ellipse is smoother than a circle, this small)


@lru_cache(maxsize=None)
def beads(piece, gone=False, bead=BLOCK):
    """Make a picture of Montessori beads, for numbers too big for pictures.

    The bars stand upright, threaded on a wire that pokes out a little at each
    end.

    Args:
        piece: What the beads are worth. 100 is a golden hundred square (ten
            golden ten bars side by side), 10 a golden ten bar, and 1 to 9 a bar
            of that many beads in the number's own colour (a 3-bar is pink, a
            7-bar is white).
        gone: True for the pale ghost of beads that have been taken away.
        bead: How many pixels across each bead is.

    Returns:
        The picture.
    """
    cols, rows = (10, 10) if piece == 100 else (1, piece)
    color = BEAD_COLORS[min(piece, 10)]
    end = bead / 4                                     # how far the wire pokes out
    w, h = cols * bead + 1, rows * bead + 1 + 2 * end
    p = Pen(w, h, edge=darken(color, 0.38), ss=4)
    wire = lighten(WIRE, 0.6) if gone else WIRE
    r = bead * 0.49
    for col in range(cols):
        x = 0.5 + bead / 2 + col * bead
        p.stroke(wire, [(x, end * 0.3), (x, h - end * 0.3)], max(0.8, bead * 0.12))
        for row in range(rows):
            _bead(p, color, (x, 0.5 + end + bead / 2 + row * bead), r, metal=piece >= 10, gone=gone)
    return p.finish()


@lru_cache(maxsize=None)
def bead_icon(piece):
    """Make the picture on a counting button.

    It is on a little pale plate, so it shows up on a button of its own colour.

    Args:
        piece: What the button adds: 1 is a single red bead, 10 a golden ten
            bar, and 100 a golden hundred square.

    Returns:
        The picture.
    """
    bead, pad = {1: (24, 5), 10: (4.6, 4), 100: (3.8, 4)}[piece]
    img = beads(piece, bead=bead)
    w, h = img.get_width() + 2 * pad, img.get_height() + 2 * pad
    if piece == 10:
        w += 6                                         # a bar alone looks lost on a narrow plate
    p = Pen(w, h, edge=(255, 250, 238), ss=2)
    p.rrect((255, 250, 238), (0, 0, w, h), 8)
    plate = p.finish()
    plate.blit(img, img.get_rect(center=(w // 2, h // 2)))
    return plate


@lru_cache(maxsize=None)
def dot(color, r):
    """Make a plain round dot.

    Args:
        color: Its colour.
        r: How far it is from the middle to the edge, in pixels.

    Returns:
        The picture.
    """
    p = Pen(r * 2 + 2, r * 2 + 2, edge=color)
    p.circle(color, (r + 1, r + 1), r)
    return p.finish()


@lru_cache(maxsize=None)
def leaf(color):
    """Make a small leaf, to come falling down.

    Args:
        color: Its colour.

    Returns:
        The picture.
    """
    p = Pen(26, 18, edge=color)
    p.ellipse(color, (13, 9), 11, 6, angle=-18)
    p.stroke(darken(color, 0.25), [(4, 12), (22, 6)], 1.3)
    return p.finish()


# ============================================================== scenery

def _sun(p, x, y, r):
    """Draw a smiling sun.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        r: How far it is from the middle to the edge.
    """
    for rr, alpha in ((r * 2.1, 38), (r * 1.55, 66)):
        p.circle((255, 246, 184, alpha), (x, y), rr)
    p.circle((255, 222, 89), (x, y), r)
    face = (216, 150, 40)
    for s in (-1, 1):
        ex = x + s * r * 0.4
        p.stroke(face, qbezier((ex - 7, y - 5), (ex, y - 13), (ex + 7, y - 5)), 3.4)
        p.ellipse((255, 160, 110, 150), (x + s * r * 0.62, y + 9), 8, 5)
    p.stroke(face, qbezier((x - 12, y + 9), (x, y + 22), (x + 12, y + 9)), 3.4)


def _cloud(p, x, y, s=1.0, color=WHITE):
    """Draw a puffy cloud.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        s: How big to draw it: 1 is its usual size.
        color: Its colour.
    """
    for dx, dy, r in ((-52, 8, 26), (-20, -8, 36), (22, -2, 32), (54, 10, 22)):
        p.circle(color, (x + dx * s, y + dy * s), r * s)
    p.rrect(color, (x - 64 * s, y + 4 * s, 130 * s, 30 * s), 15 * s)


def _tree(p, x, base, s=1.0, leaf_color=(92, 184, 100), trunk=(152, 106, 68)):
    """Draw a round, leafy tree.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        base: Where the ground is under it, down.
        s: How big to draw it: 1 is its usual size.
        leaf_color: The colour of its leaves.
        trunk: The colour of its trunk.
    """
    p.rrect(trunk, (x - 9 * s, base - 80 * s, 18 * s, 84 * s), 6 * s)
    for dx, dy, r in ((0, -128, 50), (-38, -100, 38), (38, -100, 38), (0, -92, 44)):
        p.circle(leaf_color, (x + dx * s, base + dy * s), r * s)
    for dx, dy, r in ((-14, -142, 22), (-44, -108, 14), (26, -112, 14)):
        p.circle(lighten(leaf_color, 0.2), (x + dx * s, base + dy * s), r * s)


def _flower(p, x, y, s, color):
    """Draw a flower on a stalk.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        s: How big to draw it: 1 is its usual size.
        color: The colour of the petals.
    """
    p.stroke((72, 152, 84), [(x, y), (x, y + 14 * s)], 2.8 * s)
    for i in range(5):
        a = math.radians(i * 72 - 90)
        p.circle(color, (x + math.cos(a) * 6.2 * s, y + math.sin(a) * 6.2 * s), 5 * s)
    p.circle((255, 216, 84), (x, y), 4 * s)


def _tuft(p, x, y, s, color):
    """Draw a little tuft of grass.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Where it grows from, down.
        s: How big to draw it: 1 is its usual size.
        color: Its colour.
    """
    for dx in (-6, 0, 6):
        p.stroke(color, [(x + dx * 0.4 * s, y), (x + dx * s, y - (13 - abs(dx) * 0.5) * s)], 3 * s, 1 * s)


def _mushroom(p, x, y, s, cap=(234, 82, 82)):
    """Draw a mushroom with white spots.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Where it grows from, down.
        s: How big to draw it: 1 is its usual size.
        cap: The colour of its cap.
    """
    p.rrect((252, 242, 224), (x - 7 * s, y - 20 * s, 14 * s, 22 * s), 6 * s)
    p.ellipse(cap, (x, y - 17 * s), 22 * s, 18 * s, arc=(180, 360))
    for dx, dy, r in ((-9, -25, 3.6), (4, -29, 4.2), (12, -22, 2.8)):
        p.circle(WHITE, (x + dx * s, y + dy * s), r * s)


def _pine(p, x, base, s, color=(58, 142, 112), snow=True):
    """Draw a pine tree.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        base: Where the ground is under it, down.
        s: How big to draw it: 1 is its usual size.
        color: Its colour.
        snow: True for snow on its branches.
    """
    p.rrect((132, 94, 62), (x - 7 * s, base - 24 * s, 14 * s, 28 * s), 3 * s)
    for half, top, bottom in ((30, -152, -94), (38, -118, -54), (46, -82, -16)):
        tier = [(x, base + top * s), (x + half * s, base + bottom * s), (x - half * s, base + bottom * s)]
        p.poly(color, tier, round=3 * s)
        if snow:
            f = 0.46
            mid = base + (top + (bottom - top) * f) * s
            p.poly(WHITE, [(x, base + top * s), (x + half * f * s, mid),
                           (x + half * f * 0.3 * s, mid - 5 * s), (x, mid + 3 * s),
                           (x - half * f * 0.35 * s, mid - 5 * s), (x - half * f * s, mid)], round=3 * s)


def _peak(p, x, base, w, h, color):
    """Draw a mountain with snow on the top.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        base: Where its foot is, down.
        w: How wide it is at the foot.
        h: How high it is.
        color: Its colour.
    """
    p.poly(color, [(x - w / 2, base), (x, base - h), (x + w / 2, base)], round=8)
    f = 0.3
    y = base - h + h * f
    half = w / 2 * f
    p.poly(WHITE, [(x, base - h), (x + half, y), (x + half * 0.45, y - h * 0.05),
                   (x + half * 0.1, y + h * 0.035), (x - half * 0.35, y - h * 0.045),
                   (x - half * 0.7, y + h * 0.02), (x - half, y)], round=8)


def _lily(p, x, y, s):
    """Draw a lily pad with a pink flower.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        s: How big to draw it: 1 is its usual size.
    """
    p.ellipse((66, 166, 96), (x, y), 27 * s, 10.5 * s)
    p.ellipse((98, 198, 118), (x - 3 * s, y - 1.5 * s), 19 * s, 6.5 * s)
    for tilt in (-28, 0, 28):
        p.ellipse((255, 168, 200), (x + (9 + tilt * 0.16) * s, y - 7 * s), 3.6 * s, 7 * s, angle=tilt)
    p.circle((255, 226, 112), (x + 9 * s, y - 3.5 * s), 2.6 * s)


def _reeds(p, x, y, s):
    """Draw a clump of reeds.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Where they grow from, down.
        s: How big to draw it: 1 is its usual size.
    """
    for dx, h in ((-10, 62), (2, 84), (13, 54)):
        top = (x + dx * s + dx * 0.25 * s, y - h * s)
        p.stroke((66, 150, 90), [(x + dx * s, y), top], 3.4 * s)
        p.stroke((132, 88, 56), [top, (top[0], top[1] - 15 * s)], 7.5 * s)


def _ground(p, color, top_y):
    """Draw a wide, gently curved hill filling the bottom of the picture.

    Args:
        p: The Pen to draw with (see gfx.py).
        color: Its colour.
        top_y: How far down the top of the hill is.
    """
    p.ellipse(color, (W / 2, top_y + 950), 1900, 950)


def _meadow(p):
    """Draw the Sunny Meadow.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    p.vgradient((108, 194, 255), (216, 243, 255), 0, 570)
    _sun(p, 1146, 122, 58)
    _cloud(p, 138, 128, 1.0)
    _cloud(p, 1150, 268, 0.66)
    _cloud(p, 96, 322, 0.55)
    p.ellipse((170, 226, 152), (250, 640), 580, 190)
    p.ellipse((152, 216, 138), (1050, 650), 620, 212)
    _tree(p, 92, 506, 1.0)
    _tree(p, 1196, 478, 0.9)
    _tree(p, 1088, 470, 0.55, leaf_color=(112, 198, 122))
    _ground(p, (126, 202, 106), 552)
    rng = random.Random(7)
    for _ in range(34):
        _tuft(p, rng.uniform(10, W - 10), rng.uniform(580, 712), rng.uniform(0.8, 1.2), (98, 180, 86))
    petals = ((255, 150, 190), (255, 240, 130), WHITE, (190, 160, 255), (255, 170, 110))
    for _ in range(28):
        _flower(p, rng.uniform(16, W - 16), rng.uniform(574, 700), rng.uniform(0.75, 1.15), rng.choice(petals))


def _woods(p):
    """Draw the Whispering Woods.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    p.vgradient((170, 224, 198), (228, 247, 216), 0, 570)
    rng = random.Random(11)
    for color, y, lo, hi in (((140, 202, 160), 420, 70, 100), ((110, 180, 132), 492, 56, 82)):
        for i in range(-1, 16):
            p.circle(color, (i * 90 + rng.uniform(-16, 16), y + rng.uniform(-18, 18)), rng.uniform(lo, hi))
        p.rrect(color, (0, y, W, 200))
    for x in (330, 560, 840):
        p.poly((255, 250, 205, 44), [(x, 0), (x + 96, 0), (x - 110, 610), (x - 270, 610)])
    bark = (146, 100, 66)
    for x, w in ((74, 70), (214, 34), (1204, 76), (1072, 30)):
        p.rrect(bark, (x - w / 2, -10, w, 600), 8)
        p.rrect(darken(bark, 0.14), (x + w * 0.16, -10, w * 0.34, 596), 6)
        p.poly(bark, [(x - w * 0.9, 592), (x - w / 2, 520), (x + w / 2, 520), (x + w * 0.9, 592)], round=4)
    p.ellipse((96, 62, 44), (72, 330), 13, 19)
    p.ellipse((96, 62, 44), (1206, 250), 14, 20)
    for x, y, r in ((-10, -10, 160), (130, 6, 118), (250, -14, 92), (1290, -10, 170), (1160, 4, 122), (1040, -18, 86)):
        p.circle((74, 156, 96), (x, y), r)
    for x, y, r in ((60, 30, 60), (190, 20, 44), (1230, 36, 64), (1110, 22, 44)):
        p.circle((96, 176, 110), (x, y), r)
    _ground(p, (106, 172, 96), 552)
    for _ in range(26):
        _tuft(p, rng.uniform(10, W - 10), rng.uniform(580, 712), rng.uniform(0.8, 1.2), (80, 148, 78))
    for x, y, s, cap in ((300, 612, 1.0, (234, 82, 82)), (346, 624, 0.7, (234, 82, 82)),
                         (964, 606, 0.9, (244, 150, 60)), (648, 712, 1.1, (234, 82, 82)),
                         (1150, 706, 0.9, (190, 120, 230)), (72, 704, 1.0, (244, 150, 60))):
        _mushroom(p, x, y, s, cap)


def _river(p):
    """Draw Sparkle River.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    p.vgradient((128, 204, 252), (220, 245, 255), 0, 520)
    _sun(p, 146, 118, 52)
    _cloud(p, 1120, 130, 0.95)
    _cloud(p, 1176, 300, 0.56)
    _cloud(p, 610, 200, 0.8)
    p.ellipse((156, 216, 146), (360, 610), 640, 176)
    p.ellipse((136, 204, 132), (1020, 620), 580, 196)
    _tree(p, 1190, 500, 0.8)
    _tree(p, 70, 512, 0.7, leaf_color=(112, 198, 122))
    p.rrect((120, 198, 112), (0, 522, W, 80))
    p.vgradient((104, 196, 244), (56, 146, 220), 578, H)
    p.stroke((235, 250, 255, 170), [(0, 579), (W, 579)], 5)
    rng = random.Random(5)
    for _ in range(54):
        x, y, w = rng.uniform(0, W), rng.uniform(596, 714), rng.uniform(26, 62)
        p.stroke((255, 255, 255, 96), qbezier((x, y), (x + w / 2, y - 7), (x + w, y)), 3)
    for sx, sy in STONES:
        p.ellipse((226, 244, 255, 120), (sx, sy + 13), 86, 26)
        p.ellipse((84, 176, 236), (sx, sy + 13), 80, 22)
    p.ellipse((114, 192, 106), (1340, 724), 226, 152)
    p.ellipse((114, 192, 106), (-90, 740), 150, 140)
    for x, y, s in ((300, 603, 0.9), (468, 712, 1.0), (808, 606, 0.8), (1024, 708, 1.0), (640, 600, 0.7)):
        _lily(p, x, y, s)
    _reeds(p, 24, 640, 1.0)
    _reeds(p, 1262, 606, 0.9)
    _reeds(p, 1150, 598, 0.7)


def _mountain(p):
    """Draw Snowy Mountain.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    p.vgradient((164, 204, 246), (238, 247, 255), 0, 640)
    _cloud(p, 150, 110, 0.9)
    _cloud(p, 1140, 96, 0.8)
    _peak(p, 640, 580, 600, 330, (182, 200, 230))
    _peak(p, 196, 590, 560, 400, (152, 174, 212))
    _peak(p, 1096, 590, 600, 440, (138, 162, 204))
    _ground(p, (246, 250, 255), 550)
    p.ellipse((228, 238, 252), (330, 760), 520, 110)
    p.ellipse((228, 238, 252), (1060, 790), 480, 110)
    for x, base, s in ((58, 596, 1.2), (176, 570, 0.78), (1232, 590, 1.15), (1110, 566, 0.7)):
        _pine(p, x, base, s)


def _night(p):
    """Draw Starry Hill, at night.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    p.vgradient((18, 22, 66), (98, 66, 144), 0, 570)
    rng = random.Random(3)
    for _ in range(130):
        p.circle((255, 250, 222), (rng.uniform(0, W), rng.uniform(0, 480)), rng.choice((1.1, 1.1, 1.5, 2.1)))
    for x, y, r in ((210, 96, 11), (80, 250, 8), (470, 44, 8), (900, 60, 10), (1010, 250, 8), (1236, 300, 9)):
        p.poly((255, 250, 205), star_points(x, y, r, r * 0.27, n=4), round=0.6)
    for rr, alpha in ((132, 26), (96, 44)):
        p.circle((255, 244, 200, alpha), (1140, 120), rr)
    p.circle((252, 242, 196), (1140, 120), 58)
    for dx, dy, r in ((-20, -14, 11), (18, 12, 15), (-8, 26, 7), (24, -24, 6)):
        p.circle((234, 222, 170), (1140 + dx, 120 + dy), r)
    p.ellipse((46, 50, 108), (250, 640), 580, 196)
    p.ellipse((38, 42, 94), (1050, 650), 620, 216)
    _pine(p, 84, 500, 0.9, color=(28, 54, 86), snow=False)
    _pine(p, 1180, 470, 0.8, color=(24, 48, 80), snow=False)
    _ground(p, (40, 84, 100), 552)
    for _ in range(30):
        _tuft(p, rng.uniform(10, W - 10), rng.uniform(580, 712), rng.uniform(0.8, 1.2), (30, 66, 84))
    for x, y, s in ((286, 612, 0.8), (980, 606, 0.7), (640, 712, 0.9), (60, 700, 0.8)):
        p.circle((150, 230, 255, 46), (x, y - 16 * s), 34 * s)
        _mushroom(p, x, y, s, cap=(120, 200, 250))


_BUNTING = ((255, 120, 168), (255, 206, 64), (84, 196, 108), (78, 160, 246), (158, 122, 240))   # the shop's flags


def _shop(p):
    """Draw the dressing-up shop.

    It is not a land, but a cosy room with a rug for the cats to stand on. (The
    right-hand side ends up behind the shelves.)

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    p.vgradient((255, 226, 208), (255, 241, 228), 0, 400)
    for x in range(-22, W, 92):
        p.rrect((255, 214, 198), (x, 0, 40, 400))
    p.circle((255, 252, 232, 70), (278, 262), 236)
    p.circle((255, 252, 232, 70), (278, 262), 170)
    line = qbezier((-10, 82), (278, 128), (566, 82), n=22)      # a string of little flags
    p.stroke((176, 124, 96), line, 2.4)
    for i in range(1, len(line) - 1, 2):
        (ax, ay), (bx, by) = line[i - 1], line[i + 1]
        p.poly(_BUNTING[i // 2 % len(_BUNTING)],
               [(ax + 4, ay + 1), (bx - 4, by + 1), ((ax + bx) / 2, (ay + by) / 2 + 30)], round=1.5)
    p.vgradient((234, 192, 142), (214, 166, 114), 400, H)
    for i, y in enumerate((444, 498, 562, 640)):
        p.stroke((200, 152, 104), [(0, y), (W, y)], 2.5)
        for x in range(90 + (i % 2) * 130, W, 260):
            p.stroke((200, 152, 104), [(x, y), (x, y + 60 + i * 8)], 2.5)
    p.rrect((176, 130, 96), (0, 398, W, 5))
    p.rrect((255, 250, 244), (0, 384, W, 15))
    for color, rx, ry in (((222, 104, 148), 262, 46), ((246, 150, 186), 251, 40),
                          ((255, 196, 214), 214, 31), ((246, 150, 186), 199, 26)):
        p.ellipse(color, (278, 456), rx, ry)


_LANDS = {"meadow": _meadow, "woods": _woods, "river": _river,
          "mountain": _mountain, "night": _night, "shop": _shop}


@lru_cache(maxsize=None)
def background(key):
    """Make the scenery for a land or the shop, kept for reuse.

    Args:
        key: The key of the land (see LANDS in config.py), or "shop".

    Returns:
        The picture, as big as the whole board.
    """
    p = Pen(W, H, ss=2)
    _LANDS[key](p)
    return p.finish(opaque=True)


# ============================================================== seasons
#
# The cats' home follows the real season (see seasons.py): the treehouse
# (further down) and the meadow by it, where the title screen is. The lands
# of the adventure are faraway storybook places, and stay as they are.
# How each season looks is in SEASON_LOOKS, with the treehouse.

def _home_tree(p, x, base, s, look, k=0):
    """Draw a tree by the cats' home, dressed for the season.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        base: Where the ground is under it, down.
        s: How big to draw it: 1 is its usual size.
        look: How the season looks (one of SEASON_LOOKS).
        k: Which tree it is. Autumn's trees take turns at red, orange and gold.
    """
    dark, middle, light = look["leaves"][k % len(look["leaves"])]
    p.rrect((152, 106, 68), (x - 9 * s, base - 80 * s, 18 * s, 84 * s), 6 * s)
    for dx, dy, r in ((0, -128, 50), (-38, -100, 38), (38, -100, 38), (0, -92, 44)):
        p.circle(middle, (x + dx * s, base + dy * s), r * s)
    for dx, dy, r in ((-14, -142, 22), (-44, -108, 14), (26, -112, 14)):
        p.circle(light, (x + dx * s, base + dy * s), r * s)
    rng = random.Random(round(x))
    if look["blossom"]:
        for _ in range(round(26 * s)):
            a, d = rng.uniform(0, math.tau), 62 * s * math.sqrt(rng.uniform(0.02, 0.9))
            _flower_dot(p, x + d * math.cos(a), base - 112 * s + d * math.sin(a) * 0.8, rng.uniform(0.8, 1.2) * s,
                        rng.choice(BLOSSOM))
    if look["snow"]:
        _snow_cap(p, x - 4 * s, base - 160 * s, 40 * s)
        _snow_cap(p, x - 44 * s, base - 126 * s, 24 * s)
        _snow_cap(p, x + 40 * s, base - 126 * s, 24 * s)
        for _ in range(round(14 * s)):
            a, d = rng.uniform(0, math.tau), 60 * s * math.sqrt(rng.uniform(0.05, 0.9))
            p.circle(SNOW, (x + d * math.cos(a), base - 108 * s + d * math.sin(a) * 0.8), rng.uniform(1.6, 2.8))


def _home(p, season):
    """Draw the meadow by the cats' home, as it looks in a season.

    It is like the Sunny Meadow, but with room at the top right for the stars,
    the player's name and the season's badge, so the sun is over on the left
    (low enough to peep out under the story's words).

    Args:
        p: The Pen to draw with (see gfx.py).
        season: One of SEASONS (see seasons.py).
    """
    look = SEASON_LOOKS[season]
    far, near, grass = look["hills"]
    sx, sy = 262, 330
    p.vgradient(*look["sky"], 0, 570)
    if season == "winter":                 # a pale winter sun, peeping out from behind a cloud
        for rr, alpha in ((96, 40), (70, 70)):
            p.circle((255, 252, 236, alpha), (sx, sy), rr)
        p.circle((255, 240, 190), (sx, sy), 46)
        _cloud(p, sx + 22, sy + 32, 0.9, color=SNOW)
    else:
        _sun(p, sx, sy, 54 if season == "summer" else 48)
    _cloud(p, 150, 128, 1.0)
    _cloud(p, 1020, 236, 0.62)
    _cloud(p, 84, 330, 0.5)
    if season == "autumn":                 # birds flying off somewhere warm
        for bx, by, s in ((1044, 318, 1.0), (1078, 300, 0.8), (1102, 328, 0.7)):
            for half in (qbezier((bx - 11 * s, by - 4 * s), (bx - 5 * s, by - 9 * s), (bx, by)),
                         qbezier((bx, by), (bx + 5 * s, by - 9 * s), (bx + 11 * s, by - 4 * s))):
                p.stroke((112, 104, 120), half, 2.8)
    if look["snow"]:                       # a soft blue edge, so snowy hills show against a pale sky
        p.ellipse(SNOW_SHADE, (250, 642), 584, 194)
        p.ellipse(SNOW_SHADE, (1050, 652), 624, 216)
    p.ellipse(far, (250, 640), 580, 190)
    p.ellipse(near, (1050, 650), 620, 212)
    _home_tree(p, 92, 506, 1.0, look, 0)
    _home_tree(p, 1196, 478, 0.9, look, 1)
    _home_tree(p, 1088, 470, 0.55, look, 2)
    if look["snow"]:
        p.ellipse(SNOW_SHADE, (W / 2, 552 + 950 - 3), 1904, 954)
    _ground(p, grass, 552)
    rng = random.Random(7)
    if look["tufts"]:
        for _ in range(34):
            _tuft(p, rng.uniform(10, W - 10), rng.uniform(580, 712), rng.uniform(0.8, 1.2), look["tufts"])
    petals = ((255, 150, 190), (255, 240, 130), WHITE, (190, 160, 255), (255, 170, 110))
    if season in ("spring", "summer"):
        for _ in range(44 if season == "spring" else 28):
            _flower(p, rng.uniform(16, W - 16), rng.uniform(574, 700), rng.uniform(0.75, 1.15), rng.choice(petals))
    elif season == "autumn":
        for x, y, s, cap in ((300, 612, 0.9, (226, 92, 60)), (342, 622, 0.65, (226, 92, 60)),
                             (980, 606, 0.8, (236, 150, 60)), (1240, 650, 0.9, (226, 92, 60))):
            _mushroom(p, x, y, s, cap)
        for _ in range(40):
            _fallen_leaf(p, rng.uniform(10, W - 10), rng.uniform(578, 712), rng.choice(look["leaves"])[1],
                         rng.uniform(-60, 60), rng.uniform(0.9, 1.3))
    else:                                  # soft drifts of snow, with grass peeping out here and there
        for x, y, rx, ry in ((200, 646, 170, 20), (1000, 618, 200, 22), (620, 706, 260, 18), (1180, 700, 130, 16)):
            p.ellipse(SNOW_SHADE, (x, y + 6), rx, ry)
            p.ellipse(SNOW, (x, y), rx, ry)
        for _ in range(16):
            _tuft(p, rng.uniform(10, W - 10), rng.uniform(590, 700), rng.uniform(0.6, 0.85), (132, 172, 136))


def _snowman_outside(p, x, base, s=1.0):
    """Draw a friendly snowman in the snow, with a stick for each arm.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        base: Where the ground is under it, down.
        s: How big to draw it: 1 is its usual size.
    """
    def at(dx, dy):
        """Find a spot on the snowman.

        Args:
            dx: How far across from the middle.
            dy: How far down from the ground. Less than 0 is up.

        Returns:
            The spot, as (x, y).
        """
        return (x + dx * s, base + dy * s)

    for a, b in ((at(-22, -70), at(-58, -96)), (at(22, -70), at(56, -92))):
        p.stroke(OUT, [a, b], 7 * s)
        p.stroke((128, 90, 60), [a, b], 4 * s)
    for dy, r in ((-36, 40), (-92, 29)):
        p.circle(OUT, at(0, dy), (r + 3) * s)
    p.ellipse(SNOW_SHADE, at(4, -30), 40 * s, 38 * s)
    p.circle(SNOW, at(-2, -38), 36 * s)
    p.circle(SNOW_SHADE, at(3, -90), 28 * s)
    p.circle(SNOW, at(-1, -94), 26 * s)
    p.rrect((226, 82, 82), (*at(-30, -70), 60 * s, 12 * s), 6 * s)       # a red scarf
    p.rrect((226, 82, 82), (*at(10, -64), 12 * s, 30 * s), 5 * s)
    for dx in (-9, 9):
        p.circle(OUT, at(dx, -102), 3.6 * s)                              # coal eyes
    p.poly((246, 140, 50), [at(-1, -95), at(22, -90), at(-1, -87)], round=1.5 * s)   # a carrot nose
    for k in range(3):
        p.circle(OUT, at(0, -48 + 14 * k), 3 * s)                         # coal buttons


@lru_cache(maxsize=None)
def home(season):
    """Make the meadow by the cats' home, kept for reuse.

    It is the backdrop of the title screen, the story, and "Who is playing?".

    Args:
        season: One of SEASONS (see seasons.py).

    Returns:
        The picture, as big as the whole board.
    """
    p = Pen(W, H, ss=2)
    _home(p, season)
    return p.finish(opaque=True)


def _blossom_icon(p):
    """Draw a pink blossom, for spring.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    for i in range(5):
        a = math.radians(i * 72 - 90)
        c = (24 + math.cos(a) * 10.5, 25 + math.sin(a) * 10.5)
        p.circle(OUT, c, 9.6 + 1.8)
    for i in range(5):
        a = math.radians(i * 72 - 90)
        p.circle((255, 160, 196), (24 + math.cos(a) * 10.5, 25 + math.sin(a) * 10.5), 9.6)
        p.circle((255, 206, 224), (24 + math.cos(a) * 12, 25 + math.sin(a) * 12), 4.2)
    p.circle((255, 206, 64), (24, 25), 6.4)
    p.circle((255, 236, 150), (22.6, 23.4), 2.2)


def _sun_icon(p):
    """Draw a smiling sun, for summer.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    for i in range(8):
        a = math.radians(i * 45)
        tip = (24 + math.cos(a) * 22, 24 + math.sin(a) * 22)
        p.poly((236, 150, 30), [tip, (24 + math.cos(a + 0.3) * 14, 24 + math.sin(a + 0.3) * 14),
                                (24 + math.cos(a - 0.3) * 14, 24 + math.sin(a - 0.3) * 14)], round=2.2)
        p.poly((255, 196, 50), [tip, (24 + math.cos(a + 0.3) * 14, 24 + math.sin(a + 0.3) * 14),
                                (24 + math.cos(a - 0.3) * 14, 24 + math.sin(a - 0.3) * 14)], round=0.8)
    p.circle((236, 150, 30), (24, 24), 14.6)
    p.circle((255, 214, 72), (24, 24), 12.8)
    for s in (-1, 1):
        eye = 24 + s * 6.4
        p.stroke((200, 120, 30), qbezier((eye - 2.6, 22), (eye, 19.4), (eye + 2.6, 22)), 1.8)
    p.stroke((200, 120, 30), qbezier((20, 27.4), (24, 31.4), (28, 27.4)), 1.8)


def _leaf_icon(p):
    """Draw an orange leaf, for autumn.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    leaf = [(9, 39), (8, 22), (17, 10), (34, 5), (40, 7), (42, 14), (38, 30), (26, 39)]
    p.poly(OUT, leaf, round=4.4)
    p.poly((236, 112, 48), leaf, round=2.6)
    p.poly((248, 150, 64), [(13, 33), (13, 22), (20, 13), (33, 9), (37, 11), (24, 22)], round=2)
    p.stroke((178, 70, 34), [(6, 44), (14, 34), (24, 22), (36, 11)], 2.4)
    for a, b in (((19, 28), (30, 28)), ((24, 22), (23, 13)), ((30, 16), (37, 20))):
        p.stroke((178, 70, 34), [a, b], 1.6)


def _snowflake_icon(p):
    """Draw a blue snowflake, for winter.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    for i in range(6):
        a = math.radians(i * 60 - 90)
        tip = (24 + math.cos(a) * 19, 24 + math.sin(a) * 19)
        p.stroke((96, 150, 224), [(24, 24), tip], 4.6)
        for f in (0.5, 0.75):
            m = (24 + math.cos(a) * 19 * f, 24 + math.sin(a) * 19 * f)
            for turn in (-0.8, 0.8):
                twig = (m[0] + math.cos(a + turn) * 6.5, m[1] + math.sin(a + turn) * 6.5)
                p.stroke((96, 150, 224), [m, twig], 3.4)
    p.circle((96, 150, 224), (24, 24), 5.4)
    p.circle((196, 226, 255), (24, 24), 2.6)


_SEASON_ICONS = {"spring": (_blossom_icon, OUT), "summer": (_sun_icon, (236, 150, 30)),
                 "autumn": (_leaf_icon, OUT), "winter": (_snowflake_icon, (96, 150, 224))}


@lru_cache(maxsize=None)
def season_icon(season, size):
    """Make the season's own little picture, kept for reuse.

    It is a blossom for spring, the sun for summer, a leaf for autumn and a
    snowflake for winter.

    Args:
        season: One of SEASONS (see seasons.py).
        size: How big it is across, in pixels.

    Returns:
        The picture.
    """
    painter, edge = _SEASON_ICONS[season]
    p = Pen(48, 48, scale=size / 48, edge=edge)
    painter(p)
    return p.finish()


@lru_cache(maxsize=None)
def petal(color):
    """Make a blossom petal, to drift down in spring.

    Args:
        color: Its colour.

    Returns:
        The picture.
    """
    p = Pen(16, 12, edge=color)
    p.ellipse(color, (8, 6), 6.4, 4, angle=-20)
    p.ellipse(lighten(color, 0.5), (6.6, 5.2), 2.6, 1.4, angle=-20)
    return p.finish()


@lru_cache(maxsize=None)
def snowflake(size):
    """Make a snowflake, to fall in winter: a white star with six arms.

    Args:
        size: How big it is across, in pixels.

    Returns:
        The picture.
    """
    p = Pen(20, 20, scale=size / 20, edge=(196, 220, 248))
    for i in range(3):
        a = math.radians(i * 60 + 90)
        ends = [(10 + math.cos(a) * 8.6, 10 + math.sin(a) * 8.6), (10 - math.cos(a) * 8.6, 10 - math.sin(a) * 8.6)]
        p.stroke((196, 220, 248), ends, 3.6)
    for i in range(3):
        a = math.radians(i * 60 + 90)
        ends = [(10 + math.cos(a) * 8, 10 + math.sin(a) * 8), (10 - math.cos(a) * 8, 10 - math.sin(a) * 8)]
        p.stroke(WHITE, ends, 2)
    p.circle(WHITE, (10, 10), 2.4)
    return p.finish()


# ================================================================== map

MAP_NODES = [(170, 470), (400, 292), (640, 440), (870, 284), (1075, 432)]
MAP_TREASURE = (1128, 198)


def map_trail(spacing=25):
    """Find evenly spaced dots along the map's winding path.

    Args:
        spacing: How far apart the dots are.

    Returns:
        The dots, in order, each as (x, y, leg), where `leg` is which part of
        the path it is on, counting from 0.
    """
    pts = MAP_NODES + [MAP_TREASURE]
    ctrl = [pts[0]] + pts + [pts[-1]]
    dots, carry = [], 0.0
    for leg in range(len(pts) - 1):
        p0, p1, p2, p3 = ctrl[leg:leg + 4]
        prev = p1
        for i in range(1, 41):
            t = i / 40
            t2, t3 = t * t, t * t * t
            cur = tuple(0.5 * (2 * p1[k] + (p2[k] - p0[k]) * t
                               + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                               + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t3) for k in (0, 1))
            seg = math.hypot(cur[0] - prev[0], cur[1] - prev[1])
            while carry + seg >= spacing:
                f = (spacing - carry) / seg
                prev = (lerp(prev[0], cur[0], f), lerp(prev[1], cur[1], f))
                dots.append((prev[0], prev[1], leg))
                seg = math.hypot(cur[0] - prev[0], cur[1] - prev[1])
                carry = 0.0
            carry += seg
            prev = cur
    return dots


@lru_cache(maxsize=None)
def map_background():
    """Make the treasure map, before anything is put on it.

    Returns:
        The picture, as big as the whole board.
    """
    p = Pen(W, H, ss=2)
    p.rrect((126, 90, 62), (0, 0, W, H))
    for i in range(1, 6):
        p.stroke((108, 76, 52), [(0, i * 120), (W, i * 120)], 3)
    p.rrect((70, 46, 30, 90), (40, 40, 1212, 656), 34)
    p.rrect((212, 176, 116), (34, 26, 1212, 660), 34)
    p.rrect((250, 234, 194), (44, 36, 1192, 640), 26)
    ink = (230, 208, 162)
    for x, y, s in ((150, 220, 1.0), (214, 240, 0.7), (980, 560, 0.9), (1040, 584, 0.6), (560, 250, 0.7)):
        p.stroke(ink, [(x - 34 * s, y + 30 * s), (x, y - 26 * s), (x + 34 * s, y + 30 * s)], 5 * s)
    for x, y in ((300, 600), (360, 628), (760, 600), (700, 632), (1130, 600)):
        p.stroke(ink, qbezier((x - 40, y), (x - 20, y - 16), (x, y)) + qbezier((x, y), (x + 20, y + 16), (x + 40, y))[1:], 5)
    for x, y in ((520, 596), (560, 610), (80 + 20, 330), (126, 352), (1160, 330), (760, 190)):
        p.circle(ink, (x, y), 15)
        p.stroke(ink, [(x, y + 12), (x, y + 30)], 5)
    cx, cy = 132, 596
    p.circle(ink, (cx, cy), 44)
    p.circle((250, 234, 194), (cx, cy), 38)
    p.poly(ink, star_points(cx, cy, 34, 8, n=4), round=1)
    return p.finish(opaque=True)


# ============================================================ treehouse
#
# The cats' treehouse fills the whole board: a big tree, and in it a wooden
# house with its front cut away, so we can see inside. A porch on the right
# holds the things for outside.
#
# Everything bought for the treehouse is drawn like the clothes: in board
# coordinates, at its own place in the room, so the same painter draws it in
# the treehouse and, shrunk, on its tile in the tray. Wallpaper is the one
# exception: it covers the whole back wall, so its tile shows a swatch.

BARK = (150, 104, 66)
WOOD = (218, 164, 106)        # the house
PLANK = (236, 198, 146)       # the bare back wall, before there is any wallpaper
FLOOR = (206, 150, 98)
ROOF = (222, 100, 78)
ROPE = (204, 166, 112)
LEAVES = ((70, 158, 90), (96, 182, 104), (132, 208, 118))   # dark, middle and light green

# The world round the cats' home dresses for the season (see seasons.py): the
# treehouse's tree, sky and grass, and the meadow on the title screen. For
# each season:
#   sky     - the colour at the top of the sky, and down at the bottom
#   leaves  - the leaves on the trees: one or more sets of dark, middle and
#             light (autumn's leaves take turns: red, orange and gold)
#   hills   - the hills far away, and the grass close by
#   tufts   - the little tufts of grass, or None for none (under the snow)
#   blossom - pink blossom on the trees
#   snow    - snow on the trees, the roof and the ground
SEASON_LOOKS = {
    "spring": dict(sky=((150, 212, 252), (232, 247, 255)),
                   leaves=[((98, 176, 86), (134, 204, 104), (182, 230, 140))],
                   hills=((190, 234, 168), (176, 226, 156), (138, 210, 108)), tufts=(108, 188, 86),
                   blossom=True, snow=False),
    "summer": dict(sky=((118, 194, 250), (216, 241, 255)),
                   leaves=[((56, 146, 80), (82, 170, 94), (122, 198, 108))],
                   hills=((172, 222, 154), (160, 214, 144), (118, 196, 98)), tufts=(92, 174, 80),
                   blossom=False, snow=False),
    "autumn": dict(sky=((146, 194, 236), (250, 234, 210)),
                   leaves=[((190, 74, 48), (222, 104, 58), (246, 146, 86)),
                           ((212, 116, 38), (240, 150, 50), (252, 190, 88)),
                           ((206, 152, 40), (234, 188, 58), (252, 222, 112))],
                   hills=((210, 214, 148), (196, 204, 132), (158, 186, 96)), tufts=(136, 160, 74),
                   blossom=False, snow=False),
    "winter": dict(sky=((168, 198, 230), (222, 234, 248)),
                   leaves=[((58, 116, 96), (76, 138, 108), (104, 160, 124))],
                   hills=((238, 244, 252), (230, 238, 250), (248, 251, 255)), tufts=None,
                   blossom=False, snow=True),
}
SNOW, SNOW_SHADE, ICE = (250, 252, 255), (210, 224, 244), (214, 238, 255)
BLOSSOM = ((255, 176, 204), (255, 214, 228), (255, 146, 186))

HOUSE_WALL = (290, 196, 700, 248)   # the back wall of the room: x, y, w, h
FLOOR_BACK, FLOOR_FRONT = 444, 528  # where the floor meets the back wall, and where its front edge is
WINDOW = (420, 284)                 # the middle of the round window
SIGN = (460, 112, 360, 58)          # the sign on the roof, where the name goes: x, y, w, h
CAT_SEATS = ((548, 488), (732, 488))   # where the cats sit (their feet), on the rug
PORCH = (1016, 412, 110)            # the porch outside, a lookout: its left end, the top of its floor, how long it is
PICTURE = (833, 274)                # the middle of the picture on the wall

# The spots in the room. For each: the area that is tapped to choose it (all
# above the tray, which covers the bottom of the board), and the middle of
# the sparkle that shows where it is while there is nothing in it.
SPOT_AREAS = {
    "walls": ((290, 196, 700, 248), (322, 292)),
    "picture": ((768, 222, 130, 104), (833, 274)),
    "light": ((500, 196, 266, 116), (640, 254)),
    "bed": ((294, 330, 158, 156), (373, 434)),
    "rug": ((444, 452, 392, 84), (640, 506)),
    "toy": ((840, 330, 148, 190), (914, 446)),
    "bowls": ((308, 486, 186, 52), (398, 510)),
    "outside": ((1028, 150, 244, 390), (1188, 330)),
}


def _branch(x, y, s=1.0):
    """Set out the leaves for the end of a branch.

    Args:
        x: Its middle, across.
        y: Its middle, down.
        s: How big to draw it: 1 is its usual size.

    Returns:
        A clump of leaves: a list of (middle, how big round).
    """
    return [((x + dx * s, y + dy * s), r * s) for dx, dy, r in
            ((-30, 8, 34), (22, 10, 38), (0, -20, 36), (-44, -18, 24), (40, -18, 26))]


def _leafy(p, clumps, look=None):
    """Draw clumps of leaves: dark underneath, and light on top.

    Args:
        p: The Pen to draw with (see gfx.py).
        clumps: Where the leaves are: a list of (middle, how big round).
        look: How the season looks (one of SEASON_LOOKS): its leaf colours, and
            blossom or snow on top. Left out, the leaves are plain green.
    """
    sets = look["leaves"] if look else [LEAVES]

    def colors(i):
        """Choose the colours of a clump. Autumn's clumps take turns.

        Args:
            i: Which clump, counting from 0.

        Returns:
            Three colours: dark, middle and light.
        """
        return sets[i % len(sets)]

    for i, ((x, y), r) in enumerate(clumps):
        p.circle(colors(i)[0], (x, y), r)
    for i, ((x, y), r) in enumerate(clumps):
        p.circle(colors(i)[1], (x - r * 0.12, y - r * 0.14), r * 0.8)
    for i, ((x, y), r) in enumerate(clumps):
        p.circle(colors(i)[2], (x - r * 0.34, y - r * 0.4), r * 0.32)
    if look and look["blossom"]:
        for i, ((x, y), r) in enumerate(clumps):
            rng = random.Random(i * 31 + round(x))
            for _ in range(round(r / 5)):
                a, d = rng.uniform(0, math.tau), r * math.sqrt(rng.uniform(0.02, 0.8))
                _flower_dot(p, x + d * math.cos(a), y + d * math.sin(a), rng.uniform(0.75, 1.15),
                            rng.choice(BLOSSOM))
    if look and look["snow"]:
        for (x, y), r in clumps:   # snow lies on the top of each clump, in soft lumps
            _snow_cap(p, x - r * 0.1, y - r * 0.6, r * 0.66)
        for i, ((x, y), r) in enumerate(clumps):
            rng = random.Random(i * 17 + round(x))
            for _ in range(round(r / 9)):
                a, d = rng.uniform(0, math.tau), r * math.sqrt(rng.uniform(0.05, 0.85))
                p.circle(SNOW, (x + d * math.cos(a), y + d * math.sin(a)), rng.uniform(1.6, 2.8))


def _snow_cap(p, x, y, half):
    """Draw a lumpy cap of snow, lying on top of something round.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        half: How far it reaches on either side of its middle.
    """
    for dx, dy, r in ((-0.62, 0.12, 0.3), (-0.22, -0.12, 0.4), (0.22, -0.06, 0.36), (0.6, 0.14, 0.28)):
        p.circle(SNOW_SHADE, (x + dx * half, y + dy * half + half * 0.08), r * half)
    p.ellipse(SNOW_SHADE, (x, y + half * 0.16), half * 0.98, half * 0.28)
    for dx, dy, r in ((-0.62, 0.12, 0.3), (-0.22, -0.12, 0.4), (0.22, -0.06, 0.36), (0.6, 0.14, 0.28)):
        p.circle(SNOW, (x + dx * half, y + dy * half), r * half)
    p.ellipse(SNOW, (x, y + half * 0.08), half * 0.94, half * 0.26)


def _flower_dot(p, x, y, s, color):
    """Draw a little blossom on a tree: five petals and a yellow middle.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        s: How big to draw it: 1 is its usual size.
        color: The colour of the petals.
    """
    for i in range(5):
        a = math.radians(i * 72 - 90)
        p.circle(color, (x + math.cos(a) * 3.4 * s, y + math.sin(a) * 3.4 * s), 2.9 * s)
    p.circle((255, 226, 120), (x, y), 1.6 * s)


def _grid(rect, step_x, step_y):
    """Find points on a grid, every other row nudged along by half a step.

    They cover the whole of a box, and a little round it. The grid is lined up
    with the back wall, so a swatch of wallpaper is a true piece of the wall.

    Args:
        rect: The box to cover, as (x, y, width, height).
        step_x: How far apart the points are, across.
        step_y: How far apart the rows are, down.

    Returns:
        The points, each as (x, y, row, column).
    """
    x, y, w, h = rect
    x0, y0 = HOUSE_WALL[:2]
    pts = []
    for row in range(math.floor((y - y0) / step_y) - 1, math.ceil((y + h - y0) / step_y) + 1):
        for col in range(math.floor((x - x0) / step_x) - 1, math.ceil((x + w - x0) / step_x) + 1):
            pts.append((x0 + (col + 0.5 * (row % 2)) * step_x, y0 + (row + 0.5) * step_y, row, col))
    return pts


def _small_heart(p, x, y, s, color):
    """Draw a small heart, for the wallpaper.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        s: How big to draw it: 1 is its usual size.
        color: Its colour.
    """
    for dx in (-0.5, 0.5):
        p.circle(color, (x + dx * s, y - 0.25 * s), 0.56 * s)
    p.poly(color, [(x - 1.02 * s, y + 0.02 * s), (x + 1.02 * s, y + 0.02 * s), (x, y + 1.05 * s)], round=0.12 * s)


# ---- wallpaper (each fills a rect: the back wall, or a swatch of it)

def _planks(p, rect):
    """Draw the bare wall: wooden planks.

    Args:
        p: The Pen to draw with (see gfx.py).
        rect: The part of the wall to cover, as (x, y, width, height).
    """
    x, y, w, h = rect
    seam, nail = darken(PLANK, 0.16), darken(PLANK, 0.34)
    p.rrect(PLANK, rect)
    for i, px in enumerate(range(x, x + w, 50)):
        if i % 3 == 1:
            p.rrect(darken(PLANK, 0.05), (px, y, 50, h))
        p.stroke(seam, [(px, y), (px, y + h)], 2.5)
        for py in (y + 14, y + h - 14):
            p.circle(nail, (px + 9, py), 2.2)
    for px, py in ((x + 130, y + 170), (x + 470, y + 70), (x + 610, y + 200)):
        p.ellipse(seam, (px, py), 6, 3.4)


def _stripes(p, rect):
    """Draw the sunny striped wallpaper.

    Args:
        p: The Pen to draw with (see gfx.py).
        rect: The part of the wall to cover, as (x, y, width, height).
    """
    x, y, w, h = rect
    p.rrect((255, 238, 176), rect)
    x0 = HOUSE_WALL[0]
    for sx in range(x0 + (x - x0) // 48 * 48 - 48, x + w, 48):
        p.rrect((255, 210, 110), (sx, y, 22, h))
        p.stroke((255, 251, 230), [(sx + 35, y), (sx + 35, y + h)], 3)


def _dots(p, rect):
    """Draw the wallpaper with polka dots.

    Args:
        p: The Pen to draw with (see gfx.py).
        rect: The part of the wall to cover, as (x, y, width, height).
    """
    p.rrect((186, 230, 218), rect)
    for gx, gy, row, col in _grid(rect, 44, 38):
        p.circle(WHITE, (gx, gy), 8)
        p.circle((255, 178, 196), (gx + 22, gy), 3.6)


def _hearts(p, rect):
    """Draw the wallpaper with hearts.

    Args:
        p: The Pen to draw with (see gfx.py).
        rect: The part of the wall to cover, as (x, y, width, height).
    """
    p.rrect((255, 226, 236), rect)
    for gx, gy, row, col in _grid(rect, 52, 44):
        _small_heart(p, gx, gy, 10, (250, 132, 172))
        p.circle(WHITE, (gx + 26, gy + 1), 2.6)


def _starry(p, rect):
    """Draw the starry sky wallpaper, with a moon in the corner.

    Args:
        p: The Pen to draw with (see gfx.py).
        rect: The part of the wall to cover, as (x, y, width, height).
    """
    x, y, w, h = rect
    p.rrect((36, 46, 112), rect)
    for i in range(6):   # the sky grows a little lighter and more purple towards the bottom
        top = h * (0.35 + 0.11 * i)
        p.rrect((110, 80, 170, 26), (x, y + top, w, h - top))
    for gx, gy, row, col in _grid(rect, 62, 52):
        rng = random.Random(row * 1000 + col)
        sx, sy = gx + rng.uniform(-16, 16), gy + rng.uniform(-12, 12)
        p.poly((255, 226, 120), star_points(sx, sy, rng.uniform(6, 8.5), 3, turn=rng.uniform(-110, -70)), round=0.8)
        p.circle((255, 250, 226), (sx + rng.choice((-24, 24)), sy + rng.uniform(14, 20)), 1.8)
    mx, my = HOUSE_WALL[0] + 40, HOUSE_WALL[1] + 34   # a moon in the corner
    p.circle((255, 244, 196), (mx, my), 17)
    p.circle((246, 226, 160), (mx + 5, my + 4), 4)
    p.circle((246, 226, 160), (mx - 6, my - 5), 2.6)


_WALLPAPERS = {"stripes": _stripes, "dots": _dots, "hearts": _hearts, "starry": _starry}
SWATCH = (298, 202, 168, 118)   # the piece of wallpaper shown on its tile


@lru_cache(maxsize=None)
def _wallpaper(key, pixels):
    """Make the back wall, kept for reuse.

    It is drawn on a sheet of its own, so the pattern stops at its edges.

    Args:
        key: The name of the wallpaper (see _WALLPAPERS), or None for bare
            planks.
        pixels: How wide to make it, in pixels.

    Returns:
        The picture.
    """
    x, y, w, h = HOUSE_WALL
    p = Pen(w, h, scale=pixels / w, origin=(x, y), ss=2)
    (_WALLPAPERS[key] if key else _planks)(p, HOUSE_WALL)
    return p.finish()


# ---- the treehouse itself

def _window(p, x, y, look=None):
    """Draw a round window, with sky and leaves outside it.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        look: How the season looks (one of SEASON_LOOKS), for the sky and the
            leaves, with blossom or snow on them. Left out, it is a plain blue
            and green day.
    """
    leaves = look["leaves"] if look else [LEAVES]
    p.circle(lighten(look["sky"][0], 0.25) if look else (178, 222, 255), (x, y), 52)
    _cloud(p, x - 12, y - 18, 0.22)
    for i, (dx, dy, r, shade) in enumerate(((-26, 24, 18, 0), (-6, 36, 16, 1), (-36, 6, 10, 1),
                                            (30, -24, 18, 0), (38, -2, 12, 1), (16, -36, 12, 2))):
        p.circle(leaves[i % len(leaves)][shade], (x + dx, y + dy), r)
        if look and look["snow"]:
            p.ellipse(SNOW, (x + dx - r * 0.1, y + dy - r * 0.62), r * 0.7, r * 0.34)
    if look and look["blossom"]:
        for dx, dy, color in ((-30, 22, 0), (-10, 30, 1), (-20, 38, 2), (28, -26, 1), (36, -8, 0), (18, -34, 2)):
            _flower_dot(p, x + dx, y + dy, 0.9, BLOSSOM[color])
    if look and look["snow"]:
        for dx, dy in ((-14, -36), (8, -14), (-32, -12), (20, 10), (-4, 14), (-22, 30)):
            p.circle(WHITE, (x + dx, y + dy), 2.2)
    for a, b in (((x - 52, y), (x + 52, y)), ((x, y - 52), (x, y + 52))):
        p.stroke(OUT, [a, b], 10)
        p.stroke(WOOD, [a, b], 6)
    ring = arc_points(x, y, 55, 0, 360, n=60)
    p.stroke(OUT, ring, 16)
    p.stroke(WOOD, ring, 11)
    p.stroke(lighten(WOOD, 0.2), arc_points(x, y, 56, 200, 290, n=16), 3)


def _gable(p):
    """Draw the roof: a peak of red tiles over the house, and the sign.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    left, top, right = (262, 186), (640, 62), (1018, 186)
    p.poly(darken(WOOD, 0.06), [left, top, right])
    for y in range(84, 186, 20):
        half = (right[0] - left[0]) / 2 * (y - top[1]) / (left[1] - top[1])
        p.stroke(darken(WOOD, 0.2), [(640 - half + 6, y), (640 + half - 6, y)], 2)
    for a, b in (((216, 206), (640, 44)), ((640, 44), (1064, 206))):
        p.stroke(darken(ROOF, 0.32), [a, b], 44)
        p.stroke(ROOF, [a, b], 36)
        p.stroke(lighten(ROOF, 0.22), [(a[0], a[1] - 9), (b[0], b[1] - 9)], 7)
        for i in range(1, 12):
            m = _between(a, b, i / 12)
            p.stroke(darken(ROOF, 0.18), [(m[0], m[1] - 6), (m[0] + (3 if a[0] < 640 else -3), m[1] + 12)], 2.4)
    p.circle(darken(ROOF, 0.32), (640, 42), 15)
    p.circle(GOLD, (640, 42), 11)
    x, y, w, h = SIGN
    p.rrect(darken(WOOD, 0.45), (x - 3, y - 3, w + 6, h + 6), 13)
    p.rrect(PLANK, (x, y, w, h), 10)
    p.stroke(lighten(PLANK, 0.3), [(x + 14, y + 7), (x + w - 14, y + 7)], 3)
    for gx, gy in ((x + 60, y + h - 12), (x + w - 90, y + 14)):
        p.stroke(darken(PLANK, 0.12), qbezier((gx - 30, gy), (gx, gy - 3), (gx + 30, gy)), 2)
    for nx in (x + 12, x + w - 12):
        p.circle(darken(WOOD, 0.5), (nx, y + h / 2), 3.4)


def _treehouse(p, walls, season):
    """Draw the whole treehouse, with nothing in it but its wallpaper.

    Args:
        p: The Pen to draw with (see gfx.py).
        walls: The name of the wallpaper, or None for bare planks.
        season: One of SEASONS (see seasons.py).
    """
    look = SEASON_LOOKS[season]
    far, near, grass = look["hills"]
    p.vgradient(*look["sky"], 0, H)
    if season == "summer":
        _sun(p, 118, 404, 44)
        _cloud(p, 196, 488, 0.4)
    else:
        _cloud(p, 128, 430, 0.62, color=SNOW if look["snow"] else WHITE)
    _cloud(p, 1200, 640, 0.5)
    if season == "autumn":   # birds flying off somewhere warm
        for bx, by, s in ((70, 396, 1.0), (104, 380, 0.8), (128, 410, 0.7)):
            p.stroke((112, 104, 120), qbezier((bx - 9 * s, by - 3 * s), (bx - 4 * s, by - 7 * s), (bx, by)), 2.4)
            p.stroke((112, 104, 120), qbezier((bx, by), (bx + 4 * s, by - 7 * s), (bx + 9 * s, by - 3 * s)), 2.4)
    p.ellipse(far, (170, 730), 420, 110)
    p.ellipse(near, (1110, 736), 470, 124)
    p.rrect(grass, (0, 684, W, 40))
    p.ellipse(grass, (640, 700), 520, 34)
    if look["snow"]:   # soft blue shadows in the snow
        for x, y, rx, ry in ((640, 712, 300, 14), (210, 704, 150, 8), (1070, 708, 170, 9)):
            p.ellipse(SNOW_SHADE, (x, y), rx, ry)

    # the tree: its trunk, roots and leaves, and two big branches
    p.poly(BARK, [(566, 120), (714, 120), (728, 570), (766, 652), (840, 704), (440, 704), (514, 652), (552, 570)],
           round=8)
    for x0, x1 in ((598, 590), (650, 656), (694, 704)):
        p.stroke(darken(BARK, 0.16), qbezier((x0, 560), (x0 - 8, 610), (x1, 668)), 3)
    p.ellipse(darken(BARK, 0.38), (618, 612), 11, 15)
    for a, b, c in (((540, 676), (490, 690), (444, 714)), ((740, 676), (800, 690), (850, 716))):
        p.stroke(BARK, qbezier(a, b, c), 22, 10)
    _leafy(p, [((x, y), r) for x, y, r in ((120, 150, 112), (262, 66, 130), (436, 18, 140), (640, -8, 160),
                                           (846, 18, 140), (1018, 66, 130), (1160, 150, 112), (1270, 60, 110),
                                           (6, 60, 100))], look)
    p.stroke(BARK, [(300, 344), (160, 318), (10, 304)], 30, 14)
    p.stroke(BARK, [(160, 318), (96, 270)], 14, 8)
    if look["snow"]:
        p.stroke(SNOW, [(298, 331), (160, 308), (12, 298)], 8, 5)
    _leafy(p, _branch(30, 296) + _branch(100, 262, 0.7), look)
    p.stroke(BARK, [(1000, 266), (1140, 246), (1290, 222)], 30, 16)
    if look["snow"]:
        p.stroke(SNOW, [(1004, 253), (1140, 235), (1290, 214)], 8, 5)
    _leafy(p, _branch(1282, 206, 0.9), look)

    # under the floor: two beams down to the trunk, and a rope ladder to the ground
    for a, b in (((330, 546), (566, 648)), ((950, 546), (714, 648))):
        p.stroke(darken(WOOD, 0.3), [a, b], 20)
        p.stroke(darken(WOOD, 0.12), [a, b], 14)
    for x in (352, 394):
        p.stroke(ROPE, [(x, 540), (x + 2, 694)], 4)
    for y in range(566, 690, 26):
        p.rrect(OUT, (346, y - 1, 56, 9), 4)
        p.rrect(WOOD, (348, y, 52, 7), 3)

    # the room: the back wall, the window, the floor, the posts at the sides
    x, y, w, h = HOUSE_WALL
    p.stamp(lambda pixels: _wallpaper(walls, pixels), (x + w / 2, y + h / 2), w)
    _window(p, *WINDOW, look)
    for i in range(4):   # a soft shadow under the ceiling
        p.rrect((60, 30, 20, 20), (x, y, w, 6 + 6 * i))
    p.poly(FLOOR, [(x, FLOOR_BACK), (x + w, FLOOR_BACK), (1022, FLOOR_FRONT), (258, FLOOR_FRONT)])
    for i in range(1, 15):
        t = i / 15
        p.stroke(darken(FLOOR, 0.14), [(lerp(x, x + w, t), FLOOR_BACK), (lerp(258, 1022, t), FLOOR_FRONT)], 2)
    for i in range(3):
        p.rrect((80, 40, 20, 26), (x, FLOOR_BACK, w, 4 + 5 * i))
    for px in (256, 988):
        p.rrect(darken(WOOD, 0.3), (px, 184, 36, 348), 6)
        p.rrect(WOOD, (px + 3, 184, 30, 346), 5)
        p.stroke(lighten(WOOD, 0.18), [(px + 9, 200), (px + 9, 516)], 3)
    p.rrect(darken(WOOD, 0.3), (246, 176, 788, 24), 6)
    p.rrect(darken(WOOD, 0.08), (246, 178, 788, 18), 5)
    p.rrect(darken(WOOD, 0.34), (234, FLOOR_FRONT - 2, 812, 28), 8)
    p.rrect(darken(WOOD, 0.1), (236, FLOOR_FRONT, 808, 22), 6)
    p.stroke(lighten(WOOD, 0.2), [(246, FLOOR_FRONT + 4), (1034, FLOOR_FRONT + 4)], 3)
    for px in range(300, 1000, 120):
        p.stroke(darken(WOOD, 0.26), [(px, FLOOR_FRONT + 8), (px, FLOOR_FRONT + 20)], 2)

    # the porch, a lookout outside on the right
    px, py, pw = PORCH
    p.stroke(darken(WOOD, 0.3), [(px + pw - 14, py + 24), (1022, py + 92)], 14)
    for rx in (px + 26, px + 66, px + pw - 6):
        p.rrect(darken(WOOD, 0.3), (rx - 6, py - 40, 12, 42), 4)
        p.rrect(WOOD, (rx - 4, py - 40, 8, 40), 3)
    p.rrect(darken(WOOD, 0.3), (px, py - 46, pw + 2, 10), 4)
    p.rrect(WOOD, (px + 2, py - 44, pw - 2, 6), 3)
    p.rrect(darken(WOOD, 0.34), (px, py - 2, pw + 4, 26), 6)
    p.rrect(WOOD, (px, py, pw + 2, 10), 4)
    p.rrect(darken(WOOD, 0.12), (px, py + 10, pw + 2, 12), 3)
    if look["snow"]:
        p.rrect(SNOW, (px - 3, py - 52, pw + 8, 9), 4.5)          # on the porch's rail...
        p.rrect(SNOW, (px - 2, py - 6, pw + 6, 8), 4)              # ...and its floor
        for i, ix in enumerate(range(px + 10, px + pw, 17)):        # with icicles underneath
            _icicle(p, ix, py + 23, 10 + 6 * (i % 2))

    _gable(p)
    if look["snow"]:
        _roof_snow(p)

    rng = random.Random(9)
    if look["tufts"]:
        for _ in range(16):
            x = rng.uniform(10, W - 10)
            if not 430 < x < 850:
                _tuft(p, x, rng.uniform(698, 716), rng.uniform(0.8, 1.1), look["tufts"])
    petals = ((255, 150, 190), (255, 240, 130), WHITE, (190, 160, 255))
    if season == "spring":   # flowers everywhere
        for x in (24, 74, 130, 196, 250, 300, 410, 880, 936, 990, 1046, 1104, 1160, 1216, 1262):
            _flower(p, x + rng.uniform(-10, 10), rng.uniform(690, 708), rng.uniform(0.8, 1.0), rng.choice(petals))
    elif season == "summer":
        for x in (40, 196, 300, 930, 1010, 1130):
            _flower(p, x + rng.uniform(-10, 10), rng.uniform(694, 704), 0.9, rng.choice(petals))
    elif season == "autumn":   # fallen leaves, and a mushroom or two
        _mushroom(p, 236, 704, 0.8, (226, 92, 60))
        _mushroom(p, 1006, 708, 0.7, (236, 150, 60))
        for x in (30, 92, 150, 290, 400, 880, 944, 1080, 1150, 1210, 1260):
            _fallen_leaf(p, x + rng.uniform(-12, 12), rng.uniform(694, 712), rng.choice(look["leaves"])[1],
                         rng.uniform(-40, 40))
    else:   # a snowman, and paw prints in the snow going past him to the ladder
        _snowman_outside(p, 104, 704, 0.82)
        for x, y in ((170, 712), (206, 700), (246, 710), (282, 698), (320, 708)):
            _paw_print(p, x, y, 0.9, (190, 206, 232), flat=0.5)


def _roof_snow(p):
    """Draw snow on the roof, soft and lumpy, with icicles at its two ends.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    for a, b in (((216, 206), (640, 44)), ((640, 44), (1064, 206))):
        d = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
        up = (d[1], -d[0])

        def along(t, lift):
            """Find a spot along one side of the roof.

            Args:
                t: How far along that side, from 0 to 1.
                lift: How far above the roof. Less than 0 is below it.

            Returns:
                The spot, as (x, y).
            """
            return (a[0] + (b[0] - a[0]) * t + up[0] * lift, a[1] + (b[1] - a[1]) * t + up[1] * lift)

        p.stroke(SNOW_SHADE, [along(0.0, 13), along(1.0, 13)], 19)
        p.stroke(SNOW, [along(0.0, 16), along(1.0, 16)], 16)
        for i in range(15):
            p.circle(SNOW, along((i + 0.5) / 15, 22), 9 + 2 * (i % 2))
        for t, length in ((0.03, 16), (0.065, 22), (0.1, 12)):   # icicles where the roof comes down at the ends
            x, y = along(t if a[0] < 640 else 1 - t, -22)
            _icicle(p, x, y - 2, length)
    p.ellipse(SNOW, (640, 31), 15, 8)
    x, y, w, _ = SIGN                     # and a little on the sign
    p.rrect(SNOW, (x + 6, y - 7, w - 12, 10), 5)


def _icicle(p, x, y, length):
    """Draw an icicle hanging down.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its top, down.
        length: How long it is.
    """
    p.poly(lighten(ICE, 0.3), [(x - 3.6, y), (x + 3.6, y), (x, y + length)], round=1.2)
    p.stroke(WHITE, [(x - 1.2, y + 1), (x - 0.4, y + length * 0.6)], 1.2)


def _fallen_leaf(p, x, y, color, turn, s=1.0):
    """Draw a leaf lying in the grass.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        color: Its colour.
        turn: How far round it is turned, in degrees.
        s: How big to draw it: 1 is its usual size.
    """
    ca, sa = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    p.ellipse(darken(color, 0.3), (x, y), 10.5 * s, 5.4 * s, angle=turn)
    p.ellipse(color, (x, y), 9 * s, 4 * s, angle=turn)
    p.stroke(darken(color, 0.25), [(x - 7 * s * ca, y - 7 * s * sa), (x + 7 * s * ca, y + 7 * s * sa)], 1.2 * s)


@lru_cache(maxsize=None)
def treehouse(walls=None, season="summer"):
    """Make the treehouse, dressed for the season, kept for reuse.

    There is nothing in it but its wallpaper, and the sign on the roof has no
    name on it yet.

    Args:
        walls: The name of the wallpaper, or None for bare planks.
        season: One of SEASONS (see seasons.py).

    Returns:
        The picture, as big as the whole board.
    """
    p = Pen(W, H, ss=2)
    _treehouse(p, walls, season)
    return p.finish(opaque=True)


# ---- a picture on the wall (each hangs from a nail)

def _nail(p, x, y, spread=34):
    """Draw a nail in the wall, and the string a picture hangs from.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Where the nail is, across.
        y: Where the nail is, down.
        spread: How far the string reaches on either side.
    """
    p.stroke(OUT, [(x - spread, y + 16), (x, y), (x + spread, y + 16)], 2)
    p.circle(OUT, (x, y), 3.6)
    p.circle((150, 156, 176), (x, y), 2.2)


def _fish_picture(p):
    """Draw the picture of a fish, in a wooden frame.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x, y = PICTURE
    _nail(p, x, y - 64)
    p.rrect(OUT, (x - 60, y - 48, 120, 96), 9)
    p.rrect((184, 126, 76), (x - 57, y - 45, 114, 90), 7)
    p.stroke((206, 152, 98), [(x - 50, y - 40), (x + 50, y - 40)], 3)
    p.rrect(OUT, (x - 46, y - 34, 92, 68), 4)
    p.rrect((132, 206, 246), (x - 44, y - 32, 88, 64), 3)
    p.rrect((96, 176, 232), (x - 44, y + 12, 88, 20), 3)
    for wx, h in ((x - 32, 26), (x - 24, 18), (x + 30, 22)):
        p.stroke((70, 166, 98), qbezier((wx, y + 31), (wx + 7, y + 31 - h * 0.6), (wx - 2, y + 31 - h)), 4, 2)
    for bx, by, r in ((x + 26, y - 18, 3.4), (x + 32, y - 26, 2.4), (x + 22, y - 8, 2)):
        p.circle(WHITE, (bx, by), r)
    p.stamp(lambda px: icon("fish", px), (x - 2, y), 60)


def _rainbow_picture(p):
    """Draw the picture of a rainbow, in a white frame.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x, y = PICTURE
    _nail(p, x, y - 64)
    p.rrect(OUT, (x - 60, y - 48, 120, 96), 9)
    p.rrect((250, 248, 242), (x - 57, y - 45, 114, 90), 7)
    p.rrect((214, 220, 236), (x - 46, y - 34, 92, 68), 4)
    p.rrect((214, 238, 255), (x - 44, y - 32, 88, 64), 3)
    bands = ((236, 84, 84), (255, 156, 58), (255, 214, 64), (110, 196, 100), (90, 160, 236), (160, 120, 220))
    for i, color in enumerate(bands):
        p.stroke(color, arc_points(x, y + 26, 38 - 5.2 * i, 180, 360, n=24), 5.6)
    _cloud(p, x - 30, y + 20, 0.2)
    _cloud(p, x + 30, y + 20, 0.2)


def _yarn_picture(p):
    """Draw the picture of the Golden Yarn Ball, in a golden frame.

    It is the treasure at the end of the adventure.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x, y = PICTURE
    _nail(p, x, y - 66)
    p.rrect(OUT, (x - 58, y - 50, 116, 100), 8)
    p.rrect(GOLD, (x - 55, y - 47, 110, 94), 6)
    p.rrect((236, 160, 30), (x - 45, y - 37, 90, 74), 4)
    p.rrect((112, 46, 92), (x - 42, y - 34, 84, 68), 3)
    for cx, cy in ((x - 52, y - 44), (x + 52, y - 44), (x - 52, y + 44), (x + 52, y + 44)):
        _ball(p, (255, 230, 130), (cx, cy), 6)
    p.stamp(yarn_ball, (x + 2, y + 2), 72)
    for sx, sy, r in ((x - 30, y - 20, 9), (x + 30, y + 22, 7), (x + 28, y - 24, 5)):
        p.poly((255, 244, 190), star_points(sx, sy, r, r * 0.3, n=4), round=0.5)


@lru_cache(maxsize=None)
def _portrait(size):
    """Make a picture of Pumpkin and Pepper, side by side.

    Args:
        size: How big it is across, in pixels.

    Returns:
        The picture.
    """
    img = pygame.Surface((size, round(size * 0.8)), pygame.SRCALPHA)
    s = size / 280
    for kind, dx, flip in (("pumpkin", -0.22, True), ("pepper", 0.22, False)):
        draw_cat(img, kind, "happy", 0, size * (0.5 + dx), size * 0.83, s, flip)
    return img


def _cats_picture(p):
    """Draw a portrait of Pumpkin and Pepper, in an oval frame.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x, y = PICTURE
    _nail(p, x, y - 66, 30)
    p.ellipse(OUT, (x, y), 62, 52)
    p.ellipse((236, 134, 170), (x, y), 59, 49)
    p.ellipse((250, 186, 206), (x, y), 51, 41)
    p.ellipse(OUT, (x, y), 47, 37)
    p.ellipse((255, 244, 220), (x, y), 45, 35)
    p.ellipse((226, 240, 255), (x, y - 12), 40, 20)
    p.stamp(_portrait, (x, y + 2), 92)
    for a in range(0, 360, 45):
        p.circle(WHITE, (x + 55 * math.cos(math.radians(a)), y + 45 * math.sin(math.radians(a))), 2.4)


# ---- a light, hanging from the ceiling

def _hanger(p, x, y0, y1):
    """Draw the cord a light hangs from.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Where it is, across.
        y0: Where its top is, down.
        y1: Where its bottom is, down.
    """
    p.stroke(OUT, [(x, y0), (x, y1)], 2.6)


def _lantern(p):
    """Draw the lantern.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x = 640
    metal, glass = (78, 82, 110), (255, 220, 120)
    _hanger(p, x, 194, 236)
    p.stroke(OUT, arc_points(x, 240, 8, 180, 360, n=10), 3)
    _shape(p, metal, [(x - 9, 238), (x + 9, 238), (x + 23, 252), (x - 23, 252)], 2)
    p.rrect(OUT, (x - 22, 249, 44, 54), 6)
    p.rrect(glass, (x - 19, 252, 38, 48), 4)
    p.ellipse((255, 246, 200), (x, 278), 12, 17)
    p.poly((255, 150, 40), [(x, 262), (x + 7, 279), (x, 288), (x - 7, 279)], round=3)
    p.poly((255, 232, 120), [(x, 271), (x + 3.4, 281), (x, 286), (x - 3.4, 281)], round=1.5)
    for dx in (-19, 19):
        p.stroke(metal, [(x + dx, 251), (x + dx, 301)], 4)
    _shape(p, metal, [(x - 23, 300), (x + 23, 300), (x + 16, 310), (x - 16, 310)], 2)


_FAIRY_WIRE = (qbezier((500, 204), (570, 254), (640, 206), n=20)
               + qbezier((640, 206), (710, 254), (780, 204), n=20)[1:])
_BULB_COLORS = ((255, 96, 96), (255, 210, 70), (110, 206, 110), (90, 170, 246), (255, 134, 204))
FAIRY_BULBS = [(x, y + 10, _BULB_COLORS[i % len(_BULB_COLORS)]) for i, (x, y) in enumerate(_FAIRY_WIRE[2:-1:4])]


def _fairy_lights(p):
    """Draw the string of coloured fairy lights.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    green = (52, 96, 64)
    for x, y in ((500, 204), (640, 206), (780, 204)):
        p.circle(OUT, (x, y - 1), 3.6)
    p.stroke(green, _FAIRY_WIRE, 2.4)
    for x, y, color in FAIRY_BULBS:
        p.rrect(green, (x - 3, y - 11, 6, 6), 1.5)
        p.ellipse(OUT, (x, y), 6.8, 8.8)
        p.ellipse(color, (x, y), 5.2, 7.2)
        p.ellipse(lighten(color, 0.6), (x - 1.6, y - 2.6), 1.6, 2.6)


def _crescent(c, r, c2, r2, n=28):
    """Find the outline of a crescent.

    It is the part of one circle that is not inside another. The second circle
    must cut the first.

    Args:
        c: The middle of the first circle, as (x, y).
        r: How far it is from there to its edge.
        c2: The middle of the second circle, as (x, y).
        r2: How far it is from there to its edge.
        n: How many steps to split each side of the outline into.

    Returns:
        The points round the crescent, in order, each as (x, y).
    """
    dx, dy = c2[0] - c[0], c2[1] - c[1]
    d = math.hypot(dx, dy)
    a = (r * r - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(r * r - a * a)
    mx, my = c[0] + a * dx / d, c[1] + a * dy / d
    tips = [(mx + h * dy / d, my - h * dx / d), (mx - h * dy / d, my + h * dx / d)]

    def angle(o, q):
        """Work out which way one point is from another.

        Args:
            o: The point to look from, as (x, y).
            q: The point to look at, as (x, y).

        Returns:
            The angle in degrees, from 0 to 360: 0 is right, 90 is down.
        """
        return math.degrees(math.atan2(q[1] - o[1], q[0] - o[0])) % 360

    a0, a1 = sorted(angle(c, q) for q in tips)
    b0, b1 = sorted(angle(c2, q) for q in tips)
    away = math.degrees(math.atan2(-dy, -dx)) % 360    # the side of the first circle the crescent is on
    outer = arc_points(*c, r, a0, a1, n) if a0 <= away <= a1 else arc_points(*c, r, a1, a0 + 360, n)
    inner = arc_points(*c2, r2, b1, b0, n) if b0 <= away <= b1 else arc_points(*c2, r2, b0 + 360, b1, n)
    if math.dist(outer[-1], inner[0]) > math.dist(outer[-1], inner[-1]):
        inner = inner[::-1]
    return outer + inner


def _paper_moon(p):
    """Draw the sleepy paper moon, and a star beside it.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x, y = 640, 274
    moon = (255, 236, 160)
    _hanger(p, 644, 194, 240)
    _hanger(p, 690, 194, 238)
    pts = _crescent((x, y), 38, (x + 16, y - 8), 32)
    p.poly(OUT, pts, round=TRIM)
    p.poly(moon, pts)
    p.stroke((255, 248, 214), arc_points(x, y, 31, 130, 230, n=10), 4)
    p.stroke(OUT, qbezier((x - 28, y - 4), (x - 22, y + 2), (x - 15, y - 3), n=6), 2.4)   # a sleepy eye
    p.ellipse((255, 150, 150, 150), (x - 24, y + 10), 5, 3.4)
    p.poly(OUT, star_points(690, 248, 13 + TRIM, 6 + TRIM * 0.5), round=1.5)
    p.poly((255, 214, 80), star_points(690, 248, 13, 6), round=1)


DISCO_SPARKS = [(592, 234), (692, 228), (690, 300), (594, 298)]


def _disco_ball(p):
    """Draw the disco ball.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x, y, r = 640, 264, 33
    _hanger(p, x, 194, 228)
    p.rrect(OUT, (x - 8, 225, 16, 10), 2)
    p.rrect((150, 156, 176), (x - 6, 227, 12, 6), 1.5)
    p.circle(OUT, (x, y), r + TRIM)
    p.circle((150, 160, 196), (x, y), r)
    tints = ((222, 230, 248), (190, 202, 232), (246, 200, 232), (186, 224, 252), WHITE, (206, 214, 240))
    rng = random.Random(4)
    for row in range(-4, 5):
        ty = y + row * 7.2
        half = math.sqrt(r * r - (row * 7.2) ** 2) - 2.5
        n = max(1, round(half * 2 / 8))
        step = half * 2 / n
        for i in range(n):
            tx = x - half + (i + 0.5) * step
            p.rrect(rng.choice(tints), (tx - step / 2 + 0.8, ty - 2.8, step - 1.6, 5.6), 1)
    p.ellipse(WHITE, (x - 13, y - 14), 8, 5, angle=-35)


# ---- a bed (on the floor on the left, at the back: the bowls go in front of it)

def _cushion(p):
    """Draw the pink cushion.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x, y = 373, 464
    pink, top = (238, 108, 150), (255, 160, 192)
    p.ellipse(OUT, (x, y), 66 + TRIM, 25 + TRIM)
    p.ellipse(pink, (x, y), 66, 25)
    p.ellipse(top, (x, y - 6), 58, 16)
    for a in range(0, 360, 60):
        p.stroke(darken(top, 0.14), [(x, y - 6), (x + 44 * math.cos(math.radians(a)),
                                                    y - 6 + 12 * math.sin(math.radians(a)))], 2.4, 0.8)
    p.ellipse(darken(pink, 0.18), (x, y - 6), 6, 4)
    p.ellipse(lighten(top, 0.5), (x - 30, y - 12), 12, 3.4, angle=-6)


def _basket(p):
    """Draw the basket, with a blue blanket in it.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x, y = 373, 446
    wicker, inside, light = (214, 162, 98), (156, 106, 58), (240, 204, 146)
    p.ellipse(OUT, (x, y), 72 + TRIM, 22 + TRIM)
    p.ellipse(wicker, (x, y), 72, 22)
    p.ellipse(inside, (x, y + 2), 62, 15)
    p.ellipse((112, 170, 232), (x - 6, y + 5), 50, 10)
    p.ellipse((156, 200, 246), (x - 14, y + 2), 22, 4)
    front = _oval(x, y, 72, 22, 0, 180, n=18) + _oval(x, y + 30, 64, 16, 180, 0, n=18)
    _shape(p, wicker, front, 2)
    for i in range(1, 3):
        p.stroke(darken(wicker, 0.16), _oval(x, y + 10 * i, 70 - 3 * i, 21 - 2 * i, 12, 168, n=14), 2)
    for k in range(-5, 6):
        bx = x + k * 12
        p.stroke(darken(wicker, 0.2), [(bx, y + 20 + abs(k) * 0.3 - (k * k) * 0.06 + 2),
                                       (bx - k * 0.9, y + 42 - (k * k) * 0.35)], 1.8)
    p.stroke(light, _oval(x, y, 72, 22, 0, 180, n=18), 6)
    p.stroke(darken(wicker, 0.1), _oval(x, y, 72, 22, 0, 180, n=18)[::2], 1.5)
    fold = [(x - 34, y + 14), (x + 4, y + 18), (x + 2, y + 34), (x - 30, y + 30)]   # the blanket hangs over the edge
    _shape(p, (112, 170, 232), fold, 3)
    for t in (0.33, 0.66):
        p.stroke(WHITE, [_between(fold[0], fold[1], t), _between(fold[3], fold[2], t)], 2)


def _hammock(p):
    """Draw the striped hammock.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    stripes = ((255, 120, 120), (255, 222, 110), (110, 196, 230), (255, 120, 120))
    for x in (308, 438):
        p.rrect(OUT, (x - 7.5, 368, 15, 120), 6)
        p.rrect(WOOD, (x - 5, 370.5, 10, 115), 4)
        p.ellipse(OUT, (x, 487), 15, 5.5)
        p.ellipse(darken(WOOD, 0.2), (x, 486), 12.5, 3.6)
        _ball(p, darken(WOOD, 0.1), (x, 368), 6)
    top = qbezier((322, 398), (373, 432), (424, 398), n=16)
    low = qbezier((322, 398), (373, 470), (424, 398), n=16)
    p.stroke(OUT, top + low[::-1] + top[:1], TRIM * 2)
    for i, color in enumerate(stripes):
        p.poly(color, qbezier((322, 398), (373, 432 + 38 * i / 4), (424, 398), n=16)
               + qbezier((322, 398), (373, 432 + 38 * (i + 1) / 4), (424, 398), n=16)[::-1])
    p.stroke(darken((255, 120, 120), 0.2), top, 3)
    for (px, py), (hx, hy) in (((308, 372), (322, 398)), ((438, 372), (424, 398))):
        p.stroke(ROPE, [(px, py), (hx, hy)], 3)
    p.ellipse(OUT, (348, 412), 18 + TRIM, 8 + TRIM, angle=12)    # a little pillow
    p.ellipse(WHITE, (348, 412), 18, 8, angle=12)


def _royal_bed(p):
    """Draw the royal bed, all velvet and gold.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x0, x1, x = 300, 446, 373
    velvet, dark = (196, 52, 86), (150, 34, 64)
    head = [(x0 + 8, 442), (x0 + 8, 384), (x - 30, 372), (x + 30, 372), (x1 - 8, 384), (x1 - 8, 442)]
    _shape(p, GOLD, head, 6)
    p.poly(velvet, [(x0 + 16, 440), (x0 + 16, 390), (x - 28, 380), (x + 28, 380), (x1 - 16, 390), (x1 - 16, 440)],
           round=4)
    for bx in (x - 30, x, x + 30):   # buttons on the velvet
        p.circle(GOLD, (bx, 402), 3)
    crown = [(x - 30, 374), (x - 36, 346), (x - 15, 360), (x, 338), (x + 15, 360), (x + 36, 346), (x + 30, 374)]
    _shape(p, GOLD, crown, 2.5)
    for cx, cy in ((x - 36, 344), (x, 336), (x + 36, 344)):
        _ball(p, (255, 238, 160), (cx, cy), 4.4)
    p.circle(OUT, (x, 364), 6.6)
    p.circle((232, 72, 72), (x, 364), 5)
    for fx in (x0 + 6, x1 - 6):
        _ball(p, GOLD, (fx, 482), 6)
    p.rrect(OUT, (x0 - 3, 435, x1 - x0 + 6, 49), 9)
    p.rrect(velvet, (x0, 438, x1 - x0, 43), 7)
    p.rrect(dark, (x0, 466, x1 - x0, 15), 6)
    p.stroke(GOLD, [(x0 + 6, 466), (x1 - 6, 466)], 4)
    p.rrect(OUT, (x0 + 2, 424, x1 - x0 - 4, 20), 9)
    p.rrect((255, 248, 236), (x0 + 4.5, 426.5, x1 - x0 - 9, 15), 7)
    p.ellipse(OUT, (x0 + 30, 426), 22 + TRIM, 9 + TRIM)
    p.ellipse(WHITE, (x0 + 30, 426), 22, 9)
    p.rrect(OUT, (x0 + 58, 429, x1 - x0 - 58, 24), 7)
    p.rrect((230, 92, 126), (x0 + 60.5, 431.5, x1 - x0 - 63, 19), 6)
    p.stroke(GOLD, [(x0 + 64, 450), (x1 - 6, 450)], 2.6)


# ---- a rug (on the floor, under the cats)

def _round_rug(p):
    """Draw the round rug, with a ring of white dots.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x, y = 640, 486
    p.ellipse(OUT, (x, y), 188 + TRIM, 33 + TRIM)
    for (rx, ry), color in zip(((188, 33), (162, 28), (132, 23), (100, 17), (66, 11)),
                               ((84, 168, 196), (252, 242, 216), (244, 132, 104), (252, 242, 216), (84, 168, 196))):
        p.ellipse(color, (x, y), rx, ry)
    for a in range(0, 360, 15):
        p.circle(WHITE, (x + 176 * math.cos(math.radians(a)), y + 31 * math.sin(math.radians(a))), 2.2)


def _fish_rug(p):
    """Draw the rug that is shaped like a fish.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x, y = 626, 488
    body, fin, belly = (255, 152, 66), (238, 108, 40), (255, 204, 128)
    tail = [(782, 488), (842, 462), (850, 488), (842, 514)]
    _shape(p, fin, tail, 4)
    _shape(p, fin, [(560, 462), (640, 452), (690, 462)], 4)
    p.ellipse(OUT, (x, y), 168 + TRIM, 31 + TRIM)
    p.ellipse(body, (x, y), 168, 31)
    p.ellipse(belly, (x + 10, y + 14), 130, 12)
    for i in range(6):
        sx = 540 + i * 44
        p.stroke(lighten(body, 0.3), qbezier((sx, y - 22), (sx + 18, y), (sx, y + 22)), 3)
    p.stroke(fin, qbezier((502, y - 26), (520, y), (502, y + 26)), 3.4)
    p.ellipse(WHITE, (482, y - 6), 10, 7)
    p.ellipse(OUT, (480, y - 6), 5.5, 4.4)
    p.stroke(OUT, qbezier((462, y + 8), (470, y + 14), (478, y + 9)), 2.2)


def _rainbow_rug(p):
    """Draw the rainbow rug, with a fringe front and back.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    back, front = 462, 516
    bx0, bx1, fx0, fx1 = 470, 810, 450, 830
    bands = ((236, 84, 84), (255, 156, 58), (255, 214, 64), (110, 196, 100), (90, 160, 236), (160, 120, 220))
    for x0, x1, y in ((bx0, bx1, back), (fx0, fx1, front)):   # fringes, back and front
        for i in range(25):
            fx = lerp(x0 + 6, x1 - 6, i / 24)
            p.stroke((250, 244, 228), [(fx, y), (fx, y + (8 if y == front else -6))], 2.2)
    p.poly(OUT, [(bx0, back), (bx1, back), (fx1, front), (fx0, front)], round=4 + TRIM)
    for i, color in enumerate(bands):
        t0, t1 = i / len(bands), (i + 1) / len(bands)
        p.poly(color, [(lerp(bx0, bx1, t0), back), (lerp(bx0, bx1, t1), back),
                       (lerp(fx0, fx1, t1), front), (lerp(fx0, fx1, t0), front)])
    p.stroke((255, 255, 255, 90), [(bx0 + 6, back + 8), (bx1 - 6, back + 8)], 3)


def _paw_print(p, x, y, s, color, flat=0.42):
    """Draw a paw print lying flat on the floor.

    It is one pad, and four toe beans beyond it.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        s: How big to draw it: 1 is its usual size.
        color: Its colour.
        flat: How much to squash it, as the rug is squashed: 1 is not at all.
    """
    p.ellipse(color, (x, y + 3 * s * flat), 7.2 * s, 6 * s * flat)
    for dx, dy in ((-8.4, -3.6), (-3.1, -8.6), (3.1, -8.6), (8.4, -3.6)):
        p.ellipse(color, (x + dx * s, y + dy * s * flat), 2.9 * s, 3.4 * s * flat)


def _paw_rug_at(p, x, y, rx, ry, flat, prints):
    """Draw a pink rug with a scalloped edge and paw prints on it.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        rx: Half its width.
        ry: Half its height.
        flat: How much it is squashed to lie on the floor: 1 is not at all.
        prints: Where the paw prints go: (across, down, how big) for each,
            measured from the middle.
    """
    edge, rim, field, paw = (255, 246, 240), (240, 132, 166), (255, 196, 212), (222, 92, 136)
    scallops = [(x + rx * math.cos(math.radians(a)), y + ry * math.sin(math.radians(a))) for a in range(0, 360, 10)]
    for c in scallops:
        p.ellipse(OUT, c, 10 + TRIM, 13 * flat + TRIM)
    for c in scallops:
        p.ellipse(edge, c, 10, 13 * flat)
    p.ellipse(rim, (x, y), rx, ry)
    p.ellipse(field, (x, y), rx - 12, ry - 14 * flat)
    for dx, dy, s in prints:
        _paw_print(p, x + dx, y + dy, s, paw, flat)


def _paw_rug(p):
    """Draw the paw rug as it lies in the room.

    The paw prints are where the cats do not sit on them: at both ends, between
    the cats, and in front of their feet.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    _paw_rug_at(p, 640, 490, 180, 29, 0.42,
                ((-158, 2, 1.3), (158, 2, 1.3), (0, -16, 1.5), (-58, 20, 1.25), (58, 20, 1.25)))


def _paw_rug_picture(p):
    """Draw the paw rug for its tile.

    It is the same rug seen from higher up, with no cats on it and bigger
    prints, so they show on a small tile.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    _paw_rug_at(p, 0, 0, 100, 60, 0.85, ((-66, 6, 1.7), (66, 6, 1.7), (0, -30, 1.7), (-32, 30, 1.7), (32, 30, 1.7)))


# ---- a toy (on the floor on the right)

def _yarn(p, c, r, color):
    """Draw a ball of yarn.

    Args:
        p: The Pen to draw with (see gfx.py).
        c: Its middle, as (x, y).
        r: How far it is from the middle to the edge.
        color: Its colour.
    """
    p.circle(OUT, c, r + TRIM)
    p.circle(color, c, r)
    x, y = c
    for a0, a1, bend in ((200, 340, (0, -r * 0.9)), (160, 20, (0, r * 0.3)), (250, 110, (-r * 0.6, 0))):
        def rim(a):
            """Find a spot just inside the edge of the ball.

            Args:
                a: Which way it is from the middle, in degrees: 0 is right, 90
                    is down.

            Returns:
                The spot, as (x, y).
            """
            return (x + (r - 2) * math.cos(math.radians(a)), y + (r - 2) * math.sin(math.radians(a)))
        p.stroke(darken(color, 0.2), qbezier(rim(a0), (x + bend[0], y + bend[1]), rim(a1), n=10), 1.8)


def _yarn_basket(p):
    """Draw the basket of yarn, with knitting needles in it.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x, y = 912, 476
    wicker = (214, 162, 98)
    for (nx, ny), (tx, ty) in (((930, 470), (962, 424)), ((940, 472), (976, 436))):   # knitting needles
        p.stroke(OUT, [(nx, ny), (tx, ty)], 5)
        p.stroke((176, 184, 206), [(nx, ny), (tx, ty)], 2.6)
        _ball(p, (255, 120, 168), (tx, ty), 4)
    p.ellipse(OUT, (x, y), 48 + TRIM, 14 + TRIM)
    p.ellipse((156, 106, 58), (x, y), 48, 14)
    for c, r, color in (((894, 466), 17, (255, 128, 170)), ((930, 464), 16, (100, 170, 240)),
                        ((912, 450), 15, (255, 212, 80))):
        _yarn(p, c, r, color)
    front = _oval(x, y, 48, 14, 0, 180, n=14) + _oval(x, y + 26, 42, 11, 180, 0, n=14)
    _shape(p, wicker, front, 2)
    p.stroke(darken(wicker, 0.16), _oval(x, y + 12, 46, 13, 12, 168, n=12), 2)
    p.stroke((240, 204, 146), _oval(x, y, 48, 14, 0, 180, n=14), 5)
    p.stroke((255, 128, 170), bezier((878, 474), (862, 486), (870, 506), (852, 508), n=14), 2.6)   # a loose end


def _scratching_post(p):
    """Draw the scratching post, with a ball hanging from it.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    rope, carpet, top = (226, 192, 130), (226, 206, 180), (90, 176, 188)
    p.rrect(OUT, (861, 489, 106, 20), 8)
    p.rrect(carpet, (863.5, 491.5, 101, 15), 6)
    p.rrect(OUT, (899, 370, 30, 122), 4)
    p.rrect(rope, (901.5, 372, 25, 118), 3)
    for yy in range(378, 490, 7):
        p.stroke(darken(rope, 0.2), [(902, yy + 3), (926, yy - 1)], 1.8)
    p.rrect(OUT, (871, 356, 86, 20), 8)
    p.rrect(top, (873.5, 358.5, 81, 15), 6)
    p.stroke(OUT, [(946, 374), (950, 414)], 1.6)
    _ball(p, (255, 120, 168), (950, 420), 8)
    p.circle(lighten((255, 120, 168), 0.5), (947, 417), 2.4)


def _fish_tank(p):
    """Draw the fish tank, on its little stand.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x0, x1 = 862, 966
    p.rrect(OUT, (x0 - 6, 450, x1 - x0 + 12, 14), 4)
    p.rrect(WOOD, (x0 - 3.5, 452.5, x1 - x0 + 7, 9), 3)
    for lx in (x0, x1 - 12):
        p.rrect(OUT, (lx - 1, 462, 14, 46), 3)
        p.rrect(darken(WOOD, 0.12), (lx + 1.5, 462, 9, 43), 2)
    p.rrect(OUT, (x0, 376, x1 - x0, 78), 7)
    p.rrect((226, 244, 255), (x0 + 3, 379, x1 - x0 - 6, 72), 5)
    p.rrect((112, 192, 242), (x0 + 3, 390, x1 - x0 - 6, 61), 4)
    for i in range(14):
        p.circle(((255, 206, 64), (255, 150, 190), WHITE, (160, 220, 140))[i % 4], (x0 + 9 + i * 6.8, 446), 3.6)
    for wx, h in ((x0 + 16, 38), (x0 + 24, 28), (x1 - 18, 34)):
        p.stroke((70, 166, 98), qbezier((wx, 446), (wx + 9, 446 - h * 0.6), (wx - 2, 446 - h)), 4, 2)
    p.stamp(lambda px: icon("fish", px), (x0 + 42, 410), 34)
    p.stamp(lambda px: icon("fish", px, flip=True), (x1 - 30, 430), 26)
    for bx, by, r in ((x0 + 70, 404, 3), (x0 + 74, 396, 2.2), (x0 + 30, 398, 2.4)):
        p.circle(WHITE, (bx, by), r)
    p.stroke((255, 255, 255, 170), [(x0 + 10, 384), (x0 + 10, 410)], 3)
    p.rrect(OUT, (x0 - 4, 371, x1 - x0 + 8, 10), 3)
    p.rrect((70, 78, 108), (x0 - 1.5, 373.5, x1 - x0 + 3, 5), 2)


def _cat_tower(p):
    """Draw the cat tower, with a cosy bed on the top.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    carpet, post = (96, 176, 190), (230, 200, 146)

    def board(x, y, w):
        """Draw one of the tower's shelves.

        Args:
            x: Its left end.
            y: Its top.
            w: How long it is.
        """
        p.rrect(OUT, (x - 2.5, y - 2.5, w + 5, 17), 7)
        p.rrect(carpet, (x, y, w, 12), 5)
        p.stroke(lighten(carpet, 0.3), [(x + 8, y + 3), (x + w - 8, y + 3)], 2.4)

    def pillar(x, y0, y1):
        """Draw one of the tower's posts, wound round with rope.

        Args:
            x: Its middle, across.
            y0: Its top.
            y1: Its bottom.
        """
        p.rrect(OUT, (x - 9, y0, 18, y1 - y0), 3)
        p.rrect(post, (x - 6.5, y0, 13, y1 - y0), 2)
        for yy in range(round(y0) + 5, round(y1) - 2, 6):
            p.stroke(darken(post, 0.2), [(x - 6, yy + 2), (x + 6, yy - 1)], 1.6)

    pillar(880, 444, 496)
    pillar(948, 444, 496)
    pillar(930, 392, 438)
    board(858, 494, 112)
    board(864, 432, 104)
    board(888, 380, 80)
    p.stroke(OUT, [(898, 446), (898, 470)], 1.6)
    _ball(p, (255, 206, 64), (898, 476), 7)
    p.ellipse(OUT, (930, 362), 34 + TRIM, 14 + TRIM)   # a cosy bed on the top
    p.ellipse(carpet, (930, 362), 34, 14)
    p.ellipse(darken(carpet, 0.25), (930, 358), 26, 7)
    p.ellipse((255, 236, 200), (930, 360), 20, 4.4)
    p.rrect(OUT, (918, 372, 24, 10), 2)
    p.rrect(post, (920, 372, 20, 8), 1)


# ---- outside, on the branch and the porch

def _swing(p):
    """Draw the swing, with flowers on its ropes.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    flowers = ((255, 150, 190), (255, 232, 120), WHITE, (190, 160, 255))
    for (tx, ty), (bx, by) in (((1156, 240), (1160, 470)), ((1232, 230), (1228, 470))):
        p.stroke(OUT, [(tx, ty), (bx, by)], 6)
        p.stroke(ROPE, [(tx, ty), (bx, by)], 3)
        p.ellipse(OUT, (tx, ty), 7.5, 6.5)
        p.ellipse(ROPE, (tx, ty), 5, 4)
        for i, t in enumerate((0.4, 0.62, 0.84)):
            fx, fy = _between((tx, ty), (bx, by), t)
            _blossom(p, fx, fy, 0.75, flowers[(i + (tx > 1200)) % len(flowers)], i * 30)
    _shape(p, WOOD, [(1144, 467), (1244, 467), (1244, 480), (1144, 480)], 3)
    p.stroke(lighten(WOOD, 0.25), [(1150, 470), (1238, 470)], 2.4)


def _bird_house(p):
    """Draw the bird house, and a little bird come to visit.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    x = 1182
    body, roof, bird = (120, 182, 232), (232, 96, 80), (255, 210, 76)
    _shape(p, darken(WOOD, 0.1), [(x - 32, 226), (x + 32, 226), (x + 32, 233), (x - 32, 233)], 2)
    _shape(p, body, [(x - 25, 228), (x + 25, 228), (x + 25, 186), (x, 168), (x - 25, 186)], 2)
    _shape(p, roof, [(x - 36, 192), (x, 158), (x + 36, 192), (x + 30, 199), (x, 171), (x - 30, 199)], 2.5)
    p.circle(OUT, (x, 202), 9.5)
    p.circle((70, 46, 40), (x, 202), 7.5)
    _ball(p, WOOD, (x, 218), 3)
    bx, by = 1236, 214                              # a little bird, come to visit
    p.ellipse(OUT, (bx, by), 13 + TRIM, 10 + TRIM)
    p.circle(OUT, (bx + 9, by - 9), 8 + TRIM)
    p.poly(OUT, [(bx - 10, by - 2), (bx - 24, by - 8), (bx - 20, by + 4)], round=TRIM)
    p.poly(bird, [(bx - 10, by - 2), (bx - 24, by - 8), (bx - 20, by + 4)], round=0.5)
    p.ellipse(bird, (bx, by), 13, 10)
    p.circle(bird, (bx + 9, by - 9), 8)
    p.ellipse(darken(bird, 0.15), (bx - 2, by + 1), 7, 4.5, angle=-15)
    p.poly((255, 140, 50), [(bx + 15, by - 11), (bx + 24, by - 8), (bx + 15, by - 5)], round=0.8)
    p.circle(OUT, (bx + 11, by - 11), 1.8)
    p.ellipse((255, 150, 150, 140), (bx + 8, by - 5), 3, 2)


def _telescope(p):
    """Draw the telescope, standing on the porch.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    brass, band = (230, 176, 72), (176, 118, 40)
    y = PORCH[1] - 486    # it stands on the porch: everything is measured from a floor at 486
    for fx, fy in ((1052, 488), (1084, 490), (1114, 488)):
        p.stroke(OUT, [(1084, 444 + y), (fx, fy + y)], 7)
        p.stroke(darken(WOOD, 0.25), [(1084, 444 + y), (fx, fy + y)], 4)
    tube = [(1046, 462 + y), (1128, 408 + y)]
    p.stroke(OUT, tube, 16 + 2 * TRIM, 24 + 2 * TRIM)
    p.stroke(brass, tube, 16, 24)
    p.stroke(lighten(brass, 0.4), [(1052, 455 + y), (1120, 410 + y)], 3)
    for t in (0.3, 0.62):
        m = _between(*tube, t)
        p.stroke(band, [(m[0] - 5.5 - t * 2, m[1] - 8 - t * 3), (m[0] + 5.5 + t * 2, m[1] + 8 + t * 3)], 4)
    p.ellipse(OUT, (1130, 407 + y), 6 + TRIM, 13 + TRIM, angle=-33)
    p.ellipse((170, 220, 250), (1130, 407 + y), 6, 13, angle=-33)
    p.ellipse(WHITE, (1129, 402 + y), 1.8, 3.6, angle=-33)
    _shape(p, band, [(1036, 462 + y), (1046, 456 + y), (1052, 466 + y), (1042, 472 + y)], 2)
    _ball(p, darken(brass, 0.25), (1084, 440 + y), 6)


def _slide(p):
    """Draw the slide, from the end of the porch right down to the grass.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    red, shine = (238, 92, 78), (255, 152, 130)
    top = PORCH[1] + 4
    path = bezier((1126, top), (1200, top + 2), (1204, 600), (1272, 690), n=28)
    p.rrect(OUT, (1193, 520, 14, 176), 4)
    p.rrect(darken(WOOD, 0.1), (1195.5, 520, 9, 173), 3)
    p.stroke(OUT, path, 42)
    p.stroke(darken(red, 0.22), path, 36)
    p.stroke(red, path, 27)
    p.stroke(shine, path[:-2], 8)
    for hx in (1124, 1140):   # handles to hold at the top
        handle = qbezier((hx - 4, top - 2), (hx - 6, top - 34), (hx + 10, top - 30))
        p.stroke(OUT, handle, 7)
        p.stroke((255, 206, 64), handle, 3.6)


# ---- bowls for food and water (on the floor, in front of the bed)
#
# Each set is a food bowl and a water bowl, side by side. They stand empty
# until the cats are fed: then kibble tumbles into one, water pours into the
# other, and the cats come over to eat (see the treehouse in scenes.py).
# Every set is the same shape, so the cats know where to sit to eat.

BOWLS = {"food": (350, 504), "water": (446, 504)}   # the middle of each bowl's rim
EAT_SEATS = ((350, 498), (446, 498))   # where the cats sit to eat (their feet): each behind its bowl
BOWL_RIM = (25, 8)       # the rim of a bowl: half its width, and half its depth
BOWL_HOLE = (20.5, 5.2)  # the hole in the middle of the rim: half its width and depth
BOWL_FOOT = (29, 6, 14)  # the foot of a bowl: half its width and depth, and how far under the rim it is
KIBBLE = 14              # how many pieces of kibble fill the food bowl
KIBBLE_COLORS = ((178, 108, 58), (208, 144, 80), (152, 92, 50))
WATER = (104, 184, 244)

# Where each piece of kibble lies in the food bowl, measured from the middle
# of its rim: the bottom of the bowl first, then up to the top of the heap.
KIBBLE_SPOTS = ((-12, 2.6), (-5, 3.2), (2, 3.2), (9, 2.8), (15, 1.8),
                 (-9, -0.4), (-2, 0.2), (5, 0.2), (12, -0.6),
                 (-6, -3.2), (1, -3.6), (8, -3.2),
                 (-2, -6.4), (4, -6.8))


def _fish_band(p, x, y):
    """Draw little orange fish swimming round a bowl.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: The middle of the bowl's rim, across.
        y: The middle of the bowl's rim, down.
    """
    for dx, dy in ((-15, 12), (0, 14.5), (15, 12)):
        p.stamp(lambda px: icon("fish", px), (x + dx, y + dy), 13)


def _paw_band(p, x, y):
    """Draw white paw prints round a bowl.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: The middle of the bowl's rim, across.
        y: The middle of the bowl's rim, down.
    """
    for dx, dy in ((-15, 12), (0, 14.2), (15, 12)):
        px, py = x + dx, y + dy
        p.ellipse(WHITE, (px, py + 1.6), 3.3, 2.6)
        for tx, ty in ((-3.4, -1.5), (-1.2, -3.4), (1.2, -3.4), (3.4, -1.5)):
            p.circle(WHITE, (px + tx, py + ty), 1.25)


def _gem_band(p, x, y, gem):
    """Draw a jewel on a golden bowl, and a twinkle either side of it.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: The middle of the bowl's rim, across.
        y: The middle of the bowl's rim, down.
        gem: The colour of the jewel.
    """
    p.ellipse(OUT, (x, y + 14), 4.6, 4)
    p.ellipse(gem, (x, y + 14), 3.4, 2.9)
    p.circle(lighten(gem, 0.6), (x - 1.2, y + 12.9), 1)
    for dx, dy, r in ((-15, 11.5, 5), (15, 11.5, 4)):
        p.poly(WHITE, star_points(x + dx, y + dy, r, r * 0.28, n=4), round=0.4)


# Each set: (the food bowl, the water bowl). Each bowl: the colour of its
# outside, its rim, its inside, and the pattern on its front (or None).
_BOWL_LOOKS = {
    "plain_bowls": (dict(body=(236, 98, 88), rim=(255, 140, 124), inside=(255, 196, 180), band=None),
                    dict(body=(76, 150, 226), rim=(122, 186, 246), inside=(196, 228, 255), band=None)),
    "fish_bowls": (dict(body=(250, 244, 230), rim=(70, 186, 196), inside=(236, 246, 246), band=_fish_band),
                   dict(body=(250, 244, 230), rim=(70, 186, 196), inside=(236, 246, 246), band=_fish_band)),
    "paw_bowls": (dict(body=(242, 128, 170), rim=(255, 176, 204), inside=(255, 226, 236), band=_paw_band),
                  dict(body=(150, 128, 226), rim=(192, 174, 246), inside=(234, 228, 255), band=_paw_band)),
    "golden_bowls": (dict(body=(246, 188, 50), rim=(255, 222, 110), inside=(255, 240, 186),
                          band=lambda p, x, y: _gem_band(p, x, y, (232, 64, 96))),
                     dict(body=(246, 188, 50), rim=(255, 222, 110), inside=(255, 240, 186),
                          band=lambda p, x, y: _gem_band(p, x, y, (70, 150, 240)))),
}


def _bowl(p, x, y, look, lip_only=False):
    """Draw one empty bowl, seen from a little above.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: The middle of its rim, across.
        y: The middle of its rim, down.
        look: Its colours and its pattern (see _BOWL_LOOKS).
        lip_only: True for just the near half of its rim. Drawn again over the
            kibble or the water, it makes them sit down inside the bowl.
    """
    (rx, ry), (mx, my), (bx, by, depth) = BOWL_RIM, BOWL_HOLE, BOWL_FOOT
    body, rim = look["body"], look["rim"]
    lip = _oval(x, y, rx, ry, 0, 180, n=16) + _oval(x, y + 0.6, mx, my, 180, 0, n=16)
    if lip_only:
        p.poly(rim, lip)
    else:
        side = _oval(x, y, rx, ry, 180, 360, n=16) + _oval(x, y + depth, bx, by, 0, 180, n=16)
        _shape(p, body, side, 1.5)
        p.poly(darken(body, 0.14), _oval(x, y + depth, bx, by, 0, 180, n=14)
               + _oval(x, y + depth - 3.5, bx - 0.6, by, 180, 0, n=14))   # a shadow along the foot
        p.stroke((255, 255, 255, 120), [(x - rx + 4.5, y + 5), (x - bx + 6.5, y + depth + 1)], 3.4)
        if look["band"]:
            look["band"](p, x, y)
        p.ellipse(rim, (x, y), rx, ry)
        p.ellipse(darken(look["inside"], 0.2), (x, y + 0.6), mx, my)       # the inside, going down...
        p.ellipse(look["inside"], (x + 1, y + 2), mx - 5.5, my - 2.2)       # ...to the bottom
        p.stroke(lighten(rim, 0.55), _oval(x, y, rx - 2.4, ry - 1.4, 196, 252, n=6), 2)
    p.stroke(darken(body, 0.32), _oval(x, y, rx, ry, 10, 170, n=14), 1.4)   # where the rim meets the side


def _bowl_set(key, lip_only=False):
    """Make the painter for a set of bowls: both of them, side by side.

    Args:
        key: The name of the set (see _BOWL_LOOKS).
        lip_only: True for just the near half of each bowl's rim (see _bowl).

    Returns:
        The painter: a function that draws them, given a Pen.
    """
    def paint(p):
        """Draw the two bowls, empty (or just their lips).

        Args:
            p: The Pen to draw with (see gfx.py).
        """
        for (x, y), look in zip(BOWLS.values(), _BOWL_LOOKS[key]):
            _bowl(p, x, y, look, lip_only)
    return paint


def _kibble(p, x, y, color):
    """Draw one piece of kibble.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        color: Its colour.
    """
    p.ellipse(darken(color, 0.38), (x, y), 3.9, 3.3)
    p.ellipse(color, (x, y), 3.1, 2.5)
    p.circle(lighten(color, 0.45), (x - 1, y - 0.9), 0.9)


def _food(p, x, y, pieces):
    """Draw the kibble in a bowl.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: The middle of the bowl's rim, across.
        y: The middle of the bowl's rim, down.
        pieces: How many pieces of kibble there are.
    """
    for i, (dx, dy) in enumerate(KIBBLE_SPOTS[:pieces]):
        _kibble(p, x + dx, y + dy, KIBBLE_COLORS[i % len(KIBBLE_COLORS)])


def _water(p, x, y, level):
    """Draw the water in a bowl.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: The middle of the bowl's rim, across.
        y: The middle of the bowl's rim, down.
        level: How full it is, from 0 (empty) to 1 (full).
    """
    if level <= 0:
        return
    k = 0.55 + 0.45 * level
    cx, cy = x, y + 0.6 + (1 - level) * 2.6
    p.ellipse(darken(WATER, 0.12), (cx, cy), BOWL_HOLE[0] * k, BOWL_HOLE[1] * k)
    p.ellipse(WATER, (cx, cy + 0.6 * k), BOWL_HOLE[0] * k - 1.2, BOWL_HOLE[1] * k - 0.8)
    p.ellipse(lighten(WATER, 0.4), (cx - 5 * k, cy - 0.6 * k), 7 * k, 1.5 * k)
    p.stroke(WHITE, [(cx + 6 * k, cy - 1.2 * k), (cx + 11 * k, cy - 1.6 * k)], 1.4)


def _bowls_picture(key):
    """Make the painter for the tile of a set of bowls.

    The water bowl is behind and the food bowl in front, both full, so they look
    like bowls for a cat.

    Args:
        key: The name of the set (see _BOWL_LOOKS).

    Returns:
        The painter: a function that draws them, given a Pen.
    """
    food, water = _BOWL_LOOKS[key]

    def paint(p):
        """Draw the two bowls, both full.

        Args:
            p: The Pen to draw with (see gfx.py).
        """
        for (x, y), look, full in (((34, 0), water, lambda p, x, y: _water(p, x, y, 1)),
                                   ((0, 15), food, lambda p, x, y: _food(p, x, y, KIBBLE))):
            _bowl(p, x, y, look)
            full(p, x, y)
            _bowl(p, x, y, look, lip_only=True)
    return paint


@lru_cache(maxsize=None)
def bowl_lips(key):
    """Make the near half of the rim of each bowl in a set (see _bowl).

    It is drawn over what is in the bowls.

    Args:
        key: The name of the set (see _BOWL_LOOKS).

    Returns:
        The picture, and where its top left corner goes on the board.
    """
    painter = _BOWL_LIPS[key]
    x, y, w, h = _paint_box(painter)
    p = Pen(w, h, origin=(x, y), edge=_BOWL_LOOKS[key][0]["rim"])
    painter(p)
    return p.finish(), (x, y)


@lru_cache(maxsize=None)
def bowl_food(pieces):
    """Make the kibble in the food bowl, kept for reuse.

    Args:
        pieces: How many pieces of kibble there are.

    Returns:
        The picture, and where its top left corner goes on the board.
    """
    x, y = BOWLS["food"]
    box = (x - BOWL_HOLE[0] - 6, y - 12, 2 * BOWL_HOLE[0] + 12, 20)
    p = Pen(box[2], box[3], origin=box[:2], edge=KIBBLE_COLORS[0])
    _food(p, x, y, pieces)
    return p.finish(), box[:2]


@lru_cache(maxsize=None)
def bowl_water(level):
    """Make the water in the water bowl, kept for reuse.

    As a new picture is kept for every level that is asked for, ask for just a
    few (as _draw_bowls does in scenes.py).

    Args:
        level: How full it is, from 0 (empty) to 1 (full).

    Returns:
        The picture, and where its top left corner goes on the board.
    """
    x, y = BOWLS["water"]
    box = (x - BOWL_HOLE[0] - 2, y - 6, 2 * BOWL_HOLE[0] + 4, 14)
    p = Pen(box[2], box[3], origin=box[:2], edge=WATER)
    _water(p, x, y, level)
    return p.finish(), box[:2]


@lru_cache(maxsize=None)
def kibble_piece(i):
    """Make one piece of kibble on its own, tumbling into the bowl.

    Args:
        i: Which piece. The colours take turns.

    Returns:
        The picture.
    """
    p = Pen(10, 9, edge=OUT)
    _kibble(p, 5, 4.5, KIBBLE_COLORS[i % len(KIBBLE_COLORS)])
    return p.finish()


# Feeding time: a bag of kibble pops up and tips over the food bowl, and a
# jug over the water bowl. Each is drawn standing up, and is turned round
# its middle to pour. For each: where its middle is on the board, how far it
# turns to pour (in degrees: more than 0 is anticlockwise), and where the
# kibble or the water comes out, measured from its middle when standing up.
BAG = ((322, 446), -125, (0, -21))
JUG = ((494, 444), 55, (-26, -17))


@lru_cache(maxsize=None)
def food_bag():
    """Make a little paper bag of kibble, with a fish on it.

    Returns:
        The picture.
    """
    p = Pen(60, 64, edge=OUT)
    paper, band = (255, 220, 140), (236, 100, 84)
    _shape(p, paper, [(12, 12), (48, 12), (52, 58), (8, 58)], 4)
    p.poly(band, [(12.6, 16), (47.4, 16), (48.2, 25), (11.8, 25)])
    p.stroke(lighten(paper, 0.5), [(15, 30), (13.6, 52)], 3)
    p.ellipse(OUT, (30, 11), 19 + TRIM, 5 + TRIM)
    p.ellipse((120, 74, 44), (30, 11), 19, 5)                  # the open top, with kibble peeping out
    for dx, dy, i in ((-8, 9.6, 0), (-1, 8.8, 1), (6, 9.4, 2), (2, 11.4, 0)):
        _kibble(p, 30 + dx, dy, KIBBLE_COLORS[i])
    p.stamp(lambda px: icon("fish", px), (31, 41), 30)
    return p.finish()


@lru_cache(maxsize=None)
def jug():
    """Make a round blue jug of water.

    Returns:
        The picture.
    """
    p = Pen(64, 60, edge=OUT)
    blue, light = (96, 168, 236), (170, 214, 250)
    handle = arc_points(46, 32, 12, -80, 80, n=14)
    p.stroke(OUT, handle, 6 + 2 * TRIM)
    p.stroke(blue, handle, 6)
    _shape(p, blue, [(6, 13), (16, 15), (40, 15), (38, 22)], 2)   # the spout
    p.ellipse(OUT, (32, 36), 20 + TRIM, 20 + TRIM)
    p.ellipse(blue, (32, 36), 20, 20)
    p.rrect(OUT, (17 - TRIM, 12 - TRIM, 30 + 2 * TRIM, 14 + TRIM), 5)
    p.rrect(blue, (17, 12, 30, 14), 4)
    p.ellipse((70, 140, 214), (32, 13), 14, 3.6)                   # the water inside, at the top
    p.ellipse(light, (22, 32), 4.5, 9, angle=20)
    p.circle(WHITE, (24, 46), 2.4)
    return p.finish()


@lru_cache(maxsize=None)
def water_stream(start, end):
    """Make the water pouring from the jug into the bowl.

    Args:
        start: Where it pours from on the board, as (x, y).
        end: Where it lands on the board, as (x, y).

    Returns:
        The picture, and where its top left corner goes on the board.
    """
    (x0, y0), (x1, y1) = start, end
    path = qbezier((x0, y0), (x0 - 6, (y0 + y1) / 2 - 6), (x1, y1), n=14)
    box = (min(x0, x1) - 14, y0 - 6, abs(x1 - x0) + 28, y1 - y0 + 12)
    p = Pen(box[2], box[3], origin=box[:2], edge=WATER)
    p.stroke(darken(WATER, 0.1), path, 7, 5)
    p.stroke(WATER, path, 5, 3.6)
    p.stroke(lighten(WATER, 0.55), [(x + 1, y) for x, y in path[1:-3]], 1.6, 1.0)
    return p.finish(), box[:2]


_THINGS = {
    "fish_picture": _fish_picture, "rainbow_picture": _rainbow_picture,
    "yarn_picture": _yarn_picture, "cats_picture": _cats_picture,
    "lantern": _lantern, "fairy_lights": _fairy_lights, "paper_moon": _paper_moon, "disco_ball": _disco_ball,
    "cushion": _cushion, "basket": _basket, "hammock": _hammock, "royal_bed": _royal_bed,
    "round_rug": _round_rug, "fish_rug": _fish_rug, "rainbow_rug": _rainbow_rug, "paw_rug": _paw_rug,
    "yarn_basket": _yarn_basket, "scratching_post": _scratching_post, "fish_tank": _fish_tank,
    "cat_tower": _cat_tower,
    "swing": _swing, "bird_house": _bird_house, "telescope": _telescope, "slide": _slide,
    "plain_bowls": _bowl_set("plain_bowls"), "fish_bowls": _bowl_set("fish_bowls"),
    "paw_bowls": _bowl_set("paw_bowls"), "golden_bowls": _bowl_set("golden_bowls"),
}
_BOWL_LIPS = {key: _bowl_set(key, lip_only=True) for key in _BOWL_LOOKS}

# A few things are long and thin. On a tile, just the best part of them is
# shown, so they are not tiny: (x, y, w, h) on the board.
_TILE_FRAMES = {
    "fairy_lights": (494, 194, 152, 78),
    "lantern": (612, 226, 56, 90),
    "paper_moon": (596, 228, 112, 90),
    "disco_ball": (600, 220, 80, 84),
    "swing": (1136, 330, 116, 158),
}
_FLAT = ("round_rug", "fish_rug", "rainbow_rug", "paw_rug")   # rugs lie flat: a tile shows them from higher up



def _slide_picture(p):
    """Draw the slide for its tile.

    The slide in the treehouse runs down off the porch, which would not show on
    a tile, so the tile has a playground slide of its own, seen from the side: a
    ladder, a little platform at the top, and the red chute curving down to the
    ground.

    Args:
        p: The Pen to draw with (see gfx.py).
    """
    red, shine, gold = (238, 92, 78), (255, 152, 130), (255, 206, 64)
    for a, b in (((70, 28), (70, 118)), ((124, 74), (124, 118))):   # the legs
        p.stroke(OUT, [a, b], 11)
        p.stroke(darken(WOOD, 0.12), [a, b], 6)
    rails = (((10, 118), (40, 22)), ((30, 118), (60, 22)))
    for i in range(1, 7):                                            # the ladder
        t = i / 7
        rung = [_between(*rails[0], t), _between(*rails[1], t)]
        p.stroke(OUT, rung, 8)
        p.stroke(WOOD, rung, 4)
    for a, b in rails:
        p.stroke(OUT, [a, b], 10)
        p.stroke(WOOD, [a, b], 5.5)
    for hx in (46, 64):                                              # handles to hold
        handle = qbezier((hx, 22), (hx - 4, 0), (hx + 12, 4))
        p.stroke(OUT, handle, 7)
        p.stroke(gold, handle, 3.6)
    chute = bezier((74, 24), (116, 26), (118, 104), (176, 108), n=28)
    p.stroke(OUT, chute, 34)
    p.stroke(darken(red, 0.22), chute, 28)
    p.stroke(red, chute, 20)
    p.stroke(shine, chute[:-2], 6)
    _shape(p, darken(WOOD, 0.08), [(36, 20), (80, 20), (80, 30), (36, 30)], 3)   # the platform at the top


# A few things have a picture of their own for their tile, drawn anywhere.
_TILE_PICTURES = {"slide": _slide_picture, "paw_rug": _paw_rug_picture}
_TILE_PICTURES.update({key: _bowls_picture(key) for key in _BOWL_LOOKS})   # (the bowls are full on their tiles)

# How each light glows: [(x, y, how big, colour)], and where a disco ball twinkles.
GLOWS = {
    "lantern": [(640, 280, 200, (255, 214, 120))],
    "paper_moon": [(628, 278, 220, (255, 238, 170))],
    "fairy_lights": [(x, y, 40, color) for x, y, color in FAIRY_BULBS],
    "disco_ball": [(640, 264, 150, (226, 214, 255))],
}


@lru_cache(maxsize=None)
def _paint_box(painter):
    """Find the room a picture takes up.

    It is found by drawing it on a big sheet and seeing where the paint went, so
    nothing is ever cut off.

    Args:
        painter: What draws the picture: a function given a Pen.

    Returns:
        The room it takes up on the board, as (x, y, width, height).
    """
    x0, y0 = -100, -100
    p = Pen(W + 200, H + 200, origin=(x0, y0), ss=1)
    painter(p)
    box = p.surf.get_bounding_rect()
    return (box.x + x0 - 2, box.y + y0 - 2, box.w + 4, box.h + 4)


def _thing_box(key):
    """Find the room something for the treehouse takes up.

    Args:
        key: The name of the thing (see THINGS in treehouse.py).

    Returns:
        The room it takes up on the board, as (x, y, width, height).
    """
    return _paint_box(_THINGS[key])


@lru_cache(maxsize=None)
def thing(key):
    """Make something for the treehouse, as it looks in the room.

    Args:
        key: The name of the thing (see THINGS in treehouse.py).

    Returns:
        The picture, and where its top left corner goes on the board.
    """
    x, y, w, h = _thing_box(key)
    p = Pen(w, h, origin=(x, y), edge=OUT)
    _THINGS[key](p)
    return p.finish(), (x, y)


@lru_cache(maxsize=None)
def thing_icon(key, w, h):
    """Make a picture of something for the treehouse, for its tile.

    Wallpaper shows a rounded swatch of its pattern.

    Args:
        key: The name of the thing (see THINGS in treehouse.py).
        w: How wide it can be, in pixels.
        h: How high it can be, in pixels.

    Returns:
        The picture, as big as will fit.
    """
    if key in _WALLPAPERS:
        x0, y0, sw, sh = SWATCH
        scale = min(w / sw, h / sh)
        p = Pen(sw, sh, scale=scale, origin=(x0, y0), edge=OUT)
        p.rrect(OUT, SWATCH, 14)
        frame = p.finish()
        p = Pen(sw, sh, scale=scale, origin=(x0, y0))
        _WALLPAPERS[key](p, SWATCH)
        paper = p.finish()
        p = Pen(sw, sh, scale=scale, origin=(x0, y0), edge=WHITE)
        p.rrect(WHITE, (x0 + 3, y0 + 3, sw - 6, sh - 6), 11)
        paper.blit(p.finish(), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        frame.blit(paper, (0, 0))
        return frame
    painter = _TILE_PICTURES.get(key, _THINGS[key])
    x0, y0, bw, bh = _TILE_FRAMES.get(key) or _paint_box(painter)
    stretch = 2.2 if key in _FLAT and key not in _TILE_PICTURES else 1.0
    scale = min(w / bw, h / (bh * stretch), 1.3)
    p = Pen(bw, bh, scale=scale * stretch, origin=(x0, y0), edge=OUT)
    painter(p)
    img = p.finish()
    if stretch != 1.0:   # drawn big, then squeezed from side to side, as if seen from higher up
        img = pygame.transform.smoothscale(img, (min(w, round(bw * scale)), img.get_height()))
    return img


@lru_cache(maxsize=None)
def bubble(size):
    """Make the sparkle that shows where something can go in the treehouse.

    It is a round white bubble with a golden sparkle in it.

    Args:
        size: How big it is across, in pixels.

    Returns:
        The picture.
    """
    p = Pen(48, 48, scale=size / 48, edge=WHITE)
    p.circle((255, 255, 255, 120), (24, 24), 23.5)
    p.circle((255, 190, 60), (24, 24), 18.5)
    p.circle(WHITE, (24, 24), 16)
    p.poly((255, 176, 40), star_points(24, 24.5, 12, 3.2, n=4), round=0.6)
    p.poly((255, 206, 90), star_points(32, 15.5, 4.4, 1.3, n=4), round=0.3)
    return p.finish()


@lru_cache(maxsize=None)
def spot_ring(w, h):
    """Make the soft, glowing edge round the spot chosen in the treehouse.

    Args:
        w: How wide it is, in pixels.
        h: How high it is, in pixels.

    Returns:
        The picture.
    """
    ss = 2
    surf = pygame.Surface((w * ss, h * ss), pygame.SRCALPHA)
    surf.fill((255, 250, 220, 0))
    for color, width, inset in (((255, 198, 70, 90), 18, 0), ((255, 198, 70, 170), 10, 4),
                                ((255, 250, 224, 255), 4, 7)):
        pygame.draw.rect(surf, color, (inset * ss, inset * ss, (w - 2 * inset) * ss, (h - 2 * inset) * ss),
                         width * ss, border_radius=(20 - inset) * ss)
    img = pygame.transform.smoothscale(surf, (w, h))
    return img.convert_alpha() if pygame.display.get_surface() is not None else img


# ============================================================== uh-oh!
# The pictures for the "Uh-oh!" moments on the adventure (see dangers.py),
# moved about by uh_oh.py. Soft and round, never frightening: no faces on
# the troubles themselves, only on the friends who turn up at the end.

SNOW_EDGE = (86, 108, 150)          # the outline of snowy things, as on the snowman icon
LILY_PAD = (96, 186, 104)
FROG = (122, 200, 92)
SQUIRREL = (206, 128, 70)
TWIG = (128, 88, 56)
CARROT = (255, 140, 50)
RAINBOW = ((246, 112, 122), (255, 170, 92), (255, 222, 104), (132, 206, 120), (104, 168, 238), (172, 132, 228))


def _puffy(p, x, y, s, fill, edge, shine, belly):
    """Draw a soft cloud, 200 x 90 at its usual size.

    It has an outline, a darker underside, the body, and lighter puffs on top
    where the light catches it.

    Args:
        p: The Pen to draw with (see gfx.py).
        x: Its middle, across.
        y: Its middle, down.
        s: How big to draw it: 1 is its usual size.
        fill: The colour of the body.
        edge: The colour of the outline.
        shine: The colour of the lighter puffs.
        belly: The colour of the underside.
    """
    puffs = ((-62, 8, 30), (-26, -12, 40), (20, -18, 44), (62, 0, 32))
    base = (x - 88 * s, y + 4 * s, 176 * s, 34 * s)
    for color, grow, lift in ((edge, 2.6, 0), (belly, 0, 0), (fill, -1.5 * s, 6 * s)):
        for dx, dy, r in puffs:
            p.circle(color, (x + dx * s, y + dy * s - lift), r * s + grow)
        p.rrect(color, (base[0] - grow, base[1] - grow - lift, base[2] + 2 * grow, base[3] + 2 * grow),
                17 * s + grow)
    for dx, dy, r in puffs:
        p.circle(shine, (x + (dx - r * 0.18) * s, y + (dy - r * 0.24) * s - 6 * s), r * 0.6 * s)


@lru_cache(maxsize=None)
def rain_cloud(w, pale=0):
    """Make the Sunny Meadow's rain cloud.

    Args:
        w: How wide it is, in pixels.
        pale: How pale it is, from 0 (grey-blue and full of rain) to 10 (nearly
            white, all rained out).

    Returns:
        The picture.
    """
    fill = mix((152, 168, 206), (238, 243, 252), pale / 10)
    edge = mix((84, 98, 140), (150, 166, 204), pale / 10)
    p = Pen(200, 112, scale=w / 200, edge=edge)
    _puffy(p, 100, 68, 1.0, fill, edge, lighten(fill, 0.4), darken(fill, 0.13))
    return p.finish()


@lru_cache(maxsize=None)
def night_cloud(w):
    """Make the cloud that hides the moon on Starry Hill.

    It has a silver lining where the moon shines on its edge.

    Args:
        w: How wide it is, in pixels.

    Returns:
        The picture.
    """
    fill = (104, 110, 168)
    p = Pen(200, 112, scale=w / 200, edge=(176, 182, 230))
    _puffy(p, 100, 68, 1.0, fill, (176, 182, 230), (122, 128, 186), (88, 92, 148))
    return p.finish()


@lru_cache(maxsize=None)
def puff(r, color=WHITE):
    """Make a small round puff of cloud or snow.

    Args:
        r: How far it is from the middle to the edge of its biggest lump.
        color: Its colour.

    Returns:
        The picture.
    """
    p = Pen(4 * r, 4 * r, edge=darken(color, 0.3))
    for dx, dy, k in ((-0.55, 0.2, 0.7), (0.5, 0.25, 0.72), (0, -0.2, 1.0)):
        p.circle(darken(color, 0.3), (2 * r + dx * r, 2 * r + dy * r), r * k + 2)
    for dx, dy, k in ((-0.55, 0.2, 0.7), (0.5, 0.25, 0.72), (0, -0.2, 1.0)):
        p.circle(color, (2 * r + dx * r, 2 * r + dy * r), r * k)
    p.circle(lighten(color, 0.5), (2 * r - 0.25 * r, 2 * r - 0.45 * r), r * 0.4)
    return p.finish()


@lru_cache(maxsize=None)
def ripple(rx):
    """Make a ring spreading out on the water.

    Args:
        rx: How far it is from the middle to the edge, across.

    Returns:
        The picture.
    """
    ry = rx * 0.3
    p = Pen(2 * rx + 8, 2 * ry + 8, edge=WHITE, ss=2)
    pts = [(rx + 4 + rx * math.cos(a), ry + 4 + ry * math.sin(a)) for a in (i * math.tau / 60 for i in range(61))]
    p.stroke((255, 255, 255, 190), pts, 3)
    return p.finish()


@lru_cache(maxsize=None)
def raindrop():
    """Make a falling drop of rain.

    Returns:
        The picture.
    """
    edge, fill = (70, 132, 206), (132, 190, 248)
    p = Pen(14, 20, edge=edge)
    p.poly(edge, [(7, 0.6), (12.6, 12), (1.4, 12)], round=0.6)
    p.circle(edge, (7, 13.4), 6)
    p.poly(fill, [(7, 3.2), (10.6, 12), (3.4, 12)], round=0.4)
    p.circle(fill, (7, 13.4), 4.4)
    p.ellipse(WHITE, (5.4, 12.6), 1.3, 2.2, angle=20)
    return p.finish()


@lru_cache(maxsize=None)
def sunbeam(w, h, lean=0.0):
    """Make a shaft of sunlight, narrow at the top and fading lower down.

    The middle of its top is `w` / 2 in from the right of the picture.

    Args:
        w: How wide it is at the bottom.
        h: How long it is.
        lean: How far it slants to the left: so many pixels across for each one
            down, as the light of a sun high up on the right does.

    Returns:
        The picture.
    """
    ss = 2
    full = w + lean * h
    img = pygame.Surface((round(full * ss), h * ss), pygame.SRCALPHA)
    img.fill((255, 236, 150, 0))
    for y in range(h * ss):
        u = y / (h * ss - 1)
        mid = (full - w / 2 - lean * u * h) * ss
        half = lerp(w * 0.24, w * 0.5, u) * ss
        for inset, alpha, color in ((0, 175, (255, 232, 130)), (0.4, 250, (255, 248, 196))):   # brighter in the middle
            a = round(alpha * (1 - u) ** 0.75 * min(1.0, u * 10 + 0.3))
            pygame.draw.line(img, (*color, a), (mid - half * (1 - inset), y), (mid + half * (1 - inset), y))
    img = pygame.transform.smoothscale(img, (round(full), h))
    return img.convert_alpha() if pygame.display.get_surface() is not None else img


@lru_cache(maxsize=None)
def rainbow(r):
    """Make a rainbow, to arch over the path.

    Args:
        r: How far it is from the middle to the outside of the red.

    Returns:
        The picture. The rainbow stands on the bottom of it.
    """
    band = r * 0.075
    p = Pen(2 * r + 8, r + 8, edge=WHITE)
    cx, cy = r + 4, r + 4
    p.stroke((255, 255, 255, 150), arc_points(cx, cy, r - 2.5 * band, 180, 360, n=48), band * 6 + 6)
    for i, color in enumerate(RAINBOW):
        p.stroke(color, arc_points(cx, cy, r - (i + 0.5) * band, 180, 360, n=48), band + 0.8)
    return p.finish()


@lru_cache(maxsize=None)
def log_end(r):
    """Make the round end of a hollow log.

    It has bark round the edge, the rings of the tree, and the hole a squirrel
    lives in. A crack and a knot in the bark show it turning as it rolls.

    Args:
        r: How far it is from the middle to the edge.

    Returns:
        The picture.
    """
    bark, wood, ring = (150, 104, 66), (236, 196, 140), (206, 158, 100)
    size = 2 * r + 8
    c = (size / 2, size / 2)
    p = Pen(size, size, edge=OUT)
    p.circle(OUT, c, r + 2.8)
    p.circle(bark, c, r)
    for a in range(0, 360, 40):                       # the rough edge of the bark
        x, y = c[0] + math.cos(math.radians(a)) * r * 0.93, c[1] + math.sin(math.radians(a)) * r * 0.93
        p.circle(darken(bark, 0.16), (x, y), r * 0.05)
    p.circle(darken(wood, 0.3), c, r * 0.8 + 1.6)
    p.circle(wood, c, r * 0.8)
    for k in (0.66, 0.53):
        p.stroke(ring, arc_points(c[0], c[1], r * k, 0, 360, n=40), 2.2)
    p.stroke(ring, arc_points(c[0] + 2, c[1] - 1, r * 0.72, 200, 320, n=12), 1.8)
    p.stroke(darken(ring, 0.15), [(c[0] + r * 0.4, c[1] - r * 0.06), (c[0] + r * 0.76, c[1] - r * 0.14)], 2.6, 1.2)
    p.circle(OUT, c, r * 0.38 + 2.4)
    p.circle((92, 60, 42), c, r * 0.38)
    p.circle((64, 40, 30), (c[0] + r * 0.05, c[1] + r * 0.06), r * 0.3)
    p.ellipse(darken(bark, 0.3), (c[0] - r * 0.86, c[1] + r * 0.3), r * 0.1, r * 0.14, angle=20)
    return p.finish()


@lru_cache(maxsize=None)
def log_side(r):
    """Make the rest of the log, going back from its round end.

    It is a bark tube seen from a little to one side. The round end goes on top,
    at the middle of the bottom-left circle of this picture.

    Args:
        r: How far it is from the middle of its round end to the edge.

    Returns:
        The picture.
    """
    bark = (150, 104, 66)
    dx, dy = r * 0.62, -r * 0.4                       # how far back the other end is
    w, h = 2 * r + dx + 8, 2 * r - dy + 8
    a = (r + 4, h - r - 4)                            # the middle of the near end...
    b = (a[0] + dx, a[1] + dy)                        # ...and of the far end
    p = Pen(w, h, edge=OUT)
    p.stroke(OUT, [a, b], 2 * r + 5.6)
    p.stroke(bark, [a, b], 2 * r)
    p.stroke(lighten(bark, 0.14), [(a[0], a[1] - r * 0.72), (b[0], b[1] - r * 0.72)], r * 0.22)
    for k in (-0.4, 0.15, 0.6):
        p.stroke(darken(bark, 0.2), [(a[0] + dx * 0.3 + r * k * 0.3, a[1] + dy * 0.3 - r * 0.86 + abs(k) * 4),
                                     (b[0] + r * k * 0.3, b[1] - r * 0.86 + abs(k) * 4)], 2.2)
    return p.finish()


@lru_cache(maxsize=None)
def squirrel(wave=0):
    """Make a friendly squirrel, sitting up and facing us.

    Args:
        wave: 1 to have a paw up, waving hello, or 0 to have it down.

    Returns:
        The picture.
    """
    fur, light, dark = SQUIRREL, (255, 232, 196), darken(SQUIRREL, 0.2)
    p = Pen(96, 96, edge=OUT)
    tail = bezier((56, 84), (96, 80), (92, 30), (66, 18), n=20)
    widths = [lerp(14, 26, i / 20) for i in range(21)]
    p.stroke(OUT, tail, [w + 5.6 for w in widths])
    p.stroke(fur, tail, widths)
    p.stroke(lighten(fur, 0.25), tail[8:], [w * 0.45 for w in widths[8:]])
    for s in (-1, 1):                                  # ears
        ear = [(40 + 13 * s, 22), (40 + 18 * s, 6), (40 + 4 * s, 16)]
        p.poly(OUT, ear, round=2.4 + 2.6)
        p.poly(fur, ear, round=2.4)
        p.poly((255, 186, 170), [(40 + 13 * s, 20), (40 + 16 * s, 11), (40 + 8 * s, 17)], round=1)
    p.ellipse(OUT, (40, 66), 20 + 2.6, 22 + 2.6)
    p.ellipse(fur, (40, 66), 20, 22)
    p.ellipse(light, (40, 70), 12, 15)
    for s in (-1, 1):                                  # feet
        p.ellipse(OUT, (40 + 11 * s, 87), 8 + 2.4, 4.5 + 2.4)
        p.ellipse(dark, (40 + 11 * s, 87), 8, 4.5)
    arms = [[(30, 60), (26, 72)], [(50, 60), (54, 72)]] if not wave else [[(30, 60), (26, 72)], [(52, 58), (64, 42)]]
    for arm in arms:
        p.stroke(OUT, arm, 8.4 + 5.2)
    for arm in arms:
        p.stroke(fur, arm, 8.4)
    p.circle(OUT, (40, 34), 17 + 2.6)
    p.circle(fur, (40, 34), 17)
    p.ellipse(light, (40, 41), 10, 8)
    for s in (-1, 1):
        p.ellipse(EYE, (40 + 7 * s, 31), 3.2, 4)
        p.circle(WHITE, (40 + 7 * s - 1.1, 29.4), 1.3)
        p.ellipse((255, 140, 150, 130), (40 + 11.5 * s, 38), 3.4, 2.2)
    p.ellipse(OUT, (40, 37.4), 2.6, 1.9)
    p.stroke(OUT, qbezier((36.4, 40.4), (40, 43.6), (43.6, 40.4)), 1.6)
    return p.finish()


@lru_cache(maxsize=None)
def lily_pad(rx, flower=False):
    """Make a lily pad seen from above, with the little notch they have.

    Args:
        rx: How far it is from the middle to the edge, across.
        flower: True for a pink flower on it.

    Returns:
        The picture.
    """
    ry = rx * 0.42
    w, h = 2 * rx + 8, 2 * ry + (rx * 0.7 if flower else 0) + 8
    cx, cy = w / 2, h - ry - 4
    pts = [(cx, cy)] + [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a)))
                        for a in range(-58, 245, 8)]
    edge = darken(LILY_PAD, 0.36)
    p = Pen(w, h, edge=edge)
    p.poly(edge, pts, round=2.4)
    p.poly(LILY_PAD, pts)
    p.ellipse(lighten(LILY_PAD, 0.22), (cx - rx * 0.16, cy - ry * 0.18), rx * 0.62, ry * 0.5)
    for a in (110, 160, 210, 20, 65):
        p.stroke(darken(LILY_PAD, 0.12), [(cx, cy), (cx + rx * 0.78 * math.cos(math.radians(a)),
                                                   cy + ry * 0.78 * math.sin(math.radians(a)))], 1.4)
    if flower:
        fx, fy = cx + rx * 0.28, cy - ry * 0.3
        for tilt in (-34, -12, 12, 34):
            p.ellipse((236, 120, 160), (fx + tilt * 0.22, fy - rx * 0.2), rx * 0.11 + 1.4, rx * 0.25 + 1.4, angle=tilt)
        for tilt in (-34, -12, 12, 34):
            p.ellipse((255, 176, 206), (fx + tilt * 0.22, fy - rx * 0.2), rx * 0.11, rx * 0.25, angle=tilt)
        p.circle((255, 222, 104), (fx, fy - rx * 0.06), rx * 0.08)
    return p.finish()


@lru_cache(maxsize=None)
def frog(hop=False, puff_size=0):
    """Make a happy frog, facing us.

    Args:
        hop: True to stretch its legs out, as in the middle of a jump.
        puff_size: How much its throat is blown up for a croak, from 0 to 4.

    Returns:
        The picture.
    """
    body, belly, dark = FROG, (226, 244, 176), darken(FROG, 0.2)
    p = Pen(80, 76, edge=OUT)
    if hop:
        for s in (-1, 1):
            leg = [(40 + 14 * s, 58), (40 + 26 * s, 68), (40 + 30 * s, 74)]
            p.stroke(OUT, leg, 9 + 5.2)
            p.stroke(body, leg, 9)
    else:
        for s in (-1, 1):
            p.ellipse(OUT, (40 + 22 * s, 62), 13 + 2.6, 9 + 2.6)
            p.ellipse(body, (40 + 22 * s, 62), 13, 9)
    p.ellipse(OUT, (40, 50), 25 + 2.6, 20 + 2.6)
    for s in (-1, 1):
        p.circle(OUT, (40 + 13 * s, 30), 10.5 + 2.6)
    p.ellipse(body, (40, 50), 25, 20)
    for s in (-1, 1):
        p.circle(body, (40 + 13 * s, 30), 10.5)
    p.ellipse(belly, (40, 57), 15, 11)
    for s in (-1, 1):                                  # front feet, eyes and cheeks
        p.ellipse(OUT, (40 + 10 * s, 68), 6.5 + 2.4, 4 + 2.4)
        p.ellipse(dark, (40 + 10 * s, 68), 6.5, 4)
        p.circle(WHITE, (40 + 13 * s, 30), 7)
        p.circle(EYE, (40 + 13.6 * s, 31), 4.4)
        p.circle(WHITE, (40 + 12.4 * s, 29.2), 1.6)
        p.ellipse((255, 130, 140, 140), (40 + 17 * s, 46), 4, 2.6)
    if puff_size:
        r = 4 + 2.4 * puff_size
        p.circle(OUT, (40, 52 + r * 0.4), r + 2.2)
        p.circle((250, 238, 190), (40, 52 + r * 0.4), r)
        p.circle(WHITE, (40 - r * 0.35, 52 - r * 0.05), r * 0.3)
    p.stroke(OUT, qbezier((29, 44), (40, 52), (51, 44)), 2.2)
    return p.finish()


@lru_cache(maxsize=None)
def snowball(r):
    """Make a big round snowball, lit from the top left.

    Its lumps are a picture of their own (snowball_lumps), so that they can turn
    as it rolls while the light stays where it is.

    Args:
        r: How far it is from the middle to the edge.

    Returns:
        The picture.
    """
    size = 2 * r + 8
    c = size / 2
    p = Pen(size, size, edge=SNOW_EDGE)
    p.circle(SNOW_EDGE, (c, c), r + 2.8)
    p.circle((214, 228, 248), (c, c), r)
    p.circle(WHITE, (c - r * 0.12, c - r * 0.14), r * 0.86)
    p.ellipse((255, 255, 255), (c - r * 0.4, c - r * 0.42), r * 0.2, r * 0.13, angle=-35)
    return p.finish()


@lru_cache(maxsize=None)
def snowball_lumps(r):
    """Make the lumps and bumps on a snowball, which turn as it rolls.

    Args:
        r: How far it is from the middle of the snowball to the edge.

    Returns:
        The picture, the same size as the snowball's.
    """
    size = 2 * r + 8
    c = size / 2
    p = Pen(size, size, edge=(200, 214, 236))
    for a, d, k in ((20, 0.55, 0.13), (110, 0.62, 0.1), (200, 0.5, 0.12), (290, 0.6, 0.09), (250, 0.2, 0.08)):
        x, y = c + math.cos(math.radians(a)) * r * d, c + math.sin(math.radians(a)) * r * d
        p.ellipse((200, 214, 236), (x, y), r * k, r * k * 0.8, angle=a)
        p.ellipse((236, 244, 254), (x - r * k * 0.25, y - r * k * 0.25), r * k * 0.55, r * k * 0.45, angle=a)
    return p.finish()


@lru_cache(maxsize=None)
def snow_block(w, h):
    """Make one block of snow for the little wall on Snowy Mountain.

    Args:
        w: How wide it is.
        h: How high it is.

    Returns:
        The picture. It is a little bigger than the block, for the outline.
    """
    p = Pen(w + 6, h + 6, edge=SNOW_EDGE)
    p.rrect(SNOW_EDGE, (0.4, 0.4, w + 5.2, h + 5.2), 8)
    p.rrect((206, 222, 246), (3, 3, w, h), 6)
    p.rrect(WHITE, (3, 3, w, h * 0.72), 6)
    p.rrect((255, 255, 255), (6, 5.5, w * 0.45, 3.4), 1.7)
    return p.finish()


@lru_cache(maxsize=None)
def snowman(r, wave=0):
    """Make a friendly snowman with a carrot nose and a woolly hat.

    Args:
        r: How far it is from the middle of his round body to its edge.
        wave: 1 to have his twig arm up, waving, or 0 to have it down.

    Returns:
        The picture. The middle of his body is `r` up from the bottom of it (and
        a little for the outline), and halfway across.
    """
    head = r * 0.6
    w, h = 4.4 * r, 2 * r + 2 * head + head * 0.9
    cx, base = w / 2, h - 3
    by, hy = base - r, base - 2 * r - head + r * 0.24       # the middles of body and head
    p = Pen(w, h, edge=SNOW_EDGE)
    arms = [[(cx - r * 0.8, by - r * 0.3), (cx - r * 1.65, by - r * 0.72)],
            [(cx + r * 0.8, by - r * 0.3), (cx + r * 1.6, by - r * (1.5 if wave else 0.7))]]
    for (x0, y0), (x1, y1) in arms:
        p.stroke(TWIG, [(x0, y0), (x1, y1)], r * 0.09 + 2)
        mx, my = lerp(x0, x1, 0.7), lerp(y0, y1, 0.7)     # a little twig off each arm
        p.stroke(TWIG, [(mx, my), (mx + (x1 - x0) * 0.12, my - r * 0.24)], r * 0.06 + 1.6)
    for c, rr in (((cx, by), r), ((cx, hy), head)):
        p.circle(SNOW_EDGE, c, rr + 2.8)
    for c, rr in (((cx, by), r), ((cx, hy), head)):
        p.circle((214, 228, 248), c, rr)
        p.circle(WHITE, (c[0] - rr * 0.12, c[1] - rr * 0.14), rr * 0.86)
    for dy in (-0.25, 0.15, 0.55):                    # coal buttons
        p.circle(OUT, (cx, by + r * dy), r * 0.07 + 0.8)
    scarf = (232, 82, 92)
    p.rrect(darken(scarf, 0.3), (cx - head * 0.95, hy + head * 0.62, head * 1.9, head * 0.42), head * 0.2)
    p.rrect(scarf, (cx - head * 0.9, hy + head * 0.66, head * 1.8, head * 0.32), head * 0.16)
    p.rrect(darken(scarf, 0.3), (cx + head * 0.3, hy + head * 0.8, head * 0.36, head * 0.85), head * 0.14)
    p.rrect(scarf, (cx + head * 0.34, hy + head * 0.84, head * 0.28, head * 0.77), head * 0.12)
    hat = (88, 140, 220)
    p.ellipse(darken(hat, 0.3), (cx, hy - head * 0.62), head * 0.78, head * 0.5, arc=(180, 360))
    p.ellipse(hat, (cx, hy - head * 0.6), head * 0.72, head * 0.45, arc=(180, 360))
    p.rrect(WHITE, (cx - head * 0.82, hy - head * 0.72, head * 1.64, head * 0.26), head * 0.13)
    p.circle(darken(hat, 0.3), (cx, hy - head * 1.12), head * 0.2 + 1.4)
    p.circle(WHITE, (cx, hy - head * 1.12), head * 0.2)
    for s in (-1, 1):
        p.circle(OUT, (cx + head * 0.32 * s, hy - head * 0.1), head * 0.1 + 0.4)
        p.circle(WHITE, (cx + head * 0.32 * s - head * 0.03, hy - head * 0.14), head * 0.035)
        p.ellipse((255, 140, 150, 130), (cx + head * 0.56 * s, hy + head * 0.22), head * 0.14, head * 0.09)
    p.poly(CARROT, [(cx - head * 0.04, hy + head * 0.02), (cx + head * 0.62, hy + head * 0.16),
                    (cx - head * 0.02, hy + head * 0.26)], round=1)
    p.stroke(OUT, qbezier((cx - head * 0.3, hy + head * 0.36), (cx, hy + head * 0.56),
                          (cx + head * 0.3, hy + head * 0.36)), max(1.4, head * 0.06))
    return p.finish()


@lru_cache(maxsize=None)
def firefly(size, wings=0):
    """Make a little firefly with a glowing tail.

    Args:
        size: How big it is across, in pixels.
        wings: 0 or 1. Going from one to the other flaps them.

    Returns:
        The picture.
    """
    p = Pen(32, 32, scale=size / 32, edge=(255, 240, 150))
    up = 4 if wings else 0
    for s in (-1, 1):
        p.ellipse((240, 248, 255, 200), (16 + 5 * s, 11 + up * 0.5), 5, 7 - up * 0.6, angle=s * (30 + up * 6))
    p.circle((255, 236, 120), (16, 21), 6.2)
    p.circle((255, 252, 214), (15.2, 20), 3)
    p.ellipse((84, 72, 72), (16, 13.5), 4.4, 4.8)
    p.circle((84, 72, 72), (16, 8.6), 3.6)
    for s in (-1, 1):
        p.stroke((84, 72, 72), [(16 + 1.2 * s, 6), (16 + 3.6 * s, 2.4)], 1)
    return p.finish()


def _mark_sun(p, c):
    """Draw the mark for the Sunny Meadow: a little sun.

    Args:
        p: The Pen to draw with (see gfx.py).
        c: Its three colours: the main one, a light one and a dark one.
    """
    p.circle(c[0], (24, 24), 11)
    for i in range(8):
        a = math.radians(i * 45)
        p.stroke(c[0], [(24 + math.cos(a) * 15, 24 + math.sin(a) * 15),
                        (24 + math.cos(a) * 20.5, 24 + math.sin(a) * 20.5)], 3.6)
    p.circle(c[1], (20.5, 20.5), 3.4)


def _mark_log(p, c):
    """Draw the mark for the Whispering Woods: the end of a log.

    Args:
        p: The Pen to draw with (see gfx.py).
        c: Its three colours: the main one, a light one and a dark one.
    """
    p.circle(c[2], (24, 24), 19)
    p.circle(c[0], (24, 24), 15)
    p.stroke(c[2], arc_points(24, 24, 10, 0, 360, n=24), 1.8)
    p.circle(c[2], (24, 24), 5)


def _mark_pad(p, c):
    """Draw the mark for Sparkle River: a lily pad.

    Args:
        p: The Pen to draw with (see gfx.py).
        c: Its three colours: the main one, a light one and a dark one.
    """
    pts = [(24, 26)] + [(24 + 20 * math.cos(math.radians(a)), 26 + 14 * math.sin(math.radians(a)))
                        for a in range(-60, 245, 10)]
    p.poly(c[2], pts, round=2)
    p.poly(c[0], pts)
    p.ellipse(c[1], (20, 23), 9, 5)


def _mark_block(p, c):
    """Draw the mark for Snowy Mountain: a block of snow.

    Args:
        p: The Pen to draw with (see gfx.py).
        c: Its three colours: the main one, a light one and a dark one.
    """
    p.rrect(c[2], (5, 10, 38, 28), 7)
    p.rrect(c[0], (8, 13, 32, 22), 5)
    p.rrect(c[1], (11, 15, 14, 3.6), 1.8)


def _mark_firefly(p, c):
    """Draw the mark for Starry Hill: a firefly.

    Args:
        p: The Pen to draw with (see gfx.py).
        c: Its three colours: the main one, a light one and a dark one.
    """
    for s in (-1, 1):
        p.ellipse(c[1], (24 + 8 * s, 16), 7, 9, angle=s * 32)
    p.circle(c[0], (24, 31), 10)
    p.circle(c[2], (24, 17), 6.5)
    p.circle(c[2], (24, 9.5), 5)


_MARKS = {"meadow": (_mark_sun, ((255, 200, 60), (255, 244, 190), (214, 150, 40))),
          "woods": (_mark_log, ((236, 196, 140), (255, 236, 200), (150, 104, 66))),
          "river": (_mark_pad, (LILY_PAD, lighten(LILY_PAD, 0.3), darken(LILY_PAD, 0.36))),
          "mountain": (_mark_block, ((158, 204, 248), WHITE, SNOW_EDGE)),   # icy blue, to stand out on white
          "night": (_mark_firefly, ((255, 226, 90), (240, 244, 255), (96, 84, 84)))}


@lru_cache(maxsize=None)
def danger_mark(key, lit, size):
    """Make one of the small marks that fill up as an Uh-oh! is put right.

    They are at the top of the screen: a sunbeam, a log, a lily pad, a snow
    block or a firefly. Each is grey until its puzzle is solved, like the paws.

    Args:
        key: The key of the land (see LANDS in config.py).
        lit: True once its puzzle is solved.
        size: How big it is across, in pixels.

    Returns:
        The picture.
    """
    painter, colors = _MARKS[key]
    if not lit:
        colors = ((222, 228, 238), (236, 240, 246), (196, 204, 220))
    p = Pen(48, 48, scale=size / 48, edge=colors[2])
    painter(p, colors)
    return p.finish()

"""Drawing helpers: smooth shapes, cached text, and a little animation maths."""

import math
import os

import pygame

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
FONT_FILE = os.path.join(ASSETS, "FredokaOne-Regular.ttf")


# ---------------------------------------------------------------- maths

def clamp(x, lo=0.0, hi=1.0):
    """Keep a number within limits.

    Args:
        x: The number.
        lo: The smallest it may be.
        hi: The biggest it may be.

    Returns:
        The number itself, or the nearest limit if it is outside them.
    """
    return lo if x < lo else hi if x > hi else x


def lerp(a, b, t):
    """Find the number part of the way from one number to another.

    Args:
        a: The number at the start (when `t` is 0).
        b: The number at the end (when `t` is 1).
        t: How far along, from 0 to 1.

    Returns:
        The number in between.
    """
    return a + (b - a) * t


def mix(c1, c2, t):
    """Blend two colours.

    Args:
        c1: The first colour.
        c2: The second colour.
        t: How much of the second colour, from 0 (none) to 1 (all).

    Returns:
        The blended colour, as (red, green, blue).
    """
    return tuple(round(lerp(c1[i], c2[i], t)) for i in range(3))


def lighten(color, t=0.25):
    """Make a colour lighter.

    Args:
        color: The colour, as (red, green, blue), each from 0 to 255.
        t: How much lighter, from 0 (no change) to 1 (white).

    Returns:
        The lighter colour, as (red, green, blue).
    """
    return mix(color, (255, 255, 255), t)


def darken(color, t=0.25):
    """Make a colour darker.

    Args:
        color: The colour, as (red, green, blue), each from 0 to 255.
        t: How much darker, from 0 (no change) to 1 (black).

    Returns:
        The darker colour, as (red, green, blue).
    """
    return mix(color, (0, 0, 0), t)


def ease_out(t):
    """Make a movement start fast and slow down gently at the end.

    Args:
        t: How much of the time has gone, from 0 to 1.

    Returns:
        How much of the movement is done, from 0 to 1.
    """
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    """Make a movement start gently and stop gently.

    Args:
        t: How much of the time has gone, from 0 to 1.

    Returns:
        How much of the movement is done, from 0 to 1.
    """
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out_back(t):
    """Make a movement overshoot a little, then settle.

    This is good for things that pop in.

    Args:
        t: How much of the time has gone, from 0 to 1.

    Returns:
        How much of the movement is done, from 0 to 1, and a little more than 1
        on the way.
    """
    t = clamp(t)
    return 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2


def bezier(p0, p1, p2, p3, n=24):
    """Find points along a smooth curve that is steered by two others.

    Args:
        p0: The point the curve starts from.
        p1: The point it sets off towards, without reaching it.
        p2: The point it comes in from, without reaching it.
        p3: The point it ends at.
        n: How many steps to split it into.

    Returns:
        The points, in order, each as (x, y): one more than `n`.
    """
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
        pts.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return pts


def qbezier(p0, p1, p2, n=12):
    """Find points along a smooth curve that is steered by one other.

    Args:
        p0: The point the curve starts from.
        p1: The point that pulls the curve towards it.
        p2: The point it ends at.
        n: How many steps to split it into.

    Returns:
        The points, in order, each as (x, y): one more than `n`.
    """
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return pts


def arc_points(cx, cy, r, start, end, n=16):
    """Find points along a circle, or part of one.

    Angles are in degrees: 0 is right, 90 is down.

    Args:
        cx: The middle of the circle, across.
        cy: The middle of the circle, down.
        r: How far it is from the middle to the edge.
        start: The angle to start from.
        end: The angle to end at.
        n: How many steps to split it into.

    Returns:
        The points, in order, each as (x, y): one more than `n`.
    """
    return [(cx + r * math.cos(math.radians(lerp(start, end, i / n))),
             cy + r * math.sin(math.radians(lerp(start, end, i / n))))
            for i in range(n + 1)]


def star_points(cx, cy, r_out, r_in, n=5, turn=-90):
    """Find the corners of a star.

    Args:
        cx: The middle of the star, across.
        cy: The middle of the star, down.
        r_out: How far it is from the middle to each tip.
        r_in: How far it is from the middle to each corner between the tips.
        n: How many tips it has.
        turn: The angle of the first tip, in degrees: -90 points straight up.

    Returns:
        The corners, in order, each as (x, y).
    """
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(turn + i * 180 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _quad(a, b, ra, rb):
    """Turn a thick line into a four-cornered shape.

    Args:
        a: The point it starts from.
        b: The point it ends at.
        ra: Half its width at the start.
        rb: Half its width at the end.

    Returns:
        The four corners, or None if the line has no length.
    """
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    if d < 1e-6:
        return None
    nx, ny = -dy / d, dx / d
    return [(a[0] + nx * ra, a[1] + ny * ra), (b[0] + nx * rb, b[1] + ny * rb),
            (b[0] - nx * rb, b[1] - ny * rb), (a[0] - nx * ra, a[1] - ny * ra)]


# ------------------------------------------------------------------ pen

class Pen:
    """Draws smooth pictures.

    pygame's own shapes have jagged edges, so the Pen draws everything several
    times too big and shrinks the result. You give it sizes in ordinary units
    and it handles the scaling. `edge` should be the colour of the picture's
    outline: it stops a dark fringe appearing when the picture is shrunk.
    A colour with a fourth number (0-255) is see-through.
    """

    def __init__(self, w, h, scale=1.0, origin=(0, 0), edge=(0, 0, 0), ss=3):
        """Take a clean sheet, big enough for the picture.

        Args:
            w: How wide the picture is, in ordinary units.
            h: How high the picture is, in ordinary units.
            scale: How many pixels each unit takes up in the finished picture.
            origin: Which point is at the picture's top left corner.
            edge: The colour of the picture's outline.
            ss: How many times too big everything is drawn, before it is shrunk.
                More is smoother, but slower.
        """
        self.out_w = max(1, round(w * scale))
        self.out_h = max(1, round(h * scale))
        self.ss = ss
        self.k = scale * ss
        self.ox, self.oy = origin
        self.surf = pygame.Surface((self.out_w * ss, self.out_h * ss), pygame.SRCALPHA)
        self.surf.fill((edge[0], edge[1], edge[2], 0))

    def _pt(self, p):
        """Turn a point in ordinary units into a point on the big sheet.

        Args:
            p: The point, as (x, y).

        Returns:
            The point on the big sheet, as (x, y).
        """
        return ((p[0] - self.ox) * self.k, (p[1] - self.oy) * self.k)

    def _paint(self, color, box, draw):
        """Put a shape on the sheet, blending it if it is see-through.

        A see-through shape is drawn on a sheet of its own first, so that no
        part of it is painted twice.

        Args:
            color: The colour. A fourth number less than 255 makes it
                see-through.
            box: The part of the big sheet it covers, as (left, top, right,
                bottom).
            draw: What draws it: a function given the sheet to draw on, and how
                far to move the shape across and down.
        """
        if len(color) == 4 and color[3] < 255:
            sw, sh = self.surf.get_size()
            x0, y0 = max(0, math.floor(box[0]) - 2), max(0, math.floor(box[1]) - 2)
            x1, y1 = min(sw, math.ceil(box[2]) + 2), min(sh, math.ceil(box[3]) + 2)
            if x1 <= x0 or y1 <= y0:
                return
            layer = pygame.Surface((x1 - x0, y1 - y0), pygame.SRCALPHA)
            layer.fill((color[0], color[1], color[2], 0))
            draw(layer, -x0, -y0)
            self.surf.blit(layer, (x0, y0))
        else:
            draw(self.surf, 0, 0)

    def _blob(self, color, dev, r=0.0):
        """Fill a shape that is given in points on the big sheet.

        Args:
            color: The colour, as (red, green, blue), each from 0 to 255.
            dev: The corners of the shape, each as (x, y).
            r: How much to puff it out all round, which makes the corners round.
        """
        xs = [x for x, _ in dev]
        ys = [y for _, y in dev]

        def draw(s, dx, dy):
            """Draw the shape.

            Args:
                s: The sheet to draw on.
                dx: How far to move it across.
                dy: How far to move it down.
            """
            pts = [(x + dx, y + dy) for x, y in dev]
            if len(pts) >= 3:
                pygame.draw.polygon(s, color, pts)
            if r >= 0.5:
                for i, a in enumerate(pts):
                    pygame.draw.circle(s, color, a, r)
                    q = _quad(a, pts[(i + 1) % len(pts)], r, r)
                    if q:
                        pygame.draw.polygon(s, color, q)

        self._paint(color, (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r), draw)

    def poly(self, color, pts, round=0.0):
        """Fill a shape with straight sides.

        Args:
            color: The colour, as (red, green, blue), each from 0 to 255.
            pts: The corners, in order, each as (x, y).
            round: How much to puff it out all round, which makes the corners
                round.
        """
        self._blob(color, [self._pt(p) for p in pts], round * self.k)

    def ellipse(self, color, c, rx, ry, angle=0.0, arc=(0, 360)):
        """Fill an oval, tilted if you like, or just part of one.

        Args:
            color: The colour, as (red, green, blue), each from 0 to 255.
            c: The middle, as (x, y).
            rx: Half its width.
            ry: Half its height.
            angle: How far it is tilted, in degrees (more than 0 is clockwise).
            arc: The angles it starts and ends at. (0, 180) gives just the lower
                half.
        """
        size = max(rx, ry) * self.k
        n = int(clamp(4 * math.sqrt(max(size, 1)), 24, 360))
        ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        a0, a1 = math.radians(arc[0]), math.radians(arc[1])
        steps = n if arc == (0, 360) else n + 1
        pts = []
        for i in range(steps):
            t = lerp(a0, a1, i / n)
            x, y = rx * math.cos(t), ry * math.sin(t)
            pts.append((c[0] + x * ca - y * sa, c[1] + x * sa + y * ca))
        self._blob(color, [self._pt(p) for p in pts])

    def circle(self, color, c, r):
        """Fill a circle.

        Args:
            color: The colour, as (red, green, blue), each from 0 to 255.
            c: The middle, as (x, y).
            r: How far it is from the middle to the edge.
        """
        x, y = self._pt(c)
        rr = r * self.k
        self._paint(color, (x - rr, y - rr, x + rr, y + rr),
                    lambda s, dx, dy: pygame.draw.circle(s, color, (x + dx, y + dy), rr))

    def stroke(self, color, pts, width, width_end=None):
        """Draw a round-ended line.

        Args:
            color: The colour, as (red, green, blue), each from 0 to 255.
            pts: The points it goes through, in order, each as (x, y).
            width: How thick it is: one number, or a list with one for each
                point.
            width_end: How thick it is at the far end, to make it taper. Left
                out, it is the same all along.
        """
        dev = [self._pt(p) for p in pts]
        n = len(dev)
        if isinstance(width, (list, tuple)):
            radii = [w * self.k / 2 for w in width]
        else:
            end = width if width_end is None else width_end
            radii = [lerp(width, end, i / max(1, n - 1)) * self.k / 2 for i in range(n)]
        big = max(radii)
        xs = [x for x, _ in dev]
        ys = [y for _, y in dev]

        def draw(s, dx, dy):
            """Draw the line.

            Args:
                s: The sheet to draw on.
                dx: How far to move it across.
                dy: How far to move it down.
            """
            moved = [(x + dx, y + dy) for x, y in dev]
            for i, c in enumerate(moved):
                pygame.draw.circle(s, color, c, max(radii[i], 0.5))
                if i + 1 < n:
                    q = _quad(c, moved[i + 1], radii[i], radii[i + 1])
                    if q:
                        pygame.draw.polygon(s, color, q)

        self._paint(color, (min(xs) - big, min(ys) - big, max(xs) + big, max(ys) + big), draw)

    def rrect(self, color, rect, radius=0.0):
        """Fill a box, with round corners if you like.

        Args:
            color: The colour, as (red, green, blue), each from 0 to 255.
            rect: The box, as (x, y, width, height).
            radius: How round the corners are.
        """
        x, y, w, h = rect
        dev = pygame.Rect(round((x - self.ox) * self.k), round((y - self.oy) * self.k),
                          max(1, round(w * self.k)), max(1, round(h * self.k)))
        rad = int(radius * self.k)
        self._paint(color, (dev.left, dev.top, dev.right, dev.bottom),
                    lambda s, dx, dy: pygame.draw.rect(s, color, dev.move(dx, dy), border_radius=rad))

    def stamp(self, make, c, size):
        """Put a ready-made picture on the sheet.

        Args:
            make: What makes it: a function given how many pixels across it must
                be.
            c: Where its middle goes, as (x, y).
            size: How wide it is, in ordinary units.
        """
        img = make(max(1, round(size * self.k)))
        x, y = self._pt(c)
        self.surf.blit(img, img.get_rect(center=(round(x), round(y))))

    def vgradient(self, top, bottom, y0, y1):
        """Paint a band of fading colour, right across the picture.

        Args:
            top: The colour at the top of the band.
            bottom: The colour at the bottom of the band.
            y0: Where the band starts.
            y1: Where the band ends.
        """
        strip = pygame.Surface((2, 64), 0, 32)
        for i in range(64):
            strip.fill(mix(top, bottom, i / 63), (0, i, 2, 1))
        dy0, dy1 = round((y0 - self.oy) * self.k), round((y1 - self.oy) * self.k)
        band = pygame.transform.smoothscale(strip, (self.surf.get_width(), max(1, dy1 - dy0)))
        self.surf.blit(band, (0, dy0))

    def finish(self, opaque=False):
        """Shrink the sheet to its real size, which makes everything smooth.

        Args:
            opaque: True if nothing in the picture is see-through. It is quicker
                to draw then.

        Returns:
            The finished picture.
        """
        out = pygame.transform.smoothscale(self.surf, (self.out_w, self.out_h))
        if pygame.display.get_surface() is not None:
            out = out.convert() if opaque else out.convert_alpha()
        return out


# ----------------------------------------------------------------- text

_fonts = {}
_texts = {}
_panels = {}


def font(size):
    """Fetch the game's lettering, kept for reuse.

    Args:
        size: The size of the letters.

    Returns:
        The lettering at that size. If the font file is missing, it is pygame's
        own.
    """
    if size not in _fonts:
        path = FONT_FILE if os.path.exists(FONT_FILE) else None
        _fonts[size] = pygame.font.Font(path, size)
    return _fonts[size]


def text_width(s, size):
    """Measure how wide some words are.

    Args:
        s: The words.
        size: The size of the letters.

    Returns:
        The width, in pixels.
    """
    return font(size).size(s)[0]


def render_text(s, size, color, outline=None, ow=0):
    """Make a picture of some words, kept for reuse.

    Args:
        s: The words.
        size: The size of the letters.
        color: The colour of the letters.
        outline: The colour of the line round them, or None for no line.
        ow: How thick that line is.

    Returns:
        The picture.
    """
    key = (s, size, color, outline, ow)
    img = _texts.get(key)
    if img is None:
        f = font(size)
        img = f.render(s, True, color)
        if outline is not None and ow > 0:
            w, h = img.get_size()
            out = pygame.Surface((w + 2 * ow, h + 2 * ow), pygame.SRCALPHA)
            out.fill((outline[0], outline[1], outline[2], 0))
            edge = f.render(s, True, outline)
            steps = max(12, ow * 5)
            for i in range(steps):
                a = math.tau * i / steps
                out.blit(edge, (round(ow + ow * math.cos(a)), round(ow + ow * math.sin(a))))
            out.blit(img, (ow, ow))
            img = out
        _texts[key] = img
    return img


def draw_text(dst, s, size, color, pos, anchor="center", outline=None, ow=0,
              shadow=None, zoom=1.0, angle=0.0, alpha=255):
    """Draw some words.

    Args:
        dst: The picture to draw on.
        s: The words.
        size: The size of the letters.
        color: The colour of the letters.
        pos: Where they go, as (x, y).
        anchor: Which part of them goes there: "center", "midleft" and so on.
        outline: The colour of the line round them, or None for no line.
        ow: How thick that line is.
        shadow: The colour of a soft shadow underneath, or None for no shadow.
        zoom: How many times bigger to draw them.
        angle: How far to tilt them, in degrees (more than 0 is anticlockwise).
        alpha: How solid they are, from 0 (cannot be seen) to 255 (solid).
    """
    if alpha <= 0 or zoom <= 0.02:
        return
    layers = []
    if shadow is not None:
        drop = max(2, size // 14)
        layers.append((render_text(s, size, shadow, shadow if outline else None, ow), drop))
    layers.append((render_text(s, size, color, outline, ow), 0))
    for img, dy in layers:
        fresh = False
        if zoom != 1.0 or angle:
            img, fresh = pygame.transform.rotozoom(img, angle, zoom), True
        if alpha < 255:
            if not fresh:
                img = img.copy()
            img.set_alpha(alpha)
        rect = img.get_rect()
        setattr(rect, anchor, (round(pos[0]), round(pos[1] + dy * zoom)))
        dst.blit(img, rect)


def wrap(s, size, width):
    """Split some words into lines.

    Args:
        s: The words.
        size: The size of the letters.
        width: How wide a line may be, in pixels.

    Returns:
        The lines. A single word that is too wide has a line to itself.
    """
    lines, line = [], ""
    for word in s.split():
        trial = f"{line} {word}".strip()
        if line and text_width(trial, size) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


def fit_size(s, sizes, width):
    """Find the first size at which some words fit.

    Args:
        s: The words.
        sizes: The sizes to try, favourite first.
        width: How much room there is, in pixels.

    Returns:
        The first size that fits, or the last one if none of them do.
    """
    for size in sizes:
        if text_width(s, size) <= width:
            return size
    return sizes[-1]


def panel(w, h, color, radius=24, border=None, bw=4):
    """Make a box with round corners, kept for reuse.

    Args:
        w: How wide it is.
        h: How high it is.
        color: The colour inside.
        radius: How round the corners are.
        border: The colour of its edge, or None for no edge.
        bw: How thick that edge is.

    Returns:
        The picture of the box.
    """
    key = (w, h, color, radius, border, bw)
    if key not in _panels:
        p = Pen(w, h, edge=border or color, ss=2)
        if border:
            p.rrect(border, (0, 0, w, h), radius)
            p.rrect(color, (bw, bw, w - 2 * bw, h - 2 * bw), max(0, radius - bw))
        else:
            p.rrect(color, (0, 0, w, h), radius)
        _panels[key] = p.finish()
    return _panels[key]

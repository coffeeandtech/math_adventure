"""Drawing helpers: smooth shapes, cached text, and a little animation maths."""

import math
import os

import pygame

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
FONT_FILE = os.path.join(ASSETS, "FredokaOne-Regular.ttf")


# ---------------------------------------------------------------- maths

def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(round(lerp(c1[i], c2[i], t)) for i in range(3))


def lighten(color, t=0.25):
    return mix(color, (255, 255, 255), t)


def darken(color, t=0.25):
    return mix(color, (0, 0, 0), t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out_back(t):
    """Overshoots a little, then settles: good for things that pop in."""
    t = clamp(t)
    return 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2


def bezier(p0, p1, p2, p3, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
        pts.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return pts


def qbezier(p0, p1, p2, n=12):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return pts


def arc_points(cx, cy, r, start, end, n=16):
    """Points along a circle. Angles in degrees: 0 is right, 90 is down."""
    return [(cx + r * math.cos(math.radians(lerp(start, end, i / n))),
             cy + r * math.sin(math.radians(lerp(start, end, i / n))))
            for i in range(n + 1)]


def star_points(cx, cy, r_out, r_in, n=5, turn=-90):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(turn + i * 180 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _quad(a, b, ra, rb):
    """A thick line from a to b as a four-cornered shape (half-widths ra, rb)."""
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
        self.out_w = max(1, round(w * scale))
        self.out_h = max(1, round(h * scale))
        self.ss = ss
        self.k = scale * ss
        self.ox, self.oy = origin
        self.surf = pygame.Surface((self.out_w * ss, self.out_h * ss), pygame.SRCALPHA)
        self.surf.fill((edge[0], edge[1], edge[2], 0))

    def _pt(self, p):
        return ((p[0] - self.ox) * self.k, (p[1] - self.oy) * self.k)

    def _paint(self, color, box, draw):
        """Run draw(surface, dx, dy), blending properly if the colour is see-through."""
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
        """Fill a shape given in device pixels, puffed out by r with round corners."""
        xs = [x for x, _ in dev]
        ys = [y for _, y in dev]

        def draw(s, dx, dy):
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
        self._blob(color, [self._pt(p) for p in pts], round * self.k)

    def ellipse(self, color, c, rx, ry, angle=0.0, arc=(0, 360)):
        """An oval, optionally tilted. arc=(0, 180) gives just the lower half."""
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
        x, y = self._pt(c)
        rr = r * self.k
        self._paint(color, (x - rr, y - rr, x + rr, y + rr),
                    lambda s, dx, dy: pygame.draw.circle(s, color, (x + dx, y + dy), rr))

    def stroke(self, color, pts, width, width_end=None):
        """A round-ended line through pts. width may be one number, or one per
        point; width_end makes the line taper."""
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
            moved = [(x + dx, y + dy) for x, y in dev]
            for i, c in enumerate(moved):
                pygame.draw.circle(s, color, c, max(radii[i], 0.5))
                if i + 1 < n:
                    q = _quad(c, moved[i + 1], radii[i], radii[i + 1])
                    if q:
                        pygame.draw.polygon(s, color, q)

        self._paint(color, (min(xs) - big, min(ys) - big, max(xs) + big, max(ys) + big), draw)

    def rrect(self, color, rect, radius=0.0):
        x, y, w, h = rect
        dev = pygame.Rect(round((x - self.ox) * self.k), round((y - self.oy) * self.k),
                          max(1, round(w * self.k)), max(1, round(h * self.k)))
        rad = int(radius * self.k)
        self._paint(color, (dev.left, dev.top, dev.right, dev.bottom),
                    lambda s, dx, dy: pygame.draw.rect(s, color, dev.move(dx, dy), border_radius=rad))

    def stamp(self, make, c, size):
        """A ready-made picture, `size` across, with its middle at c.
        `make(pixels)` must give the picture that many pixels across."""
        img = make(max(1, round(size * self.k)))
        x, y = self._pt(c)
        self.surf.blit(img, img.get_rect(center=(round(x), round(y))))

    def vgradient(self, top, bottom, y0, y1):
        """A band of colour fading from `top` to `bottom`, right across the picture."""
        strip = pygame.Surface((2, 64), 0, 32)
        for i in range(64):
            strip.fill(mix(top, bottom, i / 63), (0, i, 2, 1))
        dy0, dy1 = round((y0 - self.oy) * self.k), round((y1 - self.oy) * self.k)
        band = pygame.transform.smoothscale(strip, (self.surf.get_width(), max(1, dy1 - dy0)))
        self.surf.blit(band, (0, dy0))

    def finish(self, opaque=False):
        out = pygame.transform.smoothscale(self.surf, (self.out_w, self.out_h))
        if pygame.display.get_surface() is not None:
            out = out.convert() if opaque else out.convert_alpha()
        return out


# ----------------------------------------------------------------- text

_fonts = {}
_texts = {}
_panels = {}


def font(size):
    if size not in _fonts:
        path = FONT_FILE if os.path.exists(FONT_FILE) else None
        _fonts[size] = pygame.font.Font(path, size)
    return _fonts[size]


def text_width(s, size):
    return font(size).size(s)[0]


def render_text(s, size, color, outline=None, ow=0):
    """A picture of some text, optionally with an outline. Kept for reuse."""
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
    """Draw text. `shadow` is a colour for a soft drop shadow underneath."""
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
    """Split text into lines no wider than `width`."""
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
    """The first size in `sizes` at which the text fits in `width`."""
    for size in sizes:
        if text_width(s, size) <= width:
            return size
    return sizes[-1]


def panel(w, h, color, radius=24, border=None, bw=4):
    """A rounded box (kept for reuse)."""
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

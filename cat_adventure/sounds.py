"""Sound effects, made from scratch with a little maths (no sound files)."""

import array
import io
import math
import random
import sys
import wave
from functools import lru_cache

import pygame

RATE = 22050
BELL = ((1, 1.0), (2, 0.32), (3, 0.1))   # a soft, chime-like tone
SOFT = ((1, 1.0), (2, 0.12))             # rounder and gentler

C5, D5, E5, G5, A5, C6, E6, G6 = 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1318.5, 1568.0
E4, G4 = 329.63, 392.0


def _note(freq, dur, vol=0.5, tone=BELL, decay=6.0, attack=0.006):
    """Make one note.

    Args:
        freq: How high it is, in vibrations a second. This may be a number, or a
            function of 0..1 (from the start of the note to its end) for a
            sliding pitch.
        dur: How long it lasts, in seconds.
        vol: How loud it is, from 0 to 1.
        tone: What it is made of: pairs of (times the pitch, how strong), such
            as BELL or SOFT.
        decay: How quickly it dies away: bigger is quicker.
        attack: How long it takes to reach full loudness, in seconds.

    Returns:
        The sound, as a list of numbers from -1 to 1, RATE of them a second.
    """
    n = int(RATE * dur)
    out = [0.0] * n
    phase = 0.0
    fade = int(RATE * 0.012)
    for i in range(n):
        t = i / RATE
        f = freq(i / n) if callable(freq) else freq
        phase += math.tau * f / RATE
        s = sum(a * math.sin(h * phase) for h, a in tone)
        env = min(1.0, t / attack) * math.exp(-decay * t) * min(1.0, (n - i) / fade)
        out[i] = s * env * vol
    return out


def _mix(parts):
    """Layer notes on top of each other.

    If that comes out too loud, the whole sound is turned down to fit.

    Args:
        parts: A list of (when it starts, in seconds; the note).

    Returns:
        The notes together, as one sound.
    """
    total = max(int(start * RATE) + len(s) for start, s in parts)
    out = [0.0] * total
    for start, samples in parts:
        at = int(start * RATE)
        for i, v in enumerate(samples):
            out[at + i] += v
    peak = max(1e-9, max(abs(v) for v in out))
    if peak > 0.9:
        out = [v * 0.9 / peak for v in out]
    return out


def _slide(a, b):
    """Make a pitch that slides evenly from one to another.

    Args:
        a: The pitch to start from.
        b: The pitch to end on.

    Returns:
        A function giving the pitch at each moment, from 0 (start) to 1 (end).
    """
    return lambda u: a + (b - a) * u


def _meow(pitch=1.0):
    """Make a cat's meow.

    Args:
        pitch: How high the voice is: 1 is Pumpkin's, and less is lower.

    Returns:
        The sound, as a list of numbers.
    """
    def freq(u):  # up quickly, then a slow fall: "mee-ow"
        """Work out the pitch: up quickly, then a slow fall: "mee-ow".

        Args:
            u: How far through the meow we are, from 0 to 1.

        Returns:
            The pitch at that moment.
        """
        if u < 0.28:
            return pitch * (560 + 400 * (u / 0.28))
        return pitch * (960 - 380 * ((u - 0.28) / 0.72) ** 0.8)

    n = int(RATE * 0.46)
    out = [0.0] * n
    phase = 0.0
    for i in range(n):
        u = i / n
        phase += math.tau * freq(u) / RATE
        s = (math.sin(phase) + 0.55 * math.sin(2 * phase) + 0.3 * math.sin(3 * phase)
             + 0.12 * math.sin(4 * phase))
        env = math.sin(math.pi * u) ** 0.7
        out[i] = s * env * 0.2
    return out


# ---- feeding the cats in their treehouse

def _kibble():
    """Make the sound of kibble tumbling into a bowl: tiny clinks.

    Returns:
        The sound, as a list of numbers.
    """
    return _mix([(0.045 * i, _note(f, 0.05, 0.2, SOFT, decay=70))
                 for i, f in enumerate((2350, 2780, 2150, 2600, 2420, 2900))])


def _pour():
    """Make the sound of water pouring into a bowl: bloop, bloop.

    Returns:
        The sound, as a list of numbers.
    """
    return _mix([(0.075 * i, _note(_slide(f, f * 1.9), 0.07, 0.22, SOFT, decay=26))
                 for i, f in enumerate((330, 380, 350, 410, 370, 430, 390, 450))])


def _nom():
    """Make the sound of a cat eating: a soft, happy munch.

    Returns:
        The sound, as a list of numbers.
    """
    return _mix([(0.0, _note(_slide(300, 220), 0.09, 0.32, SOFT, decay=18)),
                 (0.13, _note(_slide(280, 200), 0.1, 0.28, SOFT, decay=18))])


def _lap():
    """Make the sound of a cat drinking: two quick little laps.

    Returns:
        The sound, as a list of numbers.
    """
    return _mix([(0.0, _note(_slide(1100, 560), 0.05, 0.2, SOFT, decay=40)),
                 (0.11, _note(_slide(1050, 540), 0.05, 0.18, SOFT, decay=40))])


def _purr():
    """Make a contented purr: a soft, low rumble, out and in again.

    Returns:
        The sound, as a list of numbers.
    """
    n = int(RATE * 1.3)
    out = [0.0] * n
    phase = 0.0
    for i in range(n):
        t = i / RATE
        breath_in = t > 0.72                        # purring out, then a little quieter purring in
        phase += math.tau * (96 if breath_in else 84) / RATE
        s = math.sin(phase) + 0.5 * math.sin(2 * phase) + 0.25 * math.sin(3 * phase)
        rumble = 0.5 + 0.5 * math.sin(math.tau * 23 * t)
        swell = math.sin(math.pi * ((t - 0.72) / 0.58 if breath_in else t / 0.72)) ** 0.6
        out[i] = s * rumble * swell * (0.16 if breath_in else 0.22)
    return out


# ---- the sounds of the "Uh-oh!" moments (see uh_oh.py)

def _voice(f0, f1, dur, vol=0.26):
    """Make one half of a cartoon "uh-oh".

    It is a soft, round "oo" of a voice, sliding from one pitch to another with
    a little wobble in it.

    Args:
        f0: The pitch to start from.
        f1: The pitch to end on.
        dur: How long it lasts, in seconds.
        vol: How loud it is, from 0 to 1.

    Returns:
        The sound, as a list of numbers.
    """
    n = int(RATE * dur)
    out = [0.0] * n
    phase = 0.0
    for i in range(n):
        u = i / n
        f = (f0 + (f1 - f0) * u) * (1 + 0.012 * math.sin(math.tau * 5.5 * i / RATE))
        phase += math.tau * f / RATE
        s = math.sin(phase) + 0.32 * math.sin(2 * phase) + 0.1 * math.sin(3 * phase)
        env = min(1.0, u / 0.1) * min(1.0, (1 - u) / 0.35)
        out[i] = s * env * vol
    return out


def _croak():
    """Make a frog's friendly "rib-bit": two short, low, buzzy notes.

    Returns:
        The sound, as a list of numbers.
    """
    out = []
    for dur, f0, f1 in ((0.1, 190, 160), (0.16, 230, 170)):
        n = int(RATE * dur)
        phase = 0.0
        for i in range(n):
            u = i / n
            phase += math.tau * (f0 + (f1 - f0) * u) / RATE
            s = sum(a * math.sin(h * phase) for h, a in ((1, 1.0), (2, 0.7), (3, 0.5), (4, 0.3), (5, 0.2)))
            buzz = 0.6 + 0.4 * math.sin(math.tau * 34 * i / RATE)
            out.append(s * buzz * math.sin(math.pi * u) * 0.13)
        out += [0.0] * int(RATE * 0.05)
    return out


def _hush(dur, vol, swell=False, seed=1):
    """Make a soft rush of air: a puff of snow or cloud, or a whoosh.

    It is made from gentle noise, which comes out the same every time.

    Args:
        dur: How long it lasts, in seconds.
        vol: How loud it is.
        swell: True for the whoosh of something rolling by, which grows and
            fades. False for a puff, which starts at once.
        seed: Which noise to use: another number gives a slightly different
            sound.

    Returns:
        The sound, as a list of numbers.
    """
    rng = random.Random(seed)
    n = int(RATE * dur)
    out, level = [0.0] * n, 0.0
    for i in range(n):
        level += (rng.uniform(-1, 1) - level) * 0.08      # smoothed, so it is soft rather than hissing
        u = i / n
        env = math.sin(math.pi * u) ** 1.5 if swell else min(1.0, u / 0.04) * math.exp(-9 * u)
        out[i] = level * env * vol
    return out


@lru_cache(maxsize=1)   # the sounds come out the same every time, so they are made just once
def _build():
    """Make every sound in the game.

    Returns:
        A dictionary of {the sound's name: the sound}.
    """
    return {
        "click": _note(700, 0.07, 0.3, SOFT, decay=38),
        "pop": _note(_slide(520, 1040), 0.09, 0.3, SOFT, decay=22),
        "hop": _note(_slide(330, 680), 0.13, 0.26, SOFT, decay=12),
        "star": _mix([(0.0, _note(E6, 0.3, 0.3, decay=11)), (0.06, _note(G6, 0.35, 0.3, decay=10))]),
        "correct": _mix([(0.09 * i, _note(f, 0.55, 0.42, decay=7))
                         for i, f in enumerate((C5, E5, G5, C6))]),
        "wrong": _mix([(0.0, _note(G4, 0.26, 0.34, SOFT, decay=9)),
                       (0.17, _note(E4, 0.4, 0.34, SOFT, decay=7))]),
        "meow1": _meow(1.0),
        "meow2": _meow(0.84),
        "fanfare": _mix([(0.0, _note(C5, 0.4, 0.4)), (0.13, _note(E5, 0.4, 0.4)),
                         (0.26, _note(G5, 0.4, 0.4)), (0.39, _note(C6, 0.7, 0.44, decay=4)),
                         (0.68, _note(G5, 0.3, 0.4)), (0.81, _note(C6, 1.1, 0.46, decay=3.2)),
                         (0.81, _note(E6, 1.1, 0.26, decay=3.2))]),
        "win": _mix([(0.12 * i, _note(f, 0.5, 0.36, decay=6))
                     for i, f in enumerate((C5, E5, G5, C6, G5, C6, E6))]
                    + [(0.9, _note(C5, 1.6, 0.28, decay=2.2)), (0.9, _note(E5, 1.6, 0.28, decay=2.2)),
                       (0.9, _note(G5, 1.6, 0.28, decay=2.2)), (0.9, _note(C6, 1.6, 0.34, decay=2.2)),
                       (1.1, _note(G6, 0.8, 0.2, decay=5))]),
        # feeding the cats in their treehouse
        "kibble": _kibble(),
        "pour": _pour(),
        "nom": _nom(),
        "lap": _lap(),
        "purr": _purr(),
        # The "Uh-oh!" moments: a gentle cartoon "uh-oh" (two soft falling
        # notes, not an alarm), a happy "hooray" once it is put right, and the
        # little sounds of putting it right.
        "uh_oh": _mix([(0.0, _voice(520, 490, 0.2)), (0.25, _voice(400, 345, 0.46))]),
        "hooray": _mix([(0.08 * i, _note(f, 0.5, 0.34, decay=6)) for i, f in enumerate((G5, C6, E6))]
                       + [(0.26, _note(G6, 0.9, 0.26, decay=3.5)), (0.26, _note(C5, 1.0, 0.2, decay=3)),
                          (0.26, _note(E5, 1.0, 0.2, decay=3)), (0.26, _note(G5, 1.0, 0.2, decay=3))]),
        "croak": _croak(),
        "poof": _hush(0.32, 0.9, seed=3),
        "whoosh": _hush(0.5, 0.7, swell=True, seed=5),
        "bloop": _note(_slide(300, 860), 0.16, 0.32, SOFT, decay=14),
    }


def _wav(samples):
    """Turn a sound into a sound file, kept in memory, for pygame to play.

    Args:
        samples: The sound, as a list of numbers from -1 to 1.

    Returns:
        The file, open at its beginning.
    """
    data = array.array("h", (int(max(-1.0, min(1.0, v)) * 32000) for v in samples))
    if sys.byteorder == "big":
        data.byteswap()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())
    buf.seek(0)
    return buf


class SoundBox:
    """Plays the effects. If the computer has no sound, the game carries on quietly."""

    def __init__(self, muted=False):
        """Get every sound ready to play.

        If the computer cannot play sounds, there are none, and nothing goes
        wrong.

        Args:
            muted: True to begin with the sound off.
        """
        self.muted = muted
        self.sounds = {}
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(RATE, -16, 1, 512)
            for name, samples in _build().items():
                self.sounds[name] = pygame.mixer.Sound(file=_wav(samples))
        except pygame.error:
            self.sounds = {}

    @property
    def working(self):
        """Whether this computer can play sounds."""
        return bool(self.sounds)

    def play(self, name, volume=1.0):
        """Play a sound, unless the sound is off.

        Args:
            name: Which sound (see _build). An unknown one is quietly left out.
            volume: How loud, from 0 to 1.
        """
        sound = self.sounds.get(name)
        if sound is not None and not self.muted:
            sound.set_volume(volume)
            sound.play()

    def toggle(self):
        """Turn the sound off if it is on, or on if it is off.

        Returns:
            True if the sound is off now, otherwise False.
        """
        self.muted = not self.muted
        if self.muted and self.working:
            pygame.mixer.stop()
        return self.muted

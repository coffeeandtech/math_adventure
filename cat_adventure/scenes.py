"""The screens of the game: who is playing, title, story, map, the five
lands, the ending, the dressing-up shop and the cats' treehouse."""

import math
import random

import pygame

from . import art, dangers, uh_oh
from .actors import Ambient, Cat, SeasonLife
from .config import (CAT_NAMES, DIFFICULTIES, H, KIND_NAMES, LAND_GAMES, LANDS,
                     PRAISE, QUESTIONS_PER_LAND, TRY_AGAIN, W)
from .games import GAMES
from .gfx import (clamp, draw_text, ease_in_out, ease_out, ease_out_back,
                  fit_size, lerp, panel, text_width, wrap)
from .players import LONGEST_NAME, Player, tidy
from .practice import default_kinds
from .questions import COMPARE, KINDS, SIGNS, QuestionMaker, plan, tidy_kinds
from .saves import stars_earned
from .seasons import season_now
from .treehouse import SPOTS, THINGS, in_spot
from .ui import (BLUE, GREEN, INK, ORANGE, PINK, PURPLE, WHITE, YELLOW, Bits,
                 Button, Checkbox, CornerButton, ItemTile, NewPlayerCard, PlayerCard, season_badge)
from .wardrobe import CATS, ITEMS, kept_with

THING_ICON = {"meadow": "butterfly", "woods": "acorn", "river": "fish",
              "mountain": "snowman", "night": "star"}
PLUS, MINUS = (58, 176, 98), (238, 92, 108)   # the signs of a sum get their own colours
TIMES, SHARE = (60, 136, 236), (170, 96, 226)
SIGN_COLORS = {"+": PLUS, "−": MINUS, "×": TIMES, "÷": SHARE, "=": (150, 158, 186)}
# The boxes the things to count stand in. Where there are more boxes than
# tints, neighbours take turns, so that each group can be told from the next.
BOX_TINTS = {"+": ((224, 238, 255), (255, 236, 204)), "-": ((224, 244, 228),), "/": ((240, 230, 255), (226, 246, 234))}
BOX_TINTS[COMPARE] = BOX_TINTS["*"] = BOX_TINTS["+"]   # pale blue and pale peach, as in adding
STAR_HOME = (1118, 33)                         # the star counter, top right
MOST_PICTURES = 20                             # bigger numbers get beads to count instead
GROUP_PICTURES = ((50, 56), (44, 48), (36, 40), (30, 32), (26, 28))   # pictures in groups: (size, step), biggest first
GROUP_GAP = 14                                 # the space between two groups
CROSS_SIZE = {100: 40, 10: 14, 1: 10}           # the X on beads that were taken away (a bar of 2 to 9: as a ten)
SUM_SIZES = (104, 96, 88, 80, 72)              # text sizes for the big sum, favourite first
SUM_GAP = 0.23                                 # the space between its parts, as a share of that size
GOLD = (255, 206, 64)
SMALL_PRINT = (104, 112, 150)
GREY = (150, 160, 186)                         # for buttons that are not the main thing to press
RED = (236, 76, 76)
WARM = (232, 104, 56)                          # for words that say something went a little wrong
LEAFY = (46, 178, 140)                         # the treehouse's own colour: a leafy green, with a touch of blue
ENTER = (pygame.K_RETURN, pygame.K_KP_ENTER)   # the big Enter key, and the one on the number pad
GO_ON = ENTER + (pygame.K_SPACE,)              # the keys that go on, like the main button on the screen


def corner_buttons(app, delay):
    """Make the two ways in at the top left of the title screen and the map.

    They are the dressing-up shop, and under it the treehouse. A star bounces on
    each while there are stars enough to buy something new there.

    Args:
        app: The game itself (see App in app.py).
        delay: How long to wait before they pop in, in seconds.

    Returns:
        Two buttons: the shop's, and the treehouse's.
    """
    shop = CornerButton("Dress up", PINK, art.clothing_icon("party_hat", 36, 36), 0, delay)
    shop.tempting = app.wardrobe.tempting()
    house = CornerButton("Treehouse", LEAFY, art.icon("treehouse", 36), 1, delay + 0.06)
    house.tempting = app.treehouse.tempting()
    return shop, house


def draw_star_counter(dst, stars, bump=0.0):
    """Draw the star counter at the top right.

    Args:
        dst: The picture to draw on: the game's board.
        stars: How many stars there are to spend.
        bump: How much the star swells, from 1 (most) down to 0 (not at all).
    """
    x = STAR_HOME[0] - 32
    dst.blit(panel(124, 46, WHITE, 23, border=GOLD, bw=3), (x, 10))
    star = art.icon("star", 34)
    if bump > 0:
        size = round(34 * (1 + 0.4 * bump))
        star = pygame.transform.smoothscale(star, (size, size))
    dst.blit(star, star.get_rect(center=STAR_HOME))
    draw_text(dst, str(stars), 28, INK, (x + 82, 32))


class Journey:
    """Everything remembered during one play-through. `kinds` are the kinds of
    puzzle it asks (see KINDS in questions.py); left out, it asks the ones
    ticked the first time somebody plays."""

    def __init__(self, level, kinds=None):
        """Begin a new adventure.

        Args:
            level: Which level: "easy", "medium" or "hard" (see DIFFICULTIES in
                config.py).
            kinds: The kinds of puzzle it asks (see KINDS in questions.py). Left
                out, it asks the ones ticked the first time somebody plays.
        """
        self.level = level
        self.cfg = DIFFICULTIES[level]
        self.kinds = tidy_kinds(kinds) or default_kinds()
        self.land = 0        # which land we are in (0-4)
        self.solved = 0      # how many puzzles are done in this land
        self.stars = 0       # one for every puzzle solved
        self.first_try = 0   # how many were right first time (shown to grown-ups)
        self.saved = False   # has this game been written to the save file yet?
        self.maker = QuestionMaker(self.cfg["caps"], plan(self.kinds, LAND_GAMES), self.cfg["choices"],
                                   games=LAND_GAMES, plus_minus_game=self.cfg["plus_minus_game"])
        # The lands with an Uh-oh! moment, and when it comes in each: {land
        # key: how many of the land's puzzles are solved when it comes} (see
        # dangers.py). Then how many puzzles have been solved to put this
        # land's right: none until it comes, and all of them once it is put right.
        self.dangers = dangers.pick(random.Random())
        self.fixed = 0

    @property
    def finished(self):
        """Whether every puzzle in the last land is done."""
        return self.land == len(LANDS) - 1 and self.solved >= QUESTIONS_PER_LAND

    @property
    def danger_after(self):
        """How many of this land's puzzles are solved when its Uh-oh! comes.

        It is None if this land has none.
        """
        return self.dangers.get(LANDS[self.land]["key"])

    @property
    def in_danger(self):
        """Whether this land's Uh-oh! has come, and is still to be put right."""
        return self.solved == self.danger_after and self.fixed < dangers.PUZZLES

    def next_land(self):
        """Go on to the next land, with none of its puzzles done yet."""
        self.land += 1
        self.solved = 0
        self.fixed = 0

    def to_save(self):
        """Gather what to write down so this game can be carried on another day.

        If this land is done, it carries on from the start of the next one.

        Returns:
            The saved game, as a dictionary (see check in saves.py).
        """
        land, solved, fixed, memory = self.land, self.solved, self.fixed, self.maker.memory()
        if solved >= QUESTIONS_PER_LAND:    # this land is done: carry on from the next
            land, solved, fixed, memory["here"] = land + 1, 0, 0, []
        return dict(level=self.level, kinds=list(self.kinds), land=land, solved=solved, first_try=self.first_try,
                    dangers=dict(self.dangers), fixed=fixed, **memory)

    @classmethod
    def from_save(cls, game):
        """Pick up a journey from a saved game.

        Args:
            game: The saved game, as a dictionary (see check in saves.py).

        Returns:
            The Journey, just as far along as it was.
        """
        j = cls(game["level"], game["kinds"])
        j.land, j.solved, j.first_try = game["land"], game["solved"], game["first_try"]
        j.dangers, j.fixed = dict(game["dangers"]), game["fixed"]
        j.stars = stars_earned(game)
        j.maker.remember(j.land, game["here"], game["asked"])
        j.saved = True
        return j


class Scene:
    """One screen. The app calls update() and draw() on it many times a second."""

    typing = False   # True on a screen where letters are typed, so M is a letter there

    def __init__(self, app):
        """Set up what every screen has: a clock, some cats, and timers.

        Args:
            app: The game itself (see App in app.py).
        """
        self.app = app
        self.t = 0.0
        self.cats = []
        self._timers = []

    def cat(self, kind, x, y, scale, flip=False):
        """Make one of the two cats, dressed in whatever it has on today.

        Args:
            kind: Which cat: "pumpkin" or "pepper".
            x: Where to stand, across the board.
            y: Where its feet are, down the board.
            scale: How big it is: 1 is the size it is drawn at.
            flip: True to turn it round, so that its tail is on the left.

        Returns:
            The cat (see Cat in actors.py).
        """
        return Cat(kind, x, y, scale, flip, wearing=self.app.wardrobe.wearing(kind))

    def meow(self, cat, volume=0.8):
        """Make a cat meow, in its own voice.

        Args:
            cat: The cat that meows.
            volume: How loud, from 0 to 1.
        """
        self.app.sounds.play("meow1" if cat.kind == "pumpkin" else "meow2", volume)

    def buttons(self):
        """List the buttons on the screen. This plain screen has none.

        Returns:
            The buttons.
        """
        return []

    def pressed(self, button):
        """Do what a button says. This plain screen has none to do anything.

        Args:
            button: The button that was tapped.
        """
        pass

    def on_key(self, key, char):
        """Deal with a key that was pressed. This plain screen takes no notice.

        Args:
            key: Which key it was (one of pygame's K_ numbers).
            char: What the key types, or "" if it types nothing.
        """
        pass

    def on_escape(self):
        """Deal with Esc, if this screen has its own way to.

        Returns:
            True if this screen dealt with it itself, or False for the pause
            menu to pop up.
        """
        return False

    def after(self, delay, action):
        """Do something a little later.

        Args:
            delay: How long to wait, in seconds.
            action: What to do: a function that is called with nothing.
        """
        self._timers.append([delay, action])

    def on_click(self, pos):
        """Deal with a tap: on a button, or on a cat to make it jump and meow.

        Args:
            pos: Where it is on the board, as (x, y).
        """
        for b in self.buttons():
            if b.hit(pos):
                b.press()
                self.pressed(b)
                return
        for cat in reversed(self.cats):  # tapping a cat makes it jump and meow
            if cat.hit(pos) and cat.poke():
                self.meow(cat)
                return

    def on_move(self, pos):
        """Light up whatever button the mouse is over.

        Args:
            pos: Where it is on the board, as (x, y).

        Returns:
            True if there is something there to tap, otherwise False.
        """
        hot = False
        for b in self.buttons():
            b.hover = b.hit(pos)
            hot = hot or b.hover
        return hot

    def update(self, dt):
        """Move everything on a little, and do whatever is due.

        Args:
            dt: Seconds since the last time.
        """
        self.t += dt
        for timer in list(self._timers):
            timer[0] -= dt
            if timer[0] <= 0:
                self._timers.remove(timer)
                timer[1]()
        for b in self.buttons():
            b.update(dt)
        for cat in self.cats:
            cat.update(dt)

    def draw(self, dst):
        """Draw the screen. This plain screen has nothing to show.

        Args:
            dst: The picture to draw on: the game's board.
        """
        pass


# ======================================================= who is playing

def begin(app, player):
    """Fade over to the title screen, with somebody playing.

    Args:
        app: The game itself (see App in app.py).
        player: Who is playing (see Player in players.py).
    """
    def title():
        """Change to this player's game, and build the title screen.

        Returns:
            The new screen.
        """
        app.play_as(player)
        return TitleScene(app)
    app.go(title)


class PickScene(Scene):
    """"Who is playing?" A card for everybody who plays, and one more that
    lets somebody new join in.

    Removing a player is for grown-ups, so there is no button for it: the
    Delete key turns the cards red, a tap on one asks "Remove...?", and
    only "Remove" there does it.
    """

    CARD_W, CARD_H, GAP = 270, 250, 28
    COLORS = (ORANGE, BLUE, PINK, PURPLE)

    def __init__(self, app):
        """Set out the meadow, and a card for everybody who plays.

        Args:
            app: The game itself (see App in app.py).
        """
        super().__init__(app)
        self.season = season_now()         # the meadow by the cats' home, as it is outside just now
        self.bg = art.home(self.season)
        self.life = SeasonLife(self.season)
        self.removing = False     # will the next card to be tapped be removed?
        self.doomed = None        # the player we are asking about removing
        self.back_btn = Button((14, 10, 124, 50), "Back", GREY, size=28, radius=22)
        self.keep_btn = Button((W / 2 - 240, 352, 270, 100), "Keep", GREEN, size=46)
        self.remove_btn = Button((W / 2 + 60, 367, 180, 70), "Remove", RED, size=30)
        self._veil = pygame.Surface((W, H))
        self._veil.fill((20, 24, 60))
        self._veil.set_alpha(150)
        self._deal(0.25)

    def _deal(self, delay):
        """Lay out the cards: up to four in a row, in one row or two.

        Args:
            delay: How long to wait before they pop in, in seconds.
        """
        players = self.app.players
        slots = players.all() + ([] if players.full() else [None])   # None is the "New player" card
        per_row = len(slots) if len(slots) <= 4 else (len(slots) + 1) // 2
        rows = [slots[i:i + per_row] for i in range(0, len(slots), per_row)]
        top = 226 if len(rows) == 1 else 136
        self.cards, self.new_card = [], None
        for r, row in enumerate(rows):
            x0 = (W - len(row) * self.CARD_W - (len(row) - 1) * self.GAP) / 2
            for c, player in enumerate(row):
                i = r * per_row + c
                rect = (x0 + c * (self.CARD_W + self.GAP), top + r * (self.CARD_H + 30), self.CARD_W, self.CARD_H)
                if player is None:
                    self.new_card = NewPlayerCard(rect, GREEN).appear(delay + 0.07 * i)
                else:   # the stars and clothes on a card are that player's own
                    clothes = kept_with(player.save_path)
                    self.cards.append(PlayerCard(rect, self.COLORS[i % len(self.COLORS)], player.name, clothes.stars,
                                                 {cat: clothes.wearing(cat) for cat in CATS},
                                                 tag=player).appear(delay + 0.07 * i))

    def _shown(self):
        """List the cards on the screen.

        Nobody new can join while a player is being removed.

        Returns:
            The cards.
        """
        return self.cards + ([self.new_card] if self.new_card and not self.removing else [])

    def buttons(self):
        """List what there is to tap just now.

        Returns:
            "Keep" and "Remove" while it is asking about a player, and otherwise
            the cards.
        """
        if self.doomed:
            return [self.keep_btn, self.remove_btn]
        return self._shown() + ([self.back_btn] if self.removing else [])

    def set_removing(self, on):
        """Turn the cards red, ready to remove a player, or back again.

        Args:
            on: True to get ready to remove somebody, or False to stop.
        """
        self.removing = on and bool(self.cards)
        self.doomed = None
        self.back_btn.appear(0.05)
        for card in self.cards:
            card.crossed = self.removing

    def pressed(self, button):
        """Do what a card or a button says.

        A tap on a card lets that player play, or asks for a name if there is
        none on it yet. While a player is being removed, it asks "Remove...?"
        first, and only "Remove" there does it.

        Args:
            button: The button that was tapped.
        """
        app = self.app
        app.sounds.play("click")
        if button is self.back_btn or button is self.keep_btn:
            self.set_removing(False)
        elif button is self.remove_btn:
            app.players.remove(self.doomed)
            self.set_removing(False)
            self._deal(0.05)
        elif button is self.new_card:
            app.go(lambda: NameScene(app))
        elif self.removing:       # are you sure?
            self.doomed = button.tag
            for b in self.buttons():
                b.appear(0.1)
            for card in self.cards:
                card.hover = False
        elif not button.tag.name:   # a game with nobody's name on it yet: whose is it?
            app.go(lambda: NameScene(app, button.tag))
        else:
            app.sounds.play("meow1", 0.8)
            begin(app, button.tag)

    def on_key(self, key, char):
        """Let the Delete key begin removing a player, or stop it.

        Args:
            key: Which key it was (one of pygame's K_ numbers).
            char: What the key types, or "" if it types nothing.
        """
        if key == pygame.K_DELETE and not self.doomed:
            self.app.sounds.play("pop")
            self.set_removing(not self.removing)

    def on_escape(self):
        """Stop removing a player, or, if nobody is, leave the game.

        Returns:
            True: this screen always deals with Esc itself.
        """
        if self.removing:
            self.set_removing(False)
        else:
            self.app.running = False
        return True

    def update(self, dt):
        """Move everything on a little.

        Args:
            dt: Seconds since the last time.
        """
        super().update(dt)
        self.life.update(dt)
        if self.doomed:           # the cards under the question keep still, but finish any wobble
            for card in self.cards:
                card.update(dt)

    def draw(self, dst):
        """Draw the meadow, the cards, and any question about removing one.

        Args:
            dst: The picture to draw on: the game's board.
        """
        dst.blit(self.bg, (0, 0))
        self.life.draw(dst)
        if self.removing:
            draw_text(dst, "Remove which player?", 60, WHITE, (W / 2, 70), outline=RED, ow=5)
        else:
            draw_text(dst, "Who is playing?", 68, WHITE, (W / 2, 70 + math.sin(self.t * 1.6) * 4), outline=INK, ow=5)
        for card in self._shown():
            card.draw(dst)
        if self.removing:
            self.back_btn.draw(dst)
        keys = "F11  full screen      M  sound      Esc  " + ("back" if self.removing else "quit")
        if self.cards and not self.removing:
            keys += "      Del  remove a player"
        draw_text(dst, keys, 18, WHITE, (W / 2, 704), outline=(60, 120, 70), ow=2)
        if self.doomed:
            name = self.doomed.name or "this player"
            dst.blit(self._veil, (0, 0))
            dst.blit(panel(620, 330, WHITE, 40, border=RED, bw=6), (W / 2 - 310, 170))
            words = f"Remove {name}?"
            draw_text(dst, words, fit_size(words, (52, 46, 40, 34), 560), INK, (W / 2, 232))
            gone = "The stars, clothes and treehouse go, for good."
            draw_text(dst, gone, fit_size(gone, (26, 24, 22), 560), SMALL_PRINT, (W / 2, 296))
            self.keep_btn.draw(dst)
            self.remove_btn.draw(dst)


class NameScene(Scene):
    """"What is your name?" The letters can be tapped or typed.

    Somebody new joins in under that name. Or, given a `player`, it is that
    player who gets the name: a game from before there were players has
    nobody's name on it until its owner taps it.
    """

    typing = True
    LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    PER_ROW = 9
    BOX = pygame.Rect(W // 2 - 310, 106, 620, 100)   # where the name is written

    def __init__(self, app, player=None):
        """Set out the letters to tap.

        Args:
            app: The game itself (see App in app.py).
            player: The player who gets the name. Left out, somebody new joins
                in under it.
        """
        super().__init__(app)
        self.player = player
        self.name = ""
        self.taken = False        # is somebody else called this already?
        self.season = season_now()         # the meadow by the cats' home, as it is outside just now
        self.bg = art.home(self.season)
        self.life = SeasonLife(self.season)
        clothes = kept_with(player.save_path) if player else app.wardrobe
        self.cats = [Cat("pumpkin", 132, 664, 0.95, True, clothes.wearing("pumpkin")),
                     Cat("pepper", 1152, 664, 0.95, False, clothes.wearing("pepper"))]
        kw, kh, gap = 78, 64, 10
        x0 = (W - self.PER_ROW * kw - (self.PER_ROW - 1) * gap) / 2

        def key(i, *args, **kwargs):   # the keys go alphabetically: this is not a typewriter
            """Make one key. They go alphabetically: this is not a typewriter.

            Args:
                i: Which key it is, counting from 0.
                *args: What to pass on to Button (see ui.py).
                **kwargs: Anything else to pass on to Button (see ui.py).

            Returns:
                The key.
            """
            rect = (x0 + i % self.PER_ROW * (kw + gap), 258 + i // self.PER_ROW * (kh + 18), kw, kh)
            return Button(rect, *args, radius=18, **kwargs).appear(0.15 + 0.012 * i)

        self.keys = [key(i, letter, BLUE, size=40, tag=letter) for i, letter in enumerate(self.LETTERS)]
        self.rub_btn = key(len(self.LETTERS), color=GREY, icon=art.icon("rub_out", 40))
        self.done_btn = Button((W / 2 - 160, 522, 320, 88), "That's me!", GREEN, size=46).appear(0.5)
        # The way back to "Who is playing?", unless there is nobody there to pick.
        self.back_btn = None
        if app.players.all():
            self.back_btn = Button((14, 10, 124, 50), "Back", GREY, size=28, radius=22).appear(0.2)
        self._refresh()

    def _refresh(self):
        """Bring the screen up to date with the name as it stands."""
        name = tidy(self.name)
        self.taken = bool(name) and self.app.players.taken(name, but=self.player)
        ready = bool(name) and not self.taken
        self.done_btn.enabled = ready
        self.done_btn.look = "normal" if ready else "off"

    def buttons(self):
        """List what there is to tap.

        Returns:
            The letters, and the buttons under them.
        """
        return self.keys + [self.rub_btn, self.done_btn] + ([self.back_btn] if self.back_btn else [])

    # ------------------------------------------------------- spelling
    def add(self, char):
        """Add another letter to the name.

        It has to be one a name can have, and there has to be room for it. A
        name starts with a capital.

        Args:
            char: The letter that was tapped or typed.
        """
        joined = len(char) == 1 and char in " -'" and self.name[-1:].isalnum()   # as in Mary Jane or Jean-Luc
        if len(self.name) >= LONGEST_NAME or not (joined or (len(char) == 1 and char.isalnum())):
            return
        self.name += char if self.name else char.upper()
        self.app.sounds.play("pop", 0.5)
        self._refresh()

    def rub_out(self):
        """Take the last letter away again."""
        if self.name:
            self.name = self.name[:-1]
            self.app.sounds.play("pop", 0.5)
            self._refresh()

    def done(self):
        """Take the name as it stands, and let that player play.

        If there is no name yet, or somebody else has it, nothing happens. If it
        cannot be written down, they can play all the same.
        """
        name = tidy(self.name)
        if not name or self.taken:
            return
        players, player = self.app.players, self.player
        if player:
            players.rename(player, name)
            player.name = name    # (even if it could not be written down, for this sitting)
        else:                     # if nothing can be written down either, play all the same
            player = players.add(name) or Player(name)
        self.app.sounds.play("meow1", 0.8)
        begin(self.app, player)

    def pressed(self, button):
        """Do what a letter or a button says.

        Args:
            button: The button that was tapped.
        """
        if button is self.done_btn:
            self.app.sounds.play("click")
            self.done()
        elif button is self.back_btn:
            self.app.sounds.play("click")
            self.on_escape()
        elif button is self.rub_btn:
            self.rub_out()
        else:   # a tapped letter is small, except at the start of a word
            self.add(button.tag.lower() if self.name[-1:].isalpha() else button.tag)

    def on_key(self, key, char):
        """Type a letter, rub one out, or press "That's me!" with Enter.

        Args:
            key: Which key it was (one of pygame's K_ numbers).
            char: What the key types, or "" if it types nothing.
        """
        if key == pygame.K_BACKSPACE:
            self.rub_btn.press()
            self.rub_out()
        elif key in ENTER:
            if self.done_btn.enabled:
                self.done_btn.press()
            self.done()
        else:
            self.add(char)

    def on_escape(self):
        """Go back to "Who is playing?", or leave the game if nobody plays yet.

        Returns:
            True: this screen always deals with Esc itself.
        """
        if self.back_btn:
            self.app.go(self.app.who)
        else:
            self.app.running = False
        return True

    # ---------------------------------------------------- every frame
    def update(self, dt):
        """Move everything on a little.

        Args:
            dt: Seconds since the last time.
        """
        super().update(dt)
        self.life.update(dt)

    def draw(self, dst):
        """Draw the meadow, the cats, the name so far, and the letters.

        Args:
            dst: The picture to draw on: the game's board.
        """
        dst.blit(self.bg, (0, 0))
        self.life.draw(dst)
        for cat in self.cats:
            cat.draw(dst)
        draw_text(dst, "What is your name?", 60, WHITE, (W / 2, 58), outline=INK, ow=5)
        box = self.BOX
        dst.blit(panel(box.w, box.h, WHITE, 34, border=BLUE, bw=5), box.topleft)
        size = fit_size(self.name, (64, 56, 48, 40), box.w - 70)
        draw_text(dst, self.name, size, INK, box.center)
        if self.t % 1.0 < 0.6:    # a blinking line shows where the next letter will go
            x = box.centerx + (text_width(self.name, size) // 2 + 6 if self.name else 0)
            pygame.draw.rect(dst, BLUE, (x - 2, box.centery - size // 2 + 4, 5, size - 8), border_radius=2)
        if self.taken:
            draw_text(dst, "Somebody is called that already. Try another name!", 24, WARM,
                      (W / 2, 232), outline=WHITE, ow=3)
        elif not self.name:
            draw_text(dst, "Tap the letters, or type them.", 24, INK, (W / 2, 232), outline=WHITE, ow=3)
        for b in self.buttons():
            b.draw(dst)
        draw_text(dst, "F11  full screen      Esc  " + ("back" if self.back_btn else "quit"), 18, WHITE,
                  (W / 2, 704), outline=(60, 120, 70), ow=2)


# ================================================================ title

class TitleScene(Scene):
    # Where the cats' feet are: with a saved game to offer, and a little higher
    # when the tick boxes and the levels need the room underneath. Then how far
    # down the prompt, the tick boxes and the level buttons go.
    FEET, FEET_UP = 512, 465
    PROMPT_Y, TICKS_Y, LEVELS_Y = 483, 505, 577

    def __init__(self, app):
        """Set out the title, and offer a saved game if there is one.

        Args:
            app: The game itself (see App in app.py).
        """
        super().__init__(app)
        self.season = season_now()         # the meadow by the cats' home, as it is outside just now
        self.bg = art.home(self.season)
        self.life = SeasonLife(self.season)
        self.saved = app.saves.load()      # a game to carry on with, or None
        feet = self.FEET if self.saved else self.FEET_UP
        self.cats = [self.cat("pumpkin", 505, feet, 1.2, flip=True), self.cat("pepper", 775, feet, 1.2)]
        self.title = f"{CAT_NAMES[0]} & {CAT_NAMES[1]}"
        self.title_size = fit_size(self.title, (96, 84, 72, 60, 48), W - 440)   # between the corner buttons
        self.shop_btn, self.treehouse_btn = corner_buttons(app, 0.35)
        self.kinds = app.practice.kinds    # the kinds of puzzle ticked to practise (remembered at every tap)
        self.nudge = 0.0                   # while above 0, the prompt asks to keep one ticked
        self.level_btns, self.tick_boxes = [], []
        self.resume_btn = self.new_btn = self.back_btn = None
        # Whose game this is, under their stars. Tapping it lets somebody else play.
        self.player_btn = None
        if app.player:
            name = app.player.name
            size = fit_size(name, (28, 24, 20, 16), 112)   # a long name must not reach the title
            width = text_width(name, size) + 84
            self.player_btn = Button((W - 12 - width, 68, width, 50), name, ORANGE, size=size, radius=22,
                                     icon=art.icon("paw_white", 30)).appear(0.35)
        # The season's badge, under the stars and the player's name. It is only to look at.
        self.badge = season_badge(self.season)
        self.badge_rect = self.badge.get_rect(topright=(W - 12, 130 if self.player_btn else 68))
        if self.saved:
            self._offer_saved_game(0.35)
        else:
            self._offer_levels(0.35)

    def _offer_saved_game(self, delay):
        """Offer two big choices: carry on where we stopped, or begin again.

        Args:
            delay: How long to wait before they pop in, in seconds.
        """
        game, stars = self.saved, self.app.wardrobe.stars
        where = "  ·  ".join((DIFFICULTIES[game["level"]]["label"], LANDS[game["land"]]["name"],
                              f"{stars} star{'' if stars == 1 else 's'}"))
        self.resume_btn = Button((250, 552, 500, 124), "Keep going!", GREEN, size=44, sub=where).appear(delay)
        self.new_btn = Button((780, 552, 250, 124), "New game", BLUE, size=40).appear(delay + 0.12)
        self.level_btns, self.tick_boxes, self.back_btn = [], [], None
        self._cats_to(self.FEET)

    def _offer_levels(self, delay):
        """Offer a tick box for each kind of puzzle, and the three levels.

        Args:
            delay: How long to wait before they pop in, in seconds.
        """
        h, gap = 52, 14
        for size in (24, 22, 20, 18):   # smaller writing if the names are long (see KIND_NAMES in config.py)
            widths = [Checkbox.snug(SIGNS[k], KIND_NAMES[k], size, h) for k in KINDS]
            if sum(widths) + gap * (len(KINDS) - 1) <= W - 60:
                break
        x = (W - sum(widths) - gap * (len(KINDS) - 1)) / 2
        self.tick_boxes = []
        for i, (kind, w) in enumerate(zip(KINDS, widths)):
            self.tick_boxes.append(Checkbox((x, self.TICKS_Y, w, h), SIGNS[kind], KIND_NAMES[kind],
                                            kind in self.kinds, tag=kind, size=size).appear(delay + 0.05 * i))
            x += w + gap
        bw, bh, gap = 300, 100, 36
        x0 = (W - 3 * bw - 2 * gap) / 2
        self.level_btns = []
        for i, (key, color) in enumerate((("easy", GREEN), ("medium", BLUE), ("hard", PURPLE))):
            d = DIFFICULTIES[key]
            self.level_btns.append(
                Button((x0 + i * (bw + gap), self.LEVELS_Y, bw, bh), d["label"], color, size=40,
                       sub=d["blurb"], pips=d["pips"], tag=key).appear(delay + 0.2 + 0.12 * i))
        self.resume_btn = self.new_btn = self.back_btn = None
        if self.saved:   # a way back, in case "New game" was a slip of the finger
            self.back_btn = Button((14, 142, 124, 50), "Back", (150, 160, 186), size=28, radius=22).appear(delay)
        self._cats_to(self.FEET_UP)

    def _cats_to(self, feet):
        """Make the cats hop up to make room for the tick boxes, or back down.

        Args:
            feet: Where their feet should be, down the board.
        """
        for cat in self.cats:
            if cat.y != feet or cat.busy:
                cat.walk_to(cat.x, feet, 0.4, hops=1, height=26)

    def _tick(self, box):
        """Tick or untick a kind of puzzle, and remember it straight away.

        That way a trip to the shop, or another player's turn, does not lose it.
        There must always be something to practise, so the last one ticked stays
        ticked, and the prompt says why.

        Args:
            box: The tick box that was tapped.
        """
        if box.ticked and len(self.kinds) == 1:
            box.shake()
            self.nudge = 2.0
        else:
            box.ticked = not box.ticked
            self.kinds = tuple(b.tag for b in self.tick_boxes if b.ticked)
            self.app.practice.choose(self.kinds)
            self.nudge = 0.0

    def buttons(self):
        """List what there is to tap just now.

        Returns:
            The buttons and the tick boxes.
        """
        return [b for b in (self.shop_btn, self.treehouse_btn, self.player_btn, self.resume_btn, self.new_btn,
                            self.back_btn) if b] + self.tick_boxes + self.level_btns

    def pressed(self, button):
        """Do what a button or a tick box says.

        Args:
            button: The button that was tapped.
        """
        self.app.sounds.play("click")
        if button is self.shop_btn:
            self.app.go(lambda: ShopScene(self.app, back=lambda: TitleScene(self.app)))
        elif button is self.treehouse_btn:
            self.app.go(lambda: TreehouseScene(self.app, back=lambda: TitleScene(self.app)))
        elif button is self.player_btn:
            self.app.go(self.app.who)
        elif button is self.new_btn:
            self._offer_levels(0.05)
        elif button is self.back_btn:
            self._offer_saved_game(0.05)
        elif button is self.resume_btn:
            self.app.sounds.play("meow1", 0.8)
            self.app.journey = Journey.from_save(self.saved)
            self.app.go(lambda: MapScene(self.app))
        elif button in self.tick_boxes:
            self._tick(button)
        else:   # A new game, asking what is ticked. The saved one is kept until this one gets its first star.
            self.app.sounds.play("meow1", 0.8)
            self.app.journey = Journey(button.tag, self.kinds)
            self.app.go(lambda: StoryScene(self.app))

    def on_key(self, key, char):
        """Carry on with the saved game when Enter or the space bar is pressed.

        Args:
            key: Which key it was (one of pygame's K_ numbers).
            char: What the key types, or "" if it types nothing.
        """
        if key in GO_ON and self.resume_btn and self.resume_btn.hit(self.resume_btn.rect.center):
            self.resume_btn.press()
            self.pressed(self.resume_btn)

    def update(self, dt):
        """Move everything on a little.

        Args:
            dt: Seconds since the last time.
        """
        super().update(dt)
        self.life.update(dt)
        self.nudge = max(0.0, self.nudge - dt)

    def draw(self, dst):
        """Draw the meadow, the cats, the title, and the choices.

        Args:
            dst: The picture to draw on: the game's board.
        """
        dst.blit(self.bg, (0, 0))
        self.life.draw(dst)
        for cat in self.cats:
            cat.draw(dst)
        bob = math.sin(self.t * 1.6) * 5
        draw_text(dst, self.title, self.title_size, (255, 150, 46), (W / 2, 84 + bob),
                  outline=WHITE, ow=6, shadow=(196, 104, 30))
        draw_text(dst, "The Big Math Adventure", 50, WHITE, (W / 2, 168 + bob), outline=INK, ow=4)
        y, ink = self.PROMPT_Y, INK
        if self.resume_btn:
            prompt, y = f"Welcome back, {self.app.player.name}!" if self.app.player else "Welcome back!", 532
        elif self.nudge:
            prompt, ink = "Keep at least one ticked!", WARM
        elif self.saved:
            prompt = "New game! Tick what to practise, then pick a level."
        else:
            prompt = "Tick what to practise, then pick a level!"
        draw_text(dst, prompt, 28, ink, (W / 2, y), outline=WHITE, ow=3)
        for b in self.buttons():
            b.draw(dst)
        draw_star_counter(dst, self.app.wardrobe.stars)
        dst.blit(self.badge, self.badge_rect)
        draw_text(dst, "F11  full screen      M  sound      Esc  quit", 18, WHITE,
                  (W / 2, 704), outline=(60, 120, 70), ow=2)


# ================================================================ story

class StoryScene(Scene):
    def __init__(self, app):
        """Get the pages of the story ready, open at the first.

        Args:
            app: The game itself (see App in app.py).
        """
        super().__init__(app)
        a, b = CAT_NAMES
        self.pages = [
            (f"{a} and {b} found an old treasure map!", "wow", "map"),
            ("It shows the way to the Golden Yarn Ball!", "happy", "yarn"),
            ("Help them get there. Solve the puzzles on the way!", "open", "sum"),
        ]
        self.page = 0
        self.page_t = 0.0
        self.season = season_now()         # the meadow by the cats' home, as it is outside just now
        self.bg = art.home(self.season)
        self.life = SeasonLife(self.season)
        self.cats = [self.cat("pumpkin", 250, 640, 1.3, flip=True), self.cat("pepper", 505, 652, 1.3)]
        self.next_btn = Button((W - 340, 588, 260, 92), "Next", GREEN, size=48).appear(0.5)
        self._turn_to(0)

    def _turn_to(self, page):
        """Turn to a page of the story.

        Args:
            page: Which page, counting from 0.
        """
        self.page, self.page_t = page, 0.0
        for cat in self.cats:
            cat.face(self.pages[page][1])
        if page == len(self.pages) - 1:
            self.next_btn.set_label("Let's go!")

    def buttons(self):
        """List what there is to tap.

        Returns:
            The "Next" button.
        """
        return [self.next_btn]

    def pressed(self, button):
        """Turn the page, or set off for the map after the last one.

        Args:
            button: The button that was tapped.
        """
        self.app.sounds.play("click")
        if self.page + 1 < len(self.pages):
            self._turn_to(self.page + 1)
            self.app.sounds.play("pop")
        else:
            self.app.go(lambda: MapScene(self.app))

    def on_key(self, key, char):
        """Turn the page for Enter, the space bar or the right arrow.

        Args:
            key: Which key it was (one of pygame's K_ numbers).
            char: What the key types, or "" if it types nothing.
        """
        if key in GO_ON or key == pygame.K_RIGHT:
            self.next_btn.press()
            self.pressed(self.next_btn)

    def update(self, dt):
        """Move everything on a little.

        Args:
            dt: Seconds since the last time.
        """
        super().update(dt)
        self.life.update(dt)
        self.page_t += dt

    def draw(self, dst):
        """Draw the meadow, the cats, and the page of the story.

        Args:
            dst: The picture to draw on: the game's board.
        """
        dst.blit(self.bg, (0, 0))
        self.life.draw(dst)
        for cat in self.cats:
            cat.draw(dst)
        words, _, picture = self.pages[self.page]
        slide = (1 - ease_out_back(self.page_t / 0.4)) * -50
        dst.blit(panel(980, 220, WHITE, 36, border=ORANGE, bw=5), (150, 46 + slide))
        lines = wrap(words, 46, 880)
        for i, line in enumerate(lines):
            draw_text(dst, line, 46, INK, (W / 2, 156 + slide + (i - (len(lines) - 1) / 2) * 60))

        pop = ease_out_back((self.page_t - 0.15) / 0.4) if self.page_t > 0.15 else 0
        cx, cy = 900, 430 + math.sin(self.t * 2) * 6
        if pop > 0.03:
            if picture == "sum":
                draw_text(dst, "2 + 1 = 3", 92, WHITE, (cx, cy), outline=INK, ow=6, zoom=pop)
            else:
                img = art.icon("map", 200) if picture == "map" else art.yarn_ball(200)
                if pop != 1:
                    img = pygame.transform.smoothscale(img, (round(200 * pop), round(200 * pop)))
                dst.blit(img, img.get_rect(center=(cx, round(cy))))
        self.next_btn.draw(dst)


# ================================================================== map

class MapScene(Scene):
    def __init__(self, app, arriving=False):
        """Unroll the map, with the cats at the next land.

        Args:
            app: The game itself (see App in app.py).
            arriving: True if they have just finished a land, so that they walk
                over from there.
        """
        super().__init__(app)
        self.j = app.journey
        self.land = self.j.land
        self.bg = art.map_background()
        self.trail = art.map_trail()
        here = art.MAP_NODES[self.land]
        start = art.MAP_NODES[self.land - 1] if arriving and self.land > 0 else here
        self.cats = [self.cat("pumpkin", start[0] - 27, start[1] - 44, 0.36, flip=True),
                     self.cat("pepper", start[0] + 27, start[1] - 44, 0.36)]
        self.go_btn = Button((W / 2 - 130, 574, 260, 92), "Go!", GREEN, size=56)
        self.shop_btn, self.treehouse_btn = corner_buttons(app, 0.6)
        if start != here:
            for cat, dx in zip(self.cats, (-27, 27)):
                cat.walk_to(here[0] + dx, here[1] - 44, 1.5, hops=5, delay=0.5)
            for i in range(5):
                self.after(0.5 + i * 0.3, lambda: app.sounds.play("hop", 0.5))
            self.go_btn.appear(2.2)
        else:
            self.go_btn.appear(0.6)
        self._veil = art.dot((250, 234, 194), 57).copy()
        self._veil.set_alpha(150)
        self._spark = art.icon("sparkle", 26).copy()

    def buttons(self):
        """List what there is to tap.

        Returns:
            The buttons.
        """
        return [self.go_btn, self.shop_btn, self.treehouse_btn]

    def pressed(self, button):
        """Go to the land, the shop or the treehouse.

        Args:
            button: The button that was tapped.
        """
        self.app.sounds.play("click")
        if button is self.shop_btn:
            self.app.go(lambda: ShopScene(self.app, back=lambda: MapScene(self.app)))
        elif button is self.treehouse_btn:
            self.app.go(lambda: TreehouseScene(self.app, back=lambda: MapScene(self.app)))
        else:
            self.app.go(lambda: LandScene(self.app))

    def on_key(self, key, char):
        """Set off for the land when Enter or the space bar is pressed.

        Args:
            key: Which key it was (one of pygame's K_ numbers).
            char: What the key types, or "" if it types nothing.
        """
        if key in GO_ON and self.go_btn.hit(self.go_btn.rect.center):
            self.go_btn.press()
            self.pressed(self.go_btn)

    def draw(self, dst):
        """Draw the map: the path, the lands, the treasure and the cats.

        Args:
            dst: The picture to draw on: the game's board.
        """
        dst.blit(self.bg, (0, 0))
        land = LANDS[self.land]
        draw_text(dst, f"Next stop: {land['name']}!", 50, INK, (W / 2, 96))

        tx, ty = art.MAP_TREASURE
        spots = art.MAP_NODES + [art.MAP_TREASURE]
        for x, y, leg in self.trail:
            if min(math.hypot(x - sx, y - sy) for sx, sy in spots) < 66:
                continue
            if abs(x - tx) < 110 and abs(y - ty - 72) < 20:   # keep clear of the label
                continue
            walked = leg < self.land
            img = art.dot(ORANGE if walked else (198, 162, 106), 6 if walked else 5)
            dst.blit(img, img.get_rect(center=(round(x), round(y))))

        for i, (x, y) in enumerate(art.MAP_NODES):
            spot = LANDS[i]
            if i == self.land:
                pulse = 0.5 + 0.5 * math.sin(self.t * 4)
                ring = art.dot(spot["accent"], round(60 + 8 * pulse))
                dst.blit(ring, ring.get_rect(center=(x, y)))
            for color, r in ((art.OUT, 55), (spot["accent"], 51), ((255, 250, 238), 42)):
                img = art.dot(color, r)
                dst.blit(img, img.get_rect(center=(x, y)))
            pic = art.icon(THING_ICON[spot["key"]], 58)
            dst.blit(pic, pic.get_rect(center=(x, y)))
            if i > self.land:
                dst.blit(self._veil, self._veil.get_rect(center=(x, y)))
            if i < self.land:
                star = art.icon("star", 44)
                dst.blit(star, star.get_rect(center=(x + 38, y - 38)))
            draw_text(dst, spot["name"], 22, INK, (x, y + 76), alpha=255 if i <= self.land else 120)

        ball = art.yarn_ball(112)
        dst.blit(ball, ball.get_rect(center=(tx + 4, ty - 4)))
        for i, (dx, dy) in enumerate(((-58, -34), (54, -46), (60, 30))):
            self._spark.set_alpha(round(255 * (0.5 + 0.5 * math.sin(self.t * 3 + i * 2.1))))
            dst.blit(self._spark, self._spark.get_rect(center=(tx + dx, ty + dy)))
        draw_text(dst, "Golden Yarn Ball", 22, INK, (tx - 4, ty + 72))

        for cat in self.cats:
            cat.draw(dst)
        for b in self.buttons():
            b.draw(dst)
        draw_star_counter(dst, self.app.wardrobe.stars)


# ================================================================= land

class LandScene(Scene):
    """Where the sums happen. Each right answer moves the cats one stone on.

    How a sum is put, and how the answer is given, is up to the game the
    land plays (see games.py); the rest is the same in every land.
    """

    CARD = pygame.Rect(260, 62, 760, 272)
    ROOM = (CARD.w - 40, 96)    # how wide and how high the things to count can be, between the caption and the sum

    def __init__(self, app):
        """Set the land up, with the cats walking in to where they had got to.

        A saved game that is carrying on brings back its Uh-oh! too, if there
        was one.

        Args:
            app: The game itself (see App in app.py).
        """
        super().__init__(app)
        self.j = app.journey
        self.index = self.j.land
        self.land = LANDS[self.index]
        self.key = self.land["key"]
        self.accent = self.land["accent"]
        self.last = self.index == len(LANDS) - 1
        self.cap = self.j.cfg["caps"][self.index]   # the biggest number in this land
        self.bg = art.background(self.key)
        self.life = Ambient(self.key)
        self.thing = THING_ICON[self.key]

        # The cats walk in from the left to where they had got to: the first
        # two stones, or further along if this is a saved game carrying on.
        done = self.j.solved
        s0, s1 = art.STONES[done], art.STONES[done + 1]
        self.follower = self.cat("pepper", art.STONES[0][0] - 420, s0[1], 0.68, flip=True)
        self.leader = self.cat("pumpkin", art.STONES[1][0] - 420, s1[1], 0.68, flip=True)
        self.cats = [self.follower, self.leader]
        walk = 1.3 + 0.2 * done
        self.follower.walk_to(s0[0], s0[1], walk, hops=3 + done)
        self.leader.walk_to(s1[0], s1[1], walk, hops=3 + done)

        self.phase = "enter"   # enter -> ask -> cheer -> ask ... -> done
        self.q = None
        self._games = {}
        # Until the first puzzle comes, the land shows the game its first kind
        # of puzzle is played with, so the stars only wait in the sky on
        # Starry Hill when its puzzles are answered with them.
        maker = self.j.maker
        self.game = self._game(maker.game_for(self.index, maker.ops[self.index][0]))
        self.hint_btn = None
        self.next_btn = None
        self.hint_on = False
        self.tries = 0
        self.caption, self.caption_size = "", 28
        self.sum_size = SUM_SIZES[0]
        self.dots = None
        self.card_t = self.hint_t = self.reveal_t = self.done_t = 0.0
        self.toast, self.toast_t = "", 0.0
        self.praise, self.praise_t, self.praise_color = "", 9.0, PINK
        self.typed, self.typed_t = "", 0.0
        self.bits = Bits()
        self.flying = []                   # stars on their way to the counter
        self.shown_stars = app.wardrobe.stars
        self.star_bump = 0.0
        self._faded = {}
        self._spark = art.icon("sparkle", 24).copy()
        # This land's Uh-oh! moment (see dangers.py), once it has come. A
        # saved game carrying on brings it back just as it was; or, if none of
        # its puzzles had been solved yet, it comes again, "Uh-oh!" and all.
        self.danger = None
        self.fixing = False                # is the puzzle on the card one that puts it right?
        self.shout, self.shout_t = None, 9.0   # "Uh-oh!" or "Hooray!", and the words under it
        after = self.j.danger_after
        if after is not None and done >= after and not (self.j.in_danger and self.j.fixed == 0):
            self.danger = uh_oh.make(self.key, after, app.sounds, steps=self.j.fixed, over=not self.j.in_danger)
        self.after(walk + 0.6, self._next)

    @property
    def solved(self):
        """How many puzzles are done in this land."""
        return self.j.solved

    # ---------------------------------------------------- asking a sum
    def _game(self, name):
        """Fetch a game, as it is played in this land.

        There is one of each at most, so a game can keep things from one sum to
        the next.

        Args:
            name: Which game (see GAMES in games.py).

        Returns:
            The game.
        """
        if name not in self._games:
            self._games[name] = GAMES[name](self)
        return self._games[name]

    def ask(self):
        """Put the next puzzle on the card."""
        self.q = q = self.j.maker.make(self.index)
        self.phase = "ask"
        self.fixing = self.j.in_danger
        self.tries = 0
        self.card_t = self.reveal_t = self.toast_t = 0.0
        self.typed = ""
        self.hint_on = self.j.cfg["show_dots"]
        self.hint_t = -0.35
        self.game = self._game(q.game)
        self.game.ask(q)
        self._set_caption(self.game.caption())
        # Three-digit sums are too wide for the card at full size.
        self.sum_size = next((s for s in SUM_SIZES if self._sum_width(s) <= self.CARD.w - 100), SUM_SIZES[-1])
        self._lay_out_dots()
        self.hint_btn = None
        if not self.hint_on:
            self.hint_btn = Button((W / 2 - 96, self.CARD.y + 70, 192, 54), "Hint", YELLOW,
                                   size=30, icon=art.icon("bulb", 36), ink=INK, radius=22).appear(0.5)
        for cat in self.cats:
            cat.face("open")

    def _set_caption(self, words):
        """Change the words at the top of the card, sized to fit.

        Args:
            words: The new words.
        """
        self.caption = words
        self.caption_size = fit_size(words, (28, 26, 24, 22, 20), self.CARD.w - 60)

    def _sum_widths(self, size):
        """Measure each part of the big sum.

        The part the player has to find gets room for whatever may stand there.

        Args:
            size: The size of the writing.

        Returns:
            How wide each part is, from left to right.
        """
        slot = max(text_width(s, size) for s in self.game.slot_fits())
        return [slot if s is None else text_width(s, size) for s in self.game.sum()]

    def _sum_width(self, size):
        """Measure the whole of the big sum, with the spaces in it.

        Args:
            size: The size of the writing.

        Returns:
            How wide it is.
        """
        widths = self._sum_widths(size)
        return sum(widths) + (len(widths) - 1) * round(size * SUM_GAP)

    def _lay_out_dots(self):
        """Work out where the things to count go on the card.

        They are pictures in rows of five (or ten), or Montessori beads once the
        numbers are too big for pictures. Comparing gets two piles side by side,
        like adding, but with no "+" between them. Times and sharing get equal
        groups (see _lay_out_groups).

        What it finds is kept in `dots`: the things to count ("cells"), the
        tinted boxes they stand in ("boxes"), how big the pictures are ("size"),
        and where a "+" goes ("plus_x", or None for no "+"). Everything is
        measured from the middle of the counting area.
        """
        q = self.q
        if q.op in ("*", "/"):
            self.dots = self._lay_out_groups()
            return
        adding = q.op == "+"
        two = adding or q.op == COMPARE   # a pile for each number
        if max(q.a, q.b) > MOST_PICTURES:
            # Adding (and comparing): one pile of beads for each number. Taking
            # away: what is left, then the ghosts of what went (so 50 - 23 shows 27 and 23).
            piles = [[(q.a, False)], [(q.b, False)]] if two else [[(q.answer, False), (q.b, True)]]
            self.dots = self._lay_out_beads(piles)
            if not adding:
                self.dots["plus_x"] = None   # two piles to compare, not to add up
            return
        wide = max(q.a, q.b) > 10
        per_row = 10 if wide else 5
        if wide:
            size, step = (26, 28) if two else (32, 34)
        elif max(q.a, q.b) <= 5:
            size, step = 50, 56    # just one row each, so they can be nice and big
        else:
            size, step = 36, 40
        blocks = []
        for n in ([q.a, q.b] if two else [q.a]):
            cols, rows = min(n, per_row), (n + per_row - 1) // per_row
            blocks.append((n, cols * step + (8 if cols > 5 else 0), rows * step))
        gap = 60
        total = sum(w for _, w, _ in blocks) + gap * (len(blocks) - 1)
        x = -total / 2
        cells, boxes, order = [], [], 0
        for group, (n, w, h) in enumerate(blocks):
            boxes.append((x - 8, -h / 2 - 6, w + 16, h + 12, group))
            for i in range(n):
                col, row = i % per_row, i // per_row
                cx = x + col * step + (8 if col >= 5 else 0) + step / 2
                cy = -h / 2 + row * step + step / 2
                crossed = not two and i >= q.a - q.b
                cells.append(("pic", cx, cy, crossed, order, group))
                order += 1
            x += w + gap
        plus_x = -total / 2 + blocks[0][1] + gap / 2 if adding else None
        self.dots = dict(size=size, cells=cells, boxes=boxes, plus_x=plus_x)

    def _lay_out_groups(self):
        """Work out where equal groups go, for times and sharing.

        Each group has a box of its own. 3 × 4 is 3 groups of 4, and 12 ÷ 3 is
        12 shared out into 3 groups: 3 groups of 4 again. They are pictures if
        there are no more than MOST_PICTURES altogether, otherwise a pile of
        beads for each group (so 3 × 7 is three white 7-bars, as with the bead
        bars in class).

        When there are too many groups to fit side by side, there is just one
        pile instead, of the answer: everything, for times, or one group, for
        sharing. That pile is beads, unless it is small enough for pictures (as
        it may be in sharing).

        Returns:
            Where everything goes (see _lay_out_dots).
        """
        q = self.q
        groups, each = (q.a, q.b) if q.op == "*" else (q.b, q.answer)
        if groups * each <= MOST_PICTURES:
            return self._lay_out_pictures(groups, each)
        dots = self._lay_out_beads([[(each, False)]] * groups, GROUP_GAP + 16, snug=True)   # (gap: bead to bead)
        if max(x + w for x, _, w, _, _ in dots["boxes"]) > self.ROOM[0] / 2:     # too many groups to fit
            if q.answer <= MOST_PICTURES:
                return self._lay_out_pictures(1, q.answer)
            dots = self._lay_out_beads([[(q.answer, False)]])
        dots["plus_x"] = None
        return dots

    def _lay_out_pictures(self, groups, each):
        """Work out where equal groups of pictures go, as big as will fit.

        A group is one row if there is room (of ten at most), or else two or
        three rows, as even as can be. The groups stand side by side, or in two
        lines when there are a great many.

        Args:
            groups: How many groups there are.
            each: How many pictures there are in each.

        Returns:
            Where everything goes (see _lay_out_dots).
        """
        room_w, room_h = self.ROOM
        # Every way of setting them out, best first: bigger pictures, then one
        # line of groups, then fewer rows in a group. The first that fits wins.
        ways = [(size, step, lines, -(-each // rows)) for size, step in GROUP_PICTURES for lines in (1, 2)
                for rows in range(-(-each // 10), each + 1)]
        for size, step, lines, cols in ways:
            rows, across = -(-each // cols), -(-groups // lines)          # (across: groups in the longest line)
            w, h = cols * step + (cols - 1) // 5 * 8 + 16, rows * step + 12   # with a little gap after every five
            if across * w + (across - 1) * GROUP_GAP <= room_w and lines * h + (lines - 1) * 8 <= room_h:
                break
        cells, boxes, order = [], [], 0
        top = -(lines * h + (lines - 1) * 8) / 2
        for line in range(lines):
            here = min(across, groups - line * across)     # how many groups in this line
            x, y = -(here * w + (here - 1) * GROUP_GAP) / 2, top + line * (h + 8)
            for n in range(here):
                boxes.append((x, y, w, h, (n + line) % 2))     # neighbours take turns with the tints
                for i in range(each):
                    col, row = i % cols, i // cols
                    cells.append(("pic", x + 8 + col * step + col // 5 * 8 + step / 2, y + 6 + row * step + step / 2,
                                  False, order, line * across + n))
                    order += 1
                x += w + GROUP_GAP
        return dict(size=size, cells=cells, boxes=boxes, plus_x=None)

    def _lay_out_beads(self, piles, gap=60, snug=False):
        """Work out where Montessori beads go, for bigger numbers.

        There are golden hundred squares, golden ten bars, and one bar for the
        ones, coloured by how many beads it has (47 is four ten bars and a white
        7-bar). The bars of ones stand on the same floor as the tens.

        In the cells, a piece of beads is given by what it is worth: 100, 10, or
        1 to 9 for a bar of ones.

        Args:
            piles: What goes in each tinted box: a list of (number, crossed
                out?). Each number is laid out in turn, so 50 - 23 shows 27 and
                then the ghost of 23.
            gap: The space between boxes. Left out, there is room for a "+".
            snug: True to make boxes of nothing but ones only as tall as the
                tallest bar, rather than as tall as a ten.

        Returns:
            Where everything goes (see _lay_out_dots).
        """
        bead = art.BLOCK
        most = max(number for group in piles for number, _ in group)
        tall = (most if snug and most < 10 else 10) * bead   # where the floor is
        between = 10
        groups = []                     # (pieces, width) for each box
        for group in piles:
            pieces, x = [], 0
            for number, crossed in group:
                hundreds, tens, ones = number // 100, number // 10 % 10, number % 10
                for piece, count in ((100, hundreds), (10, tens), (ones, 1 if ones else 0)):
                    if not count:
                        continue
                    w = art.beads(piece).get_width()
                    y = 0 if piece >= 10 else (tall - piece * bead) / 2      # standing on the floor
                    for i in range(count):
                        pieces.append((piece, x + i * (w + 4) + w / 2, y, crossed))
                    x += count * w + (count - 1) * 4 + between
            groups.append((pieces, x - between))
        total = sum(w for _, w in groups) + gap * (len(groups) - 1)
        x = -total / 2
        cells, boxes, order = [], [], 0
        for group, (pieces, w) in enumerate(groups):
            boxes.append((x - 8, -tall / 2 - 6, w + 16, tall + 12, group))
            for piece, px, py, crossed in pieces:
                cells.append((piece, x + px, py, crossed, order, group))
                order += 1
            x += w + gap
        plus_x = -total / 2 + groups[0][1] + gap / 2 if len(groups) > 1 else None
        return dict(size=0, cells=cells, boxes=boxes, plus_x=plus_x)

    def _count_image(self, kind, crossed, group):
        """Fetch the picture of one thing to count.

        Args:
            kind: "pic" for a picture, or what a piece of beads is worth.
            crossed: True if it has been taken away, which makes it pale.
            group: Which box it is in. The second of two piles faces the first.

        Returns:
            The picture.
        """
        if kind != "pic":
            return art.beads(kind, gone=crossed)
        size = self.dots["size"]
        img = art.icon(self.thing, size, flip=group == 1 and self.q.op in ("+", COMPARE))   # two piles face each other
        if crossed:
            key = (size, group)
            if key not in self._faded:
                self._faded[key] = img.copy()
                self._faded[key].set_alpha(115)
            img = self._faded[key]
        return img

    def show_hint(self):
        """Bring out the things to count, if they are not out already."""
        if not self.hint_on:
            self.hint_on, self.hint_t = True, 0.0
            if self.hint_btn:
                self.hint_btn.vanish()

    # -------------------------------------------------------- answering
    def buttons(self):
        """List what there is to tap just now.

        Returns:
            The game's own buttons, then "Hint" and "Next" if they are there.
        """
        out = list(self.game.buttons())
        if self.hint_btn:
            out.append(self.hint_btn)
        if self.next_btn:
            out.append(self.next_btn)
        return out

    def pressed(self, button):
        """Give a hint, go on to the map, or pass the tap on to the game.

        Args:
            button: The button that was tapped.
        """
        if button is self.hint_btn:
            self.app.sounds.play("pop")
            self.show_hint()
        elif button is self.next_btn:
            self.app.sounds.play("click")
            self.j.next_land()
            self.app.go(lambda: MapScene(self.app, arriving=True))
        else:
            self.pick(button)

    def on_key(self, key, char):
        """Type an answer, or press Enter or the space bar.

        Only digits count, or the signs when comparing.

        Args:
            key: Which key it was (one of pygame's K_ numbers).
            char: What the key types, or "" if it types nothing.
        """
        if char and char in self.game.KEYS and self.phase == "ask":   # digits, or the signs when comparing
            self.typed += char
            self.typed_t = 0.8
            self._check_typed(final=False)
        elif key in GO_ON:
            if self.next_btn and self.next_btn.hit(self.next_btn.rect.center):
                self.next_btn.press()
                self.pressed(self.next_btn)
            elif self.phase == "ask":
                self.game.enter()

    def _check_typed(self, final):
        """Try what has been typed so far as the answer.

        Typing a number (or a sign, when comparing) works as well as clicking.
        What it does is up to the game.

        Args:
            final: True if the player has stopped typing.
        """
        if self.game.typed(self.typed, final):
            self.typed = ""

    def pick(self, button):
        """Pass a tap on to the game, if there is a puzzle to answer.

        A tap ends any typing, so the next digit typed begins a new number.
        Enter counts as a tap on "Done".

        Args:
            button: What was tapped.
        """
        if self.phase == "ask" and button.enabled:
            self.typed = ""
            self.game.pressed(button)

    def wrong(self, button=None, switch_off=True):
        """Say gently that this is not the answer.

        Nothing is lost: the thing that was tapped shakes and is switched off,
        and out come the things to count.

        Args:
            button: What was tapped, or None if there is nothing to shake or
                switch off (a typed number that is on none of them).
            switch_off: False to leave it switched on, if the game says so.
        """
        self.tries += 1
        if button is not None:
            button.shake()
            if switch_off:
                button.look = "off"
                button.enabled = False
        self.app.sounds.play("wrong")
        self.toast, self.toast_t = random.choice(TRY_AGAIN), 2.4
        self.show_hint()
        for cat in self.cats:
            cat.face("think", 1.3)

    def right(self, button):
        """Celebrate the right answer.

        It earns a star, the game is saved, and the cats hop on a stone. If the
        puzzle helps to put an Uh-oh! right, that moves on a step instead.

        Args:
            button: What was tapped to give the answer.
        """
        j, sounds = self.j, self.app.sounds
        j.stars += 1
        self.app.wardrobe.earn(1)   # a star to spend in the dressing-up shop
        if self.tries == 0:
            j.first_try += 1
        if self.fixing:
            j.fixed += 1            # one step nearer putting the Uh-oh! right
        else:
            j.solved += 1
        self.app.save_progress()
        self.phase = "cheer"
        self.reveal_t = self.toast_t = 0.0
        self.typed = ""
        self.game.won(button)
        self._set_caption(self.game.caption(found=True))
        if self.hint_btn:
            self.hint_btn.vanish()

        sounds.play("correct")
        meow = "meow1" if j.stars % 2 else "meow2"
        self.after(0.55, lambda: sounds.play(meow, 0.7))
        cx, cy = button.rect.center
        self.bits.burst(cx, cy, [art.icon("star", 30), art.icon("star", 22), art.icon("heart", 22)], n=18)
        self.flying.append(dict(x0=cx, y0=cy, t=-0.15, dur=0.8))
        self.praise, self.praise_t = random.choice(PRAISE), -0.25
        self.praise_color = random.choice((PINK, ORANGE, GREEN, BLUE, PURPLE))

        for cat in self.cats:
            cat.face("happy", 1.7)
        if self.fixing:   # the cats cheer where they stand, and the Uh-oh! moves on a step
            self.danger.step()
            for i, cat in enumerate(self.cats):
                self.after(0.3 + 0.18 * i, lambda cat=cat: cat.jump(1))
            self.after(1.8, self.ask if j.in_danger else self._hooray)
            return
        self.leader.hop_to(*art.STONES[self.solved + 1], delay=0.35)
        self.follower.hop_to(*art.STONES[self.solved], delay=0.6)
        self.after(0.35, lambda: sounds.play("hop", 0.8))
        self.after(0.6, lambda: sounds.play("hop", 0.6))
        self.after(1.8, self._finish if self.solved >= QUESTIONS_PER_LAND else self._next)

    def _next(self):
        """Go on to the next puzzle, or to this land's Uh-oh! if it is time.

        This happens after a right answer, and as the land begins. The Uh-oh!
        comes when the cats have just got to the stone where it waits.
        """
        if self.j.in_danger and self.danger is None:
            self._uh_oh()
        else:
            self.ask()

    # ----------------------------------------------------- uh-oh!
    SHOUT = 2.0   # how long "Uh-oh!" or "Hooray!" stays up, in seconds

    def _uh_oh(self):
        """Let something get in the cats' way (see dangers.py and uh_oh.py).

        It waits for them to land from their hop, then arrives with a gentle
        "uh-oh"; the cats look surprised, and a banner says what it is. Then
        come the puzzles that put it right.
        """
        if any(cat.busy for cat in self.cats):
            self.after(0.1, self._uh_oh)
            return
        self.phase = "uhoh"
        self.danger = uh_oh.make(self.key, self.j.danger_after, self.app.sounds)
        self.danger.arrive()
        self.shout, self.shout_t = ("Uh-oh!", self.danger.words.line), 0.0
        self.app.sounds.play("uh_oh", 0.8)
        for cat in self.cats:
            cat.face("wow", 2.3)
        self.after(self.SHOUT + 0.2, self._ask_when_ready)

    def _hooray(self):
        """Give the Uh-oh! its happy ending: it is put right.

        Then the land carries on.
        """
        self.phase = "hooray"
        self.danger.put_right()
        self.shout, self.shout_t = ("Hooray!", self.danger.words.cheer), 0.0
        sounds = self.app.sounds
        sounds.play("hooray")
        self.after(0.5, lambda: sounds.play("meow1", 0.7))
        self.after(0.8, lambda: sounds.play("meow2", 0.7))
        for cat in self.cats:
            cat.face("happy", self.danger.END)
            cat.jump(2)
        for i in range(30):
            self.bits.add(art.confetti(i), random.uniform(W * 0.15, W * 0.85), random.uniform(-120, -10),
                          random.uniform(-40, 40), random.uniform(120, 240), life=3.2,
                          gravity=40, spin=random.uniform(-300, 300))
        self.after(self.danger.END + 0.2, self._ask_when_ready)

    def _ask_when_ready(self):
        """Ask the next puzzle, as soon as the Uh-oh! lets us.

        It may still be arriving, or in the middle of its happy ending.
        """
        if self.danger.busy:
            self.after(0.1, self._ask_when_ready)
        else:
            self.ask()

    def _finish(self):
        """Celebrate the end of the land.

        In the last land the cats go straight on to the treasure.
        """
        self.phase = "done"
        self.done_t = self.card_t = 0.0
        self.game.clear()
        self.hint_btn = None
        for cat in self.cats:
            cat.face("happy")
            cat.jump(-1)
        if self.last:  # the treasure! Straight to the ending.
            self.app.go(lambda: FinaleScene(self.app))
            return
        sounds = self.app.sounds
        sounds.play("fanfare")
        for i in range(QUESTIONS_PER_LAND):
            self.after(0.5 + i * 0.16, lambda: sounds.play("pop", 0.6))
        for i in range(44):
            self.bits.add(art.confetti(i), random.uniform(40, W - 40), random.uniform(-160, -10),
                          random.uniform(-40, 40), random.uniform(120, 260), life=4.0,
                          gravity=40, spin=random.uniform(-300, 300))
        self.next_btn = Button((W / 2 - 120, 354, 240, 88), "Next", GREEN,
                               size=50).appear(0.8 + QUESTIONS_PER_LAND * 0.16)

    # ------------------------------------------------------ every frame
    def update(self, dt):
        """Move everything on a little.

        Args:
            dt: Seconds since the last time.
        """
        super().update(dt)
        self.life.update(dt)
        self.bits.update(dt)
        self.game.update(dt)
        self.card_t += dt
        self.hint_t += dt
        self.reveal_t += dt
        self.praise_t += dt
        self.done_t += dt
        self.toast_t = max(0.0, self.toast_t - dt)
        self.star_bump = max(0.0, self.star_bump - dt)
        self.shout_t += dt
        if self.danger:
            self.danger.update(dt)
        if self.typed:
            self.typed_t -= dt
            if self.typed_t <= 0:
                self._check_typed(final=True)
        for star in list(self.flying):
            star["t"] += dt
            if star["t"] >= star["dur"]:
                self.flying.remove(star)
                self.shown_stars += 1
                self.star_bump = 0.25
                self.app.sounds.play("star", 0.7)

    def draw(self, dst):
        """Draw the land, the cats, the puzzle, and any celebration.

        Args:
            dst: The picture to draw on: the game's board.
        """
        dst.blit(self.bg, (0, 0))
        self.life.draw(dst)
        stone = art.stone(self.key)
        ax, ay = art.STONE_ANCHOR
        for i, (x, y) in enumerate(art.STONES):
            if not (self.danger and i == self.danger.hidden_stone):   # (one that floated away)
                dst.blit(stone, (round(x - ax), round(y - ay)))
        self._draw_goal(dst)
        if self.danger:
            self.danger.draw(dst)
        for cat in sorted(self.cats, key=lambda c: c.y):
            cat.draw(dst)
        self._draw_hud(dst)
        if self.phase in ("ask", "cheer"):
            self._draw_card(dst)
        elif self.phase == "done" and not self.last:
            self._draw_done(dst)
        self.game.draw(dst)
        for b in self.buttons():
            b.draw(dst)
        self.bits.draw(dst)
        self._draw_flying(dst)
        self._draw_praise(dst)
        self._draw_banner(dst)
        self._draw_shout(dst)

    def _draw_goal(self, dst):
        """Draw what is at the end of the path: a flag, or the treasure.

        Args:
            dst: The picture to draw on: the game's board.
        """
        gx, gy = art.GOAL
        if not self.last:
            dst.blit(art.flag(self.accent), (gx - 16, gy - 128))
            return
        light = art.glow(200, (255, 230, 120))
        dst.blit(light, light.get_rect(center=(gx - 8, gy - 46)))
        ball = art.yarn_ball(100)
        dst.blit(ball, ball.get_rect(center=(gx - 4, round(gy - 50 + math.sin(self.t * 2.2) * 4))))
        for i, (dx, dy) in enumerate(((-52, -86), (34, -100), (44, -30))):
            self._spark.set_alpha(round(255 * (0.5 + 0.5 * math.sin(self.t * 3.2 + i * 2.1))))
            dst.blit(self._spark, self._spark.get_rect(center=(gx + dx, gy + dy)))

    def _draw_hud(self, dst):
        """Draw how far the cats have got, at the top left, and the stars.

        Usually that is the land's name and a paw for each puzzle solved here.
        While an Uh-oh! waits to be put right, what puts it right takes their
        place, with a mark for each of its puzzles that fills as it is solved.

        Args:
            dst: The picture to draw on: the game's board.
        """
        if self.danger and self.danger.on:
            words, n, marks = self.danger.words.goal, dangers.PUZZLES, self.danger.steps
            ww = text_width(words, 24)
            dst.blit(panel(ww + 52 + n * 30, 46, WHITE, 23, border=self.accent, bw=3), (14, 10))
            draw_text(dst, words, 24, INK, (34, 32), anchor="midleft")
            for i in range(n):
                mark = art.danger_mark(self.key, i < marks, 26)
                if i == marks - 1 and 0 < self.danger.step_t < 0.3:   # the newest one pops in
                    size = round(26 * ease_out_back(self.danger.step_t / 0.3))
                    mark = pygame.transform.smoothscale(mark, (max(2, size), max(2, size)))
                dst.blit(mark, mark.get_rect(center=(59 + ww + i * 30, 33)))
        else:
            name = self.land["name"]
            nw = text_width(name, 24)
            dst.blit(panel(nw + 52 + QUESTIONS_PER_LAND * 30, 46, WHITE, 23, border=self.accent, bw=3), (14, 10))
            draw_text(dst, name, 24, INK, (34, 32), anchor="midleft")
            for i in range(QUESTIONS_PER_LAND):
                dst.blit(art.icon("paw_on" if i < self.solved else "paw_off", 26), (46 + nw + i * 30, 20))
        draw_star_counter(dst, self.shown_stars, self.star_bump / 0.25)

    def _draw_card(self, dst):
        """Draw the card with the puzzle on it, sliding in from above.

        Args:
            dst: The picture to draw on: the game's board.
        """
        slide = (1 - ease_out_back(self.card_t / 0.4)) * -70
        x, y = self.CARD.x, self.CARD.y + slide
        cx = self.CARD.centerx
        dst.blit(panel(self.CARD.w, self.CARD.h, WHITE, 34, border=self.accent, bw=5), (x, round(y)))
        if self.toast_t > 0:
            draw_text(dst, self.toast, 28, (232, 104, 56), (cx, y + 34))
        else:
            draw_text(dst, self.caption, self.caption_size, (104, 112, 150), (cx, y + 34))
        if self.hint_on:
            self._draw_dots(dst, cx, y + 100)
        self._draw_sum(dst, cx, y + 208)

    def _draw_dots(self, dst, cx, cy):
        """Draw the things to count, popping out one after another.

        Args:
            dst: The picture to draw on: the game's board.
            cx: The middle of the counting area, across.
            cy: The middle of the counting area, down.
        """
        d, q = self.dots, self.q
        size = d["size"]
        tints = BOX_TINTS[q.op]
        for bx, by, bw, bh, tint in d["boxes"]:
            dst.blit(panel(round(bw), round(bh), tints[tint % len(tints)], 14), (round(cx + bx), round(cy + by)))
        if d["plus_x"] is not None:
            draw_text(dst, "+", 40, PLUS, (cx + d["plus_x"], cy - 2))
        pace = min(0.035, 1.4 / max(1, len(d["cells"])))   # one after another, but all out within a second or two
        for kind, x, y, crossed, order, group in d["cells"]:
            age = self.hint_t - order * pace
            if age <= 0:
                continue
            img = self._count_image(kind, crossed, group)
            if age < 0.22:
                grow = ease_out_back(age / 0.22)
                img = pygame.transform.smoothscale(
                    img, (max(2, round(img.get_width() * grow)), max(2, round(img.get_height() * grow))))
            dst.blit(img, img.get_rect(center=(round(cx + x), round(cy + y))))
            if crossed and age >= 0.22:
                mark = art.icon("cross", CROSS_SIZE.get(kind, CROSS_SIZE[10]) if kind != "pic" else round(size * 0.8))
                dst.blit(mark, mark.get_rect(center=(round(cx + x), round(cy + y))))

    def _draw_sum(self, dst, cx, cy):
        """Draw the big sum.

        Args:
            dst: The picture to draw on: the game's board.
            cx: Its middle, across.
            cy: Its middle, down.
        """
        game, size = self.game, self.sum_size
        gap = round(size * SUM_GAP)
        widths = self._sum_widths(size)
        x = cx - (sum(widths) + gap * (len(widths) - 1)) / 2
        for s, w in zip(game.sum(), widths):
            if s is not None:
                draw_text(dst, s, size, SIGN_COLORS.get(s, INK), (x + w / 2, cy))
            elif self.phase == "cheer":   # what the player had to find, and found
                zoom = 1 + 0.6 * (1 - ease_out(self.reveal_t / 0.35))
                draw_text(dst, game.found(), size, PLUS, (x + w / 2, cy), zoom=zoom)
            else:
                draw_text(dst, game.slot(), size, ORANGE, (x + w / 2, cy), zoom=1 + 0.07 * math.sin(self.t * 5))
            x += w + gap

    def _draw_done(self, dst):
        """Draw the card that says "Hooray!" at the end of a land.

        Args:
            dst: The picture to draw on: the game's board.
        """
        slide = (1 - ease_out_back(self.card_t / 0.4)) * -70
        y = self.CARD.y + slide
        cx = self.CARD.centerx
        dst.blit(panel(self.CARD.w, self.CARD.h, WHITE, 34, border=self.accent, bw=5), (self.CARD.x, round(y)))
        draw_text(dst, "Hooray!", 62, PINK, (cx, y + 54))
        words = self.land["done"]
        draw_text(dst, words, fit_size(words, (34, 30, 26, 22), self.CARD.w - 60), INK, (cx, y + 116))
        n = QUESTIONS_PER_LAND
        for i in range(n):
            age = self.done_t - 0.5 - i * 0.16
            if age > 0:
                size = max(2, round(58 * ease_out_back(age / 0.3)))
                star = pygame.transform.smoothscale(art.icon("star", 58), (size, size)) if size != 58 else art.icon("star", 58)
                dst.blit(star, star.get_rect(center=(round(cx + (i - (n - 1) / 2) * 72), round(y + 196))))

    def _draw_flying(self, dst):
        """Draw the stars on their way up to the counter.

        Args:
            dst: The picture to draw on: the game's board.
        """
        for star in self.flying:
            if star["t"] < 0:
                continue
            u = ease_in_out(star["t"] / star["dur"])
            x = lerp(star["x0"], STAR_HOME[0], u)
            y = lerp(star["y0"], STAR_HOME[1], u) - math.sin(u * math.pi) * 90
            img = art.icon("star", 44)
            dst.blit(img, img.get_rect(center=(round(x), round(y))))

    def _draw_praise(self, dst):
        """Draw the words of praise for a right answer.

        Args:
            dst: The picture to draw on: the game's board.
        """
        age = self.praise_t
        if 0 < age < 1.45:
            draw_text(dst, self.praise, 78, self.praise_color, (W / 2, 396),
                      outline=WHITE, ow=5, shadow=INK, zoom=ease_out_back(age / 0.3),
                      angle=math.sin(age * 9) * 3, alpha=round(255 * clamp((1.45 - age) / 0.25)))

    def _draw_banner(self, dst):
        """Draw the land's name in big letters, as the land begins.

        Args:
            dst: The picture to draw on: the game's board.
        """
        if self.t >= 2.0:
            return
        alpha = round(255 * clamp((2.0 - self.t) / 0.35))
        draw_text(dst, f"Stop {self.index + 1} of {len(LANDS)}", 30, WHITE, (W / 2, 190),
                  outline=INK, ow=3, alpha=alpha)
        draw_text(dst, self.land["name"], 88, WHITE, (W / 2, 262), outline=INK, ow=6,
                  zoom=ease_out_back(self.t / 0.4), alpha=alpha)

    def _draw_shout(self, dst):
        """Draw "Uh-oh!" when one comes, and "Hooray!" when it is put right.

        It is a banner like the land's name, with a few words about it
        underneath.

        Args:
            dst: The picture to draw on: the game's board.
        """
        if not self.shout or self.shout_t >= self.SHOUT:
            return
        big, words = self.shout
        alpha = round(255 * clamp((self.SHOUT - self.shout_t) / 0.35))
        draw_text(dst, big, 92, ORANGE if big == "Uh-oh!" else PINK, (W / 2, 196), outline=WHITE, ow=6,
                  shadow=INK, zoom=ease_out_back(self.shout_t / 0.4), angle=math.sin(self.shout_t * 7) * 2,
                  alpha=alpha)
        draw_text(dst, words, fit_size(words, (48, 42, 36), W - 200), WHITE, (W / 2, 282), outline=INK, ow=4,
                  alpha=round(alpha * clamp(self.shout_t / 0.25)))


# =============================================================== ending

class FinaleScene(Scene):
    def __init__(self, app):
        """Set out the treasure, the happy cats, and the music.

        Args:
            app: The game itself (see App in app.py).
        """
        super().__init__(app)
        self.j = app.journey
        self.bg = art.background("night")
        self.life = Ambient("night")
        self.cats = [self.cat("pumpkin", 330, 628, 1.1, flip=True), self.cat("pepper", 950, 628, 1.1)]
        for i, cat in enumerate(self.cats):
            cat.face("happy")
            self.after(0.1 + 0.34 * i, lambda cat=cat: cat.jump(-1))
        self.bits = Bits()
        self.confetti_due = 0.0
        self.again = Button((W / 2 - 150, 596, 300, 92), "Play again", GREEN, size=46).appear(2.4)
        self._spark = art.icon("sparkle", 40).copy()
        app.sounds.play("win")
        self.after(1.0, lambda: app.sounds.play("meow1", 0.8))
        self.after(1.5, lambda: app.sounds.play("meow2", 0.8))

    def buttons(self):
        """List what there is to tap.

        Returns:
            The "Play again" button.
        """
        return [self.again]

    def pressed(self, button):
        """Go back to the title screen, to play again.

        Args:
            button: The button that was tapped.
        """
        self.app.sounds.play("click")
        self.app.journey = None
        self.app.go(lambda: TitleScene(self.app))

    def update(self, dt):
        """Move everything on a little, and keep the confetti falling.

        Args:
            dt: Seconds since the last time.
        """
        super().update(dt)
        self.life.update(dt)
        self.bits.update(dt)
        self.confetti_due -= dt
        while self.confetti_due <= 0:
            self.confetti_due += 0.05
            self.bits.add(art.confetti(random.randrange(len(art.CONFETTI_COLORS))), random.uniform(0, W), -12,
                          random.uniform(-30, 30), random.uniform(110, 240), life=5.0,
                          gravity=30, spin=random.uniform(-300, 300))

    def draw(self, dst):
        """Draw the treasure, the cats, the confetti, and how the player did.

        Args:
            dst: The picture to draw on: the game's board.
        """
        dst.blit(self.bg, (0, 0))
        self.life.draw(dst)
        cx, cy = W / 2, 392 + math.sin(self.t * 1.8) * 8
        light = art.glow(430, (255, 226, 120))
        dst.blit(light, light.get_rect(center=(cx, round(cy))))
        ball = art.yarn_ball(240)
        dst.blit(ball, ball.get_rect(center=(cx + 10, round(cy - 10))))
        for i in range(6):
            a = self.t * 0.9 + i * math.tau / 6
            self._spark.set_alpha(round(255 * (0.45 + 0.55 * math.sin(self.t * 3 + i * 1.7) ** 2)))
            dst.blit(self._spark, self._spark.get_rect(
                center=(round(cx + math.cos(a) * 178), round(cy + math.sin(a) * 150))))
        for cat in self.cats:
            cat.draw(dst)
        self.bits.draw(dst)
        draw_text(dst, "You found the", 44, WHITE, (W / 2, 60), outline=INK, ow=4)
        draw_text(dst, "Golden Yarn Ball!", 86, GOLD, (W / 2, 134), outline=INK, ow=6,
                  zoom=ease_out_back(self.t / 0.5))
        draw_text(dst, "You are a math star!", 40, WHITE, (W / 2, 214), outline=INK, ow=4)
        self.again.draw(dst)
        j = self.j
        draw_text(dst, f"{j.stars} stars collected   ·   {j.first_try} of {j.stars} right on the first try",
                  22, (226, 230, 255), (W / 2, 703), outline=(30, 34, 80), ow=2)


# ============================================================= shopping

class Shopping(Scene):
    """What the dressing-up shop and the treehouse have in common.

    Tapping a tile tries what is on it, for free, and a second tap puts it
    back. "Buy it!" pays for it: the stars fly out of the counter one after
    another to where it went, and it is ours for good. A tap on the tile of
    something of ours puts it to use, or stops using it.

    `store` sells the things and keeps them once they are bought (the
    wardrobe, or the treehouse), and `names` says what each is called:
    {thing: (its name, where it goes)}. Each screen says where its CARD is
    (it tells what was tapped and what it costs), and what use(), in_use()
    and wow() mean there.
    """

    CARD = pygame.Rect(0, 0, 0, 0)

    def __init__(self, app, back, store, names):
        """Set up what the shop and the treehouse share.

        Args:
            app: The game itself (see App in app.py).
            back: What builds the screen to go back to afterwards.
            store: What sells the things and keeps them once they are bought:
                the wardrobe, or the treehouse.
            names: What each thing is called: {thing: (its name, where it
                goes)}.
        """
        super().__init__(app)
        self.back = back                       # builds the screen to go back to afterwards
        self.store = store
        self.names = names
        self.picked = None                     # the tile that was tapped last
        self.tiles = []
        self.done_btn = Button((14, 10, 150, 56), "Done", GREEN, size=32, radius=24).appear(0.2)
        self.buy_btn = None
        self.bits = Bits()
        self.flying = []                       # stars on their way from the counter to pay for something
        self.owing = 0                         # stars spent that have yet to leave the counter
        self.pay_gap = self.pay_due = 0.0
        self.pay_to = (0, 0)
        self.star_bump = 0.0

    @property
    def trying(self):
        """What is being tried, or None.

        It is the thing that was tapped, unless that is ours already.
        """
        return None if self.picked in self.store.owned else self.picked

    def state(self, name):
        """Decide how the tile of a thing looks (see ItemTile in ui.py).

        Args:
            name: The thing on the tile.

        Returns:
            "price", "dear", "trying", "owned" or "on".
        """
        if name in self.store.owned:
            return "on" if self.in_use(name) else "owned"
        if name == self.trying:
            return "trying"
        return "dear" if self.store.short(name) else "price"

    def offer_to_buy(self):
        """Show "Buy it!" on the card, or take it away.

        It is there while what is being tried is something the stars would pay
        for.
        """
        trying = self.trying
        if trying is None or self.store.short(trying):
            if self.buy_btn:
                self.buy_btn.vanish()
        elif self.buy_btn is None or self.buy_btn.leaving is not None:
            self.buy_btn = Button((self.CARD.centerx - 120, self.CARD.y + 58, 240, 60), "Buy it!", GREEN,
                                  size=36).appear(0.05)

    # ------------------------------------------------------- choosing
    def buttons(self):
        """List what there is to tap just now.

        Returns:
            The buttons and the tiles.
        """
        return [self.done_btn] + self.tiles + ([self.buy_btn] if self.buy_btn else [])

    def pressed(self, button):
        """Leave, buy what is being tried, or try what is on a tile.

        Args:
            button: The button that was tapped.
        """
        if button is self.done_btn:
            self.app.sounds.play("click")
            self.leave()
        elif button is self.buy_btn:
            self.buy()
        elif button in self.tiles:
            self.pick(button.tag)

    def on_escape(self):
        """Leave, just as "Done" does.

        Returns:
            True: this screen always deals with Esc itself.
        """
        self.leave()
        return True

    def leave(self):
        """Go back to the screen we came from."""
        self.app.go(self.back)

    def pick(self, name):
        """Try what is on a tile, because it was tapped.

        A second tap puts it back. If it is ours already, it is put to use, or
        no longer used.

        Args:
            name: The thing on the tile.
        """
        if name in self.store.owned:           # ours already: use it, or stop using it
            self.picked = name
            self.use(name)
        elif name == self.picked:              # a second tap puts it back
            self.picked = None
        else:                                  # not ours yet: try it
            self.picked = name
            self.wow()
        self.app.sounds.play("pop")
        self._refresh()

    def pay(self, price, to):
        """Send stars flying out of the counter, one by one, to pay.

        Args:
            price: How many stars.
            to: Where they fly to on the board, as (x, y).
        """
        self.owing += price
        self.pay_gap, self.pay_due = min(0.07, 0.6 / max(1, self.owing)), 0.0
        self.pay_to = to

    def cheer(self, at):
        """Celebrate, because something is ours now.

        There is a happy chime, happy cats, and a burst of stars and hearts.

        Args:
            at: Where they burst on the board, as (x, y).
        """
        self.app.sounds.play("correct")
        for cat in self.cats:
            cat.face("happy", 2.2)
        self.bits.burst(*at, [art.icon("star", 30), art.icon("star", 22), art.icon("heart", 22),
                              art.icon("sparkle", 28)], n=22)

    # ---------------------------------------------------- every frame
    def update(self, dt):
        """Move everything on a little, and send off the next star to pay.

        Args:
            dt: Seconds since the last time.
        """
        super().update(dt)
        self.bits.update(dt)
        self.star_bump = max(0.0, self.star_bump - dt)
        self.pay_due -= dt
        while self.owing and self.pay_due <= 0:
            self.pay_due += self.pay_gap
            self.owing -= 1
            self.star_bump = 0.2
            self.flying.append(dict(t=0.0, to=self.pay_to))
            if self.owing % 2 == 0:
                self.app.sounds.play("pop", 0.35)
        for star in self.flying:
            star["t"] += dt
        self.flying = [star for star in self.flying if star["t"] < 0.55]

    def draw_card(self, dst, prompt):
        """Draw the words on the card.

        Once something is tapped, that is its name and its price, and how many
        more stars it needs (or, under "Buy it!", the stars that will be left).
        If it is ours, the card says that it is ours to keep.

        Args:
            dst: The picture to draw on: the game's board.
            prompt: What the card says until something is tapped.
        """
        store, name, card = self.store, self.picked, self.CARD
        cx, y = card.centerx, card.y
        if name is None:
            draw_text(dst, prompt, fit_size(prompt, (30, 26, 22), card.w - 40), INK, (cx, y + 62))
            draw_text(dst, "Every puzzle you solve earns a star.", 22, SMALL_PRINT, (cx, y + 106))
            return
        price, short = store.price(name), store.short(name)
        if name in store.owned:
            draw_text(dst, self.names[name][0], 32, INK, (cx, y + 56))
            draw_text(dst, "Yours to keep!", 30, PLUS, (cx, y + 102))
            return
        # Its name and its price, side by side.
        label, cost, star = self.names[name][0], str(price), art.icon("star", 32)
        lw = text_width(label, 32)
        x = cx - (lw + 20 + 32 + 6 + text_width(cost, 32)) / 2
        draw_text(dst, label, 32, INK, (x, y + 34), anchor="midleft")
        dst.blit(star, star.get_rect(midleft=(round(x + lw + 20), y + 33)))
        draw_text(dst, cost, 32, INK, (x + lw + 58, y + 34), anchor="midleft")
        if short:
            draw_text(dst, f"You need {short} more star{'' if short == 1 else 's'}.", 28, WARM, (cx, y + 82))
            draw_text(dst, "Every puzzle you solve earns a star.", 22, SMALL_PRINT, (cx, y + 124))
        else:   # buying is a take-away sum, too
            stars = self.app.wardrobe.stars
            left = stars - price
            draw_text(dst, f"{stars} − {price} = {left} star{'' if left == 1 else 's'} left", 20,
                      SMALL_PRINT, (cx, y + 141))

    def draw_counter(self, dst):
        """Draw the star counter, and the stars on their way out of it.

        Args:
            dst: The picture to draw on: the game's board.
        """
        draw_star_counter(dst, self.app.wardrobe.stars + self.owing, self.star_bump / 0.2)
        for star in self.flying:
            u = ease_in_out(star["t"] / 0.55)
            x = lerp(STAR_HOME[0], star["to"][0], u)
            y = lerp(STAR_HOME[1], star["to"][1], u) - math.sin(u * math.pi) * 70
            img = art.icon("star", 34)
            dst.blit(img, img.get_rect(center=(round(x), round(y))))


# ================================================================= shop

class ShopScene(Shopping):
    """The dressing-up shop. Tapping something on the shelves lets a cat try
    it on; stars buy it, and then it is the cats' to keep."""

    SHELVES = pygame.Rect(552, 70, 710, 636)
    CARD = pygame.Rect(20, 548, 516, 158)      # says what is being tried on, and what it costs
    TAB_COLORS = {"pumpkin": ORANGE, "pepper": (112, 128, 172)}

    def __init__(self, app, back):
        """Set out the shelves, with both cats waiting to dress up.

        Args:
            app: The game itself (see App in app.py).
            back: What builds the screen to go back to afterwards.
        """
        super().__init__(app, back, app.wardrobe, ITEMS)
        self.wardrobe = app.wardrobe
        self.bg = art.background("shop")
        self.cats = [self.cat("pumpkin", 146, 452, 1.05, flip=True), self.cat("pepper", 406, 452, 1.05)]
        self.who = self.cats[0]                # the cat being dressed
        self.tabs = [Button((cat.x - 82, 474, 164, 52), name, size=fit_size(name, (28, 24, 20, 16), 140),
                            radius=22, tag=cat).appear(0.3)
                     for cat, name in zip(self.cats, CAT_NAMES)]
        self.tiles = [ItemTile((self.SHELVES.x + 18 + i % 4 * 171, self.SHELVES.y + 13 + i // 4 * 155, 160, 138),
                               name, self.wardrobe.price(name), art.clothing_icon).appear(0.15 + 0.025 * i)
                      for i, name in enumerate(ITEMS)]
        self._light = art.glow(420, (255, 238, 150))                 # a spotlight on the cat being dressed...
        self._pool = pygame.transform.smoothscale(self._light, (250, 64))   # ...and where it lands on the rug
        self._refresh()

    def _refresh(self):
        """Bring everything on the screen up to date after a change."""
        w, trying = self.wardrobe, self.trying
        for cat in self.cats:
            cat.wearing = w.wearing(cat.kind, trying if cat is self.who else None)
        for tab in self.tabs:
            tab.set_color(self.TAB_COLORS[tab.tag.kind] if tab.tag is self.who else (190, 196, 212))
        for tile in self.tiles:
            tile.state = self.state(tile.tag)
        self.offer_to_buy()

    # ------------------------------------------------------- choosing
    def buttons(self):
        """List what there is to tap just now.

        Returns:
            The buttons, the tiles, and the cats' names.
        """
        return super().buttons() + self.tabs

    def pressed(self, button):
        """Choose a cat by its name, or do what any other button says.

        Args:
            button: The button that was tapped.
        """
        if button in self.tabs:
            self.app.sounds.play("click")
            self.choose(button.tag)
            if button.tag.poke():
                self.meow(button.tag)
        else:
            super().pressed(button)

    def on_click(self, pos):
        """Deal with a tap. A tap on a cat chooses it, too.

        It still jumps and meows.

        Args:
            pos: Where it is on the board, as (x, y).
        """
        if not any(b.hit(pos) for b in self.buttons()):
            for cat in self.cats:              # tapping a cat chooses it (and it still jumps and meows)
                if cat.hit(pos):
                    self.choose(cat)
        super().on_click(pos)

    def choose(self, cat):
        """Pick which cat to dress.

        Args:
            cat: The cat to dress.
        """
        if cat is not self.who:
            self.who = cat
            self._refresh()

    def in_use(self, name):
        """Check whether the cat being dressed is wearing something.

        Args:
            name: The clothes to look for.

        Returns:
            True if it is, otherwise False.
        """
        return self.wardrobe.is_on(self.who.kind, name)

    def use(self, name):
        """Put something of ours on the cat, or take it off again.

        Args:
            name: The clothes.
        """
        w, who = self.wardrobe, self.who
        if w.is_on(who.kind, name):
            w.take_off(who.kind, name)
        else:
            w.put_on(who.kind, name)
            who.face("happy", 1.0)

    def wow(self):
        """Make the cat being dressed look amazed at what it is trying on."""
        self.who.face("wow", 0.9)

    def buy(self):
        """Buy what is being tried on, and put it on for good.

        If there are too few stars, nothing happens.
        """
        name, who = self.trying, self.who
        if name is None or not self.wardrobe.buy(name):
            return
        self.wardrobe.put_on(who.kind, name)
        self._refresh()
        self.pay(self.wardrobe.price(name), (who.x, who.y - 150 * who.scale))
        self.cheer((who.x, who.y - 130 * who.scale))
        self.after(0.5, lambda: self.meow(who))
        who.jump(2)

    # ---------------------------------------------------- every frame
    def draw(self, dst):
        """Draw the shop, the cats, the shelves and the card.

        Args:
            dst: The picture to draw on: the game's board.
        """
        dst.blit(self.bg, (0, 0))
        dst.blit(self._light, self._light.get_rect(center=(round(self.who.x), 310)))
        dst.blit(self._pool, self._pool.get_rect(center=(round(self.who.x), 452)))
        for cat in self.cats:
            cat.draw(dst)
        draw_text(dst, "Dress up!", 52, PINK, (358, 40), outline=WHITE, ow=4, shadow=(206, 84, 130))
        dst.blit(panel(self.SHELVES.w, self.SHELVES.h, (255, 250, 242), 30, border=(240, 170, 196), bw=5),
                 self.SHELVES.topleft)
        dst.blit(panel(self.CARD.w, self.CARD.h, WHITE, 30, border=(240, 170, 196), bw=5), self.CARD.topleft)
        self.draw_card(dst, "Tap something to try it on!")
        for b in self.buttons():
            b.draw(dst)
        self.bits.draw(dst)
        self.draw_counter(dst)


# ============================================================ treehouse

class TreehouseScene(Shopping):
    """The cats' treehouse. A sparkle shows each spot with nothing in it yet.
    Tapping one (or tapping a thing, to change it) brings up a tray of the
    things for that spot, to try for free and buy with stars, as in the
    dressing-up shop. What is bought stays in the treehouse for good.

    Once there are bowls in the treehouse, a Feed button sits under them
    (while the tray is put away). Feeding is a treat, free and as often as
    you like: kibble and water go in the bowls, the cats trot over to eat
    and drink, purr, and trot back to the rug. Nothing about it is saved.

    Outside, the tree and the world round it dress for the season it really
    is (see seasons.py); the room inside stays as it is."""

    TRAY = pygame.Rect(20, 552, 1240, 156)
    CARD = pygame.Rect(712, 552, 538, 156)     # the right-hand end of the tray: what was tapped, and what it costs
    TILE_W, TILE_H, TILE_GAP = 156, 132, 12
    CAT_SIZE = 0.78
    TRAY_TIME = 0.25                           # how long the tray takes to come up, or go down
    FEED = pygame.Rect(323, 562, 160, 58)      # the Feed button, under the bowls
    # Feeding time, in seconds after Feed is pressed: the kibble tumbles in
    # and the water pours, the cats trot over to the bowls, eat and drink,
    # purr, and trot back to the rug. Then Feed can be pressed again.
    POUR = (0.3, 0.98)
    TROT_OVER, TROT_TIME = 0.7, 0.75
    EAT = (1.55, 3.55)
    PURR = 3.65
    TROT_HOME = 4.5
    FED = TROT_HOME + TROT_TIME + 0.05

    def __init__(self, app, back):
        """Set out the treehouse, with the cats on their rug.

        Args:
            app: The game itself (see App in app.py).
            back: What builds the screen to go back to afterwards.
        """
        super().__init__(app, back, app.treehouse, THINGS)
        self.treehouse = app.treehouse
        (px, py), (qx, qy) = art.CAT_SEATS
        self.cats = [self.cat("pumpkin", px, py, self.CAT_SIZE, flip=True), self.cat("pepper", qx, qy, self.CAT_SIZE)]
        self.seats = [(cat.x, cat.y, cat.flip) for cat in self.cats]   # where each cat sits on the rug
        self.feed_btn = None
        self.meal = None                       # seconds since Feed was pressed, while the cats are being fed
        self.food = 0                          # pieces of kibble in the food bowl
        self.water = 0.0                       # how full the water bowl is, from 0 to 1
        self.areas = {spot: pygame.Rect(rect) for spot, (rect, _) in art.SPOT_AREAS.items()}
        self.spot = None                       # the spot chosen, whose things are in the tray
        self.tray = 0.0                        # 0: the tray is put away; 1: it is all the way up
        name = app.player.name if app.player else ""
        self.sign = f"{name}'s Treehouse" if name else "Our Treehouse"
        self.sign_size = fit_size(self.sign, (34, 30, 26, 22, 18), art.SIGN[2] - 40)
        # The tree and the world outside dress for the season, and a little
        # of it drifts down past the house, at the sides.
        self.season = season_now()
        self.life = SeasonLife(self.season, lanes=((20, 224), (1052, 1256)), floor=700,
                               flutters=((150, 500), (1168, 520)), reach=(50, 22))
        self.badge = season_badge(self.season)  # under the stars: only to look at
        self.badge_rect = self.badge.get_rect(topright=(W - 12, 66))
        self._glows = {}
        self._ring = {}
        self._spark = art.icon("sparkle", 26).copy()
        self._refresh()

    @property
    def tray_open(self):
        """Whether the tray is out, with the things for a spot in it."""
        return self.spot is not None

    def things(self):
        """List what is in the treehouse just now, as it is drawn.

        That is with whatever is being tried, in place of what is really there.

        Returns:
            The names of the things, from the back to the front.
        """
        return self.treehouse.things(self.trying)

    def empty(self):
        """List the spots with nothing in them just now.

        Each shows a sparkle.

        Returns:
            The spots (see SPOTS in treehouse.py).
        """
        filled = {THINGS[key][1] for key in self.things()}
        return [spot for spot in SPOTS if spot not in filled]

    def _refresh(self):
        """Bring everything on the screen up to date after a change."""
        for tile in self.tiles:
            tile.state = self.state(tile.tag)
        self.offer_to_buy()
        self.offer_food()

    def offer_food(self):
        """Show the Feed button, or take it away.

        It is there while the treehouse really has bowls in it (bought and in
        place, not just being tried) and the tray is put away. It cannot be
        pressed while the cats are being fed.
        """
        if "bowls" not in self.treehouse.placed or self.tray_open:
            if self.feed_btn:
                self.feed_btn.vanish()
            return
        if self.feed_btn is None or self.feed_btn.leaving is not None:
            self.feed_btn = Button(self.FEED, "Feed", BLUE, size=30, radius=24,
                                   icon=art.icon("fish", 36)).appear(0.12)
        ready = self.meal is None
        self.feed_btn.enabled = ready
        self.feed_btn.look = "normal" if ready else "off"

    def spot_at(self, pos):
        """Find the spot at a place on the board.

        The spots in front come first.

        Args:
            pos: Where it is on the board, as (x, y).

        Returns:
            The spot (see SPOTS in treehouse.py), or None if there is none
            there.
        """
        for spot in reversed(SPOTS):
            if self.areas[spot].collidepoint(pos):
                return spot
        return None

    # ------------------------------------------------------- choosing
    def buttons(self):
        """List what there is to tap just now.

        Returns:
            The buttons and the tiles.
        """
        return super().buttons() + ([self.feed_btn] if self.feed_btn else [])

    def pressed(self, button):
        """Feed the cats, or do what any other button says.

        Args:
            button: The button that was tapped.
        """
        if button is self.feed_btn:
            self.app.sounds.play("click")
            self.feed()
        else:
            super().pressed(button)

    def on_click(self, pos):
        """Deal with a tap: on a button, a cat, or a spot in the treehouse.

        A tap on the spot already chosen, or on none at all, puts the tray away.

        Args:
            pos: Where it is on the board, as (x, y).
        """
        if any(b.hit(pos) for b in self.buttons()) or any(cat.hit(pos) for cat in self.cats):
            super().on_click(pos)              # a button, or a cat to jump and meow
        elif self.tray_open and self.TRAY.collidepoint(pos):
            pass                               # the tray itself, between the tiles
        else:
            spot = self.spot_at(pos)
            if spot is None or spot == self.spot:
                self.close()
            else:
                self.choose(spot)

    def on_move(self, pos):
        """Light up whatever button the mouse is over.

        Args:
            pos: Where it is on the board, as (x, y).

        Returns:
            True if there is something there to tap, a spot included, otherwise
            False.
        """
        hot = super().on_move(pos)
        if self.tray_open and self.TRAY.collidepoint(pos):
            return hot
        return hot or self.spot_at(pos) is not None

    def on_escape(self):
        """Put the tray away, if it is out; otherwise leave.

        Returns:
            True: this screen always deals with Esc itself.
        """
        if self.tray_open:
            self.close()
        else:
            self.leave()
        return True

    def choose(self, spot):
        """Bring up the tray of things for a spot.

        Anything being tried goes back.

        Args:
            spot: The spot (see SPOTS in treehouse.py).
        """
        delay = 0.04 if self.tray > 0.9 else 0.16   # (if the tray is coming up, the tiles wait for it)
        self.spot, self.picked = spot, None
        self.tiles = [ItemTile((self.TRAY.x + 14 + i * (self.TILE_W + self.TILE_GAP), self.TRAY.y + 10,
                                self.TILE_W, self.TILE_H), key, self.treehouse.price(key),
                               art.thing_icon).appear(delay + 0.04 * i)
                      for i, key in enumerate(in_spot(spot))]
        self.app.sounds.play("pop", 0.6)
        self._refresh()

    def close(self):
        """Put the tray away. Nothing tried is kept."""
        if self.tray_open:
            self.spot, self.picked = None, None
            for tile in self.tiles:
                tile.vanish()
            self.app.sounds.play("pop", 0.4)
            self._refresh()

    def in_use(self, key):
        """Check whether something is in its spot.

        Args:
            key: The thing to look for.

        Returns:
            True if it is, otherwise False.
        """
        return self.treehouse.is_in(key)

    def use(self, key):
        """Put something of ours in its spot, or take it out again.

        Args:
            key: The thing.
        """
        if self.treehouse.is_in(key):
            self.treehouse.take_out(key)
        else:
            self.treehouse.put_in(key)
            for cat in self.cats:
                cat.face("happy", 1.0)

    def wow(self):
        """Make both cats look amazed at what is being tried."""
        for cat in self.cats:
            cat.face("wow", 0.9)

    def buy(self):
        """Buy what is being tried, and leave it in its spot for good.

        If there are too few stars, nothing happens.
        """
        key = self.trying
        if key is None or not self.treehouse.buy(key):
            return
        self._refresh()
        at = art.SPOT_AREAS[self.spot][1]
        self.pay(self.treehouse.price(key), at)
        self.cheer(at)
        for i, cat in enumerate(self.cats):
            cat.jump(2)
            self.after(0.5 + 0.3 * i, lambda cat=cat: self.meow(cat))

    # -------------------------------------------------------- feeding
    KIBBLE_FALL = 0.3                          # how long a piece of kibble takes to tumble into the bowl

    def feed(self):
        """Begin feeding time!

        It goes on by itself in _mealtime(), as the times at the top (POUR to
        FED) say.
        """
        if self.meal is not None or "bowls" not in self.treehouse.placed:
            return
        self.meal = 0.0
        self.app.sounds.play("pop", 0.6)
        for place, _, _ in (art.BAG, art.JUG):
            self._poof(place)
        self.offer_food()

    def _poof(self, at):
        """Send out a puff of sparkles, as the bag or the jug comes or goes.

        Args:
            at: Where it is on the board, as (x, y).
        """
        self.bits.burst(*at, [art.icon("sparkle", 22), art.icon("sparkle", 16)], n=7, speed=(60, 170),
                        life=(0.3, 0.55))

    def _kibble_out(self, i):
        """Work out when a piece of kibble comes out of the bag.

        They come one after another, all in the bowl by the end of the pouring.

        Args:
            i: Which piece, counting from 0.

        Returns:
            The moment, in seconds after Feed was pressed.
        """
        start, end = self.POUR
        return start + (end - self.KIBBLE_FALL - start) * i / (art.KIBBLE - 1)

    def _mealtime(self, dt):
        """Move feeding time on, doing whatever is due.

        If the bowls are taken out, the cats go straight back to the rug.

        Args:
            dt: Seconds since the last time.
        """
        before = self.meal
        now = self.meal = before + dt

        def at(moment):   # has that moment just come?
            """Check whether a moment has just come.

            Args:
                moment: The moment, in seconds after Feed was pressed.

            Returns:
                True if it came since the last time, otherwise False.
            """
            return before < moment <= now

        if now < self.TROT_HOME and not any(THINGS[key][1] == "bowls" for key in self.things()):
            self.meal = self.TROT_HOME         # the bowls were taken out: back to the rug
            self._trot_home()
            self._fill()
            return
        if at(self.POUR[0]):
            self.app.sounds.play("kibble", 0.7)
            self.app.sounds.play("pour", 0.6)
        if at(self.POUR[0] + 0.33):
            self.app.sounds.play("kibble", 0.55)
        if at(1.12):
            for place, _, _ in (art.BAG, art.JUG):
                self._poof(place)
        if at(0.35):
            for cat in self.cats:
                cat.face("wow", 0.6)
        if at(self.TROT_OVER):                 # off to the bowls, one cat to each
            for cat, (x, y) in zip(self.cats, art.EAT_SEATS):
                cat.flip = x > cat.x           # facing the way it goes, its tail behind
                cat.walk_to(x, y, self.TROT_TIME, hops=3)
        if at(self.EAT[0] - 0.1):
            for cat in self.cats:
                cat.eat(self.EAT[1] - self.EAT[0] + 0.1)
        for k in range(4):                     # nom nom, and lap lap
            if at(self.EAT[0] + 0.5 * k):
                self.app.sounds.play("nom", 0.7)
            if at(self.EAT[0] + 0.25 + 0.5 * k):
                self.app.sounds.play("lap", 0.7)
        if at(self.PURR):
            self._purr()
        if at(self.TROT_HOME):
            self._trot_home()
        if at(self.FED):                       # all done, and ready for next time
            for cat, (_, _, flip) in zip(self.cats, self.seats):
                cat.flip = flip
            self.meal = None
        self._fill()
        self.offer_food()

    def _fill(self):
        """Work out how full the bowls are just now.

        They fill as the kibble lands and the water pours, and empty as the cats
        eat and drink.
        """
        t = self.meal
        if t is None or t >= self.TROT_HOME:
            self.food, self.water = 0, 0.0
        elif t < self.EAT[0]:
            start, end = self.POUR
            self.food = sum(1 for i in range(art.KIBBLE) if self._kibble_out(i) + self.KIBBLE_FALL <= t)
            self.water = clamp((t - start - 0.08) / (end - start - 0.08))
        else:
            left = 1 - clamp((t - self.EAT[0]) / (self.EAT[1] - self.EAT[0]))
            self.food, self.water = math.ceil(art.KIBBLE * left), left

    def _purr(self):
        """Make the cats happy that it is all gone: hearts float up, and a purr.
        """
        self.app.sounds.play("purr", 0.9)
        for c, cat in enumerate(self.cats):
            cat.face("happy", 1.1)
            for i in range(4):
                def heart(cat=cat):
                    """Send one heart floating up from a cat.

                    Args:
                        cat: The cat it comes from.
                    """
                    self.bits.add(art.icon("heart", random.choice((20, 26))), cat.x + random.uniform(-40, 40),
                                  cat.y - 195 * cat.scale, random.uniform(-22, 22), random.uniform(-95, -65),
                                  random.uniform(0.9, 1.3), gravity=-20)
                self.after(0.12 * (2 * i + c), heart)

    def _trot_home(self):
        """Send the cats back to the rug, each to its own place."""
        for cat, (x, y, _) in zip(self.cats, self.seats):
            cat.eating = 0.0
            if cat.busy or (cat.x, cat.y) != (x, y):
                cat.flip = x > cat.x
                cat.walk_to(x, y, self.TROT_TIME, hops=3)

    def _pourer(self):
        """Work out how the bag and the jug look at this moment.

        Returns:
            How big they are, and how far over they are turned (each from 0 to
            1, and a little more as they pop up), or None while they are not
            there.
        """
        t = self.meal
        if t is None or t >= 1.27:
            return None
        if t < 0.16:
            size = ease_out_back(t / 0.16)
        else:
            size = 1 - clamp((t - 1.12) / 0.15)
        turn = ease_in_out((t - 0.12) / 0.18) if t < 0.96 else 1 - ease_in_out((t - 0.96) / 0.14)
        return size, turn

    # ---------------------------------------------------- every frame
    def update(self, dt):
        """Move everything on a little: feeding time, the tray, and the season.

        Args:
            dt: Seconds since the last time.
        """
        super().update(dt)
        if self.meal is not None:
            self._mealtime(dt)
        step = dt / self.TRAY_TIME
        self.tray = clamp(self.tray + (step if self.tray_open else -step))
        if not self.tray_open and all(tile.gone for tile in self.tiles):
            self.tiles = []
        if self.feed_btn and self.feed_btn.gone:
            self.feed_btn = None
        self.life.update(dt)

    def draw(self, dst):
        """Draw the treehouse, everything in it, the cats, and the tray.

        Args:
            dst: The picture to draw on: the game's board.
        """
        things = self.things()
        walls = next((key for key in things if THINGS[key][1] == "walls"), None)
        dst.blit(art.treehouse(walls, self.season), (0, 0))
        x, y, w, h = art.SIGN
        draw_text(dst, self.sign, self.sign_size, (110, 66, 38), (x + w / 2, y + h / 2))
        for key in things:
            for i, (gx, gy, size, color) in enumerate(art.GLOWS.get(key, ())):
                self._draw_glow(dst, gx, gy, size, color, 0.62 + 0.3 * math.sin(self.t * 2.6 + i * 1.9))
        bowls = next((key for key in things if THINGS[key][1] == "bowls"), None)
        for key in things:
            if key not in (walls, bowls):
                img, at = art.thing(key)
                dst.blit(img, at)
        if self.spot:
            self._draw_ring(dst)
        for cat in self.cats:
            cat.draw(dst)
        if bowls:                           # in front of the cats, who sit behind them to eat
            self._draw_bowls(dst, bowls)
        self._draw_pourers(dst)
        if "disco_ball" in things:
            for i, (sx, sy) in enumerate(art.DISCO_SPARKS):
                self._spark.set_alpha(round(255 * max(0.0, math.sin(self.t * 3.4 + i * 1.6)) ** 2))
                dst.blit(self._spark, self._spark.get_rect(center=(sx, sy)))
        empty = self.empty()
        for i, spot in enumerate(SPOTS):
            if spot in empty:
                self._draw_sparkle(dst, spot, i)
        self.life.draw(dst)
        self.bits.draw(dst)
        if self.feed_btn:
            self.feed_btn.draw(dst)
        self._draw_tray(dst)
        self.done_btn.draw(dst)
        self.draw_counter(dst)
        dst.blit(self.badge, self.badge_rect)

    def _draw_bowls(self, dst, key):
        """Draw the bowls, and the kibble and water in them.

        They sit down inside, under the near edge of each bowl's rim.

        Args:
            dst: The picture to draw on: the game's board.
            key: The name of the bowls (see THINGS in treehouse.py).
        """
        img, at = art.thing(key)
        dst.blit(img, at)
        if self.food or self.water > 0:
            if self.food:
                img, at = art.bowl_food(self.food)
                dst.blit(img, at)
            if self.water > 0:
                img, at = art.bowl_water(math.ceil(self.water * 12) / 12)
                dst.blit(img, at)
            img, at = art.bowl_lips(key)
            dst.blit(img, at)

    def _draw_pourers(self, dst):
        """Draw the bag tipping out kibble, and the jug pouring water.

        They are only there at feeding time.

        Args:
            dst: The picture to draw on: the game's board.
        """
        look = self._pourer()
        if look is None:
            return
        size, turn = look
        ends = []
        for picture, ((x, y), angle, (dx, dy)) in ((art.food_bag(), art.BAG), (art.jug(), art.JUG)):
            a = math.radians(angle * turn)
            ends.append((x + dx * math.cos(a) + dy * math.sin(a), y - dx * math.sin(a) + dy * math.cos(a)))
            if size > 0.03:
                img = pygame.transform.rotozoom(picture, angle * turn, size)
                dst.blit(img, img.get_rect(center=(x, y)))
        if turn < 1:
            return
        t, (mx, my), spout = self.meal, ends[0], ends[1]
        fx, fy = art.BOWLS["food"]
        for i, (dx, dy) in enumerate(art.KIBBLE_SPOTS):   # the kibble, tumbling into the bowl
            u = (t - self._kibble_out(i)) / self.KIBBLE_FALL
            if 0 <= u < 1:
                img = art.kibble_piece(i)
                x, y = lerp(mx, fx + dx, u), lerp(my, fy + dy, u * u)
                dst.blit(img, img.get_rect(center=(round(x), round(y))))
        if self.POUR[0] <= t < self.POUR[1]:              # and the water, pouring into the other
            wx, wy = art.BOWLS["water"]
            img, at = art.water_stream((round(spout[0]), round(spout[1])), (wx + 8, wy - 1))
            dst.blit(img, at)
            for i in range(3):                            # with a splash
                hop = abs(math.sin(t * 13 + i * 2.1))
                drop = art.dot((196, 230, 255), 2)
                dst.blit(drop, (wx + 8 + (i - 1) * 9 * hop - 2, wy - 4 - 7 * hop - 2))

    def _draw_glow(self, dst, x, y, size, color, strength):
        """Draw the soft light round a lamp.

        Args:
            dst: The picture to draw on: the game's board.
            x: Its middle, across the board.
            y: Its middle, down the board.
            size: How big it is across.
            color: The colour of the light.
            strength: How bright it is just now, from 0 to 1.
        """
        img = self._glows.get((size, color))
        if img is None:
            img = self._glows[(size, color)] = art.glow(size, color).copy()
        img.set_alpha(round(255 * clamp(strength)))
        dst.blit(img, img.get_rect(center=(x, y)))

    def _draw_ring(self, dst):
        """Draw a soft glow round the spot that is chosen, gently pulsing.

        Args:
            dst: The picture to draw on: the game's board.
        """
        rect = self.areas[self.spot].inflate(16, 16)
        img = self._ring.get(self.spot)
        if img is None:
            img = self._ring[self.spot] = art.spot_ring(rect.w, rect.h).copy()
        img.set_alpha(round(255 * (0.6 + 0.4 * math.sin(self.t * 4))))
        dst.blit(img, rect)

    def _draw_sparkle(self, dst, spot, i):
        """Draw the sparkle bubble on a spot with nothing in it.

        It pops up, then gently pulses.

        Args:
            dst: The picture to draw on: the game's board.
            spot: The spot (see SPOTS in treehouse.py).
            i: Which spot it is, counting from 0. They pop up one after another.
        """
        age = self.t - 0.25 - 0.07 * i
        if age <= 0:
            return
        size = 50 * (ease_out_back(age / 0.35) if age < 0.35 else 1 + 0.07 * math.sin(self.t * 3.2 + i))
        if size < 3:
            return
        img = art.bubble(round(size))
        dst.blit(img, img.get_rect(center=art.SPOT_AREAS[spot][1]))

    def _draw_tray(self, dst):
        """Draw the tray along the bottom, with its tiles and its card.

        While it is put away, a few words say what to do instead.

        Args:
            dst: The picture to draw on: the game's board.
        """
        if self.tray < 1:
            words = "Tap a sparkle to make your treehouse cosy!" if self.empty() else "Tap anything to change it!"
            draw_text(dst, words, 30, INK, (W / 2, 668), outline=WHITE, ow=3, alpha=round(255 * (1 - self.tray)))
        if self.tray > 0:
            tray = self.TRAY
            y = tray.y + (1 - ease_out(self.tray)) * (tray.h + 24)
            dst.blit(panel(tray.w, tray.h, (255, 250, 240), 30, border=LEAFY, bw=5), (tray.x, round(y)))
            if self.tray >= 1 and self.spot:
                divide = self.CARD.x - 6
                pygame.draw.line(dst, (214, 232, 222), (divide, tray.y + 20), (divide, tray.bottom - 20), 3)
                self.draw_card(dst, SPOTS[self.spot][1])
        for b in self.tiles + ([self.buy_btn] if self.buy_btn else []):
            b.draw(dst)

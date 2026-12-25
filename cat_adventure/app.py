"""The window and the main loop that keeps everything moving."""

import pygame

from . import art, practice, treehouse, wardrobe
from .config import FPS, H, TITLE, W
from .gfx import clamp, draw_text, panel
from .saves import SaveFile
from .scenes import NameScene, PickScene, TitleScene
from .sounds import SoundBox
from .ui import BLUE, GREEN, INK, WHITE, Button


class PauseMenu:
    """Pops up when Esc is pressed mid-game, so nobody loses their place by
    accident. "Stop for now" goes back to the title screen."""

    def __init__(self, saved=False):
        self.saved = saved   # is there a saved game to come back to?
        self.keep = Button((W / 2 - 170, 280, 340, 100), "Keep playing", GREEN, size=46)
        self.home = Button((W / 2 - 130, 408, 260, 70), "Stop for now", (150, 160, 186), size=32)
        self.buttons = [self.keep, self.home]
        self.veil = pygame.Surface((W, H))
        self.veil.fill((20, 24, 60))
        self.veil.set_alpha(150)

    def draw(self, dst):
        dst.blit(self.veil, (0, 0))
        dst.blit(panel(470, 400 if self.saved else 366, WHITE, 40, border=BLUE, bw=6), (W / 2 - 235, 150))
        draw_text(dst, "Paused", 60, INK, (W / 2, 216))
        for b in self.buttons:
            b.draw(dst)
        if self.saved:
            draw_text(dst, "Your game is saved.", 24, (104, 112, 150), (W / 2, 516))


class App:
    """Given `players` (see players.py), the game begins by asking who is
    playing, and each player has a saved game, stars, clothes and treehouse
    of their own. Without, there is just the one game, kept at `save_path`
    (or, with no path, not kept at all)."""

    def __init__(self, fullscreen=False, mute=False, save_path=None, players=None):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption(TITLE)
        try:
            pygame.display.set_icon(art.app_icon())
        except pygame.error:
            pass
        self.fullscreen = fullscreen
        self.window_size = self._good_window_size()
        self._open_window()

        self.board = pygame.Surface((W, H)).convert()   # everything is drawn here...
        self.view = pygame.Rect(0, 0, W, H)             # ...then stretched to fit this
        self._stretched = None
        self._veil = pygame.Surface((W, H)).convert()
        self._veil.fill((255, 250, 240))

        self.sounds = SoundBox(muted=mute)
        self.sound_btn = Button((W - 58, 10, 46, 46), color=BLUE, radius=23)
        self._refresh_sound_button()
        self.players = players   # everybody who plays, or None: there is just the one game
        self.player = None       # who is playing now
        self._open_game(save_path)
        self.journey = None
        self.menu = None
        self.scene = TitleScene(self) if players is None else self.who()
        self._next = None      # builds the scene we are fading over to
        self._fade = 1.0       # 1 = screen covered, 0 = clear
        self._fade_dir = -1
        self._hand = False
        self.clock = pygame.time.Clock()
        self.running = True

    # ------------------------------------------------------------ window
    @staticmethod
    def _good_window_size():
        try:
            dw, dh = pygame.display.get_desktop_sizes()[0]
        except (pygame.error, IndexError, AttributeError):
            dw, dh = W, H
        scale = clamp(min(dw * 0.92 / W, dh * 0.86 / H), 0.5, 2.0)
        if 0.95 <= scale < 1.12:
            scale = 1.0  # close enough to the real size: keep it pin-sharp
        return (round(W * scale), round(H * scale))

    def _open_window(self):
        if self.fullscreen:
            pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            pygame.display.set_mode(self.window_size, pygame.RESIZABLE)

    def toggle_fullscreen(self):
        if not self.fullscreen:
            self.window_size = pygame.display.get_surface().get_size()
        self.fullscreen = not self.fullscreen
        self._open_window()

    def _to_board(self, pos):
        """Turn a spot in the window into a spot on the 1280 x 720 board."""
        scale = self.view.w / W
        return ((pos[0] - self.view.x) / scale, (pos[1] - self.view.y) / scale)

    def _present(self):
        win = pygame.display.get_surface()
        ww, wh = win.get_size()
        scale = min(ww / W, wh / H)
        size = (max(1, min(ww, round(W * scale))), max(1, min(wh, round(H * scale))))
        self.view = pygame.Rect((ww - size[0]) // 2, (wh - size[1]) // 2, *size)
        if size == (W, H):
            win.blit(self.board, self.view)
        else:
            if self._stretched is None or self._stretched.get_size() != size:
                self._stretched = pygame.Surface(size).convert()
            pygame.transform.smoothscale(self.board, size, self._stretched)
            if size != (ww, wh):
                win.fill((24, 26, 48))
            win.blit(self._stretched, self.view)
        pygame.display.flip()

    # ----------------------------------------------------------- players
    def _open_game(self, save_path):
        """Fetch the saved game kept at save_path (with no path, games are
        not saved), and the stars to spend, the cats' clothes, their
        treehouse and the kinds of puzzle ticked to practise, which are all
        kept next to it."""
        self.saves = SaveFile(save_path)
        self.wardrobe = wardrobe.kept_with(save_path)
        self.treehouse = treehouse.kept_with(save_path, self.wardrobe)   # paid for with the wardrobe's stars
        self.practice = practice.kept_with(save_path)

    def play_as(self, player):
        """From now on this player's saved game, stars, clothes and treehouse
        are the ones in use. With None, nobody's are, and nothing is kept."""
        self.player = player
        self.journey = None
        self._open_game(player.save_path if player else None)

    def who(self):
        """Nobody is playing just now. Builds the screen that asks who is
        next or, when there is nobody to pick from, asks for a first name."""
        self.play_as(None)
        return PickScene(self) if self.players.all() else NameScene(self)

    # ------------------------------------------------------------- input
    def go(self, make_scene):
        """Fade over to a new scene. `make_scene` builds it once the screen is covered."""
        if self._next is None:
            self._next = make_scene
            self._fade_dir = 1

    def save_progress(self):
        """Called after every right answer: write the game down, or forget
        the saved game once the adventure is finished."""
        j = self.journey
        if j.finished:
            self.saves.clear()
            j.saved = False
        else:
            j.saved = self.saves.store(j.to_save())

    def toggle_sound(self):
        self.sounds.toggle()
        self._refresh_sound_button()

    def _refresh_sound_button(self):
        self.sound_btn.set_icon(art.icon("sound_off" if self.sounds.muted else "sound_on", 30))

    def click(self, pos):
        if self._next is not None:
            return
        if self.sound_btn.hit(pos):
            self.sound_btn.press()
            self.toggle_sound()
            self.sounds.play("click")
        elif self.menu is not None:
            if self.menu.keep.hit(pos):
                self.sounds.play("click")
                self.menu = None
            elif self.menu.home.hit(pos):
                self.sounds.play("click")
                self.menu = None
                self.journey = None
                self.go(lambda: TitleScene(self))
        else:
            self.scene.on_click(pos)

    def move(self, pos):
        hot = False
        buttons = [self.sound_btn] + (self.menu.buttons if self.menu else [])
        for b in buttons:
            b.hover = b.hit(pos)
            hot = hot or b.hover
        if self.menu is None:
            hot = self.scene.on_move(pos) or hot
        if hot != self._hand:
            self._hand = hot
            try:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if hot else pygame.SYSTEM_CURSOR_ARROW)
            except pygame.error:
                pass

    def key(self, key, char=""):
        if key == pygame.K_F11:
            self.toggle_fullscreen()
        elif key == pygame.K_m and not self.scene.typing:   # (an M may be part of a name)
            self.toggle_sound()
        elif key == pygame.K_ESCAPE:
            if self.menu is not None:
                self.menu = None
            elif isinstance(self.scene, TitleScene):
                self.running = False
            elif self._next is None and not self.scene.on_escape():
                self.menu = PauseMenu(saved=bool(self.journey and self.journey.saved))
        elif self.menu is None and self._next is None:
            self.scene.on_key(key, char)

    def _handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            self.key(event.key, event.unicode)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self._to_board(event.pos)
            self.move(pos)
            self.click(pos)
        elif event.type == pygame.MOUSEMOTION:
            self.move(self._to_board(event.pos))

    # -------------------------------------------------------- every frame
    def frame(self, dt):
        """Move everything on by dt seconds and redraw the board."""
        if self.menu is None:
            self.scene.update(dt)
        else:
            for b in self.menu.buttons:
                b.update(dt)
        self.sound_btn.update(dt)

        if self._fade_dir:
            self._fade = clamp(self._fade + self._fade_dir * dt / 0.28)
            if self._fade_dir > 0 and self._fade >= 1:
                self.scene = self._next()
                self._next = None
                self._fade_dir = -1
            elif self._fade_dir < 0 and self._fade <= 0:
                self._fade_dir = 0

        self.scene.draw(self.board)
        self.sound_btn.draw(self.board)
        if self.menu is not None:
            self.menu.draw(self.board)
        if self._fade > 0:
            self._veil.set_alpha(round(255 * self._fade))
            self.board.blit(self._veil, (0, 0))

    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                self._handle(event)
            self.frame(dt)
            self._present()
        pygame.quit()

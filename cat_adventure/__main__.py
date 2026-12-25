"""Start the game:  python -m cat_adventure"""

import argparse

from .config import TITLE


def main():
    """Start the game, as asked for on the command line.

    Reads the options (--fullscreen and --mute), finds the players' folder, and
    opens the window. A game saved before there were players is handed to the
    first player on the way, so it is not lost.

    Raises:
        SystemExit: If pygame is not installed. The message says how to put that
            right.
    """
    parser = argparse.ArgumentParser(prog="cat_adventure", description=TITLE)
    parser.add_argument("--fullscreen", action="store_true", help="start in full screen (F11 switches)")
    parser.add_argument("--mute", action="store_true", help="start with the sound off (M switches)")
    args = parser.parse_args()

    try:
        import pygame  # noqa: F401
    except ImportError:
        raise SystemExit("This game needs pygame. The easiest way to start it is ./run.sh, "
                         "which sets everything up.\n(Or install it yourself: pip install pygame-ce)")
    from .app import App
    from .players import DEFAULT_FOLDER, Players
    from .saves import DEFAULT_PATH
    players = Players(DEFAULT_FOLDER)
    players.adopt(DEFAULT_PATH)   # a game from before there were players is not lost
    App(fullscreen=args.fullscreen, mute=args.mute, players=players).run()


if __name__ == "__main__":
    main()

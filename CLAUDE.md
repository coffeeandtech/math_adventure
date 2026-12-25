# Pumpkin & Pepper: The Big Math Adventure

A pygame-ce math game for children of about six. README.md is the guide for
grown-ups, and its "For programmers" section has the module map.

## Running and testing

- `./run.sh` plays the game (the first run builds `.venv` and installs pygame-ce).
- `.venv/bin/python -m unittest discover -s tests` runs every test (about 100 s).
  The robot tests play whole games without a window (`SDL_VIDEODRIVER=dummy`) and
  save into a temporary folder, never into `players/`.
- To see a change, render headless screenshots: drive the scenes the way
  `tests/test_playthrough.py` does and `pygame.image.save` the screen. Keep such
  scripts out of the repo.

## Design rules

- **Every arithmetic puzzle asks for the single number after the "="**: `6 − 3 = ?`.
  Never ask for a missing number in the middle, like `6 − ? = 3`. Comparing (`7 ? 4`,
  pick `<`, `=` or `>`) is the one puzzle with no "=". A test in
  `tests/test_kinds_in_play.py` guards this rule.
- **Adding and taking away are answered the same way in every land, set by the
  level** (`plus_minus_game` in `config.DIFFICULTIES`): Easy taps the answer on
  a number line of every number from 0 to 10, Medium counts out with +10 and +1,
  Hard adds +100. Typing the number
  works on every level. Times, sharing and comparing keep their own land games.
- **Numbers wear their Montessori bead-bar colour** (`config.BEAD_COLORS`,
  `ui.number_color`): 1 red, 2 green, 3 pink, 4 yellow, 5 light blue, 6 lavender,
  7 white, 8 brown, 9 dark blue, 10 gold. Anything above 10 is gold, and 0 is grey.
  - Never colour a number by its position or for decoration.
  - Never give a sign or any other non-number a bead colour. That is why the
    Comparing buttons are orange.
  - Decorative colours (scenery, cats, shop, title screen) are free.
- **Numbers too big for pictures (over 20) are drawn as Montessori beads**
  (`art.beads`): golden hundred squares, golden ten bars, and one coloured bar for
  the ones. 47 is four golden ten bars and a white 7-bar.
- Words on screen are short and kind, and a wrong answer is never punished.
- **Uh-oh! moments** (`dangers.py`, `uh_oh.py`) are never frightening and never
  in a hurry: no timer, and a wrong or slow answer never makes one worse. Their
  puzzles come from the land's own `QuestionMaker`, so every puzzle rule above
  holds for them, and each earns a star. On screen they are "Uh-oh!", never
  "danger".
- **Seasons** (`seasons.py`) dress only the cats' home: the treehouse and the
  meadow behind the title, story and player screens. The five lands and the map
  always look the same. Nothing about the season is saved.
- Feeding the cats is a treat, never a chore: nothing is saved about it and the
  cats are never hungry or sad.

## Code conventions

- Comments and docstrings are plain English that a grown-up who doesn't program
  can follow, above all in `config.py`, which grown-ups are meant to edit.
- Every picture is drawn in code (`art.py`) and every sound is made in code
  (`sounds.py`). The only bundled asset is the Fredoka One font.
- `questions.py`, `saves.py`, `practice.py`, `wardrobe.py`, `treehouse.py`,
  `players.py`, `seasons.py` and `dangers.py` stay plain Python with no
  graphics, so their tests are fast.
- Old saved games, `practice.json` files and config values don't need to keep
  working after a change, so don't add migration code or compatibility shims for
  new changes.
- When something a grown-up would notice changes, update README.md in its plain,
  warm tone. Keep its module map current.
- `.venv/`, `__pycache__/` and `players/` are not committed (see `.gitignore`).
  `players/` holds each family's names and saves.

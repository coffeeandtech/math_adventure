# Pumpkin & Pepper: The Big Math Adventure

A math game for children of about six. Two cats, Pumpkin and Pepper, follow a
treasure map through five lands to find the Golden Yarn Ball. Every puzzle
the player solves moves the cats one stepping stone closer, and earns a star
to spend on hats, glasses and other finery for the cats, or on making their
treehouse cosy. You choose what the puzzles are about: adding, taking away,
comparing, times, sharing, or any mix of them.

## Playing

```
./run.sh
```

The first run sets up a private Python environment and installs pygame, so it
needs an internet connection once. Add `--fullscreen` to fill the screen, or
`--mute` to start with the sound off.

Everything works with the mouse (or a touch screen):

- Say who is playing: click your card, or **New player** to join in (see
  "More than one player" below).
- Tick what to practise (see "Choosing what to practise" below), pick
  **Easy**, **Medium** or **Hard**, then answer each puzzle. On Easy, an
  adding or taking-away puzzle is answered by clicking the answer on a row of
  stepping stones numbered 0 to 10. On Medium and Hard the answer is counted
  out with the **+10** and **+1** buttons (and **+100** on Hard), then
  **Done** (see "The three levels" below). On every level the answer can be typed on the keyboard
  instead, and it shows in the sum as it is typed.
- A wrong answer is never punished: a wrong button switches off (or, when
  counting out, the counting is left to be put right), pictures to count
  appear, and the player tries again.
- **Hint** shows the pictures to count without having to guess first.
- Now and then something gets in the cats' way, and a few puzzles put it
  right (see "Uh-oh!" below).
- Click a cat to make it jump and meow.
- **Dress up** (top left of the title screen and the map) opens the shop,
  where stars buy clothes for the cats (see below).
- **Treehouse**, just under it, opens the cats' treehouse, where stars buy
  things to make it cosy, and where the cats can be fed once they have
  bowls (see "The treehouse" below).
- The game saves itself, so it is fine to stop at any time (see below).

Keys, mostly for grown-ups:

| Key | What it does |
| --- | --- |
| number keys | type the answer instead of clicking it (a number on none of the buttons is a wrong try, as gentle as any other) |
| `Enter` | when counting out: check the answer, like **Done** (the one on the number pad works too) |
| `<` `=` `>` | in Comparing: type the sign |
| `F11` | full screen on / off |
| `M` | sound on / off |
| `Esc` | pause (or quit, from the title screen; or leave the dress-up shop or the treehouse, putting the treehouse's tray away first if it is out) |
| `Del` | on the "Who is playing?" screen: remove a player |

## Choosing what to practise

Above the three levels on the title screen is a row of tick boxes, one for
each kind of puzzle:

| Tick box | The puzzles it adds |
| --- | --- |
| **+ Adding** | 3 + 4 = ? |
| **− Taking away** | 9 − 5 = ? |
| **< = > Comparing** | two numbers side by side (7 ? 4): tap the sign that goes between them, **<** "less than", **=** "equal to" or **>** "greater than" |
| **× Times** | 3 × 4 = ? (3 groups of 4) |
| **÷ Sharing** | 12 ÷ 3 = ? (12 shared into 3 equal groups; it always comes out exact) |

Tick as many as you like, then pick a level. At least one box stays ticked:
the last one will not untick. The first time somebody plays, adding, taking
away and comparing are ticked. After that the game remembers what each
player ticked, so a grown-up can set it once.

The ticked kinds are shared out over the five lands. Comparing has a land of
its own (Snowy Mountain). The sums take the other lands in turn, and the
last land mixes them. With only one kind ticked, every land asks that kind.
A game that is already under way keeps the kinds it started with: ticking
something else changes the next new game, not the one saved.

## The three levels

| Level | Numbers | Adding and taking away | Things to count |
| --- | --- | --- | --- |
| Easy | up to 10 | tap the answer on a number line from 0 to 10 | always shown |
| Medium | up to 50 | count it out with **+10** and **+1**, then **Done** | after a wrong answer, or on Hint |
| Hard | up to 200 | count it out with **+100**, **+10** and **+1**, then **Done** | after a wrong answer, or on Hint |

Adding and taking away are answered the same way in every land, so a child
always knows what to do, and on every level the answer can be typed instead.
On Easy a paw print sits under the number the sum starts from, to count on
(or back) from there.

When counting out, the beads change over just as they do in class: at 19,
one more turns the ten ones into a second ten bar, making 20, and at 99 one
more turns ten ten bars into a hundred square. A little chime and a twinkle
mark the change. The buttons only stop at the top of the tray, 99 on Medium
and 299 on Hard, well past any answer.
Times and sharing still play each land's own game (counting out, answer
buttons, a number line, or stars in the sky), with 3 answer buttons on Easy
and 4 on Medium and Hard wherever there are buttons to tap. Comparing always
has its three sign buttons.

Up to 20, the things to count are pictures (butterflies, acorns, fish...).
Bigger numbers get beads instead, as in a Montessori classroom: a golden
square of beads is a hundred, a golden bar of ten beads is a ten, and the
ones are a single bar of coloured beads (47 is four golden ten bars and a
white 7-bar). In a take-away sum the beads that went are pale and crossed
out, so what is left can be counted. Times and sharing sums show equal
groups, each in a box of its own (3 × 4 is three boxes of four, and 3 × 7 is
three white 7-bars). When there are too many groups to fit, there is one
pile of the answer instead.

The numbers on the buttons wear their Montessori bead colours too: 1 is red,
2 green, 3 pink, 4 yellow, 5 light blue, 6 lavender, 7 white, 8 brown, 9 dark
blue, and 10 and anything bigger is gold, like the golden beads. If your
school's beads are a different shade, the colours are in
`cat_adventure/config.py`, as `BEAD_COLORS`.

The level sets how big the numbers get for every kind of puzzle. In a times
sum that is the answer (so Easy goes up to 2 × 5), and in a sharing sum it is
the number shared out. Times sums keep to the times tables: the smaller
number is never more than 12.

Each game is 25 puzzles, five in each land, plus three more for each Uh-oh!
(see below), and the numbers grow a little as the adventure goes on. The
puzzles are different every time. The ending screen shows how many were
answered correctly on the first try.

## Uh-oh!

In two of the five lands, picked afresh for each adventure, something gets
in the cats' way partway along the path. It is never anything frightening:

- **Sunny Meadow:** a rain cloud. Each puzzle sends a sunbeam through it,
  and then it puffs away into a rainbow.
- **Whispering Woods:** a log across the path. Each puzzle is a push, and
  then it rolls off into the bushes with a squirrel riding on top.
- **Sparkle River:** the next stepping stone floats away. Each puzzle
  brings a lily pad, and then a frog hops along them to say hello and the
  stone floats back.
- **Snowy Mountain:** a giant snowball. Each puzzle adds to a snow wall,
  and then the snowball bumps into it and turns into a snowman friend.
- **Starry Hill:** a cloud hides the moon and the land goes dim. Each
  puzzle lights up a firefly, and then the cloud drifts off and the
  fireflies dance away to the moon.

The cats look surprised, "Uh-oh!" pops up with what has happened, and at the
top left the words for what to do take the place of the land's name, with a
mark for each puzzle that fills as it is solved. These puzzles are the same
kind as the rest of the land's, and every one earns a star. There is no hurry
and no timer, and a wrong answer does not make anything worse. Once it is
put right there is a "Hooray!", and the land carries on with all its own
puzzles still to do, so these puzzles are extra.

How many lands have an Uh-oh! (`DANGERS`, from 0 to 5) and how many puzzles
put one right (`DANGER_PUZZLES`) are in `cat_adventure/config.py`.

## Dressing up

Every puzzle solved earns one star, however many tries it took. The star
counter at the top right shows how many there are to spend, and a little star
bounces on the **Dress up** button whenever there are enough to buy something
new.

In the shop:

- Click a cat (or its name) to choose who is getting dressed.
- Click anything on the shelves to try it on. Trying on is free, even when
  there are not enough stars yet: the shop says how many more are needed.
- **Buy it!** spends the stars. Nothing is bought by accident: it always
  takes a click on something and then a click on the button.
- Something bought is kept for good and both cats can wear it, at the same
  time if you like. Click it to put it on, and again to take it off.
- A cat wears one thing from each row: one hat, one pair of glasses, one
  thing round the neck and one on the back.

The cats keep their clothes on for the adventure. There are sixteen things
to collect, and as the game comes a whole adventure earns 31 stars (25
puzzles, and 6 more for putting two Uh-oh! moments right), so buying them
all takes about three adventures.

## The treehouse

The cats have a treehouse of their own, with the player's name on a sign
on its roof. It starts out bare: wooden walls and an empty floor. There
are eight spots to fill: the wallpaper, a picture on the wall, a light, a
bed, a rug for the cats to sit on, a toy, food and water bowls, and
something outside on the branch and the lookout (a swing, a bird house, a
telescope or a slide). Each spot has four things to choose from.

- A sparkle shows each spot with nothing in it yet. Click a sparkle (or
  anything already in the treehouse, to change it) and a tray of things for
  that spot slides up.
- Click a thing in the tray to try it in its place. Trying is free, just as
  in the shop. **Buy it!** spends the stars, and then it stays.
- Something bought is kept for good: click it in the tray to take it out
  again, or put it back.
- Clicking the spot again, or the sky, puts the tray away. Nothing that was
  only being tried is kept.

There is one pile of stars for both the shop and the treehouse: a star spent
on a hat cannot buy a rug as well. A little star bounces on the
**Treehouse** button whenever there are enough stars to buy something new.

Once the cats have bowls, a **Feed** button sits just under them. Click it
and kibble tumbles into one bowl and water pours into the other; the cats
trot over, eat and drink with happy little nods, purr, and trot back to
their rug. Feeding is a treat, not a chore: it is free, there is no limit
to it, and the cats never get hungry or ask to be fed.

## The seasons

The cats' home follows the real season outside, going by the computer's
calendar. In spring their tree is in pink blossom, with flowers in the
grass and petals drifting down. In summer the leaves are deep green, the
sun is out and butterflies flutter by. In autumn the leaves turn red,
orange and gold and come tumbling down, and in winter there is snow on the
roof and the branches, icicles along the eaves, a snowman, and snowflakes
falling. The meadow on the title screen, the story and "Who is playing?"
changes with it, and a little badge on the title screen and in the
treehouse says which season it is. The faraway lands of the adventure
always look the same.

Nothing about the season is saved, so there is nothing to look after. South
of the equator, set `SOUTH_OF_EQUATOR` in `config.py`, and the seasons come
the other way round. To show a child another season, set `SEASON` there (to
`"winter"`, say).

## More than one player

The game begins by asking **Who is playing?** Everybody who plays has a card
there, showing their name, their stars, and the cats in the clothes that
player left them in. Click your own card to play.

Each player has their own saved game, their own stars, their own clothes for
the cats, their own treehouse and their own ticks for what to practise.
Nothing one player does changes anything of another's.

- **New player** asks for a name. Tap the letters or type them, then press
  **That's me!** There is room for eight players, and no two can have the
  same name.
- To let somebody else play, go to the title screen (`Esc`, then **Stop for
  now**, if you are in the middle of a game) and click the button with your
  name on it, under the stars at the top right.
- Removing a player is for grown-ups, so it takes the keyboard: press `Del`
  on the "Who is playing?" screen, click the player, then **Remove**. Their
  saved game, stars, clothes and treehouse are gone for good.

If the game was played before it knew about players, that game is not lost:
it turns up as a card marked "Who is this?", with its stars and clothes.
Whoever it belongs to clicks it and gives their name.

## Stopping and carrying on

There is no save button: the game saves itself after every right answer.
Close the window whenever you like, or press `Esc` and pick **Stop for now**.
Next time, the title screen offers **Keep going!**, which goes back to the
same land with the same stars (and an Uh-oh! that was being put right is
still there, just as far along). **New game** starts afresh instead.

Each player has one game remembered at a time. A new game takes the place of
the saved one when it earns its first star (so picking "New game" by mistake
loses nothing), and finishing the adventure clears it.

The stars, the cats' clothes and their treehouse are remembered separately,
and they are kept from one adventure to the next: starting a new game or
finishing one does not touch them.

All of this is kept in the `players` folder next to `run.sh`. Each player has
a numbered folder there (`1` for the first to join, `2` for the next...) with
five small files in it:

| File | What it holds |
| --- | --- |
| `player.json` | the player's name (edit it to fix a spelling) |
| `saved_game.json` | the game in progress; delete it to forget the game |
| `wardrobe.json` | the stars and the clothes; delete it to empty the wardrobe and start again |
| `treehouse.json` | what the stars bought for the treehouse; delete it to empty the treehouse |
| `practice.json` | the kinds of puzzle the player ticked last time; delete it to go back to the usual ones |

(If there is a saved game when the wardrobe is deleted, the stars that game
has earned so far come back, unspent.) Deleting a whole numbered folder
removes that player, and copying the `players` folder somewhere safe makes a
backup of everybody's games.

## Changing things

`cat_adventure/config.py` holds everything you might want to change without
programming: the cats' names, how big the numbers get, how many puzzles there
are in each land, the colours of the numbers, which kinds of puzzle are
ticked the first time somebody plays and what they are called, how each level
answers adding and taking away (`plus_minus_game`), which game each land plays
with times and sharing, what the clothes cost, what the treehouse things cost
(`TREEHOUSE_PRICES`), how many Uh-oh! moments there are and how many puzzles
put one right (`DANGERS` and `DANGER_PUZZLES`), and the words of praise.
Three settings are about the seasons: `SEASON` keeps the cats' home to one
season instead of following the calendar, `SOUTH_OF_EQUATOR` turns the
seasons round for the southern half of the world, and `SEASON_NAMES` holds
what each season is called on the screen (change "Autumn" to "Fall" if that
is what you call it).

## For programmers

```
cat_adventure/
  config.py     settings
  questions.py  makes the puzzles, shares the ticked kinds out over the
                lands, and says which game each puzzle is played with
                (plain Python, no graphics)
  saves.py      reads and writes a saved game (plain Python, no graphics)
  practice.py   the kinds of puzzle a player has ticked (plain Python, no graphics)
  wardrobe.py   the stars and the cats' clothes (plain Python, no graphics)
  treehouse.py  what is in the cats' treehouse, paid for with the same
                stars (plain Python, no graphics)
  players.py    who plays, and where their things are kept (plain Python, no graphics)
  seasons.py    which season it is, by the calendar or as config.py says
                (plain Python, no graphics)
  dangers.py    the Uh-oh! moments: each land's, its words, and which lands
                have one in an adventure (plain Python, no graphics)
  gfx.py        drawing helpers: smooth shapes, text
  art.py        every picture, drawn in code (there are no image files)
  sounds.py     every sound, made in code (there are no sound files)
  ui.py         buttons, stars and confetti, the colour each number wears,
                and the season's badge
  actors.py     the cats, the moving details in each land, and the
                season's petals, butterflies, leaves and snowflakes
  games.py      the ways a puzzle can be answered: counting out, tapping
                the answer, the number line, comparing, the stars
  uh_oh.py      how each Uh-oh! looks and moves, as it comes and is put right
  scenes.py     the screens: who is playing, title, story, map, lands, ending,
                dress-up shop, treehouse
  app.py        the window and main loop
tests/          run with: .venv/bin/python -m unittest discover -s tests
```

The tests include a robot that plays the whole game on each level without
opening a window (putting right an Uh-oh! in every land, with a wrong try or
two on the way), stops and carries on in the middle of one, goes shopping,
decorates the treehouse, feeds the cats, visits in every season, and joins
in as several players. They save into a temporary folder, never into your
`players` folder.

`CLAUDE.md` sets out the rules the game is built on, such as how puzzles ask
for their answer and the Montessori colours of the numbers. Read it before
changing how puzzles or numbers look. The `.venv` and `__pycache__` folders
are left out of git, and so is the `players` folder, so that each family's
names and saved games stay on their own computer.

To add something to the shop, give it a name and a place in `wardrobe.py`, a
price in `config.py`, and a picture in `art.py` (see `_CLOTHES`). The shelves
are laid out for sixteen things, four in a row.

To add something to the treehouse, give it a name and a spot in
`treehouse.py`, a price in `TREEHOUSE_PRICES` in `config.py`, and a picture in
`art.py` (see `_THINGS`, or `_WALLPAPERS` for wallpaper). The tray has room
for four things in each spot. Bowls are drawn in layers, so that kibble and
water can sit down inside them: a new set of bowls needs its colours in
`_BOWL_LOOKS`.

## Credits

The lettering is [Fredoka One](https://fonts.google.com/specimen/Fredoka+One)
by Milena Brandao, used under the SIL Open Font License
(`cat_adventure/assets/FredokaOne-OFL.txt`).

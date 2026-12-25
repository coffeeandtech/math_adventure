"""Settings a grown-up might want to change.

Nothing in here needs programming knowledge: edit, save, run the game again.
"""

# The two heroes of the story. Rename them to anything you like!
CAT_NAMES = ("Pumpkin", "Pepper")

# How many puzzles to solve in each land (there are five lands).
# 3 to 6 looks best; more than that and the stepping stones get crowded.
QUESTIONS_PER_LAND = 5

# The three levels offered on the title screen.
#   blurb     - the words under the level's name on the title screen
#   caps      - the biggest number that can appear in each of the five lands
#               (it grows gently as the adventure goes on; the last one is
#               the top of the level). The game is drawn to fit up to 200.
#   plus_minus_game - how adding and taking-away puzzles are answered on
#               this level. It is the same in every land, so a child always
#               knows what to do:
#                 "hop"   - tap the answer on a number line. When the numbers
#                           go no higher than 10, as on Easy, that is every
#                           number from 0 to 10 to choose from.
#                 "count" - count the answer out, then press "Done". Small
#                           numbers are tapped out one thing at a time; bigger
#                           ones with "+10" and "+1" buttons, and "+100" as
#                           well once the numbers reach 100. Ten ones change
#                           into a ten bar, and ten tens into a hundred
#                           square, so 19 and one more is 20.
#                 "pick"  - tap one of a few answer buttons (see choices)
#               "stars" works too (see LAND_GAMES below). Whichever it is,
#               the answer can also be typed on the keyboard.
#   choices   - how many answer buttons to show in the "pick" and "stars"
#               games (a number line always has eleven numbers on it)
#   show_dots - True:  always show things to count.
#               False: show them after a wrong answer, or a tap on "Hint".
#               Up to 20 these are pictures; bigger numbers get beads, as in
#               a Montessori classroom: golden hundred squares, golden ten
#               bars, and one coloured bead bar for the ones.
DIFFICULTIES = {
    "easy": dict(
        label="Easy", blurb="Numbers up to 10", pips=1,
        caps=(6, 6, 8, 8, 10), plus_minus_game="hop", choices=3, show_dots=True,
    ),
    "medium": dict(
        label="Medium", blurb="Numbers up to 50", pips=2,
        caps=(30, 30, 40, 40, 50), plus_minus_game="count", choices=4, show_dots=False,
    ),
    "hard": dict(
        label="Hard", blurb="Numbers up to 200", pips=3,
        caps=(120, 120, 160, 160, 200), plus_minus_game="count", choices=4, show_dots=False,
    ),
}

# The colours of the numbers, the same as the Montessori bead bars: 1 is a
# red bead, 2 a bar of two green beads, 3 a bar of three pink beads, and so
# on. Wherever a number wears a colour in the game (an answer button, a stone
# on the number line, a bar of beads to count) it is the colour here.
# 10 is the golden bead colour. Numbers bigger than 10 are gold too, because
# they are built from golden beads: golden ten bars and golden hundred squares
# (47 is four golden ten bars and a white 7-bar).
# If your school's beads are a slightly different shade, change them here:
# each colour is (red, green, blue), and each of those goes from 0 to 255.
BEAD_COLORS = {
    1: (222, 52, 52),      # red
    2: (58, 168, 82),      # green
    3: (244, 128, 176),    # pink
    4: (255, 220, 48),     # yellow
    5: (112, 192, 240),    # light blue
    6: (168, 124, 214),    # lavender
    7: (250, 250, 246),    # white
    8: (142, 92, 52),      # brown
    9: (40, 62, 160),      # dark blue
    10: (214, 160, 30),    # gold
}

# The kinds of puzzle that are ticked the first time somebody plays:
#   "+"  - adding
#   "-"  - taking away
#   "<>" - comparing (two numbers side by side: which sign goes between
#          them, < "less than", = "equal to" or > "greater than"?)
#   "*"  - times
#   "/"  - sharing
# After that, the player ticks whichever they like on the title screen, and
# the game remembers it for next time.
DEFAULT_KINDS = ("+", "-", "<>")

# What each kind of puzzle is called next to its tick box on the title screen.
KIND_NAMES = {"+": "Adding", "-": "Taking away", "<>": "Comparing", "*": "Times", "/": "Sharing"}

# The game each land plays with its times and sharing puzzles, so that no two
# lands feel the same. (Adding and taking away are answered the same way in
# every land, set by the level: see plus_minus_game in DIFFICULTIES above.)
# Whatever the game, a sum always asks for its answer, the number after the
# "=": 9 - 4 = ?
#   "count"   - tap out the answer, one thing at a time (big numbers are
#               counted out in hundreds, tens and ones), then press "Done"
#   "pick"    - simply tap the button with the answer
#   "hop"     - tap the answer on a number line
#   "compare" - the comparing game: tap the sign that goes between two
#               numbers, < "less than", = "equal to" or > "greater than".
#               This is the land where the comparing puzzles are asked. When
#               those are not ticked, this land plays "pick" with times and
#               sharing instead.
#   "stars"   - tap the star with the answer; the stars found join up
# The kinds of puzzle that are ticked are shared out over the lands: comparing
# gets the "compare" land, and the sums take the other lands in turn, with a
# mix of them all in the last land. (With no "compare" land, comparing takes
# its turn like the sums.) Put the same game in every place to play times and
# sharing just that one way. (Comparing is always played as "compare", though,
# and sums never are.) Whatever the game, the answer can also be typed.
LAND_GAMES = ("count", "pick", "hop", "compare", "stars")

# The five lands, in order.
#   thing - what there is to count (one, many)
#   leave - what they do in a take-away sum (one, many)
LANDS = [
    dict(key="meadow", name="Sunny Meadow", done="You crossed the Sunny Meadow!",
         thing=("butterfly", "butterflies"), leave=("flies away", "fly away"),
         accent=(255, 128, 176)),
    dict(key="woods", name="Whispering Woods", done="You got through the Whispering Woods!",
         thing=("acorn", "acorns"), leave=("rolls away", "roll away"),
         accent=(226, 150, 70)),
    dict(key="river", name="Sparkle River", done="You hopped across Sparkle River!",
         thing=("fish", "fish"), leave=("swims away", "swim away"),
         accent=(70, 160, 240)),
    dict(key="mountain", name="Snowy Mountain", done="You climbed Snowy Mountain!",
         thing=("snowman", "snowmen"), leave=("melts", "melt"),
         accent=(120, 150, 220)),
    dict(key="night", name="Starry Hill", done="You reached the top of Starry Hill!",
         thing=("star", "stars"), leave=("zooms away", "zoom away"),
         accent=(170, 130, 245)),
]

# The dressing-up shop. Every puzzle solved earns one star, and stars buy
# clothes for the cats. This is what each thing costs: change the numbers to
# make things cheaper or dearer.
PRICES = {
    "party_hat": 3, "bow": 4, "top_hat": 6, "crown": 12,                         # on the head
    "round_glasses": 3, "sunglasses": 5, "heart_glasses": 6, "star_glasses": 8,  # on the nose
    "bow_tie": 2, "scarf": 4, "garland": 5, "medal": 8,                          # round the neck
    "balloon": 4, "cape": 6, "wings": 8, "cloak": 10,                            # on the back
}

# The cats' treehouse. Stars buy things for it too: there is just the one
# pile of stars, for clothes and for the treehouse. This is what each thing
# costs: change the numbers to make things cheaper or dearer.
TREEHOUSE_PRICES = {
    "stripes": 3, "dots": 4, "hearts": 6, "starry": 9,                               # wallpaper
    "fish_picture": 2, "rainbow_picture": 4, "yarn_picture": 6, "cats_picture": 8,   # a picture
    "lantern": 3, "fairy_lights": 5, "paper_moon": 6, "disco_ball": 10,              # a light
    "cushion": 2, "basket": 4, "hammock": 7, "royal_bed": 12,                        # a bed
    "round_rug": 2, "fish_rug": 4, "rainbow_rug": 6, "paw_rug": 8,                   # a rug
    "yarn_basket": 3, "scratching_post": 4, "fish_tank": 8, "cat_tower": 10,         # a toy
    "swing": 4, "bird_house": 5, "telescope": 8, "slide": 12,                        # outside
    "plain_bowls": 2, "fish_bowls": 4, "paw_bowls": 6, "golden_bowls": 10,           # food and water bowls
}

# The seasons. The cats' treehouse, and the meadow on the title screen, dress
# for the season it really is outside: blossom in spring, sunshine in
# summer, falling leaves in autumn and snow in winter. The game goes by the
# computer's calendar: north of the equator, December to February is winter,
# March to May spring, June to August summer and September to November
# autumn. (The faraway lands of the adventure always look the same.)
#   SEASON - None follows the calendar. Or put "spring", "summer", "autumn"
#            or "winter" (with the quotes) to keep to that one season, which
#            is handy for showing a child what the others look like.
#            Anything else, and the calendar decides.
SEASON = None
# True if you live south of the equator (in Australia, say, or Argentina),
# where the seasons come the other way round: summer in December.
SOUTH_OF_EQUATOR = False
# What each season is called on the screen. Some people call autumn "Fall":
# change "Autumn" to "Fall" if you do.
SEASON_NAMES = {"spring": "Spring", "summer": "Summer", "autumn": "Autumn", "winter": "Winter"}

# "Uh-oh!" moments. Now and then on the adventure something gets in the
# cats' way: a rain cloud, a log on the path, a snowball... and a few puzzles
# put it right. Nothing is ever lost: there is no hurry, a wrong answer does
# not make it any worse, and every puzzle solved earns a star as usual.
#   DANGERS        - how many of the five lands have an Uh-oh! in each
#                    adventure. The lands are picked at random when the
#                    adventure starts. 0 for none at all, 5 for every land.
#   DANGER_PUZZLES - how many puzzles it takes to put one right (1 or more).
# These puzzles are extra: each land still has all its puzzles to solve.
# A number that cannot work (like 7 lands, or half a puzzle) is taken as the
# nearest one that can. An Uh-oh! comes after the first puzzle of its land
# at the soonest, so if QUESTIONS_PER_LAND is less than 2 there are none.
DANGERS = 2
DANGER_PUZZLES = 3

# Kind words for a right answer.
PRAISE = ("Purr-fect!", "Paw-some!", "Meow-velous!", "Great job!",
          "You got it!", "Super!", "Hooray!", "Wow!")

# Gentle words for a wrong answer.
TRY_AGAIN = ("Not quite. Try again!", "Almost! Count and try again.",
             "Oops! Have another go.")

# The game draws on a board this big, then stretches it to fit the window.
W, H = 1280, 720
FPS = 60
TITLE = f"{CAT_NAMES[0]} & {CAT_NAMES[1]}: The Big Math Adventure"

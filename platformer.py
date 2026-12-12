"""
PIP'S BIG DAY - a side-scrolling platformer made with pixelbox.

    python3 platformer.py

    left / right    run
    space           jump (hold it to jump higher)

Collect the coins, bounce on the beetles, and reach the flag!

The pictures are all in art.py, and the level is the LEVEL map just
below. Both are made of letters, so you can change them with any editor.
Try the SETTINGS first, then look at the REMIX IDEAS at the bottom.
"""
import math
import random

from pixelbox import Window
from art import *        # all the pictures: PIP_RUN, COIN, TREE, PALETTE...
import music             # songs written as text (see music.py)

# ------------------------------------------------------------------ SETTINGS
WIDTH = 320              # the screen is 320 x 192 pixels...
HEIGHT = 192
SCALE = 3                # ...drawn 3 times bigger
TILE = 16                # each letter in LEVEL is a 16 x 16 square

RUN_SPEED = 1.7          # top running speed, in pixels per frame
ACCELERATION = 0.25      # how quickly Pip gets up to speed
FRICTION = 0.2           # how quickly Pip stops when you let go
GRAVITY = 0.3            # added to the falling speed every frame
JUMP_SPEED = 6.0         # how hard Pip jumps (high enough for 3 squares up)
SHORT_JUMP_SPEED = 2.0   # letting go of space early cuts the jump to this
MAX_FALL_SPEED = 6.0
COYOTE_FRAMES = 6        # you can still jump this many frames after running off a ledge

BEETLE_SPEED = 0.4
STOMP_BOUNCE = 4.0       # how high you bounce off a beetle
MUSIC_VOLUME = 0.25      # 0 is silent, 1 is loudest
VOICE = "Samantha"       # who cheers when you win. Try "Fred", "Zarvox" or "Whisper"

# ------------------------------------------------------------------ THE LEVEL
#   #  ground             =  floating platform      S  where Pip starts
#   c  coin               e  beetle                 F  the finish flag
#   T  tree    b  bush    f  flower    t  grass       (decorations: you can't stand on them)
LEVEL = [
    "",
    "",
    "                                                                                     c c c",
    "                                                                                    =======",
    "              c c               c c c              cc                        c c                      cc",
    "             =====             =======            ====                 cc   =====                    ====",
    "          c                c                   c                       e                        cccc",
    "         ===              ===                 ===                     ====                      ====",
    "                    c                                         ccc",
    "  S t f  f   T  t     b  e  f     t  T  ef  b    f  t e T    t f  T f      b          t f   e T    f  e  t  b et T  f  F t",
    "##################  ##########  ##########################  #####################   ########################################",
    "##################  ##########  ##########################  #####################   ########################################",
]
SOLID = "#="             # the letters you can stand on

COLUMNS = max(len(row) for row in LEVEL)
LEVEL = [row.ljust(COLUMNS) for row in LEVEL]     # make every row the same length
LEVEL_WIDTH = COLUMNS * TILE
DECORATIONS = {"T": TREE, "b": BUSH, "t": TUFT}   # (flowers are animated, so they're separate)


# ------------------------------------------------------------------ TILES
def tile_at(x, y):
    """Which letter of the LEVEL is at pixel (x, y)?"""
    column = int(x // TILE)
    row = int(y // TILE)
    if column < 0 or column >= COLUMNS:
        return "#"            # pretend there are walls at both ends of the level
    if row < 0 or row >= len(LEVEL):
        return " "
    return LEVEL[row][column]


def solid(x, y):
    return tile_at(x, y) in SOLID


# ------------------------------------------------------------------ STARTING OVER
def start_level():
    """Make everything fresh: Pip, coins, beetles. Called at the start and after an ouch."""
    global pip, coins, beetles, sparks, flag, camera_x, won, total_coins
    coins, beetles, sparks = [], [], []
    pip = None
    for row_number, row in enumerate(LEVEL):
        for column, letter in enumerate(row):
            x, y = column * TILE, row_number * TILE
            if letter == "S":
                pip = {"x": x + 3, "y": y + 2, "vx": 0, "vy": 0, "width": 10, "height": 14,
                       "on_ground": False, "air_time": 0, "facing": 1, "steps": 0,
                       "coins": 0}
            elif letter == "c":
                coins.append({"x": x + 4, "y": y + 4})
            elif letter == "e":
                beetles.append({"x": x, "y": y + 4, "vx": -BEETLE_SPEED, "squashed": 0})
            elif letter == "F":
                flag = {"x": x, "y": y + TILE - 32}
    total_coins = len(coins)
    camera_x = 0
    won = False


# ------------------------------------------------------------------ PIP
def run_and_jump():
    # Running: speed up toward RUN_SPEED in the direction you're pressing.
    if w.key_down("left"):
        pip["vx"] = max(pip["vx"] - ACCELERATION, -RUN_SPEED)
        pip["facing"] = -1
    elif w.key_down("right"):
        pip["vx"] = min(pip["vx"] + ACCELERATION, RUN_SPEED)
        pip["facing"] = 1
    else:                                     # no key: slow down to a stop
        if pip["vx"] > 0:
            pip["vx"] = max(pip["vx"] - FRICTION, 0)
        else:
            pip["vx"] = min(pip["vx"] + FRICTION, 0)

    # Jumping. "air_time" counts frames since Pip last stood on something, so
    # you can jump for a moment after running off a ledge. It feels much fairer!
    if w.key_pressed("space") and pip["air_time"] < COYOTE_FRAMES:
        pip["vy"] = -JUMP_SPEED
        pip["air_time"] = COYOTE_FRAMES       # no double jumps
        w.tone((300, 650), 0.12, volume=0.2, shape="triangle")
        puff(pip["x"] + 5, pip["y"] + 14, "#f4e9d8")
    if not w.key_down("space") and pip["vy"] < -SHORT_JUMP_SPEED:
        pip["vy"] = -SHORT_JUMP_SPEED         # let go early = little jump

    pip["vy"] = min(pip["vy"] + GRAVITY, MAX_FALL_SPEED)


def move_pip():
    """Move sideways, then up or down, stopping at anything solid.
    Doing the two directions separately makes the collisions simple."""
    left, top = pip["x"], pip["y"]
    right, bottom = left + pip["width"] - 1, top + pip["height"] - 1

    # sideways
    pip["x"] += pip["vx"]
    left, right = pip["x"], pip["x"] + pip["width"] - 1
    if pip["vx"] > 0 and (solid(right, top) or solid(right, bottom)):
        pip["x"] = (right // TILE) * TILE - pip["width"]      # back up to the wall
        pip["vx"] = 0
    elif pip["vx"] < 0 and (solid(left, top) or solid(left, bottom)):
        pip["x"] = (left // TILE + 1) * TILE
        pip["vx"] = 0

    # up and down
    was_on_ground = pip["on_ground"]
    pip["y"] += pip["vy"]
    left, right = pip["x"], pip["x"] + pip["width"] - 1
    top, bottom = pip["y"], pip["y"] + pip["height"] - 1
    pip["on_ground"] = False
    if pip["vy"] > 0 and (solid(left, bottom) or solid(right, bottom)):
        pip["y"] = (bottom // TILE) * TILE - pip["height"]   # stand on top of it
        pip["vy"] = 0
        pip["on_ground"] = True
    elif pip["vy"] < 0 and (solid(left, top) or solid(right, top)):
        pip["y"] = (top // TILE + 1) * TILE                  # bonk your head
        pip["vy"] = 0

    if pip["on_ground"]:
        pip["air_time"] = 0
        if not was_on_ground:
            puff(pip["x"] + 5, pip["y"] + 14, "#f4e9d8")     # landing dust
    else:
        pip["air_time"] += 1

    if pip["y"] > HEIGHT:                                    # sank in the water
        ouch()


def pip_picture():
    """Choose the right animation frame for what Pip is doing."""
    if not pip["on_ground"]:
        return PIP_JUMP if pip["vy"] < 0 else PIP_FALL
    if abs(pip["vx"]) > 0.2:
        pip["steps"] += abs(pip["vx"])
        return PIP_RUN[int(pip["steps"] / 6) % len(PIP_RUN)]
    return PIP_IDLE[w.frame_count // 30 % len(PIP_IDLE)]


def ouch():
    w.tone((600, 100), 0.4, volume=0.3)
    start_level()


# ------------------------------------------------------------------ COINS
def overlaps(ax, ay, aw, ah, bx, by, bw, bh):
    """Do two rectangles overlap?"""
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def collect_coins():
    for coin in coins[:]:            # [:] loops over a copy, so we can remove coins
        if overlaps(pip["x"], pip["y"], pip["width"], pip["height"],
                    coin["x"], coin["y"], 8, 8):
            coins.remove(coin)
            pip["coins"] += 1
            w.tone((880, 1760), 0.08, volume=0.15)
            sparkle(coin["x"] + 4, coin["y"] + 4)


# ------------------------------------------------------------------ BEETLES
def move_beetles():
    for beetle in beetles[:]:
        if beetle["squashed"]:
            beetle["squashed"] -= 1
            if beetle["squashed"] == 0:
                beetles.remove(beetle)
            continue
        beetle["x"] += beetle["vx"]
        # turn around at walls, and at edges so beetles don't fall off
        front = beetle["x"] + (1 if beetle["vx"] < 0 else 15)
        if solid(front, beetle["y"] + 6) or not solid(front, beetle["y"] + 13):
            beetle["vx"] = -beetle["vx"]

        if overlaps(pip["x"], pip["y"], pip["width"], pip["height"],
                    beetle["x"] + 2, beetle["y"] + 3, 12, 9):
            # landing on top counts if Pip is falling and Pip's feet are near the beetle's back
            falling_onto_it = pip["vy"] > 0 and pip["y"] + pip["height"] <= beetle["y"] + 10
            if falling_onto_it:
                beetle["squashed"] = 30
                pip["vy"] = -STOMP_BOUNCE
                w.tone((500, 80), 0.15, volume=0.3)
                puff(beetle["x"] + 8, beetle["y"] + 10, PALETTE["u"])
            else:
                ouch()
                return


# ------------------------------------------------------------------ SPARKS
# Little bits of dust and sparkle. Each one moves, fades away, and disappears.
def puff(x, y, color):
    for i in range(6):
        sparks.append({"x": x, "y": y, "dx": random.uniform(-0.8, 0.8),
                       "dy": random.uniform(-0.6, 0), "life": random.randint(10, 20),
                       "color": color, "size": 2})


def sparkle(x, y):
    for i in range(10):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(0.5, 1.5)
        sparks.append({"x": x, "y": y, "dx": math.cos(angle) * speed,
                       "dy": math.sin(angle) * speed, "life": random.randint(12, 24),
                       "color": random.choice(["#fff8ec", "#ffe066"]), "size": 1})


def move_sparks():
    for spark in sparks[:]:
        spark["x"] += spark["dx"]
        spark["y"] += spark["dy"]
        spark["life"] -= 1
        if spark["life"] <= 0:
            sparks.remove(spark)


# ------------------------------------------------------------------ CAMERA
def move_camera():
    """The camera follows Pip, looking a little ahead, and glides instead of jerking."""
    global camera_x
    target = pip["x"] - WIDTH / 2 + pip["facing"] * 24
    target = max(0, min(target, LEVEL_WIDTH - WIDTH))
    camera_x += (target - camera_x) * 0.1


# ------------------------------------------------------------------ DRAWING
SKY_TOP = (77, 155, 230)
SKY_BOTTOM = (191, 232, 255)
MOUNTAINS = [(0, 130), (40, 92), (70, 110), (110, 70), (150, 112), (190, 84),
             (230, 118), (270, 78), (320, 130)]
HILLS = [(0, 178, 50), (90, 184, 62), (170, 176, 44), (250, 186, 66)]
CLOUDS = [(10, 18, CLOUD_BIG), (150, 40, CLOUD_SMALL), (250, 12, CLOUD_SMALL),
          (330, 30, CLOUD_BIG)]


def draw_sky():
    # a smooth fade from deep blue at the top to pale blue at the horizon
    bands = 24
    for i in range(bands):
        t = i / (bands - 1)
        color = tuple(int(a + (b - a) * t) for a, b in zip(SKY_TOP, SKY_BOTTOM))
        w.rect(0, i * HEIGHT / bands, WIDTH, HEIGHT / bands + 1, color)
    w.circle(258, 38, 20, "#fff4c2")         # the sun, with a soft glow
    w.circle(258, 38, 14, "#fffbe8")


def repeating(offset, period):
    """x positions to draw a repeating background at, so it fills the screen."""
    x = -(offset % period)
    while x < WIDTH:
        yield x
        x += period


def draw_background():
    # Far things move slower than near things. This is called PARALLAX, and it
    # makes the world look deep. Try changing the 0.1, 0.25 and 0.4!
    for x in repeating(camera_x * 0.1, 320):
        w.polygon([(x + px, py) for px, py in MOUNTAINS] + [(x + 320, HEIGHT), (x, HEIGHT)],
                  "#a9c3ef")
    for x in repeating(camera_x * 0.25 + w.time * 3, 480):
        for cx, cy, picture in CLOUDS:
            w.sprite(x + cx, cy, picture, PALETTE)
    for x in repeating(camera_x * 0.4, 320):
        for hx, hy, radius in HILLS:
            w.circle(x + hx, hy, radius, "#7cc576")
            w.circle(x + hx, hy + 4, radius - 6, "#69b86a")


def draw_level(cx):
    first = int(cx // TILE)
    for row_number, row in enumerate(LEVEL):
        for column in range(first, min(first + WIDTH // TILE + 2, COLUMNS)):
            letter = row[column]
            x, y = column * TILE - cx, row_number * TILE - 0
            if letter == "#":
                grass_on_top = row_number == 0 or LEVEL[row_number - 1][column] not in SOLID
                w.sprite(x, y, GRASS_TOP if grass_on_top else DIRT, PALETTE)
            elif letter == "=":
                w.sprite(x, y, PLATFORM, PALETTE)
            elif letter in DECORATIONS or letter == "f":
                if letter == "f":
                    picture = FLOWER[(w.frame_count // 25 + column) % len(FLOWER)]
                else:
                    picture = DECORATIONS[letter]
                # stand it on the bottom of its square, in the middle
                width, height = len(picture[0]), len(picture)
                w.sprite(x + (TILE - width) // 2, y + TILE - height, picture, PALETTE)


def draw_water(cx):
    """Holes in the ground get water at the bottom. It's drawn AFTER Pip,
    so if Pip falls in, Pip sinks behind the waves."""
    first = int(cx // TILE)
    top_row = len(LEVEL) - 2                  # water fills the bottom two rows
    for column in range(first, min(first + WIDTH // TILE + 2, COLUMNS)):
        if LEVEL[top_row][column] == " ":
            x = column * TILE - cx
            w.sprite(x, top_row * TILE, WATER[(w.frame_count // 20 + column) % 2], PALETTE)
            w.sprite(x, (top_row + 1) * TILE, WATER_DEEP, PALETTE)


def draw_things(cx):
    w.sprite(flag["x"] - cx, flag["y"], FLAG[w.frame_count // 15 % 2], PALETTE)
    for coin in coins:
        bob = round(math.sin(w.time * 4 + coin["x"]) * 1.5)
        frame = COIN[(w.frame_count // 6 + coin["x"] // 16) % len(COIN)]
        w.sprite(coin["x"] - cx, coin["y"] + bob, frame, PALETTE)
    for beetle in beetles:
        if beetle["squashed"]:
            picture = BEETLE_SQUASHED
        else:
            picture = BEETLE_WALK[w.frame_count // 8 % 2]
        # the beetle pictures face left, so flip them when walking right
        w.sprite(round(beetle["x"]) - cx, round(beetle["y"]), picture, PALETTE,
                 flip=beetle["vx"] > 0)
    for spark in sparks:
        w.rect(round(spark["x"]) - cx, round(spark["y"]), spark["size"], spark["size"],
               spark["color"])
    # Pip's picture is 16 x 16, a bit bigger than Pip's 10 x 14 body
    w.sprite(round(pip["x"]) - 3 - cx, round(pip["y"]) - 2, pip_picture(), PALETTE,
             flip=pip["facing"] < 0)


def shadow_text(x, y, words, color="white", size=10):
    w.text(x + 1, y + 1, words, "#24203a", size)
    w.text(x, y, words, color, size)


def centered(y, words, color="white", size=10):
    shadow_text((WIDTH - w.text_width(words, size)) / 2, y, words, color, size)


def draw_hud():
    w.sprite(6, 7, COIN[0], PALETTE)
    shadow_text(18, 5, "%d / %d" % (pip["coins"], total_coins))
    if w.time < 6:
        centered(30, "left / right to run    space to jump", "white", 8)
    if won:
        w.rect(0, 60, WIDTH, 64, (36, 32, 58))
        centered(68, "YOU DID IT!", "#ffe066", 20)
        centered(96, "coins: %d of %d" % (pip["coins"], total_coins), "white", 9)
        centered(110, "press space to play again", "#a7a5bd", 7)


# ------------------------------------------------------------------ THE GAME
# Pip's song. Each word is one beat; "." holds a note, "-" is quiet, k s h are drums.
SONG = {
    "tempo": 300,
    "instruments": {"tune": "square", "bass": "triangle"},
    "patterns": {
        "main": {
            "tune":  "c5 . e5 g5 | a5 g5 e5 . | f5 . a5 f5 | e5 . c5 . | "
                     "d5 . f5 a5 | g5 f5 e5 d5 | e5 c5 d5 b4 | c5 . . - ",
            "bass":  "c3 g3 c3 g3 | a2 e3 a2 e3 | f2 c3 f2 c3 | c3 g3 c3 g3 | "
                     "d3 a3 d3 a3 | g2 d3 g2 d3 | c3 . g2 . | c3 g2 c3 - ",
            "drums": "k h s h | k h s h | k h s h | k h s h | "
                     "k h s h | k h s h | k h s h | k h s s ",
        },
        "middle": {
            "tune":  "a5 . a5 g5 | f5 . e5 . | g5 . g5 f5 | e5 . d5 . | "
                     "f5 . f5 e5 | d5 . c5 . | d5 e5 f5 d5 | g5 . . - ",
            "bass":  "f2 c3 f2 c3 | f2 c3 f2 c3 | c3 g3 c3 g3 | c3 g3 c3 g3 | "
                     "d3 a3 d3 a3 | a2 e3 a2 e3 | g2 d3 g2 d3 | g2 d3 g2 b2 ",
            "drums": "k h s h | k h s h | k h s h | k h s h | "
                     "k h s h | k h s h | k h s h | k s k s ",
        },
    },
    "order": ["main", "main", "middle", "main"],
}

w = Window(WIDTH, HEIGHT, title="Pip's Big Day", scale=SCALE, smooth=False)
start_level()
music.play(SONG, loop=True, volume=MUSIC_VOLUME)

while w.frame():
    if not won:
        run_and_jump()
        move_pip()
        collect_coins()
        move_beetles()
        if pip["x"] + pip["width"] > flag["x"] + 6:
            won = True
            music.stop()                       # quiet, so we can hear the cheer
            w.tone((523, 1046), 0.3, volume=0.2, shape="triangle")
            if pip["coins"] == 1:
                w.say("You did it! You got 1 coin!", voice=VOICE)
            else:
                w.say("You did it! You got %d coins!" % pip["coins"], voice=VOICE)
    elif w.key_pressed("space"):
        start_level()
        music.play(SONG, loop=True, volume=MUSIC_VOLUME)
    move_sparks()
    move_camera()

    cx = int(camera_x)
    draw_sky()
    draw_background()
    draw_level(cx)
    draw_things(cx)
    draw_water(cx)
    draw_hud()


# ------------------------------------------------------------------ REMIX IDEAS
#  * Redraw Pip in art.py. Or change PALETTE so Pip is a blueberry.
#  * Make the level longer, or design a whole new one. Keep the S and the F!
#  * Change GRAVITY and JUMP_SPEED. Can you make a moon level?
#  * Let Pip double jump: allow one more jump while in the air.
#  * Add a new kind of tile, like "^" spikes that cause an ouch.
#  * Make a splash: sparks flying up when Pip falls in the water.
#  * Add checkpoints, so an ouch sends you back to the last one instead of the start.
#  * Make beetles faster as you collect more coins.
#  * Add a timer and show how fast you finished.
#  * Write your own SONG. Try "piano" or "bell" for the tune.
#  * Press M to turn the music off and on.
#  * Have the computer say something funny when you fall in a hole.
#  * Make a second level that starts when you reach the flag.

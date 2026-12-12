"""
DOGFIGHT - a game for two pilots on one keyboard.

    python3 dogfight.py

Each pilot has just three keys:

              turn left   fire   turn right
    RED           A         S        D
    BLUE          J         K        L

Your plane never stops flying. Tap "turn left" and it keeps turning left
until you tap "turn right", which straightens it out again. Turning right
works the same way. Fly off one edge and you come back on the other side.
Shoot the other plane to score. First to 10 wins.

Everything here is meant to be changed! Try the SETTINGS first,
then look at the REMIX IDEAS at the bottom.
"""
import math
import random

# pixelbox.py is in the same folder as this file, so Python can import it
# just like a built-in module. Window is the one thing we need from it.
from pixelbox import Window

# ------------------------------------------------------------------ SETTINGS
WIDTH = 320            # size of the sky, in pixels
HEIGHT = 200
SCALE = 3              # draw every pixel 3 times bigger

PLANE_SPEED = 1.0      # pixels per frame (there are 60 frames every second)
TURN_SPEED = 3         # degrees per frame
BULLET_SPEED = 3.0
BULLET_LIFE = 50       # frames before a bullet fizzles out
RELOAD_TIME = 12       # frames you have to wait between shots
HIT_DISTANCE = 6       # how close a bullet has to get to hit a plane
RESPAWN_TIME = 90      # frames before an exploded plane comes back
WINNING_SCORE = 10

# The plane's outline, drawn pointing to the right with (0, 0) in its middle.
# Add or move points to change its shape!
PLANE_SHAPE = [(7, 0), (-5, -5), (-2, 0), (-5, 5)]


# ------------------------------------------------------------------ PILOTS
# Each plane is a dictionary: one bundle that holds everything about it.
def make_plane(name, color, left_key, fire_key, right_key, x, y, angle):
    return {
        "name": name,
        "color": color,
        "left_key": left_key,
        "fire_key": fire_key,
        "right_key": right_key,
        "start": (x, y, angle),   # where it comes back after exploding
        "x": x,
        "y": y,
        "angle": angle,           # 0 points right, 90 down, 180 left, 270 up
        "turning": 0,             # -1 turning left, 0 flying straight, 1 turning right
        "reload": 0,              # counts down to 0, then you can fire again
        "dead": 0,                # counts down while the plane is exploded
        "score": 0,
    }


planes = [
    make_plane("RED", "red", "a", "s", "d", 40, 100, 0),
    make_plane("BLUE", "sky", "j", "k", "l", 280, 100, 180),
]
bullets = []   # bullets flying around right now
sparks = []    # bits of explosion
stars = [(random.randrange(WIDTH), random.randrange(HEIGHT)) for i in range(60)]


# ------------------------------------------------------------------ HELPERS
def forward(angle, distance):
    """How far x and y change when you go `distance` pixels pointing at `angle`.
    (This is what sine and cosine are for!)"""
    radians = math.radians(angle)
    return math.cos(radians) * distance, math.sin(radians) * distance


def move(thing, dx, dy):
    """Move something, wrapping around the edges of the sky."""
    thing["x"] = (thing["x"] + dx) % WIDTH
    thing["y"] = (thing["y"] + dy) % HEIGHT


def distance(a, b):
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


# ------------------------------------------------------------------ PLANES
def steer(plane):
    if w.key_pressed(plane["left_key"]):
        if plane["turning"] == 1:      # was turning right? straighten out
            plane["turning"] = 0
        else:
            plane["turning"] = -1
    if w.key_pressed(plane["right_key"]):
        if plane["turning"] == -1:     # was turning left? straighten out
            plane["turning"] = 0
        else:
            plane["turning"] = 1
    plane["angle"] = plane["angle"] + plane["turning"] * TURN_SPEED


def fire(plane):
    if plane["reload"] > 0:
        plane["reload"] -= 1
        return
    if w.key_pressed(plane["fire_key"]):
        nose_x, nose_y = forward(plane["angle"], 8)
        dx, dy = forward(plane["angle"], PLANE_SPEED + BULLET_SPEED)
        bullets.append({
            "x": plane["x"] + nose_x,
            "y": plane["y"] + nose_y,
            "dx": dx,
            "dy": dy,
            "life": BULLET_LIFE,
            "owner": plane,
        })
        plane["reload"] = RELOAD_TIME
        w.tone((1400, 300), 0.08, volume=0.15)      # pew!


def fly(plane):
    dx, dy = forward(plane["angle"], PLANE_SPEED)
    move(plane, dx, dy)


def explode(plane):
    plane["dead"] = RESPAWN_TIME
    w.tone((400, 40), 0.5, volume=0.4, shape="noise")   # boom!
    for i in range(40):
        dx, dy = forward(random.uniform(0, 360), random.uniform(0.2, 2.5))
        sparks.append({
            "x": plane["x"],
            "y": plane["y"],
            "dx": dx,
            "dy": dy,
            "life": random.randint(20, 50),
            "color": random.choice([plane["color"], "orange", "yellow", "white"]),
        })


def respawn(plane):
    plane["x"], plane["y"], plane["angle"] = plane["start"]
    plane["turning"] = 0


def update_plane(plane):
    if plane["dead"] > 0:
        plane["dead"] -= 1
        if plane["dead"] == 0:
            respawn(plane)
        return
    steer(plane)
    fire(plane)
    fly(plane)


def draw_plane(plane):
    if plane["dead"] > 0:
        return
    # Turn each point of the shape to face the plane's angle, then move it
    # to where the plane is. (This is called "rotation".)
    c = math.cos(math.radians(plane["angle"]))
    s = math.sin(math.radians(plane["angle"]))
    points = []
    for px, py in PLANE_SHAPE:
        points.append((plane["x"] + px * c - py * s,
                       plane["y"] + px * s + py * c))
    w.polygon(points, plane["color"])


# ------------------------------------------------------------------ BULLETS
def update_bullets():
    for bullet in bullets:
        move(bullet, bullet["dx"], bullet["dy"])
        bullet["life"] -= 1
        for plane in planes:
            if plane is bullet["owner"] or plane["dead"] > 0:
                continue                         # can't shoot yourself (yet!)
            if distance(bullet, plane) < HIT_DISTANCE:
                bullet["life"] = 0
                bullet["owner"]["score"] += 1
                explode(plane)
    # keep only the bullets that are still alive
    bullets[:] = [b for b in bullets if b["life"] > 0]


def update_sparks():
    for spark in sparks:
        move(spark, spark["dx"], spark["dy"])
        spark["dx"] *= 0.96                      # sparks slow down...
        spark["dy"] *= 0.96
        spark["life"] -= 1
    sparks[:] = [s for s in sparks if s["life"] > 0]


# ------------------------------------------------------------------ THE GAME
def winner():
    for plane in planes:
        if plane["score"] >= WINNING_SCORE:
            return plane
    return None


def new_game():
    for plane in planes:
        plane["score"] = 0
        plane["dead"] = 0
        respawn(plane)
    bullets.clear()
    sparks.clear()


def draw_everything():
    w.clear("navy")
    for x, y in stars:
        w.pixel(x, y, "darkgray")
    for spark in sparks:
        w.rect(spark["x"], spark["y"], 2, 2, spark["color"])
    for bullet in bullets:
        w.rect(bullet["x"] - 1, bullet["y"] - 1, 2, 2, "white")
    for plane in planes:
        draw_plane(plane)

    # scores along the top: first plane on the left, second on the right
    red, blue = planes[0], planes[1]
    w.text(6, 4, "%s %d" % (red["name"], red["score"]), red["color"], 10)
    blue_text = "%s %d" % (blue["name"], blue["score"])
    w.text(WIDTH - 6 - w.text_width(blue_text, 10), 4, blue_text, blue["color"], 10)

    champ = winner()
    if champ:
        message = champ["name"] + " WINS!"
        w.text((WIDTH - w.text_width(message, 20)) / 2, 70, message, champ["color"], 20)
        hint = "press SPACE to play again"
        w.text((WIDTH - w.text_width(hint, 8)) / 2, 105, hint, "white", 8)


w = Window(WIDTH, HEIGHT, title="Dogfight", scale=SCALE)

while w.frame():
    if winner() is None:
        for plane in planes:
            update_plane(plane)
        update_bullets()
        if winner():
            w.say(winner()["name"] + " wins!")       # the computer talks!
    elif w.key_pressed("space"):
        new_game()
    update_sparks()
    draw_everything()


# ------------------------------------------------------------------ REMIX IDEAS
#  * Change the SETTINGS: faster planes, slower bullets, tighter turns.
#  * Redesign PLANE_SHAPE. Can you draw a biplane? A rocket?
#  * Let bullets hit their own plane too (look for "can't shoot yourself").
#  * Add a third pilot: one more make_plane(...) line with three new keys.
#    (You'll need to fix the score display for three players.)
#  * Planes crash into each other: check distance(planes[0], planes[1]).
#  * Put a cloud in the middle of the sky that planes can hide behind.
#    Hint: draw it AFTER the planes in draw_everything().
#  * Put a sun in the middle that explodes any plane that touches it.
#  * Limited ammo: give each plane "ammo": 10, show it as dots, refill on respawn.
#  * Hold fire to keep shooting: change key_pressed to key_down in fire().
#  * Leave a smoke trail behind each plane, like the sparks but grey.

"""
spriteedit.py - a flipbook editor for letter sprites, made with pixelbox.

    python3 spriteedit.py platformer_art.py     edit the pictures in Pip's Big Day
    python3 spriteedit.py my_art.py     a new file is made if it doesn't exist
    python3 spriteedit.py               the same as my_art.py
    python3 spriteedit.py my_art.py PICO8   ...using colors from palettes.py

It finds every picture in the file: a list of strings like
    COIN = ["..kk..", ".kyyk.", ...]
and every animation: a list of pictures. Colors come from the file's PALETTE.
Saving only rewrites the pictures you changed, so the rest of the file,
comments and all, stays just how it was.

    MOUSE   left: paint       right: erase       click a color to pick it
    up / down        choose a picture            left / right    choose a frame
    N  new frame (a copy of this one)            backspace       delete this frame
    O  onion skin: see the last frame faintly    , and .         slower / faster preview
    F  fill tool on/off      I  pick a color from the picture     H  flip this frame
    C  clear this frame      Z  undo             A  add a new picture
    shift + arrows   make the picture wider, narrower, taller, shorter
    S  save              (closing the window saves too)
"""
import ast
import io
import os
import shutil
import sys
import tokenize

from pixelbox import Window, COLORS, SPRITE_COLORS

PATH = sys.argv[1] if len(sys.argv) > 1 else "my_art.py"
START_PALETTE = sys.argv[2].upper() if len(sys.argv) > 2 else None   # for a new file

NEW_FILE = '''"""
%s - pictures made with spriteedit.py.

Each picture is a list of strings: one letter for each pixel.
"." means see-through. The letters are colors, listed in PALETTE.
"""

PALETTE = {
%s}

MY_SPRITE = [
%s]
'''


# ------------------------------------------------------------------ READING THE FILE
def comment_on(line):
    """The # comment at the end of a line of Python, if there is one."""
    try:
        for token in tokenize.generate_tokens(io.StringIO(line).readline):
            if token.type == tokenize.COMMENT:
                return token.string
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return ""


def is_picture(value):
    return (isinstance(value, list) and len(value) > 0
            and all(isinstance(row, str) for row in value)
            and len(set(len(row) for row in value)) == 1 and len(value[0]) > 0)


def is_animation(value):
    return (isinstance(value, list) and len(value) > 0
            and all(is_picture(frame) for frame in value)
            and len(set((len(f), len(f[0])) for f in value)) == 1)


def read_file(path):
    """Find PALETTE and every picture in a Python file, without running it."""
    text = open(path).read()
    lines = text.split("\n")
    palette, notes, sprites = {}, {}, []
    for node in ast.parse(text).body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)):
            continue
        name = node.targets[0].id
        try:
            value = ast.literal_eval(node.value)
        except (ValueError, SyntaxError):
            continue                       # not plain data, like a function call
        if name == "PALETTE" and isinstance(value, dict):
            palette = value
            for key in node.value.keys:
                notes[key.value] = comment_on(lines[key.lineno - 1]).lstrip("# ")
        elif is_picture(value) or is_animation(value):
            animated = not is_picture(value)
            sprites.append({
                "name": name,
                "frames": [list(f) for f in (value if animated else [value])],
                "animated": animated,
                "comment": comment_on(lines[node.lineno - 1]),
                "start": node.lineno, "end": node.end_lineno,
                "changed": False,
            })
    return palette, notes, sprites


def palette_lines(name):
    """The lines of a palette in palettes.py, comments and all."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "palettes.py")
    source = open(here).read()
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and node.targets[0].id == name:
            return "".join(source.splitlines(True)[node.lineno:node.end_lineno - 1])
    import palettes
    sys.exit("palettes.py has no palette called %s. Try one of: %s"
             % (name, " ".join(palettes.ALL)))


def make_new_file(path):
    if START_PALETTE:
        letters = palette_lines(START_PALETTE)
    else:
        letters = "".join('    "%s": "%s",\n' % (k, "#%02x%02x%02x" % COLORS[v])
                          for k, v in SPRITE_COLORS.items())
    blank = "".join('    "%s",\n' % ("." * 16) for i in range(16))
    open(path, "w").write(NEW_FILE % (os.path.basename(path), letters, blank))


# ------------------------------------------------------------------ WRITING THE FILE
def sprite_text(sprite):
    head = "%s = [%s" % (sprite["name"], ("    " + sprite["comment"]) if sprite["comment"] else "")
    if sprite["animated"]:
        body = "".join("    [\n" + "".join('        "%s",\n' % row for row in frame) + "    ],\n"
                       for frame in sprite["frames"])
    else:
        body = "".join('    "%s",\n' % row for row in sprite["frames"][0])
    return head + "\n" + body + "]"


def save():
    global backed_up
    if not backed_up:
        shutil.copy(PATH, PATH + ".bak")      # keep the original, just in case
        backed_up = True
    text = open(PATH).read()
    lines = text.split("\n")
    # find where each picture is in the file *now*, in case it was edited meanwhile
    where = {s["name"]: (s["start"], s["end"]) for s in read_file(PATH)[2]}
    changed = [s for s in sprites if s["changed"] and s["name"] in where]
    for sprite in sorted(changed, key=lambda s: -where[s["name"]][0]):   # bottom first
        start, end = where[sprite["name"]]
        lines[start - 1:end] = sprite_text(sprite).split("\n")
    for sprite in sprites:
        if sprite["changed"] and sprite["name"] not in where:          # brand new
            while lines and lines[-1] == "":
                lines.pop()
            lines += ["", ""] + sprite_text(sprite).split("\n") + [""]
    open(PATH, "w").write("\n".join(lines))
    for sprite in sprites:
        sprite["changed"] = False
    say("saved " + PATH)


# ------------------------------------------------------------------ COLORS
def rgb(color):
    if isinstance(color, (tuple, list)):
        return tuple(color[:3])
    if color in COLORS:
        return COLORS[color]
    color = color.lstrip("#")
    if len(color) == 3:
        color = "".join(c * 2 for c in color)
    return (int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16))


# ------------------------------------------------------------------ EDITING
def picture():
    return current["frames"][frame]


def remember():
    """Save a copy for undo."""
    undo_stack.append((current, [list(f) for f in current["frames"]], frame))
    del undo_stack[:-100]


def undo():
    global current, frame
    if undo_stack:
        sprite, frames, old_frame = undo_stack.pop()
        sprite["frames"] = frames
        sprite["changed"] = True
        current, frame = sprite, min(old_frame, len(frames) - 1)


def set_pixel(col, row, letter):
    rows = picture()
    if rows[row][col] != letter:
        rows[row] = rows[row][:col] + letter + rows[row][col + 1:]
        current["changed"] = True


def fill(col, row, letter):
    """Paint-bucket: change every touching pixel of the same color."""
    rows = picture()
    old = rows[row][col]
    if old == letter:
        return
    todo = [(col, row)]
    while todo:
        c, r = todo.pop()
        if 0 <= r < len(rows) and 0 <= c < len(rows[0]) and rows[r][c] == old:
            set_pixel(c, r, letter)
            todo += [(c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)]


def resize(dw, dh):
    width, height = len(picture()[0]), len(picture())
    if width + dw < 1 or height + dh < 1 or width + dw > 64 or height + dh > 64:
        return
    remember()
    for f in current["frames"]:
        for i in range(len(f)):
            f[i] = (f[i] + "." * dw) if dw >= 0 else f[i][:dw]
        if dh > 0:
            f += ["." * (width + dw)] * dh
        elif dh < 0:
            del f[dh:]
    current["changed"] = True


def make_animation_note():
    if not current["animated"]:
        current["animated"] = True
        say("%s is an animation now: games use %s[frame]" % (current["name"], current["name"]))


message, message_time = "", -10


def layout():
    """Where the grid goes, and how big its squares are, for the current picture."""
    width, height = len(picture()[0]), len(picture())
    cell = max(2, min(GRID_W // width, GRID_H // height, 16))
    gx = GRID_X + (GRID_W - cell * width) // 2
    gy = GRID_Y + (GRID_H - cell * height) // 2
    return width, height, cell, gx, gy


def say(words):
    global message, message_time
    message, message_time = words, w.time


# ------------------------------------------------------------------ START UP
if not os.path.exists(PATH):
    make_new_file(PATH)
    print("made a new file:", PATH)
palette, notes, sprites = read_file(PATH)
if not sprites:
    sys.exit("No pictures found in %s. A picture is a list of strings, all the same length."
             % PATH)
colors = dict(SPRITE_COLORS)
colors.update(palette)
for s in sprites:                                 # letters with no color show up pink
    for f in s["frames"]:
        for row in f:
            for letter in row:
                if letter not in colors and letter != ".":
                    colors[letter] = "#ff00ff"
letters = list(palette) or list(SPRITE_COLORS)

w = Window(480, 300, title="Sprite editor - " + PATH, scale=2, smooth=False)
current, frame = sprites[0], 0
paint = letters[0]
undo_stack = []
onion = False
fill_tool = False
picking = False
preview_speed = 6                 # frames per second for the flipbook preview
naming = None                     # the name being typed for a new picture
backed_up = False
GRID_X, GRID_Y, GRID_W, GRID_H = 108, 16, 232, 224
list_top = 0                      # first name shown in the picture list

while w.frame():
    width, height, cell, gx, gy = layout()

    # ---------------------------------------------------------- typing a new name
    if naming is not None:
        naming += "".join(ch for ch in w.typed.upper() if ch.isalnum() or ch == "_")
        if w.key_pressed("backspace"):
            naming = naming[:-1]
        if w.key_pressed("escape"):
            naming = None
        elif w.key_pressed("return") and naming:
            if not naming.isidentifier() or any(s["name"] == naming for s in sprites):
                say("can't use that name")
            else:
                sprites.append({"name": naming, "frames": [["." * 16] * 16], "animated": False,
                                "comment": "", "start": None, "end": None, "changed": True})
                current, frame = sprites[-1], 0
                say("made " + naming)
            naming = None
    else:
        # ------------------------------------------------------ keys
        shift = w.key_down("shift")
        if shift:
            if w.key_pressed("right"): resize(1, 0)
            if w.key_pressed("left"): resize(-1, 0)
            if w.key_pressed("down"): resize(0, 1)
            if w.key_pressed("up"): resize(0, -1)
        else:
            if w.key_pressed("down") or w.key_pressed("up"):
                i = sprites.index(current) + (1 if w.key_pressed("down") else -1)
                current, frame = sprites[i % len(sprites)], 0
            if w.key_pressed("right"):
                frame = (frame + 1) % len(current["frames"])
            if w.key_pressed("left"):
                frame = (frame - 1) % len(current["frames"])
        if w.key_pressed("n"):
            remember()
            current["frames"].insert(frame + 1, list(picture()))
            frame += 1
            current["changed"] = True
            make_animation_note()
        if w.key_pressed("backspace") and len(current["frames"]) > 1:
            remember()
            del current["frames"][frame]
            frame = min(frame, len(current["frames"]) - 1)
            current["changed"] = True
        if w.key_pressed("o"):
            onion = not onion
        if w.key_pressed("f"):
            fill_tool = not fill_tool
        if w.key_pressed("i"):
            picking = True
        if w.key_pressed("h"):
            remember()
            current["frames"][frame] = [row[::-1] for row in picture()]
            current["changed"] = True
        if w.key_pressed("c"):
            remember()
            current["frames"][frame] = ["." * width] * height
            current["changed"] = True
        if w.key_pressed("z"):
            undo()
        if w.key_pressed(","):
            preview_speed = max(1, preview_speed - 1)
        if w.key_pressed("."):
            preview_speed = min(30, preview_speed + 1)
        if w.key_pressed("a"):
            naming = ""
        if w.key_pressed("s"):
            save()

    # keep the chosen picture visible in the list (27 names fit)
    index = sprites.index(current)
    list_top = min(max(list_top, index - 26), index)

    # ---------------------------------------------------------- mouse
    width, height, cell, gx, gy = layout()          # the keys may have changed the picture
    mx, my = w.mouse_x, w.mouse_y
    col, row = int((mx - gx) // cell), int((my - gy) // cell)
    in_grid = mx >= gx and my >= gy and col < width and row < height
    if in_grid:
        if w.mouse_pressed() or w.mouse_pressed("right"):
            if picking:
                if picture()[row][col] != ".":
                    paint = picture()[row][col]
                picking = False
            else:
                remember()
                if fill_tool:
                    fill(col, row, paint if w.mouse_pressed() else ".")
        if not picking and not fill_tool:
            if w.mouse_down():
                set_pixel(col, row, paint)
            elif w.mouse_down("right"):
                set_pixel(col, row, ".")
    if w.mouse_pressed():
        for i, s in enumerate(sprites[list_top:list_top + 27]):   # picture list
            if 4 <= mx < 100 and 16 + i * 10 <= my < 26 + i * 10:
                current, frame = s, 0
        for i, letter in enumerate(letters):                # palette
            px, py = 352 + (i % 6) * 21, 16 + (i // 6) * 15
            if px <= mx < px + 19 and py <= my < py + 13:
                paint = letter
        for i in range(len(current["frames"])):             # frame strip
            fx = 108 + i * 34
            if fx <= mx < fx + 32 and 250 <= my < 282:
                frame = i

    # ---------------------------------------------------------- drawing
    width, height, cell, gx, gy = layout()          # so might the mouse
    in_grid = in_grid and col < width and row < height
    w.clear("#3a3852")
    w.text(4, 3, PATH, "#a7a5bd", 7)
    for i, s in enumerate(sprites[list_top:list_top + 27]):
        y = 16 + i * 10
        if s is current:
            w.rect(2, y - 1, 100, 10, "#3b3760")
        label = s["name"] + (" *" if s["changed"] else "")
        w.text(6, y, label, "white" if s is current else "#a7a5bd", 7)

    # the grid, with a checkerboard where it's see-through
    rows = picture()
    before = current["frames"][frame - 1] if onion and len(current["frames"]) > 1 else None
    for r in range(height):
        for c in range(width):
            x, y = gx + c * cell, gy + r * cell
            letter = rows[r][c]
            if letter == ".":
                w.rect(x, y, cell, cell, "#b4b2c8" if (r + c) % 2 else "#9c9ab4")
                if before and before[r][c] != ".":
                    w.rect(x, y, cell, cell, rgb(colors[before[r][c]]) + (90,))
            else:
                w.rect(x, y, cell, cell, colors[letter])
    w.rect(gx - 1, gy - 1, cell * width + 2, cell * height + 2, "#5f5c78", thickness=1)
    if in_grid:
        w.rect(gx + col * cell, gy + row * cell, cell, cell, "white", thickness=1)

    # the palette
    w.text(352, 3, "colors", "#a7a5bd", 7)
    for i, letter in enumerate(letters):
        px, py = 352 + (i % 6) * 21, 16 + (i // 6) * 15
        w.rect(px, py, 19, 13, colors[letter])
        w.text(px + 1, py + 1, letter, "black" if sum(rgb(colors[letter])) > 380 else "white", 6)
        if letter == paint:
            w.rect(px - 2, py - 2, 23, 17, "white", thickness=1)
    py = 16 + ((len(letters) + 5) // 6) * 15 + 2
    w.text(352, py, '"%s" %s' % (paint, notes.get(paint, "")), "white", 6)
    tool = "pick a color" if picking else ("fill" if fill_tool else "pencil")
    w.text(352, py + 10, "tool: " + tool + ("   onion" if onion else ""), "#a7a5bd", 6)

    # the flipbook preview
    py += 26
    w.text(352, py, "preview  %d fps" % preview_speed, "#a7a5bd", 7)
    frames = current["frames"]
    shown = frames[int(w.time * preview_speed) % len(frames)]
    size = max(1, min(120 // width, 70 // height, 4))
    w.rect(352, py + 11, 124, 76, "#7ec4f0")
    w.sprite(352 + (124 - width * size) // 2, py + 11 + (76 - height * size) // 2,
             shown, colors, size=size)

    # the frame strip
    for i, f in enumerate(frames):
        fx = 108 + i * 34
        if fx > 440:
            break
        w.rect(fx, 250, 32, 32, "#a8a6be")
        s = max(1, min(30 // width, 30 // height))
        w.sprite(fx + (32 - width * s) // 2, 250 + (32 - height * s) // 2, f, colors, size=s)
        w.rect(fx, 250, 32, 32, "white" if i == frame else "#5f5c78", thickness=1)
    w.text(108, 240, "frame %d of %d   (%d x %d)" % (frame + 1, len(frames), width, height),
           "#a7a5bd", 6)

    # help, or the name being typed, or a message
    if naming is not None:
        w.rect(0, 286, 480, 14, "#3b3760")
        w.text(4, 288, "name for the new picture: " + naming + "_   (return / escape)", "yellow", 7)
    elif w.time - message_time < 4:
        w.text(4, 288, message, "yellow", 7)
    else:
        w.text(4, 288, "arrows: picture/frame   N new frame   O onion   F fill   I pick   "
                       "Z undo   S save", "#a7a5bd", 6)

if any(s["changed"] for s in sprites):
    save()
    print("saved your changes to", PATH)

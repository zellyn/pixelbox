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
    P  try the palettes from palettes.py: return keeps one, escape goes back
    shift + arrows   make the picture wider, narrower, taller, shorter
    S  save              (closing the window saves too)
    ?  show all of this in the editor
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
    return read_text(open(path).read())


def read_text(text):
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


def other_palettes():
    """Every palette in palettes.py, as (name, colors, notes), read without running it."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "palettes.py")
    if not os.path.exists(here):
        return []
    source = open(here).read()
    lines = source.split("\n")
    found = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict):
            try:
                value = ast.literal_eval(node.value)
            except ValueError:
                continue                   # ALL = {"PICO8": PICO8, ...} isn't plain data
            names = {key.value: comment_on(lines[key.lineno - 1]).lstrip("# ")
                     for key in node.value.keys}
            found.append((node.targets[0].id, value, names))
    return found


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


def palette_text():
    rows = ""
    for letter, color in palette.items():
        note = notes.get(letter, "")
        rows += '    "%s": %s,%s\n' % (letter, ('"%s"' % color) if isinstance(color, str)
                                     else repr(color), ("   # " + note) if note else "")
    return "PALETTE = {\n" + rows + "}"


def with_new_palette(text):
    """The file's text, with its PALETTE replaced (or added before the first picture)."""
    lines = text.split("\n")
    for node in ast.parse(text).body:
        if (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "PALETTE"):
            lines[node.lineno - 1:node.end_lineno] = palette_text().split("\n")
            return "\n".join(lines)
    first = min(s["start"] for s in read_text(text)[2])
    lines[first - 1:first - 1] = palette_text().split("\n") + ["", ""]
    return "\n".join(lines)


def save():
    global backed_up, palette_changed
    if not backed_up:
        shutil.copy(PATH, PATH + ".bak")      # keep the original, just in case
        backed_up = True
    text = open(PATH).read()
    if palette_changed:
        text = with_new_palette(text)
        palette_changed = False
    lines = text.split("\n")
    # find where each picture is in the file *now*, in case it was edited meanwhile
    where = {s["name"]: (s["start"], s["end"]) for s in read_text(text)[2]}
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


def closest(color, choices):
    """The letter in choices (a palette) whose color looks most like color."""
    r, g, b = rgb(color)
    def difference(letter):
        r2, g2, b2 = rgb(choices[letter])
        redness = (r + r2) / 2                 # eyes see some differences more than others
        return ((2 + redness / 256) * (r - r2) ** 2 + 4 * (g - g2) ** 2
                + (2 + (255 - redness) / 256) * (b - b2) ** 2)
    return min(choices, key=difference)


def translation(new_palette):
    """For each letter in our palette, the closest-looking letter in new_palette."""
    return {letter: closest(color, new_palette) for letter, color in palette.items()}


def use_palette(new_palette, new_notes):
    """Make new_palette the colors we paint with (the pictures don't change)."""
    global palette, notes, colors, letters, paint
    palette, notes = dict(new_palette), dict(new_notes)
    colors = dict(SPRITE_COLORS)
    colors.update(palette)
    for s in sprites:                             # letters with no color show up pink
        for f in s["frames"]:
            for row in f:
                for letter in row:
                    if letter not in colors and letter != ".":
                        colors[letter] = "#ff00ff"
    letters = list(palette) or list(SPRITE_COLORS)
    if paint not in letters:
        paint = letters[0]


def keep_palette(name, new_palette, new_notes):
    """Switch to new_palette for real: every picture gets the closest-looking letters."""
    global palette_changed, paint
    change = translation(new_palette)
    undo_stack.append(("palette", palette, notes,
                       [(s, [list(f) for f in s["frames"]]) for s in sprites], current, frame))
    for s in sprites:
        s["frames"] = [["".join(change.get(ch, ch) for ch in row) for row in f]
                       for f in s["frames"]]
        s["changed"] = True
    paint = change.get(paint, paint)
    use_palette(new_palette, new_notes)
    palette_changed = True
    merged = len(change) - len(set(change.values()))
    say("now using %s%s.  Z undoes it" % (
        name, " (%d of your colors had to share)" % merged if merged else ""))


# ------------------------------------------------------------------ EDITING
def picture():
    return current["frames"][frame]


def remember():
    """Save a copy for undo."""
    undo_stack.append((current, [list(f) for f in current["frames"]], frame))
    del undo_stack[:-100]


def undo():
    global current, frame, palette_changed
    if undo_stack and undo_stack[-1][0] == "palette":     # undo a palette switch
        tag, old_palette, old_notes, saved, current, frame = undo_stack.pop()
        for sprite, frames in saved:
            sprite["frames"] = frames
            sprite["changed"] = True
        use_palette(old_palette, old_notes)
        palette_changed = True
        say("back to the old colors")
    elif undo_stack:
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


HELP = [
    ("PAINTING", [
        ("left mouse", "paint"),
        ("right mouse", "erase"),
        ("click a color", "choose it"),
        ("F", "fill tool on / off"),
        ("I", "pick a color from the picture"),
        ("H", "flip this frame left-right"),
        ("C", "clear this frame"),
        ("Z", "undo"),
    ]),
    ("PICTURES", [
        ("up / down", "choose a picture"),
        ("A", "add a new picture"),
        ("shift + arrows", "wider, narrower, taller, shorter"),
        ("P", "try other palettes"),
        ("S", "save (closing saves too)"),
    ]),
    ("ANIMATION", [
        ("left / right", "choose a frame"),
        ("N", "new frame (a copy of this one)"),
        ("backspace", "delete this frame"),
        ("O", "onion skin: see the frame before"),
        (", and .", "slower / faster preview"),
    ]),
]


def draw_help():
    w.clear("#2a2840")
    w.text(16, 10, "How to use the sprite editor", "yellow", 10)
    x, y = 16, 32
    for title, keys in HELP:
        if y + 14 + len(keys) * 11 > 270:          # no room: start the next column
            x, y = 250, 32
        w.text(x, y, title, "#a7a5bd", 7)
        y += 12
        for key, what in keys:
            w.text(x, y, key, "white", 7)
            w.text(x + 80, y, what, "#d8d6ea", 7)
            y += 11
        y += 8
    w.text(16, 280, "Pictures are saved as letters in %s. Press any key to go back." % PATH,
           "#a7a5bd", 7)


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
paint = None
use_palette(palette, notes)
choices = [None] + other_palettes()     # choices[1:] are the palettes P lets you try
trying = None                     # the number of the palette being tried out, or None
palette_changed = False

w = Window(480, 300, title="Sprite editor - " + PATH, scale=2, smooth=False)
current, frame = sprites[0], 0
undo_stack = []
onion = False
fill_tool = False
picking = False
preview_speed = 6                 # frames per second for the flipbook preview
naming = None                     # the name being typed for a new picture
helping = False                   # showing the help screen (press ?)
backed_up = False
GRID_X, GRID_Y, GRID_W, GRID_H = 108, 16, 232, 224
list_top = 0                      # first name shown in the picture list

while w.frame():
    width, height, cell, gx, gy = layout()

    # ---------------------------------------------------------- the help screen
    if helping or (naming is None and "?" in w.typed):
        closing = helping and (w.typed or w.mouse_pressed() or w.key_pressed("escape")
                               or any(w.key_pressed(k) for k in
                                      ("return", "space", "left", "right", "up", "down")))
        helping = not closing
        if helping:
            draw_help()
        continue                  # the key that closes help doesn't also do something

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
        # ------------------------------------------------------ trying palettes
        if w.key_pressed("p"):
            if len(choices) < 2:
                say("palettes.py needs to be in the same folder to try other palettes")
            else:
                trying = (trying or 0) + 1
                if trying == len(choices):           # tried them all: back to our own
                    trying = None
                    say("back to this file's colors")
        if trying is not None and w.key_pressed("escape"):
            trying = None
        if trying is not None and w.key_pressed("return"):
            keep_palette(*choices[trying])
            trying = None
        # ------------------------------------------------------ keys
        shift = w.key_down("shift") and trying is None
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
        if trying is not None:
            pass                                     # no painting while trying palettes
        elif w.key_pressed("n"):
            remember()
            current["frames"].insert(frame + 1, list(picture()))
            frame += 1
            current["changed"] = True
            make_animation_note()
        if trying is None and w.key_pressed("backspace") and len(current["frames"]) > 1:
            remember()
            del current["frames"][frame]
            frame = min(frame, len(current["frames"]) - 1)
            current["changed"] = True
        if trying is None and w.key_pressed("o"):
            onion = not onion
        if trying is None and w.key_pressed("f"):
            fill_tool = not fill_tool
        if trying is None and w.key_pressed("i"):
            picking = True
        if trying is None and w.key_pressed("h"):
            remember()
            current["frames"][frame] = [row[::-1] for row in picture()]
            current["changed"] = True
        if trying is None and w.key_pressed("c"):
            remember()
            current["frames"][frame] = ["." * width] * height
            current["changed"] = True
        if trying is None and w.key_pressed("z"):
            undo()
        if trying is None and w.key_pressed(","):
            preview_speed = max(1, preview_speed - 1)
        if trying is None and w.key_pressed("."):
            preview_speed = min(30, preview_speed + 1)
        if trying is None and w.key_pressed("a"):
            naming = ""
        if trying is None and w.key_pressed("s"):
            save()

    # keep the chosen picture visible in the list (27 names fit)
    index = sprites.index(current)
    list_top = min(max(list_top, index - 26), index)

    # ---------------------------------------------------------- mouse
    width, height, cell, gx, gy = layout()          # the keys may have changed the picture
    mx, my = w.mouse_x, w.mouse_y
    col, row = int((mx - gx) // cell), int((my - gy) // cell)
    in_grid = mx >= gx and my >= gy and col < width and row < height
    if in_grid and trying is None:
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
            if px <= mx < px + 19 and py <= my < py + 13 and trying is None:
                paint = letter
        for i in range(len(current["frames"])):             # frame strip
            fx = 108 + i * 34
            if fx <= mx < fx + 32 and 250 <= my < 282:
                frame = i

    # ---------------------------------------------------------- drawing
    width, height, cell, gx, gy = layout()          # so might the mouse
    in_grid = in_grid and col < width and row < height
    if trying:                  # show every letter in the color it would become
        name, tried, tried_notes = choices[trying]
        change = translation(tried)
        show = dict(colors)
        show.update({letter: tried[new] for letter, new in change.items()})
        show_letters, show_colors, show_notes = list(tried), tried, tried_notes
    else:
        show, show_letters, show_colors, show_notes = colors, letters, colors, notes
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
                    w.rect(x, y, cell, cell, rgb(show[before[r][c]]) + (90,))
            else:
                w.rect(x, y, cell, cell, show[letter])
    w.rect(gx - 1, gy - 1, cell * width + 2, cell * height + 2, "#5f5c78", thickness=1)
    if in_grid:
        w.rect(gx + col * cell, gy + row * cell, cell, cell, "white", thickness=1)

    # the palette
    w.text(352, 3, choices[trying][0] if trying else "colors",
           "yellow" if trying else "#a7a5bd", 7)
    for i, letter in enumerate(show_letters):
        px, py = 352 + (i % 6) * 21, 16 + (i // 6) * 15
        w.rect(px, py, 19, 13, show_colors[letter])
        w.text(px + 1, py + 1, letter,
               "black" if sum(rgb(show_colors[letter])) > 380 else "white", 6)
        if letter == paint and not trying:
            w.rect(px - 2, py - 2, 23, 17, "white", thickness=1)
    py = 16 + ((len(show_letters) + 5) // 6) * 15 + 2
    if trying:
        w.text(352, py, "%d colors" % len(show_letters), "white", 6)
    else:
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
             shown, show, size=size)

    # the frame strip
    for i, f in enumerate(frames):
        fx = 108 + i * 34
        if fx > 440:
            break
        w.rect(fx, 250, 32, 32, "#a8a6be")
        s = max(1, min(30 // width, 30 // height))
        w.sprite(fx + (32 - width * s) // 2, 250 + (32 - height * s) // 2, f, show, size=s)
        w.rect(fx, 250, 32, 32, "white" if i == frame else "#5f5c78", thickness=1)
    w.text(108, 240, "frame %d of %d   (%d x %d)" % (frame + 1, len(frames), width, height),
           "#a7a5bd", 6)

    # help, or the name being typed, or a message
    if trying:
        w.rect(0, 286, 480, 14, "#3b3760")
        w.text(4, 288, "trying %s (%d of %d):  P next   return keeps it   escape goes back"
               % (choices[trying][0], trying, len(choices) - 1), "yellow", 7)
    elif naming is not None:
        w.rect(0, 286, 480, 14, "#3b3760")
        w.text(4, 288, "name for the new picture: " + naming + "_   (return / escape)", "yellow", 7)
    elif w.time - message_time < 4:
        w.text(4, 288, message, "yellow", 7)
    else:
        w.text(4, 288, "arrows: picture/frame   N new frame   O onion   F fill   I pick   "
                       "P palettes   Z undo   S save   ? help", "#a7a5bd", 6)

if any(s["changed"] for s in sprites) or palette_changed:
    save()
    print("saved your changes to", PATH)

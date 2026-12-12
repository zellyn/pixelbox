"""
musicedit.py - a music tracker for songs written as text, made with pixelbox.

    python3 musicedit.py platformer_music.py    edit the songs in Pip's Big Day
    python3 musicedit.py my_music.py            a new file is made if it doesn't exist
    python3 musicedit.py                        the same as my_music.py

It finds every song in the file (a dict with "patterns", the way music.py
wants it) and shows one pattern at a time: each line (like "tune", "bass" or
"drums") is a column, and each row is one beat. Saving only rewrites the songs
you changed, so the rest of the file stays just how it was.

    THE BOTTOM ROW OF LETTERS IS A PIANO
        z s x d c v g b h n j m ,     c c# d d# e f f# g g# a a# b c
        shift + up / down             the piano plays higher or lower
        .  keep the note going        -  quiet       backspace  erase
        k s h in a drums column       kick, snare, hi-hat

    space        play the song (again to stop)    return   loop this pattern
    arrows       move around                      I        choose the instrument
    [ and ]      the pattern before / after       < and >  slower / faster
    L            a bar longer   (shift+L: shorter)
    O            add this pattern to the order    (shift+O: take the last one off)
    P            new pattern (a copy of this one)
    A            new line       (shift+backspace: delete this line)
    W            new song
    shift+Z      undo           shift+S  save     (closing the window saves too)
    ?            show all of this in the editor
"""
import ast
import copy
import os
import shutil
import sys

from pixelbox import Window
import music

PATH = sys.argv[1] if len(sys.argv) > 1 else "my_music.py"
BAR = 4                                       # beats in a bar: every 4th row is marked

PIANO = {"z": 0, "s": 1, "x": 2, "d": 3, "c": 4, "v": 5, "g": 6, "b": 7, "h": 8,
         "n": 9, "j": 10, "m": 11, ",": 12}
NOTE_NAMES = ["c", "c#", "d", "d#", "e", "f", "f#", "g", "g#", "a", "a#", "b"]
ALL_INSTRUMENTS = list(music.INSTRUMENTS) + list(music.MIDI_INSTRUMENTS)
SILLY = {"helicopter", "applause", "bird", "telephone", "seashore", "gunshot", "goblins",
         "orchestra hit", "breath noise", "guitar fret noise", "bottle", "rain", "sci-fi",
         "reverse cymbal"}

NEW_FILE = '''"""
%s - songs made with musicedit.py, played with music.py:

    import music
    from %s import MY_SONG
    music.play(MY_SONG, loop=True)

Each word is one beat. Notes are c d e f g a b, with an octave number (c5 is higher
than c3). "." keeps the note going, "-" is quiet, and k s h are drums.
"""

MY_SONG = {
    "tempo": 240,
    "instruments": {"tune": "square", "bass": "triangle"},
    "patterns": {
        "a": {
            "tune":  "c e g e | - - - - | - - - - | - - - - ",
            "bass":  "c3 . . . | - - - - | - - - - | - - - - ",
            "drums": "k h s h | - - - - | - - - - | - - - - ",
        },
    },
    "order": ["a"],
}
'''


# ------------------------------------------------------------------ READING THE FILE
def words(text):
    return [word for word in text.split() if word != "|"]


def is_song(value):
    return (isinstance(value, dict) and isinstance(value.get("patterns"), dict)
            and len(value["patterns"]) > 0
            and all(isinstance(p, dict) and p and all(isinstance(t, str) for t in p.values())
                    for p in value["patterns"].values()))


def editable(value):
    """A song from the file, as lists of words that are easy to change."""
    song = dict(value)
    song["tempo"] = value.get("tempo", 200)
    song["instruments"] = dict(value.get("instruments", {}))
    song["patterns"] = {}
    for name, lines in value["patterns"].items():
        lines = {line: words(text) for line, text in lines.items()}
        length = max(len(ws) for ws in lines.values())     # shorter lines get rests
        for ws in lines.values():
            ws += ["-"] * (length - len(ws))
        song["patterns"][name] = lines
    song["order"] = list(value.get("order", list(value["patterns"])))
    return song


def read_text(text):
    """Find every song in a Python file, without running it."""
    songs = []
    for node in ast.parse(text).body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)):
            continue
        try:
            value = ast.literal_eval(node.value)
        except (ValueError, SyntaxError):
            continue
        if is_song(value):
            songs.append({"name": node.targets[0].id, "song": editable(value),
                          "start": node.lineno, "end": node.end_lineno, "changed": False})
    return songs


# ------------------------------------------------------------------ WRITING THE FILE
def line_text(ws, indent):
    """["c", "e", "g", "e", "d", ...] -> "c e g e | d ..." split into rows of 4 bars."""
    bars = [" ".join(ws[i:i + BAR]) for i in range(0, len(ws), BAR)]
    rows = [" | ".join(bars[i:i + 4]) for i in range(0, len(bars), 4)]
    strings = ['"%s | "' % row for row in rows[:-1]] + ['"%s "' % rows[-1]]
    return ("\n" + " " * indent).join(strings)


def song_text(s):
    song = s["song"]
    out = ["%s = {" % s["name"], '    "tempo": %d,' % song["tempo"]]
    out.append('    "instruments": {%s},' % ", ".join(
        '"%s": "%s"' % pair for pair in song["instruments"].items()))
    out.append('    "patterns": {')
    for name, lines in song["patterns"].items():
        out.append('        "%s": {' % name)
        width = max(len(line) for line in lines) + 3
        for line, ws in lines.items():
            start = "            " + ('"%s":' % line).ljust(width) + " "
            out.append(start + line_text(ws, len(start)) + ",")
        out.append("        },")
    out.append("    },")
    out.append('    "order": [%s],' % ", ".join('"%s"' % name for name in song["order"]))
    for key, value in song.items():
        if key not in ("tempo", "instruments", "patterns", "order"):
            out.append("    %r: %r," % (key, value))
    out.append("}")
    return "\n".join(out)


def save():
    global backed_up
    if not backed_up:
        shutil.copy(PATH, PATH + ".bak")      # keep the original, just in case
        backed_up = True
    text = open(PATH).read()
    lines = text.split("\n")
    where = {s["name"]: (s["start"], s["end"]) for s in read_text(text)}
    changed = [s for s in songs if s["changed"] and s["name"] in where]
    for s in sorted(changed, key=lambda s: -where[s["name"]][0]):     # bottom first
        start, end = where[s["name"]]
        lines[start - 1:end] = song_text(s).split("\n")
    for s in songs:
        if s["changed"] and s["name"] not in where:                   # brand new
            while lines and lines[-1] == "":
                lines.pop()
            lines += ["", ""] + song_text(s).split("\n") + [""]
    open(PATH, "w").write("\n".join(lines))
    for s in songs:
        s["changed"] = False
    say("saved " + PATH)


# ------------------------------------------------------------------ THE SONG BEING EDITED
def song():
    return songs[current]["song"]


def pattern():
    return song()["patterns"][pattern_name]


def line_names():
    return list(pattern())


def length():
    return len(next(iter(pattern().values())))


def instrument(line):
    return song()["instruments"].get(line, "square")


def is_drum_line(line):
    """A line named drums, or one with nothing but drums in it."""
    played = [w_ for w_ in pattern()[line] if w_ not in (".", "-")]
    return line.lower().startswith("drum") or (played and all(w_ in music.DRUMS for w_ in played))


def for_music(only_pattern=None):
    """The song as music.py wants it: strings of words."""
    s = song()
    names = [only_pattern] if only_pattern else list(s["patterns"])
    return {"tempo": s["tempo"], "instruments": dict(s["instruments"]),
            "patterns": {n: {line: " ".join(ws) for line, ws in s["patterns"][n].items()}
                         for n in names},
            "order": [only_pattern] if only_pattern else list(s["order"])}


def remember():
    """Save a copy for undo."""
    undo_stack.append((current, pattern_name, copy.deepcopy(song())))
    del undo_stack[:-100]


def undo():
    global current, pattern_name
    if undo_stack:
        current, pattern_name, old = undo_stack.pop()
        songs[current]["song"] = old
        songs[current]["changed"] = True
        if pattern_name not in old["patterns"]:
            pattern_name = list(old["patterns"])[0]


def changed():
    songs[current]["changed"] = True


def put(word):
    """Write a word in the cursor's cell, then move down, like typing."""
    global row
    remember()
    pattern()[line_names()[col]][row] = word
    changed()
    row = min(row + 1, length() - 1)


def note_word(semitone):
    octave_, semitone = octave + semitone // 12, semitone % 12
    return NOTE_NAMES[semitone] + ("" if octave_ == 4 else str(octave_))


def hear(word, line):
    """A quick beep so you hear the note you typed."""
    if playing_mode or word in (".", "-"):
        return
    if word == "k":
        w.tone((150, 50), 0.12, volume=0.4, shape="sine")
    elif word == "s":
        w.tone(200, 0.1, volume=0.2, shape="noise")
    elif word == "h":
        w.tone(8000, 0.03, volume=0.1, shape="noise")
    else:
        shape = instrument(line) if instrument(line) in ("square", "triangle", "sine") else "triangle"
        w.tone(music._frequency(word, ""), 0.18, volume=0.25, shape=shape)


def play(mode):
    global playing_mode, play_started, play_pattern, play_tempo, play_order
    if mode == "pattern":
        music.play(for_music(pattern_name), loop=True)
    else:
        music.play(for_music())
    playing_mode, play_started = mode, None
    play_pattern, play_tempo, play_order = pattern_name, song()["tempo"], list(song()["order"])


def stop():
    global playing_mode
    music.stop()
    playing_mode = None


def playhead():
    """(pattern name, row, order position) being played right now, or None."""
    global play_started, playing_mode
    if not playing_mode:
        return None
    if play_started is None:
        if not music.playing():
            return None
        play_started = w.time                   # it takes a moment for music to start
    beat = int((w.time - play_started) * play_tempo / 60)
    patterns = song()["patterns"]
    if playing_mode == "pattern":
        if play_pattern not in patterns:
            return None
        n = len(next(iter(patterns[play_pattern].values())))
        return play_pattern, beat % n, None
    for i, name in enumerate(play_order):
        if name not in patterns:
            return None
        n = len(next(iter(patterns[name].values())))
        if beat < n:
            return name, beat, i
        beat -= n
    if not music.playing():
        playing_mode = None
    return None


def say(words_):
    global message, message_time
    message, message_time = words_, w.time


# ------------------------------------------------------------------ SCREENS
HELP = [
    ("NOTES", [
        ("z s x d c v ...", "a piano: c c# d d# e f f# g g# a a# b"),
        ("shift + up/down", "the piano plays higher / lower"),
        (".", "keep the note going"),
        ("-", "quiet"),
        ("backspace", "erase"),
        ("k  s  h", "kick, snare, hi-hat (in a drums column)"),
    ]),
    ("PLAYING", [
        ("space", "play the song (again to stop)"),
        ("return", "play this pattern over and over"),
        ("< and >", "slower / faster"),
    ]),
    ("THE SONG", [
        ("arrows", "move around (or click)"),
        ("I", "choose this line's instrument"),
        ("[ and ]", "the pattern before / after"),
        ("L  shift+L", "make the pattern a bar longer / shorter"),
        ("O  shift+O", "add this pattern to the order / take one off"),
        ("P", "new pattern (a copy of this one)"),
        ("A", "new line"),
        ("shift+backspace", "delete this line"),
        ("W", "new song"),
        ("shift+Z", "undo"),
        ("shift+S", "save (closing the window saves too)"),
    ]),
]


def draw_help():
    w.clear("#1e2a2a")
    w.text(16, 8, "How to use the music editor", "yellow", 10)
    y = 28
    for title, keys in HELP:
        w.text(16, y, title, "#9fb8b8", 7)
        y += 11
        for key, what in keys:
            w.text(16, y, key, "white", 7)
            w.text(116, y, what, "#d6e6e6", 7)
            y += 10
        y += 5
    w.text(16, 286, "Songs are saved as text in %s. Press any key to go back." % PATH,
           "#9fb8b8", 7)


PICK_ROWS = 34


def draw_picker():
    w.clear("#1e2a2a")
    w.text(6, 3, 'instrument for "%s":  arrows, return to choose, escape to go back'
           % line_names()[col], "yellow", 7)
    for i, name in enumerate(ALL_INSTRUMENTS):
        x, y = 6 + (i // PICK_ROWS) * 119, 15 + (i % PICK_ROWS) * 8
        if i == picking:
            w.rect(x - 2, y - 1, 118, 8, "#3f6b6b")
        color = "#ffd84a" if name in SILLY else ("#8fe3ff" if i < len(music.INSTRUMENTS)
                                                 else "white")
        w.text(x, y, name, color, 6)


def sample(name):
    """Play a little tune on an instrument, to hear what it sounds like."""
    music.play({"tempo": 400, "instruments": {"x": name},
                "patterns": {"p": {"x": "c e g c5 . ."}}})


# ------------------------------------------------------------------ START UP
if not os.path.exists(PATH):
    module = os.path.splitext(os.path.basename(PATH))[0]
    open(PATH, "w").write(NEW_FILE % (os.path.basename(PATH), module))
    print("made a new file:", PATH)
songs = read_text(open(PATH).read())
if not songs:
    sys.exit("No songs found in %s. A song is a dict with \"patterns\" (see music.py)." % PATH)

w = Window(480, 300, title="Music editor - " + PATH, scale=2, smooth=False)
current = 0
pattern_name = song()["order"][0] if song()["order"] else list(song()["patterns"])[0]
row, col, scroll = 0, 0, 0
octave = 4
undo_stack = []
naming = None                     # [what, name so far] while typing a name
picking = None                    # the instrument picker's choice, while it's open
helping = False
playing_mode = None               # "song", "pattern" or None
play_started = play_pattern = play_tempo = play_order = None
message, message_time = "", -10
backed_up = False
held = {}                         # when each arrow key went down, for repeating
GRID_X, GRID_Y, ROW_H, ROWS_SHOWN = 112, 40, 10, 21

while w.frame():
    shift = w.key_down("shift")

    # ---------------------------------------------------------- help and picker screens
    if helping or (naming is None and picking is None and "?" in w.typed):
        closing = helping and (w.typed or w.mouse_pressed() or any(
            w.key_pressed(k) for k in ("escape", "return", "space", "up", "down", "left", "right")))
        helping = not closing
        if helping:
            draw_help()
        continue
    if picking is not None:
        before = picking
        if w.key_pressed("down"): picking += 1
        if w.key_pressed("up"): picking -= 1
        if w.key_pressed("right"): picking += PICK_ROWS
        if w.key_pressed("left"): picking -= PICK_ROWS
        if w.mouse_pressed():
            c, r = int((w.mouse_x - 6) // 119), int((w.mouse_y - 15) // 8)
            if 0 <= r < PICK_ROWS and 0 <= c * PICK_ROWS + r < len(ALL_INSTRUMENTS):
                picking = c * PICK_ROWS + r
                before = None                   # a click chooses
        picking = max(0, min(len(ALL_INSTRUMENTS) - 1, picking))
        if picking != before and before is not None:
            sample(ALL_INSTRUMENTS[picking])
        if w.key_pressed("return") or before is None:
            remember()
            song()["instruments"][line_names()[col]] = ALL_INSTRUMENTS[picking]
            changed()
            say('"%s" is now a %s' % (line_names()[col], ALL_INSTRUMENTS[picking]))
            music.stop()
            picking = None
            continue
        if w.key_pressed("escape"):
            music.stop()
            picking = None
            continue
        draw_picker()
        continue

    # ---------------------------------------------------------- typing a name
    if naming is not None:
        what = naming[0]
        allowed = "".join(ch for ch in w.typed if ch.isalnum() or ch == "_")
        naming[1] += allowed.upper() if what == "song" else allowed.lower()
        if w.key_pressed("backspace"):
            naming[1] = naming[1][:-1]
        if w.key_pressed("escape"):
            naming = None
        elif w.key_pressed("return") and naming[1]:
            name = naming[1]
            taken = ([s["name"] for s in songs] if what == "song"
                     else list(song()["patterns"]) if what == "pattern" else line_names())
            if name in taken or (what == "song" and not name.isidentifier()):
                say("can't use that name")
            elif what == "line":
                remember()
                for lines in song()["patterns"].values():
                    if name not in lines:
                        lines[name] = ["-"] * len(next(iter(lines.values())))
                song()["instruments"].setdefault(name, "square")
                col = line_names().index(name)
                changed()
                say("added the line %s. Press I to choose its instrument" % name)
            elif what == "pattern":
                remember()
                song()["patterns"][name] = copy.deepcopy(pattern())
                pattern_name = name
                changed()
                say("made pattern %s (a copy). Press O to add it to the order" % name)
            else:
                value = ast.literal_eval(NEW_FILE.split("MY_SONG = ", 1)[1])
                songs.append({"name": name, "song": editable(value), "start": None,
                              "end": None, "changed": True})
                current, pattern_name, row, col = len(songs) - 1, "a", 0, 0
                say("made the song " + name)
            naming = None
    else:
        # ------------------------------------------------------ moving around
        for key in ("up", "down", "left", "right"):        # arrows repeat when held
            if w.key_pressed(key):
                held[key] = w.time
        def moving(key):
            if not w.key_down(key):
                held.pop(key, None)
                return False
            t = held.get(key)
            if t == w.time:
                return True
            if t is not None and w.time - t > 0.35:
                held[key] = w.time - 0.35 + 0.05            # repeat every 0.05 seconds
                return True
            return False
        if shift and w.key_pressed("up"):
            octave = min(8, octave + 1)
            say("the piano plays in octave %d" % octave)
        elif shift and w.key_pressed("down"):
            octave = max(1, octave - 1)
            say("the piano plays in octave %d" % octave)
        elif not shift:
            if moving("up"): row = max(0, row - 1)
            if moving("down"): row = min(length() - 1, row + 1)
            if moving("left"): col = max(0, col - 1)
            if moving("right"): col = min(len(line_names()) - 1, col + 1)

        line = line_names()[col]
        drums = is_drum_line(line)

        # ------------------------------------------------------ notes
        if not shift:
            for key, semitone in PIANO.items():
                if w.key_pressed(key):
                    if drums and key in ("s", "h"):
                        put(key)
                        hear(key, line)
                    elif not drums:
                        word = note_word(semitone)
                        put(word)
                        hear(word, line)
            if drums and w.key_pressed("k"):
                put("k")
                hear("k", line)
            if w.key_pressed("."):
                put(".")
            if w.key_pressed("-"):
                put("-")
            if w.key_pressed("backspace"):
                remember()
                pattern()[line][row] = "-"
                changed()
                row = max(0, row - 1)

        # ------------------------------------------------------ commands
        if shift and w.key_pressed("backspace"):
            if len(line_names()) > 1:
                remember()
                del pattern()[line]
                if not any(line in p for p in song()["patterns"].values()):
                    song()["instruments"].pop(line, None)
                col = min(col, len(line_names()) - 1)
                changed()
                say("deleted the line %s (shift+Z brings it back)" % line)
        if w.key_pressed("space"):
            if playing_mode:
                stop()
            else:
                play("song")
        if w.key_pressed("return"):
            play("pattern")
        if w.key_pressed("escape"):
            stop()
        if shift and w.key_pressed(","):
            remember()
            song()["tempo"] = max(40, song()["tempo"] - 10)
            changed()
        if shift and w.key_pressed("."):
            remember()
            song()["tempo"] = min(600, song()["tempo"] + 10)
            changed()
        names = list(song()["patterns"])
        if w.key_pressed("[") or w.key_pressed("]"):
            i = names.index(pattern_name) + (1 if w.key_pressed("]") else -1)
            pattern_name = names[i % len(names)]
        if w.key_pressed("l"):
            remember()
            for ws in pattern().values():
                if shift and len(ws) > BAR:
                    del ws[-BAR:]
                elif not shift:
                    ws += ["-"] * BAR
            changed()
        if w.key_pressed("o"):
            remember()
            if shift and len(song()["order"]) > 1:
                song()["order"].pop()
            elif not shift:
                song()["order"].append(pattern_name)
            changed()
        if w.key_pressed("i"):
            picking = ALL_INSTRUMENTS.index(instrument(line)) \
                if instrument(line) in ALL_INSTRUMENTS else 0
        if w.key_pressed("p"):
            naming = ["pattern", ""]
        if w.key_pressed("a"):
            naming = ["line", ""]
        if w.key_pressed("w"):
            naming = ["song", ""]
        if shift and w.key_pressed("z"):
            undo()
        if shift and w.key_pressed("s"):
            save()

    # ---------------------------------------------------------- mouse
    col = min(col, len(line_names()) - 1)
    row = min(row, length() - 1)
    cw = min(110, (474 - GRID_X - 22) // len(line_names()))
    if w.mouse_pressed():
        mx, my = w.mouse_x, w.mouse_y
        c, r = int((mx - GRID_X - 22) // cw), int((my - GRID_Y) // ROW_H) + scroll
        if mx >= GRID_X + 22 and 0 <= c < len(line_names()) and my >= GRID_Y and r < length():
            col, row = c, r
        for i, s in enumerate(songs):                       # song list
            if 4 <= mx < 104 and 14 + i * 10 <= my < 24 + i * 10:
                current, row, col = i, 0, 0
                pattern_name = list(song()["patterns"])[0]
        top = 30 + len(songs) * 10
        for i, name in enumerate(song()["patterns"]):       # pattern list
            if 4 <= mx < 104 and top + i * 10 <= my < top + 10 + i * 10:
                pattern_name = name
        x = 40
        for name in song()["order"]:                        # the order, at the bottom
            width = w.text_width(name, 7) + 8
            if x <= mx < x + width and 264 <= my < 278:
                pattern_name = name
            x += width + 3
    col = min(col, len(line_names()) - 1)
    row = min(row, length() - 1)
    scroll = min(max(scroll, row - ROWS_SHOWN + 2), max(0, row - 1))
    scroll = max(0, min(scroll, max(0, length() - ROWS_SHOWN)))

    # ---------------------------------------------------------- drawing
    now = playhead()
    w.clear("#1e2a2a")
    w.text(4, 3, PATH, "#9fb8b8", 7)
    for i, s in enumerate(songs):
        y = 14 + i * 10
        if i == current:
            w.rect(2, y - 1, 104, 10, "#2f4a4a")
        w.text(6, y, s["name"] + (" *" if s["changed"] else ""),
               "white" if i == current else "#9fb8b8", 7)
    top = 30 + len(songs) * 10
    w.text(4, top - 11, "patterns", "#9fb8b8", 7)
    for i, name in enumerate(song()["patterns"]):
        y = top + i * 10
        if name == pattern_name:
            w.rect(2, y - 1, 104, 10, "#2f4a4a")
        mark = "  <" if now and now[0] == name else ""
        w.text(6, y, name + mark, "white" if name == pattern_name else "#9fb8b8", 7)
    y = top + len(song()["patterns"]) * 10 + 8
    w.text(4, y, "tempo %d" % song()["tempo"], "#d6e6e6", 7)
    w.text(4, y + 11, "piano octave %d" % octave, "#d6e6e6", 7)
    state = {"song": "playing the song", "pattern": "looping " + str(play_pattern)}
    w.text(4, y + 22, state.get(playing_mode, "stopped"),
           "#7dffb0" if playing_mode else "#9fb8b8", 7)

    # the grid: one column per line, one row per beat
    w.text(GRID_X, 3, 'pattern "%s"   %d beats' % (pattern_name, length()), "white", 7)
    for c, line in enumerate(line_names()):
        x = GRID_X + 22 + c * cw
        w.text(x + 2, 16, line, "yellow" if c == col else "white", 7)
        label = "drums" if is_drum_line(line) and line not in song()["instruments"] \
            else instrument(line)
        w.text(x + 2, 27, label[:cw // 4], "#9fb8b8", 6)
    for i in range(ROWS_SHOWN):
        r = scroll + i
        if r >= length():
            break
        y = GRID_Y + i * ROW_H
        band = "#263636" if (r // BAR) % 2 else "#223030"
        if now and now[0] == pattern_name and now[1] == r:
            band = "#2f6f50"
        elif r == row:
            band = "#30484a"
        w.rect(GRID_X, y, 22 + cw * len(line_names()), ROW_H, band)
        w.text(GRID_X + 2, y + 1, "%3d" % (r + 1), "#d6e6e6" if r % BAR == 0 else "#5f7878", 6)
        for c, line in enumerate(line_names()):
            word = pattern()[line][r]
            x = GRID_X + 22 + c * cw
            if word == "-":
                w.text(x + 4, y + 1, "-", "#4c6464", 7)
            elif word == ".":
                w.rect(x + 6, y, 2, ROW_H, "#7f9f9f")          # the note keeps going
            else:
                w.text(x + 4, y + 1, word, "#ffb35c" if word in music.DRUMS else "white", 7)
    cy = GRID_Y + (row - scroll) * ROW_H
    w.rect(GRID_X + 22 + col * cw, cy, cw, ROW_H, "yellow", thickness=1)

    # the order
    w.text(4, 266, "order", "#9fb8b8", 7)
    x = 40
    for i, name in enumerate(song()["order"]):
        width = w.text_width(name, 7) + 8
        if x + width > 476:
            w.text(x, 266, "...", "#9fb8b8", 7)
            break
        lit = now and playing_mode == "song" and now[2] == i
        w.rect(x, 264, width, 13, "#2f6f50" if lit else
               ("#3f5a5a" if name == pattern_name else "#2a3c3c"))
        w.text(x + 4, 266, name, "white", 7)
        x += width + 3

    # help, or the name being typed, or a message
    if naming is not None:
        w.rect(0, 284, 480, 16, "#2f4a4a")
        w.text(4, 287, "name for the new %s: %s_   (return / escape)" % tuple(naming),
               "yellow", 7)
    elif w.time - message_time < 4:
        w.text(4, 287, message, "yellow", 7)
    else:
        w.text(4, 288, "z s x d c v... piano   . hold   - quiet   space play   return loop   "
                       "I instrument   ? help", "#9fb8b8", 6)

music.stop()
if any(s["changed"] for s in songs):
    save()
    print("saved your changes to", PATH)

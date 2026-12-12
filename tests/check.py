"""
Checks that everything still works. Run from the repository folder:

    /usr/bin/python3 tests/check.py --quick     a second or two, no windows: after each change
    /usr/bin/python3 tests/check.py             everything (a few minutes): before pushing

Each check runs a real program in a real (hidden) window, but with a
"robot" Window that presses keys from a script, runs as fast as it can, and
stays quiet (no beeps or speech). Each check runs in its own Python process,
because pixelbox allows one window per program.
"""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ROBOT = r'''
import sys, os
sys.path.insert(0, %(root)r)
import pixelbox

class Robot(pixelbox.Window):
    """A Window that plays by itself: fast, silent, and stops after a while."""
    keys_down = set()
    keys_pressed = set()
    def __init__(self, *a, **k):
        k["fps"] = 5000
        super().__init__(*a, **k)
    def key_down(self, name): return name in self.keys_down
    def key_pressed(self, name): return name in self.keys_pressed
    def tone(self, *a, **k): pass
    def sound(self, name): assert name in pixelbox.SOUNDS, name
    def say(self, words, voice=None, speed=None):
        assert voice is None or self._find_voice(voice), voice
        G["said"] = words
    def frame(self):
        if self.frame_count >= LIMIT:
            self.close()
            return False
        still_open = super().frame()       # reads the (real) keyboard, then...
        self.keys_pressed = set()
        script(self)                       # ...the robot decides what's pressed
        return still_open

pixelbox.Window = Robot
import music
music.play = lambda song, loop=False, volume=0.5: music._read_song(song)
music.playing = lambda: False
G = {"__name__": "__main__"}
'''


def run(name, body, timeout=120):
    """Run one check in a fresh Python. It should print a line starting with ok."""
    code = ROBOT % {"root": ROOT} + body
    env = dict(os.environ, PIXELBOX_HIDDEN="1")      # no windows popping up, no focus stealing
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True,
                            text=True, timeout=timeout, env=env)
    out = (result.stdout + result.stderr).strip()
    good = result.returncode == 0 and out.startswith("ok")
    print(("ok    " if good else "FAIL  ") + name + ("" if good else "\n" + out[-1500:]))
    return good


EXAMPLE = r'''
LIMIT = 90
def script(w):
    f = w.frame_count
    if f %% 7 == 3 and f < 60:            # press every key now and then
        w.keys_pressed = {"left", "right", "up", "down", "space", "return", "1", "2",
                          "3", "4", "5", "a", "s", "d", "f", "p", "c", "backspace"}
    w.keys_down = w.keys_pressed
    w.typed = "hi" if f == 30 else ""
    w.mouse_x, w.mouse_y = 20 + f %% 60, 20 + f %% 40
Robot.mouse_down = lambda self, b="left": b == "left" and 20 < self.frame_count < 50
Robot.mouse_pressed = lambda self, b="left": b == "left" and self.frame_count in (25, 40)
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(%(code)r, %(name)r, "exec"), G)
print("ok")
'''

DOGFIGHT = r'''
LIMIT = 3000
def script(w):
    w.keys_pressed = {"s"}               # red fires whenever it can; blue flies straight
    if G.get("planes") and G["planes"][0]["score"] >= 10 and "said" in G:
        w.close()
exec(compile(open("dogfight.py").read(), "dogfight.py", "exec"), G)
red, blue = G["planes"]
assert red["score"] == 10 and blue["score"] == 0, (red["score"], blue["score"])
assert G["said"] == "RED wins!", G.get("said")
print("ok")
'''

DOGFIGHT_STEER = r'''
LIMIT = 100
log = {}
def script(w):
    f = w.frame_count
    w.keys_pressed = {10: {"d"}, 40: {"a"}, 70: {"a"}}.get(f, set())
    if f in (39, 69, 99):
        log[f] = G["planes"][0]["turning"]
exec(compile(open("dogfight.py").read(), "dogfight.py", "exec"), G)
assert log == {39: 1, 69: 0, 99: -1}, log      # right turns, left straightens, left turns
print("ok")
'''

PLATFORMER_FINISH = r'''
LIMIT = 20000
hold = [0]
def script(w):
    w.keys_down = {"right"} | ({"space"} if hold[0] > 0 else set())
    hold[0] -= 1
    p = G.get("pip")
    if not p or G.get("won"):
        return
    assert not (p["y"] > 192), "fell in the water"
    if p["on_ground"]:                       # jump at holes and beetles
        ahead = p["x"] + p["width"] + 10
        hole = not G["solid"](ahead, p["y"] + p["height"] + 2)
        bug = any(0 < b["x"] - p["x"] < 34 and abs(b["y"] - p["y"]) < 20
                  and not b["squashed"] for b in G["beetles"])
        if hole or bug:
            w.keys_pressed = {"space"}
            w.keys_down = w.keys_down | {"space"}   # held, or the game makes it a short hop
            hold[0] = 18
    if G.get("won"):
        w.close()
def ouch():
    raise AssertionError("ouch at x=%d" % G["pip"]["x"])
G["__builtins__"] = __builtins__
src = open("platformer.py").read()
code = compile(src, "platformer.py", "exec")
class Done(Exception): pass
orig_frame = Robot.frame
def frame(self):
    if G.get("won"):
        raise Done()
    if "ouch" in G and G["ouch"] is not ouch:
        G["ouch"] = ouch
    return orig_frame(self)
Robot.frame = frame
try:
    exec(code, G)
except Done:
    pass
assert G.get("won"), "didn't reach the flag"
assert G["said"].startswith("You did it!"), G.get("said")
print("ok")
'''

PLATFORMER_RULES = r'''
LIMIT = 10
results = []
def script(w):
    if w.frame_count != 5:
        return
    p, b = G["pip"], G["beetles"][0]
    p["x"], p["y"], p["vy"] = b["x"] + 3, b["y"] - 14 + 9, 6     # falling onto a beetle
    G["move_beetles"]()
    results.append(("stomp", b["squashed"] > 0 and G["pip"]["vy"] < 0))
    G["start_level"]()
    p, b = G["pip"], G["beetles"][1]
    p["x"], p["y"], p["vy"] = b["x"] + 4, b["y"], 0                # walking into one
    G["move_beetles"]()
    results.append(("side hit restarts", G["pip"]["x"] < 60))
    G["start_level"]()
    p, c = G["pip"], G["coins"][0]
    p["x"], p["y"] = c["x"], c["y"]
    G["collect_coins"]()
    results.append(("coin", G["pip"]["coins"] == 1))
    G["start_level"]()
    p = G["pip"]
    p["x"], p["y"], p["vy"] = 600, 300, 3
    G["move_pip"]()
    results.append(("water restarts", G["pip"]["x"] < 60))
    G["start_level"]()
    high = [b for b in G["beetles"] if b["y"] < 120][0]
    G["pip"]["x"], G["pip"]["y"] = 5, 0
    xs = []
    for i in range(2000):
        G["move_beetles"]()
        xs.append(high["x"])
    results.append(("beetle stays on platform", 70 * 16 - 2 <= min(xs) and max(xs) <= 74 * 16 - 14))
exec(compile(open("platformer.py").read(), "platformer.py", "exec"), G)
bad = [name for name, good in results if not good]
assert len(results) == 5 and not bad, bad
print("ok")
'''

EDITOR = r'''
LIMIT = 40
import shutil, ast
shutil.copy("platformer_art.py", %(tmp)r)
steps = {5: "down", 7: "down", 14: "n", 16: "h", 18: "shift right", 20: "z", 22: "a", 30: "s"}
def script(w):
    f = w.frame_count
    w.keys_pressed = set(steps.get(f, "").split())
    w.keys_down = w.keys_pressed
    w.typed = "my_star" if f == 23 else ""
    if f == 24:
        w.keys_pressed = {"return"}
    w.mouse_x, w.mouse_y = 200, 100
Robot.mouse_down = lambda self, b="left": b == "left" and self.frame_count in (10, 11)
Robot.mouse_pressed = lambda self, b="left": b == "left" and self.frame_count == 10
sys.argv = ["spriteedit.py", %(tmp)r]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(open("spriteedit.py").read(), "spriteedit.py", "exec"),
         dict(G, __file__=os.path.abspath("spriteedit.py")))
before = open("platformer_art.py").read().split("\n")
after = open(%(tmp)r).read().split("\n")
ns = {}
exec(open(%(tmp)r).read(), ns)
assert len(ns["PIP_JUMP"]) == 2 and isinstance(ns["PIP_JUMP"][0], list), "new frame"
assert ns["PIP_JUMP"][0][0][0] == "k" or ns["PIP_JUMP"][0] != ns["PIP_JUMP"][1], "painted"
assert len(ns["MY_STAR"]) == 16 and len(ns["MY_STAR"][0]) == 16, "new picture"
assert ns["PIP_RUN"] == __import__("platformer_art").PIP_RUN, "other pictures untouched"
assert after[:40] == before[:40], "comments and palette untouched"
print("ok")
'''

MUSIC = r'''
LIMIT = 1
import music as m
assert abs(m._frequency("a", "") - 440) < 0.01 and abs(m._frequency("c5", "") - 523.25) < 0.01
assert abs(m._frequency("c#", "") - m._frequency("db", "")) < 0.01
events, beats = m._read_line("c . - e | k", "")
assert beats == 5 and [e[:2] for e in events] == [[0, 2], [3, 1], [4, 1]], events
assert events[2][2] == "kick", events
for bad in ["c q", "c55", "h#"]:
    try:
        m._read_song(bad)
        raise AssertionError("no error for " + bad)
    except ValueError:
        pass
assert len(m.MIDI_INSTRUMENTS) == 128 and m.MIDI_INSTRUMENTS[56] == "trumpet"
song = {"instruments": {"a": "helicopter"}, "patterns": {"p": {"a": "c d e", "b": "k s h -"}}}
assert m._uses_orchestra(m._read_song(song)[2])
player, sequence, beats = m._make_orchestra_player(song, True, 0.5)   # built, never started
assert beats == 4
m._Orchestra(player, sequence, beats, True).stop()
try:
    m._read_song({"instruments": {"a": "kazooo"}, "patterns": {"p": {"a": "c"}}})
    raise AssertionError("no error for a made-up instrument")
except ValueError:
    pass
data = m._render({"tempo": 120, "patterns": {"p": {"a": "c d", "b": "k s h -"}}})
assert abs((len(data) - 44) / 2 / m.RATE - 2.0) < 0.01, len(data)
print("ok")
'''

PALETTES = r'''
LIMIT = 3
def script(w): pass
import palettes, tempfile
for name, p in palettes.ALL.items():
    assert len(p) in (16, 32) and len(set(p.values())) == len(p), name
    assert set("kwaroygbn") <= set(p), name + " is missing a shared letter"
path = os.path.join(tempfile.mkdtemp(), "new_art.py")
sys.argv = ["spriteedit.py", path, "endesga32"]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(open("spriteedit.py").read(), "spriteedit.py", "exec"),
         dict(G, __file__=os.path.abspath("spriteedit.py")))
ns = {}
exec(open(path).read(), ns)
assert ns["PALETTE"] == palettes.ENDESGA32 and "# rust" in open(path).read()
print("ok")
'''


def quick():
    """No windows at all: every file and manual example compiles as Python 3.9,
    and the parts that don't need a window (music, palettes, art) work."""
    import ast
    good = True
    files = sorted(f for f in os.listdir(ROOT) if f.endswith(".py")) + ["tests/check.py"]
    manual = open(os.path.join(ROOT, "pixelbox-manual.html")).read()
    examples = re.findall(r'<span class="name">([^<]+\.py)</span>.*?<pre>(.*?)</pre>', manual, re.S)
    sources = [(f, open(os.path.join(ROOT, f)).read()) for f in files]
    sources += [("manual: " + n, html.unescape(c)) for n, c in examples]
    for name, source in sources:
        try:
            ast.parse(source, name, feature_version=(3, 9))
            compile(source, name, "exec")
        except SyntaxError as e:
            print("FAIL  %s: %s (line %s)" % (name, e.msg, e.lineno))
            good = False
    sys.path.insert(0, ROOT)
    import music, palettes, platformer_art as art, platformer_music
    for name, value in vars(art).items():
        if name.isupper() and isinstance(value, list):
            frames = value if isinstance(value[0], list) else [value]
            for f in frames:
                if len(set(len(row) for row in f)) != 1 or len(f[0]) != len(frames[0][0]):
                    print("FAIL  platformer_art.py: %s has rows of different lengths" % name)
                    good = False
    music._render(platformer_music.PIP_SONG)
    music._read_song(platformer_music.PIP_CHEER)
    print("ok    quick check: %d files and examples compile, art, music and palettes work"
          % len(sources) if good else "\nSOMETHING FAILED")
    sys.exit(0 if good else 1)

PALETTE_SWITCH = r'''
LIMIT = 20
import shutil, palettes
shutil.copy("platformer_art.py", %(tmp)r)
steps = {3: "p", 5: "p", 7: "return", 9: "s"}
def script(w):
    w.keys_pressed = {steps[w.frame_count]} if w.frame_count in steps else set()
sys.argv = ["spriteedit.py", %(tmp)r]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(open("spriteedit.py").read(), "spriteedit.py", "exec"),
         dict(G, __file__=os.path.abspath("spriteedit.py")))
ns = {}
exec(open(%(tmp)r).read(), ns)
assert ns["PALETTE"] == palettes.DB16, "the new palette was saved"
used = set()
for name, v in ns.items():
    if name.isupper() and isinstance(v, list):
        for f in (v if isinstance(v[0], list) else [v]):
            used |= set("".join(f))
assert used - {"."} <= set(palettes.DB16), "every picture uses the new letters"
assert "# black" in open(%(tmp)r).read(), "color names came along"
print("ok")
'''

MUSICEDIT = r'''
LIMIT = 45
import shutil
shutil.copy("platformer_music.py", %(tmp)r)
steps = {3: "z", 4: "x", 5: "c", 6: ".", 7: "-", 9: "right", 10: "right", 11: "k", 12: "s",
         14: "shift up", 15: "left", 16: "left", 17: "z", 19: "l", 21: "o", 23: "i", 24: "down",
         25: "return", 28: "p", 30: "return", 32: "a", 34: "return", 37: "shift z", 39: "shift s"}
typed = {29: "chorus", 33: "lead"}
def script(w):
    w.keys_pressed = set(steps.get(w.frame_count, "").split())
    w.keys_down = w.keys_pressed
    w.typed = typed.get(w.frame_count, "")
sys.argv = ["musicedit.py", %(tmp)r]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(open("musicedit.py").read(), "musicedit.py", "exec"), dict(G))
ns = {}
exec(open(%(tmp)r).read(), ns)
import platformer_music as pm
s = ns["PIP_SONG"]
main = s["patterns"]["main"]
assert main["tune"].startswith("c d e . | - g5 e5 c5 |"), main["tune"][:30]
assert main["drums"].startswith("k h s h | k k s h"), main["drums"][:20]
assert len(music._read_line(main["bass"], "")[0]) > 0 and music._read_line(main["tune"], "")[1] == 36
assert s["order"] == pm.PIP_SONG["order"] + ["main"]
assert s["instruments"]["tune"] == "triangle"
assert list(s["patterns"]) == ["main", "middle", "chorus"] and "lead" not in s["patterns"]["chorus"]
assert ns["PIP_CHEER"] == pm.PIP_CHEER, "other songs untouched"
assert open(%(tmp)r).read().startswith(open("platformer_music.py").read()[:200]), "docstring kept"
print("ok")
'''


def main():
    if "--quick" in sys.argv:
        quick()
    good = True
    manual = open(os.path.join(ROOT, "pixelbox-manual.html")).read()
    examples = re.findall(r'<span class="name">([^<]+\.py)</span>.*?<pre>(.*?)</pre>', manual, re.S)
    for name, code in examples:
        good &= run("manual: " + name, EXAMPLE % {"code": html.unescape(code), "name": name})
    good &= run("dogfight: steering", DOGFIGHT_STEER)
    good &= run("dogfight: red wins 10-0 and the winner is announced", DOGFIGHT)
    good &= run("platformer: rules (stomp, ouch, coins, water, patrols)", PLATFORMER_RULES)
    good &= run("platformer: a robot can finish the level", PLATFORMER_FINISH)
    tmp = os.path.join(tempfile.mkdtemp(), "art_copy.py")
    good &= run("music: notes, errors, rendering", MUSIC)
    tmp2 = os.path.join(tempfile.mkdtemp(), "art_copy.py")
    good &= run("spriteedit: try palettes, keep DB16, save", PALETTE_SWITCH % {"tmp": tmp2})
    tmp3 = os.path.join(tempfile.mkdtemp(), "music_copy.py")
    good &= run("musicedit: notes, drums, bars, order, instrument, pattern, undo, save",
                MUSICEDIT % {"tmp": tmp3})
    good &= run("palettes: shared letters, new editor file with a palette", PALETTES)
    good &= run("spriteedit: paint, frames, undo, new picture, save", EDITOR % {"tmp": tmp})
    print("\nall good" if good else "\nSOMETHING FAILED")
    sys.exit(0 if good else 1)


main()

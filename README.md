# pixelbox

**Version 1.12**: download `pixelbox_1.12.zip` (above, in the file list), unzip it, and you're ready.

![Pip's Big Day, a platformer made with pixelbox](img/platformer.png)

**Make games in Python on a Mac, with nothing to install.** pixelbox gives you a window to draw
in, the keyboard and mouse, sprites, sounds, music and a computer that talks. It's all
written in plain Python, and it works with the `python3` that's already on every Mac.

```python
from pixelbox import Window

w = Window(320, 240, title="Hello", scale=2)
while w.frame():
    w.clear("navy")
    w.circle(160, 120, 40, "yellow")
    w.text(10, 10, "Hello, world!")
```

## Written by an AI, so kids can learn to do it themselves

Every line in this repository was written by Claude, an AI, working with a parent whose
13-year-old wanted to make games on a school Mac. The school Mac has Python, but nothing can be
installed on it, and Python's built-in turtle graphics crashed on start-up. So Claude wrote a
graphics library from scratch, in about 750 lines of standard-library Python, that talks to the
Mac's own graphics code directly.

But the point of pixelbox is the opposite of "let the AI do it." It's a toolbox for kids to write
code **by hand**:

- **The library is small and forgiving.** A typo gets an error that says what to try instead.
- **The games are teaching material.** They're short, with plain names and comments that explain
  *why*, settings at the top to fiddle with, and a list of remix ideas at the bottom.
- **The manual is full of examples.** It has 24 complete programs, each with a Copy button, that
  start at "draw a circle" and end at "make a platformer."
- **Pictures and music are just text,** so the editors' work is something you can read and change
  in the code too.

An AI built the workshop, so that a kid can learn to build things without one.

## What you can make

| | |
|---|---|
| <img src="img/dogfight.png" alt="Dogfight" width="360"> | **Dogfight** (`dogfight.py`): a two-player game where each pilot has just three keys. Your plane never stops flying; tap a key to start turning and tap the other to straighten out. First to 10 wins. |
| <img src="img/spriteedit.png" alt="Sprite editor" width="360"> | **The sprite editor** (`spriteedit.py`): paint pictures and flipbook animations with the mouse. Sprites are saved as plain text, one letter per pixel, so your game can import them, and you can still read them. Press P to see your art in famous retro palettes. |
| <img src="img/musicedit.png" alt="Music editor" width="360"> | **The music editor** (`musicedit.py`): a tracker, like the ones 1990s game music was made with. The bottom row of the keyboard is a piano. You get 133 instruments, from square waves to a full orchestra (and a helicopter). |
| <img src="img/palettes.png" alt="Five palettes" width="360"> | **Famous palettes** (`palettes.py`): PICO-8, DawnBringer, Commodore 64 and more. Letters like `k` (black) and `r` (red) mean the same thing in every palette, so the same robot can be drawn five ways. |

And **Pip's Big Day** (`platformer.py`, at the top): a side-scroller with parallax hills, coyote
time, beetles to bounce on, coins, a theme song, and a cheering crowd at the flag.

## What's here

| file | what it is |
|---|---|
| `pixelbox.py` | the library: one file, standard library only |
| `pixelbox-manual.html` | the manual: open it in a browser |
| `music.py` | songs written as text: `music.play("c d e f g . . -")` |
| `palettes.py` | famous pixel-art palettes |
| `dogfight.py` | the two-player game |
| `platformer.py` | *Pip's Big Day*, with its art in `platformer_art.py` and songs in `platformer_music.py` |
| `spriteedit.py` | the sprite and flipbook editor |
| `musicedit.py` | the music tracker |
| `pixelbox_1.N.zip` | all of the above in one download, to email or for where GitHub is blocked |

## Getting started

Unzip the download (or clone this repository), open Terminal in that folder, and try:

```
python3 platformer.py
python3 dogfight.py
python3 spriteedit.py platformer_art.py
python3 musicedit.py platformer_music.py
```

Then open `pixelbox-manual.html` and start with the first example. Any program you save in
the same folder can use `from pixelbox import Window`. To check which version you have, run
`python3 pixelbox.py`: the demo shows it.

## How it works

Python comes with a module called `ctypes` that can call code that isn't written in Python.
pixelbox uses it to talk straight to macOS:
- **Drawing:** Cocoa and Core Graphics give it a window and an offscreen bitmap to draw into.
- **Sound:** `NSSound` plays the beeps and songs, and the built-in General MIDI synthesizer plays
  the orchestra.
- **Speech:** `NSSpeechSynthesizer` makes the computer talk.

There's no Tk, no pip and no compiler, just the Python that Apple ships (3.9 on current Macs).

For anyone (or any AI) changing the code: [`AGENTS.md`](AGENTS.md) explains the rules,
the tests (`tests/check.py`) and how releases are made.

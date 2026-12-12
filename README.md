# pixelbox

**Version 1.11**: download `pixelbox_1.11.zip` (above, in the file list), unzip it, and you're ready.

Simple, self-contained Python graphics for kids, on macOS. It works with the `python3`
that comes with the Mac: nothing to install, no `pip`, no Tk.

```python
from pixelbox import Window

w = Window(320, 240, title="Hello", scale=2)
while w.frame():
    w.clear("navy")
    w.circle(160, 120, 40, "yellow")
    w.text(10, 10, "Hello, world!")
```

It does windows, shapes, text, letter-based sprites (with flipping and animation),
keyboard, mouse, Mac system sounds, retro beeps and slides, and speech (`w.say("hi")`).

## What's here

| file | what it is |
|---|---|
| `pixelbox.py` | the whole library: one file, standard library only |
| `pixelbox-manual.html` | the manual: open it in a browser. 20 example programs with Copy buttons |
| `music.py` | songs written as text: `music.play("c d e f g . . -")`, with patterns, instruments, drums, and the Mac's 128-instrument orchestra |
| `palettes.py` | famous pixel-art palettes (PICO-8, DawnBringer 16/32, C64, Endesga 32) |
| `dogfight.py` | a two-player game: three keys each (A S D and J K L) |
| `platformer.py` | *Pip's Big Day*, a scrolling platformer. Its pictures are letters in `platformer_art.py`, its songs are text in `platformer_music.py` |
| `musicedit.py` | a music tracker that loads and saves songs like `platformer_music.py` |
| `spriteedit.py` | a flipbook sprite editor that loads and saves files like `platformer_art.py` |
| `pixelbox_1.N.zip` | all of the above in one download, for email or where GitHub is blocked |

## Getting started

Put the files in one folder, then:

```
python3 dogfight.py
python3 platformer.py
python3 music.py
python3 spriteedit.py platformer_art.py
```

Any program you write in the same folder can `from pixelbox import Window`.

## How it works

Python's built-in `ctypes` module calls macOS's own Cocoa and Core Graphics code
directly: an `NSWindow` with a custom `NSView`, an offscreen bitmap to draw into,
`NSSound` for audio, and `NSSpeechSynthesizer` for speech. Tested with the Apple-provided
Python 3.9 on Apple Silicon.

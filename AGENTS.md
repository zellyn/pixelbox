# Notes for coding agents

pixelbox is a graphics library for kids (around 13 years old) learning Python on school
Macs. Everything here must keep working on the **Python that ships with macOS**
(`/usr/bin/python3`, currently 3.9) with **only the standard library**: no pip, no Tk,
no third-party packages.

## Rules

- **Python 3.9 syntax only.** No `match`, no `X | Y` type unions, no 3.10+ features.
  Check with: `python3 -c "import ast; ast.parse(open('pixelbox.py').read(), feature_version=(3, 9))"`
- **`pixelbox.py` stays one self-contained file**, and lean. Kids get it by email and drop it next
  to their own programs. Bigger optional features go in their own module next to it, like
  `music.py`, which borrows pixelbox's ctypes helpers.
- **The code is read by kids.** The games (`dogfight.py`, `platformer.py`) and the manual
  examples are teaching material: plain names, small functions, comments that explain
  *why*, settings at the top, remix ideas at the bottom. Prefer dictionaries and
  functions over classes in kid-facing code. The library's public API should stay
  small and forgiving. Errors should say what to do, e.g. "no color called ... try one of ...".
- **Art files are plain Python values.** Sprites are lists of equal-length strings, and
  animations are lists of those. Colors live in a `PALETTE` dict. `spriteedit.py` reads
  them with `ast` (it never runs the file) and rewrites only the assignments it changed,
  so don't put sprites in a form it can't parse (like function calls). Songs work the
  same way with `musicedit.py`: plain dicts with "patterns", rewritten one song at a time.
- Original characters and games only: no recreations of existing commercial games or characters.

## Testing

```
/usr/bin/python3 tests/check.py --quick     # after each change: a second, no windows
/usr/bin/python3 tests/check.py             # the full run: once, before committing
```

The person whose Mac this is may be using it, so run the full check once before a
commit, not after every edit, and never several times in a row.

This runs every example program in `pixelbox-manual.html`, both games and the sprite
editor, using a robot `Window` subclass that presses keys from a script, runs as fast as
it can and stays silent. It sets PIXELBOX_HIDDEN=1, so windows stay off screen and
never take focus: you can keep using the computer while it runs. Add a check when
you add a feature or an example. Each manual example must be a complete program that
runs as-is.

When changing how something looks, render it and look at it. Grab the canvas with
`pixelbox._cgMakeImage(w._bitmap)` and save it as a PNG through `NSBitmapImageRep`
(see the history of `tests/` for examples), or take a screenshot of the window.

## Versions and the zip

Kids pass these files around, so every release has a number, and the zip is named after
it (`pixelbox_1.42.zip`) so it's easy to tell which copy is newer. The zip is for getting
the files onto a school computer where GitHub may be blocked (it can be emailed).

**Right before every commit that changes a file kids get**, run:

```
/usr/bin/python3 tools/release.py
```

It sets the version to `1.<commit count, including the commit about to be made>`, stamps it
into `pixelbox.py` (`VERSION`, shown by the demo), the top of the manual and the README,
deletes the old zip and builds the new one. Then commit everything, the zip included,
in that one commit. The list of files in the zip is `FILES` in `tools/release.py`: only
what a kid needs. No tests, no AGENTS.md. Add new kid-facing files to it.

## Screenshots

`img/` holds the README's screenshots (not part of the zip). If something looks different,
retake them: run the program with `PIXELBOX_HIDDEN=1` and a robot `Window` subclass, save the
canvas as a PNG (see "Testing" above), and shrink it to 960 pixels wide with
`sips -Z 960 shot.png --out img/name.png`.

## How pixelbox works (for changing it)

- `ctypes` calls into `libobjc` (`objc_msgSend` cast to an exact prototype for each
  call: argument and return types must be right or it crashes on Apple Silicon),
  AppKit, Foundation and CoreGraphics.
- The window's content view is a custom `NSView` subclass created at runtime. Its
  `drawRect:` copies an offscreen `CGBitmapContext` (Retina resolution, flipped so y goes
  down) to the screen. All drawing calls draw into that bitmap.
- `Window.frame()` runs the event loop by hand (`nextEventMatchingMask:` in a loop), so
  kids can write `while w.frame():` with no callbacks or globals.
- Sprites are rendered once into cached `CGImage`s at device-pixel size, then stamped.
  This is about 5x faster than drawing pixel by pixel, and it matters for tile maps.
- Sounds are made and played on a background thread so they never stall a frame. A
  silent tone at startup warms up CoreAudio, whose first use takes about 300 ms.
- Only one `Window` per program.

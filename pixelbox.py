"""
pixelbox.py - simple graphics, keyboard, mouse and sound for plain macOS Python.

Nothing to install: put this file in the same folder as your program.

    from pixelbox import Window

    w = Window(320, 240, title="Hello", scale=2)
    x = 0
    while w.frame():                  # runs 60 times a second until the window closes
        if w.key_down("right"):
            x = x + 2
        w.clear("navy")
        w.rect(x, 100, 20, 20, "yellow")
        w.text(10, 10, "Hello!")

(0, 0) is the TOP-LEFT corner. x goes right, y goes DOWN.
Run this file by itself (python3 pixelbox.py) to see a demo, and which version you have.

DRAWING   color can be a name ("red"), a hex code ("#ff8800") or (255, 136, 0)
    w.clear(color)
    w.pixel(x, y, color)
    w.rect(x, y, width, height, color, thickness=0)     thickness 0 means filled in
    w.circle(x, y, radius, color, thickness=0)
    w.line(x1, y1, x2, y2, color, thickness=1)
    w.polygon([(x1, y1), (x2, y2), ...], color, thickness=0)
    w.text(x, y, words, color="white", size=10)
    w.text_width(words, size=10)
    w.sprite(x, y, picture, palette=None, size=1, flip=False)   see SPRITES below
    Color names: black white gray lightgray darkgray red darkred orange yellow
                 green darkgreen blue navy sky cyan purple pink brown

KEYBOARD  key names: "a".."z", "0".."9", "left" "right" "up" "down", "space",
          "return" "escape" "tab" "backspace" "shift" "control" "option" ...
    w.key_down(name)      True the whole time the key is held down
    w.key_pressed(name)   True only in the frame when the key first goes down
    w.typed               the letters typed since the last frame (for typing games)

MOUSE
    w.mouse_x, w.mouse_y
    w.mouse_down()       w.mouse_down("right")       True while held
    w.mouse_pressed()    w.mouse_pressed("right")    True only in the click's frame

OTHER
    w.width, w.height     size of the window, in pixels
    w.time                seconds since the window opened
    w.frame_count         how many frames have gone by
    w.sound(name)         a built-in Mac sound: Basso Blow Bottle Frog Funk Glass
                          Hero Morse Ping Pop Purr Sosumi Submarine Tink
    w.tone(frequency, seconds=0.1, volume=0.3, shape="square")
                          a retro beep. frequency is a pitch in Hz (440 is the A
                          above middle C), or (start, end) to slide, like (1200, 200).
                          shape is "square", "triangle", "sine" or "noise".
    w.say(words, voice=None, speed=None)
                          make the computer talk! speed is words per minute
                          (about 180 is normal). Try voice="Zarvox" or "Whisper".
    w.voices()            a list of the voice names you can use
    w.talking()           True while the computer is still talking
    w.close()

SPRITES   A picture is a list of strings, one letter for each pixel.
          "." means see-through. The other letters are colors:
          k=black w=white a=gray r=red o=orange y=yellow g=green b=blue
          c=cyan p=pink u=purple n=brown   (or give your own palette dict)

    SMILEY = [
        "..yyyy..",
        ".yyyyyy.",
        "yykyykyy",
        "yyyyyyyy",
        "ykyyyyky",
        ".yykkyy.",
        "..yyyy..",
    ]
    w.sprite(50, 50, SMILEY, size=4)
    w.sprite(90, 50, SMILEY, palette={"y": "pink"}, size=4)
    w.sprite(130, 50, SMILEY, size=4, flip=True)          # mirrored left-to-right

How it works: Python's built-in ctypes module calls macOS's own graphics code
(Cocoa and Core Graphics) directly, so no extra libraries are needed.
"""
import io
import math
import os
import queue
import random
import threading
import time
import wave
from ctypes import (CDLL, CFUNCTYPE, Structure, c_bool, c_char_p, c_double,
                    c_float, c_int, c_long, c_size_t, c_uint16, c_uint32, c_ulong,
                    c_void_p, cast)

__all__ = ["Window", "COLORS", "SPRITE_COLORS"]

COLORS = {
    "black": (0, 0, 0), "white": (255, 255, 255),
    "gray": (128, 128, 128), "grey": (128, 128, 128),
    "lightgray": (192, 192, 192), "darkgray": (64, 64, 64),
    "red": (230, 50, 50), "darkred": (130, 20, 30),
    "orange": (255, 150, 30), "yellow": (255, 220, 50),
    "green": (60, 200, 80), "darkgreen": (20, 110, 50),
    "blue": (50, 100, 240), "navy": (20, 30, 90), "sky": (110, 180, 255),
    "cyan": (60, 220, 230), "purple": (150, 70, 210),
    "pink": (255, 130, 190), "brown": (140, 90, 50),
}

SPRITE_COLORS = {
    "k": "black", "w": "white", "a": "gray", "r": "red", "o": "orange",
    "y": "yellow", "g": "green", "b": "blue", "c": "cyan", "p": "pink",
    "u": "purple", "n": "brown",
}

VERSION = "1.10"           # which pixelbox this is (python3 pixelbox.py shows it)

SOUNDS = ("Basso Blow Bottle Frog Funk Glass Hero Morse Ping Pop "
          "Purr Sosumi Submarine Tink").split()

# Mac key codes are the physical key positions (US keyboard layout).
_KEY_NAMES = {
    0: "a", 1: "s", 2: "d", 3: "f", 4: "h", 5: "g", 6: "z", 7: "x", 8: "c",
    9: "v", 11: "b", 12: "q", 13: "w", 14: "e", 15: "r", 16: "y", 17: "t",
    18: "1", 19: "2", 20: "3", 21: "4", 22: "6", 23: "5", 24: "=", 25: "9",
    26: "7", 27: "-", 28: "8", 29: "0", 30: "]", 31: "o", 32: "u", 33: "[",
    34: "i", 35: "p", 36: "return", 37: "l", 38: "j", 39: "'", 40: "k",
    41: ";", 42: "\\", 43: ",", 44: "/", 45: "n", 46: "m", 47: ".",
    48: "tab", 49: "space", 50: "`", 51: "backspace", 53: "escape",
    76: "return", 115: "home", 116: "pageup", 117: "delete", 119: "end",
    121: "pagedown", 123: "left", 124: "right", 125: "down", 126: "up",
}
_MODIFIER_BITS = {"shift": 1 << 17, "control": 1 << 18, "option": 1 << 19,
                  "command": 1 << 20}

# --------------------------------------------------------------------------
# Talking to macOS. You don't need to read below here to use pixelbox!
# --------------------------------------------------------------------------
_objc = CDLL("/usr/lib/libobjc.dylib")
_appkit = CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
_foundation = CDLL("/System/Library/Frameworks/Foundation.framework/Foundation")
_cg = CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")


class _Point(Structure):
    _fields_ = [("x", c_double), ("y", c_double)]


class _Size(Structure):
    _fields_ = [("width", c_double), ("height", c_double)]


class _Rect(Structure):
    _fields_ = [("origin", _Point), ("size", _Size)]


def _rect(x, y, w, h):
    return _Rect(_Point(x, y), _Size(w, h))


def _cfunc(lib, name, restype, *argtypes):
    f = getattr(lib, name)
    f.restype = restype
    f.argtypes = list(argtypes)
    return f


_getClass = _cfunc(_objc, "objc_getClass", c_void_p, c_char_p)
_selector = _cfunc(_objc, "sel_registerName", c_void_p, c_char_p)
_allocClass = _cfunc(_objc, "objc_allocateClassPair", c_void_p, c_void_p, c_char_p, c_size_t)
_registerClass = _cfunc(_objc, "objc_registerClassPair", None, c_void_p)
_addMethod = _cfunc(_objc, "class_addMethod", c_bool, c_void_p, c_void_p, c_void_p, c_char_p)

_msg_types = {}


def _msg(obj, name, *args, restype=c_void_p, argtypes=None):
    """Send an Objective-C message, e.g. _msg(window, "setTitle:", title)."""
    if argtypes is None:
        argtypes = [c_void_p] * len(args)
    key = (restype, tuple(argtypes))
    if key not in _msg_types:
        _msg_types[key] = cast(_objc.objc_msgSend,
                               CFUNCTYPE(restype, c_void_p, c_void_p, *argtypes))
    return _msg_types[key](obj, _selector(name.encode()), *args)


def _cls(name):
    return _getClass(name.encode())


def _nsstring(s):
    return _msg(_cls("NSString"), "stringWithUTF8String:", s.encode("utf-8"),
                argtypes=[c_char_p])


_D = c_double
_CTX = c_void_p
_cgColorSpace = _cfunc(_cg, "CGColorSpaceCreateWithName", c_void_p, c_void_p)
_cgBitmap = _cfunc(_cg, "CGBitmapContextCreate", c_void_p, c_void_p, c_size_t,
                   c_size_t, c_size_t, c_size_t, c_void_p, c_uint32)
_cgMakeImage = _cfunc(_cg, "CGBitmapContextCreateImage", c_void_p, _CTX)
_cgReleaseImage = _cfunc(_cg, "CGImageRelease", None, c_void_p)
_cgDrawImage = _cfunc(_cg, "CGContextDrawImage", None, _CTX, _Rect, c_void_p)
_cgTranslate = _cfunc(_cg, "CGContextTranslateCTM", None, _CTX, _D, _D)
_cgScale = _cfunc(_cg, "CGContextScaleCTM", None, _CTX, _D, _D)
_cgAntialias = _cfunc(_cg, "CGContextSetShouldAntialias", None, _CTX, c_bool)
_cgInterpolation = _cfunc(_cg, "CGContextSetInterpolationQuality", None, _CTX, c_int)
_cgFillColor = _cfunc(_cg, "CGContextSetRGBFillColor", None, _CTX, _D, _D, _D, _D)
_cgStrokeColor = _cfunc(_cg, "CGContextSetRGBStrokeColor", None, _CTX, _D, _D, _D, _D)
_cgFillRect = _cfunc(_cg, "CGContextFillRect", None, _CTX, _Rect)
_cgStrokeRect = _cfunc(_cg, "CGContextStrokeRectWithWidth", None, _CTX, _Rect, _D)
_cgFillOval = _cfunc(_cg, "CGContextFillEllipseInRect", None, _CTX, _Rect)
_cgStrokeOval = _cfunc(_cg, "CGContextStrokeEllipseInRect", None, _CTX, _Rect)
_cgLineWidth = _cfunc(_cg, "CGContextSetLineWidth", None, _CTX, _D)
_cgLineCap = _cfunc(_cg, "CGContextSetLineCap", None, _CTX, c_int)
_cgLineJoin = _cfunc(_cg, "CGContextSetLineJoin", None, _CTX, c_int)
_cgBeginPath = _cfunc(_cg, "CGContextBeginPath", None, _CTX)
_cgMoveTo = _cfunc(_cg, "CGContextMoveToPoint", None, _CTX, _D, _D)
_cgLineTo = _cfunc(_cg, "CGContextAddLineToPoint", None, _CTX, _D, _D)
_cgClosePath = _cfunc(_cg, "CGContextClosePath", None, _CTX)
_cgFillPath = _cfunc(_cg, "CGContextFillPath", None, _CTX)
_cgStrokePath = _cfunc(_cg, "CGContextStrokePath", None, _CTX)
_cgSave = _cfunc(_cg, "CGContextSaveGState", None, _CTX)
_cgRestore = _cfunc(_cg, "CGContextRestoreGState", None, _CTX)
_cgRelease = _cfunc(_cg, "CGContextRelease", None, _CTX)

_color_cache = {}


def _color(c):
    """Turn "red", "#f80", "#ff8800", (255, 136, 0) or (r, g, b, alpha) into 0..1 floats."""
    key = c if isinstance(c, str) else tuple(c)
    if key in _color_cache:
        return _color_cache[key]
    if isinstance(c, str):
        name = c.lower().replace(" ", "")
        if name in COLORS:
            rgba = COLORS[name] + (255,)
        elif name.startswith("#") and len(name) in (4, 7):
            digits = name[1:]
            if len(digits) == 3:
                digits = "".join(d * 2 for d in digits)
            rgba = (int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16), 255)
        else:
            raise ValueError("pixelbox doesn't know the color %r. Try one of: %s"
                             % (c, ", ".join(COLORS)))
    else:
        rgba = tuple(c) + (255,) if len(c) == 3 else tuple(c)
    result = tuple(v / 255.0 for v in rgba)
    _color_cache[key] = result
    return result


# The view that copies our drawing onto the screen.
_current = None


def _draw_rect(self, _cmd):         # (the rectangle argument is not needed)
    w = _current
    if w is None:
        return
    ctx = _msg(_msg(_cls("NSGraphicsContext"), "currentContext"), "CGContext")
    image = _cgMakeImage(w._bitmap)
    _cgInterpolation(ctx, 1)
    _cgDrawImage(ctx, _rect(0, 0, w.width * w.scale, w.height * w.scale), image)
    _cgReleaseImage(image)


_DRAW_IMP = CFUNCTYPE(None, c_void_p, c_void_p)(_draw_rect)
_VIEW_CLASS = _allocClass(_cls("NSView"), b"PixelboxView", 0)
_addMethod(_VIEW_CLASS, _selector(b"drawRect:"), cast(_DRAW_IMP, c_void_p),
           b"v@:{CGRect={CGPoint=dd}{CGSize=dd}}")
_registerClass(_VIEW_CLASS)

_NSEVENT_KEYDOWN, _NSEVENT_KEYUP, _NSEVENT_FLAGS = 10, 11, 12
_MOUSE_EVENTS = {1: ("left", True), 2: ("left", False), 3: ("right", True),
                 4: ("right", False), 5: (None, None), 6: (None, None), 7: (None, None)}


class Window:
    """A window you can draw in. See the top of this file for everything it can do."""

    def __init__(self, width=320, height=240, title="pixelbox", scale=2, fps=60,
                 smooth=True):
        global _current
        if _current is not None:
            raise RuntimeError("pixelbox can only open one window at a time")
        self.width, self.height, self.scale, self.fps = width, height, scale, fps
        self.mouse_x = self.mouse_y = 0
        self.typed = ""
        self.time = 0.0
        self.frame_count = 0
        self._down, self._pressed = set(), set()
        self._mouse_held, self._mouse_clicked = set(), set()
        self._fonts, self._sounds, self._tones = {}, {}, {}
        self._speaker = None
        self._missing_voices = set()
        self._open = True

        self._app = _msg(_cls("NSApplication"), "sharedApplication")
        # PIXELBOX_HIDDEN=1 (used by the tests) runs with no window on screen and no focus
        self._hidden = bool(os.environ.get("PIXELBOX_HIDDEN"))
        _msg(self._app, "setActivationPolicy:", 2 if self._hidden else 0,
             restype=c_bool, argtypes=[c_long])
        _msg(self._app, "finishLaunching", restype=None)

        pw, ph = width * scale, height * scale
        self._window = _msg(_msg(_cls("NSWindow"), "alloc"),
                            "initWithContentRect:styleMask:backing:defer:",
                            _rect(0, 0, pw, ph), 1 | 2 | 4, 2, False,
                            argtypes=[_Rect, c_ulong, c_ulong, c_bool])
        _msg(self._window, "setReleasedWhenClosed:", False, restype=None, argtypes=[c_bool])
        _msg(self._window, "setTitle:", _nsstring(title), restype=None)
        _msg(self._window, "setAcceptsMouseMovedEvents:", True, restype=None,
             argtypes=[c_bool])
        self._view = _msg(_msg(_VIEW_CLASS, "alloc"), "initWithFrame:",
                          _rect(0, 0, pw, ph), argtypes=[_Rect])
        _msg(self._window, "setContentView:", self._view, restype=None)

        # The canvas: an image in memory, sharp enough for Retina screens.
        retina = _msg(self._window, "backingScaleFactor", restype=c_double, argtypes=[])
        bw, bh = int(pw * retina), int(ph * retina)
        self._pixel_scale = scale * retina
        self._srgb = _cgColorSpace(c_void_p.in_dll(_cg, "kCGColorSpaceSRGB").value)
        self._bitmap = _cgBitmap(None, bw, bh, 8, 0, self._srgb, 5)   # 5 = RGB, no alpha
        _cgTranslate(self._bitmap, 0, bh)                        # make y go down
        _cgScale(self._bitmap, scale * retina, -scale * retina)
        _cgAntialias(self._bitmap, smooth)
        _cgLineCap(self._bitmap, 1)                              # round ends
        _cgLineJoin(self._bitmap, 1)
        _cgInterpolation(self._bitmap, 1)                        # sprites stay sharp
        self._sprite_images = {}
        self._text_ctx = _msg(_cls("NSGraphicsContext"), "graphicsContextWithCGContext:flipped:",
                              self._bitmap, True, argtypes=[c_void_p, c_bool])
        _msg(self._text_ctx, "retain")
        self.clear("black")

        _msg(self._window, "center", restype=None)
        if not self._hidden:
            _msg(self._window, "makeKeyAndOrderFront:", None, restype=None)
            _msg(self._app, "activateIgnoringOtherApps:", True, restype=None,
                 argtypes=[c_bool])

        self._run_mode = c_void_p.in_dll(_foundation, "NSDefaultRunLoopMode").value
        self._distant_past = _msg(_cls("NSDate"), "distantPast")
        self._pool = _msg(_cls("NSAutoreleasePool"), "new")
        # Sounds are played by a helper thread. Its first job is a silent beep, because
        # the first sound makes macOS start up audio, and that takes a moment.
        self._sound_jobs = queue.Queue()
        threading.Thread(target=self._sound_player, daemon=True).start()
        self.tone(440, 0.01, volume=0)
        self._start = time.perf_counter()
        self._next_frame = self._start
        _current = self

    # ------------------------------------------------------------ the frame
    def frame(self):
        """Show what you drew, wait for the next frame, read the keys and mouse.
        Returns False once the window has been closed."""
        if not self._open:
            return False
        _msg(self._view, "setNeedsDisplay:", True, restype=None, argtypes=[c_bool])
        _msg(self._window, "displayIfNeeded", restype=None)

        now = time.perf_counter()
        if self._next_frame > now:
            time.sleep(self._next_frame - now)
            self._next_frame += 1.0 / self.fps
        else:
            self._next_frame = now + 1.0 / self.fps

        _msg(self._pool, "drain", restype=None)
        self._pool = _msg(_cls("NSAutoreleasePool"), "new")
        self._pressed.clear()
        self._mouse_clicked.clear()
        self.typed = ""
        self._read_events()

        if not self._hidden and not _msg(self._window, "isVisible", restype=c_bool, argtypes=[]):
            self._open = False
        if not _msg(self._window, "isKeyWindow", restype=c_bool, argtypes=[]):
            self._down.clear()          # we can't see keys being let go of any more
            self._mouse_held.clear()
        self.frame_count += 1
        self.time = time.perf_counter() - self._start
        return self._open

    def _read_events(self):
        while True:
            event = _msg(self._app, "nextEventMatchingMask:untilDate:inMode:dequeue:",
                         c_ulong(0xFFFFFFFFFFFFFFFF), self._distant_past, self._run_mode,
                         True, argtypes=[c_ulong, c_void_p, c_void_p, c_bool])
            if not event:
                return
            kind = _msg(event, "type", restype=c_ulong, argtypes=[])
            if kind in (_NSEVENT_KEYDOWN, _NSEVENT_KEYUP):
                self._key_event(event, kind == _NSEVENT_KEYDOWN)
                continue                # keep keys away from macOS (no error beeps)
            if kind == _NSEVENT_FLAGS:
                flags = _msg(event, "modifierFlags", restype=c_ulong, argtypes=[])
                for name, bit in _MODIFIER_BITS.items():
                    if flags & bit and name not in self._down:
                        self._pressed.add(name)
                    (self._down.add if flags & bit else self._down.discard)(name)
            elif kind in _MOUSE_EVENTS:
                self._mouse_event(event, *_MOUSE_EVENTS[kind])
            _msg(self._app, "sendEvent:", event, restype=None)

    def _key_event(self, event, is_down):
        name = _KEY_NAMES.get(_msg(event, "keyCode", restype=c_uint16, argtypes=[]))
        if is_down and "command" in self._down:
            if name in ("q", "w"):
                self.close()
            return
        if is_down:
            chars = _msg(_msg(event, "characters"), "UTF8String", restype=c_char_p, argtypes=[])
            for ch in (chars or b"").decode("utf-8", "replace"):
                if ch >= " " and ch != "\x7f" and not "" <= ch <= "":
                    self.typed += ch
            if _msg(event, "isARepeat", restype=c_bool, argtypes=[]):
                return                  # held keys repeat; ignore the repeats
        if name is None:
            return
        if is_down:
            self._down.add(name)
            self._pressed.add(name)
        else:
            self._down.discard(name)

    def _mouse_event(self, event, button, is_down):
        p = _msg(event, "locationInWindow", restype=_Point, argtypes=[])
        x, y = p.x / self.scale, self.height - p.y / self.scale
        inside = 0 <= x < self.width and 0 <= y < self.height
        if inside or self._mouse_held:
            self.mouse_x, self.mouse_y = x, y
        if button is None:
            return
        if is_down and inside:
            self._mouse_held.add(button)
            self._mouse_clicked.add(button)
        elif not is_down:
            self._mouse_held.discard(button)

    # -------------------------------------------------------------- input
    def key_down(self, name):
        """True the whole time the key is held down."""
        return name in self._down

    def key_pressed(self, name):
        """True only in the frame when the key first went down."""
        return name in self._pressed

    def mouse_down(self, button="left"):
        return button in self._mouse_held

    def mouse_pressed(self, button="left"):
        return button in self._mouse_clicked

    # ------------------------------------------------------------ drawing
    def _fill(self, color):
        _cgFillColor(self._bitmap, *_color(color))

    def _stroke(self, color, thickness):
        _cgStrokeColor(self._bitmap, *_color(color))
        _cgLineWidth(self._bitmap, thickness)

    def clear(self, color="black"):
        self._fill(color)
        _cgFillRect(self._bitmap, _rect(0, 0, self.width, self.height))

    def pixel(self, x, y, color):
        self._fill(color)
        _cgFillRect(self._bitmap, _rect(int(x), int(y), 1, 1))

    def rect(self, x, y, width, height, color, thickness=0):
        if thickness:
            _cgStrokeColor(self._bitmap, *_color(color))
            t = thickness
            _cgStrokeRect(self._bitmap, _rect(x + t / 2, y + t / 2, width - t, height - t), t)
        else:
            self._fill(color)
            _cgFillRect(self._bitmap, _rect(x, y, width, height))

    def circle(self, x, y, radius, color, thickness=0):
        if thickness:
            self._stroke(color, thickness)
            r = radius - thickness / 2
            _cgStrokeOval(self._bitmap, _rect(x - r, y - r, r * 2, r * 2))
        else:
            self._fill(color)
            _cgFillOval(self._bitmap, _rect(x - radius, y - radius, radius * 2, radius * 2))

    def line(self, x1, y1, x2, y2, color, thickness=1):
        self._stroke(color, thickness)
        _cgBeginPath(self._bitmap)
        _cgMoveTo(self._bitmap, x1, y1)
        _cgLineTo(self._bitmap, x2, y2)
        _cgStrokePath(self._bitmap)

    def polygon(self, points, color, thickness=0):
        points = list(points)
        if len(points) < 2:
            return
        _cgBeginPath(self._bitmap)
        _cgMoveTo(self._bitmap, *points[0])
        for px, py in points[1:]:
            _cgLineTo(self._bitmap, px, py)
        _cgClosePath(self._bitmap)
        if thickness:
            self._stroke(color, thickness)
            _cgStrokePath(self._bitmap)
        else:
            self._fill(color)
            _cgFillPath(self._bitmap)

    def sprite(self, x, y, picture, palette=None, size=1, flip=False):
        """Draw a picture made of letters. flip=True mirrors it left-to-right."""
        image, width, height = self._sprite_image(picture, palette, size)
        if image is None:
            return
        _cgSave(self._bitmap)
        _cgTranslate(self._bitmap, x + (width * size if flip else 0), y + height * size)
        _cgScale(self._bitmap, -1 if flip else 1, -1)
        _cgDrawImage(self._bitmap, _rect(0, 0, width * size, height * size), image)
        _cgRestore(self._bitmap)

    def _sprite_image(self, picture, palette, size):
        """Turn a letter picture into an image the first time we see it, then reuse it.
        The image is made at the screen's real pixel size, so drawing it is fast."""
        if isinstance(picture, str):
            picture = [row.strip() for row in picture.strip().splitlines()]
        key = (tuple(picture), size,
               tuple(sorted((k, str(v)) for k, v in palette.items())) if palette else None)
        if key in self._sprite_images:
            return self._sprite_images[key]
        palette = palette or {}
        height = len(picture)
        width = max([len(row) for row in picture] + [0])
        if width == 0:
            return None, 0, 0
        px = max(1, int(round(size * self._pixel_scale)))     # real screen pixels per letter
        ctx = _cgBitmap(None, width * px, height * px, 8, 0, self._srgb, 1)  # 1 = see-through
        for row_number, row in enumerate(picture):
            for col_number, letter in enumerate(row):
                if letter in ". ":
                    continue
                color = palette.get(letter) or SPRITE_COLORS.get(letter)
                if color is None:
                    _cgRelease(ctx)
                    raise ValueError("sprite letter %r has no color; add it to the palette"
                                     % letter)
                _cgFillColor(ctx, *_color(color))
                _cgFillRect(ctx, _rect(col_number * px, (height - 1 - row_number) * px, px, px))
        image = _cgMakeImage(ctx)
        _cgRelease(ctx)
        if len(self._sprite_images) > 1000:          # don't let the memory grow forever
            for old_image, _, _ in self._sprite_images.values():
                if old_image:
                    _cgReleaseImage(old_image)
            self._sprite_images.clear()
        self._sprite_images[key] = (image, width, height)
        return self._sprite_images[key]

    def _text_style(self, color, size):
        key = (color if isinstance(color, str) else tuple(color), size)
        if key not in self._fonts:
            font_class = _cls("NSFont")
            if _msg(font_class, "respondsToSelector:",
                    _selector(b"monospacedSystemFontOfSize:weight:"), restype=c_bool):
                font = _msg(font_class, "monospacedSystemFontOfSize:weight:", size, 0.23,
                            argtypes=[c_double, c_double])
            else:
                font = _msg(font_class, "fontWithName:size:", _nsstring("Menlo"), size,
                            argtypes=[c_void_p, c_double])
            ns_color = _msg(_cls("NSColor"), "colorWithSRGBRed:green:blue:alpha:",
                            *_color(color), argtypes=[c_double] * 4)
            keys = (c_void_p * 2)(c_void_p.in_dll(_appkit, "NSFontAttributeName").value,
                                  c_void_p.in_dll(_appkit, "NSForegroundColorAttributeName").value)
            values = (c_void_p * 2)(font, ns_color)
            style = _msg(_cls("NSDictionary"), "dictionaryWithObjects:forKeys:count:",
                         values, keys, 2, argtypes=[c_void_p, c_void_p, c_ulong])
            self._fonts[key] = _msg(style, "retain")
        return self._fonts[key]

    def text(self, x, y, words, color="white", size=10):
        """Write words with their top-left corner at (x, y)."""
        style = self._text_style(color, size)
        _msg(_cls("NSGraphicsContext"), "setCurrentContext:", self._text_ctx, restype=None)
        _msg(_nsstring(str(words)), "drawAtPoint:withAttributes:", _Point(x, y), style,
             restype=None, argtypes=[_Point, c_void_p])

    def text_width(self, words, size=10):
        style = self._text_style("white", size)
        return _msg(_nsstring(str(words)), "sizeWithAttributes:", style,
                    restype=_Size).width

    # -------------------------------------------------------------- other
    def sound(self, name):
        """Play one of the Mac's built-in sounds, e.g. w.sound("Pop")."""
        if name not in self._sounds:
            snd = _msg(_cls("NSSound"), "soundNamed:", _nsstring(name))
            if not snd:
                raise ValueError("no sound called %r. Try one of: %s"
                                 % (name, " ".join(SOUNDS)))
            self._sounds[name] = _msg(snd, "retain")
        self._sound_jobs.put(("sound", name))

    def tone(self, frequency=440, seconds=0.1, volume=0.3, shape="square"):
        """Play a beep. frequency can be (start, end) to slide from one pitch to another."""
        if shape not in ("square", "triangle", "sine", "noise"):
            raise ValueError('shape should be "square", "triangle", "sine" or "noise"')
        key = (frequency if isinstance(frequency, (int, float)) else tuple(frequency),
               seconds, volume, shape)
        self._sound_jobs.put(("tone", key))

    def _sound_player(self):
        """Runs in the background, so making and starting sounds never slows the game."""
        while True:
            kind, key = self._sound_jobs.get()
            pool = _msg(_cls("NSAutoreleasePool"), "new")
            if kind == "tone":
                if key not in self._tones:
                    self._tones[key] = self._make_tone(*key)
                snd = self._tones[key]
            else:
                snd = self._sounds[key]
            _msg(snd, "stop", restype=c_bool, argtypes=[])
            _msg(snd, "play", restype=c_bool, argtypes=[])
            _msg(pool, "drain", restype=None)

    def _make_tone(self, frequency, seconds, volume, shape):
        rate = 22050                                   # samples per second
        start, end = (frequency, frequency) if isinstance(frequency, (int, float)) else frequency
        count = max(1, int(rate * seconds))
        samples, phase = bytearray(), 0.0
        for i in range(count):
            phase = (phase + (start + (end - start) * i / count) / rate) % 1.0
            if shape == "square":
                v = 1.0 if phase < 0.5 else -1.0
            elif shape == "triangle":
                v = 4 * abs(phase - 0.5) - 1
            elif shape == "sine":
                v = math.sin(2 * math.pi * phase)
            elif shape == "noise":
                v = random.uniform(-1, 1)
            else:
                raise ValueError('shape should be "square", "triangle", "sine" or "noise"')
            fade = min(1.0, (count - i) / (rate * 0.01))  # fade the end to avoid a click
            samples.append(int(128 + 127 * volume * v * fade))
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:              # 8-bit mono .wav file in memory
            wav.setnchannels(1)
            wav.setsampwidth(1)
            wav.setframerate(rate)
            wav.writeframes(bytes(samples))
        data = buffer.getvalue()
        nsdata = _msg(_cls("NSData"), "dataWithBytes:length:", data, len(data),
                      argtypes=[c_char_p, c_ulong])
        return _msg(_msg(_cls("NSSound"), "alloc"), "initWithData:", nsdata)

    def say(self, words, voice=None, speed=None):
        """Speak out loud. Stops whatever was being said before."""
        if self._speaker is None:
            self._speaker = _msg(_msg(_cls("NSSpeechSynthesizer"), "alloc"), "initWithVoice:", None)
        _msg(self._speaker, "stopSpeaking", restype=None)
        voice_id = self._find_voice(voice) if voice else None
        if voice and voice_id is None and voice not in self._missing_voices:
            # Not every Mac has every voice, so use the normal one instead of crashing
            self._missing_voices.add(voice)
            print("pixelbox: this Mac has no voice called %r, so using the normal voice. "
                  "w.voices() lists the ones it has." % voice)
        _msg(self._speaker, "setVoice:", _nsstring(voice_id) if voice_id else None,
             restype=c_bool)
        _msg(self._speaker, "setRate:", float(speed or 180), restype=None, argtypes=[c_float])
        _msg(self._speaker, "startSpeakingString:", _nsstring(str(words)), restype=c_bool)

    def _find_voice(self, voice):
        """"Eddy" also finds "Eddy (English (US))"; US English wins if there are several."""
        found = None
        for full_id, name in self._voice_ids():
            if name.lower() == voice.lower():
                return full_id
            if name.lower().startswith(voice.lower() + " (") and (
                    found is None or "English (US)" in name):
                found = full_id
        return found

    def talking(self):
        return bool(self._speaker) and _msg(self._speaker, "isSpeaking", restype=c_bool,
                                            argtypes=[])

    def voices(self):
        """The short names of the voices on this Mac, like "Samantha" or "Zarvox"."""
        return sorted(set(name.split(" (")[0] for full_id, name in self._voice_ids()))

    def _voice_ids(self):
        synth = _cls("NSSpeechSynthesizer")
        ids = _msg(synth, "availableVoices")
        result = []
        for i in range(_msg(ids, "count", restype=c_ulong, argtypes=[])):
            full_id = _msg(ids, "objectAtIndex:", i, argtypes=[c_ulong])
            info = _msg(synth, "attributesForVoice:", full_id)
            name = _msg(info, "objectForKey:", _nsstring("VoiceName"))
            to_text = lambda ns: _msg(ns, "UTF8String", restype=c_char_p,
                                      argtypes=[]).decode("utf-8")
            result.append((to_text(full_id), to_text(name)))
        return result

    def close(self):
        global _current
        if self._open:
            self._open = False
            _msg(self._window, "orderOut:", None, restype=None)
        _current = None


# ------------------------------------------------------------------ demo
if __name__ == "__main__":
    SMILEY = [
        "..yyyy..",
        ".yyyyyy.",
        "yykyykyy",
        "yyyyyyyy",
        "ykyyyyky",
        ".yykkyy.",
        "..yyyy..",
    ]
    w = Window(240, 160, title="pixelbox demo", scale=3)
    x, y = 116, 76
    while w.frame():
        if w.key_down("left"):
            x -= 1
        if w.key_down("right"):
            x += 1
        if w.key_down("up"):
            y -= 1
        if w.key_down("down"):
            y += 1
        if w.mouse_pressed():
            w.sound("Pop")
        if w.key_pressed("space"):
            w.tone((300, 900), 0.2)
        w.clear("navy")
        for i, color in enumerate(["red", "orange", "yellow", "green", "sky", "purple"]):
            w.circle(30 + i * 36, 120, 14, color)
        w.line(0, 140, 240, 140, "white")
        w.sprite(x, y, SMILEY, size=2)
        w.text(8, 8, "pixelbox works!", "yellow", 12)
        w.text(180, 146, "version " + VERSION, "gray", 8)
        w.text(8, 26, "arrows move, click or space for sound", "lightgray", 8)
        w.text(8, 146, "mouse %d, %d" % (w.mouse_x, w.mouse_y), "sky", 8)
